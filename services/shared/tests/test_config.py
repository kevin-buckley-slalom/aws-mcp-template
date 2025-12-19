"""Tests for config module."""

import pytest
import os
from services.shared.config import Config, setup_logging


def test_config_default_values():
    """Test default configuration values."""
    config = Config()
    
    assert config.environment == "development"
    assert config.aws_region == "us-east-1"
    assert config.log_level == "INFO"
    assert config.session_ttl_hours == 24


def test_config_from_environment(monkeypatch):
    """Test configuration from environment variables."""
    monkeypatch.setenv("ENVIRONMENT", "production")
    monkeypatch.setenv("AWS_REGION", "us-west-2")
    monkeypatch.setenv("LOG_LEVEL", "DEBUG")
    monkeypatch.setenv("SESSION_TTL_HOURS", "48")
    
    config = Config()
    
    assert config.environment == "production"
    assert config.aws_region == "us-west-2"
    assert config.log_level == "DEBUG"
    assert config.session_ttl_hours == 48


def test_get_cognito_config():
    """Test get_cognito_config method."""
    config = Config()
    cognito_config = config.get_cognito_config()
    
    assert "user_pool_id" in cognito_config
    assert "client_id" in cognito_config
    assert "domain" in cognito_config
    assert "region" in cognito_config


def test_get_dynamodb_config():
    """Test get_dynamodb_config method."""
    config = Config()
    dynamodb_config = config.get_dynamodb_config()
    
    assert "table_name" in dynamodb_config
    assert "region" in dynamodb_config


def test_get_auth_config():
    """Test get_auth_config method."""
    config = Config()
    auth_config = config.get_auth_config()
    
    assert "callback_url" in auth_config
    assert "auth_service_url" in auth_config
    assert "session_ttl_hours" in auth_config


def test_is_production():
    """Test is_production method."""
    config = Config()
    assert not config.is_production()
    
    config.environment = "production"
    assert config.is_production()


def test_config_repr():
    """Test config string representation."""
    config = Config()
    repr_str = repr(config)
    
    assert "environment" in repr_str
    assert "aws_region" in repr_str

