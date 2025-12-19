#!/bin/bash
set -e

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_ROOT="$(cd "$SCRIPT_DIR/.." && pwd)"

ENVIRONMENT="${ENVIRONMENT:-development}"
DEPLOYMENT_MODE="${DEPLOYMENT_MODE:-fargate}"
AWS_REGION="${AWS_REGION:-us-east-1}"
STACK_NAME="mcp-infrastructure-${ENVIRONMENT}"

echo "=========================================="
echo "Deploying AWS MCP Infrastructure with CloudFormation"
echo "=========================================="
echo "Environment: $ENVIRONMENT"
echo "Deployment Mode: $DEPLOYMENT_MODE"
echo "Region: $AWS_REGION"
echo "Stack Name: $STACK_NAME"
echo "=========================================="

cd "$PROJECT_ROOT/infrastructure/cloudformation"

echo "Validating templates..."
for template in *.yaml; do
    echo "  Validating $template..."
    aws cloudformation validate-template \
        --template-body file://$template \
        --region $AWS_REGION > /dev/null
done

echo ""
echo "Creating S3 bucket for templates..."
BUCKET_NAME="mcp-cfn-templates-${AWS_REGION}-$(aws sts get-caller-identity --query Account --output text)"
aws s3 mb s3://$BUCKET_NAME --region $AWS_REGION 2>/dev/null || echo "Bucket already exists"

echo ""
echo "Uploading templates to S3..."
aws s3 sync . s3://$BUCKET_NAME/templates/ --region $AWS_REGION

echo ""
echo "Deploying main stack..."
aws cloudformation deploy \
    --template-file main.yaml \
    --stack-name $STACK_NAME \
    --parameter-overrides \
        Environment=$ENVIRONMENT \
        DeploymentMode=$DEPLOYMENT_MODE \
    --capabilities CAPABILITY_IAM CAPABILITY_NAMED_IAM \
    --region $AWS_REGION \
    --no-fail-on-empty-changeset

echo ""
echo "Waiting for stack to complete..."
aws cloudformation wait stack-create-complete \
    --stack-name $STACK_NAME \
    --region $AWS_REGION 2>/dev/null || \
aws cloudformation wait stack-update-complete \
    --stack-name $STACK_NAME \
    --region $AWS_REGION 2>/dev/null || true

echo ""
echo "=========================================="
echo "Deployment completed successfully!"
echo "=========================================="
echo ""
echo "Stack outputs:"
aws cloudformation describe-stacks \
    --stack-name $STACK_NAME \
    --region $AWS_REGION \
    --query 'Stacks[0].Outputs' \
    --output table

echo ""
echo "Next steps:"
echo "1. Build and push Docker images (if using Fargate):"
echo "   ./scripts/build_images.sh"
echo ""
echo "2. Update Cognito callback URLs with actual endpoints"
echo "=========================================="

