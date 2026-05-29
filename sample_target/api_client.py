"""
Sample Target — API Client Module
Contains intentional bugs for BugSage AI to detect and fix.
"""
import json


# Simulated in-memory user store
_users = {
    1: {"id": 1, "name": "Alice Chen", "email": "alice@example.com", "role": "admin"},
    2: {"id": 2, "name": "Bob Kumar", "email": "bob@example.com", "role": "user"},
    3: {"id": 3, "name": "Carol Smith", "email": "carol@example.com", "role": "user"},
}

# Simulated product store + in-memory cache
_products = {
    1: {"id": 1, "name": "Laptop", "price": 999.99, "stock": 10},
    2: {"id": 2, "name": "Mouse", "price": 29.99, "stock": 100},
}
_product_cache = {}


def fetch_user_data(user_id: int):
    """Fetch user data by ID.
    
    BUG: Returns None for missing users instead of raising UserNotFoundError.
    Callers like render_profile() assume a dict is returned and crash with AttributeError.
    """
    user = _users.get(user_id)
    return user  # BUG: returns None silently, should raise UserNotFoundError


def render_profile(user_id: int) -> str:
    """Render a user profile string."""
    user = fetch_user_data(user_id)
    # This crashes with AttributeError when user is None
    return f"Profile: {user['name']} ({user['email']}) - Role: {user['role']}"


def get_product(product_id: int):
    """Get a product, using cache if available."""
    if product_id in _product_cache:
        return _product_cache[product_id]
    product = _products.get(product_id)
    if product:
        _product_cache[product_id] = product
    return product


def update_product(product_id: int, data: dict) -> bool:
    """Update product data.
    
    BUG: Does not invalidate the cache after update.
    Subsequent calls to get_product() return stale data.
    """
    if product_id not in _products:
        return False
    _products[product_id].update(data)
    # BUG: missing: _product_cache.pop(product_id, None)
    return True


def search_users(query: str) -> list:
    """Search users by name.
    
    BUG: Vulnerable to injection in a real DB scenario (simulated here).
    Should use parameterized queries / safe filtering.
    """
    # In a real DB: cursor.execute("SELECT * FROM users WHERE name = '" + query + "'")  # UNSAFE
    # Simulated: filter in-memory but demonstrates the pattern
    results = []
    for user in _users.values():
        if query.lower() in user["name"].lower():
            results.append(user)
    return results
