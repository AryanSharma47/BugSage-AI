"""
BugSage AI — Dashboard Page
Shows all tickets with live status, pipeline progress, and mock ticket creation.
"""
import sys
import os
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))
os.chdir(Path(__file__).parent.parent)

import streamlit as st
from dotenv import load_dotenv
load_dotenv()

st.set_page_config(page_title="Dashboard — BugSage AI", page_icon="🐛", layout="wide")

from core.ticket_manager import get_manager, STAGE_LABELS
from core.pipeline import submit_ticket
from core.jira.mock_jira import create_mock_ticket, get_all_templates

# ── Shared CSS (injected on every page) ──────────────────────────────────────
st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700&family=JetBrains+Mono:wght@400;500&display=swap');
html, body, [class*="css"] { font-family: 'Inter', sans-serif !important; }
.stApp { background: #0d1117; }
section[data-testid="stSidebar"] { background: #161b22 !important; border-right: 1px solid #30363d; }
.stProgress > div > div { background: linear-gradient(90deg, #238636, #3fb950) !important; }
div[data-testid="stMetric"] { background: #161b22; border: 1px solid #30363d; border-radius: 8px; padding: 0.75rem 1rem; }
.stButton > button { border-radius: 6px; font-weight: 600; }
h1, h2, h3 { color: #e6edf3 !important; }
hr { border-color: #30363d !important; }
</style>""", unsafe_allow_html=True)

manager = get_manager()

# ── Page Header ───────────────────────────────────────────────────────────────
col_header, col_refresh = st.columns([3, 1])
with col_header:
    st.markdown("""
<div style="display:flex;align-items:center;gap:1rem;margin-bottom:1.5rem;">
  <span style="font-size:2rem;">🐛</span>
  <div>
    <h1 style="margin:0;font-size:1.8rem;font-weight:700;">BugSage AI Dashboard</h1>
    <p style="color:#8b949e;margin:0;font-size:0.9rem;">Live pipeline status for all bug tickets</p>
  </div>
</div>
""", unsafe_allow_html=True)

with col_refresh:
    st.markdown("<div style='height:0.6rem;'></div>", unsafe_allow_html=True)
    if st.button("🔄 Refresh", use_container_width=True):
        st.rerun()

# ── Summary Metrics ───────────────────────────────────────────────────────────
tickets = manager.all()

col1, col2, col3, col4, col5 = st.columns(5)
total = len(tickets)
active = sum(1 for t in tickets if t.status in ("RETRIEVING", "GENERATING", "TESTING"))
ready  = sum(1 for t in tickets if t.status == "REVIEW_READY")
approved = sum(1 for t in tickets if t.status == "APPROVED")
failed   = sum(1 for t in tickets if t.status in ("FAILED", "REJECTED"))

col1.metric("Total Tickets", total)
col2.metric("🔄 Active", active)
col3.metric("📋 Review Ready", ready)
col4.metric("✅ Approved", approved)
col5.metric("❌ Failed/Rejected", failed)

st.markdown("---")

# ── Main Layout ───────────────────────────────────────────────────────────────
left, right = st.columns([1, 1.8], gap="large")

# ── LEFT: Ticket List + Create ────────────────────────────────────────────────
with left:
    st.markdown("### 📋 Tickets")

    # Create Mock Ticket panel
    with st.expander("➕ Create Mock Ticket", expanded=(total == 0)):
        templates = get_all_templates()
        template_labels = ["🎲 Random"] + [f"{t['summary'][:55]}…" for t in templates]
        choice = st.selectbox("Choose a bug template", template_labels, key="template_choice")

        custom_summary = st.text_input("Or enter custom summary", key="custom_summary",
                                       placeholder="e.g. NullPointerException in login flow")
        custom_desc = st.text_area("Description (optional)", key="custom_desc", height=80,
                                   placeholder="Steps to reproduce, expected vs actual...")
        priority = st.selectbox("Priority", ["Low", "Medium", "High", "Critical"],
                                 index=1, key="priority_choice")

        if st.button("🚀 Submit Ticket to Pipeline", type="primary", use_container_width=True, key="submit_btn"):
            if custom_summary:
                ticket_data = create_mock_ticket(
                    custom_summary=custom_summary,
                    custom_description=custom_desc or "No description provided.",
                    priority=priority,
                )
            elif choice != "🎲 Random":
                idx = template_labels.index(choice) - 1
                tmpl = templates[idx]
                from core.jira.mock_jira import MOCK_BUGS
                bug = MOCK_BUGS[idx]
                ticket_data = create_mock_ticket(
                    custom_summary=bug["summary"],
                    custom_description=bug["description"],
                    priority=priority,
                )
            else:
                ticket_data = create_mock_ticket(priority=priority)

            tid = submit_ticket(ticket_data, manager)
            st.session_state["selected_ticket"] = tid
            st.success(f"✅ Ticket submitted! ID: `{tid[:8]}…`")
            time.sleep(0.5)
            st.rerun()

    st.markdown("")

    # Ticket list
    if not tickets:
        st.markdown("""
        <div style="text-align:center;padding:2rem;color:#8b949e;background:#161b22;border:1px dashed #30363d;border-radius:10px;">
            <div style="font-size:2rem;">📭</div>
            <div style="margin-top:0.5rem;">No tickets yet</div>
            <div style="font-size:0.8rem;margin-top:0.25rem;">Create a mock ticket above to get started</div>
        </div>""", unsafe_allow_html=True)
    else:
        selected_id = st.session_state.get("selected_ticket")
        for ticket in tickets:
            icon, label, color = STAGE_LABELS.get(ticket.status, ("❓", ticket.status, "#8b949e"))
            priority_colors = {"Critical": "#f85149", "High": "#ffa657", "Medium": "#d29922", "Low": "#3fb950"}
            p_color = priority_colors.get(ticket.priority, "#8b949e")
            is_selected = ticket.id == selected_id
            border = "#58a6ff" if is_selected else "#30363d"
            bg = "#1c2333" if is_selected else "#161b22"

            card_html = f"""
            <div style="background:{bg};border:1px solid {border};border-radius:10px;
                        padding:0.9rem 1.1rem;margin-bottom:0.6rem;cursor:pointer;
                        transition:all 0.2s ease;">
              <div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:0.4rem;">
                <span style="font-size:0.75rem;font-family:monospace;color:#8b949e;">
                  {ticket.jira_key or ticket.id[:8]}
                </span>
                <span style="font-size:0.7rem;font-weight:600;background:#21262d;
                             color:{color};padding:0.15rem 0.5rem;border-radius:20px;">
                  {icon} {label}
                </span>
              </div>
              <div style="font-weight:600;font-size:0.9rem;color:#e6edf3;
                          line-height:1.3;margin-bottom:0.4rem;">
                {ticket.summary[:70]}{'…' if len(ticket.summary) > 70 else ''}
              </div>
              <div style="display:flex;justify-content:space-between;align-items:center;">
                <span style="font-size:0.72rem;font-weight:600;color:{p_color};">
                  ● {ticket.priority}
                </span>
                <span style="font-size:0.7rem;color:#8b949e;">{ticket.progress}%</span>
              </div>
              {'<div style="margin-top:0.5rem;background:#21262d;border-radius:4px;height:4px;"><div style="background:linear-gradient(90deg,#238636,#3fb950);width:' + str(ticket.progress) + '%;height:4px;border-radius:4px;transition:width 0.4s;"></div></div>' if ticket.status not in ('APPROVED','REJECTED','FAILED') else ''}
            </div>"""
            st.markdown(card_html, unsafe_allow_html=True)

            if st.button(f"View →", key=f"sel_{ticket.id}", use_container_width=True):
                st.session_state["selected_ticket"] = ticket.id
                st.rerun()

# ── RIGHT: Ticket Detail ──────────────────────────────────────────────────────
with right:
    selected_id = st.session_state.get("selected_ticket")
    if not selected_id:
        st.markdown("""
        <div style="display:flex;flex-direction:column;align-items:center;justify-content:center;
                    height:400px;color:#8b949e;text-align:center;">
          <div style="font-size:3rem;">👈</div>
          <div style="font-size:1.1rem;margin-top:1rem;">Select a ticket to see details</div>
          <div style="font-size:0.85rem;margin-top:0.5rem;">Or create a new ticket from the left panel</div>
        </div>""", unsafe_allow_html=True)
    else:
        ticket = manager.get(selected_id)
        if not ticket:
            st.error("Ticket not found.")
        else:
            icon, label, color = STAGE_LABELS.get(ticket.status, ("❓", ticket.status, "#8b949e"))
            priority_colors = {"Critical": "#f85149", "High": "#ffa657", "Medium": "#d29922", "Low": "#3fb950"}
            p_color = priority_colors.get(ticket.priority, "#8b949e")

            # Header
            st.markdown(f"""
            <div style="background:#161b22;border:1px solid #30363d;border-radius:10px;padding:1.25rem;margin-bottom:1rem;">
              <div style="display:flex;justify-content:space-between;align-items:flex-start;flex-wrap:wrap;gap:0.5rem;">
                <div>
                  <div style="font-size:0.8rem;color:#8b949e;margin-bottom:0.3rem;">
                    {ticket.jira_key or 'MOCK'} · {ticket.source.upper()} · {ticket.created_at[:10]}
                  </div>
                  <div style="font-size:1.2rem;font-weight:700;color:#e6edf3;">{ticket.summary}</div>
                </div>
                <div style="display:flex;gap:0.5rem;align-items:center;flex-wrap:wrap;">
                  <span style="font-size:0.75rem;font-weight:600;color:{p_color};
                               background:#21262d;padding:0.2rem 0.6rem;border-radius:20px;">
                    {ticket.priority}
                  </span>
                  <span style="font-size:0.75rem;font-weight:700;color:{color};
                               background:#21262d;padding:0.2rem 0.6rem;border-radius:20px;">
                    {icon} {label}
                  </span>
                </div>
              </div>
            </div>""", unsafe_allow_html=True)

            # Progress bar
            if ticket.status not in ("APPROVED", "REJECTED", "FAILED"):
                st.progress(ticket.progress / 100, text=f"Pipeline: {ticket.progress}% — {label}")

            # Pipeline stage indicators
            stages_display = [
                ("🔍", "Retrieve", "RETRIEVING"),
                ("🤖", "Generate", "GENERATING"),
                ("🧪", "Test", "TESTING"),
                ("📋", "Review", "REVIEW_READY"),
            ]
            stage_order = ["QUEUED", "RETRIEVING", "GENERATING", "TESTING", "REVIEW_READY", "APPROVED", "REJECTED"]
            try:
                current_idx = stage_order.index(ticket.status)
            except ValueError:
                current_idx = -1

            cols = st.columns(4)
            for i, (s_icon, s_label, s_key) in enumerate(stages_display):
                try:
                    s_idx = stage_order.index(s_key)
                except ValueError:
                    s_idx = 99
                if ticket.status in ("APPROVED", "REJECTED"):
                    done = True
                else:
                    done = current_idx > s_idx
                active_stage = current_idx == s_idx
                if done:
                    bg, tc = "#0e2a1f", "#3fb950"
                elif active_stage:
                    bg, tc = "#1e1535", "#bc8cff"
                else:
                    bg, tc = "#21262d", "#8b949e"

                cols[i].markdown(f"""
                <div style="background:{bg};border-radius:8px;padding:0.7rem;text-align:center;">
                  <div style="font-size:1.3rem;">{'✅' if done else s_icon}</div>
                  <div style="font-size:0.75rem;font-weight:600;color:{tc};margin-top:0.2rem;">{s_label}</div>
                </div>""", unsafe_allow_html=True)

            st.markdown("---")

            # Tabs
            tab1, tab2, tab3 = st.tabs(["📄 Description", "📜 Activity Log", "📊 Results"])

            with tab1:
                st.markdown(f"""
                <div style="background:#161b22;border:1px solid #30363d;border-radius:8px;
                            padding:1rem;white-space:pre-wrap;color:#c9d1d9;font-size:0.9rem;
                            line-height:1.7;max-height:300px;overflow-y:auto;">
                {ticket.description}
                </div>""", unsafe_allow_html=True)

            with tab2:
                if ticket.log:
                    log_html = "<br>".join(
                        f'<span style="color:#3fb950;font-family:monospace;font-size:0.82rem;">{l}</span>'
                        for l in reversed(ticket.log)
                    )
                    st.markdown(f"""
                    <div style="background:#010409;border:1px solid #30363d;border-radius:8px;
                                padding:1rem;max-height:280px;overflow-y:auto;">
                    {log_html}
                    </div>""", unsafe_allow_html=True)
                else:
                    st.info("No activity yet.")

            with tab3:
                if ticket.status in ("REVIEW_READY", "APPROVED"):
                    fix = ticket.generated_fix or {}
                    tr = ticket.test_results or {}
                    rc1, rc2, rc3 = st.columns(3)
                    rc1.metric("Tests Passed", tr.get("passed", 0))
                    rc2.metric("Tests Failed", tr.get("failed", 0))
                    rc3.metric("Confidence", fix.get("confidence", "—"))

                    if fix.get("root_cause"):
                        st.markdown(f"""
                        <div style="background:#1a1f2e;border-left:4px solid #58a6ff;
                                    padding:0.75rem 1rem;border-radius:0 6px 6px 0;
                                    margin-top:0.75rem;">
                          <div style="font-size:0.75rem;color:#8b949e;margin-bottom:0.3rem;font-weight:600;">ROOT CAUSE</div>
                          <div style="color:#e6edf3;font-size:0.9rem;">{fix.get('root_cause','')}</div>
                        </div>""", unsafe_allow_html=True)
                elif ticket.error_message:
                    st.error(f"**Error:** {ticket.error_message}")
                else:
                    st.info("Results will appear once the pipeline completes.")

            # Action buttons
            st.markdown("---")
            if ticket.status == "REVIEW_READY":
                bcol1, bcol2, bcol3 = st.columns([2, 2, 1])
                with bcol1:
                    if st.button("📋 Open Full Review Document", type="primary",
                                 use_container_width=True, key="go_review"):
                        st.session_state["review_ticket_id"] = ticket.id
                        st.switch_page("pages/2_Fix_Viewer.py")
                with bcol2:
                    if st.button("❌ Reject", use_container_width=True, key="reject_btn"):
                        manager.update_status(ticket.id, "REJECTED", progress=100,
                                              log_msg="❌ Rejected by developer.")
                        st.rerun()
                with bcol3:
                    if st.button("🔄", key="refresh_btn", help="Refresh"):
                        st.rerun()
            elif ticket.status in ("APPROVED", "REJECTED", "FAILED"):
                if ticket.status == "APPROVED":
                    st.success("✅ This fix has been approved.")
                elif ticket.status == "REJECTED":
                    st.warning("❌ This fix was rejected.")
                else:
                    st.error(f"💥 Pipeline failed: {ticket.error_message}")
            else:
                # Still running
                col_a, col_b = st.columns([3, 1])
                with col_b:
                    if st.button("🔄 Refresh", key="refresh_running", use_container_width=True):
                        st.rerun()
                with col_a:
                    st.info(f"⏳ Pipeline in progress… ({label})")

# ── Auto-refresh for running tickets ─────────────────────────────────────────
has_active = any(t.status in ("QUEUED", "RETRIEVING", "GENERATING", "TESTING") for t in tickets)
if has_active:
    time.sleep(3)
    st.rerun()
