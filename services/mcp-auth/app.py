"""Main FastAPI application for MCP Auth Service."""

import sys
import os
import logging
import secrets
from typing import Optional
from fastapi import FastAPI, HTTPException, Query, Request, Depends
from fastapi.responses import RedirectResponse, JSONResponse
from fastapi.middleware.cors import CORSMiddleware
from contextlib import asynccontextmanager

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from services.shared.config import Config, setup_logging
from services.shared.auth_utils import TokenValidator
from auth.oauth_handler import OAuthHandler
from auth.session_manager import AuthSessionManager
from auth.token_validator import TokenValidationMiddleware

logger = logging.getLogger(__name__)

config = Config()
token_validator = None
oauth_handler = None
session_manager = None
token_middleware = None


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Lifecycle management for the application."""
    global token_validator, oauth_handler, session_manager, token_middleware
    
    setup_logging(config)
    logger.info("Starting MCP Auth Service")
    logger.info(f"Environment: {config.environment}")
    
    cognito_config = config.get_cognito_config()
    token_validator = TokenValidator(
        region=cognito_config["region"],
        user_pool_id=cognito_config["user_pool_id"],
        client_id=cognito_config["client_id"],
    )
    
    oauth_handler = OAuthHandler(
        cognito_domain=cognito_config["domain"],
        client_id=cognito_config["client_id"],
        redirect_uri=config.callback_url,
        region=cognito_config["region"],
    )
    
    session_manager = AuthSessionManager(
        table_name=config.dynamodb_sessions_table,
        ttl_hours=config.session_ttl_hours,
    )
    
    token_middleware = TokenValidationMiddleware(token_validator)
    
    logger.info("MCP Auth Service initialized successfully")
    
    yield
    
    logger.info("Shutting down MCP Auth Service")


app = FastAPI(
    title="MCP Auth Service",
    description="OAuth2 authentication service for MCP servers using Amazon Cognito",
    version="1.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/health")
async def health_check():
    """Health check endpoint."""
    return {
        "status": "healthy",
        "service": "mcp-auth",
        "version": "1.0.0",
    }


@app.get("/auth/login")
async def login(request: Request):
    """Initiate OAuth2 login flow."""
    try:
        state = oauth_handler.generate_state()
        
        request.session = request.session if hasattr(request, "session") else {}
        request.session["oauth_state"] = state
        
        auth_url = oauth_handler.build_authorization_url(state)
        
        logger.info("Redirecting to Cognito for authentication")
        return RedirectResponse(url=auth_url)
    except Exception as e:
        logger.error(f"Error initiating login: {e}")
        raise HTTPException(status_code=500, detail="Failed to initiate login")


@app.get("/auth/callback")
async def oauth_callback(
    code: Optional[str] = Query(None),
    state: Optional[str] = Query(None),
    error: Optional[str] = Query(None),
    request: Request = None,
):
    """Handle OAuth2 callback from Cognito."""
    if error:
        logger.warning(f"OAuth error: {error}")
        raise HTTPException(status_code=400, detail=f"OAuth error: {error}")
    
    if not code or not state:
        logger.warning("Missing code or state in callback")
        raise HTTPException(status_code=400, detail="Missing code or state parameter")
    
    try:
        tokens = await oauth_handler.exchange_code_for_tokens(code)
        
        id_token = tokens.get("id_token")
        claims = token_validator.validate_token(id_token)
        user_info = token_validator.extract_user_info(claims)
        
        session_id = secrets.token_urlsafe(32)
        session_manager.create_session(
            session_id=session_id,
            user_id=user_info["user_id"],
            access_token=tokens.get("access_token"),
            refresh_token=tokens.get("refresh_token"),
            id_token=id_token,
            expires_in=tokens.get("expires_in", 3600),
        )
        
        logger.info(f"User authenticated successfully: {user_info['user_id']}")
        
        return JSONResponse(
            content={
                "session_id": session_id,
                "user": user_info,
                "expires_in": tokens.get("expires_in", 3600),
            }
        )
    except Exception as e:
        logger.error(f"Error in OAuth callback: {e}")
        raise HTTPException(status_code=500, detail="Authentication failed")


@app.post("/auth/refresh")
async def refresh_token(
    session_id: str,
):
    """Refresh access token using refresh token."""
    try:
        session = session_manager.get_session(session_id)
        if not session:
            raise HTTPException(status_code=404, detail="Session not found")
        
        refresh_token = session.get("refresh_token")
        if not refresh_token:
            raise HTTPException(status_code=400, detail="No refresh token available")
        
        tokens = await oauth_handler.refresh_access_token(refresh_token)
        
        session_manager.update_session(
            session_id=session_id,
            access_token=tokens.get("access_token"),
            id_token=tokens.get("id_token"),
            expires_in=tokens.get("expires_in", 3600),
        )
        
        logger.info(f"Token refreshed for session: {session_id}")
        
        return JSONResponse(
            content={
                "access_token": tokens.get("access_token"),
                "id_token": tokens.get("id_token"),
                "expires_in": tokens.get("expires_in", 3600),
            }
        )
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error refreshing token: {e}")
        raise HTTPException(status_code=500, detail="Failed to refresh token")


@app.post("/auth/logout")
async def logout(session_id: str):
    """Logout and invalidate session."""
    try:
        session = session_manager.get_session(session_id)
        if not session:
            raise HTTPException(status_code=404, detail="Session not found")
        
        access_token = session.get("access_token")
        if access_token:
            try:
                await oauth_handler.revoke_token(access_token)
            except Exception as e:
                logger.warning(f"Failed to revoke token: {e}")
        
        session_manager.delete_session(session_id)
        
        logger.info(f"User logged out: {session_id}")
        
        return JSONResponse(content={"message": "Logged out successfully"})
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error during logout: {e}")
        raise HTTPException(status_code=500, detail="Logout failed")


@app.get("/auth/validate")
async def validate_session(session_id: str):
    """Validate a session."""
    try:
        session = session_manager.get_session_with_user_info(session_id)
        if not session:
            raise HTTPException(status_code=404, detail="Session not found or expired")
        
        return JSONResponse(content={"valid": True, "session": session})
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error validating session: {e}")
        raise HTTPException(status_code=500, detail="Session validation failed")


@app.get("/auth/user")
async def get_user_info(claims: dict = Depends(token_middleware)):
    """Get current user information from token."""
    try:
        user_info = token_validator.extract_user_info(claims)
        return JSONResponse(content={"user": user_info})
    except Exception as e:
        logger.error(f"Error getting user info: {e}")
        raise HTTPException(status_code=500, detail="Failed to get user info")


if __name__ == "__main__":
    import uvicorn
    
    uvicorn.run(
        "app:app",
        host="0.0.0.0",
        port=8080,
        reload=config.environment != "production",
        log_level=config.log_level.lower(),
    )

