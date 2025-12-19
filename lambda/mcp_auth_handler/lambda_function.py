"""AWS Lambda handler for MCP Auth Service."""

import sys
import os
import json
import logging
from typing import Dict, Any

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "../..")))

from mangum import Mangum
from services.mcp_auth.app import app

logger = logging.getLogger(__name__)
logger.setLevel(logging.INFO)

handler = Mangum(app, lifespan="off")


def lambda_handler(event: Dict[str, Any], context: Any) -> Dict[str, Any]:
    """Lambda handler function for MCP Auth Service.
    
    Args:
        event: Lambda event object
        context: Lambda context object
        
    Returns:
        Lambda response object
    """
    logger.info(f"Received event: {json.dumps(event)}")
    
    try:
        response = handler(event, context)
        logger.info("Request processed successfully")
        return response
    except Exception as e:
        logger.error(f"Error processing request: {e}", exc_info=True)
        return {
            "statusCode": 500,
            "body": json.dumps({"error": "Internal server error"}),
            "headers": {
                "Content-Type": "application/json",
            },
        }

