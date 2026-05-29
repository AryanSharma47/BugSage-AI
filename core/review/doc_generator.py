"""
Review Document Generator — creates rich HTML and Markdown review documents.
"""
import os
import json
import difflib
from datetime import datetime
from pathlib import Path
from typing import Dict, Optional

try:
    from jinja2 import Template
    JINJA_AVAILABLE = True
except ImportError:
    JINJA_AVAILABLE = False

HTML_TEMPLATE = """<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>BugSage Review — {{ ticket_id }}</title>
<style>
  :root {
    --bg: #0d1117; --surface: #161b22; --border: #30363d;
    --text: #e6edf3; --muted: #8b949e; --accent: #58a6ff;
    --green: #3fb950; --red: #f85149; --yellow: #d29922;
    --purple: #bc8cff; --orange: #ffa657;
  }
  * { box-sizing: border-box; margin: 0; padding: 0; }
  body { background: var(--bg); color: var(--text); font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif; line-height: 1.6; padding: 2rem; }
  .container { max-width: 1100px; margin: 0 auto; }
  .header { border-bottom: 1px solid var(--border); padding-bottom: 1.5rem; margin-bottom: 2rem; }
  .badge { display: inline-block; padding: 0.25rem 0.75rem; border-radius: 20px; font-size: 0.8rem; font-weight: 600; }
  .badge-critical { background: #3d1a1a; color: var(--red); }
  .badge-high { background: #2d1f0a; color: var(--orange); }
  .badge-medium { background: #2a2510; color: var(--yellow); }
  .badge-low { background: #0e2a1f; color: var(--green); }
  .badge-pass { background: #0e2a1f; color: var(--green); }
  .badge-fail { background: #3d1a1a; color: var(--red); }
  .badge-confidence-high { background: #0e2a1f; color: var(--green); }
  .badge-confidence-medium { background: #2a2510; color: var(--yellow); }
  .badge-confidence-low { background: #3d1a1a; color: var(--red); }
  h1 { font-size: 1.8rem; font-weight: 700; color: var(--text); margin-bottom: 0.5rem; }
  h2 { font-size: 1.2rem; font-weight: 600; color: var(--accent); margin-bottom: 1rem; display: flex; align-items: center; gap: 0.5rem; }
  h3 { font-size: 1rem; font-weight: 600; color: var(--text); margin-bottom: 0.5rem; }
  .meta { color: var(--muted); font-size: 0.85rem; margin-top: 0.5rem; }
  .card { background: var(--surface); border: 1px solid var(--border); border-radius: 8px; padding: 1.5rem; margin-bottom: 1.5rem; }
  .section { margin-bottom: 2rem; }
  pre { background: #010409; border: 1px solid var(--border); border-radius: 6px; padding: 1rem; overflow-x: auto; font-size: 0.85rem; line-height: 1.5; }
  code { font-family: 'JetBrains Mono', 'Fira Code', 'Consolas', monospace; }
  .diff-add { background: #0e2a1f; color: #3fb950; }
  .diff-del { background: #3d1a1a; color: #f85149; }
  .diff-ctx { color: var(--muted); }
  .diff-line { display: block; padding: 0 0.5rem; white-space: pre; }
  .change-block { margin-bottom: 1.5rem; }
  .filepath { font-family: monospace; background: #010409; padding: 0.2rem 0.5rem; border-radius: 4px; font-size: 0.85rem; color: var(--orange); }
  .test-result { display: flex; gap: 1rem; flex-wrap: wrap; margin: 1rem 0; }
  .stat-box { background: #010409; border: 1px solid var(--border); border-radius: 6px; padding: 0.75rem 1.25rem; text-align: center; }
  .stat-num { font-size: 2rem; font-weight: 700; }
  .stat-label { font-size: 0.75rem; color: var(--muted); text-transform: uppercase; }
  .root-cause { background: #1a1f2e; border-left: 4px solid var(--accent); padding: 1rem 1.25rem; border-radius: 0 6px 6px 0; }
  .side-effects { background: #1a1a0a; border-left: 4px solid var(--yellow); padding: 1rem 1.25rem; border-radius: 0 6px 6px 0; }
  .description-box { color: var(--muted); white-space: pre-wrap; font-size: 0.9rem; }
  .files-list { list-style: none; }
  .files-list li { padding: 0.4rem 0; border-bottom: 1px solid var(--border); font-family: monospace; font-size: 0.85rem; }
  .files-list li:last-child { border-bottom: none; }
  .merge-section { background: #0e2a1f; border: 1px solid #3fb950; border-radius: 8px; padding: 1.5rem; margin-bottom: 1.5rem; display: flex; align-items: center; justify-content: space-between; flex-wrap: wrap; gap: 1rem; }
  .merge-btn { display: inline-block; background: linear-gradient(135deg, #238636, #2ea043); color: white; font-weight: 700; font-size: 1rem; padding: 0.85rem 2rem; border-radius: 8px; text-decoration: none; border: none; cursor: pointer; transition: all 0.2s ease; box-shadow: 0 0 20px rgba(63,185,80,0.3); letter-spacing: 0.02em; }
  .merge-btn:hover { background: linear-gradient(135deg, #2ea043, #3fb950); box-shadow: 0 0 30px rgba(63,185,80,0.5); transform: translateY(-1px); }
  .merge-warn { color: #8b949e; font-size: 0.85rem; max-width: 500px; }
</style>
</head>
<body>
<div class="container">
  <div class="header">
    <div style="display:flex; align-items:center; gap:1rem; flex-wrap:wrap;">
      <span style="font-size:2rem;">🐛</span>
      <div>
        <h1>{{ summary }}</h1>
        <div class="meta">
          Ticket: <strong>{{ ticket_id }}</strong>
          {% if jira_key %} · Jira: <strong>{{ jira_key }}</strong>{% endif %}
          · Priority: <span class="badge badge-{{ priority|lower }}">{{ priority }}</span>
          · Confidence: <span class="badge badge-confidence-{{ confidence|lower }}">{{ confidence }}</span>
          · Generated: {{ generated_at }}
        </div>
      </div>
    </div>
  </div>

  <!-- Bug Description -->
  <div class="section">
    <div class="card">
      <h2>📝 Bug Report</h2>
      <div class="description-box">{{ description }}</div>
    </div>
  </div>

  <!-- Root Cause -->
  <div class="section">
    <div class="card">
      <h2>🔍 Root Cause Analysis</h2>
      <div class="root-cause">{{ root_cause }}</div>
      {% if side_effects %}
      <div style="margin-top:1rem;">
        <h3>⚠️ Potential Side Effects</h3>
        <div class="side-effects">{{ side_effects }}</div>
      </div>
      {% endif %}
    </div>
  </div>

  <!-- Fix Summary -->
  <div class="section">
    <div class="card">
      <h2>🔧 Proposed Fix</h2>
      <p style="margin-bottom:1rem; color:var(--muted);">{{ fix_summary }}</p>
      {% for change in changes %}
      <div class="change-block">
        <div style="margin-bottom:0.5rem;">
          <span class="filepath">{{ change.filepath }}</span>
          {% if change.explanation %}
          <p style="margin-top:0.5rem; color:var(--muted); font-size:0.9rem;">{{ change.explanation }}</p>
          {% endif %}
        </div>
        <pre><code>{% for line in change.diff_lines %}<span class="diff-line {% if line.startswith('+') %}diff-add{% elif line.startswith('-') %}diff-del{% else %}diff-ctx{% endif %}">{{ line }}</span>{% endfor %}</code></pre>
      </div>
      {% endfor %}
    </div>
  </div>

  <!-- Files Changed -->
  <div class="section">
    <div class="card">
      <h2>📁 Files Changed</h2>
      <ul class="files-list">
        {% for f in files_changed %}
        <li>📄 {{ f }}</li>
        {% endfor %}
      </ul>
    </div>
  </div>

  <!-- Test Results -->
  <div class="section">
    <div class="card">
      <h2>🧪 Test Results</h2>
      <div class="test-result">
        <div class="stat-box">
          <div class="stat-num" style="color:var(--green);">{{ test_passed }}</div>
          <div class="stat-label">Passed</div>
        </div>
        <div class="stat-box">
          <div class="stat-num" style="color:var(--red);">{{ test_failed }}</div>
          <div class="stat-label">Failed</div>
        </div>
        <div class="stat-box">
          <div class="stat-num" style="color:var(--yellow);">{{ test_errors }}</div>
          <div class="stat-label">Errors</div>
        </div>
        <div class="stat-box">
          <div class="stat-num" style="color:{% if test_success %}var(--green){% else %}var(--red){% endif %};">
            {% if test_success %}✅{% else %}❌{% endif %}
          </div>
          <div class="stat-label">Overall</div>
        </div>
      </div>
      {% if test_output %}
      <h3 style="margin-top:1rem; margin-bottom:0.5rem;">pytest Output</h3>
      <div class="log-output">{{ test_output }}</div>
      {% endif %}
    </div>
  </div>

  <!-- Generated Tests -->
  {% if generated_tests %}
  <div class="section">
    <div class="card">
      <h2>🧬 Generated Test Cases</h2>
      <pre><code>{{ generated_tests }}</code></pre>
    </div>
  </div>
  {% endif %}

  <!-- Manual Merge Section -->
  <div class="merge-section">
    <div>
      <h2 style="margin-bottom:0.3rem; color:var(--green);">🚀 Ready to Merge</h2>
      <p class="merge-warn">
        Clicking <strong>Merge Fix</strong> will commit the fix to a new branch
        <code>bugsage/fix-{{ ticket_id[:8] }}</code> in your local repository.
        <strong>Nothing is pushed automatically.</strong> You can review and push when ready.
      </p>
    </div>
    <a class="merge-btn" href="http://localhost:5001/merge/{{ ticket_id }}" target="_blank">
      ⚡ Merge Fix
    </a>
  </div>

  <div class="footer">
    Generated by <strong>BugSage AI</strong> · {{ generated_at }} · Review before approving
  </div>
</div>
</body>
</html>"""


def _make_diff(original: str, fixed: str) -> list:
    """Generate a unified diff between original and fixed code."""
    orig_lines = original.splitlines()
    fixed_lines = fixed.splitlines()
    diff = list(difflib.unified_diff(orig_lines, fixed_lines,
                                     fromfile="original", tofile="fixed",
                                     lineterm=""))
    if not diff:
        return [f"  {line}" for line in fixed_lines[:20]]
    return diff[2:]  # skip +++/--- header lines


def generate_review_doc(ticket, doc_dir: str = "data/review_docs") -> str:
    """
    Generate an HTML review document for a ticket.
    Returns path to the saved HTML file.
    """
    Path(doc_dir).mkdir(parents=True, exist_ok=True)
    fix = ticket.generated_fix or {}
    test_results = ticket.test_results or {}

    changes_for_template = []
    files_changed = []

    for change in fix.get("changes", []):
        diff_lines = _make_diff(
            change.get("original_code", ""),
            change.get("fixed_code", ""),
        )
        changes_for_template.append({
            "filepath": change.get("filepath", "unknown"),
            "explanation": change.get("explanation", ""),
            "diff_lines": diff_lines,
        })
        if change.get("filepath"):
            files_changed.append(change["filepath"])

    # Also include files from test_results applied_changes
    for f in test_results.get("applied_changes", []):
        if f not in files_changed:
            files_changed.append(f)

    if not files_changed:
        files_changed = ["(no files changed — fix not yet applied)"]

    ctx = {
        "ticket_id": ticket.id,
        "jira_key": ticket.jira_key or "",
        "summary": ticket.summary,
        "description": ticket.description,
        "priority": ticket.priority,
        "confidence": fix.get("confidence", "UNKNOWN"),
        "root_cause": fix.get("root_cause", "Not determined"),
        "fix_summary": fix.get("fix_summary", ""),
        "side_effects": fix.get("side_effects", ""),
        "changes": changes_for_template,
        "files_changed": files_changed,
        "test_passed": test_results.get("passed", 0),
        "test_failed": test_results.get("failed", 0),
        "test_errors": test_results.get("errors", 0),
        "test_success": test_results.get("success", False),
        "test_output": test_results.get("stdout", "")[:3000],
        "generated_tests": ticket.generated_tests or "",
        "generated_at": datetime.utcnow().strftime("%Y-%m-%d %H:%M UTC"),
    }

    if JINJA_AVAILABLE:
        html = Template(HTML_TEMPLATE).render(**ctx)
    else:
        # Minimal fallback
        html = f"<html><body><h1>{ctx['summary']}</h1><pre>{json.dumps(ctx, indent=2)}</pre></body></html>"

    out_path = str(Path(doc_dir) / f"{ticket.id}.html")
    with open(out_path, "w", encoding="utf-8") as f:
        f.write(html)

    return out_path
