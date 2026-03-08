"""
Seed Data Script — Populates the store with sample products and orders for demo/testing.
Run: python automation/seed_data.py
"""

import asyncio
import httpx

API_BASE = "http://localhost:8000"

SAMPLE_PRODUCTS = [
    {"name": "Laptop Pro 15\"", "description": "Laptop de alto rendimiento para profesionales", "price": 1299.99, "stock": 15, "category": "Electrónica", "sku": "ELEC-LP15"},
    {"name": "Teclado Mecánico RGB", "description": "Teclado gaming con switches Cherry MX", "price": 89.99, "stock": 42, "category": "Electrónica", "sku": "ELEC-KB01"},
    {"name": "Monitor 4K 27\"", "description": "Monitor UHD con panel IPS y 144Hz", "price": 549.00, "stock": 8, "category": "Electrónica", "sku": "ELEC-MON27"},
    {"name": "Auriculares Inalámbricos", "description": "Cancelación de ruido activa, 30h batería", "price": 199.99, "stock": 3, "category": "Electrónica", "sku": "ELEC-AUD01"},
    {"name": "Mouse Ergonómico", "description": "Diseño vertical para reducir fatiga", "price": 45.00, "stock": 0, "category": "Electrónica", "sku": "ELEC-MS01"},
    {"name": "Camiseta Básica Algodón", "description": "100% algodón orgánico, varios colores", "price": 19.99, "stock": 120, "category": "Ropa", "sku": "ROPA-CAM01"},
    {"name": "Pantalón Slim Fit", "description": "Jean de corte moderno, tela premium", "price": 49.99, "stock": 35, "category": "Ropa", "sku": "ROPA-PAN01"},
    {"name": "Zapatillas Running", "description": "Suela amortiguada para largas distancias", "price": 89.00, "stock": 4, "category": "Ropa", "sku": "ROPA-ZAP01"},
    {"name": "Silla de Oficina Ergonómica", "description": "Lumbar ajustable, reposabrazos 4D", "price": 349.00, "stock": 12, "category": "Muebles", "sku": "MUEB-SIL01"},
    {"name": "Escritorio Standing Desk", "description": "Altura ajustable eléctrica, 140x70cm", "price": 599.00, "stock": 6, "category": "Muebles", "sku": "MUEB-ESC01"},
    {"name": "Libro Python Avanzado", "description": "Guía completa para desarrolladores Python", "price": 34.99, "stock": 50, "category": "Libros", "sku": "LIB-PY01"},
    {"name": "Libro Clean Code", "description": "Principios de código limpio y mantenible", "price": 29.99, "stock": 28, "category": "Libros", "sku": "LIB-CC01"},
]


async def seed():
    async with httpx.AsyncClient(timeout=15) as client:
        print("Seeding products...")
        created_ids = []
        for p in SAMPLE_PRODUCTS:
            try:
                r = await client.post(f"{API_BASE}/api/products", json=p)
                r.raise_for_status()
                pid = r.json()["id"]
                created_ids.append(pid)
                print(f"  ✓ {p['name']}")
            except Exception as e:
                print(f"  ✗ {p['name']}: {e}")

        if len(created_ids) >= 3:
            print("\nSeeding sample orders...")
            orders = [
                {"customer_name": "Ana López", "customer_email": "ana@example.com",
                 "shipping_address": "Calle Mayor 10, Madrid, España",
                 "items": [{"product_id": created_ids[0], "quantity": 1},
                            {"product_id": created_ids[1], "quantity": 2}]},
                {"customer_name": "Carlos Ruiz", "customer_email": "carlos@example.com",
                 "shipping_address": "Av. Principal 55, Barcelona, España",
                 "items": [{"product_id": created_ids[5], "quantity": 3}]},
                {"customer_name": "María García", "customer_email": "maria@example.com",
                 "shipping_address": "C/ Gran Vía 100, Bilbao, España",
                 "items": [{"product_id": created_ids[8], "quantity": 1},
                            {"product_id": created_ids[10], "quantity": 2}]},
            ]
            for o in orders:
                try:
                    r = await client.post(f"{API_BASE}/api/orders", json=o)
                    r.raise_for_status()
                    order = r.json()
                    print(f"  ✓ Order for {o['customer_name']} — ${order['total']:.2f}")
                except Exception as e:
                    print(f"  ✗ Order for {o['customer_name']}: {e}")

        print("\n✅ Seed complete! Open http://localhost:8000 to view the dashboard.")


if __name__ == "__main__":
    asyncio.run(seed())
