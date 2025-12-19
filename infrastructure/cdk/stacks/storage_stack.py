"""Storage stack for DynamoDB, Secrets Manager, and Parameter Store."""

from aws_cdk import (
    Stack,
    RemovalPolicy,
    Duration,
    aws_dynamodb as dynamodb,
    aws_secretsmanager as secretsmanager,
    aws_ssm as ssm,
    Tags,
    CfnOutput,
)
from constructs import Construct
from .config import MCPConfig
import json


class StorageStack(Stack):
    """Stack for storage resources (DynamoDB, Secrets Manager, Parameter Store)."""

    def __init__(
        self,
        scope: Construct,
        construct_id: str,
        config: MCPConfig,
        **kwargs,
    ) -> None:
        super().__init__(scope, construct_id, **kwargs)

        self.config = config

        self.sessions_table = dynamodb.Table(
            self,
            "SessionsTable",
            table_name=f"mcp-sessions-{config.environment}",
            partition_key=dynamodb.Attribute(
                name="session_id",
                type=dynamodb.AttributeType.STRING,
            ),
            billing_mode=dynamodb.BillingMode.PAY_PER_REQUEST,
            time_to_live_attribute="ttl",
            removal_policy=RemovalPolicy.RETAIN if config.is_production() else RemovalPolicy.DESTROY,
            point_in_time_recovery=config.is_production(),
            encryption=dynamodb.TableEncryption.AWS_MANAGED,
        )

        self.sessions_table.add_global_secondary_index(
            index_name="UserIdIndex",
            partition_key=dynamodb.Attribute(
                name="user_id",
                type=dynamodb.AttributeType.STRING,
            ),
            projection_type=dynamodb.ProjectionType.ALL,
        )

        self.secrets = secretsmanager.Secret(
            self,
            "MCPSecrets",
            secret_name=f"mcp-secrets-{config.environment}",
            description="Secrets for MCP services",
            generate_secret_string=secretsmanager.SecretStringGenerator(
                secret_string_template=json.dumps({"placeholder": "value"}),
                generate_string_key="api_key",
            ),
            removal_policy=RemovalPolicy.RETAIN if config.is_production() else RemovalPolicy.DESTROY,
        )

        self.param_environment = ssm.StringParameter(
            self,
            "EnvironmentParameter",
            parameter_name=f"/mcp/{config.environment}/environment",
            string_value=config.environment,
            description="Environment name",
            tier=ssm.ParameterTier.STANDARD,
        )

        self.param_log_level = ssm.StringParameter(
            self,
            "LogLevelParameter",
            parameter_name=f"/mcp/{config.environment}/log-level",
            string_value="INFO" if not config.is_production() else "WARNING",
            description="Log level for services",
            tier=ssm.ParameterTier.STANDARD,
        )

        self.param_session_ttl = ssm.StringParameter(
            self,
            "SessionTTLParameter",
            parameter_name=f"/mcp/{config.environment}/session-ttl-hours",
            string_value=str(config.session_ttl_hours),
            description="Session TTL in hours",
            tier=ssm.ParameterTier.STANDARD,
        )

        CfnOutput(
            self,
            "SessionsTableName",
            value=self.sessions_table.table_name,
            description="DynamoDB Sessions Table Name",
            export_name=f"MCPSessionsTableName-{config.environment}",
        )

        CfnOutput(
            self,
            "SessionsTableArn",
            value=self.sessions_table.table_arn,
            description="DynamoDB Sessions Table ARN",
            export_name=f"MCPSessionsTableArn-{config.environment}",
        )

        CfnOutput(
            self,
            "SecretsArn",
            value=self.secrets.secret_arn,
            description="Secrets Manager ARN",
            export_name=f"MCPSecretsArn-{config.environment}",
        )

        for key, value in config.get_tags().items():
            Tags.of(self).add(key, value)

