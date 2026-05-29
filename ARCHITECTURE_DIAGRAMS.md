# BugSage AI - Architecture & Flow Diagrams

## 1. System Architecture Diagram

```
┌─────────────────────────────────────────────────────────────────────┐
│                        BugSage AI System                             │
└─────────────────────────────────────────────────────────────────────┘

                          ┌──────────────────────┐
                          │  Streamlit Frontend  │
                          │   (Presentation)     │
                          └──────────┬───────────┘
                                     │
                    ┌────────────────┼────────────────┐
                    │                │                │
            ┌───────▼───────┐ ┌─────▼──────┐ ┌──────▼──────┐
            │  Dashboard    │ │Fix Viewer  │ │  Settings   │
            │  - Overview   │ │- Review    │ │ - Configure │
            │  - Submit     │ │- Approve   │ │ - Reindex   │
            └───────────────┘ └────────────┘ └─────────────┘
                    │
                    │ (WebSocket)
                    │
            ┌───────▼─────────────────────────────────┐
            │  Ticket Manager (State Management)      │
            │  - In-memory store                       │
            │  - JSON persistence                      │
            │  - Thread-safe operations                │
            └───────┬─────────────────────────────────┘
                    │
                    │ (Background Thread)
                    │
        ┌───────────▼────────────────────────────┐
        │    Pipeline Orchestrator              │
        │  (Runs 4 sequential stages)           │
        └───┬──────┬──────┬──────┬──────────────┘
            │      │      │      │
    ┌───────▼──┐ │      │      │
    │ Stage 1  │ │      │      │
    │ RETRIEVE │ │      │      │
    │  CODE    │ │      │      │
    └────┬─────┘ │      │      │
         │       │      │      │
         │     ┌─▼──────▼────┐ │
         │     │  Stage 2    │ │
         │     │  GENERATE   │ │
         │     │   FIX+TESTS │ │
         │     └────┬────────┘ │
         │          │          │
         │         ┌┴──────────┬┘
         │         │           │
         │      ┌──▼──────────┐│
         │      │  Stage 3    ││
         │      │  TEST       ││
         │      └──┬──────────┘│
         │         │           │
         │        ┌┴───────────┘
         │        │
         │      ┌─▼──────────────┐
         │      │  Stage 4       │
         │      │  REVIEW_READY  │
         │      └────────────────┘
         │
         └──────────► Ticket Manager (Update Status)


┌───────────────────────────────────────────────────────────────────┐
│                     Backend Services                               │
├───────────────────────────────────────────────────────────────────┤
│                                                                     │
│  ┌─────────────────┐  ┌──────────────────┐  ┌──────────────────┐ │
│  │ FAISS Vector DB │  │  Gemini AI API   │  │  Pytest Testing  │ │
│  │  (Code Search)  │  │   (Fix Gen)      │  │  (Validation)    │ │
│  └─────────────────┘  └──────────────────┘  └──────────────────┘ │
│                                                                     │
│  ┌─────────────────┐  ┌──────────────────┐  ┌──────────────────┐ │
│  │  Git Manager    │  │ Jira Webhook     │  │ Review Doc Gen   │ │
│  │  (VCS)          │  │ (Ticket Input)   │  │ (HTML Reports)   │ │
│  └─────────────────┘  └──────────────────┘  └──────────────────┘ │
│                                                                     │
└───────────────────────────────────────────────────────────────────┘

┌───────────────────────────────────────────────────────────────────┐
│                   External Services                                │
├───────────────────────────────────────────────────────────────────┤
│  ┌──────────────────┐  ┌──────────────────┐  ┌────────────────┐  │
│  │  Google Gemini   │  │  Git Repository  │  │  JIRA Server   │  │
│  │  (Cloud API)     │  │  (Remote)        │  │  (Optional)    │  │
│  └──────────────────┘  └──────────────────┘  └────────────────┘  │
└───────────────────────────────────────────────────────────────────┘

┌───────────────────────────────────────────────────────────────────┐
│                   Data Storage                                     │
├───────────────────────────────────────────────────────────────────┤
│  data/                                                              │
│  ├── faiss_index/        (Persistent vector embeddings)            │
│  ├── tickets/            (Ticket state JSON files)                 │
│  ├── review_docs/        (Generated HTML reports)                  │
│  ├── temp_tests/         (Temporary copies for testing)            │
│  └── bugsage.log         (Application logs)                        │
└───────────────────────────────────────────────────────────────────┘
```

---

## 2. Pipeline Workflow - Detailed Flow

```
USER SUBMITS BUG TICKET
         │
         ▼
┌─────────────────────────────────────┐
│   STAGE 1: RETRIEVING               │
│   (Code Search & Context Retrieval) │
└────────┬────────────────────────────┘
         │
         │  1. Load FAISS Index from disk
         │  2. Convert ticket to embedding vector
         │     (Using Sentence Transformer)
         │  3. Query FAISS for similar vectors
         │  4. Retrieve top-8 code chunks
         │  5. Add metadata (file path, line numbers)
         │
         ▼
    ✅ Retrieved chunks:
    - Chunk 1: "def login(user): ..."
    - Chunk 2: "def authenticate(): ..."
    - ... (up to 8 chunks)
         │
         ▼
┌─────────────────────────────────────┐
│   STAGE 2: GENERATING               │
│   (AI Fix & Test Generation)        │
└────────┬────────────────────────────┘
         │
         │  1. Prepare Gemini prompt with:
         │     - Bug ticket (summary + description)
         │     - Retrieved code context (top-8 chunks)
         │     - Instructions (JSON format required)
         │
         │  2. Call Gemini API
         │     gemini.generate_content(prompt)
         │
         │  3. Parse response JSON:
         │     {
         │       "root_cause": "...",
         │       "fix_summary": "...",
         │       "changes": [
         │         {
         │           "filepath": "...",
         │           "original_code": "...",
         │           "fixed_code": "...",
         │           "explanation": "..."
         │         }
         │       ],
         │       "confidence": "HIGH|MEDIUM|LOW",
         │       "side_effects": "..."
         │     }
         │
         │  4. Generate test cases
         │     gemini.generate_content(test_prompt)
         │
         │  5. Get pytest code as string
         │
         ▼
    ✅ Generated fix + tests
         │
         ▼
┌─────────────────────────────────────┐
│   STAGE 3: TESTING                  │
│   (Validation & Verification)       │
└────────┬────────────────────────────┘
         │
         │  1. Create temp directory
         │  2. Copy entire repo to temp dir
         │     ├── sample_target/
         │     ├── __init__.py
         │     ├── api_client.py
         │     ├── file_processor.py
         │     └── stats.py
         │
         │  3. Apply fix to temp copy
         │     For each change:
         │       ├── Open file
         │       ├── Find original_code
         │       ├── Replace with fixed_code
         │       └── Save file
         │
         │  4. Write test file
         │     data/temp_tests/<ticket-id>/
         │     test_bugsage_<ticket-id>.py
         │
         │  5. Run pytest
         │     subprocess.run([
         │       "python", "-m", "pytest",
         │       "test_file.py",
         │       "-v", "--tb=short"
         │     ], timeout=30, cwd=temp_dir)
         │
         │  6. Parse output:
         │     Passed: ✓ (green)
         │     Failed: ✗ (red)
         │     Errors: 💥
         │
         ▼
    ✅ Test results:
    {
      "passed": 5,
      "failed": 0,
      "errors": 0,
      "output": "pytest output..."
    }
         │
         ▼
┌─────────────────────────────────────┐
│   STAGE 4: REVIEW_READY             │
│   (Generate Review Document)        │
└────────┬────────────────────────────┘
         │
         │  1. Collect all data:
         │     ├── Ticket info (summary, description)
         │     ├── Retrieved chunks
         │     ├── Fix details (changes)
         │     ├── Test code
         │     └── Test results
         │
         │  2. Render Jinja2 HTML template
         │  3. Save HTML file:
         │     data/review_docs/<ticket-id>.html
         │
         ▼
    ✅ Review document generated
         │
         ▼
    TICKET STATUS = REVIEW_READY
         │
         ▼
    WAITING FOR HUMAN APPROVAL
         │
    ┌────┴─────────────────┐
    │                      │
    ▼ APPROVE              ▼ REJECT
┌───────────────┐     ┌──────────────┐
│ Git Merge     │     │ Ticket marked│
│ - Create      │     │ REJECTED     │
│   branch      │     │ - Dev can    │
│ - Commit fix  │     │   retry or   │
│ - Push        │     │   manually   │
│               │     │   fix        │
│ Status:       │     └──────────────┘
│ APPROVED      │
└───────────────┘
```

---

## 3. Code Retrieval Process - FAISS

```
┌─────────────────────────────────────────────────────┐
│           CODE INDEXING (One-time setup)            │
└────────────┬────────────────────────────────────────┘
             │
             ▼
     ┌──────────────────┐
     │  Repository      │
     │  sample_target/  │
     └────────┬─────────┘
              │
              │ Read all .py files
              │
              ▼
     ┌──────────────────────────────────────┐
     │  Code Chunker                        │
     │  - Split by 1500 chars               │
     │  - 200 char overlap                  │
     │  - Keep metadata (file, line no)     │
     └──────────┬───────────────────────────┘
                │
                ▼ [Chunks]
        ┌───────────────────┐
        │ Chunk 0           │
        │ "def api_call():  │
        │  ...              │
        │ (1500 chars)      │
        └───────────────────┘
        ┌───────────────────┐
        │ Chunk 1           │
        │ "...              │
        │ (overlaps prev)   │
        │ ...               │
        └───────────────────┘
        ... (many chunks)
                │
                ▼
     ┌─────────────────────────────────┐
     │  Sentence Transformer           │
     │  Model: all-MiniLM-L6-v2        │
     │                                  │
     │  Convert each chunk to vector:   │
     │  text → [0.25, -0.51, 0.12, ...] │
     │         (384-dim vector)         │
     └──────────┬──────────────────────┘
                │
                ▼ [Embeddings]
        Matrix of 384-dim vectors
        Shape: (num_chunks, 384)
                │
                ▼
     ┌──────────────────────────────┐
     │  FAISS Index                 │
     │  - Index vectors in memory   │
     │  - Build search structure    │
     │  - Persist to disk           │
     │                               │
     │  data/faiss_index/           │
     │  ├── index.faiss             │
     │  ├── metadata.json           │
     │  └── info.json               │
     └──────────────────────────────┘


┌─────────────────────────────────────────────────────┐
│           CODE SEARCH (At runtime)                  │
└────────────┬────────────────────────────────────────┘
             │
    Input: Bug Ticket
    {
      "summary": "Login button crashes",
      "description": "NullPointerException when..."
    }
             │
             ▼
    ┌─────────────────────────────────┐
    │  Load FAISS Index from disk     │
    │  Load Sentence Transformer      │
    └─────────────┬───────────────────┘
                  │
                  ▼
    Combine ticket text:
    query = "Login button crashes\n
             NullPointerException when..."
                  │
                  ▼
    ┌──────────────────────────────┐
    │  Embed query to vector       │
    │  query_vector = [0.1, -0.3...] │
    │  (384 dimensions)            │
    └──────────┬───────────────────┘
               │
               ▼
    ┌────────────────────────────────┐
    │  FAISS Search                  │
    │  index.search(query_vector, k=8)│
    │                                 │
    │  Find 8 most similar vectors   │
    └──────────┬────────────────────┘
               │
               ▼ [Top 8 chunk indices]
    Returns:
    - Chunk index: 42 (similarity: 0.95)
    - Chunk index: 87 (similarity: 0.89)
    - Chunk index: 15 (similarity: 0.87)
    - ... (5 more)
               │
               ▼
    ┌────────────────────────────────┐
    │  Retrieve Metadata             │
    │  For each chunk index:         │
    │  - Read metadata.json          │
    │  - Get file path               │
    │  - Get line numbers            │
    │  - Get chunk text              │
    └──────────┬────────────────────┘
               │
               ▼ [8 Code Chunks with Context]
        ┌──────────────────────┐
        │ Chunk 0              │
        │ File: api_client.py  │
        │ Lines: 45-60         │
        │ Similarity: 0.95     │
        │ Code: "def login..." │
        └──────────────────────┘
        ... (7 more chunks)
               │
               ▼
    PASSED TO GEMINI FOR FIX GENERATION
```

---

## 4. AI Generation Process - Gemini

```
┌──────────────────────────────────────┐
│   Input: 8 Code Chunks + Bug Ticket  │
└────────┬─────────────────────────────┘
         │
         ▼
    Build Prompt:
    ┌────────────────────────────────────────┐
    │ You are BugSage AI...                  │
    │                                         │
    │ Bug: {ticket.summary}                  │
    │ {ticket.description}                   │
    │                                         │
    │ Retrieved Code Context:                │
    │ {chunk[0].text}                        │
    │ {chunk[1].text}                        │
    │ ... (all 8 chunks)                     │
    │                                         │
    │ Analyze the bug and provide JSON:      │
    │ {                                      │
    │   "root_cause": "...",                 │
    │   "fix_summary": "...",                │
    │   "changes": [...],                    │
    │   "confidence": "HIGH|MEDIUM|LOW",     │
    │   "side_effects": "..."                │
    │ }                                      │
    └────────────────────────────────────────┘
         │
         ▼
    ┌──────────────────────────────────────────┐
    │  Call Gemini API                         │
    │  - Model: gemini-2.5-flash              │
    │  - Temperature: 0.2 (consistent)        │
    │  - Max tokens: 8192                     │
    │  - With retry logic (exponential backoff)│
    └────────┬─────────────────────────────────┘
             │
             ▼ (API Response)
    ┌────────────────────────────────────────────┐
    │ {                                          │
    │   "root_cause": "Missing null check",     │
    │   "fix_summary": "Add email validation",  │
    │   "changes": [                            │
    │     {                                     │
    │       "filepath": "auth/login.py",       │
    │       "original_code":                   │
    │         "user.email = request.form[...]" │
    │       "fixed_code":                      │
    │         "if request.form.get('email'):  │
    │          user.email = ..."              │
    │       "explanation":                    │
    │         "Prevents KeyError"              │
    │     }                                     │
    │   ],                                      │
    │   "confidence": "HIGH",                  │
    │   "side_effects": "None"                 │
    │ }                                        │
    └────────────────────────────────────────────┘
             │
             ▼
    ┌──────────────────────────────┐
    │  Parse JSON Response         │
    │  Extract all fields          │
    │  Validate structure          │
    └────────┬─────────────────────┘
             │
             ▼
    FIX OBJECT CREATED
             │
             ▼
    Generate Tests:
    Build test prompt:
    ┌────────────────────────────────────────────┐
    │ Write pytest for this bug fix:             │
    │ Root cause: {fix.root_cause}              │
    │ Fix: {fix.changes}                        │
    │                                            │
    │ Rules:                                    │
    │ - Return only valid Python code          │
    │ - Use Flask test client                  │
    │ - Keep tests simple                      │
    │ - No triple-quoted strings               │
    │                                            │
    │ Template:                                 │
    │ import pytest                             │
    │ ...                                       │
    └────────────────────────────────────────────┘
             │
             ▼
    ┌──────────────────────────────┐
    │  Call Gemini API (again)     │
    │  For test generation         │
    └────────┬─────────────────────┘
             │
             ▼ (API Response)
    ┌───────────────────────────────────┐
    │ import pytest                     │
    │ import sys, os                    │
    │ sys.path.insert(...)              │
    │ from app import app               │
    │                                   │
    │ @pytest.fixture                   │
    │ def client():                     │
    │     app.config["TESTING"] = True  │
    │     with app.test_client() as c:  │
    │         yield c                   │
    │                                   │
    │ def test_email_validation(client):│
    │     resp = client.post(...)       │
    │     assert resp.status_code == 201│
    │                                   │
    │ # ... (more tests)                │
    └───────────────────────────────────┘
             │
             ▼
    TESTS OBJECT CREATED
             │
             ▼ Ready for Testing Stage
```

---

## 5. Testing Process

```
┌─────────────────────────────────────────┐
│  Input: Fix + Tests + Repo Path         │
└────────┬────────────────────────────────┘
         │
         ▼
    ┌─────────────────────────────┐
    │  Create Temp Directory      │
    │  /data/temp_tests/<id>/     │
    └────────┬────────────────────┘
             │
             ▼
    ┌──────────────────────────────┐
    │  Copy Repository             │
    │  From: sample_target/        │
    │  To: temp/sample_target/     │
    │                               │
    │  (ignore .git, __pycache__)  │
    └──────────┬───────────────────┘
               │
               ▼ [Repo copy in temp]
        temp_tests/<id>/
        ├── sample_target/
        │   ├── __init__.py
        │   ├── api_client.py
        │   ├── file_processor.py
        │   └── stats.py
               │
               ▼
        ┌──────────────────────────┐
        │  Apply Fix               │
        │  For each change:        │
        │  1. Open file            │
        │  2. Find original_code   │
        │  3. Replace with fixed   │
        │  4. Save                 │
        └────────┬─────────────────┘
                 │
                 ▼ [Code patched]
        ┌──────────────────────────┐
        │  Write Test File         │
        │  test_bugsage_<id>.py   │
        │                          │
        │  Content:                │
        │  import pytest           │
        │  ... (generated tests)   │
        └────────┬─────────────────┘
                 │
                 ▼
        ┌──────────────────────────────┐
        │  Run Pytest                  │
        │  subprocess.run([            │
        │    "python", "-m",           │
        │    "pytest",                 │
        │    "test_file.py",           │
        │    "-v", "--tb=short"        │
        │  ], timeout=30)              │
        │                              │
        │  CWD: temp_tests/<id>/      │
        └────────┬─────────────────────┘
                 │
                 ▼ [pytest running]
        ┌──────────────────────────┐
        │  Pytest Output           │
        │                          │
        │  test_1.py::test_a PASSED│
        │  test_1.py::test_b PASSED│
        │  test_1.py::test_c FAILED│
        │  ....                    │
        │                          │
        │  3 passed, 1 failed      │
        └────────┬─────────────────┘
                 │
                 ▼
        ┌──────────────────────────┐
        │  Parse Output            │
        │  - Count passed          │
        │  - Count failed          │
        │  - Count errors          │
        │  - Extract output text   │
        └────────┬─────────────────┘
                 │
                 ▼ [Results Object]
        {
          "passed": 3,
          "failed": 1,
          "errors": 0,
          "output": "...pytest output..."
        }
                 │
                 ▼
    PASSED TO REVIEW DOC GENERATOR
```

---

## 6. Complete Ticket Lifecycle States

```
┌─────────────┐
│   QUEUED    │  (Just created, waiting to start)
└──────┬──────┘
       │ pipeline starts
       ▼
┌──────────────────┐
│   RETRIEVING     │  (Searching FAISS for code)
└──────┬───────────┘
       │
       ├─→ chunks found ──┐
       │                  │
       │                  ▼
       │          ┌────────────────────┐
       │          │   GENERATING       │
       │          │   (Gemini creating │
       │          │    fix + tests)    │
       │          └──────┬─────────────┘
       │                 │
       │                 ▼
       │          ┌──────────────────┐
       │          │   TESTING        │
       │          │   (Running pytest)│
       │          └──────┬───────────┘
       │                 │
       │                 ▼
       │          ┌────────────────────────┐
       │          │   REVIEW_READY         │
       │          │   (HTML doc generated) │
       │          └─────┬──────────────────┘
       │                │
       │          ┌─────┴──────────┐
       │          │                │
       │          ▼ approve        ▼ reject
       │      ┌────────┐      ┌──────────┐
       │      │APPROVED│      │ REJECTED │
       │      └────────┘      └──────────┘
       │
       ├─→ No chunks found ──→ ┌──────────┐
                               │  FAILED  │
                               └──────────┘
       │
       ├─→ Gemini error ──→ ┌──────────┐
                           │  FAILED  │
                           └──────────┘
       │
       ├─→ Tests fail too ──→ ┌──────────┐
                              │  FAILED  │
                              └──────────┘
```

---

## 7. File Operations Flow

```
DATA PERSISTENCE:

Ticket Created
    │
    ▼ save
data/tickets/
├── 18b0711e.json        ← {"id": "...", "status": "QUEUED", "..."}
├── 3e69bade.json        ← {"id": "...", "status": "REVIEWING", "..."}
└── ...

During Pipeline Execution
    │
    ├─ Retrieve Stage
    │  └─→ Update ticket.retrieved_chunks
    │  └─→ Save to data/tickets/<id>.json
    │
    ├─ Generation Stage
    │  └─→ Update ticket.generated_fix
    │  └─→ Update ticket.generated_tests
    │  └─→ Save to data/tickets/<id>.json
    │
    ├─ Testing Stage
    │  └─→ Copy repo to data/temp_tests/<id>/
    │  └─→ Apply fixes
    │  └─→ Write test file to data/temp_tests/<id>/
    │  └─→ Run pytest
    │  └─→ Update ticket.test_results
    │  └─→ Save to data/tickets/<id>.json
    │
    └─ Review Stage
       └─→ Generate HTML report
       └─→ Save to data/review_docs/<id>.html
       └─→ Update ticket.review_doc_path
       └─→ Save to data/tickets/<id>.json

Human Approval
    │
    └─→ Update ticket.status = "APPROVED"
    └─→ Git Manager:
        ├─ Create branch: bugfix/<id>
        ├─ Commit changes
        └─ Push to remote
    └─→ Save to data/tickets/<id>.json
```

This diagram shows how all the pieces fit together!
