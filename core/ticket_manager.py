"""
Ticket Manager — Thread-safe in-memory store with MongoDB + JSON persistence for BugSage ticket state.
"""
import json
import os
import threading
import logging
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Optional

# Load .env file for environment variables (must be before MongoDB import)
from dotenv import load_dotenv
load_dotenv()

logger = logging.getLogger("bugsage.ticket_manager")

# Try to import MongoDB client (optional)
try:
    from core.storage.mongodb_client import MongoDBClient
    MONGODB_AVAILABLE = True
except ImportError:
    MONGODB_AVAILABLE = False
    logger.warning("⚠️  MongoDB not available, using JSON only")


# Pipeline stages in order
STAGES = [
    "QUEUED",
    "RETRIEVING",
    "GENERATING",
    "TESTING",
    "REVIEW_READY",
    "APPROVED",
    "REJECTED",
    "FAILED",
]

STAGE_LABELS = {
    "QUEUED":       ("⏳", "Queued",        "#6B7280"),
    "RETRIEVING":   ("🔍", "Retrieving Code","#3B82F6"),
    "GENERATING":   ("🤖", "AI Generating",  "#8B5CF6"),
    "TESTING":      ("🧪", "Running Tests",  "#F59E0B"),
    "REVIEW_READY": ("📋", "Review Ready",   "#10B981"),
    "APPROVED":     ("✅", "Approved",       "#059669"),
    "REJECTED":     ("❌", "Rejected",       "#EF4444"),
    "FAILED":       ("💥", "Failed",         "#DC2626"),
}


class Ticket:
    def __init__(self, ticket_id: str, summary: str, description: str,
                 priority: str = "Medium", source: str = "mock",
                 jira_key: Optional[str] = None):
        self.id = ticket_id
        self.summary = summary
        self.description = description
        self.priority = priority
        self.source = source          # "mock" or "jira"
        self.jira_key = jira_key
        self.status = "QUEUED"
        self.created_at = datetime.utcnow().isoformat()
        self.updated_at = datetime.utcnow().isoformat()

        # Stage results
        self.retrieved_chunks: List[Dict] = []
        self.generated_fix: Optional[Dict] = None
        self.generated_tests: Optional[str] = None
        self.test_results: Optional[Dict] = None
        self.review_doc_path: Optional[str] = None
        self.error_message: Optional[str] = None
        self.progress: int = 0          # 0-100

        # Log of stage messages
        self.log: List[str] = []

    def to_dict(self) -> Dict:
        return {
            "id": self.id,
            "summary": self.summary,
            "description": self.description,
            "priority": self.priority,
            "source": self.source,
            "jira_key": self.jira_key,
            "status": self.status,
            "created_at": self.created_at,
            "updated_at": self.updated_at,
            "retrieved_chunks": self.retrieved_chunks,
            "generated_fix": self.generated_fix,
            "generated_tests": self.generated_tests,
            "test_results": self.test_results,
            "review_doc_path": self.review_doc_path,
            "error_message": self.error_message,
            "progress": self.progress,
            "log": self.log,
        }

    @classmethod
    def from_dict(cls, data: Dict) -> "Ticket":
        t = cls(
            ticket_id=data["id"],
            summary=data["summary"],
            description=data["description"],
            priority=data.get("priority", "Medium"),
            source=data.get("source", "mock"),
            jira_key=data.get("jira_key"),
        )
        t.status = data["status"]
        t.created_at = data["created_at"]
        t.updated_at = data["updated_at"]
        t.retrieved_chunks = data.get("retrieved_chunks", [])
        t.generated_fix = data.get("generated_fix")
        t.generated_tests = data.get("generated_tests")
        t.test_results = data.get("test_results")
        t.review_doc_path = data.get("review_doc_path")
        t.error_message = data.get("error_message")
        t.progress = data.get("progress", 0)
        t.log = data.get("log", [])
        return t


class TicketManager:
    """Thread-safe ticket store with MongoDB + JSON persistence."""

    def __init__(self, tickets_dir: str = "data/tickets"):
        self._tickets: Dict[str, Ticket] = {}
        self._lock = threading.RLock()
        self._tickets_dir = Path(tickets_dir)
        self._tickets_dir.mkdir(parents=True, exist_ok=True)
        
        # Initialize MongoDB (optional)
        self.mongo = None
        if MONGODB_AVAILABLE:
            try:
                self.mongo = MongoDBClient()
                if self.mongo.is_connected():
                    logger.info("✅ Using MongoDB + JSON persistence")
                else:
                    logger.warning("⚠️  MongoDB not available, using JSON only")
                    self.mongo = None
            except Exception as e:
                logger.warning(f"⚠️  MongoDB initialization failed: {e}, using JSON only")
                self.mongo = None
        
        # Load tickets from MongoDB or JSON
        self._load_all()

    # ── CRUD ──────────────────────────────────────────────────────

    def add(self, ticket: Ticket) -> None:
        with self._lock:
            self._tickets[ticket.id] = ticket
            self._save(ticket)

    def get(self, ticket_id: str) -> Optional[Ticket]:
        with self._lock:
            return self._tickets.get(ticket_id)

    def all(self) -> List[Ticket]:
        with self._lock:
            return sorted(self._tickets.values(),
                          key=lambda t: t.created_at, reverse=True)

    def update_status(self, ticket_id: str, status: str,
                      progress: int = None, log_msg: str = None,
                      **kwargs) -> None:
        with self._lock:
            t = self._tickets.get(ticket_id)
            if not t:
                return
            t.status = status
            t.updated_at = datetime.utcnow().isoformat()
            if progress is not None:
                t.progress = progress
            if log_msg:
                ts = datetime.utcnow().strftime("%H:%M:%S")
                t.log.append(f"[{ts}] {log_msg}")
            for k, v in kwargs.items():
                if hasattr(t, k):
                    setattr(t, k, v)
            self._save(t)

    def delete(self, ticket_id: str) -> None:
        with self._lock:
            self._tickets.pop(ticket_id, None)
            path = self._tickets_dir / f"{ticket_id}.json"
            if path.exists():
                path.unlink()

    # ── Persistence ───────────────────────────────────────────────

    def _save(self, ticket: Ticket) -> None:
        """Save ticket to both MongoDB and JSON (backup)."""
        # Save to MongoDB
        if self.mongo and self.mongo.is_connected():
            self.mongo.update_ticket(ticket.id, ticket.to_dict()) or \
                self.mongo.insert_ticket(ticket.to_dict())
        
        # Also save to JSON as backup
        path = self._tickets_dir / f"{ticket.id}.json"
        try:
            with open(path, "w", encoding="utf-8") as f:
                json.dump(ticket.to_dict(), f, indent=2, ensure_ascii=False)
        except Exception as e:
            logger.error(f"❌ Failed to save JSON backup: {e}")

    def _load_all(self) -> None:
        """Load tickets from MongoDB first, then JSON as backup."""
        # Try loading from MongoDB
        if self.mongo and self.mongo.is_connected():
            try:
                tickets_data = self.mongo.get_all_tickets()
                for data in tickets_data:
                    ticket = Ticket.from_dict(data)
                    self._tickets[ticket.id] = ticket
                logger.info(f"✅ Loaded {len(tickets_data)} tickets from MongoDB")
                return  # Success! Don't load from JSON
            except Exception as e:
                logger.warning(f"⚠️  Failed to load from MongoDB: {e}, falling back to JSON")
        
        # Fallback: Load from JSON files
        for path in self._tickets_dir.glob("*.json"):
            try:
                with open(path, encoding="utf-8") as f:
                    data = json.load(f)
                ticket = Ticket.from_dict(data)
                self._tickets[ticket.id] = ticket
                
                # If MongoDB available, sync this ticket
                if self.mongo and self.mongo.is_connected():
                    self.mongo.insert_ticket(ticket.to_dict())
            except Exception as e:
                logger.warning(f"⚠️  Failed to load {path}: {e}")
        
        logger.info(f"✅ Loaded {len(self._tickets)} tickets from JSON files")

    def clear_all(self) -> int:
        """Clear all tickets from MongoDB and JSON files. Returns count of deleted tickets."""
        with self._lock:
            count = len(self._tickets)
            # Clear MongoDB
            if self.mongo and self.mongo.is_connected():
                try:
                    self.mongo.delete_all_tickets()
                    logger.info(f"✅ Cleared {count} tickets from MongoDB")
                except Exception as e:
                    logger.error(f"❌ Failed to clear MongoDB: {e}")
            
            # Clear JSON files
            for path in self._tickets_dir.glob("*.json"):
                try:
                    path.unlink()
                except Exception as e:
                    logger.error(f"❌ Failed to delete {path}: {e}")
            
            self._tickets.clear()
            logger.info(f"✅ Cleared all {count} tickets from disk")
            return count

    def clear_old_tickets(self, days: int = 1) -> int:
        """Clear tickets older than N days. Returns count of deleted tickets."""
        from datetime import timedelta, timezone
        with self._lock:
            cutoff = datetime.now(timezone.utc) - timedelta(days=days)
            old_ids = []
            
            for tid, ticket in self._tickets.items():
                try:
                    ticket_time = datetime.fromisoformat(ticket.created_at.replace('Z', '+00:00'))
                    if ticket_time < cutoff:
                        old_ids.append(tid)
                except Exception:
                    pass
            
            for tid in old_ids:
                self.delete(tid)
            
            logger.info(f"✅ Cleared {len(old_ids)} tickets older than {days} day(s)")
            return len(old_ids)

    def clear_failed_tickets(self) -> int:
        """Clear all failed/rejected tickets. Returns count of deleted tickets."""
        with self._lock:
            failed_ids = [tid for tid, t in self._tickets.items() 
                         if t.status in ("FAILED", "REJECTED")]
            for tid in failed_ids:
                self.delete(tid)
            logger.info(f"✅ Cleared {len(failed_ids)} failed/rejected tickets")
            return len(failed_ids)


# Singleton instance shared across the app
_manager: Optional[TicketManager] = None


def get_manager(tickets_dir: str = "data/tickets") -> TicketManager:
    global _manager
    if _manager is None:
        _manager = TicketManager(tickets_dir)
    return _manager
