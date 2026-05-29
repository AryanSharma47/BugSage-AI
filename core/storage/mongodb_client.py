"""
MongoDB Client for BugSage ticket storage.
Connects to MongoDB Atlas (Cloud) for persistent, scalable storage.
"""
import os
import logging
from typing import Dict, List, Optional

# Load .env file for environment variables
from dotenv import load_dotenv
load_dotenv()

from pymongo import MongoClient
from pymongo.errors import ServerSelectionTimeoutError, ConnectionFailure

logger = logging.getLogger("bugsage.mongodb")


class MongoDBClient:
    """MongoDB client for BugSage ticket persistence."""
    
    def __init__(self, connection_string: str = None):
        """
        Initialize MongoDB client.
        
        Args:
            connection_string: MongoDB URI
            If None, uses MONGODB_URI from .env or MONGODB_CONNECTION_STRING env var
            
        Example:
            mongodb+srv://user:password@cluster.mongodb.net/bugsage?retryWrites=true&w=majority
        """
        self.connection_string = connection_string or os.getenv(
            "MONGODB_URI",
            os.getenv("MONGODB_CONNECTION_STRING", "")
        )
        
        if not self.connection_string:
            logger.error("❌ MONGODB_URI not found in environment variables")
            self.client = None
            self.db = None
            self.tickets = None
            return
        
        try:
            # Connect to MongoDB Atlas
            self.client = MongoClient(
                self.connection_string,
                serverSelectionTimeoutMS=5000,
                connectTimeoutMS=10000,
                retryWrites=True
            )
            
            # Test connection
            self.client.admin.command('ping')
            logger.info("✅ Connected to MongoDB Atlas")
            
            # Set database and collection
            self.db = self.client.bugsage
            self.tickets = self.db.tickets
            
            # Create indexes for fast queries
            self._create_indexes()
            
        except (ServerSelectionTimeoutError, ConnectionFailure) as e:
            logger.error(f"❌ MongoDB connection failed: {e}")
            self.client = None
            self.db = None
            self.tickets = None
    
    def is_connected(self) -> bool:
        """Check if connected to MongoDB."""
        return self.client is not None and self.tickets is not None
    
    def _create_indexes(self):
        """Create indexes for fast queries."""
        try:
            self.tickets.create_index("id", unique=True)
            self.tickets.create_index("status")
            self.tickets.create_index("created_at")
            self.tickets.create_index("priority")
            self.tickets.create_index("source")
            logger.info("✅ MongoDB indexes created")
        except Exception as e:
            logger.warning(f"⚠️  Could not create indexes: {e}")
    
    def insert_ticket(self, ticket_dict: dict) -> bool:
        """
        Insert a new ticket.
        
        Args:
            ticket_dict: Dictionary with ticket data
            
        Returns:
            True if successful, False otherwise
        """
        if not self.is_connected():
            logger.warning("⚠️  MongoDB not connected, skipping insert")
            return False
        
        try:
            self.tickets.insert_one(ticket_dict)
            logger.debug(f"✅ Ticket inserted: {ticket_dict.get('id')}")
            return True
        except Exception as e:
            logger.error(f"❌ Insert failed: {e}")
            return False
    
    def get_ticket(self, ticket_id: str) -> Optional[Dict]:
        """
        Get a single ticket by ID.
        
        Args:
            ticket_id: Ticket ID
            
        Returns:
            Ticket dict or None
        """
        if not self.is_connected():
            return None
        
        try:
            return self.tickets.find_one(
                {"id": ticket_id},
                {"_id": 0}  # Exclude MongoDB's internal _id
            )
        except Exception as e:
            logger.error(f"❌ Get failed: {e}")
            return None
    
    def update_ticket(self, ticket_id: str, updates: dict) -> bool:
        """
        Update ticket fields.
        
        Args:
            ticket_id: Ticket ID
            updates: Dictionary of fields to update
            
        Returns:
            True if successful
        """
        if not self.is_connected():
            logger.warning("⚠️  MongoDB not connected, skipping update")
            return False
        
        try:
            result = self.tickets.update_one(
                {"id": ticket_id},
                {"$set": updates}
            )
            if result.matched_count > 0:
                logger.debug(f"✅ Ticket updated: {ticket_id}")
                return True
            else:
                logger.warning(f"⚠️  Ticket not found: {ticket_id}")
                return False
        except Exception as e:
            logger.error(f"❌ Update failed: {e}")
            return False
    
    def get_all_tickets(self) -> List[Dict]:
        """
        Get all tickets.
        
        Returns:
            List of ticket dicts
        """
        if not self.is_connected():
            return []
        
        try:
            return list(self.tickets.find({}, {"_id": 0}))
        except Exception as e:
            logger.error(f"❌ Get all failed: {e}")
            return []
    
    def get_tickets_by_status(self, status: str) -> List[Dict]:
        """
        Get all tickets with specific status.
        
        Args:
            status: Ticket status (e.g., "QUEUED", "APPROVED")
            
        Returns:
            List of ticket dicts
        """
        if not self.is_connected():
            return []
        
        try:
            return list(self.tickets.find(
                {"status": status},
                {"_id": 0}
            ).sort("created_at", -1))  # Newest first
        except Exception as e:
            logger.error(f"❌ Get by status failed: {e}")
            return []
    
    def get_tickets_by_priority(self, priority: str) -> List[Dict]:
        """
        Get all tickets with specific priority.
        
        Args:
            priority: Priority level (e.g., "High", "Medium", "Low")
            
        Returns:
            List of ticket dicts
        """
        if not self.is_connected():
            return []
        
        try:
            return list(self.tickets.find(
                {"priority": priority},
                {"_id": 0}
            ).sort("created_at", -1))
        except Exception as e:
            logger.error(f"❌ Get by priority failed: {e}")
            return []
    
    def get_tickets_by_source(self, source: str) -> List[Dict]:
        """Get tickets by source (mock or jira)."""
        if not self.is_connected():
            return []
        
        try:
            return list(self.tickets.find(
                {"source": source},
                {"_id": 0}
            ).sort("created_at", -1))
        except Exception as e:
            logger.error(f"❌ Get by source failed: {e}")
            return []
    
    def delete_ticket(self, ticket_id: str) -> bool:
        """
        Delete a ticket.
        
        Args:
            ticket_id: Ticket ID
            
        Returns:
            True if deleted
        """
        if not self.is_connected():
            return False
        
        try:
            result = self.tickets.delete_one({"id": ticket_id})
            return result.deleted_count > 0
        except Exception as e:
            logger.error(f"❌ Delete failed: {e}")
            return False
    
    def ticket_exists(self, ticket_id: str) -> bool:
        """Check if ticket exists."""
        if not self.is_connected():
            return False
        
        try:
            return self.tickets.find_one({"id": ticket_id}) is not None
        except Exception as e:
            logger.error(f"❌ Exists check failed: {e}")
            return False
    
    def get_stats(self) -> Dict:
        """
        Get database statistics.
        
        Returns:
            Dict with total count and counts by status/priority
        """
        if not self.is_connected():
            return {}
        
        try:
            return {
                "total_tickets": self.tickets.count_documents({}),
                "by_status": self._count_by_field("status"),
                "by_priority": self._count_by_field("priority"),
                "by_source": self._count_by_field("source"),
            }
        except Exception as e:
            logger.error(f"❌ Get stats failed: {e}")
            return {}
    
    def _count_by_field(self, field: str) -> Dict:
        """Count documents by field value using aggregation."""
        try:
            pipeline = [
                {"$group": {"_id": f"${field}", "count": {"$sum": 1}}},
                {"$sort": {"count": -1}}
            ]
            results = self.tickets.aggregate(pipeline)
            return {item["_id"]: item["count"] for item in results if item["_id"]}
        except Exception as e:
            logger.error(f"❌ Count by field failed: {e}")
            return {}
    
    def search_tickets(self, query: dict, limit: int = 100) -> List[Dict]:
        """
        Advanced search with MongoDB query.
        
        Args:
            query: MongoDB query dict
            limit: Max results to return
            
        Returns:
            List of matching tickets
        """
        if not self.is_connected():
            return []
        
        try:
            return list(self.tickets.find(query, {"_id": 0}).limit(limit))
        except Exception as e:
            logger.error(f"❌ Search failed: {e}")
            return []
    
    def delete_all_tickets(self) -> int:
        """
        Delete all tickets (DANGER: Use with caution).
        
        Returns:
            Number of deleted tickets
        """
        if not self.is_connected():
            return 0
        
        try:
            result = self.tickets.delete_many({})
            logger.warning(f"⚠️  Deleted {result.deleted_count} tickets")
            return result.deleted_count
        except Exception as e:
            logger.error(f"❌ Delete all failed: {e}")
            return 0
    
    def close(self):
        """Close MongoDB connection."""
        if self.client:
            self.client.close()
            logger.info("✅ MongoDB connection closed")
