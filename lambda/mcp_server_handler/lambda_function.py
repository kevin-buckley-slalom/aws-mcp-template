"""AWS Lambda handler for MCP Server."""

import sys
import os
import json
import logging
from typing import Dict, Any

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "../..")))

logger = logging.getLogger(__name__)
logger.setLevel(logging.INFO)


def lambda_handler(event: Dict[str, Any], context: Any) -> Dict[str, Any]:
    """Lambda handler function for MCP Server.
    
    This handler processes MCP protocol requests and routes them to the appropriate tools.
    
    Args:
        event: Lambda event object containing the MCP request
        context: Lambda context object
        
    Returns:
        Lambda response object with MCP response
    """
    logger.info(f"Received MCP request: {json.dumps(event)}")
    
    try:
        from services.mcp_server.server import mcp, calculator, data_fetcher, text_processor
        
        body = json.loads(event.get("body", "{}")) if isinstance(event.get("body"), str) else event.get("body", {})
        
        method = body.get("method", "")
        params = body.get("params", {})
        
        response_data = process_mcp_request(method, params, calculator, data_fetcher, text_processor)
        
        return {
            "statusCode": 200,
            "body": json.dumps(response_data),
            "headers": {
                "Content-Type": "application/json",
            },
        }
    except Exception as e:
        logger.error(f"Error processing MCP request: {e}", exc_info=True)
        return {
            "statusCode": 500,
            "body": json.dumps({
                "error": {
                    "code": -32603,
                    "message": "Internal error",
                    "data": str(e),
                }
            }),
            "headers": {
                "Content-Type": "application/json",
            },
        }


def process_mcp_request(
    method: str,
    params: Dict[str, Any],
    calculator,
    data_fetcher,
    text_processor,
) -> Dict[str, Any]:
    """Process MCP method calls and route to appropriate tools.
    
    Args:
        method: The MCP method name
        params: Method parameters
        calculator: Calculator tool instance
        data_fetcher: Data fetcher tool instance
        text_processor: Text processor tool instance
        
    Returns:
        Response data
    """
    method_map = {
        "add": lambda p: calculator.add(p["a"], p["b"]),
        "subtract": lambda p: calculator.subtract(p["a"], p["b"]),
        "multiply": lambda p: calculator.multiply(p["a"], p["b"]),
        "divide": lambda p: calculator.divide(p["a"], p["b"]),
        "power": lambda p: calculator.power(p["base"], p["exponent"]),
        "get_user": lambda p: data_fetcher.get_user_by_id(p["user_id"]),
        "get_all_users": lambda p: data_fetcher.get_all_users(p.get("active_only", False)),
        "get_product": lambda p: data_fetcher.get_product_by_id(p["product_id"]),
        "get_weather": lambda p: data_fetcher.get_weather_data(p["city"]),
        "uppercase": lambda p: text_processor.to_uppercase(p["text"]),
        "lowercase": lambda p: text_processor.to_lowercase(p["text"]),
        "reverse_text": lambda p: text_processor.reverse(p["text"]),
        "count_words": lambda p: text_processor.count_words(p["text"]),
        "word_frequency": lambda p: text_processor.word_frequency(p["text"], p.get("top_n", 10)),
    }
    
    if method not in method_map:
        raise ValueError(f"Unknown method: {method}")
    
    result = method_map[method](params)
    
    return {
        "result": result,
        "id": params.get("id"),
    }

