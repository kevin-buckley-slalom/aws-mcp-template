"""Tests for calculator tool."""

import pytest
from tools.calculator import CalculatorTool


@pytest.fixture
def calculator():
    """Create a calculator tool instance."""
    return CalculatorTool()


def test_add(calculator):
    """Test addition."""
    assert calculator.add(2, 3) == 5
    assert calculator.add(-1, 1) == 0
    assert calculator.add(0.1, 0.2) == pytest.approx(0.3)


def test_subtract(calculator):
    """Test subtraction."""
    assert calculator.subtract(5, 3) == 2
    assert calculator.subtract(0, 5) == -5
    assert calculator.subtract(10.5, 2.5) == 8.0


def test_multiply(calculator):
    """Test multiplication."""
    assert calculator.multiply(2, 3) == 6
    assert calculator.multiply(-2, 3) == -6
    assert calculator.multiply(0.5, 4) == 2.0


def test_divide(calculator):
    """Test division."""
    assert calculator.divide(6, 2) == 3
    assert calculator.divide(5, 2) == 2.5
    assert calculator.divide(1, 3) == pytest.approx(0.333333, rel=1e-5)


def test_divide_by_zero(calculator):
    """Test division by zero raises error."""
    with pytest.raises(ValueError, match="Cannot divide by zero"):
        calculator.divide(5, 0)


def test_power(calculator):
    """Test power operation."""
    assert calculator.power(2, 3) == 8
    assert calculator.power(5, 2) == 25
    assert calculator.power(2, -1) == 0.5


def test_modulo(calculator):
    """Test modulo operation."""
    assert calculator.modulo(10, 3) == 1
    assert calculator.modulo(20, 7) == 6
    assert calculator.modulo(15, 5) == 0


def test_modulo_by_zero(calculator):
    """Test modulo by zero raises error."""
    with pytest.raises(ValueError, match="Cannot perform modulo with zero divisor"):
        calculator.modulo(5, 0)

