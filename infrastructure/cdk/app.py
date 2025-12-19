#!/usr/bin/env python3
"""CDK app for AWS MCP infrastructure."""

import os
from aws_cdk import App, Environment
from stacks.config import MCPConfig, DeploymentMode
from stacks.network_stack import NetworkStack
from stacks.cognito_stack import CognitoStack
from stacks.storage_stack import StorageStack
from stacks.container_stack import ContainerStack
from stacks.lambda_stack import LambdaStack
from stacks.frontend_stack import FrontendStack

app = App()

environment = app.node.try_get_context("environment") or os.getenv("ENVIRONMENT", "development")
deployment_mode_str = app.node.try_get_context("deployment_mode") or os.getenv("DEPLOYMENT_MODE", "fargate")

deployment_mode = DeploymentMode.FARGATE
if deployment_mode_str.lower() == "lambda":
    deployment_mode = DeploymentMode.LAMBDA
elif deployment_mode_str.lower() == "both":
    deployment_mode = DeploymentMode.BOTH

config = MCPConfig(
    environment=environment,
    deployment_mode=deployment_mode,
)

env = Environment(
    account=os.getenv("CDK_DEFAULT_ACCOUNT"),
    region=os.getenv("CDK_DEFAULT_REGION", "us-east-1"),
)

network_stack = NetworkStack(
    app,
    f"MCPNetworkStack-{environment}",
    config=config,
    env=env,
)

storage_stack = StorageStack(
    app,
    f"MCPStorageStack-{environment}",
    config=config,
    env=env,
)

callback_urls = [
    "http://localhost:3000/callback",
    "https://localhost:3000/callback",
]

cognito_stack = CognitoStack(
    app,
    f"MCPCognitoStack-{environment}",
    config=config,
    callback_urls=callback_urls,
    env=env,
)

container_stack = None
if config.should_deploy_fargate():
    container_stack = ContainerStack(
        app,
        f"MCPContainerStack-{environment}",
        config=config,
        network_stack=network_stack,
        storage_stack=storage_stack,
        cognito_stack=cognito_stack,
        env=env,
    )

lambda_stack = None
if config.should_deploy_lambda():
    lambda_stack = LambdaStack(
        app,
        f"MCPLambdaStack-{environment}",
        config=config,
        network_stack=network_stack,
        storage_stack=storage_stack,
        cognito_stack=cognito_stack,
        env=env,
    )

frontend_stack = FrontendStack(
    app,
    f"MCPFrontendStack-{environment}",
    config=config,
    container_stack=container_stack,
    lambda_stack=lambda_stack,
    env=env,
)

for stack in [network_stack, storage_stack, cognito_stack]:
    for key, value in config.get_tags().items():
        app.node.default_child.add_metadata(key, value)

app.synth()

