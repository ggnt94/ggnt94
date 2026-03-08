# AutoShop — E-commerce Automation

Panel de administración con API REST para automatizar la gestión de una tienda en línea.

## Características

- **Gestión de Productos** — CRUD completo con categorías, SKU y control de stock
- **Gestión de Pedidos** — Creación, seguimiento de estado y descuento automático de inventario
- **Automatización**
  - Descuento masivo por categoría (ej. -15% a toda Electrónica)
  - Auto-restock: repone automáticamente productos con stock bajo umbral
  - Alertas de precio: notificación cuando un producto baja de precio objetivo
- **Analytics** — Dashboard con métricas de productos, pedidos e ingresos
- **Logs** — Registro de todos los eventos de automatización

## Inicio rápido

```bash
# 1. Instalar dependencias
pip install -r requirements.txt

# 2. Iniciar la API
uvicorn backend.main:app --reload

# 3. Abrir el dashboard
# http://localhost:8000

# 4. (Opcional) Cargar datos de ejemplo
python automation/seed_data.py

# 5. (Opcional) Monitor de precios en tiempo real
python automation/price_monitor.py --mode monitor --interval 60
```

## API Endpoints

| Método | Ruta | Descripción |
|--------|------|-------------|
| GET | `/api/products` | Listar productos (filtros: category, in_stock) |
| POST | `/api/products` | Crear producto |
| PATCH | `/api/products/{id}` | Actualizar producto |
| DELETE | `/api/products/{id}` | Eliminar producto |
| GET | `/api/orders` | Listar pedidos (filtro: status) |
| POST | `/api/orders` | Crear pedido |
| PATCH | `/api/orders/{id}/status` | Actualizar estado del pedido |
| POST | `/api/automation/bulk-price-update` | Descuento masivo por categoría |
| POST | `/api/automation/restock` | Auto-restock de stock bajo |
| POST | `/api/automation/price-alerts` | Crear alerta de precio |
| GET | `/api/analytics/summary` | Resumen de métricas |
| GET | `/api/automation/logs` | Logs de automatización |

Documentación interactiva: `http://localhost:8000/docs`

## Tests

```bash
pytest tests/ -v
```

## Estructura del proyecto

```
ggnt94/
├── backend/
│   └── main.py              # FastAPI app + endpoints
├── frontend/
│   ├── templates/
│   │   └── index.html       # Dashboard SPA
│   └── static/
│       ├── css/style.css
│       └── js/app.js
├── automation/
│   ├── price_monitor.py     # Agente de monitoreo de precios
│   └── seed_data.py         # Datos de ejemplo
├── tests/
│   └── test_api.py          # Tests con pytest
└── requirements.txt
```
