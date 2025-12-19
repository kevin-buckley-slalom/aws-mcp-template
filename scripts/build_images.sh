#!/bin/bash
set -e

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_ROOT="$(cd "$SCRIPT_DIR/.." && pwd)"

ENVIRONMENT="${ENVIRONMENT:-development}"
AWS_REGION="${AWS_REGION:-us-east-1}"
AWS_ACCOUNT_ID="${AWS_ACCOUNT_ID:-$(aws sts get-caller-identity --query Account --output text)}"

echo "=========================================="
echo "Building and Pushing Docker Images"
echo "=========================================="
echo "Environment: $ENVIRONMENT"
echo "Region: $AWS_REGION"
echo "Account: $AWS_ACCOUNT_ID"
echo "=========================================="

AUTH_REPO_NAME="mcp-auth-service-${ENVIRONMENT}"
SERVER_REPO_NAME="mcp-server-${ENVIRONMENT}"

AUTH_REPO_URI="${AWS_ACCOUNT_ID}.dkr.ecr.${AWS_REGION}.amazonaws.com/${AUTH_REPO_NAME}"
SERVER_REPO_URI="${AWS_ACCOUNT_ID}.dkr.ecr.${AWS_REGION}.amazonaws.com/${SERVER_REPO_NAME}"

echo "Authenticating with ECR..."
aws ecr get-login-password --region $AWS_REGION | docker login --username AWS --password-stdin $AWS_ACCOUNT_ID.dkr.ecr.$AWS_REGION.amazonaws.com

echo ""
echo "Building Auth Service image..."
cd "$PROJECT_ROOT/services/mcp-auth"
docker build -t $AUTH_REPO_NAME:latest .
docker tag $AUTH_REPO_NAME:latest $AUTH_REPO_URI:latest
docker tag $AUTH_REPO_NAME:latest $AUTH_REPO_URI:$(date +%Y%m%d-%H%M%S)

echo ""
echo "Pushing Auth Service image..."
docker push $AUTH_REPO_URI:latest
docker push $AUTH_REPO_URI:$(date +%Y%m%d-%H%M%S)

echo ""
echo "Building MCP Server image..."
cd "$PROJECT_ROOT/services/mcp-server"
docker build -t $SERVER_REPO_NAME:latest .
docker tag $SERVER_REPO_NAME:latest $SERVER_REPO_URI:latest
docker tag $SERVER_REPO_NAME:latest $SERVER_REPO_URI:$(date +%Y%m%d-%H%M%S)

echo ""
echo "Pushing MCP Server image..."
docker push $SERVER_REPO_URI:latest
docker push $SERVER_REPO_URI:$(date +%Y%m%d-%H%M%S)

echo ""
echo "=========================================="
echo "Docker images built and pushed successfully!"
echo "Auth Service: $AUTH_REPO_URI:latest"
echo "MCP Server: $SERVER_REPO_URI:latest"
echo "=========================================="

