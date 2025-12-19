"""Tests for OAuth handler."""

import pytest
from unittest.mock import AsyncMock, patch
from auth.oauth_handler import OAuthHandler


@pytest.fixture
def oauth_handler():
    """Create an OAuth handler instance."""
    return OAuthHandler(
        cognito_domain="test.auth.us-east-1.amazoncognito.com",
        client_id="test-client-id",
        redirect_uri="http://localhost:3000/callback",
        region="us-east-1",
    )


def test_generate_state(oauth_handler):
    """Test state generation."""
    state1 = oauth_handler.generate_state()
    state2 = oauth_handler.generate_state()
    
    assert len(state1) > 0
    assert len(state2) > 0
    assert state1 != state2


def test_build_authorization_url(oauth_handler):
    """Test authorization URL building."""
    state = "test-state"
    url = oauth_handler.build_authorization_url(state)
    
    assert "test.auth.us-east-1.amazoncognito.com" in url
    assert "client_id=test-client-id" in url
    assert f"state={state}" in url
    assert "response_type=code" in url
    assert "scope=openid" in url


@pytest.mark.asyncio
async def test_exchange_code_for_tokens_success():
    """Test successful code exchange."""
    oauth_handler = OAuthHandler(
        cognito_domain="test.auth.us-east-1.amazoncognito.com",
        client_id="test-client-id",
        redirect_uri="http://localhost:3000/callback",
        region="us-east-1",
    )
    
    mock_response = {
        "access_token": "test-access-token",
        "id_token": "test-id-token",
        "refresh_token": "test-refresh-token",
        "expires_in": 3600,
    }
    
    with patch('httpx.AsyncClient') as mock_client:
        mock_instance = AsyncMock()
        mock_instance.post.return_value.json.return_value = mock_response
        mock_instance.post.return_value.raise_for_status = lambda: None
        mock_client.return_value.__aenter__.return_value = mock_instance
        
        result = await oauth_handler.exchange_code_for_tokens("test-code")
        
        assert result == mock_response


@pytest.mark.asyncio
async def test_refresh_access_token_success():
    """Test successful token refresh."""
    oauth_handler = OAuthHandler(
        cognito_domain="test.auth.us-east-1.amazoncognito.com",
        client_id="test-client-id",
        redirect_uri="http://localhost:3000/callback",
        region="us-east-1",
    )
    
    mock_response = {
        "access_token": "new-access-token",
        "id_token": "new-id-token",
        "expires_in": 3600,
    }
    
    with patch('httpx.AsyncClient') as mock_client:
        mock_instance = AsyncMock()
        mock_instance.post.return_value.json.return_value = mock_response
        mock_instance.post.return_value.raise_for_status = lambda: None
        mock_client.return_value.__aenter__.return_value = mock_instance
        
        result = await oauth_handler.refresh_access_token("test-refresh-token")
        
        assert result == mock_response


@pytest.mark.asyncio
async def test_get_user_info_success():
    """Test successful user info retrieval."""
    oauth_handler = OAuthHandler(
        cognito_domain="test.auth.us-east-1.amazoncognito.com",
        client_id="test-client-id",
        redirect_uri="http://localhost:3000/callback",
        region="us-east-1",
    )
    
    mock_response = {
        "sub": "user-id",
        "email": "user@example.com",
        "email_verified": True,
    }
    
    with patch('httpx.AsyncClient') as mock_client:
        mock_instance = AsyncMock()
        mock_instance.get.return_value.json.return_value = mock_response
        mock_instance.get.return_value.raise_for_status = lambda: None
        mock_client.return_value.__aenter__.return_value = mock_instance
        
        result = await oauth_handler.get_user_info("test-access-token")
        
        assert result == mock_response

