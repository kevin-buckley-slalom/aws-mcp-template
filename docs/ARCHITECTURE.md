# AWS MCP Server Architecture

## Overview

This document describes the architecture of the AWS Model Context Protocol (MCP) server infrastructure, which implements a secure, scalable, and production-ready MCP deployment following AWS best practices.

## Architecture Diagram

The system follows the AWS reference architecture for deploying MCP servers with OAuth2 authentication via Amazon Cognito. See the included architecture diagram (`deploying-model-context-protocol-servers-on-aws.png`) for a visual representation.

## System Components

### 1. Client Layer

**MCP Client**
- User-facing application that initiates OAuth flow
- Communicates with MCP Auth Service for authentication
- Makes authenticated requests to MCP Server
- Receives and processes MCP responses

### 2. Security Layer

**Amazon CloudFront**
- CDN for global content delivery
- SSL/TLS termination
- DDoS protection at edge locations
- Routes requests to appropriate origins

**AWS WAF (Web Application Firewall)**
- Protects against common web exploits
- Rate limiting (configurable per environment)
- AWS Managed Rules:
  - Common Rule Set (OWASP Top 10)
  - Known Bad Inputs Rule Set
- Custom rules for additional protection

**Application Load Balancer (ALB)**
- Layer 7 load balancing
- Health checks for service availability
- SSL termination (backend communication)
- Target group management for ECS tasks

### 3. Authentication Services

**Amazon Cognito**
- User pool for identity management
- OAuth2 authorization code flow
- JWT token generation and validation
- MFA support (optional, SMS and TOTP)
- Password policies and account recovery
- 24-hour session management

**MCP Auth Service**
- FastAPI-based authentication service
- OAuth2 flow orchestration:
  1. Initiate login → Redirect to Cognito
  2. Handle callback → Exchange code for tokens
  3. Token validation using JWKS
  4. Session creation in DynamoDB
  5. Token refresh management
- Endpoints:
  - `GET /auth/login` - Initiate OAuth flow
  - `GET /auth/callback` - Handle OAuth callback
  - `POST /auth/refresh` - Refresh access token
  - `POST /auth/logout` - Terminate session
  - `GET /auth/validate` - Validate session
  - `GET /auth/user` - Get user information
  - `GET /health` - Health check

### 4. MCP Server

**FastMCP Server**
- Python-based MCP server using FastMCP framework
- Modular tool architecture
- Token validation on all requests
- Example tools included:
  - **Calculator**: Math operations (add, subtract, multiply, divide, power, modulo)
  - **Data Fetcher**: Mock data retrieval (users, products, weather, time series)
  - **Text Processor**: Text manipulation (case conversion, word counting, extraction)

### 5. Storage Layer

**Amazon DynamoDB**
- `mcp-sessions` table:
  - Partition key: `session_id`
  - GSI: `UserIdIndex` on `user_id`
  - TTL enabled on `ttl` attribute (24 hours)
  - Stores: session_id, user_id, tokens, created_at, ttl
- Pay-per-request billing
- Point-in-time recovery (production only)
- AWS-managed encryption at rest

**AWS Secrets Manager**
- Stores sensitive credentials
- Automatic rotation support
- Encrypted with AWS KMS
- Version management

**AWS Systems Manager Parameter Store**
- Application configuration
- Environment-specific parameters
- Hierarchical parameter structure: `/mcp/{environment}/*`
- Standard tier for cost optimization

### 6. Compute Layer

#### Option A: AWS Fargate (Container-based)

**Amazon ECR (Elastic Container Registry)**
- Two repositories:
  - `mcp-auth-service-{environment}`
  - `mcp-server-{environment}`
- Image scanning on push
- Lifecycle policies (keep last 10 images)

**Amazon ECS (Elastic Container Service)**
- Fargate launch type (serverless containers)
- Task definitions with environment variables
- Auto-scaling based on CPU utilization
- CloudWatch logs integration
- Configuration:
  - Development: 512 CPU, 1024 MB memory, 1-2 tasks
  - Production: 1024 CPU, 2048 MB memory, 2-10 tasks

#### Option B: AWS Lambda (Serverless)

**AWS Lambda Functions**
- Two functions:
  - `mcp-auth-{environment}` - Auth service handler
  - `mcp-server-{environment}` - MCP server handler
- Python 3.11 runtime
- VPC integration for private resource access
- Configuration:
  - Development: 512 MB memory, 30s timeout
  - Production: 1024 MB memory, 60s timeout

**API Gateway**
- REST API for Lambda integration
- Stage-based deployment
- Throttling and rate limiting
- CloudWatch logging
- CORS configuration

### 7. Network Layer

**VPC (Virtual Private Cloud)**
- CIDR: 10.0.0.0/16
- Two availability zones
- Public subnets (10.0.1.0/24, 10.0.2.0/24):
  - Internet Gateway attached
  - NAT Gateway
  - ALB
- Private subnets (10.0.11.0/24, 10.0.12.0/24):
  - ECS tasks / Lambda functions
  - VPC endpoints for AWS services

**Security Groups**
- ALB Security Group:
  - Inbound: 443 (HTTPS), 80 (HTTP)
  - Outbound: All
- Auth Service Security Group:
  - Inbound: 8080 from ALB
  - Outbound: All
- MCP Server Security Group:
  - Inbound: 8080 from ALB
  - Outbound: All
- VPC Endpoint Security Group:
  - Inbound: 443 from VPC CIDR
  - Outbound: All

**VPC Endpoints**
- DynamoDB (Gateway endpoint)
- Secrets Manager (Interface endpoint)
- SSM (Interface endpoint)
- CloudWatch Logs (Interface endpoint)

### 8. Monitoring and Logging

**Amazon CloudWatch**
- Log Groups:
  - `/ecs/mcp-{environment}` - Container logs
  - `/aws/lambda/mcp-auth-{environment}` - Auth Lambda logs
  - `/aws/lambda/mcp-server-{environment}` - Server Lambda logs
- Retention:
  - Development: 7 days
  - Production: 30 days
- Metrics:
  - ECS task CPU/memory utilization
  - Lambda invocations, duration, errors
  - ALB request count, latency, errors
  - DynamoDB read/write capacity

**AWS CloudTrail**
- API call logging
- Security audit trail
- Compliance monitoring

## Data Flow

### Authentication Flow

1. **User initiates login**:
   - Client → CloudFront → ALB → MCP Auth Service
   - `GET /auth/login` generates state parameter
   - Redirect to Cognito hosted UI

2. **User authenticates with Cognito**:
   - User enters credentials
   - Cognito validates and generates authorization code
   - Redirect to callback URL with code

3. **Token exchange**:
   - MCP Auth Service receives callback
   - Validates state parameter
   - Exchanges code for tokens (access, ID, refresh)
   - Validates ID token using JWKS

4. **Session creation**:
   - Generates unique session ID
   - Stores session in DynamoDB with 24h TTL
   - Returns session ID to client

### MCP Request Flow

1. **Client makes request**:
   - Client includes session ID
   - Request → CloudFront → WAF → ALB

2. **Authentication validation**:
   - MCP Server validates session with Auth Service
   - Auth Service checks DynamoDB
   - Returns user information if valid

3. **Tool execution**:
   - MCP Server routes request to appropriate tool
   - Tool processes request
   - Response returned through chain

4. **Response delivery**:
   - Response → ALB → CloudFront → Client

## Security Model

### Defense in Depth

1. **Edge Security**: CloudFront + WAF
2. **Network Security**: VPC isolation, security groups
3. **Application Security**: OAuth2, JWT validation, session management
4. **Data Security**: Encryption at rest (DynamoDB, Secrets Manager), in transit (TLS)
5. **Access Security**: IAM least-privilege policies

### Authentication & Authorization

- **OAuth2 Authorization Code Flow**: Industry standard
- **JWT Token Validation**: JWKS-based validation
- **Session Management**: Server-side sessions with TTL
- **Token Refresh**: Automatic token refresh without re-authentication

### Compliance

- HTTPS enforcement
- Encryption at rest and in transit
- Audit logging (CloudTrail)
- No plaintext secrets
- Regular security updates

## Scalability

### Horizontal Scaling

- **Fargate**: Auto-scaling based on CPU (1-10 tasks)
- **Lambda**: Automatic scaling up to account limits
- **DynamoDB**: On-demand capacity scaling
- **CloudFront**: Global edge locations

### Vertical Scaling

- Adjustable CPU/memory per environment
- Configuration-based resource allocation

## High Availability

- Multi-AZ deployment (2 availability zones)
- ALB health checks with automatic failover
- DynamoDB automatic replication
- CloudFront with multiple origins

## Disaster Recovery

- DynamoDB point-in-time recovery (production)
- ECR image retention
- CloudFormation/CDK infrastructure as code
- Secrets Manager secret versions

## Cost Optimization

- Pay-per-request DynamoDB billing
- Fargate Spot for non-production
- Lambda for variable workloads
- CloudFront price class optimization
- Parameter Store standard tier
- Development environment with reduced resources

## Deployment Modes

### Fargate Mode
- Best for: Predictable workloads, long-running processes
- Cost: Fixed per hour based on CPU/memory
- Cold start: None (always warm)

### Lambda Mode
- Best for: Variable workloads, infrequent requests
- Cost: Pay per invocation
- Cold start: Possible (mitigated with provisioned concurrency)

### Both Mode
- Deploy both options
- A/B testing
- Migration path

