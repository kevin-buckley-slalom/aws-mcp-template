# Configuration Guide

This document describes all configuration options for the AWS MCP Server infrastructure.

## Configuration Sources

The application uses multiple configuration sources in order of precedence:

1. **Environment Variables** - Runtime configuration
2. **AWS Parameter Store** - Application settings
3. **AWS Secrets Manager** - Sensitive credentials
4. **CDK Context** - Infrastructure settings
5. **Default Values** - Fallback configuration

## Environment Variables

### Core Settings

| Variable | Required | Default | Description |
|----------|----------|---------|-------------|
| `ENVIRONMENT` | Yes | `development` | Environment name (development, staging, production) |
| `AWS_REGION` | Yes | `us-east-1` | AWS region for deployment |
| `LOG_LEVEL` | No | `INFO` | Logging level (DEBUG, INFO, WARNING, ERROR) |

### Authentication Service

| Variable | Required | Default | Description |
|----------|----------|---------|-------------|
| `COGNITO_USER_POOL_ID` | Yes | - | Cognito User Pool ID |
| `COGNITO_CLIENT_ID` | Yes | - | Cognito App Client ID |
| `COGNITO_DOMAIN` | Yes | - | Cognito domain for OAuth |
| `CALLBACK_URL` | Yes | - | OAuth callback URL |
| `AUTH_SERVICE_URL` | No | - | Auth service base URL |

### Storage

| Variable | Required | Default | Description |
|----------|----------|---------|-------------|
| `DYNAMODB_SESSIONS_TABLE` | Yes | `mcp-sessions` | DynamoDB sessions table name |
| `SESSION_TTL_HOURS` | No | `24` | Session time-to-live in hours |
| `SECRETS_NAME` | Yes | `mcp-secrets` | Secrets Manager secret name |
| `PARAMETER_PREFIX` | No | `/mcp` | Parameter Store prefix |

### Example: Environment File

Create `.env` file (DO NOT commit to git):

```bash
# Core
ENVIRONMENT=development
AWS_REGION=us-east-1
LOG_LEVEL=DEBUG

# Cognito
COGNITO_USER_POOL_ID=us-east-1_XXXXXXXXX
COGNITO_CLIENT_ID=abc123def456
COGNITO_DOMAIN=mcp-auth-development.auth.us-east-1.amazoncognito.com
CALLBACK_URL=https://d1234567890.cloudfront.net/callback

# Storage
DYNAMODB_SESSIONS_TABLE=mcp-sessions-development
SESSION_TTL_HOURS=24
SECRETS_NAME=mcp-secrets-development
PARAMETER_PREFIX=/mcp/development

# Optional
AUTH_SERVICE_URL=https://auth.example.com
```

Load environment file:
```bash
export $(cat .env | xargs)
```

## AWS Parameter Store

Parameters are stored with hierarchical naming: `/mcp/{environment}/{parameter_name}`

### Standard Parameters

| Parameter Path | Type | Description | Example Value |
|---------------|------|-------------|---------------|
| `/mcp/{env}/environment` | String | Environment name | `development` |
| `/mcp/{env}/log-level` | String | Application log level | `INFO` |
| `/mcp/{env}/session-ttl-hours` | String | Session TTL | `24` |

### Creating Parameters

```bash
# Set log level
aws ssm put-parameter \
  --name /mcp/development/log-level \
  --value "DEBUG" \
  --type String \
  --overwrite

# Set session TTL
aws ssm put-parameter \
  --name /mcp/development/session-ttl-hours \
  --value "48" \
  --type String \
  --overwrite
```

### Reading Parameters

Python:
```python
from services.shared.aws_clients import get_clients

clients = get_clients()
log_level = clients.get_parameter('/mcp/development/log-level')
```

AWS CLI:
```bash
aws ssm get-parameter \
  --name /mcp/development/log-level \
  --query 'Parameter.Value' \
  --output text
```

### Bulk Import

```bash
# Create parameters from JSON file
cat > params.json << EOF
{
  "/mcp/development/log-level": "INFO",
  "/mcp/development/session-ttl-hours": "24",
  "/mcp/development/feature-flag-x": "true"
}
EOF

# Import parameters
for param in $(jq -r 'keys[]' params.json); do
  value=$(jq -r ".[\"$param\"]" params.json)
  aws ssm put-parameter --name "$param" --value "$value" --type String --overwrite
done
```

## AWS Secrets Manager

### Secret Structure

The main secret (`mcp-secrets-{environment}`) uses JSON format:

```json
{
  "api_key": "your-secret-api-key",
  "database_password": "secure-password",
  "third_party_token": "token-value",
  "encryption_key": "base64-encoded-key"
}
```

### Managing Secrets

#### Create/Update Secret

```bash
aws secretsmanager put-secret-value \
  --secret-id mcp-secrets-development \
  --secret-string '{
    "api_key": "sk_test_abc123",
    "webhook_secret": "whsec_xyz789"
  }'
```

#### Read Secret

Python:
```python
from services.shared.aws_clients import get_clients

clients = get_clients()
secrets = clients.get_secret('mcp-secrets-development')
api_key = secrets['api_key']
```

AWS CLI:
```bash
aws secretsmanager get-secret-value \
  --secret-id mcp-secrets-development \
  --query SecretString \
  --output text | jq -r '.api_key'
```

#### Secret Rotation (Optional)

Enable automatic rotation:
```bash
aws secretsmanager rotate-secret \
  --secret-id mcp-secrets-development \
  --rotation-lambda-arn arn:aws:lambda:region:account:function:rotation-function \
  --rotation-rules AutomaticallyAfterDays=30
```

## CDK Configuration

### Context Values

Set in `cdk.json` or via command line:

```bash
cdk deploy \
  -c environment=production \
  -c deployment_mode=fargate \
  -c enable_waf=true
```

### Configuration Class

`infrastructure/cdk/stacks/config.py`:

```python
config = MCPConfig(
    environment="production",
    deployment_mode=DeploymentMode.FARGATE,
    vpc_cidr="10.0.0.0/16",
    enable_nat_gateway=True,
    enable_waf=True,
    enable_cloudwatch_logs=True,
    session_ttl_hours=24,
)
```

### Environment-Specific Configuration

#### Development
- **Resources**: Minimal (512 CPU, 1GB RAM)
- **Scaling**: 1-2 tasks
- **Logging**: DEBUG, 7-day retention
- **WAF**: Disabled
- **Cost**: ~$50-100/month

#### Staging
- **Resources**: Medium (512-1024 CPU, 1-2GB RAM)
- **Scaling**: 1-4 tasks
- **Logging**: INFO, 14-day retention
- **WAF**: Enabled
- **Cost**: ~$150-300/month

#### Production
- **Resources**: High (1024+ CPU, 2GB+ RAM)
- **Scaling**: 2-10 tasks
- **Logging**: WARNING, 30-day retention
- **WAF**: Enabled with strict rules
- **Monitoring**: Full CloudWatch insights
- **Backup**: Point-in-time recovery
- **Cost**: ~$500-1000+/month (depends on usage)

## Cognito Configuration

### User Pool Settings

Set via CDK/CloudFormation:

```python
password_policy=cognito.PasswordPolicy(
    min_length=12,
    require_lowercase=True,
    require_uppercase=True,
    require_digits=True,
    require_symbols=True,
)
```

### OAuth Settings

```python
o_auth=cognito.OAuthSettings(
    flows=cognito.OAuthFlows(
        authorization_code_grant=True,
    ),
    scopes=[
        cognito.OAuthScope.EMAIL,
        cognito.OAuthScope.OPENID,
        cognito.OAuthScope.PROFILE,
    ],
    callback_urls=["https://your-domain.com/callback"],
    logout_urls=["https://your-domain.com/logout"],
)
```

### Token Validity

```python
access_token_validity=Duration.hours(1),
id_token_validity=Duration.hours(1),
refresh_token_validity=Duration.days(30),
```

### Update Cognito Settings

```bash
aws cognito-idp update-user-pool \
  --user-pool-id us-east-1_XXXXXXXXX \
  --mfa-configuration OPTIONAL \
  --policies "PasswordPolicy={MinimumLength=12,RequireUppercase=true,RequireLowercase=true,RequireNumbers=true,RequireSymbols=true}"
```

## DynamoDB Configuration

### Table Schema

**mcp-sessions** table:
- Partition Key: `session_id` (String)
- GSI: `UserIdIndex` on `user_id` (String)
- TTL Attribute: `ttl` (Number, Unix timestamp)

### Billing Mode

```python
billing_mode=dynamodb.BillingMode.PAY_PER_REQUEST
```

For predictable workloads, use provisioned:
```python
billing_mode=dynamodb.BillingMode.PROVISIONED
read_capacity=5,
write_capacity=5,
```

### Enable Point-in-Time Recovery

```bash
aws dynamodb update-continuous-backups \
  --table-name mcp-sessions-production \
  --point-in-time-recovery-specification PointInTimeRecoveryEnabled=true
```

## Compute Configuration

### Fargate Task Definition

```python
fargate_config = {
    "cpu": 1024,                    # CPU units (1024 = 1 vCPU)
    "memory_limit_mib": 2048,       # Memory in MB
    "desired_count": 2,             # Number of tasks
    "max_capacity": 10,             # Auto-scaling max
    "min_capacity": 1,              # Auto-scaling min
}
```

### Lambda Configuration

```python
lambda_config = {
    "memory_size": 1024,            # Memory in MB (128-10240)
    "timeout_seconds": 60,          # Timeout (1-900)
    "reserved_concurrent_executions": 10,  # Reserved concurrency
}
```

### Auto-Scaling

```python
scaling.scale_on_cpu_utilization(
    "CpuScaling",
    target_utilization_percent=70,   # Target CPU %
    scale_in_cooldown=Duration.seconds(60),
    scale_out_cooldown=Duration.seconds(60),
)
```

## Network Configuration

### VPC CIDR

```python
vpc_cidr="10.0.0.0/16"  # Supports 65,536 IPs
```

### Subnet Configuration

- Public Subnets: `/24` (256 IPs each)
- Private Subnets: `/24` (256 IPs each)

### NAT Gateway

Enable for private subnet internet access:
```python
enable_nat_gateway=True  # ~$32/month per NAT Gateway
```

## Security Configuration

### WAF Rules

```python
# Rate limiting
limit=2000  # requests per 5 minutes (production)
limit=5000  # requests per 5 minutes (development)

# AWS Managed Rules
- AWSManagedRulesCommonRuleSet (OWASP Top 10)
- AWSManagedRulesKnownBadInputsRuleSet
```

### SSL/TLS

- CloudFront: TLSv1.2_2021 or higher
- ALB: TLS 1.2 minimum

### IAM Policies

Least-privilege principle:
```json
{
  "Effect": "Allow",
  "Action": [
    "dynamodb:GetItem",
    "dynamodb:PutItem",
    "dynamodb:Query"
  ],
  "Resource": [
    "arn:aws:dynamodb:region:account:table/mcp-sessions-*",
    "arn:aws:dynamodb:region:account:table/mcp-sessions-*/index/*"
  ]
}
```

## Logging Configuration

### Log Levels

- `DEBUG`: Detailed information for debugging
- `INFO`: General informational messages
- `WARNING`: Warning messages
- `ERROR`: Error messages only

### Log Retention

```python
log_retention=logs.RetentionDays.ONE_WEEK    # Development
log_retention=logs.RetentionDays.ONE_MONTH   # Production
```

### CloudWatch Insights Queries

Example query for error analysis:
```
fields @timestamp, @message
| filter @message like /ERROR/
| sort @timestamp desc
| limit 20
```

## Monitoring Configuration

### CloudWatch Metrics

Enable Container Insights:
```python
cluster_settings=[
    ecs.ClusterSetting(
        name="containerInsights",
        value="enabled"
    )
]
```

### Alarms

```bash
aws cloudwatch put-metric-alarm \
  --alarm-name mcp-cpu-high \
  --alarm-description "CPU utilization high" \
  --metric-name CPUUtilization \
  --namespace AWS/ECS \
  --statistic Average \
  --period 300 \
  --threshold 80 \
  --comparison-operator GreaterThanThreshold \
  --evaluation-periods 2
```

## Cost Optimization

### Development Environment

- Use Fargate Spot (70% cheaper)
- Reduce task count to 1
- Disable WAF
- Use shorter log retention
- Consider Lambda for low traffic

### Production Environment

- Use Fargate for predictable workloads
- Enable auto-scaling
- Use CloudFront for caching
- Monitor and right-size resources
- Use Savings Plans for committed usage

## Troubleshooting Configuration

### Check Current Configuration

```bash
# Environment variables
env | grep -E '(COGNITO|DYNAMODB|AWS_REGION)'

# Parameter Store
aws ssm get-parameters-by-path \
  --path /mcp/development \
  --recursive

# Secrets
aws secretsmanager list-secrets \
  --filters Key=name,Values=mcp-secrets

# Stack outputs
aws cloudformation describe-stacks \
  --query 'Stacks[?contains(StackName, `MCP`)].Outputs'
```

### Common Configuration Issues

1. **Mismatched callback URLs**: Update Cognito with actual CloudFront URLs
2. **Wrong region**: Ensure all resources in same region
3. **Missing permissions**: Check IAM roles and policies
4. **Invalid secrets format**: Ensure JSON format for Secrets Manager

## Configuration Best Practices

1. **Never commit secrets** to version control
2. **Use different AWS accounts** for environments
3. **Tag all resources** consistently
4. **Document custom configurations**
5. **Version control infrastructure code**
6. **Use separate parameter namespaces** per environment
7. **Enable secret rotation** for sensitive credentials
8. **Regular security audits** of configurations
9. **Monitor configuration drift**
10. **Backup critical configuration data**

