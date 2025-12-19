"""Session management wrapper for the MCP Auth Service."""

import logging
from typing import Optional, Dict
from services.shared.auth_utils import SessionManager as BaseSessionManager

logger = logging.getLogger(__name__)


class AuthSessionManager(BaseSessionManager):
    """Extended session manager with additional auth service functionality."""

    def validate_session(self, session_id: str) -> bool:
        """Validate if a session exists and is active."""
        try:
            session = self.get_session(session_id)
            return session is not None
        except Exception as e:
            logger.error(f"Error validating session: {e}")
            return False

    def get_user_sessions(self, user_id: str) -> list:
        """Get all active sessions for a user."""
        try:
            response = self.table.query(
                IndexName="UserIdIndex",
                KeyConditionExpression="user_id = :uid",
                ExpressionAttributeValues={":uid": user_id},
            )
            return response.get("Items", [])
        except Exception as e:
            logger.error(f"Error getting user sessions: {e}")
            return []

    def delete_user_sessions(self, user_id: str) -> None:
        """Delete all sessions for a user (logout from all devices)."""
        try:
            sessions = self.get_user_sessions(user_id)
            for session in sessions:
                self.delete_session(session["session_id"])
            logger.info(f"Deleted {len(sessions)} sessions for user: {user_id}")
        except Exception as e:
            logger.error(f"Error deleting user sessions: {e}")
            raise

    def get_session_with_user_info(self, session_id: str) -> Optional[Dict]:
        """Get session with enriched user information."""
        session = self.get_session(session_id)
        if not session:
            return None
        
        return {
            "session_id": session["session_id"],
            "user_id": session["user_id"],
            "created_at": session["created_at"],
            "expires_in": session["expires_in"],
        }

