"""Lambda stack for serverless compute."""

from aws_cdk import (
    Stack,
    Duration,
    aws_lambda as lambda_,
    aws_iam as iam,
    aws_apigateway as apigateway,
    aws_logs as logs,
    aws_ec2 as ec2,
    RemovalPolicy,
    Tags,
    CfnOutput,
)
from constructs import Construct
from .config import MCPConfig
from .network_stack import NetworkStack
from .storage_stack import StorageStack
from .cognito_stack import CognitoStack


class LambdaStack(Stack):
    """Stack for Lambda-based serverless compute."""

    def __init__(
        self,
        scope: Construct,
        construct_id: str,
        config: MCPConfig,
        network_stack: NetworkStack,
        storage_stack: StorageStack,
        cognito_stack: CognitoStack,
        **kwargs,
    ) -> None:
        super().__init__(scope, construct_id, **kwargs)

        self.config = config
        self.network_stack = network_stack
        self.storage_stack = storage_stack
        self.cognito_stack = cognito_stack

        if not config.should_deploy_lambda():
            return

        lambda_config = config.get_lambda_config()

        self.lambda_role = iam.Role(
            self,
            "LambdaRole",
            assumed_by=iam.ServicePrincipal("lambda.amazonaws.com"),
            managed_policies=[
                iam.ManagedPolicy.from_aws_managed_policy_name(
                    "service-role/AWSLambdaVPCAccessExecutionRole"
                ),
            ],
        )

        storage_stack.sessions_table.grant_read_write_data(self.lambda_role)
        storage_stack.secrets.grant_read(self.lambda_role)
        
        self.lambda_role.add_to_policy(
            iam.PolicyStatement(
                actions=[
                    "ssm:GetParameter",
                    "ssm:GetParameters",
                    "ssm:GetParametersByPath",
                ],
                resources=[
                    f"arn:aws:ssm:{self.region}:{self.account}:parameter/mcp/{config.environment}/*",
                ],
            )
        )

        self.lambda_role.add_to_policy(
            iam.PolicyStatement(
                actions=[
                    "cognito-idp:GetUser",
                    "cognito-idp:InitiateAuth",
                    "cognito-idp:RespondToAuthChallenge",
                ],
                resources=[cognito_stack.user_pool.user_pool_arn],
            )
        )

        common_environment = {
            "ENVIRONMENT": config.environment,
            "AWS_REGION": self.region,
            "COGNITO_USER_POOL_ID": cognito_stack.user_pool.user_pool_id,
            "COGNITO_CLIENT_ID": cognito_stack.user_pool_client.user_pool_client_id,
            "COGNITO_DOMAIN": cognito_stack.user_pool_domain.domain_name,
            "DYNAMODB_SESSIONS_TABLE": storage_stack.sessions_table.table_name,
            "PARAMETER_PREFIX": f"/mcp/{config.environment}",
            "SECRETS_NAME": storage_stack.secrets.secret_name,
        }

        self.auth_function = lambda_.Function(
            self,
            "AuthFunction",
            function_name=f"mcp-auth-{config.environment}",
            runtime=lambda_.Runtime.PYTHON_3_11,
            handler="lambda_function.lambda_handler",
            code=lambda_.Code.from_asset("../../lambda/mcp_auth_handler"),
            role=self.lambda_role,
            timeout=Duration.seconds(lambda_config["timeout_seconds"]),
            memory_size=lambda_config["memory_size"],
            environment=common_environment,
            vpc=network_stack.vpc,
            vpc_subnets=ec2.SubnetSelection(subnet_type=ec2.SubnetType.PRIVATE_WITH_EGRESS),
            security_groups=[network_stack.auth_service_security_group],
            reserved_concurrent_executions=lambda_config["reserved_concurrent_executions"],
            log_retention=logs.RetentionDays.ONE_WEEK if not config.is_production() else logs.RetentionDays.ONE_MONTH,
        )

        self.server_function = lambda_.Function(
            self,
            "ServerFunction",
            function_name=f"mcp-server-{config.environment}",
            runtime=lambda_.Runtime.PYTHON_3_11,
            handler="lambda_function.lambda_handler",
            code=lambda_.Code.from_asset("../../lambda/mcp_server_handler"),
            role=self.lambda_role,
            timeout=Duration.seconds(lambda_config["timeout_seconds"]),
            memory_size=lambda_config["memory_size"],
            environment=common_environment,
            vpc=network_stack.vpc,
            vpc_subnets=ec2.SubnetSelection(subnet_type=ec2.SubnetType.PRIVATE_WITH_EGRESS),
            security_groups=[network_stack.mcp_server_security_group],
            reserved_concurrent_executions=lambda_config["reserved_concurrent_executions"],
            log_retention=logs.RetentionDays.ONE_WEEK if not config.is_production() else logs.RetentionDays.ONE_MONTH,
        )

        self.auth_api = apigateway.LambdaRestApi(
            self,
            "AuthAPI",
            rest_api_name=f"mcp-auth-api-{config.environment}",
            handler=self.auth_function,
            proxy=True,
            deploy_options=apigateway.StageOptions(
                stage_name=config.environment,
                throttling_rate_limit=100 if not config.is_production() else 1000,
                throttling_burst_limit=200 if not config.is_production() else 2000,
                logging_level=apigateway.MethodLoggingLevel.INFO,
                data_trace_enabled=not config.is_production(),
                metrics_enabled=True,
            ),
        )

        self.server_api = apigateway.LambdaRestApi(
            self,
            "ServerAPI",
            rest_api_name=f"mcp-server-api-{config.environment}",
            handler=self.server_function,
            proxy=True,
            deploy_options=apigateway.StageOptions(
                stage_name=config.environment,
                throttling_rate_limit=100 if not config.is_production() else 1000,
                throttling_burst_limit=200 if not config.is_production() else 2000,
                logging_level=apigateway.MethodLoggingLevel.INFO,
                data_trace_enabled=not config.is_production(),
                metrics_enabled=True,
            ),
        )

        CfnOutput(
            self,
            "AuthFunctionArn",
            value=self.auth_function.function_arn,
            description="Auth Lambda Function ARN",
            export_name=f"MCPAuthFunctionArn-{config.environment}",
        )

        CfnOutput(
            self,
            "ServerFunctionArn",
            value=self.server_function.function_arn,
            description="MCP Server Lambda Function ARN",
            export_name=f"MCPServerFunctionArn-{config.environment}",
        )

        CfnOutput(
            self,
            "AuthAPIUrl",
            value=self.auth_api.url,
            description="Auth API Gateway URL",
            export_name=f"MCPAuthAPIUrl-{config.environment}",
        )

        CfnOutput(
            self,
            "ServerAPIUrl",
            value=self.server_api.url,
            description="MCP Server API Gateway URL",
            export_name=f"MCPServerAPIUrl-{config.environment}",
        )

        for key, value in config.get_tags().items():
            Tags.of(self).add(key, value)

