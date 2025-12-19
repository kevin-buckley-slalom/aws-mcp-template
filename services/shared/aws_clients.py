"""AWS service client management."""

import boto3
from botocore.config import Config as BotoConfig
from typing import Optional
import logging

logger = logging.getLogger(__name__)


class AWSClients:
    """Factory for AWS service clients with singleton pattern."""

    _instance: Optional["AWSClients"] = None
    
    def __new__(cls, region: str = "us-east-1"):
        if cls._instance is None:
            cls._instance = super(AWSClients, cls).__new__(cls)
            cls._instance._initialized = False
        return cls._instance

    def __init__(self, region: str = "us-east-1"):
        if self._initialized:
            return
        
        self.region = region
        self.boto_config = BotoConfig(
            region_name=region,
            retries={"max_attempts": 3, "mode": "adaptive"},
        )
        
        self._dynamodb = None
        self._dynamodb_resource = None
        self._secrets_manager = None
        self._ssm = None
        self._cognito_idp = None
        self._cloudwatch = None
        
        self._initialized = True
        logger.info(f"Initialized AWS clients for region: {region}")

    @property
    def dynamodb(self):
        """Get DynamoDB client."""
        if self._dynamodb is None:
            self._dynamodb = boto3.client(
                "dynamodb",
                config=self.boto_config,
            )
            logger.debug("Created DynamoDB client")
        return self._dynamodb

    @property
    def dynamodb_resource(self):
        """Get DynamoDB resource."""
        if self._dynamodb_resource is None:
            self._dynamodb_resource = boto3.resource(
                "dynamodb",
                region_name=self.region,
            )
            logger.debug("Created DynamoDB resource")
        return self._dynamodb_resource

    @property
    def secrets_manager(self):
        """Get Secrets Manager client."""
        if self._secrets_manager is None:
            self._secrets_manager = boto3.client(
                "secretsmanager",
                config=self.boto_config,
            )
            logger.debug("Created Secrets Manager client")
        return self._secrets_manager

    @property
    def ssm(self):
        """Get Systems Manager (Parameter Store) client."""
        if self._ssm is None:
            self._ssm = boto3.client(
                "ssm",
                config=self.boto_config,
            )
            logger.debug("Created SSM client")
        return self._ssm

    @property
    def cognito_idp(self):
        """Get Cognito Identity Provider client."""
        if self._cognito_idp is None:
            self._cognito_idp = boto3.client(
                "cognito-idp",
                config=self.boto_config,
            )
            logger.debug("Created Cognito IDP client")
        return self._cognito_idp

    @property
    def cloudwatch(self):
        """Get CloudWatch client."""
        if self._cloudwatch is None:
            self._cloudwatch = boto3.client(
                "cloudwatch",
                config=self.boto_config,
            )
            logger.debug("Created CloudWatch client")
        return self._cloudwatch

    def get_secret(self, secret_name: str) -> dict:
        """Retrieve a secret from AWS Secrets Manager."""
        try:
            response = self.secrets_manager.get_secret_value(SecretId=secret_name)
            import json
            return json.loads(response["SecretString"])
        except Exception as e:
            logger.error(f"Error retrieving secret {secret_name}: {e}")
            raise

    def get_parameter(self, parameter_name: str, decrypt: bool = True) -> str:
        """Retrieve a parameter from AWS Parameter Store."""
        try:
            response = self.ssm.get_parameter(
                Name=parameter_name,
                WithDecryption=decrypt,
            )
            return response["Parameter"]["Value"]
        except Exception as e:
            logger.error(f"Error retrieving parameter {parameter_name}: {e}")
            raise

    def get_parameters_by_path(self, path: str, decrypt: bool = True) -> dict:
        """Retrieve multiple parameters by path from Parameter Store."""
        try:
            parameters = {}
            paginator = self.ssm.get_paginator("get_parameters_by_path")
            
            for page in paginator.paginate(
                Path=path,
                Recursive=True,
                WithDecryption=decrypt,
            ):
                for param in page.get("Parameters", []):
                    key = param["Name"].replace(path, "").lstrip("/")
                    parameters[key] = param["Value"]
            
            return parameters
        except Exception as e:
            logger.error(f"Error retrieving parameters by path {path}: {e}")
            raise


def get_clients(region: Optional[str] = None) -> AWSClients:
    """Get or create AWS clients instance."""
    if region is None:
        from services.shared.config import config
        region = config.aws_region
    return AWSClients(region=region)

