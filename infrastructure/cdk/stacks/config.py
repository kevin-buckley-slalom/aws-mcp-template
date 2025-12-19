"""Configuration management for CDK stacks."""

from typing import Dict, Any
from enum import Enum


class DeploymentMode(Enum):
    """Deployment mode for compute resources."""
    FARGATE = "fargate"
    LAMBDA = "lambda"
    BOTH = "both"


class MCPConfig:
    """Configuration for MCP infrastructure deployment."""

    def __init__(
        self,
        environment: str = "development",
        deployment_mode: DeploymentMode = DeploymentMode.FARGATE,
        vpc_cidr: str = "10.0.0.0/16",
        enable_nat_gateway: bool = True,
        enable_waf: bool = True,
        enable_cloudwatch_logs: bool = True,
        session_ttl_hours: int = 24,
    ):
        self.environment = environment
        self.deployment_mode = deployment_mode
        self.vpc_cidr = vpc_cidr
        self.enable_nat_gateway = enable_nat_gateway
        self.enable_waf = enable_waf
        self.enable_cloudwatch_logs = enable_cloudwatch_logs
        self.session_ttl_hours = session_ttl_hours

    def get_tags(self) -> Dict[str, str]:
        """Get common tags for all resources."""
        return {
            "Project": "AWS-MCP-Server",
            "Environment": self.environment,
            "ManagedBy": "CDK",
        }

    def is_production(self) -> bool:
        """Check if this is a production environment."""
        return self.environment.lower() == "production"

    def get_fargate_config(self) -> Dict[str, Any]:
        """Get Fargate-specific configuration."""
        return {
            "cpu": 512 if not self.is_production() else 1024,
            "memory_limit_mib": 1024 if not self.is_production() else 2048,
            "desired_count": 1 if not self.is_production() else 2,
            "max_capacity": 2 if not self.is_production() else 10,
            "min_capacity": 1,
        }

    def get_lambda_config(self) -> Dict[str, Any]:
        """Get Lambda-specific configuration."""
        return {
            "memory_size": 512 if not self.is_production() else 1024,
            "timeout_seconds": 30 if not self.is_production() else 60,
            "reserved_concurrent_executions": None if not self.is_production() else 10,
        }

    def should_deploy_fargate(self) -> bool:
        """Check if Fargate resources should be deployed."""
        return self.deployment_mode in [DeploymentMode.FARGATE, DeploymentMode.BOTH]

    def should_deploy_lambda(self) -> bool:
        """Check if Lambda resources should be deployed."""
        return self.deployment_mode in [DeploymentMode.LAMBDA, DeploymentMode.BOTH]

    @classmethod
    def from_env(cls, environment: str = "development") -> "MCPConfig":
        """Create configuration from environment string."""
        is_prod = environment.lower() == "production"
        
        return cls(
            environment=environment,
            deployment_mode=DeploymentMode.FARGATE,
            vpc_cidr="10.0.0.0/16",
            enable_nat_gateway=True,
            enable_waf=is_prod,
            enable_cloudwatch_logs=True,
            session_ttl_hours=24,
        )

