"""Tests for data fetcher tool."""

import pytest
from tools.data_fetcher import DataFetcherTool


@pytest.fixture
def data_fetcher():
    """Create a data fetcher tool instance."""
    return DataFetcherTool()


def test_get_user_by_id(data_fetcher):
    """Test getting user by ID."""
    user = data_fetcher.get_user_by_id(1)
    
    assert user is not None
    assert user["id"] == 1
    assert user["username"] == "john_doe"
    assert user["email"] == "john@example.com"


def test_get_user_by_id_not_found(data_fetcher):
    """Test getting non-existent user."""
    user = data_fetcher.get_user_by_id(999)
    
    assert user is None


def test_get_all_users(data_fetcher):
    """Test getting all users."""
    users = data_fetcher.get_all_users()
    
    assert len(users) >= 3
    assert all("id" in user for user in users)


def test_get_all_users_active_only(data_fetcher):
    """Test getting only active users."""
    users = data_fetcher.get_all_users(active_only=True)
    
    assert all(user.get("active", False) for user in users)


def test_get_product_by_id(data_fetcher):
    """Test getting product by ID."""
    product = data_fetcher.get_product_by_id(101)
    
    assert product is not None
    assert product["id"] == 101
    assert product["name"] == "Laptop Pro"


def test_get_product_by_id_not_found(data_fetcher):
    """Test getting non-existent product."""
    product = data_fetcher.get_product_by_id(999)
    
    assert product is None


def test_get_products_by_category(data_fetcher):
    """Test getting products by category."""
    products = data_fetcher.get_products_by_category("Electronics")
    
    assert len(products) >= 1
    assert all(p["category"] == "Electronics" for p in products)


def test_get_in_stock_products(data_fetcher):
    """Test getting in-stock products."""
    products = data_fetcher.get_in_stock_products()
    
    assert all(p.get("in_stock", False) for p in products)


def test_get_weather_data(data_fetcher):
    """Test getting weather data."""
    weather = data_fetcher.get_weather_data("Seattle")
    
    assert weather["city"] == "Seattle"
    assert "temperature" in weather
    assert "condition" in weather
    assert "humidity" in weather
    assert "timestamp" in weather


def test_get_time_series_data(data_fetcher):
    """Test getting time series data."""
    data = data_fetcher.get_time_series_data(days=5)
    
    assert len(data) == 5
    assert all("date" in point for point in data)
    assert all("value" in point for point in data)
    assert all("volume" in point for point in data)

