"""AI-powered analytics, weak-topic detection, skill gap, recommendations, rescue plan, and evaluators."""

from __future__ import annotations

import re
from collections import defaultdict
from datetime import datetime
from typing import Any

from .catalog import (
    APTITUDE_TAXONOMY,
    COURSE_CATALOG,
    PLATFORM_CATALOG,
    ROLE_SKILL_MATRIX,
    WEBSITE_RECOMMENDATIONS_CATALOG,
)
from .taxonomy import BASELINE_TAXONOMY, resolve_canonical_topic


def _days_since(date_str: str | None) -> int | None:
    if not date_str:
        return None
    try:
        dt = datetime.strptime(date_str[:10], "%Y-%m-%d")
        return max(0, (datetime.now() - dt).days)
    except Exception:
        return None


def compute_coding_analytics(workspace: dict[str, Any]) -> dict[str, Any]:
    """Aggregate cross-platform coding stats, deduplicate problems, and detect weak topics."""
    problems: list[dict[str, Any]] = workspace.get("codingProblems", [])

    # Deduplicate by canonicalKey (or normalized title)
    unique_map: dict[str, dict[str, Any]] = {}
    platform_stats: dict[str, dict[str, Any]] = {}
    topic_records: dict[tuple[str, str], list[dict[str, Any]]] = defaultdict(list)
    discovered_subtopics: dict[str, set[str]] = {
        str(group["category"]): set(str(s) for s in group["subtopics"])  # type: ignore[index]
        for group in BASELINE_TAXONOMY
    }

    for prob in problems:
        plat = str(prob.get("platform") or "Manual")
        p_stat = platform_stats.setdefault(
            plat,
            {
                "platform": plat,
                "attempted": 0,
                "solved": 0,
                "easySolved": 0,
                "mediumSolved": 0,
                "hardSolved": 0,
                "accuracies": [],
                "times": [],
            },
        )
        p_stat["attempted"] += 1
        is_solved = str(prob.get("status", "")).lower() == "solved"
        diff = str(prob.get("difficulty", "Medium"))
        if is_solved:
            p_stat["solved"] += 1
            if diff == "Easy":
                p_stat["easySolved"] += 1
            elif diff == "Hard":
                p_stat["hardSolved"] += 1
            else:
                p_stat["mediumSolved"] += 1
        if prob.get("accuracy") is not None:
            p_stat["accuracies"].append(float(prob["accuracy"]))
        if prob.get("timeMinutes") is not None:
            p_stat["times"].append(float(prob["timeMinutes"]))

        raw_topic = str(prob.get("rawTopic") or prob.get("subtopic") or prob.get("category") or "Basic Problem Solving")
        cat = str(prob.get("category") or "")
        sub = str(prob.get("subtopic") or "")
        if not cat or not sub:
            cat, sub = resolve_canonical_topic(raw_topic)
        discovered_subtopics.setdefault(cat, set()).add(sub)

        ckey = str(prob.get("canonicalKey") or re.sub(r"[^a-z0-9]+", "-", str(prob.get("title", "")).lower()).strip("-"))
        existing = unique_map.get(ckey)
        if not existing:
            unique_map[ckey] = {
                "canonicalKey": ckey,
                "title": prob.get("title", "Untitled"),
                "category": cat,
                "subtopic": sub,
                "difficulty": diff,
                "status": "Solved" if is_solved else "Attempted",
                "platforms": [plat],
                "rawTopics": [raw_topic],
                "attempts": int(prob.get("attempts") or 1),
                "accuracy": prob.get("accuracy"),
                "timeMinutes": prob.get("timeMinutes"),
                "lastPracticed": prob.get("lastPracticed"),
            }
        else:
            if plat not in existing["platforms"]:
                existing["platforms"].append(plat)
            if raw_topic not in existing["rawTopics"]:
                existing["rawTopics"].append(raw_topic)
            if is_solved:
                existing["status"] = "Solved"
            existing["attempts"] = max(existing["attempts"], int(prob.get("attempts") or 1))
            if prob.get("lastPracticed") and (
                not existing["lastPracticed"] or str(prob["lastPracticed"]) > str(existing["lastPracticed"])
            ):
                existing["lastPracticed"] = prob["lastPracticed"]

    # Group deduplicated unique problems into canonical topics
    for item in unique_map.values():
        topic_records[(item["category"], item["subtopic"])].append(item)

    category_stats: list[dict[str, Any]] = []
    weak_topics: list[dict[str, Any]] = []
    strong_topics: list[dict[str, Any]] = []
    unpracticed_categories: list[str] = []

    for cat, subtopics in discovered_subtopics.items():
        cat_items: list[dict[str, Any]] = []
        subtopic_details: list[dict[str, Any]] = []
        for sub in sorted(subtopics):
            recs = topic_records.get((cat, sub), [])
            cat_items.extend(recs)
            if recs:
                solved_cnt = sum(1 for r in recs if r["status"] == "Solved")
                attempted_cnt = len(recs)
                accs = [float(r["accuracy"]) for r in recs if r.get("accuracy") is not None]
                times = [float(r["timeMinutes"]) for r in recs if r.get("timeMinutes") is not None]
                last_dates = [str(r["lastPracticed"]) for r in recs if r.get("lastPracticed")]
                last_practiced = max(last_dates) if last_dates else None
                success_rate = round((solved_cnt / attempted_cnt) * 100, 1) if attempted_cnt else None
                subtopic_details.append(
                    {
                        "subtopic": sub,
                        "attempted": attempted_cnt,
                        "solved": solved_cnt,
                        "easy": sum(1 for r in recs if r["difficulty"] == "Easy" and r["status"] == "Solved"),
                        "medium": sum(1 for r in recs if r["difficulty"] == "Medium" and r["status"] == "Solved"),
                        "hard": sum(1 for r in recs if r["difficulty"] == "Hard" and r["status"] == "Solved"),
                        "successRate": success_rate,
                        "accuracy": round(sum(accs) / len(accs), 1) if accs else None,
                        "avgTimeMinutes": round(sum(times) / len(times), 1) if times else None,
                        "lastPracticed": last_practiced,
                        "platforms": sorted({p for r in recs for p in r["platforms"]}),
                        "rawTopics": sorted({rt for r in recs for rt in r["rawTopics"]}),
                    }
                )
            else:
                subtopic_details.append(
                    {
                        "subtopic": sub,
                        "attempted": 0,
                        "solved": 0,
                        "easy": 0,
                        "medium": 0,
                        "hard": 0,
                        "successRate": None,
                        "accuracy": None,
                        "avgTimeMinutes": None,
                        "lastPracticed": None,
                        "platforms": [],
                        "rawTopics": [],
                    }
                )

        attempted_total = len(cat_items)
        solved_total = sum(1 for r in cat_items if r["status"] == "Solved")
        if attempted_total == 0:
            unpracticed_categories.append(cat)
        accs = [float(r["accuracy"]) for r in cat_items if r.get("accuracy") is not None]
        times = [float(r["timeMinutes"]) for r in cat_items if r.get("timeMinutes") is not None]
        last_dates = [str(r["lastPracticed"]) for r in cat_items if r.get("lastPracticed")]
        last_practiced = max(last_dates) if last_dates else None
        days_stale = _days_since(last_practiced)
        success_rate = round((solved_total / attempted_total) * 100, 1) if attempted_total else None
        avg_attempts = round(sum(r["attempts"] for r in cat_items) / attempted_total, 1) if attempted_total else None

        if attempted_total == 0:
            trend = "Unpractised"
        elif success_rate is not None and success_rate >= 75 and (days_stale is None or days_stale <= 10):
            trend = "Improving"
        elif success_rate is not None and success_rate < 55:
            trend = "Needs Focus"
        elif days_stale is not None and days_stale > 14:
            trend = "Stale"
        else:
            trend = "Steady"

        cat_summary = {
            "category": cat,
            "subtopicsCount": len(subtopics),
            "attempted": attempted_total,
            "solved": solved_total,
            "easySolved": sum(1 for r in cat_items if r["difficulty"] == "Easy" and r["status"] == "Solved"),
            "mediumSolved": sum(1 for r in cat_items if r["difficulty"] == "Medium" and r["status"] == "Solved"),
            "hardSolved": sum(1 for r in cat_items if r["difficulty"] == "Hard" and r["status"] == "Solved"),
            "successRate": success_rate,
            "accuracy": round(sum(accs) / len(accs), 1) if accs else None,
            "avgTimeMinutes": round(sum(times) / len(times), 1) if times else None,
            "avgAttempts": avg_attempts,
            "lastPracticed": last_practiced,
            "trend": trend,
            "subtopics": subtopic_details,
        }
        category_stats.append(cat_summary)

        if attempted_total > 0:
            reasons: list[str] = []
            if success_rate is not None and success_rate < 60:
                reasons.append(f"Low success rate ({success_rate}%)")
            if avg_attempts is not None and avg_attempts >= 2.2:
                reasons.append(f"Repeated unsuccessful attempts (avg {avg_attempts} attempts/problem)")
            if days_stale is not None and days_stale > 14:
                reasons.append(f"Not practised recently ({days_stale} days ago)")
            unsolved_hard_med = sum(
                1 for r in cat_items if r["status"] != "Solved" and r["difficulty"] in ("Medium", "Hard")
            )
            if unsolved_hard_med > 0:
                reasons.append(f"{unsolved_hard_med} unresolved Medium/Hard problem(s)")

            if reasons:
                weak_topics.append(
                    {
                        "category": cat,
                        "successRate": success_rate,
                        "solved": solved_total,
                        "attempted": attempted_total,
                        "lastPracticed": last_practiced,
                        "reasons": reasons,
                        "severity": round((100 - (success_rate or 0)) + (days_stale or 0) * 0.8 + (avg_attempts or 1) * 5, 1),
                    }
                )
            elif success_rate is not None and success_rate >= 75:
                strong_topics.append(
                    {
                        "category": cat,
                        "successRate": success_rate,
                        "solved": solved_total,
                        "attempted": attempted_total,
                    }
                )

    weak_topics.sort(key=lambda x: x["severity"], reverse=True)
    strong_topics.sort(key=lambda x: (x["successRate"] or 0, x["solved"]), reverse=True)

    formatted_platforms = []
    for p in platform_stats.values():
        accs = p.pop("accuracies")
        times = p.pop("times")
        p["successRate"] = round((p["solved"] / p["attempted"]) * 100, 1) if p["attempted"] else 0.0
        p["avgAccuracy"] = round(sum(accs) / len(accs), 1) if accs else None
        p["avgTimeMinutes"] = round(sum(times) / len(times), 1) if times else None
        formatted_platforms.append(p)

    unique_list = list(unique_map.values())
    unique_attempted = len(unique_list)
    unique_solved = sum(1 for u in unique_list if u["status"] == "Solved")
    difficulty_breakdown = {
        "Easy": {
            "attempted": sum(1 for u in unique_list if u["difficulty"] == "Easy"),
            "solved": sum(1 for u in unique_list if u["difficulty"] == "Easy" and u["status"] == "Solved"),
        },
        "Medium": {
            "attempted": sum(1 for u in unique_list if u["difficulty"] == "Medium"),
            "solved": sum(1 for u in unique_list if u["difficulty"] == "Medium" and u["status"] == "Solved"),
        },
        "Hard": {
            "attempted": sum(1 for u in unique_list if u["difficulty"] == "Hard"),
            "solved": sum(1 for u in unique_list if u["difficulty"] == "Hard" and u["status"] == "Solved"),
        },
    }

    # Daily activity counts for last 14 days
    daily_activity: list[dict[str, Any]] = []
    for d in range(13, -1, -1):
        day_str = (datetime.now()).strftime("%Y-%m-%d")
        from datetime import timedelta

        day_str = (datetime.now() - timedelta(days=d)).strftime("%Y-%m-%d")
        cnt = sum(1 for p in problems if str(p.get("lastPracticed", ""))[:10] == day_str)
        daily_activity.append({"date": day_str, "label": day_str[5:], "count": cnt})

    return {
        "totalRawEntries": len(problems),
        "uniqueAttempted": unique_attempted,
        "uniqueSolved": unique_solved,
        "duplicatesRemoved": max(0, len(problems) - unique_attempted),
        "overallSuccessRate": round((unique_solved / unique_attempted) * 100, 1) if unique_attempted else 0.0,
        "difficultyBreakdown": difficulty_breakdown,
        "categoryStats": category_stats,
        "platformStats": formatted_platforms,
        "weakTopics": weak_topics,
        "strongTopics": strong_topics,
        "unpracticedCategories": unpracticed_categories,
        "dailyActivity": daily_activity,
        "uniqueProblems": unique_list,
    }


def compute_aptitude_analytics(workspace: dict[str, Any]) -> dict[str, Any]:
    """Compute aptitude accuracy, speed, section summaries, and weak topics."""
    attempts: list[dict[str, Any]] = workspace.get("aptitudeAttempts", [])
    sections: dict[str, dict[str, Any]] = {}
    for sec, topics in APTITUDE_TAXONOMY.items():
        sections[sec] = {
            "section": sec,
            "topics": topics,
            "attempts": 0,
            "avgAccuracy": None,
            "avgTimeMinutes": None,
            "scores": [],
            "times": [],
        }

    topic_perf: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for att in attempts:
        sec = str(att.get("section") or "Quantitative Aptitude")
        bucket = sections.setdefault(
            sec,
            {"section": sec, "topics": [], "attempts": 0, "avgAccuracy": None, "avgTimeMinutes": None, "scores": [], "times": []},
        )
        bucket["attempts"] += 1
        acc = float(att.get("accuracy") if att.get("accuracy") is not None else (att.get("score", 0) / max(1, att.get("total", 1))) * 100)
        bucket["scores"].append(acc)
        if att.get("timeTakenMinutes") is not None:
            bucket["times"].append(float(att["timeTakenMinutes"]))
        topic_perf[f"{sec} :: {att.get('topic', 'General')}"].append({**att, "accuracy": acc})

    section_list = []
    for sec_data in sections.values():
        scores = sec_data.pop("scores")
        times = sec_data.pop("times")
        sec_data["avgAccuracy"] = round(sum(scores) / len(scores), 1) if scores else None
        sec_data["avgTimeMinutes"] = round(sum(times) / len(times), 1) if times else None
        section_list.append(sec_data)

    weak_aptitude: list[dict[str, Any]] = []
    for key, rows in topic_perf.items():
        avg_acc = round(sum(r["accuracy"] for r in rows) / len(rows), 1)
        if avg_acc < 68:
            sec_name, topic_name = key.split(" :: ", 1)
            weak_aptitude.append({"section": sec_name, "topic": topic_name, "avgAccuracy": avg_acc, "attempts": len(rows)})
    weak_aptitude.sort(key=lambda x: x["avgAccuracy"])

    all_acc = [
        float(a.get("accuracy") if a.get("accuracy") is not None else (a.get("score", 0) / max(1, a.get("total", 1))) * 100)
        for a in attempts
    ]
    all_time = [float(a["timeTakenMinutes"]) for a in attempts if a.get("timeTakenMinutes") is not None]

    return {
        "totalAttempts": len(attempts),
        "overallAccuracy": round(sum(all_acc) / len(all_acc), 1) if all_acc else 0.0,
        "avgTimeMinutes": round(sum(all_time) / len(all_time), 1) if all_time else None,
        "sections": section_list,
        "weakTopics": weak_aptitude,
        "recentAttempts": list(reversed(attempts[-10:])),
    }


def extract_skills_from_jd(jd_text: str) -> list[dict[str, Any]]:
    """Extract recognizable technical skills from a pasted job description."""
    known_keywords = [
        "HTML", "CSS", "JavaScript", "TypeScript", "React", "Angular", "Vue",
        "Python", "Java", "C++", "Go", "Node.js", "Backend Development", "Backend Frameworks",
        "REST APIs", "GraphQL", "SQL", "Database Management", "PostgreSQL", "MongoDB",
        "Git", "Docker", "Kubernetes", "CI/CD", "Cloud Computing", "AWS", "Linux",
        "Data Structures and Algorithms", "Object-Oriented Programming", "System Design",
        "Authentication", "Testing", "Statistics", "Excel", "Data Visualisation",
        "Power BI or Tableau", "Data Cleaning", "Machine Learning", "Deep Learning",
        "Model Evaluation", "Networking", "Security Fundamentals", "Cryptography",
    ]
    lower = jd_text.lower()
    matched: list[dict[str, Any]] = []
    for kw in known_keywords:
        if kw.lower() in lower:
            matched.append({"skill": kw, "priority": "High", "targetLevel": 75})
    return matched


def _infer_student_skill_map(workspace: dict[str, Any], coding: dict[str, Any]) -> dict[str, int]:
    """Combine profile skills, languages, projects, coding stats, and completed courses into skill levels."""
    profile = workspace.get("profile", {})
    skill_levels: dict[str, int] = {}

    for item in profile.get("existingTechnicalSkills", []):
        name = str(item.get("name", "")).strip()
        if name:
            skill_levels[name.lower()] = max(skill_levels.get(name.lower(), 0), int(item.get("level", 50)))

    for lang in profile.get("programmingLanguages", []):
        k = str(lang).strip().lower()
        if k:
            skill_levels[k] = max(skill_levels.get(k, 0), 65)

    for proj in workspace.get("projects", []):
        for field in ("languages", "frameworks", "tools", "technologies"):
            for tech in proj.get(field, []):
                k = str(tech).strip().lower()
                if k:
                    skill_levels[k] = max(skill_levels.get(k, 0), 62)

    # Boost from coding tracker evidence
    if coding["uniqueSolved"] >= 10:
        dsa_score = min(92, int(45 + coding["overallSuccessRate"] * 0.45))
        skill_levels["data structures and algorithms"] = max(skill_levels.get("data structures and algorithms", 0), dsa_score)
        skill_levels["programming fundamentals"] = max(skill_levels.get("programming fundamentals", 0), min(95, dsa_score + 8))

    # Check SQL coding performance specifically
    for cat in coding["categoryStats"]:
        for sub in cat["subtopics"]:
            if sub["subtopic"] == "SQL" and sub["attempted"] > 0:
                sql_perf = int(sub["successRate"] or 45)
                if "sql" not in skill_levels:
                    skill_levels["sql"] = sql_perf

    # Completed courses boost covered skills
    course_states = workspace.get("courseStates", {})
    for course in COURSE_CATALOG:
        st = course_states.get(course["id"], {}).get("status")
        if st == "Completed":
            for sk in course["skills"]:  # type: ignore[attr-defined]
                k = str(sk).lower()
                skill_levels[k] = max(skill_levels.get(k, 0), 75)

    return skill_levels


def compute_job_readiness(workspace: dict[str, Any], coding: dict[str, Any] | None = None) -> dict[str, Any]:
    """Compute role-based skill gap analysis, readiness %, and priority skills."""
    coding = coding or compute_coding_analytics(workspace)
    profile = workspace.get("profile", {})
    target_role = str(profile.get("targetJobRole") or "Software Developer")
    custom = workspace.get("customJobRole", {})

    if target_role == "Custom Role" and (custom.get("manualSkills") or custom.get("jobDescription")):
        role_desc = custom.get("jobDescription") or "Custom target role defined by student."
        req_skills = list(custom.get("manualSkills") or [])
        if not req_skills and custom.get("jobDescription"):
            req_skills = extract_skills_from_jd(str(custom["jobDescription"]))
        effective_role_name = str(custom.get("roleName") or "Custom Role")
    else:
        role_info = ROLE_SKILL_MATRIX.get(target_role, ROLE_SKILL_MATRIX["Software Developer"])
        role_desc = str(role_info["description"])
        req_skills = list(role_info["requiredSkills"])  # type: ignore[arg-type]
        effective_role_name = target_role

    # Merge any extra manually entered skills
    if target_role != "Custom Role" and custom.get("manualSkills"):
        existing_names = {str(s["skill"]).lower() for s in req_skills}
        for ms in custom["manualSkills"]:
            if str(ms["skill"]).lower() not in existing_names:
                req_skills.append(ms)

    student_skills = _infer_student_skill_map(workspace, coding)

    comparisons: list[dict[str, Any]] = []
    missing_skills: list[str] = []
    priority_skills: list[dict[str, Any]] = []
    matched_skills: list[str] = []
    ratios: list[float] = []

    for req in req_skills:
        skill_name = str(req["skill"])
        target_lvl = int(req.get("targetLevel", 75))
        priority = str(req.get("priority", "High"))
        key = skill_name.lower()

        # Fuzzy match related keys (e.g. "sql and databases" <-> "sql")
        current_lvl = student_skills.get(key, 0)
        if current_lvl == 0:
            for sk_key, sk_val in student_skills.items():
                if sk_key in key or key in sk_key:
                    current_lvl = max(current_lvl, sk_val)

        gap = max(0, target_lvl - current_lvl)
        ratio = min(1.0, current_lvl / max(1, target_lvl))
        ratios.append(ratio)

        if current_lvl == 0:
            status = "Missing"
            missing_skills.append(skill_name)
        elif current_lvl < target_lvl - 12:
            status = "Needs Improvement"
        else:
            status = "Ready"
            matched_skills.append(skill_name)

        entry = {
            "skill": skill_name,
            "priority": priority,
            "targetLevel": target_lvl,
            "currentLevel": current_lvl,
            "gap": gap,
            "status": status,
        }
        comparisons.append(entry)
        if status != "Ready":
            priority_skills.append(entry)

    priority_order = {"Critical": 0, "High": 1, "Medium": 2}
    priority_skills.sort(key=lambda x: (priority_order.get(x["priority"], 3), -x["gap"]))

    role_readiness = round((sum(ratios) / len(ratios)) * 100, 1) if ratios else 0.0
    skill_gap_pct = round(100.0 - role_readiness, 1)

    learning_path = []
    for idx, ps in enumerate(priority_skills[:5], 1):
        learning_path.append(
            {
                "step": idx,
                "skill": ps["skill"],
                "priority": ps["priority"],
                "currentLevel": ps["currentLevel"],
                "targetLevel": ps["targetLevel"],
                "action": f"Bridge {ps['gap']}% gap in {ps['skill']} via targeted practice and a role-aligned mini-project.",
            }
        )

    return {
        "targetRole": effective_role_name,
        "description": role_desc,
        "roleReadiness": role_readiness,
        "skillGapPercent": skill_gap_pct,
        "requiredCount": len(comparisons),
        "matchedSkills": matched_skills,
        "missingSkills": missing_skills,
        "prioritySkills": priority_skills,
        "comparisons": comparisons,
        "recommendedLearningPath": learning_path,
    }


def compute_recommendations(
    workspace: dict[str, Any],
    coding: dict[str, Any] | None = None,
    aptitude: dict[str, Any] | None = None,
    readiness: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Generate personalized dashboard, website, and course recommendations with explicit WHY reasons."""
    coding = coding or compute_coding_analytics(workspace)
    aptitude = aptitude or compute_aptitude_analytics(workspace)
    readiness = readiness or compute_job_readiness(workspace, coding)

    profile = workspace.get("profile", {})
    target_role = str(profile.get("targetJobRole") or "Software Developer")
    department = str(profile.get("department") or "Computer Science")
    interests = [str(i) for i in profile.get("technicalInterests", [])]
    connected_ids = {str(c.get("platformId")) for c in workspace.get("connectedPlatforms", []) if c.get("status") != "Disconnected"}
    rec_states: dict[str, dict[str, Any]] = workspace.get("recommendationStates", {})
    course_states: dict[str, dict[str, Any]] = workspace.get("courseStates", {})

    weak_coding_names = [w["category"] for w in coding["weakTopics"]]
    missing_skills = readiness["missingSkills"]
    priority_skill_names = [p["skill"] for p in readiness["prioritySkills"]]

    # 1. Dashboard "RECOMMENDED FOR YOU"
    dashboard_cards: list[dict[str, Any]] = []

    if coding["weakTopics"]:
        top_weak = coding["weakTopics"][0]
        dashboard_cards.append(
            {
                "id": "dash_weak_coding",
                "type": "Topics to Strengthen",
                "title": f"Strengthen {top_weak['category']}",
                "targetView": "dsa",
                "ctaLabel": "Open DSA Tracker",
                "why": f"Your {top_weak['category']} success rate is {top_weak['successRate']}% ({', '.join(top_weak['reasons'][:2])}). Improving this topic directly lifts coding round performance for {target_role}.",
            }
        )

    # Check if SQL or any critical priority skill is weak/missing
    for ps in readiness["prioritySkills"][:2]:
        if ps["currentLevel"] == 0:
            dashboard_cards.append(
                {
                    "id": f"dash_missing_{ps['skill'].lower().replace(' ', '_')}",
                    "type": "Missing Skill for Target Role",
                    "title": f"Build Core Competency in {ps['skill']}",
                    "targetView": "job-readiness",
                    "ctaLabel": "View Skill Gap",
                    "why": f"Your target role is {target_role}, which marks {ps['skill']} as {ps['priority']} priority (target {ps['targetLevel']}%), while your profile currently shows 0% experience.",
                }
            )
        else:
            dashboard_cards.append(
                {
                    "id": f"dash_improve_{ps['skill'].lower().replace(' ', '_')}",
                    "type": "Role Skill Boost",
                    "title": f"Raise {ps['skill']} from {ps['currentLevel']}% to {ps['targetLevel']}%",
                    "targetView": "learn-grow",
                    "ctaLabel": "Find Courses",
                    "why": f"Your target role is {target_role}. Your {ps['skill']} proficiency ({ps['currentLevel']}%) is currently below the {ps['targetLevel']}% benchmark for {target_role} interviews.",
                }
            )

    if aptitude["weakTopics"]:
        w_apt = aptitude["weakTopics"][0]
        dashboard_cards.append(
            {
                "id": "dash_weak_aptitude",
                "type": "Aptitude Focus",
                "title": f"Drill {w_apt['topic']} ({w_apt['section']})",
                "targetView": "aptitude",
                "ctaLabel": "Practice Aptitude",
                "why": f"Your accuracy in {w_apt['topic']} is {w_apt['avgAccuracy']}%, which is below the 70% campus screening safe threshold.",
            }
        )

    projects = workspace.get("projects", [])
    if not projects:
        dashboard_cards.append(
            {
                "id": "dash_build_project",
                "type": "Project to Build",
                "title": f"Build a Portfolio Project for {target_role}",
                "targetView": "projects",
                "ctaLabel": "Add & Evaluate Project",
                "why": f"No technical projects are logged yet. Hiring panels for {target_role} evaluate applied system building alongside DSA scores.",
            }
        )
    else:
        low_proj = min(projects, key=lambda p: p.get("evaluation", {}).get("score", 60))
        missing_f = low_proj.get("evaluation", {}).get("missingFeatures", [])
        if missing_f:
            dashboard_cards.append(
                {
                    "id": "dash_upgrade_project",
                    "type": "Project Improvement",
                    "title": f"Upgrade '{low_proj['name']}'",
                    "targetView": "projects",
                    "ctaLabel": "Open Project Evaluator",
                    "why": f"AI Project Evaluator flagged missing engineering practices ({missing_f[0]}) that strengthen {target_role} interviews.",
                }
            )

    interviews = workspace.get("mockInterviews", [])
    if len(interviews) < 2:
        dashboard_cards.append(
            {
                "id": "dash_mock_interview",
                "type": "Interview Preparation",
                "title": f"Take a {target_role} AI Mock Interview",
                "targetView": "interviews",
                "ctaLabel": "Start Mock Interview",
                "why": f"You have {len(interviews)} recorded mock interview(s). Practising structured Technical and HR answers builds articulation before real interviews.",
            }
        )
    else:
        latest_int = interviews[-1]
        areas = latest_int.get("improvementAreas", [])
        if areas:
            dashboard_cards.append(
                {
                    "id": "dash_int_followup",
                    "type": "Interview Preparation",
                    "title": f"Practice Interview Depth: {areas[0]}",
                    "targetView": "interviews",
                    "ctaLabel": "Retry AI Interview",
                    "why": f"Your last {latest_int.get('mode', 'Technical')} interview ({latest_int.get('overallScore')}/100) highlighted '{areas[0]}' as a key improvement area.",
                }
            )

    # Filter out dismissed/already-known dashboard cards
    filtered_dashboard = [
        c for c in dashboard_cards
        if rec_states.get(c["id"], {}).get("feedback") not in ("Not Relevant", "Already Know This")
        and not rec_states.get(c["id"], {}).get("hidden")
    ]

    # 2. Website Recommendations Engine (Section 12)
    website_recs: list[dict[str, Any]] = []
    skill_tokens = {s.lower() for s in (missing_skills + priority_skill_names + weak_coding_names)}

    for site in WEBSITE_RECOMMENDATIONS_CATALOG:
        sid = str(site["id"])
        state = rec_states.get(sid, {})
        if state.get("hidden") or state.get("status") == "Completed" or state.get("feedback") in ("Not Relevant", "Already Know This"):
            continue

        site_skills = [str(x) for x in site["skills"]]  # type: ignore[attr-defined]
        site_roles = [str(x) for x in site["roles"]]  # type: ignore[attr-defined]

        matched_gaps = [sk for sk in site_skills if any(sk.lower() in tok or tok in sk.lower() for tok in skill_tokens)]
        role_match = target_role in site_roles
        relevance_score = len(matched_gaps) * 25 + (20 if role_match else 0) + (10 if state.get("feedback") == "Want More Resources" else 0)

        if matched_gaps:
            why = (
                f"Your target role is {target_role} and your analytics show a gap or weak performance in "
                f"{', '.join(matched_gaps[:2])}. {site['name']} directly helps strengthen {site['topic']}."
            )
        elif role_match:
            why = (
                f"Recommended for {target_role} candidates to stay sharp in {site['category']} "
                f"({site['topic']})."
            )
        else:
            why = (
                f"Supports overall placement readiness in {site['category']} alongside your {department} preparation."
            )

        platform_id = str(site.get("platformId") or "")
        website_recs.append(
            {
                **site,
                "why": why,
                "relevanceScore": relevance_score,
                "isConnected": platform_id in connected_ids if platform_id else False,
                "supportsConnect": bool(platform_id and platform_id in PLATFORM_CATALOG),
                "userState": state,
            }
        )

    website_recs.sort(key=lambda x: x["relevanceScore"], reverse=True)

    # 3. AI Learning & Course Discovery ("LEARN & GROW", Section 13)
    course_recs: list[dict[str, Any]] = []
    for course in COURSE_CATALOG:
        cid = str(course["id"])
        c_state = course_states.get(cid, {})
        r_state = rec_states.get(f"course_{cid}", {})

        # Do not repeatedly recommend completed courses or explicitly dismissed ones
        if c_state.get("status") == "Completed" or r_state.get("feedback") in ("Not Relevant", "Already Know This"):
            continue

        c_skills = [str(x) for x in course["skills"]]  # type: ignore[attr-defined]
        c_roles = [str(x) for x in course["roles"]]  # type: ignore[attr-defined]
        gap_hits = [sk for sk in c_skills if any(sk.lower() in tok or tok in sk.lower() for tok in skill_tokens)]
        interest_hits = [sk for sk in c_skills if any(sk.lower() in it.lower() or it.lower() in sk.lower() for it in interests)]
        role_hit = target_role in c_roles

        score = len(gap_hits) * 30 + (25 if role_hit else 0) + len(interest_hits) * 10
        if course["platformId"] in ("nptel", "swayam"):
            score += 8  # Ensure NPTEL & SWAYAM stay visible and accessible

        if gap_hits:
            why_take = (
                f"Your target role is {target_role}. Your current profile shows a gap or weak score in "
                f"{', '.join(gap_hits[:2])}. This {course['platformName']} course builds structured mastery in those exact areas."
            )
        elif role_hit:
            why_take = (
                f"Aligned with {target_role} requirements and your {department} background, reinforcing {', '.join(c_skills[:3])}."
            )
        else:
            why_take = (
                f"Broadens your technical foundation in {', '.join(c_skills[:2])} for cross-functional campus placement rounds."
            )

        course_recs.append(
            {
                **course,
                "whyTake": why_take,
                "relevanceScore": score,
                "matchedGaps": gap_hits,
                "trackingStatus": c_state.get("status", "Not Started"),
                "saved": bool(c_state.get("saved", False)),
                "feedback": r_state.get("feedback"),
            }
        )

    course_recs.sort(key=lambda x: x["relevanceScore"], reverse=True)

    return {
        "dashboardRecommendations": filtered_dashboard[:6],
        "websiteRecommendations": website_recs,
        "courseRecommendations": course_recs,
    }


def compute_dashboard_summary(workspace: dict[str, Any]) -> dict[str, Any]:
    """Compute Placement Readiness Score (0-100), strong/weak areas, and progress metrics."""
    coding = compute_coding_analytics(workspace)
    aptitude = compute_aptitude_analytics(workspace)
    readiness = compute_job_readiness(workspace, coding)

    interviews: list[dict[str, Any]] = workspace.get("mockInterviews", [])
    projects: list[dict[str, Any]] = workspace.get("projects", [])
    goals: list[dict[str, Any]] = workspace.get("goals", [])

    # Component scores (0-100)
    coding_component = min(
        100.0,
        (min(coding["uniqueSolved"], 30) / 30.0) * 50.0 + coding["overallSuccessRate"] * 0.5,
    ) if coding["uniqueAttempted"] else 10.0

    aptitude_component = aptitude["overallAccuracy"] if aptitude["totalAttempts"] else 15.0

    interview_component = (
        sum(float(i.get("overallScore", 0)) for i in interviews) / len(interviews)
        if interviews
        else 20.0
    )

    project_component = (
        sum(float(p.get("evaluation", {}).get("score", 65)) for p in projects) / len(projects)
        if projects
        else 15.0
    )

    role_component = readiness["roleReadiness"]

    readiness_score = round(
        role_component * 0.30
        + coding_component * 0.25
        + project_component * 0.20
        + aptitude_component * 0.15
        + interview_component * 0.10
    )
    readiness_score = max(0, min(100, readiness_score))

    if readiness_score >= 80:
        status_label = "Placement Ready"
    elif readiness_score >= 65:
        status_label = "On Track"
    elif readiness_score >= 45:
        status_label = "Developing"
    else:
        status_label = "Needs Urgent Focus"

    strong_areas: list[str] = []
    for st in coding["strongTopics"][:3]:
        strong_areas.append(f"{st['category']} ({st['successRate']}% coding success)")
    for sec in aptitude["sections"]:
        if sec["avgAccuracy"] is not None and sec["avgAccuracy"] >= 75:
            strong_areas.append(f"{sec['section']} ({sec['avgAccuracy']}% accuracy)")
    for sk in readiness["matchedSkills"][:3]:
        strong_areas.append(f"{sk} (Role Benchmark Met)")

    weak_areas: list[str] = []
    for wt in coding["weakTopics"][:3]:
        weak_areas.append(f"{wt['category']} ({wt['successRate']}% success)")
    for wa in aptitude["weakTopics"][:2]:
        weak_areas.append(f"{wa['topic']} ({wa['avgAccuracy']}% accuracy)")
    for ps in readiness["prioritySkills"][:3]:
        if ps["currentLevel"] > 0:
            weak_areas.append(f"{ps['skill']} ({ps['currentLevel']}% vs {ps['targetLevel']}% target)")

    daily_goals = [g for g in goals if g.get("cadence") == "Daily"]
    weekly_goals = [g for g in goals if g.get("cadence") == "Weekly"]
    daily_pct = round(sum(1 for g in daily_goals if g.get("completed")) / len(daily_goals) * 100) if daily_goals else 0
    weekly_pct = round(sum(1 for g in weekly_goals if g.get("completed")) / len(weekly_goals) * 100) if weekly_goals else 0
    overall_goal_pct = round(sum(1 for g in goals if g.get("completed")) / len(goals) * 100) if goals else 0

    next_steps: list[str] = []
    if coding["weakTopics"]:
        next_steps.append(f"Solve 3 targeted problems in {coding['weakTopics'][0]['category']} to raise success rate.")
    if readiness["missingSkills"]:
        next_steps.append(f"Start learning missing priority skill: {readiness['missingSkills'][0]}.")
    if aptitude["weakTopics"]:
        next_steps.append(f"Complete a timed 20-question drill on {aptitude['weakTopics'][0]['topic']}.")
    if not next_steps:
        next_steps.append("Take an AI Mock Interview and deploy an updated portfolio project.")

    recs = compute_recommendations(workspace, coding, aptitude, readiness)

    return {
        "readinessScore": readiness_score,
        "statusLabel": status_label,
        "componentScores": {
            "roleReadiness": round(role_component, 1),
            "coding": round(coding_component, 1),
            "projects": round(project_component, 1),
            "aptitude": round(aptitude_component, 1),
            "interviews": round(interview_component, 1),
        },
        "strongAreas": strong_areas[:5],
        "weakAreas": weak_areas[:5],
        "missingSkills": readiness["missingSkills"],
        "recommendedNextSteps": next_steps,
        "dailyProgress": daily_pct,
        "weeklyProgress": weekly_pct,
        "overallGoalCompletion": overall_goal_pct,
        "streakDays": workspace.get("streakDays", 0),
        "recentActivities": workspace.get("activities", [])[:8],
        "recommendedForYou": recs["dashboardRecommendations"],
    }


def generate_rescue_plan(workspace: dict[str, Any]) -> dict[str, Any]:
    """Generate a personalized 7-day Placement Rescue plan targeting the highest-impact weakness."""
    coding = compute_coding_analytics(workspace)
    aptitude = compute_aptitude_analytics(workspace)
    readiness = compute_job_readiness(workspace, coding)
    target_role = str(workspace.get("profile", {}).get("targetJobRole") or "Software Developer")

    # Decide biggest weakness
    if coding["weakTopics"]:
        weakness = coding["weakTopics"][0]["category"]
        weakness_reason = (
            f"Success rate is {coding['weakTopics'][0]['successRate']}% with "
            f"{', '.join(coding['weakTopics'][0]['reasons'][:2])}."
        )
        mode = "coding"
    elif readiness["prioritySkills"]:
        top_ps = readiness["prioritySkills"][0]
        weakness = top_ps["skill"]
        weakness_reason = (
            f"Required for {target_role} (target {top_ps['targetLevel']}%), currently at {top_ps['currentLevel']}%."
        )
        mode = "skill"
    elif aptitude["weakTopics"]:
        wa = aptitude["weakTopics"][0]
        weakness = wa["topic"]
        weakness_reason = f"Aptitude accuracy in {wa['topic']} is {wa['avgAccuracy']}%."
        mode = "aptitude"
    else:
        weakness = f"{target_role} Interview Readiness"
        weakness_reason = "Consolidating core DSA, system design, and interview delivery."
        mode = "general"

    if mode == "coding" and "graph" in weakness.lower():
        days = [
            {"day": 1, "title": "Graph Fundamentals & Representations", "task": "Review adjacency lists, matrices, directed/undirected & weighted graphs.", "resources": [{"name": "GeeksforGeeks Graph Intro", "url": "https://www.geeksforgeeks.org/graph-data-structure-and-algorithms/"}, {"name": "NPTEL DSA", "url": "https://www.nptel.ac.in/courses"}]},
            {"day": 2, "title": "BFS and DFS Traversals", "task": "Implement iterative BFS & recursive DFS; solve 3 connected-component problems.", "resources": [{"name": "LeetCode Graph BFS/DFS", "url": "https://leetcode.com/tag/breadth-first-search/"}]},
            {"day": 3, "title": "Cycle Detection & Topological Sort", "task": "Master Kahn's algorithm & DFS coloring on Course Schedule.", "resources": [{"name": "LeetCode Topological Sort", "url": "https://leetcode.com/tag/topological-sort/"}]},
            {"day": 4, "title": "Shortest Paths (Dijkstra & Bellman-Ford)", "task": "Code Dijkstra with min-heap priority queue and solve Network Delay Time.", "resources": [{"name": "GeeksforGeeks Dijkstra", "url": "https://www.geeksforgeeks.org/dijkstras-shortest-path-algorithm-greedy-algo-7/"}]},
            {"day": 5, "title": "Disjoint Set Union & MST", "task": "Implement Union-Find with path compression + Kruskal's MST.", "resources": [{"name": "Codeforces Graph Practice", "url": "https://codeforces.com/problemset?tags=graphs"}]},
            {"day": 6, "title": "Timed Graph Mixed Practice", "task": "Solve 3 unseen Medium graph problems in a 60-minute timer.", "resources": [{"name": "LeetCode Problemset", "url": "https://leetcode.com/problemset/"}]},
            {"day": 7, "title": "Assessment & AI Mock Interview", "task": "Take a DSA AI Mock Interview focused on graphs and review error logs.", "resources": [{"name": "Placement Pulse Mock Interview", "url": "#interviews"}]},
        ]
    elif mode == "coding":
        days = [
            {"day": 1, "title": f"{weakness} Core Concepts", "task": f"Revise foundational theory, state definitions, and invariants for {weakness}.", "resources": [{"name": "GeeksforGeeks", "url": "https://www.geeksforgeeks.org/"}]},
            {"day": 2, "title": "Easy Pattern Warm-up", "task": f"Solve 4 Easy {weakness} problems focusing on clean edge-case handling.", "resources": [{"name": "LeetCode", "url": "https://leetcode.com/problemset/"}]},
            {"day": 3, "title": "Core Medium Patterns", "task": f"Solve 3 Medium problems and annotate time/space trade-offs.", "resources": [{"name": "LeetCode", "url": "https://leetcode.com/problemset/"}]},
            {"day": 4, "title": "Retry Previously Failed Problems", "task": f"Re-solve unresolved {weakness} problems from your tracker without hints.", "resources": [{"name": "Codeforces", "url": "https://codeforces.com/problemset"}]},
            {"day": 5, "title": "Optimization & Variants", "task": "Compare brute-force vs optimal space-compressed approaches.", "resources": [{"name": "NPTEL Courses", "url": "https://www.nptel.ac.in/courses"}]},
            {"day": 6, "title": "Timed Practice Sprint", "task": "Complete 3 mixed problems within 60 minutes under interview conditions.", "resources": [{"name": "HackerRank", "url": "https://www.hackerrank.com/"}]},
            {"day": 7, "title": "Self-Assessment & Reflection", "task": "Log outcomes in Placement Pulse DSA Tracker and verify success rate lift.", "resources": [{"name": "Placement Pulse DSA Tracker", "url": "#dsa"}]},
        ]
    else:
        days = [
            {"day": 1, "title": f"{weakness} Fundamentals & Scope", "task": f"Map core syllabus and {target_role} expectations for {weakness}.", "resources": [{"name": "NPTEL Courses", "url": "https://www.nptel.ac.in/courses"}, {"name": "SWAYAM", "url": "https://swayam.gov.in/"}]},
            {"day": 2, "title": "Guided Concept Study", "task": f"Complete 2 structured modules/tutorials on {weakness}.", "resources": [{"name": "freeCodeCamp", "url": "https://www.freecodecamp.org/learn"}]},
            {"day": 3, "title": "Hands-On Drills", "task": f"Complete practical exercises and flashcards for {weakness}.", "resources": [{"name": "GeeksforGeeks", "url": "https://www.geeksforgeeks.org/"}]},
            {"day": 4, "title": "Applied Mini-Build", "task": f"Implement a focused mini-feature demonstrating {weakness} for {target_role}.", "resources": [{"name": "GitHub", "url": "https://github.com/"}]},
            {"day": 5, "title": "Debugging & Edge Cases", "task": "Test failure cases, performance, and document learnings.", "resources": [{"name": "Microsoft Learn", "url": "https://learn.microsoft.com/"}]},
            {"day": 6, "title": "Timed Quiz / Mock Check", "task": "Complete a timed assessment and log your score.", "resources": [{"name": "IndiaBIX", "url": "https://www.indiabix.com/"}]},
            {"day": 7, "title": "Role Readiness Recalculation", "task": "Update skill proficiency and run an AI Mock Interview.", "resources": [{"name": "Placement Pulse Job Readiness", "url": "#job-readiness"}]},
        ]

    for d in days:
        d["completed"] = False

    return {
        "id": f"rescue_{datetime.now().strftime('%Y%m%d%H%M%S')}",
        "detectedWeakness": weakness,
        "reason": weakness_reason,
        "targetRole": target_role,
        "createdAt": datetime.now().strftime("%Y-%m-%dT%H:%M:%S"),
        "days": days,
        "completionPercent": 0,
    }


def generate_interview_questions(mode: str, target_role: str, weak_topics: list[str]) -> list[dict[str, str]]:
    """Generate role- and mode-tailored mock interview questions."""
    mode_norm = mode.strip().upper()
    weak_focus = weak_topics[0] if weak_topics else "Graphs & Dynamic Programming"

    if mode_norm == "HR":
        return [
            {
                "id": "q1",
                "prompt": f"Tell me about yourself and why you are specifically targeting the {target_role} role.",
                "rubricKeywords": ["project", "learn", "role", "team", "impact", "goal"],
            },
            {
                "id": "q2",
                "prompt": "Describe a technical challenge or conflict you faced in a project (use Situation, Task, Action, Result).",
                "rubricKeywords": ["situation", "task", "action", "result", "debug", "collaborat", "resolv"],
            },
            {
                "id": "q3",
                "prompt": "What is one technical weakness you identified during placement prep, and how are you actively closing it?",
                "rubricKeywords": ["improv", "practice", "learn", "plan", "measur", "progress"],
            },
        ]
    if mode_norm == "DSA":
        return [
            {
                "id": "q1",
                "prompt": f"Focused on {weak_focus}: How would you detect a cycle in a directed graph (e.g., Course Schedule), and what is the time and space complexity?",
                "rubricKeywords": ["dfs", "bfs", "kahn", "indegree", "visited", "recursion", "o(v+e)", "complexity", "queue"],
            },
            {
                "id": "q2",
                "prompt": "Explain how Sliding Window or Hash Maps optimize brute-force O(N^2) subarray/substring problems to O(N). Give an example.",
                "rubricKeywords": ["pointer", "window", "hash", "o(n)", "prefix", "frequency", "edge"],
            },
            {
                "id": "q3",
                "prompt": "How do you decide between Memoization (Top-Down) and Tabulation (Bottom-Up) in Dynamic Programming?",
                "rubricKeywords": ["subproblem", "state", "recurrence", "stack", "space", "iterative", "overlapping"],
            },
        ]

    # Technical (Role-aware)
    if "data" in target_role.lower() or "ai" in target_role.lower() or "ml" in target_role.lower():
        return [
            {
                "id": "q1",
                "prompt": f"As a {target_role} candidate: How do you handle missing values, outliers, and class imbalance before modeling?",
                "rubricKeywords": ["imput", "median", "smote", "scale", "normaliz", "leakage", "validation"],
            },
            {
                "id": "q2",
                "prompt": "Explain the difference between WHERE and HAVING in SQL, and how window functions (RANK/ROW_NUMBER) differ from GROUP BY.",
                "rubricKeywords": ["aggregate", "group", "filter", "partition", "over", "row", "where"],
            },
            {
                "id": "q3",
                "prompt": "Which evaluation metrics would you choose for a skewed fraud-detection dataset vs a regression forecast, and why?",
                "rubricKeywords": ["precision", "recall", "f1", "roc", "rmse", "mae", "accuracy"],
            },
        ]
    if "frontend" in target_role.lower():
        return [
            {
                "id": "q1",
                "prompt": "Explain how React reconciliation / Virtual DOM works and when you would optimize unnecessary re-renders.",
                "rubricKeywords": ["state", "props", "memo", "key", "diff", "render", "effect"],
            },
            {
                "id": "q2",
                "prompt": "How do you ensure web accessibility (a11y) and optimize Largest Contentful Paint (LCP) in a web app?",
                "rubricKeywords": ["aria", "semantic", "keyboard", "contrast", "lazy", "image", "bundle"],
            },
            {
                "id": "q3",
                "prompt": "Explain CORS, JWT vs HTTP-only cookies, and how you handle API error states gracefully in the UI.",
                "rubricKeywords": ["header", "cookie", "xss", "csrf", "loading", "retry", "status"],
            },
        ]

    return [
        {
            "id": "q1",
            "prompt": f"For a {target_role} interview: How do B-Tree indexes speed up SQL queries, and what trade-offs do indexes introduce on writes?",
            "rubricKeywords": ["index", "lookup", "insert", "update", "b-tree", "scan", "storage"],
        },
        {
            "id": "q2",
            "prompt": "Design a REST API for an idempotent payment or booking endpoint. How do you handle authentication, validation, and concurrency?",
            "rubricKeywords": ["idempotency", "jwt", "status", "lock", "transaction", "acid", "rate"],
        },
        {
            "id": "q3",
            "prompt": "What causes N+1 query bottlenecks in backend services, and how do caching and connection pooling help scale?",
            "rubricKeywords": ["join", "batch", "redis", "cache", "ttl", "pool", "latency"],
        },
    ]


def evaluate_mock_interview(mode: str, target_role: str, qa_pairs: list[dict[str, Any]]) -> dict[str, Any]:
    """Evaluate submitted mock interview answers and generate structured rubric scores & feedback."""
    tech_scores: list[int] = []
    comm_scores: list[int] = []
    ps_scores: list[int] = []
    evaluated_qa: list[dict[str, Any]] = []
    strengths: list[str] = []
    improvements: list[str] = []

    for idx, item in enumerate(qa_pairs, 1):
        ans = str(item.get("answer", "")).strip()
        keywords = [str(k).lower() for k in item.get("rubricKeywords", [])]
        words = ans.split()
        word_count = len(words)

        lower_ans = ans.lower()
        kw_hits = sum(1 for kw in keywords if kw in lower_ans) if keywords else 0
        kw_ratio = (kw_hits / max(1, len(keywords))) if keywords else 0.5

        # Communication: clarity, length, structured phrasing
        if word_count >= 40:
            comm = 84
        elif word_count >= 20:
            comm = 72
        elif word_count >= 8:
            comm = 56
        else:
            comm = 35

        # Technical depth
        tech = int(min(95, 40 + kw_ratio * 50 + (10 if word_count >= 25 else 0)))
        # Problem solving (mentions trade-offs, complexity, edge cases, examples)
        ps_bonus = sum(
            1 for marker in ["example", "because", "trade", "complexity", "edge", "o(", "result", "scale"]
            if marker in lower_ans
        )
        ps = int(min(94, 42 + kw_ratio * 35 + ps_bonus * 8))

        q_score = round((tech + comm + ps) / 3)
        tech_scores.append(tech)
        comm_scores.append(comm)
        ps_scores.append(ps)

        if word_count < 15:
            note = "Answer is too brief; expand with concrete technical mechanisms and an example."
            improvements.append(f"Q{idx}: Elaborate further with examples and step-by-step reasoning.")
        elif kw_hits < max(2, len(keywords) // 3):
            note = "Clear explanation, but missed key technical concepts expected in interviews."
            improvements.append(f"Q{idx}: Incorporate core concepts such as {', '.join(keywords[:3])}.")
        else:
            note = "Well-structured answer hitting key technical principles."
            strengths.append(f"Q{idx}: Strong domain vocabulary and logical structure.")

        evaluated_qa.append(
            {
                "question": item.get("prompt", ""),
                "answer": ans,
                "score": q_score,
                "notes": note,
            }
        )

    avg_tech = round(sum(tech_scores) / max(1, len(tech_scores)))
    avg_comm = round(sum(comm_scores) / max(1, len(comm_scores)))
    avg_ps = round(sum(ps_scores) / max(1, len(ps_scores)))
    confidence = round((avg_comm * 0.6 + avg_tech * 0.4))
    overall = round(avg_tech * 0.35 + avg_ps * 0.30 + avg_comm * 0.20 + confidence * 0.15)

    if not strengths:
        strengths.append("Completed all prompts in a structured session.")
    if not improvements:
        improvements.append("Add quantitative impact metrics and edge-case walkthroughs to push past 90/100.")

    summary_feedback = (
        f"Evaluated {len(evaluated_qa)} {mode} question(s) for {target_role}. "
        f"Overall readiness is {overall}/100. "
        + ("Strong foundational clarity; sharpen depth on edge cases and trade-offs." if overall >= 72 else "Focus on deeper technical specifics, time/space analysis, and structured STAR examples.")
    )

    return {
        "mode": mode,
        "source": "AI Mock Interview",
        "role": target_role,
        "date": datetime.now().strftime("%Y-%m-%d"),
        "technicalScore": avg_tech,
        "communicationScore": avg_comm,
        "problemSolvingScore": avg_ps,
        "confidenceScore": confidence,
        "overallScore": overall,
        "feedback": summary_feedback,
        "strengths": strengths[:4],
        "improvementAreas": improvements[:4],
        "qa": evaluated_qa,
    }


def evaluate_project(project: dict[str, Any], target_role: str) -> dict[str, Any]:
    """Evaluate project quality from description, technologies, docs, testing, and role fit (never commit count alone)."""
    desc = str(project.get("description") or "").strip()
    techs = [
        str(t).strip()
        for field in ("languages", "frameworks", "tools", "technologies")
        for t in project.get(field, [])
        if str(t).strip()
    ]
    tech_lower = {t.lower() for t in techs}
    has_readme = bool(project.get("hasReadme", True))
    has_tests = bool(project.get("hasTests", False))
    has_deploy = bool(str(project.get("deployedUrl", "")).strip())
    has_repo = bool(str(project.get("repoUrl", "")).strip())

    role_req = ROLE_SKILL_MATRIX.get(target_role, ROLE_SKILL_MATRIX["Software Developer"])["requiredSkills"]
    role_skill_names = [str(r["skill"]).lower() for r in role_req]  # type: ignore[index]
    role_overlap = sum(
        1 for rs in role_skill_names if any(rs in tl or tl in rs for tl in tech_lower)
    )

    score = 40
    if len(desc) >= 60:
        score += 12
    elif len(desc) >= 25:
        score += 6
    score += min(18, len(tech_lower) * 4)
    score += min(15, role_overlap * 5)
    if has_readme:
        score += 5
    if has_tests:
        score += 6
    if has_deploy:
        score += 4
    score = max(25, min(96, score))

    missing_features: list[str] = []
    tech_improvements: list[str] = []
    rec_techs: list[str] = []
    doc_suggestions: list[str] = []

    if not has_tests:
        missing_features.append("Automated unit & integration test suite")
        rec_techs.append("pytest / Jest / JUnit")
    if not has_deploy:
        missing_features.append("Live deployment or containerized Docker demo")
        rec_techs.append("Docker + Render/Vercel/Railway")
    if not has_readme:
        doc_suggestions.append("Create a detailed README with problem statement, setup steps, and screenshots")
    else:
        doc_suggestions.append("Include an architecture diagram, API/data flow table, and measurable performance benchmarks")
    if not has_repo:
        doc_suggestions.append("Host source code in a public GitHub/GitLab repository with clean commit history")

    if "backend" in target_role.lower():
        if "authentication" not in tech_lower and "auth" not in desc.lower():
            missing_features.append("Role-based authentication / JWT & input validation")
        if "redis" not in tech_lower and "cache" not in desc.lower():
            tech_improvements.append("Introduce caching (Redis) or query indexing for latency optimization")
        rec_techs.extend(["OpenAPI/Swagger", "GitHub Actions CI"])
        role_ideas = ["Idempotent Payment/Booking REST API with Rate Limiting & Async Worker"]
    elif "data" in target_role.lower() or "ai" in target_role.lower():
        if "visual" not in desc.lower() and "dashboard" not in desc.lower():
            missing_features.append("Interactive visualization / KPI summary layer")
        tech_improvements.append("Document data cleaning assumptions, validation splits, and statistical significance")
        rec_techs.extend(["Pandas", "Plotly / Power BI", "MLflow"])
        role_ideas = ["End-to-End Churn & Funnel Analytics Pipeline with Interactive Dashboard"]
    else:
        tech_improvements.append("Add CI workflow (lint + test on pull requests) and structured error handling")
        rec_techs.extend(["GitHub Actions", "Docker"])
        role_ideas = [f"Production-style {target_role} Capstone addressing a real campus or workflow problem"]

    verdict = (
        f"Strong alignment with {target_role} ({role_overlap} core role skill matches)."
        if role_overlap >= 2
        else f"Solid engineering base — add {target_role}-specific technologies to boost role alignment."
    )

    return {
        "score": score,
        "verdict": verdict,
        "missingFeatures": missing_features[:4] or ["CI/CD pipeline badge & error observability"],
        "technicalImprovements": tech_improvements[:3],
        "recommendedTechnologies": list(dict.fromkeys(rec_techs))[:4],
        "documentationSuggestions": doc_suggestions[:3],
        "targetRoleProjectIdeas": role_ideas,
    }
