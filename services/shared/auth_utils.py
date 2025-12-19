"""Authentication utilities for JWT validation and token management."""

import jwt
import logging
import requests
from typing import Dict, Optional, Any
from datetime import datetime, timedelta
from functools import lru_cache

logger = logging.getLogger(__name__)


class TokenValidator:
    """JWT token validation with JWKS support."""

    def __init__(self, region: str, user_pool_id: str, client_id: str):
        self.region = region
        self.user_pool_id = user_pool_id
        self.client_id = client_id
        self.issuer = f"https://cognito-idp.{region}.amazonaws.com/{user_pool_id}"
        self.jwks_url = f"{self.issuer}/.well-known/jwks.json"
        self._jwks_cache: Optional[Dict] = None
        self._cache_time: Optional[datetime] = None
        self._cache_ttl = timedelta(hours=1)

    @lru_cache(maxsize=128)
    def _get_jwks(self) -> Dict:
        """Fetch JWKS from Cognito with caching."""
        try:
            if (
                self._jwks_cache is not None
                and self._cache_time is not None
                and datetime.utcnow() - self._cache_time < self._cache_ttl
            ):
                return self._jwks_cache

            response = requests.get(self.jwks_url, timeout=5)
            response.raise_for_status()
            self._jwks_cache = response.json()
            self._cache_time = datetime.utcnow()
            return self._jwks_cache
        except Exception as e:
            logger.error(f"Error fetching JWKS: {e}")
            raise

    def _get_signing_key(self, token: str) -> str:
        """Extract the signing key from JWKS based on token header."""
        try:
            unverified_header = jwt.get_unverified_header(token)
            kid = unverified_header["kid"]
            
            jwks = self._get_jwks()
            
            for key in jwks.get("keys", []):
                if key["kid"] == kid:
                    from jwt.algorithms import RSAAlgorithm
                    return RSAAlgorithm.from_jwk(key)
            
            raise ValueError(f"Unable to find matching key for kid: {kid}")
        except Exception as e:
            logger.error(f"Error getting signing key: {e}")
            raise

    def validate_token(self, token: str) -> Dict[str, Any]:
        """Validate JWT token and return claims."""
        try:
            signing_key = self._get_signing_key(token)
            
            claims = jwt.decode(
                token,
                signing_key,
                algorithms=["RS256"],
                audience=self.client_id,
                issuer=self.issuer,
                options={
                    "verify_signature": True,
                    "verify_exp": True,
                    "verify_aud": True,
                    "verify_iss": True,
                },
            )
            
            logger.debug(f"Token validated successfully for user: {claims.get('sub')}")
            return claims
        except jwt.ExpiredSignatureError:
            logger.warning("Token has expired")
            raise ValueError("Token has expired")
        except jwt.InvalidAudienceError:
            logger.warning("Invalid token audience")
            raise ValueError("Invalid token audience")
        except jwt.InvalidIssuerError:
            logger.warning("Invalid token issuer")
            raise ValueError("Invalid token issuer")
        except Exception as e:
            logger.error(f"Token validation error: {e}")
            raise ValueError(f"Token validation failed: {str(e)}")

    def extract_user_info(self, claims: Dict[str, Any]) -> Dict[str, str]:
        """Extract user information from token claims."""
        return {
            "user_id": claims.get("sub", ""),
            "username": claims.get("cognito:username", claims.get("username", "")),
            "email": claims.get("email", ""),
            "email_verified": str(claims.get("email_verified", False)),
        }


class SessionManager:
    """Manage user sessions with DynamoDB."""

    def __init__(self, table_name: str, ttl_hours: int = 24):
        from services.shared.aws_clients import get_clients
        
        self.table_name = table_name
        self.ttl_hours = ttl_hours
        self.dynamodb = get_clients().dynamodb_resource
        self.table = self.dynamodb.Table(table_name)
        logger.info(f"Initialized SessionManager for table: {table_name}")

    def create_session(
        self,
        session_id: str,
        user_id: str,
        access_token: str,
        refresh_token: str,
        id_token: str,
        expires_in: int,
    ) -> Dict[str, Any]:
        """Create a new session in DynamoDB."""
        now = datetime.utcnow()
        ttl = int((now + timedelta(hours=self.ttl_hours)).timestamp())
        
        session_data = {
            "session_id": session_id,
            "user_id": user_id,
            "access_token": access_token,
            "refresh_token": refresh_token,
            "id_token": id_token,
            "expires_in": expires_in,
            "created_at": now.isoformat(),
            "ttl": ttl,
        }
        
        try:
            self.table.put_item(Item=session_data)
            logger.info(f"Created session for user: {user_id}")
            return session_data
        except Exception as e:
            logger.error(f"Error creating session: {e}")
            raise

    def get_session(self, session_id: str) -> Optional[Dict[str, Any]]:
        """Retrieve a session from DynamoDB."""
        try:
            response = self.table.get_item(Key={"session_id": session_id})
            session = response.get("Item")
            
            if session:
                logger.debug(f"Retrieved session: {session_id}")
            else:
                logger.debug(f"Session not found: {session_id}")
            
            return session
        except Exception as e:
            logger.error(f"Error retrieving session: {e}")
            raise

    def update_session(
        self,
        session_id: str,
        access_token: str,
        id_token: str,
        expires_in: int,
    ) -> None:
        """Update session tokens after refresh."""
        try:
            self.table.update_item(
                Key={"session_id": session_id},
                UpdateExpression="SET access_token = :at, id_token = :it, expires_in = :ei",
                ExpressionAttributeValues={
                    ":at": access_token,
                    ":it": id_token,
                    ":ei": expires_in,
                },
            )
            logger.info(f"Updated session: {session_id}")
        except Exception as e:
            logger.error(f"Error updating session: {e}")
            raise

    def delete_session(self, session_id: str) -> None:
        """Delete a session from DynamoDB."""
        try:
            self.table.delete_item(Key={"session_id": session_id})
            logger.info(f"Deleted session: {session_id}")
        except Exception as e:
            logger.error(f"Error deleting session: {e}")
            raise

