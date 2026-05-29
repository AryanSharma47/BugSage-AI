"""
Mock Jira — generates realistic bug tickets for demo/testing without Jira credentials.
"""
import uuid
import random
from datetime import datetime
from typing import Dict, List

MOCK_BUGS = [
    {
        "summary": "Division by zero in calculate_average() when empty list passed",
        "description": (
            "When `calculate_average([])` is called with an empty list, it raises a "
            "`ZeroDivisionError` instead of returning 0 or raising a meaningful error.\n\n"
            "**Steps to reproduce:**\n"
            "1. Import the `stats` module\n"
            "2. Call `calculate_average([])`\n"
            "3. Observe `ZeroDivisionError: division by zero`\n\n"
            "**Expected:** Return `0.0` or raise `ValueError('Input list cannot be empty')`\n"
            "**Actual:** `ZeroDivisionError` is raised\n\n"
            "**Priority:** High — affects all statistics reports when no data is available."
        ),
        "priority": "High",
    },
    {
        "summary": "fetch_user_data() returns None instead of raising exception on 404",
        "description": (
            "The `fetch_user_data(user_id)` function silently returns `None` when the "
            "user is not found (HTTP 404), causing `NoneType` errors downstream in "
            "`render_profile()` and `send_notification()`.\n\n"
            "**Steps to reproduce:**\n"
            "1. Call `fetch_user_data(99999)` with a non-existent ID\n"
            "2. Pass result to `render_profile()`\n"
            "3. Observe `AttributeError: 'NoneType' object has no attribute 'name'`\n\n"
            "**Expected:** Raise `UserNotFoundError` with the user_id\n"
            "**Actual:** Returns `None`"
        ),
        "priority": "Critical",
    },
    {
        "summary": "Memory leak in process_large_file() — file handle never closed",
        "description": (
            "The `process_large_file(filepath)` function opens a file but never closes it "
            "in the error path. When an exception occurs during processing, the file handle "
            "leaks, eventually causing 'Too many open files' on long-running services.\n\n"
            "**Root cause:** Missing `finally` block or context manager usage\n\n"
            "**Steps to reproduce:**\n"
            "1. Call `process_large_file('/invalid/path.csv')` in a loop\n"
            "2. After ~1000 iterations observe `OSError: [Errno 24] Too many open files`\n\n"
            "**Expected:** File handles properly closed in all code paths\n"
            "**Actual:** File handle leaked on exception"
        ),
        "priority": "High",
    },
    {
        "summary": "SQL injection vulnerability in search_users() — unsanitized input",
        "description": (
            "The `search_users(query)` function uses string concatenation to build SQL "
            "queries, making it vulnerable to SQL injection.\n\n"
            "```python\n"
            "# VULNERABLE\n"
            "cursor.execute('SELECT * FROM users WHERE name = \\'' + query + '\\'')\n"
            "```\n\n"
            "**Impact:** Critical security vulnerability — attacker can read/modify/delete data\n\n"
            "**Expected:** Use parameterized queries\n"
            "**Actual:** Direct string concatenation used"
        ),
        "priority": "Critical",
    },
    {
        "summary": "sort_items() fails with TypeError when list contains mixed types",
        "description": (
            "The `sort_items(items)` function crashes with `TypeError: '<' not supported "
            "between instances of 'str' and 'int'` when the input list contains mixed types.\n\n"
            "**Steps to reproduce:**\n"
            "1. Call `sort_items([3, 'apple', 1, 'banana', 2])`\n"
            "2. Observe `TypeError`\n\n"
            "**Expected:** Either sort gracefully by converting to strings, "
            "or raise `ValueError` with a clear message\n"
            "**Actual:** `TypeError` from Python's built-in sort"
        ),
        "priority": "Medium",
    },
    {
        "summary": "Cache not invalidated after update_product() — stale data returned",
        "description": (
            "After calling `update_product(product_id, data)`, subsequent calls to "
            "`get_product(product_id)` still return the old cached data.\n\n"
            "The `update_product` function modifies the database but does not invalidate "
            "the in-memory cache, causing stale reads for up to 5 minutes.\n\n"
            "**Steps to reproduce:**\n"
            "1. Call `get_product(1)` — observe old data\n"
            "2. Call `update_product(1, {'price': 99.99})`\n"
            "3. Call `get_product(1)` again — still returns old price\n\n"
            "**Expected:** Cache invalidated on update\n"
            "**Actual:** Stale cache served"
        ),
        "priority": "High",
    },
]

PRIORITIES = ["Low", "Medium", "High", "Critical"]


def create_mock_ticket(custom_summary: str = None, custom_description: str = None,
                       priority: str = None) -> Dict:
    """Generate a realistic mock Jira-style ticket."""
    template = random.choice(MOCK_BUGS)
    ticket_num = random.randint(1000, 9999)

    return {
        "id": str(uuid.uuid4()),
        "jira_key": f"BUG-{ticket_num}",
        "summary": custom_summary or template["summary"],
        "description": custom_description or template["description"],
        "priority": priority or template["priority"],
        "source": "mock",
        "created_at": datetime.utcnow().isoformat(),
        "reporter": random.choice(["Alice Chen", "Bob Kumar", "Carol Smith", "Dev Team"]),
        "assignee": None,
    }


def get_all_templates() -> List[Dict]:
    """Return all available bug templates for the UI to list."""
    return [{"summary": b["summary"], "priority": b["priority"]} for b in MOCK_BUGS]
