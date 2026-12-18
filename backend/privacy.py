"""Privacy & Data Protection helpers: granular permissions, imported data deletion, and safe account export."""

from __future__ import annotations

import copy
from datetime import datetime
from typing import Any

DEFAULT_DATA_ACCESS_PERMISSIONS: dict[str, bool] = {
    "codingActivity": True,
    "aptitudePerformance": True,
    "learningProgress": True,
    "repositoryMetadata": True,
    "otherPlatformData": True,
}

CATEGORY_TO_PERMISSION_KEY: dict[str, str] = {
    "Coding Platforms": "codingActivity",
    "Aptitude Platforms": "aptitudePerformance",
    "Learning Platforms": "learningProgress",
    "Project Hosting Platforms": "repositoryMetadata",
    "Mock Interview Platforms": "otherPlatformData",
    "Skill Assessment Platforms": "otherPlatformData",
    "Other Preparation Websites": "otherPlatformData",
}

PERMISSION_CATALOG: list[dict[str, str]] = [
    {
        "key": "codingActivity",
        "label": "Coding and problem-solving activity",
        "description": "Solved/attempted problem counts, topic tags, difficulty, accuracy, and timestamps.",
    },
    {
        "key": "aptitudePerformance",
        "label": "Aptitude performance",
        "description": "Quantitative, Logical Reasoning, Verbal, and Data Interpretation test scores and timing.",
    },
    {
        "key": "learningProgress",
        "label": "Learning progress",
        "description": "Self-reported course enrolments, saved courses, and completion statuses (NPTEL, SWAYAM, etc.).",
    },
    {
        "key": "repositoryMetadata",
        "label": "GitHub or repository information",
        "description": "Public repository names, descriptions, languages, and project metadata (never private source code or tokens).",
    },
    {
        "key": "otherPlatformData",
        "label": "Other supported platform data",
        "description": "Skill badges, mock interview rubric summaries, and custom preparation platform logs.",
    },
]


def ensure_privacy_defaults(workspace: dict[str, Any]) -> dict[str, Any]:
    """Ensure workspace has normalized privacySettings and per-connection permission flags."""
    ps = workspace.setdefault("privacySettings", {})
    da = ps.setdefault("dataAccess", {})
    for k, default_val in DEFAULT_DATA_ACCESS_PERMISSIONS.items():
        if k not in da:
            da[k] = default_val
    ps.setdefault("updatedAt", datetime.now().strftime("%Y-%m-%dT%H:%M:%S"))

    for conn in workspace.get("connectedPlatforms", []):
        if "grantedPermissions" not in conn:
            conn["grantedPermissions"] = list(conn.get("requestedPermissions") or [])
        if "lastSuccessfulSync" not in conn:
            conn["lastSuccessfulSync"] = (
                conn.get("lastSync")
                if conn.get("status") in ("Connected", "Connected (Demo)", "Manual Data Required")
                else None
            )
    return ps


def is_category_permitted(workspace: dict[str, Any], category: str) -> bool:
    """Check whether global Data Access settings permit syncing a given platform category."""
    ps = ensure_privacy_defaults(workspace)
    perm_key = CATEGORY_TO_PERMISSION_KEY.get(category, "otherPlatformData")
    return bool(ps["dataAccess"].get(perm_key, True))


def count_imported_records(workspace: dict[str, Any]) -> dict[str, Any]:
    """Summarize stored records by data category and by source platform for Privacy transparency."""
    coding = workspace.get("codingProblems", [])
    aptitude = workspace.get("aptitudeAttempts", [])
    projects = workspace.get("projects", [])
    interviews = workspace.get("mockInterviews", [])

    platform_counts: dict[str, dict[str, int]] = {}

    def _bump(plat: str, bucket: str) -> None:
        key = plat.strip() or "Manual Entry"
        entry = platform_counts.setdefault(key, {"coding": 0, "aptitude": 0, "projects": 0, "interviews": 0})
        entry[bucket] += 1

    for p in coding:
        _bump(str(p.get("platform") or "Manual Entry"), "coding")
    for a in aptitude:
        _bump(str(a.get("platform") or "Manual Entry"), "aptitude")
    for pr in projects:
        _bump(str(pr.get("platform") or "Manual Entry"), "projects")
    for iv in interviews:
        src = str(iv.get("source") or "AI Mock Interview")
        if src != "AI Mock Interview":
            _bump(src.replace(" (Demo)", ""), "interviews")

    return {
        "totals": {
            "codingProblems": len(coding),
            "aptitudeAttempts": len(aptitude),
            "projects": len(projects),
            "mockInterviews": len(interviews),
            "externalMockInterviews": sum(1 for iv in interviews if iv.get("source") != "AI Mock Interview"),
        },
        "byPlatform": platform_counts,
    }


def delete_imported_data(
    workspace: dict[str, Any],
    scope: str,
    platform_name: str | None = None,
    connection_id: str | None = None,
) -> dict[str, int]:
    """Delete imported/demo/platform-sourced data from local Placement Pulse DB without touching external sites."""
    deleted = {"codingProblems": 0, "aptitudeAttempts": 0, "projects": 0, "mockInterviews": 0}

    if scope == "platform":
        target_conn = None
        if connection_id:
            target_conn = next((c for c in workspace.get("connectedPlatforms", []) if c["id"] == connection_id), None)
        target_name = (platform_name or (target_conn.get("name") if target_conn else "") or "").strip().lower()
        if not target_name:
            return deleted

        orig_coding = workspace.get("codingProblems", [])
        kept_coding = [p for p in orig_coding if str(p.get("platform", "")).strip().lower() != target_name]
        deleted["codingProblems"] = len(orig_coding) - len(kept_coding)
        workspace["codingProblems"] = kept_coding

        orig_apt = workspace.get("aptitudeAttempts", [])
        kept_apt = [a for a in orig_apt if str(a.get("platform", "")).strip().lower() != target_name]
        deleted["aptitudeAttempts"] = len(orig_apt) - len(kept_apt)
        workspace["aptitudeAttempts"] = kept_apt

        orig_proj = workspace.get("projects", [])
        kept_proj = [pr for pr in orig_proj if str(pr.get("platform", "")).strip().lower() != target_name]
        deleted["projects"] = len(orig_proj) - len(kept_proj)
        workspace["projects"] = kept_proj

        orig_int = workspace.get("mockInterviews", [])
        kept_int = [
            iv for iv in orig_int
            if target_name not in str(iv.get("source", "")).strip().lower()
        ]
        deleted["mockInterviews"] = len(orig_int) - len(kept_int)
        workspace["mockInterviews"] = kept_int

        if target_conn:
            target_conn["importedData"] = {}
            target_conn["importedSummary"] = "Imported data deleted by student."
        return deleted

    if scope in ("coding", "all_imported"):
        orig = workspace.get("codingProblems", [])
        if scope == "all_imported":
            kept = []
        else:
            kept = []
        deleted["codingProblems"] = len(orig) - len(kept)
        workspace["codingProblems"] = kept

    if scope in ("aptitude", "all_imported"):
        orig = workspace.get("aptitudeAttempts", [])
        deleted["aptitudeAttempts"] = len(orig)
        workspace["aptitudeAttempts"] = []

    if scope in ("projects", "all_imported"):
        orig = workspace.get("projects", [])
        deleted["projects"] = len(orig)
        workspace["projects"] = []

    if scope in ("interviews", "all_imported"):
        orig = workspace.get("mockInterviews", [])
        if scope == "interviews":
            kept = [iv for iv in orig if iv.get("source") == "AI Mock Interview"]
        else:
            kept = []
        deleted["mockInterviews"] = len(orig) - len(kept)
        workspace["mockInterviews"] = kept

    if scope == "all_imported":
        for conn in workspace.get("connectedPlatforms", []):
            conn["importedData"] = {}
            conn["importedSummary"] = "Imported data deleted by student."

    return deleted


def build_account_data_export(user: dict[str, Any], workspace: dict[str, Any]) -> dict[str, Any]:
    """Build a sanitized full export of the student's stored Placement Pulse data (excludes password hashes/salts)."""
    ensure_privacy_defaults(workspace)
    return {
        "exportedAt": datetime.now().strftime("%Y-%m-%dT%H:%M:%S"),
        "notice": "Personal Placement Pulse account data export. Password hashes and server signing secrets are never included.",
        "account": {
            "id": user.get("id"),
            "email": user.get("email"),
            "createdAt": user.get("createdAt"),
            "isDemoAccount": bool(user.get("isDemoAccount")),
        },
        "profile": copy.deepcopy(workspace.get("profile", {})),
        "privacySettings": copy.deepcopy(workspace.get("privacySettings", {})),
        "connectedPlatforms": copy.deepcopy(workspace.get("connectedPlatforms", [])),
        "codingProblems": copy.deepcopy(workspace.get("codingProblems", [])),
        "aptitudeAttempts": copy.deepcopy(workspace.get("aptitudeAttempts", [])),
        "mockInterviews": copy.deepcopy(workspace.get("mockInterviews", [])),
        "projects": copy.deepcopy(workspace.get("projects", [])),
        "goals": copy.deepcopy(workspace.get("goals", [])),
        "courseStates": copy.deepcopy(workspace.get("courseStates", {})),
        "recommendationStates": copy.deepcopy(workspace.get("recommendationStates", {})),
        "rescuePlan": copy.deepcopy(workspace.get("rescuePlan")),
        "readinessHistory": copy.deepcopy(workspace.get("readinessHistory", [])),
        "activities": copy.deepcopy(workspace.get("activities", [])),
    }


def sanitize_http_url(raw_url: str) -> str:
    """Validate and sanitize URLs to allow only safe http/https schemes."""
    cleaned = str(raw_url or "").strip()
    if not cleaned:
        return ""
    lower = cleaned.lower()
    if lower.startswith(("javascript:", "data:", "vbscript:", "file:")):
        raise ValueError("Unsafe URL scheme rejected.")
    if not lower.startswith(("http://", "https://")):
        cleaned = "https://" + cleaned
    return cleaned
