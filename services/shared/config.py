"""Configuration management for MCP services."""

import os
from typing import Optional, Dict, Any
import json
import logging

logger = logging.getLogger(__name__)


class Config:
    """Central configuration management with environment and AWS Parameter Store support."""

    def __init__(self):
        self.environment = os.getenv("ENVIRONMENT", "development")
        self.aws_region = os.getenv("AWS_REGION", "us-east-1")
        self.log_level = os.getenv("LOG_LEVEL", "INFO")
        
        self.cognito_user_pool_id = os.getenv("COGNITO_USER_POOL_ID", "")
        self.cognito_client_id = os.getenv("COGNITO_CLIENT_ID", "")
        self.cognito_domain = os.getenv("COGNITO_DOMAIN", "")
        
        self.dynamodb_sessions_table = os.getenv("DYNAMODB_SESSIONS_TABLE", "mcp-sessions")
        
        self.auth_service_url = os.getenv("AUTH_SERVICE_URL", "")
        self.callback_url = os.getenv("CALLBACK_URL", "")
        
        self.session_ttl_hours = int(os.getenv("SESSION_TTL_HOURS", "24"))
        
        self.secrets_name = os.getenv("SECRETS_NAME", "mcp-secrets")
        self.parameter_prefix = os.getenv("PARAMETER_PREFIX", "/mcp")

    def get_cognito_config(self) -> Dict[str, str]:
        """Get Cognito configuration."""
        return {
            "user_pool_id": self.cognito_user_pool_id,
            "client_id": self.cognito_client_id,
            "domain": self.cognito_domain,
            "region": self.aws_region,
        }

    def get_dynamodb_config(self) -> Dict[str, str]:
        """Get DynamoDB configuration."""
        return {
            "table_name": self.dynamodb_sessions_table,
            "region": self.aws_region,
        }

    def get_auth_config(self) -> Dict[str, Any]:
        """Get authentication configuration."""
        return {
            "callback_url": self.callback_url,
            "auth_service_url": self.auth_service_url,
            "session_ttl_hours": self.session_ttl_hours,
        }

    def is_production(self) -> bool:
        """Check if running in production environment."""
        return self.environment.lower() == "production"

    def __repr__(self) -> str:
        safe_config = {
            "environment": self.environment,
            "aws_region": self.aws_region,
            "log_level": self.log_level,
        }
        return f"Config({json.dumps(safe_config, indent=2)})"


def setup_logging(config: Optional[Config] = None) -> None:
    """Configure logging for the application."""
    if config is None:
        config = Config()
    
    log_level = getattr(logging, config.log_level.upper(), logging.INFO)
    
    logging.basicConfig(
        level=log_level,
        format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
    )
    
    logging.getLogger("boto3").setLevel(logging.WARNING)
    logging.getLogger("botocore").setLevel(logging.WARNING)
    logging.getLogger("urllib3").setLevel(logging.WARNING)


config = Config()

