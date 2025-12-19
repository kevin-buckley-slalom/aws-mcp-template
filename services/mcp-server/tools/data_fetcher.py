"""Data fetcher tool for retrieving mock data."""

import logging
import json
from typing import Dict, List, Any, Optional
from datetime import datetime, timedelta
import random

logger = logging.getLogger(__name__)


class DataFetcherTool:
    """Fetch and retrieve mock data from various sources."""

    def __init__(self):
        self.name = "data_fetcher"
        self.description = "Fetch data from various mock data sources"
        logger.info("Data fetcher tool initialized")
        
        self._mock_users = self._generate_mock_users()
        self._mock_products = self._generate_mock_products()

    def _generate_mock_users(self) -> List[Dict[str, Any]]:
        """Generate mock user data."""
        users = [
            {
                "id": 1,
                "username": "john_doe",
                "email": "john@example.com",
                "full_name": "John Doe",
                "role": "admin",
                "active": True,
            },
            {
                "id": 2,
                "username": "jane_smith",
                "email": "jane@example.com",
                "full_name": "Jane Smith",
                "role": "user",
                "active": True,
            },
            {
                "id": 3,
                "username": "bob_wilson",
                "email": "bob@example.com",
                "full_name": "Bob Wilson",
                "role": "user",
                "active": False,
            },
        ]
        return users

    def _generate_mock_products(self) -> List[Dict[str, Any]]:
        """Generate mock product data."""
        products = [
            {
                "id": 101,
                "name": "Laptop Pro",
                "category": "Electronics",
                "price": 1299.99,
                "in_stock": True,
                "quantity": 45,
            },
            {
                "id": 102,
                "name": "Wireless Mouse",
                "category": "Electronics",
                "price": 29.99,
                "in_stock": True,
                "quantity": 150,
            },
            {
                "id": 103,
                "name": "Office Chair",
                "category": "Furniture",
                "price": 299.99,
                "in_stock": False,
                "quantity": 0,
            },
            {
                "id": 104,
                "name": "Desk Lamp",
                "category": "Furniture",
                "price": 49.99,
                "in_stock": True,
                "quantity": 75,
            },
        ]
        return products

    def get_user_by_id(self, user_id: int) -> Optional[Dict[str, Any]]:
        """Get a user by their ID.
        
        Args:
            user_id: The user's ID
            
        Returns:
            User data if found, None otherwise
        """
        user = next((u for u in self._mock_users if u["id"] == user_id), None)
        logger.debug(f"Fetched user with ID {user_id}: {user is not None}")
        return user

    def get_all_users(self, active_only: bool = False) -> List[Dict[str, Any]]:
        """Get all users.
        
        Args:
            active_only: If True, return only active users
            
        Returns:
            List of user data
        """
        if active_only:
            users = [u for u in self._mock_users if u.get("active", False)]
        else:
            users = self._mock_users
        
        logger.debug(f"Fetched {len(users)} users (active_only={active_only})")
        return users

    def get_product_by_id(self, product_id: int) -> Optional[Dict[str, Any]]:
        """Get a product by its ID.
        
        Args:
            product_id: The product's ID
            
        Returns:
            Product data if found, None otherwise
        """
        product = next((p for p in self._mock_products if p["id"] == product_id), None)
        logger.debug(f"Fetched product with ID {product_id}: {product is not None}")
        return product

    def get_products_by_category(self, category: str) -> List[Dict[str, Any]]:
        """Get all products in a category.
        
        Args:
            category: The product category
            
        Returns:
            List of products in the category
        """
        products = [p for p in self._mock_products if p["category"].lower() == category.lower()]
        logger.debug(f"Fetched {len(products)} products in category '{category}'")
        return products

    def get_in_stock_products(self) -> List[Dict[str, Any]]:
        """Get all products currently in stock.
        
        Returns:
            List of in-stock products
        """
        products = [p for p in self._mock_products if p.get("in_stock", False)]
        logger.debug(f"Fetched {len(products)} in-stock products")
        return products

    def get_weather_data(self, city: str) -> Dict[str, Any]:
        """Get mock weather data for a city.
        
        Args:
            city: The city name
            
        Returns:
            Mock weather data
        """
        temperatures = [15, 18, 20, 22, 25, 28, 30]
        conditions = ["Sunny", "Partly Cloudy", "Cloudy", "Rainy", "Stormy"]
        
        weather = {
            "city": city,
            "temperature": random.choice(temperatures),
            "condition": random.choice(conditions),
            "humidity": random.randint(40, 90),
            "wind_speed": round(random.uniform(5, 25), 1),
            "timestamp": datetime.utcnow().isoformat(),
        }
        
        logger.debug(f"Generated mock weather for {city}")
        return weather

    def get_time_series_data(self, days: int = 7) -> List[Dict[str, Any]]:
        """Generate mock time series data.
        
        Args:
            days: Number of days of data to generate
            
        Returns:
            List of time series data points
        """
        data = []
        base_value = 100
        
        for i in range(days):
            date = datetime.utcnow() - timedelta(days=days - i - 1)
            value = base_value + random.uniform(-10, 20)
            
            data.append({
                "date": date.strftime("%Y-%m-%d"),
                "value": round(value, 2),
                "volume": random.randint(1000, 10000),
            })
            
            base_value = value
        
        logger.debug(f"Generated {len(data)} time series data points")
        return data

