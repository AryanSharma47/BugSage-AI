# BugSage AI - Detailed Feature Breakdown

## 🎯 Feature 1: FAISS Semantic Code Search

### What It Does
Finds relevant code snippets from your repository based on the meaning of your bug description (not just keyword matching).

### Why It's Needed
When a developer reports "Login button crashes with NullPointerException", we need to find:
- Authentication logic
- User object handling
- Exception handling patterns
- Form input validation

**Keyword search** would only find files with "login" or "crash". **Semantic search** understands the relationship between the terms and finds all related code.

### How It Works - Step by Step

**Step 1: Indexing (One-time setup)**
```python
# File: core/retrieval/indexer.py
indexer = CodeIndexer(index_dir="data/faiss_index")
stats = indexer.index_repo(
    repo_path="sample_target",
    extensions=[".py"],
    chunk_size=1500,      # Split code into 1500 char chunks
    overlap=200           # 200 char overlap for context
)
```

What happens:
1. Scans all `.py` files in `sample_target/`
2. Splits each file into overlapping chunks (1500 chars each)
3. Converts each chunk to a 384-dimensional vector
4. Stores vectors in FAISS index (binary file)
5. Saves metadata (file path, line numbers, content)

**Output**: `data/faiss_index/index.faiss` (binary index)

**Step 2: Querying (At runtime)**
```python
# File: core/pipeline.py (Stage 1: RETRIEVING)
query = f"{ticket.summary}\n{ticket.description}"
# Example: "Login button doesn't work\nGets NullPointerException"

chunks = indexer.search(query, top_k=8)
# Returns 8 most similar code chunks

# Example output:
chunks = [
    {
        "text": "def login(user):\n    email = user.email\n...",
        "file": "auth/login.py",
        "lines": (45, 60),
        "similarity": 0.95
    },
    ...
]
```

### Key Insight: Vector Embeddings
```
Text:  "Login fails with NullPointerException"
       ↓ (Sentence Transformer model)
Vector: [0.25, -0.51, 0.12, ..., 0.34]  ← 384 numbers!

Text:  "def login(user): email = user.email"
       ↓ (Same model)
Vector: [0.23, -0.49, 0.14, ..., 0.35]  ← Similar numbers!

FAISS compares these vectors and finds "most similar"
```

### Performance Impact
- **Without FAISS**: Search 100 files sequentially = 100ms
- **With FAISS**: Search indexed vectors = 5ms (20x faster!)
- **Scales to 10,000+ files**: Still under 50ms

---

## 🎯 Feature 2: Google Gemini Code Generation

### What It Does
Uses AI to automatically generate code fixes and test cases based on bug description + code context.

### Why It's Powerful
Gemini is trained on billions of lines of code. It understands:
- Common bug patterns
- Best practices
- Edge cases
- Exception handling
- Code style

### How It Works - Step by Step

**Step 1: Prepare Prompt**
```python
# File: core/generation/fix_generator.py
prompt = """You are BugSage AI, an expert software engineer.

## Bug Ticket
Summary: {ticket_summary}
Description: {ticket_description}

## Retrieved Code Context
{code_chunk_1}
{code_chunk_2}
... (up to 8 chunks)

## Your Task
Provide a fix in JSON format:
{{
  "root_cause": "...",
  "fix_summary": "...",
  "changes": [
    {{
      "filepath": "auth/login.py",
      "original_code": "...",
      "fixed_code": "...",
      "explanation": "..."
    }}
  ],
  "confidence": "HIGH|MEDIUM|LOW",
  "side_effects": "..."
}}
"""
```

**Step 2: Call Gemini API**
```python
# File: core/generation/gemini_client.py
response = client.models.generate_content(
    model="gemini-2.5-flash",
    contents=prompt,
    generation_config=types.GenerationConfig(
        temperature=0.2,           # Low randomness (consistent)
        max_output_tokens=8192,    # Enough for large fixes
    )
)

fix_json = json.loads(response.text)
```

**Step 3: Parse Response**
```python
fix = {
    "root_cause": "Missing null check for user email",
    "fix_summary": "Validate email exists before accessing",
    "changes": [
        {
            "filepath": "auth/login.py",
            "original_code": "email = user.email",
            "fixed_code": "email = user.email if user else None",
            "explanation": "Prevent AttributeError when user is None"
        }
    ],
    "confidence": "HIGH",
    "side_effects": "None expected"
}
```

### Example: Real Fix Generation

**Input**:
```
Bug: "Signup endpoint crashes when username is empty"
Description: "POST /signup with empty username returns 500 instead of 400"
Retrieved code:
  def signup(data):
      username = data['username']  # ← Problem: No validation!
      user = create_user(username)
      return {"status": "success"}
```

**Output from Gemini**:
```json
{
  "root_cause": "No validation of empty username input",
  "fix_summary": "Add validation to check if username is empty and return 400 error",
  "changes": [
    {
      "filepath": "api/auth.py",
      "original_code": "def signup(data):\n    username = data['username']\n    user = create_user(username)\n    return {\"status\": \"success\"}",
      "fixed_code": "def signup(data):\n    username = data.get('username', '').strip()\n    if not username:\n        return {\"error\": \"Username required\"}, 400\n    user = create_user(username)\n    return {\"status\": \"success\"}",
      "explanation": "Added input validation using .get() with default, strip whitespace, check for empty, return 400 error code"
    }
  ],
  "confidence": "HIGH",
  "side_effects": "Requests with empty usernames will now return 400 instead of 500. No breaking changes for valid inputs."
}
```

### Temperature Explanation
```
Temperature = 0.2 (our setting):
- Output is deterministic and consistent
- Good for code generation (we want same output every time)
- Example: Always generates "if x is None:" not sometimes "if x is None:" or "if not x:"

Temperature = 1.0 (high randomness):
- Output varies each time
- Good for creative tasks (poetry, brainstorming)
- Bad for code (inconsistent output)

Temperature = 0.0 (no randomness):
- Always picks most likely token
- Too rigid, may miss nuances
```

---

## 🎯 Feature 3: Automated Test Generation

### What It Does
Generates pytest test cases that verify the fix works correctly.

### Why It's Important
A fix that compiles doesn't mean it works correctly:
- ✅ Pass all edge cases?
- ✅ Handle null values?
- ✅ Return correct HTTP status codes?
- ✅ Maintain backward compatibility?

### How It Works

**Step 1: Prepare Test Prompt**
```python
# File: core/generation/fix_generator.py
test_prompt = """Write pytest tests for this bug fix:

Root Cause: {fix['root_cause']}
Fix Applied: {fix['fix_summary']}

Rules:
- Return ONLY valid Python code
- No markdown fences
- Use Flask test client
- Keep tests simple
- No triple-quoted strings

Template:
import pytest
import sys, os
from app import app as flask_app

@pytest.fixture
def client():
    flask_app.config["TESTING"] = True
    with flask_app.test_client() as c:
        yield c

def test_something(client):
    resp = client.post("/endpoint", data={...})
    assert resp.status_code == 201
"""
```

**Step 2: Gemini Generates Tests**
```python
# Gemini responds with valid pytest code
test_code = """
import pytest
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from app import app as flask_app

@pytest.fixture
def client():
    flask_app.config["TESTING"] = True
    with flask_app.test_client() as c:
        yield c

def test_signup_rejects_empty_username(client):
    \"\"\"Empty username should return 400.\"\"\"
    resp = client.post("/signup", data={"username": ""})
    assert resp.status_code == 400

def test_signup_rejects_whitespace_only(client):
    \"\"\"Whitespace-only username should return 400.\"\"\"
    resp = client.post("/signup", data={"username": "   "})
    assert resp.status_code == 400

def test_signup_accepts_valid_username(client):
    \"\"\"Valid username should return 200.\"\"\"
    resp = client.post("/signup", data={"username": "john_doe"})
    assert resp.status_code in [200, 201]
    
def test_signup_creates_user(client):
    \"\"\"Signup should create user in database.\"\"\"
    resp = client.post("/signup", data={"username": "test_user_123"})
    # Verify user was created
    assert resp.json.get("status") == "success"
"""
```

---

## 🎯 Feature 4: Test Execution & Validation

### What It Does
Runs the generated tests on a copy of the repository to verify the fix works.

### Why It's Critical
We don't run tests on the real repository (too risky!). We:
1. Copy the repo to temporary directory
2. Apply the fix to the copy
3. Run tests on the copy
4. Report results

### How It Works

**Step 1: Create Temp Copy**
```python
# File: core/testing/test_runner.py
temp_dir = Path("data/temp_tests") / ticket_id
shutil.copytree(
    "sample_target",  # Source repo
    temp_dir / "sample_target",  # Temp copy
    ignore=shutil.ignore_patterns(".git", "__pycache__", "*.pyc")
)
```

**Step 2: Apply Fix to Temp Copy**
```python
for change in fix['changes']:
    filepath = temp_dir / "sample_target" / change['filepath']
    original = change['original_code']
    fixed = change['fixed_code']
    
    # Read file
    content = filepath.read_text()
    
    # Replace original with fixed (only first occurrence)
    content = content.replace(original, fixed, 1)
    
    # Write back
    filepath.write_text(content)
```

**Step 3: Write Test File**
```python
test_file = temp_dir / f"test_bugsage_{ticket_id}.py"
test_file.write_text(test_code)
```

**Step 4: Run Pytest**
```python
result = subprocess.run(
    [
        sys.executable, "-m", "pytest",
        test_file.name,
        "-v",  # Verbose
        "--tb=short",  # Short traceback
        "--timeout=30",  # Kill after 30 seconds
    ],
    capture_output=True,  # Capture stdout/stderr
    text=True,
    timeout=60,  # Process timeout
    cwd=str(temp_dir)  # Run from temp directory
)
```

**Step 5: Parse Results**
```python
# Sample output:
"""
test_signup.py::test_empty_username PASSED
test_signup.py::test_whitespace_username PASSED
test_signup.py::test_valid_username PASSED
test_signup.py::test_creates_user PASSED

======================== 4 passed in 0.23s ========================
"""

# Parse to extract:
passed = 4      # Count of passing tests
failed = 0      # Count of failing tests
errors = 0      # Count of errors
```

### Example Output
```python
test_results = {
    "passed": 4,
    "failed": 0,
    "errors": 0,
    "output": "4 passed in 0.23s"
}
```

---

## 🎯 Feature 5: HTML Review Document Generation

### What It Does
Creates a beautiful, interactive HTML document showing the bug, fix, and test results for human review.

### Why It's Needed
Developers need to understand what changed before approving. HTML gives:
- Professional appearance
- Easy comparison (before/after)
- Clear test results
- Clickable approval buttons

### How It Works

**Step 1: Prepare Data**
```python
# File: core/review/doc_generator.py
review_data = {
    "ticket_id": "18b0711e-8e03-49ec-8b54-affe03eb4389",
    "summary": "Signup endpoint crashes when username is empty",
    "description": "POST /signup with empty username returns 500 instead of 400",
    "priority": "High",
    "root_cause": "No validation of empty username input",
    "fix_summary": "Add validation to check if username is empty",
    "changes": [...],  # Code changes
    "test_code": "...",  # Generated tests
    "test_results": {
        "passed": 4,
        "failed": 0,
        "errors": 0
    },
    "confidence": "HIGH"
}
```

**Step 2: Render Jinja2 Template**
```python
from jinja2 import Template

# HTML template with variables
html = """
<!DOCTYPE html>
<html>
<head>
    <title>BugSage Review — {{ ticket_id }}</title>
    <style> ... (CSS styling) ... </style>
</head>
<body>
    <h1>{{ summary }}</h1>
    <p>{{ description }}</p>
    
    <h2>Root Cause</h2>
    <div class="root-cause">{{ root_cause }}</div>
    
    <h2>Changes</h2>
    {% for change in changes %}
        <div class="change">
            <h3>{{ change.filepath }}</h3>
            <div class="diff">
                <div class="del">- {{ change.original_code }}</div>
                <div class="add">+ {{ change.fixed_code }}</div>
            </div>
            <p>{{ change.explanation }}</p>
        </div>
    {% endfor %}
    
    <h2>Test Results</h2>
    <div class="test-results">
        <div class="stat">✅ Passed: {{ test_results.passed }}</div>
        <div class="stat">❌ Failed: {{ test_results.failed }}</div>
    </div>
    
    <h2>Approval</h2>
    <button onclick="approve()">✅ Approve & Merge</button>
    <button onclick="reject()">❌ Reject</button>
</body>
</html>
"""

# Render with data
template = Template(html)
rendered = template.render(review_data)
```

**Step 3: Save HTML File**
```python
output_path = Path("data/review_docs") / f"{ticket_id}.html"
output_path.write_text(rendered)
```

**Result**: Beautiful HTML file at `data/review_docs/18b0711e.html`

---

## 🎯 Feature 6: Ticket State Management & Persistence

### What It Does
Manages the lifecycle of each ticket and saves progress to JSON files.

### Why It's Important
- **Recovery**: If app crashes, all ticket data is preserved
- **History**: Can review what happened to each ticket
- **Audit Trail**: Who approved what, when
- **Concurrent Processing**: Multiple tickets processed simultaneously

### How It Works

**Step 1: Create Ticket Object**
```python
# File: core/ticket_manager.py
ticket = Ticket(
    ticket_id="18b0711e-8e03-49ec-8b54-affe03eb4389",
    summary="Signup endpoint crashes",
    description="POST /signup with empty username returns 500",
    priority="High",
    source="mock"  # or "jira"
)
# Attributes:
# ticket.status = "QUEUED"
# ticket.created_at = "2024-05-25T10:30:00"
# ticket.progress = 0  # 0-100%
# ticket.log = []  # Status messages
```

**Step 2: Update Status During Pipeline**
```python
manager.update_status(
    ticket_id="18b0711e...",
    status="RETRIEVING",
    progress=20,
    log_msg="✅ Retrieved 8 code chunks",
    retrieved_chunks=[...]
)
```

**Step 3: Persist to JSON**
```python
# File: data/tickets/18b0711e-8e03-49ec-8b54-affe03eb4389.json
{
    "id": "18b0711e-8e03-49ec-8b54-affe03eb4389",
    "summary": "Signup endpoint crashes when username is empty",
    "description": "POST /signup with empty username returns 500 instead of 400",
    "priority": "High",
    "source": "mock",
    "status": "REVIEW_READY",
    "created_at": "2024-05-25T10:30:00",
    "updated_at": "2024-05-25T10:35:00",
    "progress": 100,
    "retrieved_chunks": [
        {
            "text": "def signup(data):\n    username = data['username']\n    ...",
            "file": "api/auth.py",
            "lines": [45, 60]
        }
    ],
    "generated_fix": {
        "root_cause": "...",
        "changes": [...],
        "confidence": "HIGH"
    },
    "generated_tests": "import pytest\n...",
    "test_results": {
        "passed": 4,
        "failed": 0,
        "errors": 0
    },
    "review_doc_path": "data/review_docs/18b0711e.html",
    "error_message": null,
    "log": [
        "⏳ Ticket created",
        "🔍 RETRIEVING: Stage 1/4: Searching codebase...",
        "✅ Retrieved 8 code chunks",
        "🤖 GENERATING: Stage 2/4: Gemini generating fix...",
        "✅ Fix generated",
        "🧪 TESTING: Stage 3/4: Running pytest...",
        "✅ Tests passed: 4 ✓, 0 ✗",
        "📋 REVIEW_READY: Generated review document"
    ]
}
```

### Thread-Safety
```python
# File: core/ticket_manager.py
class TicketManager:
    def __init__(self):
        self._lock = threading.Lock()  # Prevents race conditions
        self._tickets = {}  # In-memory store
    
    def update_status(self, ticket_id, status, ...):
        with self._lock:  # Acquire lock
            ticket = self._tickets[ticket_id]
            ticket.status = status
            ticket.updated_at = datetime.utcnow()
            self._save_to_disk(ticket)  # Persit atomically
            # Release lock automatically
```

---

## 🎯 Feature 7: Real-Time Dashboard

### What It Does
Shows live status of all tickets, updating in real-time as pipeline progresses.

### Why It's Useful
Users can see:
- ✅ Progress of each ticket
- ✅ Status of each stage
- ✅ Error messages if something fails
- ✅ Overall system health

### How It Works

**Step 1: Streamlit Re-runs**
```python
# File: pages/1_Dashboard.py
import streamlit as st

# Get all tickets
tickets = manager.all()

# Streamlit re-runs this script multiple times per second
# Each run fetches latest ticket state from disk/memory
for ticket in tickets:
    # Display ticket with current status
    col1.metric("Status", ticket.status)
    col2.metric("Progress", f"{ticket.progress}%")
    col3.write(ticket.log[-1])  # Latest log message
```

**Step 2: Live Updates**
```python
# Streamlit automatically updates UI when:
# 1. User interacts with widget
# 2. File changes (can configure to watch)
# 3. Using st.session_state changes
# 4. Time-based refresh (can add with time.sleep)

# For real-time: Use st.empty() + loop
st.write("Live Status:")
placeholder = st.empty()

while True:
    ticket = manager.get(ticket_id)
    with placeholder.container():
        st.progress(ticket.progress / 100)
        st.write(f"Status: {ticket.status}")
    time.sleep(0.5)  # Update every 500ms
```

### UI Components
```python
# Summary Metrics
col1, col2, col3 = st.columns(3)
col1.metric("Total Tickets", 15)
col2.metric("🔄 Active", 3)
col3.metric("✅ Approved", 10)

# Ticket List
st.dataframe(
    tickets_df,
    columns=["ID", "Summary", "Status", "Progress"],
    hide_index=True
)

# Real-time Progress
st.progress(0.75)  # 75% complete

# Status Indicator
status_col, msg_col = st.columns([1, 4])
status_col.markdown("🤖 GENERATING")
msg_col.write("Gemini is creating code fix...")
```

---

## Summary of All Features Working Together

```
1. User creates ticket "Login fails"
                ↓
2. FAISS finds relevant code (semantic search)
                ↓
3. Gemini generates fix (AI generation)
                ↓
4. Test cases created (AI generation)
                ↓
5. Temp repo created, fix applied, tests run (automated testing)
                ↓
6. Review HTML generated (document generation)
                ↓
7. Ticket saved to JSON (persistence)
                ↓
8. Dashboard shows progress (real-time UI)
                ↓
9. Developer approves (human review)
                ↓
10. Git branch created, code merged (version control)
```

Each feature depends on the others creating a complete, integrated system!
