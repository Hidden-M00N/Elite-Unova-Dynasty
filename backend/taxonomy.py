"""Comprehensive DSA & Coding baseline taxonomy and cross-platform topic mapping."""

from __future__ import annotations

BASELINE_TAXONOMY: list[dict[str, object]] = [
    {
        "category": "Programming Fundamentals",
        "subtopics": [
            "Variables and Data Types",
            "Operators",
            "Conditions",
            "Loops",
            "Functions",
            "Recursion",
            "Input and Output",
            "Basic Problem Solving",
        ],
    },
    {
        "category": "Arrays and Strings",
        "subtopics": [
            "One-Dimensional Arrays",
            "Two-Dimensional Arrays",
            "Multidimensional Arrays",
            "String Manipulation",
            "Sliding Window",
            "Two Pointers",
            "Prefix Sums",
            "Kadane's Algorithm",
        ],
    },
    {
        "category": "Searching and Sorting",
        "subtopics": [
            "Linear Search",
            "Binary Search",
            "Ternary Search",
            "Bubble Sort",
            "Selection Sort",
            "Insertion Sort",
            "Merge Sort",
            "Quick Sort",
            "Heap Sort",
            "Counting Sort",
            "Radix Sort",
            "Bucket Sort",
        ],
    },
    {
        "category": "Linked Lists",
        "subtopics": [
            "Singly Linked Lists",
            "Doubly Linked Lists",
            "Circular Linked Lists",
            "Reversal",
            "Cycle Detection",
            "Merging",
        ],
    },
    {
        "category": "Stacks and Queues",
        "subtopics": [
            "Stacks",
            "Queues",
            "Circular Queues",
            "Deques",
            "Priority Queues",
            "Monotonic Stacks",
            "Monotonic Queues",
        ],
    },
    {
        "category": "Hashing",
        "subtopics": [
            "Hash Maps",
            "Hash Sets",
            "Hash Tables",
            "Collision Handling",
            "Frequency Counting",
        ],
    },
    {
        "category": "Trees",
        "subtopics": [
            "Binary Trees",
            "Binary Search Trees",
            "AVL Trees",
            "Red-Black Trees",
            "Segment Trees",
            "Fenwick Trees",
            "Tries",
            "Tree Traversals",
            "Lowest Common Ancestor",
        ],
    },
    {
        "category": "Graphs",
        "subtopics": [
            "Graph Representation",
            "BFS",
            "DFS",
            "Cycle Detection",
            "Topological Sorting",
            "Shortest Paths",
            "Minimum Spanning Trees",
            "Disjoint Set Union",
            "Network Flow",
        ],
    },
    {
        "category": "Greedy Algorithms",
        "subtopics": [
            "Activity Selection",
            "Interval Scheduling",
            "Knapsack",
            "Huffman Coding",
        ],
    },
    {
        "category": "Dynamic Programming",
        "subtopics": [
            "Memoization",
            "Tabulation",
            "One-Dimensional DP",
            "Two-Dimensional DP",
            "Knapsack",
            "Longest Common Subsequence",
            "Longest Increasing Subsequence",
            "DP on Trees",
            "DP on Graphs",
            "Bitmask DP",
        ],
    },
    {
        "category": "Backtracking",
        "subtopics": [
            "Permutations",
            "Combinations",
            "Subsets",
            "N-Queens",
            "Sudoku Solver",
        ],
    },
    {
        "category": "Bit Manipulation",
        "subtopics": [
            "Bitwise Operators",
            "Bit Masks",
            "XOR Techniques",
            "Bit Counting",
        ],
    },
    {
        "category": "Mathematics and Number Theory",
        "subtopics": [
            "GCD and LCM",
            "Prime Numbers",
            "Modular Arithmetic",
            "Combinatorics",
            "Probability",
            "Sieve of Eratosthenes",
        ],
    },
    {
        "category": "Advanced Data Structures",
        "subtopics": [
            "Heaps",
            "Skip Lists",
            "Segment Trees",
            "Fenwick Trees",
            "Sparse Tables",
            "Persistent Data Structures",
        ],
    },
    {
        "category": "Additional Domains",
        "subtopics": [
            "Computational Geometry",
            "String Algorithms",
            "Pattern Matching",
            "Divide and Conquer",
            "Competitive Programming",
            "Game Theory",
            "SQL",
            "Object-Oriented Programming",
            "System Design",
            "Language-Specific Challenges",
            "Platform-Specific Challenges",
        ],
    },
]

# Maps platform-specific topic tags to unified canonical (category, subtopic)
PLATFORM_TOPIC_ALIASES: dict[str, tuple[str, str]] = {
    "array": ("Arrays and Strings", "One-Dimensional Arrays"),
    "arrays": ("Arrays and Strings", "One-Dimensional Arrays"),
    "matrix": ("Arrays and Strings", "Two-Dimensional Arrays"),
    "string": ("Arrays and Strings", "String Manipulation"),
    "strings": ("Arrays and Strings", "String Manipulation"),
    "sliding window": ("Arrays and Strings", "Sliding Window"),
    "two pointers": ("Arrays and Strings", "Two Pointers"),
    "prefix sum": ("Arrays and Strings", "Prefix Sums"),
    "binary search": ("Searching and Sorting", "Binary Search"),
    "sorting": ("Searching and Sorting", "Merge Sort"),
    "linked list": ("Linked Lists", "Singly Linked Lists"),
    "stack": ("Stacks and Queues", "Stacks"),
    "queue": ("Stacks and Queues", "Queues"),
    "monotonic stack": ("Stacks and Queues", "Monotonic Stacks"),
    "hash table": ("Hashing", "Hash Tables"),
    "hashing": ("Hashing", "Hash Maps"),
    "tree": ("Trees", "Binary Trees"),
    "trees": ("Trees", "Binary Trees"),
    "binary tree": ("Trees", "Binary Trees"),
    "binary search tree": ("Trees", "Binary Search Trees"),
    "trie": ("Trees", "Tries"),
    "segment tree": ("Trees", "Segment Trees"),
    "graph": ("Graphs", "Graph Representation"),
    "graphs": ("Graphs", "Graph Representation"),
    "breadth-first search": ("Graphs", "BFS"),
    "bfs": ("Graphs", "BFS"),
    "depth-first search": ("Graphs", "DFS"),
    "dfs": ("Graphs", "DFS"),
    "topological sort": ("Graphs", "Topological Sorting"),
    "shortest path": ("Graphs", "Shortest Paths"),
    "union find": ("Graphs", "Disjoint Set Union"),
    "dsu": ("Graphs", "Disjoint Set Union"),
    "greedy": ("Greedy Algorithms", "Activity Selection"),
    "dp": ("Dynamic Programming", "One-Dimensional DP"),
    "dynamic programming": ("Dynamic Programming", "One-Dimensional DP"),
    "backtracking": ("Backtracking", "Subsets"),
    "bit manipulation": ("Bit Manipulation", "Bitwise Operators"),
    "bitmasks": ("Bit Manipulation", "Bit Masks"),
    "math": ("Mathematics and Number Theory", "Modular Arithmetic"),
    "number theory": ("Mathematics and Number Theory", "Prime Numbers"),
    "combinatorics": ("Mathematics and Number Theory", "Combinatorics"),
    "heap": ("Advanced Data Structures", "Heaps"),
    "heap (priority queue)": ("Stacks and Queues", "Priority Queues"),
    "divide and conquer": ("Additional Domains", "Divide and Conquer"),
    "database": ("Additional Domains", "SQL"),
    "sql": ("Additional Domains", "SQL"),
    "oop": ("Additional Domains", "Object-Oriented Programming"),
    "system design": ("Additional Domains", "System Design"),
    "implementation": ("Programming Fundamentals", "Basic Problem Solving"),
    "constructive algorithms": ("Additional Domains", "Competitive Programming"),
    "data structures": ("Additional Domains", "Platform-Specific Challenges"),
}


def resolve_canonical_topic(raw_topic: str, fallback_category: str = "Discovered Platform Topics") -> tuple[str, str]:
    """Map a platform-specific topic name to canonical (category, subtopic), preserving unknown topics dynamically."""
    cleaned = raw_topic.strip()
    key = cleaned.lower()
    if key in PLATFORM_TOPIC_ALIASES:
        return PLATFORM_TOPIC_ALIASES[key]
    for group in BASELINE_TAXONOMY:
        cat = str(group["category"])
        if key == cat.lower():
            return cat, cat
        for sub in group["subtopics"]:  # type: ignore[index]
            if key == str(sub).lower():
                return cat, str(sub)
    return fallback_category, cleaned or "General"
