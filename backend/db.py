"""Thread-safe JSON persistence and realistic demonstration dataset seeding."""

from __future__ import annotations

import copy
import json
import secrets
import threading
from datetime import datetime, timedelta
from pathlib import Path
from typing import Any

from .auth import hash_password
from .config import DATA_DIR

DB_LOCK = threading.RLock()
DB_PATH = DATA_DIR / "db.json"


def _days_ago(days: int) -> str:
    return (datetime.now() - timedelta(days=days)).strftime("%Y-%m-%d")


def _iso_hours_ago(hours: int) -> str:
    return (datetime.now() - timedelta(hours=hours)).strftime("%Y-%m-%dT%H:%M:%S")


def create_empty_user_workspace(profile: dict[str, Any]) -> dict[str, Any]:
    """Create a clean workspace for a newly registered student (includes NPTEL & SWAYAM by default)."""
    now_iso = datetime.now().strftime("%Y-%m-%dT%H:%M:%S")
    return {
        "profile": profile,
        "connectedPlatforms": [
            {
                "id": "conn_nptel_default",
                "platformId": "nptel",
                "name": "NPTEL",
                "url": "https://www.nptel.ac.in/courses",
                "profileUrl": "https://www.nptel.ac.in/courses",
                "category": "Learning Platforms",
                "logoKey": "nptel",
                "username": profile.get("email", "").split("@")[0] or "student",
                "status": "Manual Data Required",
                "connectionType": "Default Course Discovery",
                "isDemo": False,
                "lastSync": now_iso,
                "requestedPermissions": ["Track self-reported NPTEL course enrolments and completion status"],
                "importedSummary": "Official course discovery enabled; update course statuses manually.",
                "importedData": {"coursesDiscovered": 2, "note": "Manual progress tracking"},
            },
            {
                "id": "conn_swayam_default",
                "platformId": "swayam",
                "name": "SWAYAM",
                "url": "https://swayam.gov.in/",
                "profileUrl": "https://swayam.gov.in/",
                "category": "Learning Platforms",
                "logoKey": "swayam",
                "username": profile.get("email", "").split("@")[0] or "student",
                "status": "Manual Data Required",
                "connectionType": "Default Course Discovery",
                "isDemo": False,
                "lastSync": now_iso,
                "requestedPermissions": ["Track self-reported SWAYAM course enrolments and certificates"],
                "importedSummary": "Official course discovery enabled; update course statuses manually.",
                "importedData": {"coursesDiscovered": 2, "note": "Manual progress tracking"},
            },
        ],
        "codingProblems": [],
        "aptitudeAttempts": [],
        "mockInterviews": [],
        "projects": [],
        "goals": [
            {
                "id": "goal_1",
                "title": "Connect your primary coding and GitHub platforms",
                "cadence": "Daily",
                "category": "Learning Goals",
                "completed": False,
                "dueDate": _days_ago(0),
            },
            {
                "id": "goal_2",
                "title": "Solve 3 Arrays & Strings problems",
                "cadence": "Daily",
                "category": "Coding Goals",
                "completed": False,
                "dueDate": _days_ago(0),
            },
        ],
        "streakDays": 1,
        "rescuePlan": None,
        "customJobRole": {
            "roleName": "",
            "jobDescription": "",
            "manualSkills": [],
        },
        "courseStates": {},
        "recommendationStates": {},
        "readinessHistory": [
            {"label": "Week 1", "score": 25, "coding": 15, "aptitude": 10, "interview": 10, "projects": 20}
        ],
        "activities": [
            {
                "id": "act_welcome",
                "type": "profile",
                "title": "Created Placement Pulse account",
                "detail": f"Target role set to {profile.get('targetJobRole', 'Software Developer')}",
                "timestamp": now_iso,
            }
        ],
    }


def _seed_aarav_workspace() -> dict[str, Any]:
    """Rich demonstration data for Aarav Sharma (Backend Developer candidate)."""
    profile = {
        "fullName": "Aarav Sharma",
        "email": "aarav.sharma@college.edu",
        "college": "National Institute of Technology, Surathkal",
        "degree": "B.Tech",
        "department": "Computer Science & Engineering",
        "graduationYear": 2027,
        "currentAcademicYear": "3rd Year (Pre-Final)",
        "targetJobRole": "Backend Developer",
        "preferredCompanies": ["Atlassian", "Razorpay", "Amazon", "Flipkart", "Zoho"],
        "careerGoals": "Secure a Backend Software Engineering offer with strong distributed systems, SQL, and API architecture skills.",
        "technicalInterests": ["Distributed Systems", "REST & GraphQL APIs", "Database Internals", "Cloud Infrastructure"],
        "programmingLanguages": ["Python", "Java", "SQL", "JavaScript"],
        "existingTechnicalSkills": [
            {"name": "Programming Fundamentals", "level": 82},
            {"name": "Data Structures and Algorithms", "level": 72},
            {"name": "Python", "level": 80},
            {"name": "Java", "level": 75},
            {"name": "Backend Frameworks", "level": 68},
            {"name": "REST APIs", "level": 70},
            {"name": "SQL", "level": 48},
            {"name": "Database Management", "level": 50},
            {"name": "Git", "level": 78},
            {"name": "Authentication", "level": 42},
            {"name": "System Design", "level": 35},
            {"name": "Testing", "level": 45},
        ],
        "preferredLearningMethods": ["Hands-on Projects", "Structured Video Courses", "Timed Coding Practice"],
    }

    connected_platforms = [
        {
            "id": "conn_lc",
            "platformId": "leetcode",
            "name": "LeetCode",
            "url": "https://leetcode.com",
            "profileUrl": "https://leetcode.com/u/aarav_codes",
            "category": "Coding Platforms",
            "logoKey": "leetcode",
            "username": "aarav_codes",
            "status": "Connected (Demo)",
            "connectionType": "Simulated OAuth / Demo Sync",
            "isDemo": True,
            "lastSync": _iso_hours_ago(3),
            "requestedPermissions": [
                "Read public profile username and ranking",
                "Read solved problem counts by difficulty and topic tags",
            ],
            "importedSummary": "Imported 24 demonstration problems across 10 topic tags",
            "importedData": {"totalSolved": 18, "attempted": 24, "ranking": 184210, "demo": True},
        },
        {
            "id": "conn_cf",
            "platformId": "codeforces",
            "name": "Codeforces",
            "url": "https://codeforces.com",
            "profileUrl": "https://codeforces.com/profile/aarav_cf",
            "category": "Coding Platforms",
            "logoKey": "codeforces",
            "username": "aarav_cf",
            "status": "Connected (Demo)",
            "connectionType": "Demo Sync (Public API Ready)",
            "isDemo": True,
            "lastSync": _iso_hours_ago(8),
            "requestedPermissions": [
                "Read public handle rating and contest rank",
                "Read public submission problem tags and verdicts",
            ],
            "importedSummary": "Imported 10 contest & practice submissions (Max Rating: 1312 - Pupil)",
            "importedData": {"rating": 1312, "rank": "Pupil", "submissions": 10, "demo": True},
        },
        {
            "id": "conn_gfg",
            "platformId": "geeksforgeeks",
            "name": "GeeksforGeeks",
            "url": "https://www.geeksforgeeks.org",
            "profileUrl": "https://www.geeksforgeeks.org/user/aarav_gfg",
            "category": "Coding Platforms",
            "logoKey": "geeksforgeeks",
            "username": "aarav_gfg",
            "status": "Connected (Demo)",
            "connectionType": "Simulated Demo Sync",
            "isDemo": True,
            "lastSync": _iso_hours_ago(14),
            "requestedPermissions": ["Read topic-wise solved practice problems"],
            "importedSummary": "Imported 8 practice problems (includes shared classics deduplicated with LeetCode)",
            "importedData": {"codingScore": 420, "streak": 6, "demo": True},
        },
        {
            "id": "conn_indiabix",
            "platformId": "indiabix",
            "name": "IndiaBIX",
            "url": "https://www.indiabix.com",
            "profileUrl": "https://www.indiabix.com",
            "category": "Aptitude Platforms",
            "logoKey": "indiabix",
            "username": "aarav.sharma",
            "status": "Manual Data Required",
            "connectionType": "Manual Import",
            "isDemo": False,
            "lastSync": _iso_hours_ago(24),
            "requestedPermissions": ["Store manually logged Quantitative, Logical & Verbal test results"],
            "importedSummary": "6 manually logged placement aptitude practice sessions",
            "importedData": {"loggedTests": 6},
        },
        {
            "id": "conn_pramp",
            "platformId": "pramp",
            "name": "Pramp",
            "url": "https://www.pramp.com",
            "profileUrl": "https://www.pramp.com",
            "category": "Mock Interview Platforms",
            "logoKey": "pramp",
            "username": "aarav_sharma",
            "status": "Connected (Demo)",
            "connectionType": "Simulated Demo Sync",
            "isDemo": True,
            "lastSync": _iso_hours_ago(48),
            "requestedPermissions": ["Read peer mock interview dates, topics, and rubric ratings"],
            "importedSummary": "2 peer technical interview logs imported",
            "importedData": {"sessions": 2, "demo": True},
        },
        {
            "id": "conn_github",
            "platformId": "github",
            "name": "GitHub",
            "url": "https://github.com",
            "profileUrl": "https://github.com/aarav-sharma-dev",
            "category": "Project Hosting Platforms",
            "logoKey": "github",
            "username": "aarav-sharma-dev",
            "status": "Connected (Demo)",
            "connectionType": "Demo Sync (Public API Supported)",
            "isDemo": True,
            "lastSync": _iso_hours_ago(5),
            "requestedPermissions": ["Read public user profile and repository list"],
            "importedSummary": "3 repositories imported (Python, Java, JS)",
            "importedData": {"repos": 3, "demo": True},
        },
        {
            "id": "conn_nptel",
            "platformId": "nptel",
            "name": "NPTEL",
            "url": "https://www.nptel.ac.in/courses",
            "profileUrl": "https://www.nptel.ac.in/courses",
            "category": "Learning Platforms",
            "logoKey": "nptel",
            "username": "aarav.sharma",
            "status": "Manual Data Required",
            "connectionType": "Default Course Discovery",
            "isDemo": False,
            "lastSync": _iso_hours_ago(12),
            "requestedPermissions": ["Track self-reported NPTEL course enrolments and completion status"],
            "importedSummary": "1 course In Progress (Database Management System)",
            "importedData": {"activeCourse": "Database Management System"},
        },
        {
            "id": "conn_swayam",
            "platformId": "swayam",
            "name": "SWAYAM",
            "url": "https://swayam.gov.in/",
            "profileUrl": "https://swayam.gov.in/",
            "category": "Learning Platforms",
            "logoKey": "swayam",
            "username": "aarav.sharma",
            "status": "Manual Data Required",
            "connectionType": "Default Course Discovery",
            "isDemo": False,
            "lastSync": _iso_hours_ago(12),
            "requestedPermissions": ["Track self-reported SWAYAM course enrolments and certificates"],
            "importedSummary": "Default Indian MOOC integration active",
            "importedData": {"coursesTracked": 1},
        },
        {
            "id": "conn_hackerrank",
            "platformId": "hackerrank",
            "name": "HackerRank",
            "url": "https://www.hackerrank.com",
            "profileUrl": "https://www.hackerrank.com/profile/aarav_hr",
            "category": "Skill Assessment Platforms",
            "logoKey": "hackerearth" if False else "hackerrank",
            "username": "aarav_hr",
            "status": "Connected (Demo)",
            "connectionType": "Simulated Demo Sync",
            "isDemo": True,
            "lastSync": _iso_hours_ago(30),
            "requestedPermissions": ["Read verified skill badges and domain stars"],
            "importedSummary": "4-star Problem Solving, 2-star SQL badge (Demo)",
            "importedData": {"badges": ["Problem Solving (4*)", "Python (4*)", "SQL (2*)"], "demo": True},
        },
    ]

    coding_problems = [
        # Arrays & Strings (Strong)
        {"id": "p1", "title": "Two Sum", "canonicalKey": "two-sum", "platform": "LeetCode", "rawTopic": "Array", "category": "Arrays and Strings", "subtopic": "One-Dimensional Arrays", "difficulty": "Easy", "status": "Solved", "attempts": 1, "accuracy": 100, "timeMinutes": 9, "lastPracticed": _days_ago(1), "isDemo": True},
        {"id": "p2", "title": "Two Sum", "canonicalKey": "two-sum", "platform": "GeeksforGeeks", "rawTopic": "Arrays", "category": "Arrays and Strings", "subtopic": "One-Dimensional Arrays", "difficulty": "Easy", "status": "Solved", "attempts": 1, "accuracy": 100, "timeMinutes": 10, "lastPracticed": _days_ago(3), "isDemo": True},
        {"id": "p3", "title": "Longest Substring Without Repeating Characters", "canonicalKey": "longest-substring-no-repeat", "platform": "LeetCode", "rawTopic": "Sliding Window", "category": "Arrays and Strings", "subtopic": "Sliding Window", "difficulty": "Medium", "status": "Solved", "attempts": 2, "accuracy": 85, "timeMinutes": 22, "lastPracticed": _days_ago(2), "isDemo": True},
        {"id": "p4", "title": "Maximum Subarray", "canonicalKey": "maximum-subarray", "platform": "LeetCode", "rawTopic": "Kadane's Algorithm", "category": "Arrays and Strings", "subtopic": "Kadane's Algorithm", "difficulty": "Medium", "status": "Solved", "attempts": 1, "accuracy": 100, "timeMinutes": 14, "lastPracticed": _days_ago(4), "isDemo": True},
        {"id": "p5", "title": "Container With Most Water", "canonicalKey": "container-most-water", "platform": "LeetCode", "rawTopic": "Two Pointers", "category": "Arrays and Strings", "subtopic": "Two Pointers", "difficulty": "Medium", "status": "Solved", "attempts": 1, "accuracy": 100, "timeMinutes": 16, "lastPracticed": _days_ago(5), "isDemo": True},
        {"id": "p6", "title": "Subarray Sum Equals K", "canonicalKey": "subarray-sum-k", "platform": "GeeksforGeeks", "rawTopic": "Prefix Sum", "category": "Arrays and Strings", "subtopic": "Prefix Sums", "difficulty": "Medium", "status": "Solved", "attempts": 2, "accuracy": 80, "timeMinutes": 24, "lastPracticed": _days_ago(6), "isDemo": True},
        # Hashing & Stacks
        {"id": "p7", "title": "Group Anagrams", "canonicalKey": "group-anagrams", "platform": "LeetCode", "rawTopic": "Hash Table", "category": "Hashing", "subtopic": "Hash Maps", "difficulty": "Medium", "status": "Solved", "attempts": 1, "accuracy": 100, "timeMinutes": 15, "lastPracticed": _days_ago(3), "isDemo": True},
        {"id": "p8", "title": "Valid Parentheses", "canonicalKey": "valid-parentheses", "platform": "LeetCode", "rawTopic": "Stack", "category": "Stacks and Queues", "subtopic": "Stacks", "difficulty": "Easy", "status": "Solved", "attempts": 1, "accuracy": 100, "timeMinutes": 8, "lastPracticed": _days_ago(7), "isDemo": True},
        {"id": "p9", "title": "Daily Temperatures", "canonicalKey": "daily-temperatures", "platform": "LeetCode", "rawTopic": "Monotonic Stack", "category": "Stacks and Queues", "subtopic": "Monotonic Stacks", "difficulty": "Medium", "status": "Solved", "attempts": 2, "accuracy": 75, "timeMinutes": 26, "lastPracticed": _days_ago(8), "isDemo": True},
        # Searching & Sorting + Linked Lists
        {"id": "p10", "title": "Search in Rotated Sorted Array", "canonicalKey": "search-rotated-sorted", "platform": "LeetCode", "rawTopic": "Binary Search", "category": "Searching and Sorting", "subtopic": "Binary Search", "difficulty": "Medium", "status": "Solved", "attempts": 1, "accuracy": 90, "timeMinutes": 18, "lastPracticed": _days_ago(4), "isDemo": True},
        {"id": "p11", "title": "Reverse Linked List", "canonicalKey": "reverse-linked-list", "platform": "GeeksforGeeks", "rawTopic": "Linked List", "category": "Linked Lists", "subtopic": "Reversal", "difficulty": "Easy", "status": "Solved", "attempts": 1, "accuracy": 100, "timeMinutes": 11, "lastPracticed": _days_ago(9), "isDemo": True},
        {"id": "p12", "title": "Merge Two Sorted Lists", "canonicalKey": "merge-two-sorted-lists", "platform": "LeetCode", "rawTopic": "Linked List", "category": "Linked Lists", "subtopic": "Merging", "difficulty": "Easy", "status": "Solved", "attempts": 1, "accuracy": 100, "timeMinutes": 12, "lastPracticed": _days_ago(9), "isDemo": True},
        # Trees (Moderate)
        {"id": "p13", "title": "Binary Tree Level Order Traversal", "canonicalKey": "bt-level-order", "platform": "LeetCode", "rawTopic": "Tree", "category": "Trees", "subtopic": "Tree Traversals", "difficulty": "Medium", "status": "Solved", "attempts": 1, "accuracy": 90, "timeMinutes": 17, "lastPracticed": _days_ago(11), "isDemo": True},
        {"id": "p14", "title": "Lowest Common Ancestor of a BST", "canonicalKey": "lca-bst", "platform": "GeeksforGeeks", "rawTopic": "Binary Search Tree", "category": "Trees", "subtopic": "Lowest Common Ancestor", "difficulty": "Medium", "status": "Solved", "attempts": 2, "accuracy": 70, "timeMinutes": 23, "lastPracticed": _days_ago(15), "isDemo": True},
        # Graphs (Detected Weakness!)
        {"id": "p15", "title": "Course Schedule", "canonicalKey": "course-schedule", "platform": "LeetCode", "rawTopic": "Topological Sort", "category": "Graphs", "subtopic": "Topological Sorting", "difficulty": "Medium", "status": "Attempted", "attempts": 4, "accuracy": 25, "timeMinutes": 45, "lastPracticed": _days_ago(19), "isDemo": True},
        {"id": "p16", "title": "Network Delay Time", "canonicalKey": "network-delay-time", "platform": "LeetCode", "rawTopic": "Shortest Path", "category": "Graphs", "subtopic": "Shortest Paths", "difficulty": "Medium", "status": "Attempted", "attempts": 3, "accuracy": 33, "timeMinutes": 42, "lastPracticed": _days_ago(22), "isDemo": True},
        {"id": "p17", "title": "Dijkstra Shortest Reach", "canonicalKey": "dijkstra-shortest-reach", "platform": "Codeforces", "rawTopic": "graphs", "category": "Graphs", "subtopic": "Shortest Paths", "difficulty": "Hard", "status": "Attempted", "attempts": 3, "accuracy": 20, "timeMinutes": 52, "lastPracticed": _days_ago(24), "isDemo": True},
        {"id": "p18", "title": "Number of Islands", "canonicalKey": "number-of-islands", "platform": "LeetCode", "rawTopic": "DFS", "category": "Graphs", "subtopic": "DFS", "difficulty": "Medium", "status": "Solved", "attempts": 2, "accuracy": 65, "timeMinutes": 28, "lastPracticed": _days_ago(18), "isDemo": True},
        # Dynamic Programming (Weakness)
        {"id": "p19", "title": "Coin Change", "canonicalKey": "coin-change", "platform": "LeetCode", "rawTopic": "Dynamic Programming", "category": "Dynamic Programming", "subtopic": "One-Dimensional DP", "difficulty": "Medium", "status": "Attempted", "attempts": 4, "accuracy": 30, "timeMinutes": 40, "lastPracticed": _days_ago(16), "isDemo": True},
        {"id": "p20", "title": "Longest Increasing Subsequence", "canonicalKey": "lis", "platform": "Codeforces", "rawTopic": "dp", "category": "Dynamic Programming", "subtopic": "Longest Increasing Subsequence", "difficulty": "Medium", "status": "Attempted", "attempts": 3, "accuracy": 35, "timeMinutes": 38, "lastPracticed": _days_ago(21), "isDemo": True},
        {"id": "p21", "title": "Climbing Stairs", "canonicalKey": "climbing-stairs", "platform": "LeetCode", "rawTopic": "Memoization", "category": "Dynamic Programming", "subtopic": "Memoization", "difficulty": "Easy", "status": "Solved", "attempts": 1, "accuracy": 100, "timeMinutes": 8, "lastPracticed": _days_ago(12), "isDemo": True},
        # SQL (Weakness critical for Backend Developer!)
        {"id": "p22", "title": "Department Highest Salary", "canonicalKey": "dept-highest-salary", "platform": "LeetCode", "rawTopic": "Database", "category": "Additional Domains", "subtopic": "SQL", "difficulty": "Medium", "status": "Attempted", "attempts": 3, "accuracy": 40, "timeMinutes": 32, "lastPracticed": _days_ago(14), "isDemo": True},
        {"id": "p23", "title": "Second Highest Salary", "canonicalKey": "second-highest-salary", "platform": "HackerRank", "rawTopic": "SQL", "category": "Additional Domains", "subtopic": "SQL", "difficulty": "Easy", "status": "Solved", "attempts": 2, "accuracy": 60, "timeMinutes": 18, "lastPracticed": _days_ago(10), "isDemo": True},
        # Codeforces Competitive / Math
        {"id": "p24", "title": "Watermelon & Divisibility", "canonicalKey": "cf-divisibility", "platform": "Codeforces", "rawTopic": "math", "category": "Mathematics and Number Theory", "subtopic": "Modular Arithmetic", "difficulty": "Easy", "status": "Solved", "attempts": 1, "accuracy": 100, "timeMinutes": 7, "lastPracticed": _days_ago(6), "isDemo": True},
        {"id": "p25", "title": "BerSU Ball", "canonicalKey": "cf-bersu-ball", "platform": "Codeforces", "rawTopic": "greedy", "category": "Greedy Algorithms", "subtopic": "Activity Selection", "difficulty": "Medium", "status": "Solved", "attempts": 2, "accuracy": 75, "timeMinutes": 21, "lastPracticed": _days_ago(5), "isDemo": True},
        {"id": "p26", "title": "Registration System", "canonicalKey": "cf-reg-sys", "platform": "Codeforces", "rawTopic": "constructive algorithms", "category": "Additional Domains", "subtopic": "Competitive Programming", "difficulty": "Easy", "status": "Solved", "attempts": 1, "accuracy": 100, "timeMinutes": 11, "lastPracticed": _days_ago(3), "isDemo": True},
    ]

    aptitude_attempts = [
        {"id": "apt1", "platform": "IndiaBIX", "section": "Quantitative Aptitude", "topic": "Percentages", "score": 17, "total": 20, "accuracy": 85.0, "timeTakenMinutes": 18, "date": _days_ago(12), "source": "Manual Entry"},
        {"id": "apt2", "platform": "IndiaBIX", "section": "Quantitative Aptitude", "topic": "Time, Speed and Distance", "score": 12, "total": 20, "accuracy": 60.0, "timeTakenMinutes": 24, "date": _days_ago(9), "source": "Manual Entry"},
        {"id": "apt3", "platform": "IndiaBIX", "section": "Logical Reasoning", "topic": "Syllogisms", "score": 16, "total": 20, "accuracy": 80.0, "timeTakenMinutes": 16, "date": _days_ago(7), "source": "Manual Entry"},
        {"id": "apt4", "platform": "IndiaBIX", "section": "Logical Reasoning", "topic": "Seating Arrangements", "score": 11, "total": 20, "accuracy": 55.0, "timeTakenMinutes": 26, "date": _days_ago(5), "source": "Manual Entry"},
        {"id": "apt5", "platform": "IndiaBIX", "section": "Verbal Ability", "topic": "Reading Comprehension", "score": 15, "total": 20, "accuracy": 75.0, "timeTakenMinutes": 19, "date": _days_ago(3), "source": "Manual Entry"},
        {"id": "apt6", "platform": "IndiaBIX", "section": "Data Interpretation", "topic": "Tables", "score": 14, "total": 20, "accuracy": 70.0, "timeTakenMinutes": 21, "date": _days_ago(1), "source": "Manual Entry"},
    ]

    mock_interviews = [
        {
            "id": "int1",
            "mode": "Technical",
            "source": "Pramp (Demo)",
            "role": "Backend Developer",
            "date": _days_ago(10),
            "technicalScore": 74,
            "communicationScore": 78,
            "problemSolvingScore": 72,
            "confidenceScore": 75,
            "overallScore": 75,
            "feedback": "Good explanation of REST API status codes and Python services. Needs deeper clarity on database indexing, ACID isolation levels, and horizontal scaling.",
            "strengths": ["Clear API design terminology", "Clean modular code structure"],
            "improvementAreas": ["SQL query optimization & indexing", "Caching strategies (Redis TTL/eviction)"],
            "qa": [
                {
                    "question": "How would you design rate limiting and prevent race conditions on concurrent balance updates in a backend API?",
                    "answer": "I would use Redis with a sliding window counter for rate limiting and database row locks or optimistic locking for balance updates.",
                    "score": 75,
                    "notes": "Correct high-level idea; elaborate on atomic Lua scripts in Redis and SQL transaction isolation levels.",
                }
            ],
        },
        {
            "id": "int2",
            "mode": "DSA",
            "source": "AI Mock Interview",
            "role": "Backend Developer",
            "date": _days_ago(4),
            "technicalScore": 78,
            "communicationScore": 80,
            "problemSolvingScore": 70,
            "confidenceScore": 76,
            "overallScore": 76,
            "feedback": "Strong command over hashing and sliding window approaches. Graph shortest-path state transition took extra hints.",
            "strengths": ["States time and space complexity upfront", "Handles empty/null input edge cases"],
            "improvementAreas": ["Graph BFS/Dijkstra priority queue pattern", "Dry-running cyclic test cases"],
            "qa": [
                {
                    "question": "Given a weighted directed graph of microservice latencies, how do you find the shortest propagation delay from node K?",
                    "answer": "Use Dijkstra's algorithm with a min-heap priority queue initialized with source K at distance 0.",
                    "score": 76,
                    "notes": "Solid algorithm choice; remember to discuss negative edge limitations and O((V+E) log V) complexity.",
                }
            ],
        },
    ]

    projects = [
        {
            "id": "proj1",
            "name": "PulsePay Ledger API",
            "description": "Idempotent transaction REST service with JWT authentication, PostgreSQL ledger tables, and Docker compose setup.",
            "repoUrl": "https://github.com/aarav-sharma-dev/pulsepay-ledger",
            "platform": "GitHub",
            "languages": ["Python", "SQL"],
            "frameworks": ["FastAPI"],
            "tools": ["Docker", "PostgreSQL", "Git"],
            "technologies": ["REST APIs", "Authentication", "SQL", "Docker"],
            "status": "In Progress",
            "contributions": 42,
            "hasReadme": True,
            "hasTests": False,
            "deployedUrl": "",
            "isDemo": True,
            "evaluation": {
                "score": 76,
                "verdict": "Strong Backend Domain Fit — add automated integration tests and deployment pipeline.",
                "missingFeatures": ["Automated unit & integration tests (pytest)", "Rate limiting middleware & OpenAPI error schemas"],
                "technicalImprovements": ["Add database migration scripts (Alembic)", "Introduce Redis caching for read-heavy balance queries"],
                "recommendedTechnologies": ["pytest", "Redis", "GitHub Actions CI"],
                "documentationSuggestions": ["Add architecture diagram and sample curl/Postman collection in README"],
                "targetRoleProjectIdeas": ["Event-driven webhook delivery queue with dead-letter retry worker"],
            },
        },
        {
            "id": "proj2",
            "name": "Campus Event Scheduler",
            "description": "Full-stack event booking portal with role-based login and schedule conflict checks.",
            "repoUrl": "https://github.com/aarav-sharma-dev/campus-events",
            "platform": "GitHub",
            "languages": ["JavaScript", "Java"],
            "frameworks": ["Spring Boot"],
            "tools": ["Git", "Maven"],
            "technologies": ["REST APIs", "SQL", "Object-Oriented Programming"],
            "status": "Completed",
            "contributions": 29,
            "hasReadme": True,
            "hasTests": True,
            "deployedUrl": "https://campus-events.example.com",
            "isDemo": True,
            "evaluation": {
                "score": 81,
                "verdict": "Well-structured academic project with tests and live deployment.",
                "missingFeatures": ["Pagination and full-text search on event listings"],
                "technicalImprovements": ["Add connection pooling tuning and structured logging"],
                "recommendedTechnologies": ["Swagger/OpenAPI", "Docker"],
                "documentationSuggestions": ["Document ER schema and API endpoints in README"],
                "targetRoleProjectIdeas": ["Distributed booking lock service using optimistic concurrency"],
            },
        },
    ]

    goals = [
        {"id": "g1", "title": "Solve 2 Graph BFS/DFS medium problems", "cadence": "Daily", "category": "Coding Goals", "completed": True, "dueDate": _days_ago(0)},
        {"id": "g2", "title": "Practice 15 SQL Joins & Subqueries drills", "cadence": "Daily", "category": "Learning Goals", "completed": False, "dueDate": _days_ago(0)},
        {"id": "g3", "title": "Complete 1 Timed Quantitative Aptitude test (Time & Speed)", "cadence": "Daily", "category": "Aptitude Goals", "completed": False, "dueDate": _days_ago(0)},
        {"id": "g4", "title": "Add pytest integration tests to PulsePay Ledger API", "cadence": "Weekly", "category": "Project Goals", "completed": False, "dueDate": _days_ago(-2)},
        {"id": "g5", "title": "Complete 2 AI Backend Mock Interviews", "cadence": "Weekly", "category": "Interview Goals", "completed": True, "dueDate": _days_ago(-3)},
        {"id": "g6", "title": "Finish NPTEL DBMS Weeks 3-6 & score >80% in quiz", "cadence": "Monthly", "category": "Learning Goals", "completed": False, "dueDate": _days_ago(-14)},
    ]

    return {
        "profile": profile,
        "connectedPlatforms": connected_platforms,
        "codingProblems": coding_problems,
        "aptitudeAttempts": aptitude_attempts,
        "mockInterviews": mock_interviews,
        "projects": projects,
        "goals": goals,
        "streakDays": 6,
        "rescuePlan": None,
        "customJobRole": {"roleName": "", "jobDescription": "", "manualSkills": []},
        "courseStates": {
            "nptel_dbms": {"status": "In Progress", "saved": True},
            "fcc_relational_db": {"status": "Interested", "saved": True},
        },
        "recommendationStates": {},
        "readinessHistory": [
            {"label": "Week 1", "score": 48, "coding": 44, "aptitude": 52, "interview": 45, "projects": 50},
            {"label": "Week 2", "score": 53, "coding": 50, "aptitude": 58, "interview": 52, "projects": 55},
            {"label": "Week 3", "score": 59, "coding": 56, "aptitude": 64, "interview": 60, "projects": 62},
            {"label": "Week 4", "score": 64, "coding": 62, "aptitude": 68, "interview": 68, "projects": 70},
            {"label": "Week 5", "score": 68, "coding": 66, "aptitude": 71, "interview": 75, "projects": 76},
        ],
        "activities": [
            {"id": "a1", "type": "coding", "title": "Solved 'Two Sum' on LeetCode (Demo Sync)", "detail": "Arrays and Strings · 9 mins", "timestamp": _iso_hours_ago(3)},
            {"id": "a2", "type": "aptitude", "title": "Logged IndiaBIX Data Interpretation test", "detail": "Score: 14/20 (70% accuracy)", "timestamp": _iso_hours_ago(20)},
            {"id": "a3", "type": "interview", "title": "Completed AI Mock Interview (DSA)", "detail": "Overall Score: 76/100", "timestamp": _iso_hours_ago(40)},
            {"id": "a4", "type": "project", "title": "Evaluated 'PulsePay Ledger API'", "detail": "AI Readiness Score: 76/100", "timestamp": _iso_hours_ago(55)},
        ],
    }


def _seed_priya_workspace() -> dict[str, Any]:
    """Second demonstration student profile (Data Analyst candidate) to showcase dynamic role personalization."""
    profile = {
        "fullName": "Priya Nair",
        "email": "priya.nair@college.edu",
        "college": "PSG College of Technology, Coimbatore",
        "degree": "B.E.",
        "department": "Information Technology",
        "graduationYear": 2027,
        "currentAcademicYear": "3rd Year",
        "targetJobRole": "Data Analyst",
        "preferredCompanies": ["Deloitte", "Fractal Analytics", "Tiger Analytics", "Swiggy"],
        "careerGoals": "Transition strong analytical aptitude into a Data Analyst role specializing in SQL, Python, and BI storytelling.",
        "technicalInterests": ["Business Intelligence", "SQL Analytics", "Statistical Modeling", "Data Visualization"],
        "programmingLanguages": ["SQL", "Python", "R"],
        "existingTechnicalSkills": [
            {"name": "SQL", "level": 78},
            {"name": "Excel", "level": 84},
            {"name": "Python", "level": 44},
            {"name": "Statistics", "level": 52},
            {"name": "Data Visualisation", "level": 48},
            {"name": "Data Cleaning", "level": 55},
            {"name": "Power BI or Tableau", "level": 40},
        ],
        "preferredLearningMethods": ["Guided Notebooks", "MOOC Certifications", "Case Studies"],
    }
    ws = create_empty_user_workspace(profile)
    ws["connectedPlatforms"].extend([
        {
            "id": "conn_hr_priya",
            "platformId": "hackerrank",
            "name": "HackerRank",
            "url": "https://www.hackerrank.com",
            "profileUrl": "https://www.hackerrank.com/profile/priya_sql",
            "category": "Skill Assessment Platforms",
            "logoKey": "hackerrank",
            "username": "priya_sql",
            "status": "Connected (Demo)",
            "connectionType": "Simulated Demo Sync",
            "isDemo": True,
            "lastSync": _iso_hours_ago(6),
            "requestedPermissions": ["Read verified skill badges and SQL challenge summary"],
            "importedSummary": "5-star SQL badge, 2-star Python badge (Demo)",
            "importedData": {"badges": ["SQL (5*)", "Python (2*)"], "demo": True},
        },
        {
            "id": "conn_gh_priya",
            "platformId": "github",
            "name": "GitHub",
            "url": "https://github.com",
            "profileUrl": "https://github.com/priya-analytics",
            "category": "Project Hosting Platforms",
            "logoKey": "github",
            "username": "priya-analytics",
            "status": "Connected (Demo)",
            "connectionType": "Simulated Demo Sync",
            "isDemo": True,
            "lastSync": _iso_hours_ago(10),
            "requestedPermissions": ["Read public repositories"],
            "importedSummary": "1 analytics notebook repository",
            "importedData": {"repos": 1, "demo": True},
        },
    ])
    ws["codingProblems"] = [
        {"id": "pp1", "title": "Weather Observation Station 5", "canonicalKey": "hr-sql-wos5", "platform": "HackerRank", "rawTopic": "SQL", "category": "Additional Domains", "subtopic": "SQL", "difficulty": "Easy", "status": "Solved", "attempts": 1, "accuracy": 100, "timeMinutes": 8, "lastPracticed": _days_ago(2), "isDemo": True},
        {"id": "pp2", "title": "Top Competitors", "canonicalKey": "hr-sql-top-comp", "platform": "HackerRank", "rawTopic": "SQL", "category": "Additional Domains", "subtopic": "SQL", "difficulty": "Medium", "status": "Solved", "attempts": 1, "accuracy": 95, "timeMinutes": 15, "lastPracticed": _days_ago(4), "isDemo": True},
        {"id": "pp3", "title": "Valid Anagram", "canonicalKey": "valid-anagram", "platform": "HackerRank", "rawTopic": "Strings", "category": "Arrays and Strings", "subtopic": "String Manipulation", "difficulty": "Easy", "status": "Attempted", "attempts": 3, "accuracy": 40, "timeMinutes": 25, "lastPracticed": _days_ago(12), "isDemo": True},
    ]
    ws["aptitudeAttempts"] = [
        {"id": "pa1", "platform": "IndiaBIX", "section": "Data Interpretation", "topic": "Charts", "score": 18, "total": 20, "accuracy": 90.0, "timeTakenMinutes": 15, "date": _days_ago(2), "source": "Manual Entry"},
        {"id": "pa2", "platform": "Testbook", "section": "Quantitative Aptitude", "topic": "Probability", "score": 11, "total": 20, "accuracy": 55.0, "timeTakenMinutes": 24, "date": _days_ago(6), "source": "Demo Sync"},
    ]
    ws["projects"] = [
        {
            "id": "pproj1",
            "name": "Retail Churn SQL & Excel Dashboard",
            "description": "Customer cohort retention analysis using PostgreSQL window functions and pivot dashboards.",
            "repoUrl": "https://github.com/priya-analytics/retail-churn",
            "platform": "GitHub",
            "languages": ["SQL"],
            "frameworks": [],
            "tools": ["Excel", "PostgreSQL"],
            "technologies": ["SQL", "Excel", "Data Cleaning"],
            "status": "Completed",
            "contributions": 18,
            "hasReadme": True,
            "hasTests": False,
            "deployedUrl": "",
            "isDemo": True,
            "evaluation": {
                "score": 71,
                "verdict": "Great SQL storytelling; add Python Pandas automation and Power BI/Tableau interactive report.",
                "missingFeatures": ["Automated Python EDA notebook", "Interactive BI dashboard link"],
                "technicalImprovements": ["Add statistical hypothesis test (chi-square/t-test) for churn drivers"],
                "recommendedTechnologies": ["Python", "Pandas", "Power BI or Tableau"],
                "documentationSuggestions": ["Include business KPI findings summary at top of README"],
                "targetRoleProjectIdeas": ["E-commerce funnel & A/B testing dashboard in Python + Power BI"],
            },
        }
    ]
    ws["streakDays"] = 4
    ws["readinessHistory"] = [
        {"label": "Week 1", "score": 45, "coding": 32, "aptitude": 60, "interview": 40, "projects": 48},
        {"label": "Week 2", "score": 52, "coding": 38, "aptitude": 68, "interview": 45, "projects": 58},
        {"label": "Week 3", "score": 58, "coding": 42, "aptitude": 73, "interview": 50, "projects": 68},
    ]
    return ws


def _initial_db() -> dict[str, Any]:
    aarav_pw = hash_password("demo1234")
    priya_pw = hash_password("demo1234")
    return {
        "users": {
            "user_aarav": {
                "id": "user_aarav",
                "email": "aarav.sharma@college.edu",
                "passwordHash": aarav_pw["hash"],
                "passwordSalt": aarav_pw["salt"],
                "createdAt": _days_ago(30),
                "isDemoAccount": True,
            },
            "user_priya": {
                "id": "user_priya",
                "email": "priya.nair@college.edu",
                "passwordHash": priya_pw["hash"],
                "passwordSalt": priya_pw["salt"],
                "createdAt": _days_ago(20),
                "isDemoAccount": True,
            },
        },
        "workspaces": {
            "user_aarav": _seed_aarav_workspace(),
            "user_priya": _seed_priya_workspace(),
        },
    }


def load_db() -> dict[str, Any]:
    """Load database from disk, seeding initial demonstration records if absent."""
    with DB_LOCK:
        DATA_DIR.mkdir(parents=True, exist_ok=True)
        if not DB_PATH.exists():
            seeded = _initial_db()
            save_db(seeded)
            return copy.deepcopy(seeded)
        raw = DB_PATH.read_text(encoding="utf-8")
        return json.loads(raw)


def save_db(data: dict[str, Any]) -> None:
    """Atomically write database to disk."""
    with DB_LOCK:
        DATA_DIR.mkdir(parents=True, exist_ok=True)
        tmp_path = DB_PATH.with_suffix(".json.tmp")
        tmp_path.write_text(json.dumps(data, indent=2), encoding="utf-8")
        tmp_path.replace(DB_PATH)


def get_user_by_email(db: dict[str, Any], email: str) -> dict[str, Any] | None:
    norm = email.strip().lower()
    for user in db.get("users", {}).values():
        if str(user.get("email", "")).lower() == norm:
            return user
    return None


def generate_id(prefix: str) -> str:
    return f"{prefix}_{secrets.token_hex(5)}"
