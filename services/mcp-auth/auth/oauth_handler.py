"""OAuth2 flow handler for Amazon Cognito."""

import logging
import secrets
import httpx
from typing import Dict, Optional
from urllib.parse import urlencode

logger = logging.getLogger(__name__)


class OAuthHandler:
    """Handle OAuth2 authorization code flow with Amazon Cognito."""

    def __init__(
        self,
        cognito_domain: str,
        client_id: str,
        redirect_uri: str,
        region: str,
    ):
        self.cognito_domain = cognito_domain
        self.client_id = client_id
        self.redirect_uri = redirect_uri
        self.region = region
        
        self.authorization_endpoint = f"https://{cognito_domain}/oauth2/authorize"
        self.token_endpoint = f"https://{cognito_domain}/oauth2/token"
        self.userinfo_endpoint = f"https://{cognito_domain}/oauth2/userInfo"

    def generate_state(self) -> str:
        """Generate a random state parameter for CSRF protection."""
        return secrets.token_urlsafe(32)

    def build_authorization_url(self, state: str, scope: str = "openid email profile") -> str:
        """Build the OAuth2 authorization URL."""
        params = {
            "client_id": self.client_id,
            "response_type": "code",
            "redirect_uri": self.redirect_uri,
            "state": state,
            "scope": scope,
        }
        
        url = f"{self.authorization_endpoint}?{urlencode(params)}"
        logger.debug(f"Built authorization URL with state: {state}")
        return url

    async def exchange_code_for_tokens(self, code: str) -> Dict[str, str]:
        """Exchange authorization code for tokens."""
        data = {
            "grant_type": "authorization_code",
            "client_id": self.client_id,
            "code": code,
            "redirect_uri": self.redirect_uri,
        }
        
        try:
            async with httpx.AsyncClient() as client:
                response = await client.post(
                    self.token_endpoint,
                    data=data,
                    headers={"Content-Type": "application/x-www-form-urlencoded"},
                    timeout=10.0,
                )
                response.raise_for_status()
                
                tokens = response.json()
                logger.info("Successfully exchanged code for tokens")
                return tokens
        except httpx.HTTPStatusError as e:
            logger.error(f"HTTP error exchanging code: {e.response.status_code} - {e.response.text}")
            raise ValueError(f"Failed to exchange code: {e.response.text}")
        except Exception as e:
            logger.error(f"Error exchanging code for tokens: {e}")
            raise

    async def refresh_access_token(self, refresh_token: str) -> Dict[str, str]:
        """Refresh the access token using a refresh token."""
        data = {
            "grant_type": "refresh_token",
            "client_id": self.client_id,
            "refresh_token": refresh_token,
        }
        
        try:
            async with httpx.AsyncClient() as client:
                response = await client.post(
                    self.token_endpoint,
                    data=data,
                    headers={"Content-Type": "application/x-www-form-urlencoded"},
                    timeout=10.0,
                )
                response.raise_for_status()
                
                tokens = response.json()
                logger.info("Successfully refreshed access token")
                return tokens
        except httpx.HTTPStatusError as e:
            logger.error(f"HTTP error refreshing token: {e.response.status_code} - {e.response.text}")
            raise ValueError(f"Failed to refresh token: {e.response.text}")
        except Exception as e:
            logger.error(f"Error refreshing access token: {e}")
            raise

    async def get_user_info(self, access_token: str) -> Dict[str, any]:
        """Fetch user information using the access token."""
        try:
            async with httpx.AsyncClient() as client:
                response = await client.get(
                    self.userinfo_endpoint,
                    headers={"Authorization": f"Bearer {access_token}"},
                    timeout=10.0,
                )
                response.raise_for_status()
                
                user_info = response.json()
                logger.debug(f"Retrieved user info for user: {user_info.get('sub')}")
                return user_info
        except httpx.HTTPStatusError as e:
            logger.error(f"HTTP error getting user info: {e.response.status_code} - {e.response.text}")
            raise ValueError(f"Failed to get user info: {e.response.text}")
        except Exception as e:
            logger.error(f"Error getting user info: {e}")
            raise

    async def revoke_token(self, token: str) -> None:
        """Revoke a token (logout)."""
        revoke_endpoint = f"https://{self.cognito_domain}/oauth2/revoke"
        
        data = {
            "token": token,
            "client_id": self.client_id,
        }
        
        try:
            async with httpx.AsyncClient() as client:
                response = await client.post(
                    revoke_endpoint,
                    data=data,
                    headers={"Content-Type": "application/x-www-form-urlencoded"},
                    timeout=10.0,
                )
                response.raise_for_status()
                logger.info("Successfully revoked token")
        except Exception as e:
            logger.error(f"Error revoking token: {e}")
            raise

