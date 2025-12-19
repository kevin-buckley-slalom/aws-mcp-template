# AWS MCP Server Infrastructure

A production-ready, OAuth-secured Model Context Protocol (MCP) server infrastructure deployed on AWS, following AWS reference architecture for secure MCP deployments.

## Overview

This project provides a complete implementation of the AWS MCP Server architecture with:

- **OAuth2 Authentication**: Secured via Amazon Cognito
- **Dual Deployment Options**: AWS Fargate (containers) or AWS Lambda (serverless)
- **Infrastructure as Code**: Both AWS CDK (Python) and CloudFormation templates
- **Production Ready**: WAF, CloudFront, VPC isolation, comprehensive logging
- **Modular Design**: Clean separation of concerns with reusable components

## Architecture

The infrastructure implements the AWS reference architecture for deploying MCP servers securely:

1. **User Authentication**: OAuth2 flow through Amazon Cognito
2. **MCP Auth Service**: Handles OAuth callbacks, token validation, and session management
3. **MCP Servers**: FastMCP-based servers running example tools (calculator, data fetcher, text processor)
4. **Storage Layer**: DynamoDB for sessions, Secrets Manager for sensitive config
5. **Network Layer**: VPC with public/private subnets, ALB, CloudFront with WAF
6. **Compute Options**: ECS Fargate for containers OR Lambda for serverless

See [ARCHITECTURE.md](docs/ARCHITECTURE.md) for detailed component descriptions and data flow diagrams.

## Quick Start

### Prerequisites

- Python 3.11 or higher
- AWS Account with appropriate permissions
- AWS CLI configured with credentials
- Docker installed (for container deployments)
- Node.js 18+ (for AWS CDK)

### Installation

1. Clone the repository:
```bash
git clone <repository-url>
cd aws-mcp-template
```

2. Install dependencies:
```bash
pip install -r requirements.txt
```

3. Choose your deployment method:

#### Option A: Deploy with AWS CDK
```bash
cd infrastructure/cdk
pip install -r requirements.txt
./scripts/deploy_cdk.sh
```

#### Option B: Deploy with CloudFormation
```bash
./scripts/deploy_cfn.sh
```

See [DEPLOYMENT.md](docs/DEPLOYMENT.md) for detailed deployment instructions.

## Project Structure

```
aws-mcp-template/
├── docs/                    # Comprehensive documentation
├── infrastructure/          # IaC templates (CDK and CloudFormation)
├── services/               # Application code
│   ├── shared/            # Shared utilities
│   ├── mcp-auth/          # OAuth authentication service
│   └── mcp-server/        # FastMCP server with tools
├── lambda/                # Lambda function handlers
└── scripts/               # Deployment and build scripts
```

## Configuration

Configuration is managed through:

- **Environment Variables**: For runtime configuration
- **AWS Parameter Store**: For application settings
- **AWS Secrets Manager**: For sensitive credentials
- **CDK Context**: For infrastructure settings

See [CONFIGURATION.md](docs/CONFIGURATION.md) for all configuration options.

## Features

### MCP Auth Service
- OAuth2 authorization code flow
- Token validation and refresh
- Session management with 24-hour TTL
- Integration with Amazon Cognito

### MCP Server Tools
- **Calculator**: Basic arithmetic operations
- **Data Fetcher**: Mock data retrieval examples
- **Text Processor**: Text manipulation utilities

Each tool is modular and can be extended or replaced.

### Infrastructure
- **Network**: VPC with public/private subnets, NAT gateway
- **Compute**: ECS Fargate or Lambda (configurable)
- **Storage**: DynamoDB, Secrets Manager, Parameter Store
- **Security**: Cognito, WAF, CloudFront, IAM least-privilege
- **Monitoring**: CloudWatch logs and metrics

## Testing

Run unit tests:
```bash
pytest
```

Run with coverage:
```bash
pytest --cov=services --cov-report=html
```

## Documentation

- [ARCHITECTURE.md](docs/ARCHITECTURE.md) - Detailed architecture and component descriptions
- [DEPLOYMENT.md](docs/DEPLOYMENT.md) - Step-by-step deployment guide
- [CONFIGURATION.md](docs/CONFIGURATION.md) - Configuration reference

## Security

This implementation follows AWS security best practices:

- All traffic routed through CloudFront with WAF protection
- OAuth2 authentication via Amazon Cognito
- Secrets stored in AWS Secrets Manager
- Services isolated in private VPC subnets
- IAM roles with least-privilege permissions
- Token validation on all requests
- Session TTL enforcement (24 hours)

## License

MIT License - See LICENSE file for details

## Contributing

Contributions are welcome! Please see CONTRIBUTING.md for guidelines.

## Support

For issues, questions, or contributions, please open an issue in the repository.

