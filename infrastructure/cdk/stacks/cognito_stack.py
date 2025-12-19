"""Cognito stack for user authentication."""

from aws_cdk import (
    Stack,
    Duration,
    RemovalPolicy,
    aws_cognito as cognito,
    Tags,
    CfnOutput,
)
from constructs import Construct
from .config import MCPConfig


class CognitoStack(Stack):
    """Stack for Amazon Cognito user pool and app client."""

    def __init__(
        self,
        scope: Construct,
        construct_id: str,
        config: MCPConfig,
        callback_urls: list[str],
        **kwargs,
    ) -> None:
        super().__init__(scope, construct_id, **kwargs)

        self.config = config

        self.user_pool = cognito.UserPool(
            self,
            "MCPUserPool",
            user_pool_name=f"mcp-user-pool-{config.environment}",
            self_sign_up_enabled=True,
            sign_in_aliases=cognito.SignInAliases(
                email=True,
                username=True,
            ),
            auto_verify=cognito.AutoVerifiedAttrs(email=True),
            password_policy=cognito.PasswordPolicy(
                min_length=12,
                require_lowercase=True,
                require_uppercase=True,
                require_digits=True,
                require_symbols=True,
            ),
            account_recovery=cognito.AccountRecovery.EMAIL_ONLY,
            removal_policy=RemovalPolicy.RETAIN if config.is_production() else RemovalPolicy.DESTROY,
            mfa=cognito.Mfa.OPTIONAL,
            mfa_second_factor=cognito.MfaSecondFactor(
                sms=True,
                otp=True,
            ),
            standard_attributes=cognito.StandardAttributes(
                email=cognito.StandardAttribute(
                    required=True,
                    mutable=True,
                ),
                fullname=cognito.StandardAttribute(
                    required=False,
                    mutable=True,
                ),
            ),
        )

        self.user_pool_domain = self.user_pool.add_domain(
            "MCPUserPoolDomain",
            cognito_domain=cognito.CognitoDomainOptions(
                domain_prefix=f"mcp-auth-{config.environment}",
            ),
        )

        self.user_pool_client = self.user_pool.add_client(
            "MCPUserPoolClient",
            user_pool_client_name=f"mcp-client-{config.environment}",
            generate_secret=False,
            auth_flows=cognito.AuthFlow(
                user_password=True,
                user_srp=True,
                custom=True,
            ),
            o_auth=cognito.OAuthSettings(
                flows=cognito.OAuthFlows(
                    authorization_code_grant=True,
                    implicit_code_grant=False,
                ),
                scopes=[
                    cognito.OAuthScope.EMAIL,
                    cognito.OAuthScope.OPENID,
                    cognito.OAuthScope.PROFILE,
                ],
                callback_urls=callback_urls,
                logout_urls=callback_urls,
            ),
            access_token_validity=Duration.hours(1),
            id_token_validity=Duration.hours(1),
            refresh_token_validity=Duration.days(30),
            prevent_user_existence_errors=True,
        )

        CfnOutput(
            self,
            "UserPoolId",
            value=self.user_pool.user_pool_id,
            description="Cognito User Pool ID",
            export_name=f"MCPUserPoolId-{config.environment}",
        )

        CfnOutput(
            self,
            "UserPoolClientId",
            value=self.user_pool_client.user_pool_client_id,
            description="Cognito User Pool Client ID",
            export_name=f"MCPUserPoolClientId-{config.environment}",
        )

        CfnOutput(
            self,
            "UserPoolDomain",
            value=self.user_pool_domain.domain_name,
            description="Cognito User Pool Domain",
            export_name=f"MCPUserPoolDomain-{config.environment}",
        )

        for key, value in config.get_tags().items():
            Tags.of(self).add(key, value)

