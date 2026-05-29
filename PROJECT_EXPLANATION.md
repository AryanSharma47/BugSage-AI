# BugSage AI - Complete Project Explanation

## 🎯 Project Overview

**BugSage AI** is an intelligent **AI-powered automated bug-fixing assistant** that automatically detects bugs, finds relevant code, generates fixes with test cases, validates them, and creates comprehensive review documents for developer approval.

### Main Objective
Reduce manual debugging work by using AI (Google Gemini) to:
- ✅ Automatically generate code fixes
- ✅ Create test cases
- ✅ Run tests to validate fixes
- ✅ Generate human-readable review documents
- ✅ Track approval workflow

---

## 🏗️ Architecture Overview

The project follows a **modular pipeline architecture**:

```
Jira/Mock Ticket → Semantic Search → AI Generation → Testing → Review Document → Approval → Git Push
```

### Technology Stack
- **Frontend**: Streamlit (web interface)
- **Backend**: Python with Flask (webhook server)
- **AI Model**: Google Gemini 2.5 Flash (code generation)
- **Vector Database**: FAISS (semantic code search)
- **Embeddings**: Sentence Transformers (all-MiniLM-L6-v2)
- **Testing**: Pytest
- **Version Control**: GitPython

---

## 📂 Project Structure & Components

### 1. **`core/` - Core Processing Modules**

#### **`pipeline.py` - Main Orchestrator**
**Purpose**: Coordinates the entire bug-fixing workflow

**How it works**:
- Receives a ticket (bug report)
- Runs 4 sequential stages:
  1. **RETRIEVING**: Searches codebase for relevant code using FAISS
  2. **GENERATING**: Uses Gemini AI to create fixes + test cases
  3. **TESTING**: Runs pytest on a temporary copy of the repo
  4. **REVIEW_READY**: Generates HTML review document

**Pipeline Stages**:
```
QUEUED → RETRIEVING → GENERATING → TESTING → REVIEW_READY → APPROVED/REJECTED
```

#### **`ticket_manager.py` - State Management**
**Purpose**: Manages ticket lifecycle and persistence

**Features**:
- Thread-safe ticket storage (in-memory + JSON persistence)
- Tracks each ticket's status, progress (0-100%), and logs
- Stores intermediate results:
  - Retrieved code chunks
  - Generated fix and tests
  - Test results
  - Review document path
- JSON persistence in `data/tickets/` for persistence across restarts

---

### 2. **`core/retrieval/` - Semantic Code Search**

#### **`indexer.py` - FAISS Vector Database**
**Purpose**: Build and query a searchable code index

**How it works**:
1. **Chunking**: Splits repository files into overlapping code chunks
   - Chunk size: 1500 characters
   - Overlap: 200 characters (maintains context)
2. **Embedding**: Converts text chunks into numerical vectors
   - Uses Sentence Transformers (all-MiniLM-L6-v2)
   - Runs in batches of 64 for efficiency
3. **Indexing**: Stores vectors in FAISS index for fast similarity search

**Process**:
```
Repository Files → Code Chunker → Embeddings (Sentence Transformers) 
→ FAISS Index (persisted in data/faiss_index/)
```

**Search**:
- When bug ticket arrives, description is embedded
- FAISS finds top-k most similar code chunks (default: 8)
- Returns relevant code context for Gemini

#### **`code_chunker.py` - Code Splitting**
**Purpose**: Break code files into manageable chunks

**Features**:
- Supports multiple languages: Python, JavaScript, TypeScript, Java, Go, C++, C
- Respects file extensions filter
- Maintains metadata: file path, line numbers, language

---

### 3. **`core/generation/` - AI-Powered Fix Generation**

#### **`gemini_client.py` - Gemini API Wrapper**
**Purpose**: Interface with Google's Gemini 2.5 Flash model

**Features**:
- Manages API calls with exponential backoff retry logic
- Handles JSON response parsing
- Configurable parameters:
  - Temperature: 0.2 (low randomness for deterministic fixes)
  - Max tokens: 8192
  - Model: Gemini 2.5 Flash (fast, efficient)

#### **`fix_generator.py` - AI Fix Creator**
**Purpose**: Generate bug fixes and test cases using Gemini

**Two Main Functions**:

1. **`generate_fix(summary, description, chunks)`**:
   - Sends bug description + retrieved code to Gemini
   - Prompts Gemini to:
     - Analyze root cause
     - Provide fix summary
     - Generate code changes (file path + exact code replacements)
     - Assign confidence level (HIGH/MEDIUM/LOW)
     - List potential side effects
   - Returns JSON with fix details

   **Example Output**:
   ```json
   {
     "root_cause": "Missing null check in user authentication",
     "fix_summary": "Add validation before accessing user object",
     "changes": [
       {
         "filepath": "auth/login.py",
         "original_code": "user.email = request.form['email']",
         "fixed_code": "if request.form.get('email'):\n    user.email = request.form['email']",
         "explanation": "Prevents KeyError when email is missing"
       }
     ],
     "confidence": "HIGH",
     "side_effects": "None expected"
   }
   ```

2. **`generate_tests(summary, fix, chunks)`**:
   - Generates pytest test cases that verify the fix works
   - Creates simple, focused unit tests
   - Tests API endpoints and business logic

---

### 4. **`core/testing/` - Automated Testing**

#### **`test_runner.py` - Local Validation**
**Purpose**: Apply fix and run tests to verify correctness

**Process**:
1. **Copy Repository**: Creates a temporary copy to avoid affecting original
2. **Apply Fix**: Replaces original code with fixed code in temp copy
3. **Write Test File**: Saves generated test code as `test_bugsage_<ticket_id>.py`
4. **Run Pytest**: Executes tests with timeout protection (30 seconds)
5. **Parse Results**: Extracts pass/fail/error counts

**Output**:
```python
{
  "passed": 5,      # Number of tests that passed
  "failed": 0,      # Number of tests that failed
  "errors": 0,      # Number of test errors
  "output": "..."   # Full pytest output
}
```

---

### 5. **`core/review/` - Review Document Generation**

#### **`doc_generator.py` - HTML Review Report**
**Purpose**: Create beautiful, comprehensive review documents

**Document Contents**:
- **Ticket Info**: Summary, description, priority
- **Root Cause Analysis**: AI-identified root cause
- **Code Changes**: Side-by-side diff of changes
- **Test Results**: Pass/fail counts and details
- **Confidence Score**: AI confidence in fix quality
- **Side Effects**: Potential risks
- **Approval Section**: Buttons for approve/reject

**HTML Features**:
- Dark theme (GitHub-like styling)
- Responsive design
- Syntax highlighting for code
- Diff visualization
- Status badges

---

### 6. **`core/jira/` - Ticket Source Integration**

#### **`webhook_server.py` - Jira Integration**
**Purpose**: Receive real Jira tickets via webhook

**Features**:
- Flask server listening on port 5001
- HMAC signature verification for security
- Converts Jira issue format to BugSage ticket format
- Routes: `/webhook/jira` (incoming tickets), `/merge/<ticket_id>` (approval)

#### **`mock_jira.py` - Demo Tickets**
**Purpose**: Simulate Jira for testing without real Jira setup

**Contains**:
- Pre-defined bug templates (e.g., NullPointerException, authentication errors)
- UI to create custom mock tickets
- Useful for development and demos

#### **`jira_client.py`**
**Purpose**: Query real Jira instance

**Features**:
- Authentication with JIRA_EMAIL + JIRA_API_TOKEN
- Fetch issues, add comments, link pull requests

---

### 7. **`core/git_ops/` - Version Control Integration**

#### **`git_manager.py`**
**Purpose**: Create branches and push approved fixes

**Features**:
- Create feature branches: `bugfix/<ticket-id>`
- Commit with descriptive message
- Push to remote repository
- Rollback on errors

---

### 8. **`pages/` - Streamlit UI**

#### **`1_Dashboard.py` - Main Dashboard**
**Shows**:
- 📊 Summary metrics (total, active, ready, approved, failed)
- 📋 Ticket list with live status
- ➕ Create mock tickets
- 🔄 Real-time status updates

#### **`2_Fix_Viewer.py` - Review & Approval**
**Shows**:
- Generated fix details
- Test results
- Review document preview
- ✅ Approve / ❌ Reject buttons

#### **`3_Settings.py` - Configuration**
**Allows**:
- Set target repository path
- Configure API keys
- Trigger re-indexing of codebase
- View statistics

---

## 🔄 Complete Workflow - Step by Step

### **Scenario: User submits a bug ticket**

```
1. USER SUBMITS TICKET
   ↓
   Dashboard → "Create Mock Ticket" form
   → Summary: "Login button doesn't work"
   → Description: "Clicking login crashes with NullPointerException"
   → Priority: High
   ↓
2. TICKET CREATED
   Ticket Manager creates Ticket object
   Status: QUEUED
   ↓
3. PIPELINE RUNS (Background Thread)
   
   ┌─ STAGE 1: RETRIEVING ─────────────────┐
   │ - Load FAISS index                     │
   │ - Convert ticket to vector             │
   │ - Search top 8 similar code chunks    │
   │ - Status: "Searching codebase..."     │
   └────────────────────────────────────────┘
          ↓ (chunks found)
          
   ┌─ STAGE 2: GENERATING ─────────────────┐
   │ - Send to Gemini:                      │
   │   * Bug summary + description          │
   │   * Retrieved code context             │
   │ - Gemini analyzes & returns:           │
   │   * Root cause                         │
   │   * Code changes                       │
   │   * Confidence score                   │
   │ - Generate pytest code                 │
   │ - Status: "AI Generating fix..."      │
   └────────────────────────────────────────┘
          ↓ (fix generated)
          
   ┌─ STAGE 3: TESTING ────────────────────┐
   │ - Copy repo to temp directory          │
   │ - Apply fix to temp copy               │
   │ - Write test file                      │
   │ - Run pytest (30 sec timeout)          │
   │ - Parse results                        │
   │ - Status: "Running tests..."           │
   └────────────────────────────────────────┘
          ↓ (tests completed)
          
   ┌─ STAGE 4: REVIEW_READY ───────────────┐
   │ - Generate HTML review document        │
   │ - Save to data/review_docs/            │
   │ - Status: REVIEW_READY                 │
   │ - Ready for human approval             │
   └────────────────────────────────────────┘
   ↓
4. DEVELOPER REVIEWS
   Fix Viewer page shows:
   - Original vs Fixed code
   - Test results (passed: ✅ / failed: ❌)
   - Confidence: HIGH/MEDIUM/LOW
   - Side effects analysis
   ↓
5. DEVELOPER APPROVES
   - Click "✅ Approve & Merge"
   - Git manager creates branch: bugfix/<ticket-id>
   - Commits fix
   - Pushes to repository
   - Status: APPROVED
   ↓
   OR REJECTS
   - Click "❌ Reject"
   - Status: REJECTED
   - Developers can manually fix or resubmit
```

---

## 🚀 How to Run the Project

### **1. Setup**
```bash
# Install dependencies
pip install -r requirements.txt

# Create .env file with API keys
cp .env.example .env
# Edit .env and add: GOOGLE_API_KEY=your_key_here
```

### **2. Index Your Codebase**
```bash
# Via UI (Settings page) OR command line:
python -m core.retrieval.indexer

# This creates:
# - data/faiss_index/index.faiss (vectors)
# - data/faiss_index/metadata.json (file info)
# - data/faiss_index/info.json (index stats)
```

### **3. Start the Application**
```bash
streamlit run app.py

# Launches dashboard at http://localhost:8501
# Webhook server starts on port 5001
```

### **4. Create & Submit Tickets**
- Go to Dashboard
- Click "Create Mock Ticket"
- Fill in bug details
- Click "🚀 Submit Ticket"
- Watch pipeline progress in real-time

### **5. Review & Approve**
- Go to Fix Viewer
- Review the AI-generated fix
- Check test results
- Click Approve or Reject

---

## 📊 Key Features Explained

### **Feature 1: Semantic Code Search (FAISS)**
- **What**: Intelligent code retrieval based on meaning, not keywords
- **Why**: Finds relevant code even if variable names differ
- **How**: Converts text to vectors, finds similar vectors mathematically

### **Feature 2: AI Code Generation (Gemini)**
- **What**: Uses AI to generate production-quality code fixes
- **Why**: Faster than manual coding, considers context
- **How**: Sends bug + code context to Gemini, gets structured fix response

### **Feature 3: Automated Testing**
- **What**: Generates and runs tests in isolated environment
- **Why**: Validates fix before deployment
- **How**: Creates temp repo, applies fix, runs pytest

### **Feature 4: Review Documents**
- **What**: Beautiful HTML reports for code review
- **Why**: Makes review process clear and documented
- **How**: Jinja2 templates render ticket + fix + tests + results

### **Feature 5: Ticket Persistence**
- **What**: Tickets saved as JSON files
- **Why**: Survives app restart, audit trail
- **How**: Each ticket = JSON file in data/tickets/

### **Feature 6: Real-time Status Updates**
- **What**: Live dashboard showing pipeline progress
- **Why**: Users know what's happening
- **How**: Streamlit re-runs with updated ticket state

---

## 🔐 Configuration (config.yaml)

```yaml
# Target repository to fix
target_repo_path: "sample_target"

# Code search settings
retrieval:
  embedding_model: "all-MiniLM-L6-v2"
  top_k: 8                    # Retrieve 8 code chunks
  chunk_size: 1500            # Split code into 1500 char chunks
  chunk_overlap: 200          # Maintain context with 200 char overlap

# AI generation settings
generation:
  model: "gemini-2.5-flash"   # Google's fast model
  temperature: 0.2            # Low = consistent outputs
  max_output_tokens: 8192     # Max response length

# Testing settings
testing:
  timeout_seconds: 60         # Kill tests after 60 seconds

# Webhook server
webhook:
  host: "0.0.0.0"
  port: 5001
```

---

## 💾 Data Storage

```
data/
├── tickets/                    # One JSON per ticket
├── faiss_index/
│   ├── index.faiss            # FAISS vector index
│   ├── metadata.json          # Chunk metadata
│   └── info.json              # Index statistics
├── review_docs/               # Generated HTML review docs
├── temp_tests/                # Temporary repo copies during testing
└── bugsage.log                # Application logs
```

---

## 🎓 Learning Points for Your Teachers

### **1. Software Architecture**
- ✅ Modular design (separation of concerns)
- ✅ Pipeline pattern for sequential processing
- ✅ Thread-safe concurrent operations

### **2. AI Integration**
- ✅ API integration with Google Gemini
- ✅ Vector embeddings for semantic search
- ✅ FAISS for efficient similarity search

### **3. Web Technologies**
- ✅ Streamlit for rapid UI development
- ✅ Flask for webhook servers
- ✅ REST API concepts

### **4. Software Engineering Practices**
- ✅ State management and persistence
- ✅ Error handling and logging
- ✅ Testing and validation
- ✅ Configuration management

### **5. DevOps & Automation**
- ✅ Git integration
- ✅ Automated testing (pytest)
- ✅ Temporary environment isolation

---

## 🎯 Use Cases

1. **Open Source Maintenance**: Auto-fix bugs in large codebases
2. **Code Review Automation**: Speed up review process
3. **Learning Tool**: Students learn from AI-generated fixes
4. **Bug Triage**: Automatically suggest fixes for bug backlog
5. **Testing Validation**: Ensure fixes pass tests before merge

---

## 📋 Summary

**BugSage AI** is a complete end-to-end system that demonstrates:
- ✅ AI/ML integration (Gemini + FAISS)
- ✅ Full-stack development (frontend + backend)
- ✅ Automation (testing, deployment)
- ✅ Real-world software engineering practices

The system is production-ready, well-documented, and showcases modern AI-powered software development.
