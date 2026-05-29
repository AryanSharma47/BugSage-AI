"""
BugSage AI — Settings Page
Configure repo path, API keys, trigger re-indexing, and view system stats.
"""
import sys
import os
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))
os.chdir(Path(__file__).parent.parent)

import streamlit as st
import yaml
from dotenv import load_dotenv
load_dotenv()

st.set_page_config(page_title="Settings — BugSage AI", page_icon="⚙️", layout="wide")

st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700&family=JetBrains+Mono:wght@400;500&display=swap');
html, body, [class*="css"] { font-family: 'Inter', sans-serif !important; }
.stApp { background: #0d1117; }
section[data-testid="stSidebar"] { background: #161b22 !important; border-right: 1px solid #30363d; }
div[data-testid="stMetric"] { background: #161b22; border: 1px solid #30363d; border-radius: 8px; padding: 0.75rem 1rem; }
.stButton > button { border-radius: 6px; font-weight: 600; }
h1, h2, h3 { color: #e6edf3 !important; }
hr { border-color: #30363d !important; }
</style>""", unsafe_allow_html=True)

# ── Load Config ───────────────────────────────────────────────────────────────
with open("config.yaml") as f:
    cfg = yaml.safe_load(f)

# ── Page Header ───────────────────────────────────────────────────────────────
st.markdown("""
<div style="display:flex;align-items:center;gap:1rem;margin-bottom:1.5rem;">
  <span style="font-size:2rem;">⚙️</span>
  <div>
    <h1 style="margin:0;font-size:1.8rem;font-weight:700;">Settings</h1>
    <p style="color:#8b949e;margin:0;font-size:0.9rem;">Configure BugSage AI — repo path, API keys, indexing</p>
  </div>
</div>""", unsafe_allow_html=True)

tab1, tab2, tab3, tab4 = st.tabs(["🗂️ Repository", "🔑 API Keys", "📊 Index Stats", "ℹ️ System Info"])

# ── Tab 1: Repository ─────────────────────────────────────────────────────────
with tab1:
    st.markdown("### 🗂️ Target Repository")
    st.markdown("""
    <div style="background:#1a1f2e;border-left:4px solid #58a6ff;padding:0.75rem 1rem;
                border-radius:0 6px 6px 0;color:#c9d1d9;font-size:0.85rem;margin-bottom:1rem;">
    BugSage will index this repo and search it when analyzing bug tickets.
    Use <code>sample_target</code> for the built-in demo project.
    </div>""", unsafe_allow_html=True)

    current_path = cfg.get("target_repo_path", "sample_target")
    new_path = st.text_input(
        "Repository Path",
        value=current_path,
        placeholder="sample_target or /path/to/your/repo",
        key="repo_path_input",
    )

    top_k = st.slider("Top-K Code Chunks (retrieved per query)", 3, 20,
                       cfg["retrieval"].get("top_k", 8), key="top_k_slider")
    chunk_size = st.slider("Chunk Size (characters)", 500, 3000,
                            cfg["retrieval"].get("chunk_size", 1500), key="chunk_size_slider")

    if st.button("💾 Save Repo Config", key="save_repo_btn"):
        cfg["target_repo_path"] = new_path
        cfg["retrieval"]["top_k"] = top_k
        cfg["retrieval"]["chunk_size"] = chunk_size
        with open("config.yaml", "w") as f:
            yaml.dump(cfg, f, default_flow_style=False)
        st.success("✅ Configuration saved to config.yaml")

    st.markdown("---")
    st.markdown("### 🔍 Index Repository")
    st.markdown(f"Currently indexing: **`{cfg.get('target_repo_path', 'sample_target')}`**")

    # Check if index exists
    from core.retrieval.indexer import CodeIndexer
    indexer = CodeIndexer(
        index_dir=cfg.get("faiss_index_dir", "data/faiss_index"),
        model_name=cfg["retrieval"].get("embedding_model", "all-MiniLM-L6-v2"),
    )
    index_exists = indexer.is_built()
    info = indexer.get_info()

    if index_exists and info:
        st.success(f"✅ Index exists — **{info.get('num_chunks', '?')} chunks** indexed from `{info.get('repo_path', '?')}`")
    else:
        st.warning("⚠️ No FAISS index built yet. Click the button below to index the repo.")

    if st.button("🚀 Build / Rebuild FAISS Index", type="primary", key="index_btn"):
        repo_to_index = cfg.get("target_repo_path", "sample_target")
        if not Path(repo_to_index).exists():
            st.error(f"❌ Path does not exist: `{repo_to_index}`")
        else:
            progress_bar = st.progress(0, text="Initializing...")
            status_text = st.empty()
            log_area = st.empty()
            log_lines = []

            def update_progress(cur, total, msg):
                pct = min(cur / max(total, 1), 1.0)
                progress_bar.progress(pct, text=msg)
                status_text.markdown(f"`{msg}`")
                log_lines.append(msg)
                log_area.code("\n".join(log_lines[-10:]))

            try:
                # Reset singleton so it reloads
                import core.retrieval.indexer as idx_module
                idx_module._indexer = None

                fresh_indexer = CodeIndexer(
                    index_dir=cfg.get("faiss_index_dir", "data/faiss_index"),
                    model_name=cfg["retrieval"].get("embedding_model", "all-MiniLM-L6-v2"),
                )
                result_info = fresh_indexer.index_repo(
                    repo_path=repo_to_index,
                    extensions=cfg["retrieval"].get("extensions"),
                    chunk_size=chunk_size,
                    overlap=cfg["retrieval"].get("chunk_overlap", 200),
                    progress_callback=update_progress,
                )
                progress_bar.progress(1.0, text="✅ Done!")
                st.success(f"✅ Successfully indexed **{result_info['num_chunks']} chunks** "
                           f"(dim={result_info['dimension']}) from `{repo_to_index}`")
                st.balloons()
            except Exception as e:
                st.error(f"❌ Indexing failed: {e}")

# ── Tab 2: API Keys ───────────────────────────────────────────────────────────
with tab2:
    st.markdown("### 🔑 API Keys")
    st.markdown("""
    <div style="background:#2d1f0a;border-left:4px solid #ffa657;padding:0.75rem 1rem;
                border-radius:0 6px 6px 0;color:#c9d1d9;font-size:0.85rem;margin-bottom:1rem;">
    API keys are stored in your <code>.env</code> file and never committed to Git.
    Restart the app after saving changes.
    </div>""", unsafe_allow_html=True)

    google_key = st.text_input(
        "Google Gemini API Key (GOOGLE_API_KEY)",
        value=os.getenv("GOOGLE_API_KEY", ""),
        type="password",
        key="google_key_input",
        help="Get yours at https://aistudio.google.com/app/apikey",
    )
    jira_url = st.text_input("Jira Base URL", value=os.getenv("JIRA_BASE_URL", ""),
                              placeholder="https://yourcompany.atlassian.net", key="jira_url")
    jira_email = st.text_input("Jira Email", value=os.getenv("JIRA_EMAIL", ""), key="jira_email")
    jira_token = st.text_input("Jira API Token", value=os.getenv("JIRA_API_TOKEN", ""),
                                type="password", key="jira_token")
    jira_project = st.text_input("Jira Project Key", value=os.getenv("JIRA_PROJECT_KEY", "BUG"),
                                  key="jira_project")
    webhook_secret = st.text_input("Webhook Secret", value=os.getenv("WEBHOOK_SECRET", ""),
                                    type="password", key="webhook_secret")

    if st.button("💾 Save to .env", type="primary", key="save_env_btn"):
        env_content = f"""# BugSage AI — Environment Variables (auto-generated)
GOOGLE_API_KEY={google_key}
JIRA_BASE_URL={jira_url}
JIRA_EMAIL={jira_email}
JIRA_API_TOKEN={jira_token}
JIRA_PROJECT_KEY={jira_project}
WEBHOOK_SECRET={webhook_secret}
"""
        with open(".env", "w") as f:
            f.write(env_content)
        st.success("✅ Saved to .env — please restart the app to apply changes")

    st.markdown("---")
    st.markdown("### 🧪 Test Connections")
    col_a, col_b = st.columns(2)
    with col_a:
        if st.button("Test Gemini Connection", key="test_gemini"):
            if not google_key:
                st.error("GOOGLE_API_KEY not set")
            else:
                try:
                    import google.generativeai as genai
                    genai.configure(api_key=google_key)
                    model = genai.GenerativeModel("gemini-1.5-pro")
                    resp = model.generate_content("Reply with exactly: OK")
                    st.success(f"✅ Gemini connected! Response: `{resp.text.strip()}`")
                except Exception as e:
                    st.error(f"❌ Gemini error: {e}")
    with col_b:
        if st.button("Test Jira Connection", key="test_jira"):
            if not jira_url:
                st.warning("Jira URL not configured — using mock mode")
            else:
                from core.jira.jira_client import JiraClient
                client = JiraClient()
                if client.is_configured():
                    st.info("Jira client configured — try fetching a specific ticket from Dashboard")
                else:
                    st.warning("Jira credentials incomplete")

# ── Tab 3: Index Stats ────────────────────────────────────────────────────────
with tab3:
    st.markdown("### 📊 FAISS Index Statistics")

    info = indexer.get_info()
    index_path = Path(cfg.get("faiss_index_dir", "data/faiss_index"))

    if info:
        mc1, mc2, mc3 = st.columns(3)
        mc1.metric("Chunks Indexed", info.get("num_chunks", "—"))
        mc2.metric("Vector Dimension", info.get("dimension", "—"))
        mc3.metric("Embedding Model", info.get("model", "—"))

        st.markdown(f"""
        <div style="background:#161b22;border:1px solid #30363d;border-radius:8px;padding:1rem;margin-top:1rem;">
          <div style="color:#8b949e;font-size:0.8rem;text-transform:uppercase;margin-bottom:0.5rem;">Repo Path</div>
          <code style="color:#ffa657;">{info.get('repo_path','—')}</code>
        </div>""", unsafe_allow_html=True)

        # Index file sizes
        st.markdown("**Index Files:**")
        for fname in ["index.faiss", "metadata.json", "info.json"]:
            fpath = index_path / fname
            if fpath.exists():
                size_kb = fpath.stat().st_size / 1024
                st.markdown(f"- `{fname}` — **{size_kb:.1f} KB**")
    else:
        st.info("No index built yet. Go to the Repository tab to index your repo.")

    st.markdown("---")
    st.markdown("### 🗑️ Clear All Data")
    st.warning("This will delete all tickets, index, review docs, and temp data.")
    if st.button("🗑️ Clear Index Only", key="clear_index_btn"):
        import shutil
        if index_path.exists():
            shutil.rmtree(index_path)
            index_path.mkdir(parents=True)
            st.success("✅ FAISS index cleared.")
    if st.button("🗑️ Clear All Tickets", key="clear_tickets_btn"):
        import shutil
        tickets_path = Path(cfg.get("tickets_dir", "data/tickets"))
        if tickets_path.exists():
            shutil.rmtree(tickets_path)
            tickets_path.mkdir(parents=True)
        st.success("✅ All tickets cleared. Reload the Dashboard.")

# ── Tab 4: System Info ────────────────────────────────────────────────────────
with tab4:
    st.markdown("### ℹ️ System Information")

    import platform

    checks = {
        "Python Version": platform.python_version(),
        "OS": f"{platform.system()} {platform.release()}",
        "Working Directory": str(Path.cwd()),
    }

    # Check package availability
    packages = {
        "streamlit": "streamlit",
        "faiss-cpu": "faiss",
        "sentence-transformers": "sentence_transformers",
        "google-generativeai": "google.generativeai",
        "flask": "flask",
        "gitpython": "git",
        "jinja2": "jinja2",
        "pytest": "pytest",
    }

    for k, v in checks.items():
        st.markdown(f"**{k}:** `{v}`")

    st.markdown("---")
    st.markdown("**Package Status:**")
    pkg_cols = st.columns(2)
    for i, (name, mod) in enumerate(packages.items()):
        try:
            __import__(mod.split(".")[0])
            pkg_cols[i % 2].markdown(f"✅ `{name}`")
        except ImportError:
            pkg_cols[i % 2].markdown(f"❌ `{name}` — **not installed**")

    st.markdown("---")
    st.markdown("**Webhook Server:**")
    wh_cfg = cfg.get("webhook", {})
    wh_port = wh_cfg.get("port", 5001)
    st.markdown(f"Running at: `http://localhost:{wh_port}/webhook/jira`")
    st.markdown(f"Health check: `http://localhost:{wh_port}/health`")

    st.markdown("---")
    st.markdown("**Log File:**")
    log_path = Path("data/bugsage.log")
    if log_path.exists():
        lines = log_path.read_text(encoding="utf-8").splitlines()[-50:]
        st.code("\n".join(lines), language="text")
    else:
        st.info("No log file found.")
