"""Calculator tool for basic arithmetic operations."""

import logging
from typing import Union

logger = logging.getLogger(__name__)


class CalculatorTool:
    """Perform basic arithmetic calculations."""

    def __init__(self):
        self.name = "calculator"
        self.description = "Perform basic arithmetic operations"
        logger.info("Calculator tool initialized")

    def add(self, a: Union[int, float], b: Union[int, float]) -> float:
        """Add two numbers.
        
        Args:
            a: First number
            b: Second number
            
        Returns:
            Sum of a and b
        """
        result = float(a) + float(b)
        logger.debug(f"Addition: {a} + {b} = {result}")
        return result

    def subtract(self, a: Union[int, float], b: Union[int, float]) -> float:
        """Subtract b from a.
        
        Args:
            a: Number to subtract from
            b: Number to subtract
            
        Returns:
            Difference of a and b
        """
        result = float(a) - float(b)
        logger.debug(f"Subtraction: {a} - {b} = {result}")
        return result

    def multiply(self, a: Union[int, float], b: Union[int, float]) -> float:
        """Multiply two numbers.
        
        Args:
            a: First number
            b: Second number
            
        Returns:
            Product of a and b
        """
        result = float(a) * float(b)
        logger.debug(f"Multiplication: {a} * {b} = {result}")
        return result

    def divide(self, a: Union[int, float], b: Union[int, float]) -> float:
        """Divide a by b.
        
        Args:
            a: Dividend
            b: Divisor
            
        Returns:
            Quotient of a and b
            
        Raises:
            ValueError: If b is zero
        """
        if b == 0:
            logger.error("Division by zero attempted")
            raise ValueError("Cannot divide by zero")
        
        result = float(a) / float(b)
        logger.debug(f"Division: {a} / {b} = {result}")
        return result

    def power(self, base: Union[int, float], exponent: Union[int, float]) -> float:
        """Raise base to the power of exponent.
        
        Args:
            base: Base number
            exponent: Exponent
            
        Returns:
            base raised to the power of exponent
        """
        result = float(base) ** float(exponent)
        logger.debug(f"Power: {base} ^ {exponent} = {result}")
        return result

    def modulo(self, a: Union[int, float], b: Union[int, float]) -> float:
        """Calculate a modulo b.
        
        Args:
            a: Dividend
            b: Divisor
            
        Returns:
            Remainder of a divided by b
            
        Raises:
            ValueError: If b is zero
        """
        if b == 0:
            logger.error("Modulo by zero attempted")
            raise ValueError("Cannot perform modulo with zero divisor")
        
        result = float(a) % float(b)
        logger.debug(f"Modulo: {a} % {b} = {result}")
        return result

