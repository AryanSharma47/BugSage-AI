"""
BugSage AI — Main Streamlit Entry Point
Starts the Flask webhook server in background and launches the dashboard.
"""
import os
import sys
import logging
from pathlib import Path

# ── Setup paths ───────────────────────────────────────────────────────────────
ROOT = Path(__file__).parent
sys.path.insert(0, str(ROOT))
os.chdir(ROOT)

# Ensure data dirs exist
for d in ["data/tickets", "data/faiss_index", "data/review_docs", "data/temp_tests"]:
    Path(d).mkdir(parents=True, exist_ok=True)

# ── Load env ──────────────────────────────────────────────────────────────────
from dotenv import load_dotenv
load_dotenv()

# ── Logging ───────────────────────────────────────────────────────────────────
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(name)s] %(levelname)s: %(message)s",
    handlers=[
        logging.FileHandler("data/bugsage.log"),
        logging.StreamHandler(),
    ]
)

import streamlit as st

st.set_page_config(
    page_title="BugSage AI",
    page_icon="🐛",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ── Custom CSS ────────────────────────────────────────────────────────────────
st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700&family=JetBrains+Mono:wght@400;500&display=swap');

html, body, [class*="css"] {
    font-family: 'Inter', -apple-system, sans-serif !important;
}

/* Dark background */
.main .block-container { padding-top: 1.5rem; padding-bottom: 2rem; }
.stApp { background: #0d1117; }

/* Sidebar */
section[data-testid="stSidebar"] {
    background: #161b22 !important;
    border-right: 1px solid #30363d;
}
section[data-testid="stSidebar"] .stMarkdown { color: #e6edf3; }

/* Cards */
.bug-card {
    background: #161b22;
    border: 1px solid #30363d;
    border-radius: 10px;
    padding: 1rem 1.25rem;
    margin-bottom: 0.75rem;
    cursor: pointer;
    transition: all 0.2s ease;
}
.bug-card:hover { border-color: #58a6ff; transform: translateX(2px); }
.bug-card.selected { border-color: #58a6ff; background: #1c2333; }

/* Status badges */
.status-badge {
    display: inline-block;
    padding: 0.2rem 0.6rem;
    border-radius: 20px;
    font-size: 0.72rem;
    font-weight: 600;
    letter-spacing: 0.03em;
    text-transform: uppercase;
}
.status-QUEUED      { background: #21262d; color: #8b949e; }
.status-RETRIEVING  { background: #0e2a4a; color: #58a6ff; }
.status-GENERATING  { background: #1e1535; color: #bc8cff; }
.status-TESTING     { background: #2d1f0a; color: #ffa657; }
.status-REVIEW_READY{ background: #0e2a1f; color: #3fb950; }
.status-APPROVED    { background: #0e2a1f; color: #3fb950; }
.status-REJECTED    { background: #3d1a1a; color: #f85149; }
.status-FAILED      { background: #3d1a1a; color: #f85149; }

/* Priority badges */
.priority-Critical { background: #3d1a1a; color: #f85149; }
.priority-High     { background: #2d1f0a; color: #ffa657; }
.priority-Medium   { background: #2a2510; color: #d29922; }
.priority-Low      { background: #0e2a1f; color: #3fb950; }

/* Metric improved */
div[data-testid="stMetric"] {
    background: #161b22;
    border: 1px solid #30363d;
    border-radius: 8px;
    padding: 0.75rem 1rem;
}

/* Buttons */
.stButton > button {
    border-radius: 6px;
    font-weight: 600;
    transition: all 0.15s ease;
}

/* Progress bar */
.stProgress > div > div { background: linear-gradient(90deg, #238636, #3fb950) !important; }

/* Code blocks */
code { font-family: 'JetBrains Mono', monospace !important; }

/* Headers */
h1, h2, h3 { color: #e6edf3 !important; }

/* Tabs */
.stTabs [data-baseweb="tab-list"] { background: #161b22; border-radius: 8px; padding: 4px; }
.stTabs [data-baseweb="tab"] { color: #8b949e !important; }
.stTabs [aria-selected="true"] { background: #21262d !important; color: #e6edf3 !important; border-radius: 6px; }

/* Divider */
hr { border-color: #30363d !important; }

/* Expander */
.streamlit-expanderHeader { color: #8b949e !important; }
</style>
""", unsafe_allow_html=True)

# ── Start webhook server (once) ───────────────────────────────────────────────
if "webhook_started" not in st.session_state:
    st.session_state.webhook_started = False

if not st.session_state.webhook_started:
    try:
        import yaml
        with open("config.yaml") as f:
            cfg = yaml.safe_load(f)

        from core.ticket_manager import get_manager
        from core.pipeline import submit_ticket
        from core.jira.webhook_server import run_webhook_server

        manager = get_manager()

        def _on_ticket(ticket_data):
            submit_ticket(ticket_data, manager)

        wh_cfg = cfg.get("webhook", {})
        run_webhook_server(
            on_ticket=_on_ticket,
            host=wh_cfg.get("host", "0.0.0.0"),
            port=wh_cfg.get("port", 5001),
        )
        st.session_state.webhook_started = True
    except Exception as e:
        logging.warning(f"Webhook server not started: {e}")

# ── Redirect to dashboard ─────────────────────────────────────────────────────
st.markdown("""
<div style="text-align:center; padding: 4rem 2rem;">
  <div style="font-size:4rem;">🐛</div>
  <h1 style="font-size:2.5rem; font-weight:700; margin:1rem 0 0.5rem;">BugSage AI</h1>
  <p style="color:#8b949e; font-size:1.1rem;">AI-Powered Automated Bug-Fix Assistant</p>
  <p style="color:#58a6ff; margin-top:1rem;">👈 Navigate using the sidebar</p>
</div>
""", unsafe_allow_html=True)

col1, col2, col3 = st.columns(3)
with col1:
    st.markdown("""
    <div style="background:#161b22;border:1px solid #30363d;border-radius:10px;padding:1.25rem;text-align:center;">
        <div style="font-size:2rem;">🔍</div>
        <div style="font-weight:600;margin:0.5rem 0;color:#e6edf3;">Semantic Search</div>
        <div style="color:#8b949e;font-size:0.85rem;">FAISS vector search finds the exact code causing the bug</div>
    </div>""", unsafe_allow_html=True)
with col2:
    st.markdown("""
    <div style="background:#161b22;border:1px solid #30363d;border-radius:10px;padding:1.25rem;text-align:center;">
        <div style="font-size:2rem;">🤖</div>
        <div style="font-weight:600;margin:0.5rem 0;color:#e6edf3;">AI Fix Generation</div>
        <div style="color:#8b949e;font-size:0.85rem;">Gemini 1.5 Pro generates the fix + test cases automatically</div>
    </div>""", unsafe_allow_html=True)
with col3:
    st.markdown("""
    <div style="background:#161b22;border:1px solid #30363d;border-radius:10px;padding:1.25rem;text-align:center;">
        <div style="font-size:2rem;">✅</div>
        <div style="font-weight:600;margin:0.5rem 0;color:#e6edf3;">Human Approval</div>
        <div style="color:#8b949e;font-size:0.85rem;">Review the change doc, approve or reject before any code is pushed</div>
    </div>""", unsafe_allow_html=True)
