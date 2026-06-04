"""Mock Walmart business data used by tools and tests."""

ORDERS = {
    "WM1001": {
        "order_id": "WM1001",
        "customer_id": "C001",
        "item": "Air Fryer",
        "status": "delivered",
        "delivered_days_ago": 12,
        "eligible_for_return": True,
        "value": 89.99,
    },
    "WM2002": {
        "order_id": "WM2002",
        "customer_id": "C002",
        "item": "4K TV",
        "status": "delivered",
        "delivered_days_ago": 40,
        "eligible_for_return": False,
        "value": 599.99,
    },
    "WM3003": {
        "order_id": "WM3003",
        "customer_id": "C001",
        "item": "Baby Formula",
        "status": "shipped",
        "delivered_days_ago": None,
        "eligible_for_return": False,
        "value": 42.00,
    },
    "WM4004": {
        "order_id": "WM4004",
        "customer_id": "C001",
        "item": "Coffee Maker",
        "status": "delivered",
        "delivered_days_ago": 45,
        "eligible_for_return": False,
        "value": 79.99,
    },
    "WM5005": {
        "order_id": "WM5005",
        "customer_id": "C001",
        "item": "Nintendo Switch",
        "status": "processing",
        "delivered_days_ago": 0,
        "eligible_for_return": False,
        "value": 299.99,
    },
}

INVENTORY = {
    "air fryer": {"store_id": "store_100", "count": 6, "in_stock": True},
    "baby formula": {"store_id": "store_100", "count": 2, "in_stock": True},
    "4k tv": {"store_id": "store_200", "count": 0, "in_stock": False},
    "ps5": {"store_id": "store_100", "count": 12, "in_stock": True},
    "macbook pro": {"store_id": "store_100", "count": 0, "in_stock": False},
    "airpods": {"store_id": "store_100", "count": 2, "in_stock": True},
}
