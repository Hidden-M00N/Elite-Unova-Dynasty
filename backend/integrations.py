"""Universal external platform detection, authorisation consent, public API sync, demo sync, and CSV/JSON import."""

from __future__ import annotations

import csv
import io
import json
import re
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime
from typing import Any

from .catalog import PLATFORM_CATALOG
from .db import generate_id
from .taxonomy import resolve_canonical_topic


def _extract_domain(raw_url: str) -> tuple[str, str]:
    url = raw_url.strip()
    if not url.startswith(("http://", "https://")):
        url = "https://" + url
    parsed = urllib.parse.urlparse(url)
    host = (parsed.netloc or parsed.path).lower().strip()
    host = host.split("@")[-1].split(":")[0]
    if host.startswith("www."):
        host = host[4:]
    normalized_url = f"{parsed.scheme}://{parsed.netloc}{parsed.path}".rstrip("/")
    return host, normalized_url or f"https://{host}"


def identify_platform(raw_url: str) -> dict[str, Any]:
    """Identify a website from its URL or prepare a clean custom website descriptor."""
    host, clean_url = _extract_domain(raw_url)
    for pid, meta in PLATFORM_CATALOG.items():
        dom = str(meta["domain"]).lower().lstrip("www.")
        if host == dom or host.endswith("." + dom) or dom in host:
            return {
                "recognized": True,
                "platformId": pid,
                "name": meta["name"],
                "domain": host,
                "url": meta["url"],
                "suggestedCategory": meta["category"],
                "logoKey": meta["logoKey"],
                "integrationMode": meta["integrationMode"],
                "supportsPublicApi": meta["supportsPublicApi"],
                "oauthLabel": meta["oauthLabel"],
                "requestedPermissions": meta["requestedPermissions"],
                "cleanedUrl": clean_url,
            }

    # Custom / unrecognized preparation site
    base_name = host.split(".")[0].replace("-", " ").replace("_", " ").title() if host else "Custom Platform"
    return {
        "recognized": False,
        "platformId": f"custom_{re.sub(r'[^a-z0-9]+', '_', host)}",
        "name": base_name or "Custom Website",
        "domain": host,
        "url": clean_url,
        "suggestedCategory": "Learning Platforms",
        "logoKey": "custom",
        "integrationMode": "manual",
        "supportsPublicApi": False,
        "oauthLabel": "Manual Import / Demo Tracking (No official OAuth integration detected for this domain)",
        "requestedPermissions": [
            "Store your profile URL and handle locally in Placement Pulse",
            "Import manually entered or CSV/JSON preparation logs from this website",
        ],
        "cleanedUrl": clean_url,
    }


def _fetch_json(url: str, timeout: int = 4) -> Any:
    req = urllib.request.Request(
        url,
        headers={"User-Agent": "PlacementPulse/1.0 (+https://localhost)"},
    )
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return json.loads(resp.read().decode("utf-8"))


def _sync_github_public(username: str) -> dict[str, Any]:
    clean_user = username.strip().lstrip("@").split("/")[-1]
    repos = _fetch_json(f"https://api.github.com/users/{urllib.parse.quote(clean_user)}/repos?per_page=8&sort=updated")
    if not isinstance(repos, list):
        raise ValueError("Unexpected response from GitHub API")
    imported_projects = []
    for r in repos[:5]:
        lang = r.get("language")
        imported_projects.append(
            {
                "name": r.get("name") or "Repository",
                "description": r.get("description") or "Imported from GitHub public repository.",
                "repoUrl": r.get("html_url") or "",
                "platform": "GitHub",
                "languages": [lang] if lang else [],
                "frameworks": [],
                "tools": ["Git"],
                "technologies": [lang] if lang else [],
                "status": "Completed" if not r.get("archived") else "Archived",
                "contributions": max(1, int(r.get("stargazers_count", 0)) + int(r.get("forks_count", 0)) + 5),
                "hasReadme": True,
                "hasTests": False,
                "deployedUrl": r.get("homepage") or "",
                "isDemo": False,
            }
        )
    return {
        "summary": f"Synced {len(imported_projects)} public repositories from GitHub API",
        "importedData": {"reposCount": len(repos), "username": clean_user, "source": "GitHub Public REST API"},
        "projects": imported_projects,
    }


def _sync_codeforces_public(username: str) -> dict[str, Any]:
    clean_user = username.strip().split("/")[-1]
    info = _fetch_json(f"https://codeforces.com/api/user.info?handles={urllib.parse.quote(clean_user)}")
    status = _fetch_json(f"https://codeforces.com/api/user.status?handle={urllib.parse.quote(clean_user)}&from=1&count=25")
    if info.get("status") != "OK":
        raise ValueError(info.get("comment") or "Codeforces handle lookup failed")
    user_obj = info["result"][0]
    submissions = status.get("result", []) if status.get("status") == "OK" else []
    problems = []
    seen = set()
    for sub in submissions:
        prob = sub.get("problem", {})
        title = prob.get("name", "CF Problem")
        if title in seen:
            continue
        seen.add(title)
        tags = prob.get("tags", []) or ["implementation"]
        raw_topic = tags[0]
        cat, subtopic = resolve_canonical_topic(raw_topic)
        verdict = sub.get("verdict") == "OK"
        rating = prob.get("rating") or 1100
        diff = "Easy" if rating <= 1100 else ("Hard" if rating >= 1700 else "Medium")
        dt = datetime.fromtimestamp(sub.get("creationTimeSeconds", datetime.now().timestamp())).strftime("%Y-%m-%d")
        problems.append(
            {
                "id": generate_id("cf"),
                "title": title,
                "canonicalKey": re.sub(r"[^a-z0-9]+", "-", title.lower()).strip("-"),
                "platform": "Codeforces",
                "rawTopic": raw_topic,
                "category": cat,
                "subtopic": subtopic,
                "difficulty": diff,
                "status": "Solved" if verdict else "Attempted",
                "attempts": 1,
                "accuracy": 100 if verdict else 40,
                "timeMinutes": None,
                "lastPracticed": dt,
                "isDemo": False,
            }
        )
    return {
        "summary": f"Synced Codeforces handle '{clean_user}' (Rating: {user_obj.get('rating', 'Unrated')}) · {len(problems)} problems",
        "importedData": {"rating": user_obj.get("rating"), "rank": user_obj.get("rank"), "problems": len(problems), "source": "Codeforces Public API"},
        "codingProblems": problems,
    }


def _demo_payload_for_platform(platform_id: str, name: str, category: str, username: str) -> dict[str, Any]:
    """Generate clearly labelled demonstration data when user authorises a Demo Connection."""
    today = datetime.now().strftime("%Y-%m-%d")
    if category == "Coding Platforms" or platform_id in ("leetcode", "geeksforgeeks", "codeforces", "codechef", "hackerrank", "hackerearth"):
        sample_problems = [
            ("Rotting Oranges", "Breadth-First Search", "Medium", "Solved", 80, 22),
            ("House Robber", "Dynamic Programming", "Medium", "Solved", 90, 19),
            ("Range Sum Query - Mutable", "Segment Tree", "Hard", "Attempted", 35, 44),
            ("Bitwise AND of Numbers Range", "Bit Manipulation", "Medium", "Solved", 85, 16),
        ]
        problems = []
        for title, raw_topic, diff, st, acc, mins in sample_problems:
            cat, sub = resolve_canonical_topic(raw_topic)
            problems.append(
                {
                    "id": generate_id("demo_p"),
                    "title": title,
                    "canonicalKey": re.sub(r"[^a-z0-9]+", "-", title.lower()).strip("-"),
                    "platform": name,
                    "rawTopic": raw_topic,
                    "category": cat,
                    "subtopic": sub,
                    "difficulty": diff,
                    "status": st,
                    "attempts": 1 if st == "Solved" else 3,
                    "accuracy": acc,
                    "timeMinutes": mins,
                    "lastPracticed": today,
                    "isDemo": True,
                }
            )
        return {
            "summary": f"Demo Sync: Imported {len(problems)} sample {name} problems for '{username or 'student'}'",
            "importedData": {"username": username, "problemsImported": len(problems), "demo": True},
            "codingProblems": problems,
        }
    if category == "Aptitude Platforms":
        return {
            "summary": f"Demo Sync: Imported 2 sample {name} aptitude tests",
            "importedData": {"username": username, "testsImported": 2, "demo": True},
            "aptitudeAttempts": [
                {
                    "id": generate_id("apt_demo"),
                    "platform": name,
                    "section": "Quantitative Aptitude",
                    "topic": "Profit and Loss",
                    "score": 15,
                    "total": 20,
                    "accuracy": 75.0,
                    "timeTakenMinutes": 19,
                    "date": today,
                    "source": "Demo Sync",
                }
            ],
        }
    if category == "Project Hosting Platforms":
        return {
            "summary": f"Demo Sync: Imported 1 sample repository from {name}",
            "importedData": {"username": username, "repos": 1, "demo": True},
            "projects": [
                {
                    "name": f"{name} Portfolio Microservice",
                    "description": f"Demo synced project from {name} showcasing REST API endpoints and structured logging.",
                    "repoUrl": f"https://{name.lower()}.com/{username or 'student'}/portfolio-service",
                    "platform": name,
                    "languages": ["Python"],
                    "frameworks": ["FastAPI"],
                    "tools": ["Git", "Docker"],
                    "technologies": ["REST APIs", "Testing"],
                    "status": "In Progress",
                    "contributions": 14,
                    "hasReadme": True,
                    "hasTests": True,
                    "deployedUrl": "",
                    "isDemo": True,
                }
            ],
        }
    return {
        "summary": f"Demo Sync: Connected {name} ({category}) for demonstration tracking",
        "importedData": {"username": username, "category": category, "demo": True},
    }


def execute_platform_sync(conn: dict[str, Any], mode: str = "auto") -> dict[str, Any]:
    """Run public API sync, demo sync, or manual status check honestly."""
    pid = str(conn.get("platformId") or "")
    name = str(conn.get("name") or "Platform")
    category = str(conn.get("category") or "Learning Platforms")
    username = str(conn.get("username") or "").strip()
    now_iso = datetime.now().strftime("%Y-%m-%dT%H:%M:%S")

    if mode == "manual":
        return {
            "status": "Manual Data Required",
            "connectionType": "Manual Import",
            "isDemo": False,
            "lastSync": now_iso,
            "importedSummary": f"Manual tracking active for {name}. Use Import CSV/JSON or manual forms to add data.",
            "importedData": {"mode": "manual", "username": username},
            "codingProblems": [],
            "aptitudeAttempts": [],
            "projects": [],
        }

    if mode == "public_api":
        try:
            if pid == "github" and username:
                res = _sync_github_public(username)
                return {
                    "status": "Connected",
                    "connectionType": "GitHub Public REST API",
                    "isDemo": False,
                    "lastSync": now_iso,
                    "importedSummary": res["summary"],
                    "importedData": res["importedData"],
                    "projects": res.get("projects", []),
                    "codingProblems": [],
                    "aptitudeAttempts": [],
                }
            if pid == "codeforces" and username:
                res = _sync_codeforces_public(username)
                return {
                    "status": "Connected",
                    "connectionType": "Codeforces Public API",
                    "isDemo": False,
                    "lastSync": now_iso,
                    "importedSummary": res["summary"],
                    "importedData": res["importedData"],
                    "codingProblems": res.get("codingProblems", []),
                    "aptitudeAttempts": [],
                    "projects": [],
                }
            raise ValueError(f"Live public API sync requires a supported platform (GitHub/Codeforces) and valid username.")
        except Exception as exc:
            return {
                "status": "Sync Failed",
                "connectionType": "Public API Error",
                "isDemo": False,
                "lastSync": now_iso,
                "importedSummary": f"Public API sync failed ({exc}). You may switch to Demo Connection or Manual Import.",
                "importedData": {"error": str(exc)},
                "codingProblems": [],
                "aptitudeAttempts": [],
                "projects": [],
            }

    # Demo mode (or auto fallback for demo connections)
    demo = _demo_payload_for_platform(pid, name, category, username)
    return {
        "status": "Connected (Demo)",
        "connectionType": "Simulated Demo Sync",
        "isDemo": True,
        "lastSync": now_iso,
        "importedSummary": demo["summary"],
        "importedData": demo["importedData"],
        "codingProblems": demo.get("codingProblems", []),
        "aptitudeAttempts": demo.get("aptitudeAttempts", []),
        "projects": demo.get("projects", []),
    }


def parse_imported_coding_data(raw_text: str, default_platform: str = "Manual Import") -> list[dict[str, Any]]:
    """Parse CSV or JSON coding problem records into canonical tracker rows."""
    text = raw_text.strip()
    if not text:
        return []

    rows: list[dict[str, Any]] = []
    if text.startswith("[") or text.startswith("{"):
        parsed = json.loads(text)
        items = parsed if isinstance(parsed, list) else parsed.get("problems", [parsed])
        rows = [dict(x) for x in items if isinstance(x, dict)]
    else:
        reader = csv.DictReader(io.StringIO(text))
        rows = [dict(r) for r in reader]

    results: list[dict[str, Any]] = []
    today = datetime.now().strftime("%Y-%m-%d")
    for r in rows:
        title = str(r.get("title") or r.get("name") or r.get("problem") or "").strip()
        if not title:
            continue
        raw_topic = str(r.get("topic") or r.get("rawTopic") or r.get("tag") or "Basic Problem Solving").strip()
        cat, sub = resolve_canonical_topic(raw_topic)
        plat = str(r.get("platform") or default_platform).strip()
        diff = str(r.get("difficulty") or "Medium").strip().title()
        if diff not in ("Easy", "Medium", "Hard"):
            diff = "Medium"
        st = str(r.get("status") or "Solved").strip().title()
        if st not in ("Solved", "Attempted"):
            st = "Solved"
        results.append(
            {
                "id": generate_id("imp_p"),
                "title": title,
                "canonicalKey": re.sub(r"[^a-z0-9]+", "-", title.lower()).strip("-"),
                "platform": plat,
                "rawTopic": raw_topic,
                "category": cat,
                "subtopic": sub,
                "difficulty": diff,
                "status": st,
                "attempts": int(r.get("attempts") or 1),
                "accuracy": float(r["accuracy"]) if r.get("accuracy") not in (None, "") else None,
                "timeMinutes": float(r["timeMinutes"]) if r.get("timeMinutes") not in (None, "") else None,
                "lastPracticed": str(r.get("lastPracticed") or r.get("date") or today)[:10],
                "isDemo": False,
            }
        )
    return results


def parse_imported_aptitude_data(raw_text: str, default_platform: str = "Manual Import") -> list[dict[str, Any]]:
    """Parse CSV or JSON aptitude attempt records."""
    text = raw_text.strip()
    if not text:
        return []
    if text.startswith("[") or text.startswith("{"):
        parsed = json.loads(text)
        rows = parsed if isinstance(parsed, list) else parsed.get("attempts", [parsed])
    else:
        rows = list(csv.DictReader(io.StringIO(text)))

    results: list[dict[str, Any]] = []
    today = datetime.now().strftime("%Y-%m-%d")
    for r in rows:
        topic = str(r.get("topic") or "").strip()
        if not topic:
            continue
        score = float(r.get("score") or 0)
        total = max(1.0, float(r.get("total") or 20))
        acc = float(r["accuracy"]) if r.get("accuracy") not in (None, "") else round((score / total) * 100, 1)
        results.append(
            {
                "id": generate_id("imp_apt"),
                "platform": str(r.get("platform") or default_platform).strip(),
                "section": str(r.get("section") or "Quantitative Aptitude").strip(),
                "topic": topic,
                "score": score,
                "total": total,
                "accuracy": acc,
                "timeTakenMinutes": float(r["timeTakenMinutes"]) if r.get("timeTakenMinutes") not in (None, "") else None,
                "date": str(r.get("date") or today)[:10],
                "source": "CSV/JSON Import",
            }
        )
    return results
