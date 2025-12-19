"""Network stack for VPC and networking resources."""

from aws_cdk import (
    Stack,
    aws_ec2 as ec2,
    Tags,
)
from constructs import Construct
from .config import MCPConfig


class NetworkStack(Stack):
    """Stack for VPC and networking infrastructure."""

    def __init__(
        self,
        scope: Construct,
        construct_id: str,
        config: MCPConfig,
        **kwargs,
    ) -> None:
        super().__init__(scope, construct_id, **kwargs)

        self.config = config

        self.vpc = ec2.Vpc(
            self,
            "MCPVPC",
            ip_addresses=ec2.IpAddresses.cidr(config.vpc_cidr),
            max_azs=2,
            nat_gateways=1 if config.enable_nat_gateway else 0,
            subnet_configuration=[
                ec2.SubnetConfiguration(
                    name="Public",
                    subnet_type=ec2.SubnetType.PUBLIC,
                    cidr_mask=24,
                ),
                ec2.SubnetConfiguration(
                    name="Private",
                    subnet_type=ec2.SubnetType.PRIVATE_WITH_EGRESS,
                    cidr_mask=24,
                ),
            ],
            enable_dns_hostnames=True,
            enable_dns_support=True,
        )

        self.alb_security_group = ec2.SecurityGroup(
            self,
            "ALBSecurityGroup",
            vpc=self.vpc,
            description="Security group for Application Load Balancer",
            allow_all_outbound=True,
        )
        
        self.alb_security_group.add_ingress_rule(
            peer=ec2.Peer.any_ipv4(),
            connection=ec2.Port.tcp(443),
            description="Allow HTTPS from anywhere",
        )
        
        self.alb_security_group.add_ingress_rule(
            peer=ec2.Peer.any_ipv4(),
            connection=ec2.Port.tcp(80),
            description="Allow HTTP from anywhere (redirect to HTTPS)",
        )

        self.auth_service_security_group = ec2.SecurityGroup(
            self,
            "AuthServiceSecurityGroup",
            vpc=self.vpc,
            description="Security group for MCP Auth Service",
            allow_all_outbound=True,
        )
        
        self.auth_service_security_group.add_ingress_rule(
            peer=self.alb_security_group,
            connection=ec2.Port.tcp(8080),
            description="Allow traffic from ALB",
        )

        self.mcp_server_security_group = ec2.SecurityGroup(
            self,
            "MCPServerSecurityGroup",
            vpc=self.vpc,
            description="Security group for MCP Server",
            allow_all_outbound=True,
        )
        
        self.mcp_server_security_group.add_ingress_rule(
            peer=self.alb_security_group,
            connection=ec2.Port.tcp(8080),
            description="Allow traffic from ALB",
        )

        self.vpc_endpoint_security_group = ec2.SecurityGroup(
            self,
            "VPCEndpointSecurityGroup",
            vpc=self.vpc,
            description="Security group for VPC endpoints",
            allow_all_outbound=True,
        )
        
        self.vpc_endpoint_security_group.add_ingress_rule(
            peer=ec2.Peer.ipv4(config.vpc_cidr),
            connection=ec2.Port.tcp(443),
            description="Allow HTTPS from VPC",
        )

        self.vpc.add_interface_endpoint(
            "DynamoDBEndpoint",
            service=ec2.InterfaceVpcEndpointAwsService.DYNAMODB,
            security_groups=[self.vpc_endpoint_security_group],
        )

        self.vpc.add_interface_endpoint(
            "SecretsManagerEndpoint",
            service=ec2.InterfaceVpcEndpointAwsService.SECRETS_MANAGER,
            security_groups=[self.vpc_endpoint_security_group],
        )

        self.vpc.add_interface_endpoint(
            "SSMEndpoint",
            service=ec2.InterfaceVpcEndpointAwsService.SSM,
            security_groups=[self.vpc_endpoint_security_group],
        )

        self.vpc.add_interface_endpoint(
            "CloudWatchLogsEndpoint",
            service=ec2.InterfaceVpcEndpointAwsService.CLOUDWATCH_LOGS,
            security_groups=[self.vpc_endpoint_security_group],
        )

        for key, value in config.get_tags().items():
            Tags.of(self).add(key, value)

