"""
API Tests — E-commerce Automation
Run: pytest tests/ -v
"""

import pytest
from fastapi.testclient import TestClient
import sys
import os

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from backend.main import app, products, orders, price_alerts, automation_logs

client = TestClient(app)


@pytest.fixture(autouse=True)
def clear_state():
    """Reset in-memory state before each test."""
    products.clear()
    orders.clear()
    price_alerts.clear()
    automation_logs.clear()
    yield


# ── Products ───────────────────────────────────────────────────────────────

def make_product(**kwargs):
    data = {"name": "Test Product", "price": 10.0, "stock": 100, "category": "Test", "description": "", "sku": "", "image_url": ""}
    data.update(kwargs)
    return client.post("/api/products", json=data)


def test_create_product():
    r = make_product(name="Laptop", price=999.99, stock=10)
    assert r.status_code == 201
    body = r.json()
    assert body["name"] == "Laptop"
    assert body["price"] == 999.99
    assert body["stock"] == 10
    assert body["id"]
    assert body["sku"].startswith("SKU-")


def test_list_products():
    make_product(name="P1", category="A")
    make_product(name="P2", category="B")
    r = client.get("/api/products")
    assert r.status_code == 200
    assert r.json()["total"] == 2


def test_list_products_filter_category():
    make_product(name="P1", category="Electronics")
    make_product(name="P2", category="Clothing")
    r = client.get("/api/products?category=Electronics")
    assert r.json()["total"] == 1
    assert r.json()["products"][0]["name"] == "P1"


def test_list_products_filter_in_stock():
    make_product(name="In Stock", stock=10)
    make_product(name="Out of Stock", stock=0)
    r = client.get("/api/products?in_stock=true")
    assert r.json()["total"] == 1
    assert r.json()["products"][0]["name"] == "In Stock"


def test_get_product():
    pid = make_product().json()["id"]
    r = client.get(f"/api/products/{pid}")
    assert r.status_code == 200
    assert r.json()["id"] == pid


def test_get_product_not_found():
    r = client.get("/api/products/nonexistent")
    assert r.status_code == 404


def test_update_product():
    pid = make_product(price=10.0).json()["id"]
    r = client.patch(f"/api/products/{pid}", json={"price": 20.0, "stock": 50})
    assert r.status_code == 200
    assert r.json()["price"] == 20.0
    assert r.json()["stock"] == 50


def test_delete_product():
    pid = make_product().json()["id"]
    r = client.delete(f"/api/products/{pid}")
    assert r.status_code == 200
    assert client.get(f"/api/products/{pid}").status_code == 404


def test_create_product_invalid_price():
    r = client.post("/api/products", json={"name": "Bad", "price": -5, "stock": 10})
    assert r.status_code == 422


# ── Orders ─────────────────────────────────────────────────────────────────

def make_order(product_id, quantity=1, **kwargs):
    data = {
        "customer_name": "Test Customer",
        "customer_email": "test@example.com",
        "shipping_address": "123 Test St",
        "items": [{"product_id": product_id, "quantity": quantity}]
    }
    data.update(kwargs)
    return client.post("/api/orders", json=data)


def test_create_order():
    pid = make_product(price=25.0, stock=10).json()["id"]
    r = make_order(pid, quantity=2)
    assert r.status_code == 201
    body = r.json()
    assert body["total"] == 50.0
    assert body["status"] == "pending"
    assert body["items"][0]["subtotal"] == 50.0
    # stock should be decremented
    assert client.get(f"/api/products/{pid}").json()["stock"] == 8


def test_create_order_insufficient_stock():
    pid = make_product(stock=1).json()["id"]
    r = make_order(pid, quantity=5)
    assert r.status_code == 400


def test_update_order_status():
    pid = make_product(stock=10).json()["id"]
    oid = make_order(pid).json()["id"]
    r = client.patch(f"/api/orders/{oid}/status?status=shipped")
    assert r.status_code == 200
    assert r.json()["status"] == "shipped"


def test_update_order_invalid_status():
    pid = make_product(stock=10).json()["id"]
    oid = make_order(pid).json()["id"]
    r = client.patch(f"/api/orders/{oid}/status?status=unknown")
    assert r.status_code == 400


# ── Automation ─────────────────────────────────────────────────────────────

def test_bulk_price_update():
    make_product(price=100.0, category="Electronics")
    make_product(price=200.0, category="Electronics")
    make_product(price=50.0, category="Clothing")
    r = client.post("/api/automation/bulk-price-update",
                    json={"category": "Electronics", "discount_percent": 10})
    assert r.status_code == 200
    body = r.json()
    assert len(body["updates"]) == 2
    for u in body["updates"]:
        assert u["new_price"] < u["old_price"]


def test_auto_restock():
    make_product(name="Low Stock", stock=3)
    make_product(name="Good Stock", stock=50)
    r = client.post("/api/automation/restock?threshold=5&restock_quantity=20")
    assert r.status_code == 200
    body = r.json()
    assert len(body["restocked"]) == 1
    assert body["restocked"][0]["name"] == "Low Stock"
    assert body["restocked"][0]["new_stock"] == 23


def test_price_alert_created():
    pid = make_product(price=50.0).json()["id"]
    r = client.post("/api/automation/price-alerts",
                    json={"product_id": pid, "target_price": 30.0, "email": "user@test.com"})
    assert r.status_code == 201
    body = r.json()
    assert body["target_price"] == 30.0


def test_price_alert_triggered_on_update():
    pid = make_product(price=50.0).json()["id"]
    client.post("/api/automation/price-alerts",
                json={"product_id": pid, "target_price": 30.0, "email": "user@test.com"})
    client.patch(f"/api/products/{pid}", json={"price": 25.0})
    # Check that a PRICE_ALERT log was created
    logs_r = client.get("/api/automation/logs?event_type=PRICE_ALERT")
    assert logs_r.json()["total"] >= 1


# ── Analytics ──────────────────────────────────────────────────────────────

def test_analytics_summary():
    make_product(category="Electronics", price=100.0, stock=10)
    pid = make_product(category="Clothing", price=50.0, stock=5).json()["id"]
    make_order(pid)
    r = client.get("/api/analytics/summary")
    assert r.status_code == 200
    body = r.json()
    assert body["products"]["total"] == 2
    assert body["orders"]["total"] == 1
    assert body["orders"]["total_revenue"] == 50.0


def test_logs_endpoint():
    make_product()
    r = client.get("/api/automation/logs")
    assert r.status_code == 200
    assert r.json()["total"] >= 1


def test_clear_logs():
    make_product()
    client.delete("/api/automation/logs")
    r = client.get("/api/automation/logs")
    assert r.json()["total"] == 0
