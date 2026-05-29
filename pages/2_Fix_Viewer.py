"""
BugSage AI — Fix Viewer Page
Displays the full review document, diff view, test results, and Approve / Reject actions.
"""
import sys
import os
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))
os.chdir(Path(__file__).parent.parent)

import streamlit as st
from dotenv import load_dotenv
load_dotenv()

st.set_page_config(page_title="Fix Viewer — BugSage AI", page_icon="🔧", layout="wide")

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
.stTabs [data-baseweb="tab-list"] { background: #161b22; border-radius: 8px; padding: 4px; gap: 4px; }
.stTabs [data-baseweb="tab"] { color: #8b949e !important; border-radius: 6px; }
.stTabs [aria-selected="true"] { background: #21262d !important; color: #e6edf3 !important; }
</style>""", unsafe_allow_html=True)

from core.ticket_manager import get_manager, STAGE_LABELS
from core.pipeline import submit_ticket

manager = get_manager()

# ── Page Header ───────────────────────────────────────────────────────────────
st.markdown("""
<div style="display:flex;align-items:center;gap:1rem;margin-bottom:1.5rem;">
  <span style="font-size:2rem;">🔧</span>
  <div>
    <h1 style="margin:0;font-size:1.8rem;font-weight:700;">Fix Viewer</h1>
    <p style="color:#8b949e;margin:0;font-size:0.9rem;">Review the AI-generated fix before approving</p>
  </div>
</div>""", unsafe_allow_html=True)

# ── Ticket selector ───────────────────────────────────────────────────────────
tickets = manager.all()
ready_tickets = [t for t in tickets if t.status in ("REVIEW_READY", "APPROVED", "REJECTED")]

if not ready_tickets:
    st.markdown("""
    <div style="text-align:center;padding:3rem;background:#161b22;border:1px dashed #30363d;border-radius:10px;">
      <div style="font-size:3rem;">📭</div>
      <div style="font-size:1.1rem;color:#e6edf3;margin-top:0.75rem;">No fixes ready for review</div>
      <div style="color:#8b949e;font-size:0.9rem;margin-top:0.5rem;">
        Submit a ticket from the Dashboard and wait for the pipeline to complete
      </div>
    </div>""", unsafe_allow_html=True)
    st.stop()

# Select ticket
default_id = st.session_state.get("review_ticket_id", ready_tickets[0].id)
default_idx = next((i for i, t in enumerate(ready_tickets) if t.id == default_id), 0)

ticket_options = {
    f"{t.jira_key or t.id[:8]} — {t.summary[:60]}": t.id
    for t in ready_tickets
}
selected_label = st.selectbox(
    "Select a ticket to review",
    list(ticket_options.keys()),
    index=default_idx,
    key="viewer_ticket_select",
)
ticket_id = ticket_options[selected_label]
ticket = manager.get(ticket_id)

if not ticket:
    st.error("Ticket not found.")
    st.stop()

fix = ticket.generated_fix or {}
test_results = ticket.test_results or {}
icon, label, color = STAGE_LABELS.get(ticket.status, ("❓", ticket.status, "#8b949e"))
priority_colors = {"Critical": "#f85149", "High": "#ffa657", "Medium": "#d29922", "Low": "#3fb950"}
p_color = priority_colors.get(ticket.priority, "#8b949e")

# ── Ticket Header ─────────────────────────────────────────────────────────────
st.markdown(f"""
<div style="background:#161b22;border:1px solid #30363d;border-radius:10px;padding:1.25rem;margin-bottom:1rem;">
  <div style="display:flex;justify-content:space-between;align-items:flex-start;flex-wrap:wrap;gap:0.5rem;">
    <div style="flex:1;">
      <div style="font-size:0.8rem;color:#8b949e;margin-bottom:0.3rem;">
        {ticket.jira_key or 'MOCK'} · Priority:
        <span style="color:{p_color};font-weight:600;">{ticket.priority}</span>
        · Confidence: <span style="color:#58a6ff;font-weight:600;">{fix.get('confidence','—')}</span>
      </div>
      <div style="font-size:1.3rem;font-weight:700;color:#e6edf3;">{ticket.summary}</div>
    </div>
    <span style="font-size:0.8rem;font-weight:700;color:{color};background:#21262d;
                 padding:0.3rem 0.8rem;border-radius:20px;white-space:nowrap;">
      {icon} {label}
    </span>
  </div>
</div>""", unsafe_allow_html=True)

# ── Approve / Reject Actions ──────────────────────────────────────────────────
if ticket.status == "REVIEW_READY":
    acol1, acol2, acol3 = st.columns([2, 2, 3])
    with acol1:
        if st.button("✅ Approve Fix", type="primary", use_container_width=True, key="approve_btn"):
            import yaml
            with open("config.yaml") as f:
                cfg = yaml.safe_load(f)

            # Apply via Git if repo is a git repo
            from core.git_ops.git_manager import GitManager
            repo_path = cfg.get("target_repo_path", "sample_target")
            git_mgr = GitManager(repo_path)
            git_result = {"success": False, "error": "Not a git repo"}
            if git_mgr.is_git_repo():
                git_result = git_mgr.apply_fix(
                    ticket_id=ticket.id,
                    fix=fix,
                    temp_dir=test_results.get("temp_dir", ""),
                )

            manager.update_status(
                ticket.id, "APPROVED", progress=100,
                log_msg=f"✅ Approved by developer. Git: {git_result}",
            )
            st.success("✅ Fix approved! Branch created (if git repo configured).")
            st.balloons()
            st.rerun()

    with acol2:
        if st.button("❌ Reject Fix", use_container_width=True, key="reject_btn_2"):
            manager.update_status(ticket.id, "REJECTED", progress=100,
                                  log_msg="❌ Rejected by developer.")
            st.warning("Fix rejected.")
            st.rerun()

    with acol3:
        st.markdown("""
        <div style="background:#1a1f2e;border:1px solid #30363d;border-radius:8px;
                    padding:0.5rem 1rem;font-size:0.8rem;color:#8b949e;">
          ⚠️ Approving will apply changes to a new Git branch (not main)
        </div>""", unsafe_allow_html=True)

elif ticket.status == "APPROVED":
    st.success("✅ **This fix has been approved.** The changes were applied to a Git branch.")
elif ticket.status == "REJECTED":
    st.warning("❌ **This fix was rejected.** No code changes were applied.")

st.markdown("---")

# ── Main Review Tabs ──────────────────────────────────────────────────────────
tab1, tab2, tab3, tab4, tab5 = st.tabs([
    "🔍 Root Cause", "🔧 Code Diff", "🧪 Test Results", "🧬 Test Code", "📋 Full HTML Report"
])

# ── Tab 1: Root Cause ─────────────────────────────────────────────────────────
with tab1:
    st.markdown("### 📝 Bug Description")
    st.markdown(f"""
    <div style="background:#161b22;border:1px solid #30363d;border-radius:8px;padding:1rem;
                white-space:pre-wrap;color:#c9d1d9;font-size:0.9rem;max-height:200px;overflow-y:auto;">
    {ticket.description}
    </div>""", unsafe_allow_html=True)

    st.markdown("### 🔍 Root Cause")
    st.markdown(f"""
    <div style="background:#1a1f2e;border-left:4px solid #58a6ff;padding:1rem 1.25rem;
                border-radius:0 8px 8px 0;color:#e6edf3;font-size:0.95rem;margin:0.5rem 0;">
    {fix.get('root_cause', 'Not available')}
    </div>""", unsafe_allow_html=True)

    if fix.get("fix_summary"):
        st.markdown("### 💡 Fix Summary")
        st.markdown(f"""
        <div style="background:#161b22;border:1px solid #30363d;border-radius:8px;
                    padding:1rem;color:#c9d1d9;font-size:0.9rem;">
        {fix.get('fix_summary')}
        </div>""", unsafe_allow_html=True)

    if fix.get("side_effects"):
        st.markdown("### ⚠️ Potential Side Effects")
        st.warning(fix.get("side_effects"))

    # Retrieved chunks
    if ticket.retrieved_chunks:
        with st.expander(f"📦 Retrieved Code Context ({len(ticket.retrieved_chunks)} snippets)"):
            for i, chunk in enumerate(ticket.retrieved_chunks, 1):
                st.markdown(f"**Snippet {i}** — `{chunk.get('filepath', 'unknown')}` "
                            f"(lines {chunk.get('start_line','?')}–{chunk.get('end_line','?')}) "
                            f"· Score: `{chunk.get('score', 0):.3f}`")
                st.code(chunk.get("text", "")[:800], language="python")

# ── Tab 2: Code Diff ──────────────────────────────────────────────────────────
with tab2:
    changes = fix.get("changes", [])
    if not changes:
        st.info("No code changes available.")
    else:
        st.markdown(f"**{len(changes)} change(s) proposed**")
        for i, change in enumerate(changes, 1):
            with st.expander(f"📄 Change {i}: `{change.get('filepath', 'unknown')}`", expanded=True):
                if change.get("explanation"):
                    st.markdown(f"""
                    <div style="background:#1a1f2e;border-left:3px solid #58a6ff;padding:0.6rem 0.9rem;
                                border-radius:0 6px 6px 0;color:#c9d1d9;font-size:0.87rem;margin-bottom:0.75rem;">
                    {change['explanation']}
                    </div>""", unsafe_allow_html=True)

                diff_col1, diff_col2 = st.columns(2)
                with diff_col1:
                    st.markdown("**🔴 Original (Buggy)**")
                    st.code(change.get("original_code", "(not available)"), language="python")
                with diff_col2:
                    st.markdown("**🟢 Fixed**")
                    st.code(change.get("fixed_code", "(not available)"), language="python")

# ── Tab 3: Test Results ───────────────────────────────────────────────────────
with tab3:
    if not test_results:
        st.info("Test results not available yet.")
    else:
        t_passed = test_results.get("passed", 0)
        t_failed = test_results.get("failed", 0)
        t_errors = test_results.get("errors", 0)
        t_success = test_results.get("success", False)

        mc1, mc2, mc3, mc4 = st.columns(4)
        mc1.metric("✅ Passed", t_passed)
        mc2.metric("❌ Failed", t_failed)
        mc3.metric("⚠️ Errors", t_errors)
        mc4.metric("Overall", "PASS ✅" if t_success else "FAIL ❌")

        if test_results.get("applied_changes"):
            st.markdown("**Files modified in temp dir:**")
            for f in test_results["applied_changes"]:
                st.markdown(f"- `{f}`")

        if test_results.get("stdout"):
            st.markdown("**pytest Output:**")
            st.code(test_results["stdout"], language="text")

        if test_results.get("stderr"):
            with st.expander("stderr"):
                st.code(test_results["stderr"], language="text")

# ── Tab 4: Generated Test Code ────────────────────────────────────────────────
with tab4:
    if ticket.generated_tests:
        st.markdown("**Generated by Gemini — ready to copy into your test suite**")
        st.code(ticket.generated_tests, language="python")
        if st.button("📋 Copy Test Code", key="copy_tests"):
            st.toast("Test code shown above — copy with Ctrl+C on the code block", icon="📋")
    else:
        st.info("No test code generated yet.")

# ── Tab 5: Full HTML Report ───────────────────────────────────────────────────
with tab5:
    if ticket.review_doc_path and Path(ticket.review_doc_path).exists():
        html_content = Path(ticket.review_doc_path).read_text(encoding="utf-8")
        st.components.v1.html(html_content, height=800, scrolling=True)
        st.download_button(
            label="⬇️ Download HTML Report",
            data=html_content.encode("utf-8"),
            file_name=f"bugsage_review_{ticket.id[:8]}.html",
            mime="text/html",
            key="download_report",
        )
    else:
        st.info("HTML review document not yet generated.")
