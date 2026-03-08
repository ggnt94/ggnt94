"""
Price Monitor — Automation Script
Periodically checks prices and triggers alerts/actions via the API.
Run standalone: python automation/price_monitor.py
"""

import asyncio
import httpx
import argparse
import json
from datetime import datetime

API_BASE = "http://localhost:8000"


async def fetch_products(client: httpx.AsyncClient) -> list:
    r = await client.get(f"{API_BASE}/api/products")
    r.raise_for_status()
    return r.json()["products"]


async def fetch_analytics(client: httpx.AsyncClient) -> dict:
    r = await client.get(f"{API_BASE}/api/analytics/summary")
    r.raise_for_status()
    return r.json()


async def auto_restock(client: httpx.AsyncClient, threshold: int = 5, qty: int = 50) -> dict:
    r = await client.post(
        f"{API_BASE}/api/automation/restock",
        params={"threshold": threshold, "restock_quantity": qty}
    )
    r.raise_for_status()
    return r.json()


async def bulk_discount(client: httpx.AsyncClient, category: str, pct: float) -> dict:
    r = await client.post(
        f"{API_BASE}/api/automation/bulk-price-update",
        json={"category": category, "discount_percent": pct}
    )
    r.raise_for_status()
    return r.json()


async def monitor_loop(interval: int, restock_threshold: int, restock_qty: int):
    """Main monitoring loop — runs every `interval` seconds."""
    print(f"[{ts()}] Price Monitor started (interval={interval}s, restock_threshold={restock_threshold})")
    async with httpx.AsyncClient(timeout=10) as client:
        while True:
            try:
                analytics = await fetch_analytics(client)
                products = analytics["products"]
                orders = analytics["orders"]

                print(f"\n[{ts()}] ── Status ──────────────────────────────────")
                print(f"  Products  : {products['total']} total | {products['out_of_stock']} out-of-stock | {products['low_stock']} low-stock")
                print(f"  Orders    : {orders['total']} total | Revenue: ${orders['total_revenue']:.2f}")

                # Auto-restock if any low-stock products exist
                if products["low_stock"] > 0:
                    print(f"  ⚠  {products['low_stock']} products with low stock — triggering auto-restock...")
                    result = await auto_restock(client, restock_threshold, restock_qty)
                    print(f"  ✓  Restocked {len(result.get('restocked', []))} products")

            except httpx.ConnectError:
                print(f"[{ts()}] ✗ Cannot connect to API at {API_BASE}. Is the server running?")
            except Exception as e:
                print(f"[{ts()}] ✗ Error: {e}")

            await asyncio.sleep(interval)


async def one_shot_report():
    """Print a single analytics report and exit."""
    async with httpx.AsyncClient(timeout=10) as client:
        try:
            products_data = await fetch_products(client)
            analytics = await fetch_analytics(client)

            print("\n" + "=" * 60)
            print("  E-COMMERCE AUTOMATION — STORE REPORT")
            print("=" * 60)
            print(f"  Generated: {ts()}")
            print()
            print(f"  PRODUCTS ({analytics['products']['total']} total)")
            print(f"    Out of stock : {analytics['products']['out_of_stock']}")
            print(f"    Low stock    : {analytics['products']['low_stock']}")
            if analytics['products']['categories']:
                print("    Categories   :")
                for cat, info in analytics['products']['categories'].items():
                    print(f"      {cat:20s} {info['count']} products, stock value: ${info['total_value']:.2f}")

            print()
            print(f"  ORDERS ({analytics['orders']['total']} total)")
            print(f"    Total revenue: ${analytics['orders']['total_revenue']:.2f}")
            if analytics['orders']['by_status']:
                print("    By status    :")
                for status, count in analytics['orders']['by_status'].items():
                    print(f"      {status:15s} {count}")

            print()
            print("  LOW-STOCK PRODUCTS (stock ≤ 5)")
            low_stock = [p for p in products_data if p["stock"] <= 5]
            if low_stock:
                for p in low_stock:
                    marker = "❌" if p["stock"] == 0 else "⚠ "
                    print(f"    {marker} {p['name'][:40]:40s} stock={p['stock']}  price=${p['price']:.2f}")
            else:
                print("    ✓ All products have sufficient stock")

            print("=" * 60 + "\n")

        except httpx.ConnectError:
            print(f"✗ Cannot connect to API at {API_BASE}. Is the server running?")
        except Exception as e:
            print(f"✗ Error generating report: {e}")


def ts():
    return datetime.now().strftime("%Y-%m-%d %H:%M:%S")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="E-commerce Price Monitor & Automation Agent")
    parser.add_argument("--mode", choices=["report", "monitor"], default="report",
                        help="report: one-shot report | monitor: continuous loop")
    parser.add_argument("--interval", type=int, default=60,
                        help="Monitoring interval in seconds (default: 60)")
    parser.add_argument("--restock-threshold", type=int, default=5,
                        help="Stock threshold for auto-restock (default: 5)")
    parser.add_argument("--restock-qty", type=int, default=50,
                        help="Units to add when restocking (default: 50)")
    args = parser.parse_args()

    if args.mode == "report":
        asyncio.run(one_shot_report())
    else:
        asyncio.run(monitor_loop(args.interval, args.restock_threshold, args.restock_qty))
