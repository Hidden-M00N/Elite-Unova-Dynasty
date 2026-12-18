"""Modular REST API and static asset server for Placement Pulse."""

from __future__ import annotations

import json
import mimetypes
import re
import sys
import urllib.parse
from datetime import datetime
from http import cookies
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any

from .auth import create_session_token, hash_password, verify_password, verify_session_token
from .catalog import APTITUDE_TAXONOMY, PLATFORM_CATALOG, PLATFORM_CATEGORIES, ROLE_SKILL_MATRIX
from .config import FRONTEND_DIR, HOST, PORT
from .db import create_empty_user_workspace, generate_id, get_user_by_email, load_db, save_db
from .engine import (
    compute_aptitude_analytics,
    compute_coding_analytics,
    compute_dashboard_summary,
    compute_job_readiness,
    compute_recommendations,
    evaluate_mock_interview,
    evaluate_project,
    extract_skills_from_jd,
    generate_interview_questions,
    generate_rescue_plan,
)
from .integrations import (
    execute_platform_sync,
    identify_platform,
    parse_imported_aptitude_data,
    parse_imported_coding_data,
)
from .privacy import (
    PERMISSION_CATALOG,
    build_account_data_export,
    count_imported_records,
    delete_imported_data,
    ensure_privacy_defaults,
    is_category_permitted,
    sanitize_http_url,
)
from .taxonomy import BASELINE_TAXONOMY, resolve_canonical_topic


def _record_activity(workspace: dict[str, Any], act_type: str, title: str, detail: str) -> None:
    activities = workspace.setdefault("activities", [])
    activities.insert(
        0,
        {
            "id": generate_id("act"),
            "type": act_type,
            "title": title,
            "detail": detail,
            "timestamp": datetime.now().strftime("%Y-%m-%dT%H:%M:%S"),
        },
    )
    workspace["activities"] = activities[:30]


def _append_readiness_snapshot(workspace: dict[str, Any], summary: dict[str, Any]) -> None:
    history = workspace.setdefault("readinessHistory", [])
    comps = summary["componentScores"]
    snap = {
        "label": datetime.now().strftime("%b %d %H:%M"),
        "score": summary["readinessScore"],
        "coding": comps["coding"],
        "aptitude": comps["aptitude"],
        "interview": comps["interviews"],
        "projects": comps["projects"],
    }
    if history and history[-1].get("score") == snap["score"] and len(history) > 1:
        history[-1] = snap
    else:
        history.append(snap)
    workspace["readinessHistory"] = history[-16:]


def _build_hydrated_state(user: dict[str, Any], workspace: dict[str, Any]) -> dict[str, Any]:
    privacy_settings = ensure_privacy_defaults(workspace)
    coding = compute_coding_analytics(workspace)
    aptitude = compute_aptitude_analytics(workspace)
    readiness = compute_job_readiness(workspace, coding)
    recommendations = compute_recommendations(workspace, coding, aptitude, readiness)
    dashboard = compute_dashboard_summary(workspace)
    return {
        "user": {
            "id": user["id"],
            "email": user["email"],
            "createdAt": user.get("createdAt"),
            "isDemoAccount": bool(user.get("isDemoAccount")),
        },
        "profile": workspace["profile"],
        "connectedPlatforms": workspace.get("connectedPlatforms", []),
        "privacy": {
            "settings": privacy_settings,
            "permissionCatalog": PERMISSION_CATALOG,
            "dataSummary": count_imported_records(workspace),
        },
        "dashboard": dashboard,
        "coding": coding,
        "aptitude": aptitude,
        "mockInterviews": list(reversed(workspace.get("mockInterviews", []))),
        "projects": workspace.get("projects", []),
        "goals": workspace.get("goals", []),
        "streakDays": workspace.get("streakDays", 0),
        "rescuePlan": workspace.get("rescuePlan"),
        "jobReadiness": readiness,
        "customJobRole": workspace.get("customJobRole", {}),
        "recommendations": recommendations,
        "readinessHistory": workspace.get("readinessHistory", []),
        "catalogs": {
            "platformCategories": PLATFORM_CATEGORIES,
            "platforms": list(PLATFORM_CATALOG.values()),
            "roles": list(ROLE_SKILL_MATRIX.keys()) + ["Custom Role"],
            "roleMatrix": ROLE_SKILL_MATRIX,
            "aptitudeTaxonomy": APTITUDE_TAXONOMY,
            "baselineDsaTaxonomy": BASELINE_TAXONOMY,
        },
    }


class PlacementPulseHandler(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"

    def log_message(self, format: str, *args: Any) -> None:
        # Clean concise logging without personal info or query parameters
        safe_path = self.path.split("?", 1)[0]
        sys.stderr.write(f"[API] {self.command} {safe_path}\n")

    def _send_security_headers(self) -> None:
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("X-Frame-Options", "SAMEORIGIN")
        self.send_header("Referrer-Policy", "strict-origin-when-cross-origin")

    def _send_json(self, status: int, payload: Any, extra_headers: dict[str, str] | None = None) -> None:
        body = json.dumps(payload).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self._send_security_headers()
        if extra_headers:
            for k, v in extra_headers.items():
                self.send_header(k, v)
        self.end_headers()
        self.wfile.write(body)

    def _read_json_body(self) -> dict[str, Any]:
        length = int(self.headers.get("Content-Length") or 0)
        if length <= 0:
            return {}
        raw = self.rfile.read(length)
        data = json.loads(raw.decode("utf-8"))
        return data if isinstance(data, dict) else {}

    def _get_authenticated_user(self, db: dict[str, Any]) -> tuple[dict[str, Any], dict[str, Any]] | tuple[None, None]:
        token = ""
        auth_header = self.headers.get("Authorization", "")
        if auth_header.startswith("Bearer "):
            token = auth_header[7:].strip()
        if not token and "Cookie" in self.headers:
            c = cookies.SimpleCookie()
            c.load(self.headers["Cookie"])
            if "pp_session" in c:
                token = c["pp_session"].value

        payload = verify_session_token(token)
        if not payload:
            return None, None
        uid = str(payload.get("uid", ""))
        user = db.get("users", {}).get(uid)
        workspace = db.get("workspaces", {}).get(uid)
        if not user or not workspace:
            return None, None
        return user, workspace

    def do_GET(self) -> None:
        parsed = urllib.parse.urlparse(self.path)
        path = parsed.path

        if path == "/api/health":
            self._send_json(200, {"status": "ok", "app": "Placement Pulse"})
            return

        if path.startswith("/api/"):
            db = load_db()
            user, workspace = self._get_authenticated_user(db)
            if path == "/api/auth/me":
                if not user:
                    self._send_json(401, {"error": "Not authenticated"})
                    return
                self._send_json(200, {"user": {"id": user["id"], "email": user["email"]}})
                return

            if not user or not workspace:
                self._send_json(401, {"error": "Authentication required"})
                return

            if path == "/api/state":
                self._send_json(200, _build_hydrated_state(user, workspace))
                return

            if path == "/api/reports/export":
                state = _build_hydrated_state(user, workspace)
                report = {
                    "generatedAt": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                    "student": state["profile"],
                    "readinessScore": state["dashboard"]["readinessScore"],
                    "status": state["dashboard"]["statusLabel"],
                    "componentScores": state["dashboard"]["componentScores"],
                    "codingSummary": {
                        "uniqueAttempted": state["coding"]["uniqueAttempted"],
                        "uniqueSolved": state["coding"]["uniqueSolved"],
                        "successRate": state["coding"]["overallSuccessRate"],
                        "weakTopics": state["coding"]["weakTopics"],
                        "strongTopics": state["coding"]["strongTopics"],
                    },
                    "aptitudeSummary": {
                        "totalAttempts": state["aptitude"]["totalAttempts"],
                        "overallAccuracy": state["aptitude"]["overallAccuracy"],
                        "weakTopics": state["aptitude"]["weakTopics"],
                    },
                    "jobReadiness": state["jobReadiness"],
                    "mockInterviewsCount": len(state["mockInterviews"]),
                    "projectsCount": len(state["projects"]),
                }
                body = json.dumps(report, indent=2).encode("utf-8")
                self.send_response(200)
                self.send_header("Content-Type", "application/json; charset=utf-8")
                self.send_header("Content-Disposition", 'attachment; filename="placement-pulse-report.json"')
                self.send_header("Content-Length", str(len(body)))
                self.end_headers()
                self.wfile.write(body)
                return

            self._send_json(404, {"error": "Endpoint not found"})
            return

        # Serve static frontend
        self._serve_static(path)

    def do_POST(self) -> None:
        parsed = urllib.parse.urlparse(self.path)
        path = parsed.path
        try:
            body = self._read_json_body()
        except Exception:
            self._send_json(400, {"error": "Invalid JSON body"})
            return

        db = load_db()

        if path == "/api/auth/register":
            email = str(body.get("email") or "").strip().lower()
            password = str(body.get("password") or "")
            full_name = str(body.get("fullName") or "").strip()
            if not email or "@" not in email or len(password) < 6 or not full_name:
                self._send_json(400, {"error": "Provide a valid full name, email, and password (min 6 chars)."})
                return
            if get_user_by_email(db, email):
                self._send_json(409, {"error": "An account with this email already exists."})
                return

            pw_obj = hash_password(password)
            uid = generate_id("user")
            user = {
                "id": uid,
                "email": email,
                "passwordHash": pw_obj["hash"],
                "passwordSalt": pw_obj["salt"],
                "createdAt": datetime.now().strftime("%Y-%m-%d"),
                "isDemoAccount": False,
            }
            profile = {
                "fullName": full_name,
                "email": email,
                "college": str(body.get("college") or "Your Institution"),
                "degree": str(body.get("degree") or "B.Tech"),
                "department": str(body.get("department") or "Computer Science"),
                "graduationYear": int(body.get("graduationYear") or 2027),
                "currentAcademicYear": str(body.get("currentAcademicYear") or "3rd Year"),
                "targetJobRole": str(body.get("targetJobRole") or "Software Developer"),
                "preferredCompanies": body.get("preferredCompanies") or [],
                "careerGoals": str(body.get("careerGoals") or "Become placement-ready for software roles."),
                "technicalInterests": body.get("technicalInterests") or ["Algorithms", "Web Engineering"],
                "programmingLanguages": body.get("programmingLanguages") or ["Python"],
                "existingTechnicalSkills": body.get("existingTechnicalSkills") or [{"name": "Programming Fundamentals", "level": 60}],
                "preferredLearningMethods": body.get("preferredLearningMethods") or ["Hands-on Projects", "Online Courses"],
            }
            db["users"][uid] = user
            db["workspaces"][uid] = create_empty_user_workspace(profile)
            save_db(db)
            token = create_session_token(uid, email)
            self._send_json(
                201,
                {"token": token, "state": _build_hydrated_state(user, db["workspaces"][uid])},
                {"Set-Cookie": f"pp_session={token}; Path=/; HttpOnly; SameSite=Lax"},
            )
            return

        if path == "/api/auth/login":
            email = str(body.get("email") or "").strip().lower()
            password = str(body.get("password") or "")
            user = get_user_by_email(db, email)
            if not user or not verify_password(password, user["passwordSalt"], user["passwordHash"]):
                self._send_json(401, {"error": "Invalid email or password."})
                return
            token = create_session_token(user["id"], user["email"])
            ws = db["workspaces"][user["id"]]
            self._send_json(
                200,
                {"token": token, "state": _build_hydrated_state(user, ws)},
                {"Set-Cookie": f"pp_session={token}; Path=/; HttpOnly; SameSite=Lax"},
            )
            return

        if path == "/api/auth/demo":
            demo_key = str(body.get("profile") or "aarav").lower()
            uid = "user_priya" if "priya" in demo_key else "user_aarav"
            user = db["users"].get(uid)
            ws = db["workspaces"].get(uid)
            if not user or not ws:
                self._send_json(404, {"error": "Demo profile unavailable"})
                return
            token = create_session_token(user["id"], user["email"])
            self._send_json(
                200,
                {"token": token, "state": _build_hydrated_state(user, ws)},
                {"Set-Cookie": f"pp_session={token}; Path=/; HttpOnly; SameSite=Lax"},
            )
            return

        if path == "/api/auth/logout":
            self._send_json(
                200,
                {"ok": True},
                {"Set-Cookie": "pp_session=; Path=/; Max-Age=0; HttpOnly; SameSite=Lax"},
            )
            return

        # Authenticated routes below
        user, workspace = self._get_authenticated_user(db)
        if not user or not workspace:
            self._send_json(401, {"error": "Authentication required"})
            return

        if path == "/api/platforms/identify":
            url = str(body.get("url") or "").strip()
            if not url:
                self._send_json(400, {"error": "Please enter a website URL."})
                return
            self._send_json(200, identify_platform(url))
            return

        if path == "/api/platforms/connect":
            url = str(body.get("url") or "").strip()
            if not url:
                self._send_json(400, {"error": "Website URL is required."})
                return
            detected = identify_platform(url)
            category = str(body.get("category") or detected["suggestedCategory"])
            username = str(body.get("username") or "").strip()
            profile_url = str(body.get("profileUrl") or detected["cleanedUrl"]).strip()
            auth_mode = str(body.get("authMode") or "demo")  # demo | public_api | manual
            custom_name = str(body.get("name") or detected["name"]).strip()

            conn = {
                "id": generate_id("conn"),
                "platformId": detected["platformId"],
                "name": custom_name,
                "url": detected["url"],
                "profileUrl": profile_url,
                "category": category,
                "logoKey": detected["logoKey"],
                "username": username or "student",
                "status": "Disconnected",
                "connectionType": "Pending",
                "isDemo": auth_mode == "demo",
                "lastSync": None,
                "requestedPermissions": detected["requestedPermissions"],
                "importedSummary": "",
                "importedData": {},
            }
            sync_result = execute_platform_sync(conn, mode=auth_mode)
            conn["status"] = sync_result["status"]
            conn["connectionType"] = sync_result["connectionType"]
            conn["isDemo"] = sync_result["isDemo"]
            conn["lastSync"] = sync_result["lastSync"]
            conn["importedSummary"] = sync_result["importedSummary"]
            conn["importedData"] = sync_result["importedData"]

            workspace.setdefault("connectedPlatforms", []).append(conn)
            for p in sync_result.get("codingProblems", []):
                workspace.setdefault("codingProblems", []).append(p)
            for a in sync_result.get("aptitudeAttempts", []):
                workspace.setdefault("aptitudeAttempts", []).append(a)
            for proj in sync_result.get("projects", []):
                proj_obj = {
                    "id": generate_id("proj"),
                    **proj,
                    "evaluation": evaluate_project(proj, workspace["profile"]["targetJobRole"]),
                }
                workspace.setdefault("projects", []).append(proj_obj)

            _record_activity(workspace, "platform", f"Connected {custom_name}", f"Status: {conn['status']} ({category})")
            summary = compute_dashboard_summary(workspace)
            _append_readiness_snapshot(workspace, summary)
            save_db(db)
            self._send_json(201, {"connection": conn, "state": _build_hydrated_state(user, workspace)})
            return

        sync_match = re.fullmatch(r"/api/platforms/([^/]+)/sync", path)
        if sync_match:
            cid = sync_match.group(1)
            conn = next((c for c in workspace.get("connectedPlatforms", []) if c["id"] == cid), None)
            if not conn:
                self._send_json(404, {"error": "Platform connection not found"})
                return
            mode = str(body.get("mode") or ("public_api" if conn.get("connectionType", "").endswith("API") and not conn.get("isDemo") else ("manual" if conn.get("status") == "Manual Data Required" else "demo")))
            res = execute_platform_sync(conn, mode=mode)
            conn["status"] = res["status"]
            conn["connectionType"] = res["connectionType"]
            conn["isDemo"] = res["isDemo"]
            conn["lastSync"] = res["lastSync"]
            conn["importedSummary"] = res["importedSummary"]
            conn["importedData"] = res["importedData"]

            existing_titles = {(p["title"], p["platform"]) for p in workspace.get("codingProblems", [])}
            for p in res.get("codingProblems", []):
                if (p["title"], p["platform"]) not in existing_titles:
                    workspace.setdefault("codingProblems", []).append(p)
            for a in res.get("aptitudeAttempts", []):
                workspace.setdefault("aptitudeAttempts", []).append(a)

            _record_activity(workspace, "platform", f"Synchronised {conn['name']}", res["importedSummary"])
            save_db(db)
            self._send_json(200, {"connection": conn, "state": _build_hydrated_state(user, workspace)})
            return

        disc_match = re.fullmatch(r"/api/platforms/([^/]+)/disconnect", path)
        if disc_match:
            cid = disc_match.group(1)
            conn = next((c for c in workspace.get("connectedPlatforms", []) if c["id"] == cid), None)
            if not conn:
                self._send_json(404, {"error": "Connection not found"})
                return
            conn["status"] = "Disconnected"
            _record_activity(workspace, "platform", f"Disconnected {conn['name']}", "Access revoked by student")
            save_db(db)
            self._send_json(200, {"state": _build_hydrated_state(user, workspace)})
            return

        if path == "/api/coding/problems":
            title = str(body.get("title") or "").strip()
            raw_topic = str(body.get("rawTopic") or body.get("subtopic") or "Basic Problem Solving").strip()
            if not title:
                self._send_json(400, {"error": "Problem title is required."})
                return
            cat, sub = resolve_canonical_topic(raw_topic)
            if body.get("category"):
                cat = str(body["category"])
            if body.get("subtopic"):
                sub = str(body["subtopic"])
            prob = {
                "id": generate_id("prob"),
                "title": title,
                "canonicalKey": re.sub(r"[^a-z0-9]+", "-", title.lower()).strip("-"),
                "platform": str(body.get("platform") or "Manual Entry"),
                "rawTopic": raw_topic,
                "category": cat,
                "subtopic": sub,
                "difficulty": str(body.get("difficulty") or "Medium"),
                "status": str(body.get("status") or "Solved"),
                "attempts": int(body.get("attempts") or 1),
                "accuracy": float(body["accuracy"]) if body.get("accuracy") not in (None, "") else None,
                "timeMinutes": float(body["timeMinutes"]) if body.get("timeMinutes") not in (None, "") else None,
                "lastPracticed": str(body.get("lastPracticed") or datetime.now().strftime("%Y-%m-%d"))[:10],
                "isDemo": False,
            }
            workspace.setdefault("codingProblems", []).append(prob)
            _record_activity(workspace, "coding", f"{prob['status']} '{title}' ({prob['platform']})", f"{cat} · {sub}")
            _append_readiness_snapshot(workspace, compute_dashboard_summary(workspace))
            save_db(db)
            self._send_json(201, {"problem": prob, "state": _build_hydrated_state(user, workspace)})
            return

        if path == "/api/coding/import":
            raw_data = str(body.get("data") or "")
            plat = str(body.get("platform") or "Manual Import")
            try:
                imported = parse_imported_coding_data(raw_data, default_platform=plat)
            except Exception as exc:
                self._send_json(400, {"error": f"Could not parse CSV/JSON: {exc}"})
                return
            if not imported:
                self._send_json(400, {"error": "No valid coding problem rows found in imported data."})
                return
            workspace.setdefault("codingProblems", []).extend(imported)
            _record_activity(workspace, "coding", f"Imported {len(imported)} coding problems", f"Source: {plat}")
            _append_readiness_snapshot(workspace, compute_dashboard_summary(workspace))
            save_db(db)
            self._send_json(201, {"importedCount": len(imported), "state": _build_hydrated_state(user, workspace)})
            return

        if path == "/api/aptitude/attempts":
            topic = str(body.get("topic") or "").strip()
            if not topic:
                self._send_json(400, {"error": "Topic is required."})
                return
            score = float(body.get("score") or 0)
            total = max(1.0, float(body.get("total") or 20))
            acc = float(body["accuracy"]) if body.get("accuracy") not in (None, "") else round((score / total) * 100, 1)
            att = {
                "id": generate_id("apt"),
                "platform": str(body.get("platform") or "IndiaBIX"),
                "section": str(body.get("section") or "Quantitative Aptitude"),
                "topic": topic,
                "score": score,
                "total": total,
                "accuracy": acc,
                "timeTakenMinutes": float(body["timeTakenMinutes"]) if body.get("timeTakenMinutes") not in (None, "") else None,
                "date": str(body.get("date") or datetime.now().strftime("%Y-%m-%d"))[:10],
                "source": "Manual Entry",
            }
            workspace.setdefault("aptitudeAttempts", []).append(att)
            _record_activity(workspace, "aptitude", f"Logged {att['platform']} {topic} test", f"Accuracy: {acc}%")
            _append_readiness_snapshot(workspace, compute_dashboard_summary(workspace))
            save_db(db)
            self._send_json(201, {"attempt": att, "state": _build_hydrated_state(user, workspace)})
            return

        if path == "/api/aptitude/import":
            raw_data = str(body.get("data") or "")
            plat = str(body.get("platform") or "IndiaBIX")
            try:
                imported = parse_imported_aptitude_data(raw_data, default_platform=plat)
            except Exception as exc:
                self._send_json(400, {"error": f"Could not parse aptitude CSV/JSON: {exc}"})
                return
            if not imported:
                self._send_json(400, {"error": "No valid aptitude rows found."})
                return
            workspace.setdefault("aptitudeAttempts", []).extend(imported)
            _record_activity(workspace, "aptitude", f"Imported {len(imported)} aptitude test logs", f"Platform: {plat}")
            _append_readiness_snapshot(workspace, compute_dashboard_summary(workspace))
            save_db(db)
            self._send_json(201, {"importedCount": len(imported), "state": _build_hydrated_state(user, workspace)})
            return

        if path == "/api/interviews/questions":
            mode = str(body.get("mode") or "Technical")
            coding = compute_coding_analytics(workspace)
            weak_names = [w["category"] for w in coding["weakTopics"]]
            questions = generate_interview_questions(mode, workspace["profile"]["targetJobRole"], weak_names)
            self._send_json(200, {"mode": mode, "questions": questions})
            return

        if path == "/api/interviews/evaluate":
            mode = str(body.get("mode") or "Technical")
            qa_pairs = body.get("qa") or []
            if not isinstance(qa_pairs, list) or not qa_pairs:
                self._send_json(400, {"error": "Provide interview question-answer pairs."})
                return
            result = evaluate_mock_interview(mode, workspace["profile"]["targetJobRole"], qa_pairs)
            record = {"id": generate_id("int"), **result}
            workspace.setdefault("mockInterviews", []).append(record)
            _record_activity(workspace, "interview", f"Completed {mode} AI Mock Interview", f"Overall Score: {record['overallScore']}/100")
            _append_readiness_snapshot(workspace, compute_dashboard_summary(workspace))
            save_db(db)
            self._send_json(201, {"interview": record, "state": _build_hydrated_state(user, workspace)})
            return

        if path == "/api/projects":
            name = str(body.get("name") or "").strip()
            if not name:
                self._send_json(400, {"error": "Project name is required."})
                return
            proj_data = {
                "name": name,
                "description": str(body.get("description") or "").strip(),
                "repoUrl": str(body.get("repoUrl") or "").strip(),
                "platform": str(body.get("platform") or "GitHub"),
                "languages": [s.strip() for s in body.get("languages", []) if str(s).strip()],
                "frameworks": [s.strip() for s in body.get("frameworks", []) if str(s).strip()],
                "tools": [s.strip() for s in body.get("tools", []) if str(s).strip()],
                "technologies": [s.strip() for s in body.get("technologies", []) if str(s).strip()],
                "status": str(body.get("status") or "In Progress"),
                "contributions": int(body.get("contributions") or 1),
                "hasReadme": bool(body.get("hasReadme", True)),
                "hasTests": bool(body.get("hasTests", False)),
                "deployedUrl": str(body.get("deployedUrl") or "").strip(),
                "isDemo": False,
            }
            proj = {
                "id": generate_id("proj"),
                **proj_data,
                "evaluation": evaluate_project(proj_data, workspace["profile"]["targetJobRole"]),
            }
            workspace.setdefault("projects", []).append(proj)
            _record_activity(workspace, "project", f"Added & evaluated '{name}'", f"AI Evaluation: {proj['evaluation']['score']}/100")
            _append_readiness_snapshot(workspace, compute_dashboard_summary(workspace))
            save_db(db)
            self._send_json(201, {"project": proj, "state": _build_hydrated_state(user, workspace)})
            return

        eval_proj_match = re.fullmatch(r"/api/projects/([^/]+)/evaluate", path)
        if eval_proj_match:
            pid = eval_proj_match.group(1)
            proj = next((p for p in workspace.get("projects", []) if p["id"] == pid), None)
            if not proj:
                self._send_json(404, {"error": "Project not found"})
                return
            proj["evaluation"] = evaluate_project(proj, workspace["profile"]["targetJobRole"])
            save_db(db)
            self._send_json(200, {"project": proj, "state": _build_hydrated_state(user, workspace)})
            return

        if path == "/api/goals":
            title = str(body.get("title") or "").strip()
            if not title:
                self._send_json(400, {"error": "Goal title is required."})
                return
            goal = {
                "id": generate_id("goal"),
                "title": title,
                "cadence": str(body.get("cadence") or "Daily"),
                "category": str(body.get("category") or "Coding Goals"),
                "completed": False,
                "dueDate": str(body.get("dueDate") or datetime.now().strftime("%Y-%m-%d")),
            }
            workspace.setdefault("goals", []).append(goal)
            _record_activity(workspace, "goal", f"Added {goal['cadence']} goal", title)
            save_db(db)
            self._send_json(201, {"goal": goal, "state": _build_hydrated_state(user, workspace)})
            return

        if path == "/api/rescue/generate":
            plan = generate_rescue_plan(workspace)
            workspace["rescuePlan"] = plan
            _record_activity(workspace, "rescue", "Generated 7-Day Placement Rescue Plan", f"Focus: {plan['detectedWeakness']}")
            save_db(db)
            self._send_json(201, {"rescuePlan": plan, "state": _build_hydrated_state(user, workspace)})
            return

        if path == "/api/recommendations/feedback":
            rec_id = str(body.get("id") or "").strip()
            if not rec_id:
                self._send_json(400, {"error": "Recommendation ID is required."})
                return
            rec_states = workspace.setdefault("recommendationStates", {})
            cur = rec_states.get(rec_id, {})
            for key in ("feedback", "status", "saved", "hidden", "interested"):
                if key in body:
                    cur[key] = body[key]
            rec_states[rec_id] = cur
            save_db(db)
            self._send_json(200, {"state": _build_hydrated_state(user, workspace)})
            return

        self._send_json(404, {"error": "Endpoint not found"})

    def do_PUT(self) -> None:
        parsed = urllib.parse.urlparse(self.path)
        path = parsed.path
        try:
            body = self._read_json_body()
        except Exception:
            self._send_json(400, {"error": "Invalid JSON body"})
            return

        db = load_db()
        user, workspace = self._get_authenticated_user(db)
        if not user or not workspace:
            self._send_json(401, {"error": "Authentication required"})
            return

        if path == "/api/profile":
            profile = workspace["profile"]
            old_role = profile.get("targetJobRole")
            for field in (
                "fullName",
                "email",
                "college",
                "degree",
                "department",
                "graduationYear",
                "currentAcademicYear",
                "targetJobRole",
                "preferredCompanies",
                "careerGoals",
                "technicalInterests",
                "programmingLanguages",
                "existingTechnicalSkills",
                "preferredLearningMethods",
            ):
                if field in body:
                    profile[field] = body[field]

            # Re-evaluate projects & update snapshots if target role changed
            for proj in workspace.get("projects", []):
                proj["evaluation"] = evaluate_project(proj, profile["targetJobRole"])
            if old_role != profile.get("targetJobRole"):
                _record_activity(workspace, "profile", "Updated Target Job Role", f"Changed from {old_role} to {profile.get('targetJobRole')}")
            else:
                _record_activity(workspace, "profile", "Updated Student Profile", f"Role: {profile.get('targetJobRole')}")
            _append_readiness_snapshot(workspace, compute_dashboard_summary(workspace))
            save_db(db)
            self._send_json(200, {"state": _build_hydrated_state(user, workspace)})
            return

        if path == "/api/job-readiness/custom":
            jd_text = str(body.get("jobDescription") or "")
            manual_skills = body.get("manualSkills")
            if manual_skills is None and jd_text:
                manual_skills = extract_skills_from_jd(jd_text)
            workspace["customJobRole"] = {
                "roleName": str(body.get("roleName") or "Custom Role"),
                "jobDescription": jd_text,
                "manualSkills": manual_skills or [],
            }
            if body.get("activateCustomRole"):
                workspace["profile"]["targetJobRole"] = "Custom Role"
            _record_activity(workspace, "readiness", "Updated Custom Job Requirements", workspace["customJobRole"]["roleName"])
            save_db(db)
            self._send_json(200, {"state": _build_hydrated_state(user, workspace)})
            return

        course_match = re.fullmatch(r"/api/courses/([^/]+)/status", path)
        if course_match:
            cid = course_match.group(1)
            c_states = workspace.setdefault("courseStates", {})
            cur = c_states.get(cid, {})
            if "status" in body:
                cur["status"] = str(body["status"])
            if "saved" in body:
                cur["saved"] = bool(body["saved"])
            c_states[cid] = cur
            _record_activity(workspace, "learning", f"Updated course status ({cur.get('status', 'Saved')})", f"Course ID: {cid}")
            save_db(db)
            self._send_json(200, {"state": _build_hydrated_state(user, workspace)})
            return

        self._send_json(404, {"error": "Endpoint not found"})

    def do_PATCH(self) -> None:
        parsed = urllib.parse.urlparse(self.path)
        path = parsed.path
        try:
            body = self._read_json_body()
        except Exception:
            self._send_json(400, {"error": "Invalid JSON body"})
            return

        db = load_db()
        user, workspace = self._get_authenticated_user(db)
        if not user or not workspace:
            self._send_json(401, {"error": "Authentication required"})
            return

        goal_match = re.fullmatch(r"/api/goals/([^/]+)", path)
        if goal_match:
            gid = goal_match.group(1)
            goal = next((g for g in workspace.get("goals", []) if g["id"] == gid), None)
            if not goal:
                self._send_json(404, {"error": "Goal not found"})
                return
            if "completed" in body:
                was = bool(goal.get("completed"))
                now_val = bool(body["completed"])
                goal["completed"] = now_val
                if not was and now_val:
                    workspace["streakDays"] = int(workspace.get("streakDays", 0)) + 1
                    _record_activity(workspace, "goal", f"Completed goal: {goal['title']}", f"{goal['cadence']} target")
            save_db(db)
            self._send_json(200, {"state": _build_hydrated_state(user, workspace)})
            return

        rescue_day_match = re.fullmatch(r"/api/rescue/days/(\d+)", path)
        if rescue_day_match:
            day_num = int(rescue_day_match.group(1))
            plan = workspace.get("rescuePlan")
            if not plan:
                self._send_json(404, {"error": "No active rescue plan"})
                return
            for d in plan.get("days", []):
                if int(d["day"]) == day_num:
                    d["completed"] = bool(body.get("completed", not d.get("completed")))
            done = sum(1 for d in plan.get("days", []) if d.get("completed"))
            plan["completionPercent"] = round(done / max(1, len(plan.get("days", []))) * 100)
            save_db(db)
            self._send_json(200, {"state": _build_hydrated_state(user, workspace)})
            return

        self._send_json(404, {"error": "Endpoint not found"})

    def do_DELETE(self) -> None:
        parsed = urllib.parse.urlparse(self.path)
        path = parsed.path
        db = load_db()
        user, workspace = self._get_authenticated_user(db)
        if not user or not workspace:
            self._send_json(401, {"error": "Authentication required"})
            return

        plat_match = re.fullmatch(r"/api/platforms/([^/]+)", path)
        if plat_match:
            cid = plat_match.group(1)
            workspace["connectedPlatforms"] = [c for c in workspace.get("connectedPlatforms", []) if c["id"] != cid]
            save_db(db)
            self._send_json(200, {"state": _build_hydrated_state(user, workspace)})
            return

        goal_match = re.fullmatch(r"/api/goals/([^/]+)", path)
        if goal_match:
            gid = goal_match.group(1)
            workspace["goals"] = [g for g in workspace.get("goals", []) if g["id"] != gid]
            save_db(db)
            self._send_json(200, {"state": _build_hydrated_state(user, workspace)})
            return

        self._send_json(404, {"error": "Endpoint not found"})

    def _serve_static(self, raw_path: str) -> None:
        clean = raw_path.split("?", 1)[0].lstrip("/")
        if not clean:
            clean = "index.html"
        target = (FRONTEND_DIR / clean).resolve()
        if not str(target).startswith(str(FRONTEND_DIR.resolve())) or not target.is_file():
            target = FRONTEND_DIR / "index.html"
        if not target.is_file():
            self._send_json(404, {"error": "Frontend files missing"})
            return
        mime, _ = mimetypes.guess_type(str(target))
        data = target.read_bytes()
        self.send_response(200)
        self.send_header("Content-Type", f"{mime or 'application/octet-stream'}; charset=utf-8" if (mime or "").startswith("text/") or mime == "application/javascript" else (mime or "application/octet-stream"))
        self.send_header("Content-Length", str(len(data)))
        self.send_header("Cache-Control", "no-cache")
        self.end_headers()
        self.wfile.write(data)


def run_server() -> None:
    load_db()  # Ensure seeded database exists on startup
    server = ThreadingHTTPServer((HOST, PORT), PlacementPulseHandler)
    print(f"Placement Pulse server running at http://{HOST}:{PORT}", flush=True)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()


if __name__ == "__main__":
    run_server()
