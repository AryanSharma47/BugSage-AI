"""
Jira Webhook Server — Flask endpoint to receive Jira webhook events.
Also exposes /merge/<ticket_id> for manual merge approval.
Runs in a background thread alongside Streamlit.
"""
import hashlib
import hmac
import json
import logging
import os
import threading
from typing import Optional, Callable

logger = logging.getLogger("bugsage.webhook")

try:
    from flask import Flask, request, jsonify
    FLASK_AVAILABLE = True
except ImportError:
    FLASK_AVAILABLE = False


def create_webhook_app(on_ticket: Callable[[dict], None]) -> Optional[object]:
    """Create a Flask app that calls on_ticket(ticket_data) on new Jira events."""
    if not FLASK_AVAILABLE:
        logger.warning("Flask not installed — webhook server disabled")
        return None

    app = Flask("bugsage_webhook")

    # ── Jira Webhook ────────────────────────────────────────────────
    @app.route("/webhook/jira", methods=["POST"])
    def jira_webhook():
        # Verify HMAC signature or query parameter secret if secret is set
        raw_secret_str = os.getenv("WEBHOOK_SECRET", "")
        if raw_secret_str:
            sig_header = request.headers.get("X-Hub-Signature-256", "")
            if sig_header:
                body = request.get_data()
                expected = "sha256=" + hmac.new(
                    raw_secret_str.encode(), body, hashlib.sha256
                ).hexdigest()
                if not hmac.compare_digest(sig_header, expected):
                    return jsonify({"error": "Invalid signature"}), 401
            else:
                query_secret = request.args.get("secret", "")
                if not query_secret or query_secret != raw_secret_str:
                    return jsonify({"error": "Unauthorized: missing or invalid secret"}), 401

        data = request.get_json(force=True, silent=True) or {}
        event_type = data.get("webhookEvent", "")

        if event_type not in ("jira:issue_created", "jira:issue_updated"):
            return jsonify({"status": "ignored"}), 200

        issue = data.get("issue", {})
        fields = issue.get("fields", {})
        priority = (fields.get("priority") or {}).get("name", "Medium")

        desc_raw = fields.get("description", "")
        from core.jira.jira_client import _extract_adf_text
        description = _extract_adf_text(desc_raw)

        ticket_data = {
            "jira_key": issue.get("key", ""),
            "summary": fields.get("summary", ""),
            "description": description,
            "priority": priority,
            "source": "jira",
        }
        try:
            on_ticket(ticket_data)
        except Exception as e:
            logger.error(f"Error processing webhook: {e}")
            return jsonify({"error": str(e)}), 500

        return jsonify({"status": "accepted"}), 202

    # ── Health Check ─────────────────────────────────────────────────
    @app.route("/health", methods=["GET"])
    def health():
        return jsonify({"status": "ok", "service": "BugSage Webhook"}), 200

    # ── Manual Merge Endpoint ────────────────────────────────────────
    @app.route("/merge/<ticket_id>", methods=["POST", "GET"])
    def merge_ticket(ticket_id):
        """
        Apply the generated fix to a new git branch in the target repo.
        This is triggered manually by the user clicking "Merge Fix" in the review doc.
        No auto-push — fix is committed locally to a branch named bugsage/fix-<ticket_id[:8]>.
        """
        try:
            from core.ticket_manager import get_manager
            manager = get_manager()
            ticket = manager.get(ticket_id)

            if ticket is None:
                return jsonify({"error": f"Ticket {ticket_id} not found"}), 404

            if ticket.status not in ("REVIEW_READY", "APPROVED"):
                return jsonify({
                    "error": f"Ticket is in status '{ticket.status}' — must be REVIEW_READY to merge"
                }), 400

            fix = ticket.generated_fix
            if not fix or not fix.get("changes"):
                return jsonify({"error": "No fix data available for this ticket"}), 400

            import yaml
            with open("config.yaml", "r", encoding="utf-8") as f:
                cfg = yaml.safe_load(f)
            repo_path = cfg.get("target_repo_path", "sample_target")

            from core.git_ops.git_manager import GitManager
            git_mgr = GitManager(repo_path=repo_path)

            if not git_mgr.is_git_repo():
                return jsonify({"error": f"'{repo_path}' is not a git repository"}), 400

            result = git_mgr.apply_fix(
                ticket_id=ticket_id,
                fix=fix,
                temp_dir=str(ticket.test_results.get("temp_dir", "")) if ticket.test_results else "",
            )

            if not result.get("success"):
                return jsonify({"error": result.get("error", "Git apply failed")}), 500

            # Update ticket status
            manager.update_status(
                ticket_id, "APPROVED", progress=100,
                log_msg=f"✅ Fix merged to branch: {result['branch']} (commit {result.get('commit_sha', '?')})"
            )

            # Return a nice HTML confirmation page
            html = f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<title>BugSage — Merge Successful</title>
<style>
  body {{ font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif;
         background: #0d1117; color: #e6edf3; display: flex; justify-content: center;
         align-items: center; height: 100vh; margin: 0; }}
  .card {{ background: #161b22; border: 1px solid #30363d; border-radius: 12px;
           padding: 2.5rem; max-width: 500px; text-align: center; }}
  h1 {{ color: #3fb950; font-size: 1.6rem; }}
  .branch {{ font-family: monospace; background: #010409; padding: 0.4rem 0.8rem;
             border-radius: 6px; color: #ffa657; font-size: 0.95rem; }}
  .meta {{ color: #8b949e; font-size: 0.85rem; margin-top: 1rem; }}
  a {{ color: #58a6ff; }}
</style>
</head>
<body>
<div class="card">
  <div style="font-size:3rem;">✅</div>
  <h1>Fix Merged Successfully</h1>
  <p>The fix has been committed to a new branch:</p>
  <p class="branch">{result['branch']}</p>
  <p class="meta">Commit: <code>{result.get('commit_sha', 'N/A')}</code></p>
  <p class="meta">Files changed: {', '.join(result.get('files_changed', []))}</p>
  <p class="meta" style="margin-top:1.5rem;">
    Review and push the branch when ready:<br>
    <code>cd {repo_path}</code><br>
    <code>git push origin {result['branch']}</code>
  </p>
  <p style="margin-top:1.5rem;"><a href="javascript:history.back()">← Back to Review</a></p>
</div>
</body>
</html>"""
            from flask import make_response
            resp = make_response(html, 200)
            resp.headers["Content-Type"] = "text/html"
            return resp

        except Exception as e:
            logger.exception(f"Merge failed for {ticket_id}: {e}")
            return jsonify({"error": str(e)}), 500

    return app


def run_webhook_server(on_ticket: Callable[[dict], None],
                       host: str = "0.0.0.0", port: int = 5001) -> Optional[threading.Thread]:
    """Start webhook server in a daemon background thread. Returns the thread."""
    app = create_webhook_app(on_ticket)
    if app is None:
        return None

    def _run():
        import logging as _logging
        _logging.getLogger("werkzeug").setLevel(_logging.ERROR)
        app.run(host=host, port=port, debug=False, use_reloader=False)

    t = threading.Thread(target=_run, daemon=True, name="bugsage-webhook")
    t.start()
    logger.info(f"Webhook server started on {host}:{port}")
    return t
