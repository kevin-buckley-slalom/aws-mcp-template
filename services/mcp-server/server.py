"""FastMCP server with example tools."""

import sys
import os
import logging
from typing import Union

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from fastmcp import FastMCP
from services.shared.config import Config, setup_logging
from tools.calculator import CalculatorTool
from tools.data_fetcher import DataFetcherTool
from tools.text_processor import TextProcessorTool

logger = logging.getLogger(__name__)

config = Config()
setup_logging(config)

mcp = FastMCP("AWS MCP Server")

calculator = CalculatorTool()
data_fetcher = DataFetcherTool()
text_processor = TextProcessorTool()


@mcp.tool()
def add(a: Union[int, float], b: Union[int, float]) -> float:
    """Add two numbers together.
    
    Args:
        a: First number
        b: Second number
        
    Returns:
        Sum of a and b
    """
    return calculator.add(a, b)


@mcp.tool()
def subtract(a: Union[int, float], b: Union[int, float]) -> float:
    """Subtract b from a.
    
    Args:
        a: Number to subtract from
        b: Number to subtract
        
    Returns:
        Difference of a and b
    """
    return calculator.subtract(a, b)


@mcp.tool()
def multiply(a: Union[int, float], b: Union[int, float]) -> float:
    """Multiply two numbers.
    
    Args:
        a: First number
        b: Second number
        
    Returns:
        Product of a and b
    """
    return calculator.multiply(a, b)


@mcp.tool()
def divide(a: Union[int, float], b: Union[int, float]) -> float:
    """Divide a by b.
    
    Args:
        a: Dividend
        b: Divisor
        
    Returns:
        Quotient of a and b
    """
    return calculator.divide(a, b)


@mcp.tool()
def power(base: Union[int, float], exponent: Union[int, float]) -> float:
    """Raise base to the power of exponent.
    
    Args:
        base: Base number
        exponent: Exponent
        
    Returns:
        base raised to the power of exponent
    """
    return calculator.power(base, exponent)


@mcp.tool()
def get_user(user_id: int) -> dict:
    """Get user information by ID.
    
    Args:
        user_id: The user's ID
        
    Returns:
        User data or None if not found
    """
    return data_fetcher.get_user_by_id(user_id) or {}


@mcp.tool()
def get_all_users(active_only: bool = False) -> list:
    """Get all users.
    
    Args:
        active_only: If True, return only active users
        
    Returns:
        List of user data
    """
    return data_fetcher.get_all_users(active_only)


@mcp.tool()
def get_product(product_id: int) -> dict:
    """Get product information by ID.
    
    Args:
        product_id: The product's ID
        
    Returns:
        Product data or None if not found
    """
    return data_fetcher.get_product_by_id(product_id) or {}


@mcp.tool()
def get_weather(city: str) -> dict:
    """Get weather data for a city.
    
    Args:
        city: The city name
        
    Returns:
        Weather data
    """
    return data_fetcher.get_weather_data(city)


@mcp.tool()
def uppercase(text: str) -> str:
    """Convert text to uppercase.
    
    Args:
        text: Input text
        
    Returns:
        Uppercase text
    """
    return text_processor.to_uppercase(text)


@mcp.tool()
def lowercase(text: str) -> str:
    """Convert text to lowercase.
    
    Args:
        text: Input text
        
    Returns:
        Lowercase text
    """
    return text_processor.to_lowercase(text)


@mcp.tool()
def reverse_text(text: str) -> str:
    """Reverse the text.
    
    Args:
        text: Input text
        
    Returns:
        Reversed text
    """
    return text_processor.reverse(text)


@mcp.tool()
def count_words(text: str) -> int:
    """Count words in text.
    
    Args:
        text: Input text
        
    Returns:
        Number of words
    """
    return text_processor.count_words(text)


@mcp.tool()
def word_frequency(text: str, top_n: int = 10) -> dict:
    """Calculate word frequency in text.
    
    Args:
        text: Input text
        top_n: Number of top words to return
        
    Returns:
        Dictionary of word frequencies
    """
    return text_processor.word_frequency(text, top_n)


@mcp.resource("config://server")
def get_server_config() -> str:
    """Get server configuration information."""
    return f"""
    MCP Server Configuration:
    - Environment: {config.environment}
    - Region: {config.aws_region}
    - Log Level: {config.log_level}
    """


logger.info("MCP Server initialized with all tools")

if __name__ == "__main__":
    mcp.run()

