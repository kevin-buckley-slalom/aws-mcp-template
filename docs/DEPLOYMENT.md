# Deployment Guide

This guide provides step-by-step instructions for deploying the AWS MCP Server infrastructure.

## Prerequisites

### Required Tools

1. **AWS CLI** (v2.x or higher)
   ```bash
   aws --version
   ```

2. **Python** (3.11 or higher)
   ```bash
   python3 --version
   ```

3. **Node.js** (18.x or higher) - for AWS CDK
   ```bash
   node --version
   ```

4. **Docker** (for container deployments)
   ```bash
   docker --version
   ```

5. **AWS CDK** (optional, for CDK deployment)
   ```bash
   npm install -g aws-cdk
   cdk --version
   ```

### AWS Account Setup

1. **AWS Account**: Active AWS account with appropriate permissions
2. **AWS Credentials**: Configured via `aws configure` or environment variables
3. **Required Permissions**:
   - VPC creation and management
   - IAM role creation
   - ECS/Fargate or Lambda deployment
   - DynamoDB table creation
   - Cognito user pool management
   - CloudFront and WAF configuration
   - Secrets Manager and Parameter Store access

### Verify AWS Credentials

```bash
aws sts get-caller-identity
```

## Deployment Options

You can deploy using either AWS CDK (recommended) or CloudFormation.

### Option 1: Deploy with AWS CDK

#### Step 1: Clone and Setup

```bash
cd /path/to/aws-mcp-template
```

#### Step 2: Set Environment Variables

```bash
export ENVIRONMENT=development  # or staging, production
export DEPLOYMENT_MODE=fargate  # or lambda, both
export AWS_REGION=us-east-1     # your preferred region
```

#### Step 3: Deploy Infrastructure

```bash
./scripts/deploy_cdk.sh
```

This script will:
- Create a Python virtual environment
- Install CDK dependencies
- Synthesize CloudFormation templates
- Bootstrap CDK (if needed)
- Deploy all stacks

Expected duration: 15-20 minutes

#### Step 4: Build and Push Docker Images (Fargate only)

If deploying with Fargate:

```bash
./scripts/build_images.sh
```

This script will:
- Authenticate with ECR
- Build Docker images for both services
- Tag images with `latest` and timestamp
- Push images to ECR repositories

#### Step 5: Update ECS Services (Fargate only)

Force ECS to pull new images:

```bash
aws ecs update-service \
  --cluster mcp-cluster-${ENVIRONMENT} \
  --service mcp-auth-service \
  --force-new-deployment \
  --region ${AWS_REGION}

aws ecs update-service \
  --cluster mcp-cluster-${ENVIRONMENT} \
  --service mcp-server \
  --force-new-deployment \
  --region ${AWS_REGION}
```

### Option 2: Deploy with CloudFormation

#### Step 1: Set Environment Variables

```bash
export ENVIRONMENT=development
export DEPLOYMENT_MODE=fargate
export AWS_REGION=us-east-1
```

#### Step 2: Deploy Infrastructure

```bash
./scripts/deploy_cfn.sh
```

This script will:
- Validate all CloudFormation templates
- Create S3 bucket for templates
- Upload templates to S3
- Deploy master stack with nested stacks
- Wait for completion

Expected duration: 20-25 minutes

#### Step 3: Build and Push Images (Fargate only)

Same as CDK deployment, step 4 above.

## Post-Deployment Configuration

### 1. Get Stack Outputs

```bash
aws cloudformation describe-stacks \
  --region ${AWS_REGION} \
  --query 'Stacks[?contains(StackName, `MCP`)].Outputs' \
  --output table
```

Key outputs:
- `UserPoolId`: Cognito User Pool ID
- `UserPoolClientId`: Cognito App Client ID
- `UserPoolDomain`: Cognito domain for OAuth
- `SessionsTableName`: DynamoDB table name
- `AuthServiceURL`: Auth service endpoint
- `MCPServerURL`: MCP server endpoint

### 2. Update Cognito Callback URLs

Get the CloudFront distribution URLs:

```bash
AUTH_DOMAIN=$(aws cloudformation describe-stacks \
  --stack-name MCPFrontendStack-${ENVIRONMENT} \
  --query 'Stacks[0].Outputs[?OutputKey==`AuthDistributionDomain`].OutputValue' \
  --output text --region ${AWS_REGION})
```

Update the Cognito user pool client:

```bash
USER_POOL_ID=<from stack outputs>
CLIENT_ID=<from stack outputs>

aws cognito-idp update-user-pool-client \
  --user-pool-id ${USER_POOL_ID} \
  --client-id ${CLIENT_ID} \
  --callback-urls "https://${AUTH_DOMAIN}/callback" \
  --logout-urls "https://${AUTH_DOMAIN}/logout" \
  --region ${AWS_REGION}
```

### 3. Create Test User

```bash
USER_POOL_ID=<from stack outputs>

aws cognito-idp admin-create-user \
  --user-pool-id ${USER_POOL_ID} \
  --username testuser@example.com \
  --user-attributes Name=email,Value=testuser@example.com Name=email_verified,Value=true \
  --temporary-password "TempPassword123!" \
  --region ${AWS_REGION}
```

User will need to change password on first login.

### 4. Configure Application Settings

Update Parameter Store values as needed:

```bash
aws ssm put-parameter \
  --name /mcp/${ENVIRONMENT}/log-level \
  --value "DEBUG" \
  --type String \
  --overwrite \
  --region ${AWS_REGION}
```

### 5. Update Secrets (if needed)

```bash
SECRETS_ARN=<from stack outputs>

aws secretsmanager put-secret-value \
  --secret-id ${SECRETS_ARN} \
  --secret-string '{"api_key": "your-api-key", "other_secret": "value"}' \
  --region ${AWS_REGION}
```

## Verification

### 1. Check Service Health

For Fargate:
```bash
curl https://${AUTH_DOMAIN}/health
curl https://${SERVER_DOMAIN}/health
```

For Lambda:
```bash
AUTH_API_URL=<from stack outputs>
SERVER_API_URL=<from stack outputs>

curl ${AUTH_API_URL}/health
curl ${SERVER_API_URL}/health
```

Expected response: `{"status": "healthy", ...}`

### 2. Test Authentication Flow

1. Open browser to: `https://${AUTH_DOMAIN}/auth/login`
2. Should redirect to Cognito hosted UI
3. Login with test user credentials
4. Should redirect to callback URL with session

### 3. View Logs

For Fargate:
```bash
aws logs tail /ecs/mcp-${ENVIRONMENT} --follow --region ${AWS_REGION}
```

For Lambda:
```bash
aws logs tail /aws/lambda/mcp-auth-${ENVIRONMENT} --follow --region ${AWS_REGION}
aws logs tail /aws/lambda/mcp-server-${ENVIRONMENT} --follow --region ${AWS_REGION}
```

## Updating the Deployment

### Update Service Code

1. Make code changes
2. Rebuild and push images:
   ```bash
   ./scripts/build_images.sh
   ```
3. Update ECS services (Fargate) or deploy Lambda code

### Update Infrastructure

For CDK:
```bash
cd infrastructure/cdk
cdk diff
cdk deploy --all
```

For CloudFormation:
```bash
./scripts/deploy_cfn.sh
```

## Rolling Back

### CDK Rollback

CDK doesn't have built-in rollback. Delete and redeploy:
```bash
cdk destroy --all
./scripts/deploy_cdk.sh
```

### CloudFormation Rollback

CloudFormation automatically rolls back on failure. Manual rollback:
```bash
aws cloudformation update-stack \
  --stack-name mcp-infrastructure-${ENVIRONMENT} \
  --use-previous-template \
  --region ${AWS_REGION}
```

## Cleanup

### Delete All Resources

For CDK:
```bash
cd infrastructure/cdk
cdk destroy --all
```

For CloudFormation:
```bash
aws cloudformation delete-stack \
  --stack-name mcp-infrastructure-${ENVIRONMENT} \
  --region ${AWS_REGION}
```

### Manual Cleanup

Some resources require manual deletion:

1. **ECR Images**:
   ```bash
   aws ecr delete-repository \
     --repository-name mcp-auth-service-${ENVIRONMENT} \
     --force --region ${AWS_REGION}
   ```

2. **S3 Buckets** (CloudFormation templates):
   ```bash
   BUCKET_NAME=mcp-cfn-templates-${AWS_REGION}-$(aws sts get-caller-identity --query Account --output text)
   aws s3 rb s3://${BUCKET_NAME} --force
   ```

3. **CloudWatch Log Groups**:
   ```bash
   aws logs delete-log-group --log-group-name /ecs/mcp-${ENVIRONMENT}
   ```

## Troubleshooting

### Common Issues

#### 1. CDK Bootstrap Error

**Error**: "This stack requires bootstrap stack version X"

**Solution**:
```bash
cdk bootstrap --force
```

#### 2. ECR Authentication Error

**Error**: "no basic auth credentials"

**Solution**:
```bash
aws ecr get-login-password --region ${AWS_REGION} | \
  docker login --username AWS --password-stdin \
  $(aws sts get-caller-identity --query Account --output text).dkr.ecr.${AWS_REGION}.amazonaws.com
```

#### 3. ECS Task Fails to Start

**Check logs**:
```bash
aws ecs describe-tasks \
  --cluster mcp-cluster-${ENVIRONMENT} \
  --tasks <task-id> \
  --region ${AWS_REGION}
```

**Common causes**:
- Missing environment variables
- Incorrect IAM permissions
- Image pull errors

#### 4. Cognito OAuth Errors

**Error**: "redirect_uri_mismatch"

**Solution**: Ensure callback URLs in Cognito match actual CloudFront URLs

#### 5. Lambda Cold Start Issues

**Solution**: Enable provisioned concurrency (increases cost):
```bash
aws lambda put-provisioned-concurrency-config \
  --function-name mcp-auth-${ENVIRONMENT} \
  --provisioned-concurrent-executions 1
```

### Getting Help

- Check CloudWatch logs for detailed error messages
- Review AWS CloudFormation events for deployment failures
- Verify IAM permissions
- Check security group rules
- Review VPC endpoint connectivity

## Multi-Environment Deployment

### Development Environment

```bash
export ENVIRONMENT=development
export DEPLOYMENT_MODE=fargate
./scripts/deploy_cdk.sh
```

### Staging Environment

```bash
export ENVIRONMENT=staging
export DEPLOYMENT_MODE=both
./scripts/deploy_cdk.sh
```

### Production Environment

```bash
export ENVIRONMENT=production
export DEPLOYMENT_MODE=fargate
./scripts/deploy_cdk.sh
```

Production considerations:
- Enable WAF
- Enable CloudWatch Container Insights
- Configure auto-scaling
- Set up CloudWatch alarms
- Enable DynamoDB point-in-time recovery
- Increase log retention

## Monitoring Post-Deployment

### Set Up CloudWatch Alarms

```bash
# High error rate alarm
aws cloudwatch put-metric-alarm \
  --alarm-name mcp-high-error-rate-${ENVIRONMENT} \
  --alarm-description "MCP high error rate" \
  --metric-name 5XXError \
  --namespace AWS/ApplicationELB \
  --statistic Sum \
  --period 300 \
  --threshold 10 \
  --comparison-operator GreaterThanThreshold \
  --evaluation-periods 2
```

### Enable X-Ray Tracing (Optional)

Update ECS task definition or Lambda function to enable AWS X-Ray for distributed tracing.

## Best Practices

1. **Use separate AWS accounts** for dev/staging/production
2. **Tag all resources** with environment, project, owner
3. **Enable CloudTrail** for audit logging
4. **Set up cost alerts** in AWS Billing
5. **Regular security reviews** and updates
6. **Backup DynamoDB tables** regularly
7. **Test disaster recovery** procedures
8. **Document custom configurations**
9. **Use secrets rotation** in Secrets Manager
10. **Monitor and optimize costs** monthly

