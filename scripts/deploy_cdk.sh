#!/bin/bash
set -e

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_ROOT="$(cd "$SCRIPT_DIR/.." && pwd)"

ENVIRONMENT="${ENVIRONMENT:-development}"
DEPLOYMENT_MODE="${DEPLOYMENT_MODE:-fargate}"
AWS_REGION="${AWS_REGION:-us-east-1}"

echo "=========================================="
echo "Deploying AWS MCP Infrastructure with CDK"
echo "=========================================="
echo "Environment: $ENVIRONMENT"
echo "Deployment Mode: $DEPLOYMENT_MODE"
echo "Region: $AWS_REGION"
echo "=========================================="

cd "$PROJECT_ROOT/infrastructure/cdk"

if [ ! -d "venv" ]; then
    echo "Creating Python virtual environment..."
    python3 -m venv venv
fi

echo "Activating virtual environment..."
source venv/bin/activate

echo "Installing dependencies..."
pip install -q --upgrade pip
pip install -q -r requirements.txt

echo ""
echo "Synthesizing CDK stacks..."
cdk synth -c environment=$ENVIRONMENT -c deployment_mode=$DEPLOYMENT_MODE

echo ""
echo "Bootstrapping CDK (if needed)..."
cdk bootstrap aws://$(aws sts get-caller-identity --query Account --output text)/$AWS_REGION

echo ""
echo "Deploying stacks..."
cdk deploy --all \
    -c environment=$ENVIRONMENT \
    -c deployment_mode=$DEPLOYMENT_MODE \
    --require-approval never

echo ""
echo "=========================================="
echo "Deployment completed successfully!"
echo "=========================================="
echo ""
echo "Next steps:"
echo "1. Build and push Docker images (if using Fargate):"
echo "   ./scripts/build_images.sh"
echo ""
echo "2. Get stack outputs:"
echo "   aws cloudformation describe-stacks --region $AWS_REGION --query 'Stacks[?contains(StackName, \`MCP\`)].Outputs'"
echo ""
echo "3. Update Cognito callback URLs with actual endpoints"
echo "=========================================="

deactivate

