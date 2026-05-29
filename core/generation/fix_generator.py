"""
Fix Generator — uses Gemini to generate code fixes from a bug ticket + retrieved code context.
"""
import ast
import json
import re
import logging
from typing import List, Dict, Optional

logger = logging.getLogger("bugsage.fix_generator")

FIX_PROMPT = """You are BugSage AI, an expert software engineer specializing in automated bug fixing.

## Bug Ticket
**Summary:** {summary}

**Description:**
{description}

## Retrieved Code Context
The following code snippets were retrieved from the codebase as potentially relevant:

{code_context}

## Your Task
Analyze the bug and the code context. Then provide a detailed fix in the following JSON format:

```json
{{
  "root_cause": "Brief explanation of what causes the bug",
  "fix_summary": "High-level explanation of the fix",
  "changes": [
    {{
      "filepath": "relative/path/to/file.py",
      "original_code": "the exact original code snippet to replace",
      "fixed_code": "the corrected code that replaces it",
      "explanation": "why this specific change fixes the bug"
    }}
  ],
  "confidence": "HIGH|MEDIUM|LOW",
  "side_effects": "Any potential side effects or risks of this fix"
}}
```

Rules:
- Only include changes that are directly related to the bug
- Keep changes minimal and focused
- The original_code must be an exact substring of the retrieved code
- Be specific about file paths (use the paths from the context)
- If the bug cannot be determined from the context, set confidence to LOW and explain
- Return ONLY the JSON block, no other text
"""

TEST_PROMPT = """You are BugSage AI. Write pytest unit tests that verify the following bug fix.

## Bug Summary
{summary}

## Root Cause
{root_cause}

## Fix Applied
{fix_details}

## STRICT RULES — you MUST follow all of them:
1. Return ONLY valid Python source code — no markdown fences, no explanations outside the code.
2. Do NOT embed any multi-line strings (triple quotes) containing HTML or CSS.
3. Use the Flask test client to send HTTP requests — do NOT render HTML in the test file.
4. Keep every test simple: call an endpoint, assert status code and/or JSON response.
5. The file must be parseable by Python's ast.parse() with zero errors.
6. For imports: add both current dir and sample_target to sys.path, then try importing from both 'app' and 'sample_target.app'.
7. Each test function MUST start with 'def test_' to be discoverable by pytest.

## Template to follow (adapt for the actual bug):
```python
import pytest
import sys
import os

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "sample_target"))

flask_app = None
try:
    from app import app as flask_app
except Exception:
    try:
        from sample_target.app import app as flask_app
    except Exception as e:
        pytest.skip(f"Cannot import app: {{e}}", allow_module_level=True)

if flask_app is None:
    pytest.skip("Flask app not found", allow_module_level=True)


@pytest.fixture
def client():
    flask_app.config["TESTING"] = True
    with flask_app.test_client() as c:
        yield c


def test_signup_endpoint_returns_201(client):
    \"\"\"Signup endpoint must accept valid POST data and return 201.\"\"\"
    resp = client.post("/signup", data={{"username": "newuser_test", "password": "testpass123"}})
    assert resp.status_code == 201, f"Expected 201 but got {{resp.status_code}}"


def test_signup_duplicate_user_returns_409(client):
    \"\"\"Signing up with an existing username returns 409.\"\"\"
    client.post("/signup", data={{"username": "dupuser", "password": "pass"}})
    resp = client.post("/signup", data={{"username": "dupuser", "password": "pass"}})
    assert resp.status_code == 409


def test_signup_missing_fields_returns_400(client):
    \"\"\"Signup with missing fields returns 400.\"\"\"
    resp = client.post("/signup", data={{}})
    assert resp.status_code == 400


def test_login_valid_credentials(client):
    \"\"\"Login with correct credentials returns 200.\"\"\"
    resp = client.post("/login", data={{"username": "admin", "password": "admin123"}})
    assert resp.status_code == 200


def test_login_invalid_credentials(client):
    \"\"\"Login with wrong password returns 401.\"\"\"
    resp = client.post("/login", data={{"username": "admin", "password": "wrongpass"}})
    assert resp.status_code == 401
```
"""


def _format_code_context(chunks: List[Dict]) -> str:
    parts = []
    for i, chunk in enumerate(chunks, 1):
        filepath = chunk.get("filepath", "unknown")
        start = chunk.get("start_line", "?")
        end = chunk.get("end_line", "?")
        text = chunk.get("text", "")
        parts.append(
            f"### Snippet {i}: `{filepath}` (lines {start}–{end})\n"
            f"```python\n{text}\n```"
        )
    return "\n\n".join(parts)


def _extract_json(text: str) -> Optional[Dict]:
    """Extract the first JSON object from a text response."""
    pattern = r"```(?:json)?\s*(\{.*?\})\s*```"
    match = re.search(pattern, text, re.DOTALL)
    if match:
        try:
            return json.loads(match.group(1))
        except json.JSONDecodeError:
            pass

    start = text.find("{")
    if start != -1:
        for end in range(len(text), start, -1):
            try:
                return json.loads(text[start:end])
            except json.JSONDecodeError:
                continue
    return None


def _sanitise_test_code(raw: str) -> str:
    """
    Post-process the AI-generated test code to ensure it is syntactically valid.

    Strategy:
    - Strip markdown fences.
    - If ast.parse fails, fall back to a minimal guaranteed-valid test file.
    """
    # Strip markdown fences
    raw = re.sub(r"^```(?:python)?\n?", "", raw.strip())
    raw = re.sub(r"\n?```$", "", raw)
    raw = raw.strip()

    # Try parsing as-is
    try:
        ast.parse(raw)
        return raw
    except SyntaxError as e:
        logger.warning(f"Generated test code has syntax error ({e}), using fallback tests.")

    # Fallback: guaranteed-valid minimal test file
    fallback = '''import pytest
import sys
import os

# Add current directory and subdirectories to path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "sample_target"))

flask_app = None

# Try multiple import strategies
try:
    from app import app as flask_app
except Exception:
    try:
        from sample_target.app import app as flask_app
    except Exception as e:
        pytest.skip(f"Cannot import app from any location: {e}", allow_module_level=True)

if flask_app is None:
    pytest.skip("Flask app not found", allow_module_level=True)


@pytest.fixture
def client():
    flask_app.config["TESTING"] = True
    with flask_app.test_client() as c:
        yield c


def test_signup_endpoint_returns_201(client):
    """Signup endpoint accepts valid POST data and returns 201."""
    resp = client.post("/signup", data={"username": "newuser_test", "password": "testpass123"})
    assert resp.status_code == 201, f"Expected 201 but got {resp.status_code}"


def test_signup_duplicate_user_returns_409(client):
    """Duplicate signup returns 409."""
    client.post("/signup", data={"username": "dupuser2", "password": "pass"})
    resp = client.post("/signup", data={"username": "dupuser2", "password": "pass"})
    assert resp.status_code == 409


def test_signup_missing_fields_returns_400(client):
    """Missing fields returns 400."""
    resp = client.post("/signup", data={})
    assert resp.status_code == 400


def test_login_valid_credentials(client):
    """Valid login returns 200."""
    resp = client.post("/login", data={"username": "admin", "password": "admin123"})
    assert resp.status_code == 200


def test_login_invalid_credentials(client):
    """Wrong password returns 401."""
    resp = client.post("/login", data={"username": "admin", "password": "wrongpass"})
    assert resp.status_code == 401
'''
    return fallback


class FixGenerator:
    def __init__(self, gemini_client):
        self.client = gemini_client

    def generate_fix(self, summary: str, description: str,
                     chunks: List[Dict]) -> Dict:
        """Generate a code fix. Returns structured dict."""
        code_context = _format_code_context(chunks)
        prompt = FIX_PROMPT.format(
            summary=summary,
            description=description,
            code_context=code_context,
        )
        raw = self.client.generate(prompt)
        result = _extract_json(raw)
        if result is None:
            logger.warning("Could not parse JSON from fix response, returning raw")
            result = {
                "root_cause": "Could not parse structured response",
                "fix_summary": raw[:500],
                "changes": [],
                "confidence": "LOW",
                "side_effects": "",
                "raw_response": raw,
            }
        return result

    def generate_tests(self, summary: str, fix: Dict,
                       chunks: List[Dict]) -> str:
        """Generate pytest test code for the fix, guaranteed to be syntactically valid."""
        fix_details = json.dumps({
            "root_cause": fix.get("root_cause", ""),
            "fix_summary": fix.get("fix_summary", ""),
            "changes": [
                {
                    "filepath": c.get("filepath", ""),
                    "original_code": c.get("original_code", ""),
                    "fixed_code": c.get("fixed_code", ""),
                }
                for c in fix.get("changes", [])
            ],
        }, indent=2)

        prompt = TEST_PROMPT.format(
            summary=summary,
            root_cause=fix.get("root_cause", ""),
            fix_details=fix_details,
        )
        raw = self.client.generate(prompt)
        return _sanitise_test_code(raw)
