"""
Jira Client — REST API integration for reading tickets and posting comments.
Set JIRA_BASE_URL, JIRA_EMAIL, JIRA_API_TOKEN in .env to enable real Jira integration.
"""
import os
import logging
from typing import Dict, Optional
import requests
from requests.auth import HTTPBasicAuth

logger = logging.getLogger("bugsage.jira_client")


class JiraClient:
    def __init__(self):
        self.base_url = os.getenv("JIRA_BASE_URL", "").rstrip("/")
        self.email = os.getenv("JIRA_EMAIL", "")
        self.token = os.getenv("JIRA_API_TOKEN", "")
        self.project_key = os.getenv("JIRA_PROJECT_KEY", "BUG")
        self._auth = HTTPBasicAuth(self.email, self.token)
        self._headers = {"Accept": "application/json", "Content-Type": "application/json"}

    def is_configured(self) -> bool:
        return bool(self.base_url and self.email and self.token)

    def get_ticket(self, issue_key: str) -> Optional[Dict]:
        """Fetch a Jira issue by key."""
        if not self.is_configured():
            return None
        url = f"{self.base_url}/rest/api/3/issue/{issue_key}"
        try:
            resp = requests.get(url, auth=self._auth, headers=self._headers, timeout=10)
            resp.raise_for_status()
            data = resp.json()
            fields = data.get("fields", {})
            description_raw = fields.get("description", {})
            description = _extract_adf_text(description_raw)
            return {
                "id": data["id"],
                "jira_key": data["key"],
                "summary": fields.get("summary", ""),
                "description": description,
                "priority": fields.get("priority", {}).get("name", "Medium"),
                "status": fields.get("status", {}).get("name", ""),
                "assignee": (fields.get("assignee") or {}).get("displayName"),
                "reporter": (fields.get("reporter") or {}).get("displayName"),
            }
        except Exception as e:
            logger.error(f"Failed to fetch Jira issue {issue_key}: {e}")
            return None

    def add_comment(self, issue_key: str, body: str) -> bool:
        """Add a plain-text comment to a Jira issue."""
        if not self.is_configured():
            return False
        url = f"{self.base_url}/rest/api/3/issue/{issue_key}/comment"
        payload = {
            "body": {
                "type": "doc", "version": 1,
                "content": [{"type": "paragraph",
                              "content": [{"type": "text", "text": body}]}]
            }
        }
        try:
            resp = requests.post(url, auth=self._auth, headers=self._headers,
                                 json=payload, timeout=10)
            resp.raise_for_status()
            return True
        except Exception as e:
            logger.error(f"Failed to add comment to {issue_key}: {e}")
            return False

    def transition_issue(self, issue_key: str, transition_id: str) -> bool:
        """Move a Jira issue to a new status by transition ID."""
        if not self.is_configured():
            return False
        url = f"{self.base_url}/rest/api/3/issue/{issue_key}/transitions"
        payload = {"transition": {"id": transition_id}}
        try:
            resp = requests.post(url, auth=self._auth, headers=self._headers,
                                 json=payload, timeout=10)
            resp.raise_for_status()
            return True
        except Exception as e:
            logger.error(f"Failed to transition {issue_key}: {e}")
            return False


def _extract_adf_text(adf: Dict) -> str:
    """Recursively extract plain text from Atlassian Document Format."""
    if not adf:
        return ""
    if isinstance(adf, str):
        return adf
    text_parts = []
    if adf.get("type") == "text":
        text_parts.append(adf.get("text", ""))
    for child in adf.get("content", []):
        text_parts.append(_extract_adf_text(child))
    return " ".join(filter(None, text_parts))
