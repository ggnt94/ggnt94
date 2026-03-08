"""
E-commerce Automation Backend API
FastAPI-based REST API for managing products, orders, and automation tasks.
"""

from fastapi import FastAPI, HTTPException, BackgroundTasks
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from pydantic import BaseModel, Field
from typing import Optional, List
from datetime import datetime
import uuid
import json
import os

app = FastAPI(
    title="E-commerce Automation API",
    description="API para automatización de tienda en línea",
    version="1.0.0"
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

# Mount frontend static files
frontend_path = os.path.join(os.path.dirname(__file__), "..", "frontend")
if os.path.exists(os.path.join(frontend_path, "static")):
    app.mount("/static", StaticFiles(directory=os.path.join(frontend_path, "static")), name="static")

# ── In-memory data store (replace with DB in production) ──────────────────────
products: dict = {}
orders: dict = {}
price_alerts: dict = {}
automation_logs: list = []


# ── Pydantic Models ────────────────────────────────────────────────────────────

class Product(BaseModel):
    name: str = Field(..., min_length=1, max_length=200)
    description: str = ""
    price: float = Field(..., gt=0)
    stock: int = Field(..., ge=0)
    category: str = ""
    sku: str = ""
    image_url: str = ""


class ProductUpdate(BaseModel):
    name: Optional[str] = None
    description: Optional[str] = None
    price: Optional[float] = Field(None, gt=0)
    stock: Optional[int] = Field(None, ge=0)
    category: Optional[str] = None
    image_url: Optional[str] = None


class OrderItem(BaseModel):
    product_id: str
    quantity: int = Field(..., gt=0)


class Order(BaseModel):
    customer_name: str = Field(..., min_length=1)
    customer_email: str
    items: List[OrderItem]
    shipping_address: str = ""


class PriceAlert(BaseModel):
    product_id: str
    target_price: float = Field(..., gt=0)
    email: str


class BulkPriceUpdate(BaseModel):
    category: str
    discount_percent: float = Field(..., gt=0, le=100)


# ── Helper functions ───────────────────────────────────────────────────────────

def log_event(event_type: str, message: str, data: dict = None):
    automation_logs.append({
        "id": str(uuid.uuid4()),
        "timestamp": datetime.now().isoformat(),
        "event_type": event_type,
        "message": message,
        "data": data or {}
    })


def check_price_alerts(product_id: str, new_price: float):
    triggered = []
    for alert_id, alert in price_alerts.items():
        if alert["product_id"] == product_id and new_price <= alert["target_price"]:
            triggered.append(alert)
            log_event("PRICE_ALERT", f"Alert triggered for product {product_id}", {
                "alert_id": alert_id,
                "target_price": alert["target_price"],
                "current_price": new_price,
                "email": alert["email"]
            })
    return triggered


# ── Root / Frontend ────────────────────────────────────────────────────────────

@app.get("/", include_in_schema=False)
async def root():
    index_path = os.path.join(frontend_path, "templates", "index.html")
    if os.path.exists(index_path):
        return FileResponse(index_path)
    return {"message": "E-commerce Automation API", "docs": "/docs"}


# ── Products endpoints ─────────────────────────────────────────────────────────

@app.get("/api/products", summary="List all products")
async def list_products(category: Optional[str] = None, in_stock: Optional[bool] = None):
    result = list(products.values())
    if category:
        result = [p for p in result if p["category"] == category]
    if in_stock is not None:
        result = [p for p in result if (p["stock"] > 0) == in_stock]
    return {"products": result, "total": len(result)}


@app.post("/api/products", status_code=201, summary="Create a new product")
async def create_product(product: Product):
    product_id = str(uuid.uuid4())
    product_data = {
        "id": product_id,
        "created_at": datetime.now().isoformat(),
        "updated_at": datetime.now().isoformat(),
        **product.model_dump()
    }
    if not product_data["sku"]:
        product_data["sku"] = f"SKU-{product_id[:8].upper()}"
    products[product_id] = product_data
    log_event("PRODUCT_CREATED", f"Product '{product.name}' created", {"product_id": product_id})
    return product_data


@app.get("/api/products/{product_id}", summary="Get a product by ID")
async def get_product(product_id: str):
    if product_id not in products:
        raise HTTPException(status_code=404, detail="Product not found")
    return products[product_id]


@app.patch("/api/products/{product_id}", summary="Update a product")
async def update_product(product_id: str, update: ProductUpdate, background_tasks: BackgroundTasks):
    if product_id not in products:
        raise HTTPException(status_code=404, detail="Product not found")
    changes = update.model_dump(exclude_none=True)
    old_price = products[product_id]["price"]
    products[product_id].update(changes)
    products[product_id]["updated_at"] = datetime.now().isoformat()
    if "price" in changes and changes["price"] != old_price:
        background_tasks.add_task(check_price_alerts, product_id, changes["price"])
        log_event("PRICE_CHANGED", f"Price changed for product {product_id}", {
            "old_price": old_price, "new_price": changes["price"]
        })
    return products[product_id]


@app.delete("/api/products/{product_id}", summary="Delete a product")
async def delete_product(product_id: str):
    if product_id not in products:
        raise HTTPException(status_code=404, detail="Product not found")
    deleted = products.pop(product_id)
    log_event("PRODUCT_DELETED", f"Product '{deleted['name']}' deleted", {"product_id": product_id})
    return {"message": "Product deleted", "product": deleted}


# ── Orders endpoints ───────────────────────────────────────────────────────────

@app.get("/api/orders", summary="List all orders")
async def list_orders(status: Optional[str] = None):
    result = list(orders.values())
    if status:
        result = [o for o in result if o["status"] == status]
    return {"orders": result, "total": len(result)}


@app.post("/api/orders", status_code=201, summary="Place a new order")
async def create_order(order: Order):
    # Validate products and stock
    order_items = []
    total = 0.0
    for item in order.items:
        if item.product_id not in products:
            raise HTTPException(status_code=404, detail=f"Product {item.product_id} not found")
        product = products[item.product_id]
        if product["stock"] < item.quantity:
            raise HTTPException(
                status_code=400,
                detail=f"Insufficient stock for '{product['name']}'. Available: {product['stock']}"
            )
        subtotal = product["price"] * item.quantity
        total += subtotal
        order_items.append({
            "product_id": item.product_id,
            "product_name": product["name"],
            "unit_price": product["price"],
            "quantity": item.quantity,
            "subtotal": subtotal
        })

    # Deduct stock
    for item in order.items:
        products[item.product_id]["stock"] -= item.quantity

    order_id = str(uuid.uuid4())
    order_data = {
        "id": order_id,
        "created_at": datetime.now().isoformat(),
        "updated_at": datetime.now().isoformat(),
        "status": "pending",
        "customer_name": order.customer_name,
        "customer_email": order.customer_email,
        "shipping_address": order.shipping_address,
        "items": order_items,
        "total": round(total, 2)
    }
    orders[order_id] = order_data
    log_event("ORDER_CREATED", f"Order placed by {order.customer_name}", {
        "order_id": order_id, "total": total, "items_count": len(order_items)
    })
    return order_data


@app.patch("/api/orders/{order_id}/status", summary="Update order status")
async def update_order_status(order_id: str, status: str):
    valid_statuses = ["pending", "processing", "shipped", "delivered", "cancelled"]
    if status not in valid_statuses:
        raise HTTPException(status_code=400, detail=f"Invalid status. Valid: {valid_statuses}")
    if order_id not in orders:
        raise HTTPException(status_code=404, detail="Order not found")
    old_status = orders[order_id]["status"]
    orders[order_id]["status"] = status
    orders[order_id]["updated_at"] = datetime.now().isoformat()
    log_event("ORDER_STATUS_CHANGED", f"Order {order_id} status: {old_status} → {status}", {
        "order_id": order_id, "old_status": old_status, "new_status": status
    })
    return orders[order_id]


# ── Automation endpoints ───────────────────────────────────────────────────────

@app.post("/api/automation/bulk-price-update", summary="Apply bulk discount to a category")
async def bulk_price_update(update: BulkPriceUpdate, background_tasks: BackgroundTasks):
    updated = []
    for pid, product in products.items():
        if product["category"] == update.category:
            old_price = product["price"]
            new_price = round(old_price * (1 - update.discount_percent / 100), 2)
            products[pid]["price"] = new_price
            products[pid]["updated_at"] = datetime.now().isoformat()
            updated.append({"product_id": pid, "name": product["name"],
                            "old_price": old_price, "new_price": new_price})
            background_tasks.add_task(check_price_alerts, pid, new_price)
    log_event("BULK_PRICE_UPDATE", f"Applied {update.discount_percent}% discount to '{update.category}'", {
        "category": update.category, "products_updated": len(updated)
    })
    return {"message": f"Updated {len(updated)} products", "updates": updated}


@app.post("/api/automation/restock", summary="Auto-restock low inventory products")
async def auto_restock(threshold: int = 5, restock_quantity: int = 50):
    restocked = []
    for pid, product in products.items():
        if product["stock"] <= threshold:
            old_stock = product["stock"]
            products[pid]["stock"] += restock_quantity
            products[pid]["updated_at"] = datetime.now().isoformat()
            restocked.append({"product_id": pid, "name": product["name"],
                               "old_stock": old_stock, "new_stock": products[pid]["stock"]})
    log_event("AUTO_RESTOCK", f"Restocked {len(restocked)} products (threshold={threshold})", {
        "threshold": threshold, "restock_quantity": restock_quantity, "restocked": len(restocked)
    })
    return {"message": f"Restocked {len(restocked)} products", "restocked": restocked}


@app.post("/api/automation/price-alerts", status_code=201, summary="Create a price alert")
async def create_price_alert(alert: PriceAlert):
    if alert.product_id not in products:
        raise HTTPException(status_code=404, detail="Product not found")
    alert_id = str(uuid.uuid4())
    price_alerts[alert_id] = {
        "id": alert_id,
        "created_at": datetime.now().isoformat(),
        **alert.model_dump()
    }
    log_event("PRICE_ALERT_CREATED", f"Price alert created for product {alert.product_id}", {
        "alert_id": alert_id, "target_price": alert.target_price
    })
    return price_alerts[alert_id]


@app.get("/api/automation/price-alerts", summary="List all price alerts")
async def list_price_alerts():
    return {"alerts": list(price_alerts.values()), "total": len(price_alerts)}


# ── Analytics endpoints ────────────────────────────────────────────────────────

@app.get("/api/analytics/summary", summary="Get store analytics summary")
async def analytics_summary():
    total_revenue = sum(o["total"] for o in orders.values() if o["status"] != "cancelled")
    orders_by_status = {}
    for o in orders.values():
        orders_by_status[o["status"]] = orders_by_status.get(o["status"], 0) + 1
    low_stock = [p for p in products.values() if p["stock"] <= 5]
    out_of_stock = [p for p in products.values() if p["stock"] == 0]
    categories = {}
    for p in products.values():
        cat = p["category"] or "Uncategorized"
        if cat not in categories:
            categories[cat] = {"count": 0, "total_value": 0}
        categories[cat]["count"] += 1
        categories[cat]["total_value"] += p["price"] * p["stock"]
    return {
        "products": {
            "total": len(products),
            "out_of_stock": len(out_of_stock),
            "low_stock": len(low_stock),
            "categories": categories
        },
        "orders": {
            "total": len(orders),
            "by_status": orders_by_status,
            "total_revenue": round(total_revenue, 2)
        },
        "automation": {
            "total_logs": len(automation_logs),
            "price_alerts": len(price_alerts)
        }
    }


@app.get("/api/automation/logs", summary="Get automation event logs")
async def get_logs(limit: int = 50, event_type: Optional[str] = None):
    logs = automation_logs[-limit:]
    if event_type:
        logs = [l for l in logs if l["event_type"] == event_type]
    return {"logs": list(reversed(logs)), "total": len(logs)}


@app.delete("/api/automation/logs", summary="Clear automation logs")
async def clear_logs():
    count = len(automation_logs)
    automation_logs.clear()
    return {"message": f"Cleared {count} log entries"}
