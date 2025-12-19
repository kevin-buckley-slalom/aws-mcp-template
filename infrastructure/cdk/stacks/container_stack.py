"""Container stack for ECR, ECS Fargate, and ALB."""

from aws_cdk import (
    Stack,
    Duration,
    aws_ec2 as ec2,
    aws_ecr as ecr,
    aws_ecs as ecs,
    aws_ecs_patterns as ecs_patterns,
    aws_elasticloadbalancingv2 as elbv2,
    aws_iam as iam,
    aws_logs as logs,
    aws_certificatemanager as acm,
    RemovalPolicy,
    Tags,
    CfnOutput,
)
from constructs import Construct
from .config import MCPConfig
from .network_stack import NetworkStack
from .storage_stack import StorageStack
from .cognito_stack import CognitoStack


class ContainerStack(Stack):
    """Stack for container-based compute (ECR, ECS Fargate, ALB)."""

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

        if not config.should_deploy_fargate():
            return

        self.auth_repository = ecr.Repository(
            self,
            "AuthServiceRepository",
            repository_name=f"mcp-auth-service-{config.environment}",
            removal_policy=RemovalPolicy.RETAIN if config.is_production() else RemovalPolicy.DESTROY,
            image_scan_on_push=True,
        )

        self.server_repository = ecr.Repository(
            self,
            "ServerRepository",
            repository_name=f"mcp-server-{config.environment}",
            removal_policy=RemovalPolicy.RETAIN if config.is_production() else RemovalPolicy.DESTROY,
            image_scan_on_push=True,
        )

        self.cluster = ecs.Cluster(
            self,
            "MCPCluster",
            cluster_name=f"mcp-cluster-{config.environment}",
            vpc=network_stack.vpc,
            container_insights=config.is_production(),
        )

        self.task_role = iam.Role(
            self,
            "TaskRole",
            assumed_by=iam.ServicePrincipal("ecs-tasks.amazonaws.com"),
            description="IAM role for MCP ECS tasks",
        )

        storage_stack.sessions_table.grant_read_write_data(self.task_role)
        storage_stack.secrets.grant_read(self.task_role)
        
        self.task_role.add_to_policy(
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

        self.task_role.add_to_policy(
            iam.PolicyStatement(
                actions=[
                    "cognito-idp:GetUser",
                    "cognito-idp:InitiateAuth",
                    "cognito-idp:RespondToAuthChallenge",
                ],
                resources=[cognito_stack.user_pool.user_pool_arn],
            )
        )

        self.execution_role = iam.Role(
            self,
            "ExecutionRole",
            assumed_by=iam.ServicePrincipal("ecs-tasks.amazonaws.com"),
            managed_policies=[
                iam.ManagedPolicy.from_aws_managed_policy_name(
                    "service-role/AmazonECSTaskExecutionRolePolicy"
                ),
            ],
        )

        fargate_config = config.get_fargate_config()

        self.auth_service = ecs_patterns.ApplicationLoadBalancedFargateService(
            self,
            "AuthService",
            cluster=self.cluster,
            cpu=fargate_config["cpu"],
            memory_limit_mib=fargate_config["memory_limit_mib"],
            desired_count=fargate_config["desired_count"],
            task_image_options=ecs_patterns.ApplicationLoadBalancedTaskImageOptions(
                image=ecs.ContainerImage.from_ecr_repository(self.auth_repository, tag="latest"),
                container_port=8080,
                task_role=self.task_role,
                execution_role=self.execution_role,
                environment={
                    "ENVIRONMENT": config.environment,
                    "AWS_REGION": self.region,
                    "COGNITO_USER_POOL_ID": cognito_stack.user_pool.user_pool_id,
                    "COGNITO_CLIENT_ID": cognito_stack.user_pool_client.user_pool_client_id,
                    "COGNITO_DOMAIN": cognito_stack.user_pool_domain.domain_name,
                    "DYNAMODB_SESSIONS_TABLE": storage_stack.sessions_table.table_name,
                    "PARAMETER_PREFIX": f"/mcp/{config.environment}",
                    "SECRETS_NAME": storage_stack.secrets.secret_name,
                },
                log_driver=ecs.LogDrivers.aws_logs(
                    stream_prefix="auth-service",
                    log_retention=logs.RetentionDays.ONE_WEEK if not config.is_production() else logs.RetentionDays.ONE_MONTH,
                ),
            ),
            public_load_balancer=True,
            security_groups=[network_stack.auth_service_security_group],
            task_subnets=ec2.SubnetSelection(subnet_type=ec2.SubnetType.PRIVATE_WITH_EGRESS),
        )

        self.auth_service.target_group.configure_health_check(
            path="/health",
            interval=Duration.seconds(30),
            timeout=Duration.seconds(5),
            healthy_threshold_count=2,
            unhealthy_threshold_count=3,
        )

        self.mcp_server_service = ecs_patterns.ApplicationLoadBalancedFargateService(
            self,
            "MCPServerService",
            cluster=self.cluster,
            cpu=fargate_config["cpu"],
            memory_limit_mib=fargate_config["memory_limit_mib"],
            desired_count=fargate_config["desired_count"],
            task_image_options=ecs_patterns.ApplicationLoadBalancedTaskImageOptions(
                image=ecs.ContainerImage.from_ecr_repository(self.server_repository, tag="latest"),
                container_port=8080,
                task_role=self.task_role,
                execution_role=self.execution_role,
                environment={
                    "ENVIRONMENT": config.environment,
                    "AWS_REGION": self.region,
                    "PARAMETER_PREFIX": f"/mcp/{config.environment}",
                },
                log_driver=ecs.LogDrivers.aws_logs(
                    stream_prefix="mcp-server",
                    log_retention=logs.RetentionDays.ONE_WEEK if not config.is_production() else logs.RetentionDays.ONE_MONTH,
                ),
            ),
            public_load_balancer=True,
            security_groups=[network_stack.mcp_server_security_group],
            task_subnets=ec2.SubnetSelection(subnet_type=ec2.SubnetType.PRIVATE_WITH_EGRESS),
        )

        scaling = self.auth_service.service.auto_scale_task_count(
            min_capacity=fargate_config["min_capacity"],
            max_capacity=fargate_config["max_capacity"],
        )
        
        scaling.scale_on_cpu_utilization(
            "CpuScaling",
            target_utilization_percent=70,
            scale_in_cooldown=Duration.seconds(60),
            scale_out_cooldown=Duration.seconds(60),
        )

        server_scaling = self.mcp_server_service.service.auto_scale_task_count(
            min_capacity=fargate_config["min_capacity"],
            max_capacity=fargate_config["max_capacity"],
        )
        
        server_scaling.scale_on_cpu_utilization(
            "ServerCpuScaling",
            target_utilization_percent=70,
            scale_in_cooldown=Duration.seconds(60),
            scale_out_cooldown=Duration.seconds(60),
        )

        CfnOutput(
            self,
            "AuthServiceURL",
            value=f"http://{self.auth_service.load_balancer.load_balancer_dns_name}",
            description="Auth Service Load Balancer URL",
            export_name=f"MCPAuthServiceURL-{config.environment}",
        )

        CfnOutput(
            self,
            "MCPServerURL",
            value=f"http://{self.mcp_server_service.load_balancer.load_balancer_dns_name}",
            description="MCP Server Load Balancer URL",
            export_name=f"MCPServerURL-{config.environment}",
        )

        CfnOutput(
            self,
            "AuthRepositoryUri",
            value=self.auth_repository.repository_uri,
            description="Auth Service ECR Repository URI",
            export_name=f"MCPAuthRepositoryUri-{config.environment}",
        )

        CfnOutput(
            self,
            "ServerRepositoryUri",
            value=self.server_repository.repository_uri,
            description="MCP Server ECR Repository URI",
            export_name=f"MCPServerRepositoryUri-{config.environment}",
        )

        for key, value in config.get_tags().items():
            Tags.of(self).add(key, value)

