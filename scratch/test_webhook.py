import requests
import json
import time
import sys

# Ensure console supports printing UTF-8 emojis on Windows
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

print("Testing webhook health check...")
try:
    resp = requests.get("http://localhost:5001/health", timeout=3)
    print(f"Health check status: {resp.status_code}, body: {resp.text}")
    server_running = True
except Exception as e:
    print(f"Webhook server is not running or unreachable: {e}")
    server_running = False

# Construct a simulated Jira webhook payload for the signup button bug
payload = {
    "webhookEvent": "jira:issue_created",
    "issue": {
        "key": "BUG-2026",
        "fields": {
            "summary": "Signup button does not work on the login page",
            "description": {
                "version": 1,
                "type": "doc",
                "content": [
                    {
                        "type": "paragraph",
                        "content": [
                            {
                                "type": "text",
                                "text": "Users are unable to sign up on the portal. Clicking the Sign Up button does nothing. We need to fix the button behavior so that it properly submits the signup form to the backend."
                            }
                        ]
                    }
                ]
            },
            "priority": {"name": "High"}
        }
    }
}

if server_running:
    print("\nSending webhook request to local webhook server...")
    # Retrieve WEBHOOK_SECRET from .env to sign or pass as query param
    import os
    from dotenv import load_dotenv
    load_dotenv()
    secret = os.getenv("WEBHOOK_SECRET", "")
    
    url = "http://localhost:5001/webhook/jira"
    if secret:
        url += f"?secret={secret}"
        
    try:
        r = requests.post(url, json=payload, timeout=10)
        print(f"Webhook response: {r.status_code}, body: {r.text}")
    except Exception as e:
        print(f"Failed to post webhook: {e}")
else:
    print("\nSimulating webhook internally since server is not running in background...")
    # Run the pipeline directly
    from core.ticket_manager import get_manager
    from core.pipeline import submit_ticket
    from core.jira.jira_client import _extract_adf_text
    
    fields = payload["issue"]["fields"]
    description = _extract_adf_text(fields["description"])
    
    ticket_data = {
        "jira_key": payload["issue"]["key"],
        "summary": fields["summary"],
        "description": description,
        "priority": fields["priority"]["name"],
        "source": "jira",
    }
    
    manager = get_manager()
    tid = submit_ticket(ticket_data, manager)
    print(f"Pipeline started successfully for ticket: {tid}")
    print("Waiting for pipeline to complete...")
    
    for i in range(25):
        time.sleep(5)
        ticket = manager.get(tid)
        print(f"Status: {ticket.status} | Progress: {ticket.progress}%")
        if ticket.log:
            print(f"Last Log: {ticket.log[-1]}")
        if ticket.status in ("REVIEW_READY", "APPROVED", "FAILED"):
            break
            
    ticket = manager.get(tid)
    if ticket.status == "REVIEW_READY":
        print("\nSUCCESS: Pipeline completed and generated review document!")
        print(f"Review Doc Path: {ticket.review_doc_path}")
        print(f"Test results: {ticket.test_results}")
    elif ticket.status == "FAILED":
        print(f"\nFAILURE: Pipeline failed with error: {ticket.error_message}")
