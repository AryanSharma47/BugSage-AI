# BugSage AI 🐛🔬

> AI-Powered Automated Bug-Fix Assistant with Smart Validation & Developer Review

[![Python](https://img.shields.io/badge/Python-3.10+-blue.svg)](https://python.org)
[![Streamlit](https://img.shields.io/badge/UI-Streamlit-red.svg)](https://streamlit.io)
[![FAISS](https://img.shields.io/badge/Vector--DB-FAISS-green.svg)](https://github.com/facebookresearch/faiss)
[![Gemini](https://img.shields.io/badge/AI-Gemini%201.5%20Pro-orange.svg)](https://ai.google.dev)

---

## ✨ What is BugSage AI?

BugSage AI automatically detects bug tickets (via Jira or its built-in mock panel), finds the relevant code in your repo using semantic search, generates an AI fix + test cases, runs them locally, and prepares a human-readable **Change Review Document** — all before developer approval.

## 🧩 Pipeline

```
Jira Ticket → Semantic Code Search (FAISS) → Gemini Fix → pytest → Review Doc → Approve/Reject → Git Push
```

## 🚀 Quick Start

### 1. Install dependencies
```bash
pip install -r requirements.txt
```

### 2. Configure API keys
```bash
cp .env.example .env
# Edit .env and add your GOOGLE_API_KEY
```

### 3. Index your codebase
```bash
# The settings page lets you do this via UI, OR run directly:
python -m core.retrieval.indexer
```

### 4. Launch BugSage AI
```bash
streamlit run app.py
```

Open http://localhost:8501 in your browser.

---

## 📂 Project Structure

```
BugSage-AI/
├── app.py                    # Streamlit entry point
├── config.yaml               # Configuration
├── .env                      # API keys (create from .env.example)
├── core/
│   ├── pipeline.py           # Main orchestrator
│   ├── ticket_manager.py     # Ticket state store
│   ├── jira/                 # Jira webhook + client + mock
│   ├── retrieval/            # FAISS code search
│   ├── generation/           # Gemini code fix + tests
│   ├── testing/              # pytest runner
│   ├── review/               # HTML review doc generator
│   └── git_ops/              # Git branch + push
├── ui/
│   └── pages/                # Streamlit pages
├── data/
│   ├── faiss_index/          # Persisted vector index
│   ├── tickets/              # Per-ticket JSON state
│   └── review_docs/          # Generated HTML docs
└── sample_target/            # Demo buggy Python project
```

## 🔧 Configuration

Edit `config.yaml` to set:
- `target_repo_path` — path to the repo BugSage should fix
- `retrieval.top_k` — how many code chunks to retrieve per query
- `generation.model` — Gemini model name

## 📋 Pages

| Page | Description |
|------|-------------|
| **Dashboard** | View all tickets, live pipeline status, create mock tickets |
| **Fix Viewer** | Review the AI-generated fix, test results, approve or reject |
| **Settings** | Configure repo path, trigger re-indexing, view stats |

## 🔐 Jira Integration

Set these in `.env`:
```
JIRA_BASE_URL=https://yourcompany.atlassian.net
JIRA_EMAIL=your@email.com
JIRA_API_TOKEN=your_token
```

Then point Jira webhook to: `http://your-server:5001/webhook/jira`

> **No Jira?** Use the built-in Mock Ticket panel on the Dashboard page.

## ⚠️ Important Notes

- Fixes are applied to a **temp directory first** — originals are never touched until you approve
- Git pushes go to branch `bugsage/fix-<ticket-id>`, **never** to `main`
- All operations are logged to `data/bugsage.log`
