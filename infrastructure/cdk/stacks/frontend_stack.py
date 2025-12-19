"""Frontend stack for CloudFront and WAF."""

from aws_cdk import (
    Stack,
    Duration,
    aws_cloudfront as cloudfront,
    aws_cloudfront_origins as origins,
    aws_wafv2 as wafv2,
    aws_elasticloadbalancingv2 as elbv2,
    RemovalPolicy,
    Tags,
    CfnOutput,
)
from constructs import Construct
from .config import MCPConfig
from .container_stack import ContainerStack
from .lambda_stack import LambdaStack


class FrontendStack(Stack):
    """Stack for CloudFront distribution and WAF."""

    def __init__(
        self,
        scope: Construct,
        construct_id: str,
        config: MCPConfig,
        container_stack: ContainerStack = None,
        lambda_stack: LambdaStack = None,
        **kwargs,
    ) -> None:
        super().__init__(scope, construct_id, **kwargs)

        self.config = config

        if config.enable_waf:
            self.web_acl = wafv2.CfnWebACL(
                self,
                "MCPWAF",
                scope="CLOUDFRONT",
                default_action=wafv2.CfnWebACL.DefaultActionProperty(allow={}),
                visibility_config=wafv2.CfnWebACL.VisibilityConfigProperty(
                    cloud_watch_metrics_enabled=True,
                    metric_name=f"mcp-waf-{config.environment}",
                    sampled_requests_enabled=True,
                ),
                rules=[
                    wafv2.CfnWebACL.RuleProperty(
                        name="AWSManagedRulesCommonRuleSet",
                        priority=1,
                        statement=wafv2.CfnWebACL.StatementProperty(
                            managed_rule_group_statement=wafv2.CfnWebACL.ManagedRuleGroupStatementProperty(
                                vendor_name="AWS",
                                name="AWSManagedRulesCommonRuleSet",
                            ),
                        ),
                        override_action=wafv2.CfnWebACL.OverrideActionProperty(none={}),
                        visibility_config=wafv2.CfnWebACL.VisibilityConfigProperty(
                            cloud_watch_metrics_enabled=True,
                            metric_name="AWSManagedRulesCommonRuleSetMetric",
                            sampled_requests_enabled=True,
                        ),
                    ),
                    wafv2.CfnWebACL.RuleProperty(
                        name="AWSManagedRulesKnownBadInputsRuleSet",
                        priority=2,
                        statement=wafv2.CfnWebACL.StatementProperty(
                            managed_rule_group_statement=wafv2.CfnWebACL.ManagedRuleGroupStatementProperty(
                                vendor_name="AWS",
                                name="AWSManagedRulesKnownBadInputsRuleSet",
                            ),
                        ),
                        override_action=wafv2.CfnWebACL.OverrideActionProperty(none={}),
                        visibility_config=wafv2.CfnWebACL.VisibilityConfigProperty(
                            cloud_watch_metrics_enabled=True,
                            metric_name="AWSManagedRulesKnownBadInputsRuleSetMetric",
                            sampled_requests_enabled=True,
                        ),
                    ),
                    wafv2.CfnWebACL.RuleProperty(
                        name="RateLimitRule",
                        priority=3,
                        statement=wafv2.CfnWebACL.StatementProperty(
                            rate_based_statement=wafv2.CfnWebACL.RateBasedStatementProperty(
                                limit=2000 if config.is_production() else 5000,
                                aggregate_key_type="IP",
                            ),
                        ),
                        action=wafv2.CfnWebACL.RuleActionProperty(block={}),
                        visibility_config=wafv2.CfnWebACL.VisibilityConfigProperty(
                            cloud_watch_metrics_enabled=True,
                            metric_name="RateLimitRuleMetric",
                            sampled_requests_enabled=True,
                        ),
                    ),
                ],
            )

        if config.should_deploy_fargate() and container_stack:
            auth_origin = origins.LoadBalancerV2Origin(
                container_stack.auth_service.load_balancer,
                protocol_policy=cloudfront.OriginProtocolPolicy.HTTP_ONLY,
            )
            
            server_origin = origins.LoadBalancerV2Origin(
                container_stack.mcp_server_service.load_balancer,
                protocol_policy=cloudfront.OriginProtocolPolicy.HTTP_ONLY,
            )

            self.auth_distribution = cloudfront.Distribution(
                self,
                "AuthDistribution",
                default_behavior=cloudfront.BehaviorOptions(
                    origin=auth_origin,
                    viewer_protocol_policy=cloudfront.ViewerProtocolPolicy.REDIRECT_TO_HTTPS,
                    allowed_methods=cloudfront.AllowedMethods.ALLOW_ALL,
                    cache_policy=cloudfront.CachePolicy.CACHING_DISABLED,
                    origin_request_policy=cloudfront.OriginRequestPolicy.ALL_VIEWER,
                ),
                web_acl_id=self.web_acl.attr_arn if config.enable_waf else None,
                price_class=cloudfront.PriceClass.PRICE_CLASS_100,
                enable_logging=config.is_production(),
            )

            self.server_distribution = cloudfront.Distribution(
                self,
                "ServerDistribution",
                default_behavior=cloudfront.BehaviorOptions(
                    origin=server_origin,
                    viewer_protocol_policy=cloudfront.ViewerProtocolPolicy.REDIRECT_TO_HTTPS,
                    allowed_methods=cloudfront.AllowedMethods.ALLOW_ALL,
                    cache_policy=cloudfront.CachePolicy.CACHING_DISABLED,
                    origin_request_policy=cloudfront.OriginRequestPolicy.ALL_VIEWER,
                ),
                web_acl_id=self.web_acl.attr_arn if config.enable_waf else None,
                price_class=cloudfront.PriceClass.PRICE_CLASS_100,
                enable_logging=config.is_production(),
            )

            CfnOutput(
                self,
                "AuthDistributionDomain",
                value=self.auth_distribution.distribution_domain_name,
                description="Auth Service CloudFront Distribution Domain",
                export_name=f"MCPAuthDistributionDomain-{config.environment}",
            )

            CfnOutput(
                self,
                "ServerDistributionDomain",
                value=self.server_distribution.distribution_domain_name,
                description="MCP Server CloudFront Distribution Domain",
                export_name=f"MCPServerDistributionDomain-{config.environment}",
            )

        if config.should_deploy_lambda() and lambda_stack:
            auth_api_origin = origins.RestApiOrigin(lambda_stack.auth_api)
            server_api_origin = origins.RestApiOrigin(lambda_stack.server_api)

            self.auth_lambda_distribution = cloudfront.Distribution(
                self,
                "AuthLambdaDistribution",
                default_behavior=cloudfront.BehaviorOptions(
                    origin=auth_api_origin,
                    viewer_protocol_policy=cloudfront.ViewerProtocolPolicy.REDIRECT_TO_HTTPS,
                    allowed_methods=cloudfront.AllowedMethods.ALLOW_ALL,
                    cache_policy=cloudfront.CachePolicy.CACHING_DISABLED,
                    origin_request_policy=cloudfront.OriginRequestPolicy.ALL_VIEWER,
                ),
                web_acl_id=self.web_acl.attr_arn if config.enable_waf else None,
                price_class=cloudfront.PriceClass.PRICE_CLASS_100,
                enable_logging=config.is_production(),
            )

            self.server_lambda_distribution = cloudfront.Distribution(
                self,
                "ServerLambdaDistribution",
                default_behavior=cloudfront.BehaviorOptions(
                    origin=server_api_origin,
                    viewer_protocol_policy=cloudfront.ViewerProtocolPolicy.REDIRECT_TO_HTTPS,
                    allowed_methods=cloudfront.AllowedMethods.ALLOW_ALL,
                    cache_policy=cloudfront.CachePolicy.CACHING_DISABLED,
                    origin_request_policy=cloudfront.OriginRequestPolicy.ALL_VIEWER,
                ),
                web_acl_id=self.web_acl.attr_arn if config.enable_waf else None,
                price_class=cloudfront.PriceClass.PRICE_CLASS_100,
                enable_logging=config.is_production(),
            )

            CfnOutput(
                self,
                "AuthLambdaDistributionDomain",
                value=self.auth_lambda_distribution.distribution_domain_name,
                description="Auth Lambda Service CloudFront Distribution Domain",
                export_name=f"MCPAuthLambdaDistributionDomain-{config.environment}",
            )

            CfnOutput(
                self,
                "ServerLambdaDistributionDomain",
                value=self.server_lambda_distribution.distribution_domain_name,
                description="MCP Server Lambda CloudFront Distribution Domain",
                export_name=f"MCPServerLambdaDistributionDomain-{config.environment}",
            )

        if config.enable_waf:
            CfnOutput(
                self,
                "WebACLArn",
                value=self.web_acl.attr_arn,
                description="WAF Web ACL ARN",
                export_name=f"MCPWebACLArn-{config.environment}",
            )

        for key, value in config.get_tags().items():
            Tags.of(self).add(key, value)

