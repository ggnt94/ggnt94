/* ── E-commerce Automation Dashboard ─────────────────────────────────────── */

const API = '';  // same origin

// ── State ──────────────────────────────────────────────────────────────────
let allProducts = [];
let allOrders = [];

// ── Init ───────────────────────────────────────────────────────────────────
document.addEventListener('DOMContentLoaded', () => {
  setupNav();
  loadAll();
  setInterval(loadAll, 30000); // auto-refresh every 30s
});

function setupNav() {
  document.querySelectorAll('.nav-btn').forEach(btn => {
    btn.addEventListener('click', () => showSection(btn.dataset.section));
  });
}

async function loadAll() {
  await Promise.all([loadProducts(), loadOrders(), loadAnalytics(), loadAlerts(), loadLogs()]);
  populateCategoryFilter();
  populateCategorySelect();
  populateProductSelects();
}

// ── Section navigation ─────────────────────────────────────────────────────
function showSection(name) {
  document.querySelectorAll('.section').forEach(s => s.classList.remove('active'));
  document.querySelectorAll('.nav-btn').forEach(b => b.classList.remove('active'));
  const section = document.getElementById(name);
  if (section) section.classList.add('active');
  document.querySelectorAll(`.nav-btn[data-section="${name}"]`).forEach(b => b.classList.add('active'));
}

// ── API helpers ────────────────────────────────────────────────────────────
async function apiFetch(path, opts = {}) {
  const res = await fetch(API + path, {
    headers: { 'Content-Type': 'application/json' },
    ...opts
  });
  if (!res.ok) {
    const err = await res.json().catch(() => ({ detail: res.statusText }));
    throw new Error(err.detail || 'Request failed');
  }
  return res.json();
}

// ── Toast ──────────────────────────────────────────────────────────────────
let toastTimer;
function showToast(msg, type = 'success') {
  const t = document.getElementById('toast');
  t.textContent = msg;
  t.className = `toast ${type}`;
  clearTimeout(toastTimer);
  toastTimer = setTimeout(() => t.classList.add('hidden'), 3500);
}

// ── Products ───────────────────────────────────────────────────────────────
async function loadProducts() {
  try {
    const data = await apiFetch('/api/products');
    allProducts = data.products;
    renderProducts(allProducts);
  } catch (e) { console.error('loadProducts:', e); }
}

function renderProducts(products) {
  const tbody = document.getElementById('products-body');
  if (!products.length) {
    tbody.innerHTML = `<tr><td colspan="6"><div class="empty-state"><div class="empty-icon">📦</div>No hay productos. ¡Agrega el primero!</div></td></tr>`;
    return;
  }
  tbody.innerHTML = products.map(p => `
    <tr>
      <td><code>${p.sku}</code></td>
      <td>${escHtml(p.name)}</td>
      <td>${escHtml(p.category) || '<span style="color:var(--text-muted)">—</span>'}</td>
      <td>$${p.price.toFixed(2)}</td>
      <td class="${p.stock === 0 ? 'stock-zero' : p.stock <= 5 ? 'stock-low' : ''}">${p.stock}</td>
      <td>
        <div class="td-actions">
          <button class="btn btn-secondary" onclick="editProduct('${p.id}')">Editar</button>
          <button class="btn btn-danger" onclick="deleteProduct('${p.id}', '${escHtml(p.name)}')">Eliminar</button>
        </div>
      </td>
    </tr>
  `).join('');
}

function filterProducts() {
  const q = document.getElementById('product-search').value.toLowerCase();
  const cat = document.getElementById('category-filter').value;
  const filtered = allProducts.filter(p =>
    (!q || p.name.toLowerCase().includes(q) || p.sku.toLowerCase().includes(q)) &&
    (!cat || p.category === cat)
  );
  renderProducts(filtered);
}

function populateCategoryFilter() {
  const cats = [...new Set(allProducts.map(p => p.category).filter(Boolean))].sort();
  const sel = document.getElementById('category-filter');
  const current = sel.value;
  sel.innerHTML = '<option value="">Todas las categorías</option>' +
    cats.map(c => `<option value="${escHtml(c)}" ${c === current ? 'selected' : ''}>${escHtml(c)}</option>`).join('');
}

function populateCategorySelect() {
  const cats = [...new Set(allProducts.map(p => p.category).filter(Boolean))].sort();
  const sel = document.getElementById('bulk-category');
  const current = sel.value;
  sel.innerHTML = cats.map(c => `<option value="${escHtml(c)}" ${c === current ? 'selected' : ''}>${escHtml(c)}</option>`).join('') ||
    '<option value="">Sin categorías</option>';
}

function populateProductSelects() {
  const opts = allProducts.map(p =>
    `<option value="${p.id}">${escHtml(p.name)} ($${p.price.toFixed(2)}) - Stock: ${p.stock}</option>`
  ).join('') || '<option value="">Sin productos</option>';
  document.getElementById('alert-product').innerHTML = opts;
  document.querySelectorAll('.order-product-select').forEach(s => { s.innerHTML = opts; });
}

function showModal(id) {
  document.getElementById(id).classList.remove('hidden');
}

function closeModal(id) {
  document.getElementById(id).classList.add('hidden');
  if (id === 'modal-product') {
    document.getElementById('product-form').reset();
    document.getElementById('product-id').value = '';
    document.getElementById('modal-product-title').textContent = 'Nuevo Producto';
  }
  if (id === 'modal-order') {
    document.getElementById('order-form').reset();
    resetOrderItems();
  }
}

async function saveProduct(e) {
  e.preventDefault();
  const pid = document.getElementById('product-id').value;
  const body = {
    name: document.getElementById('p-name').value,
    description: document.getElementById('p-description').value,
    price: parseFloat(document.getElementById('p-price').value),
    stock: parseInt(document.getElementById('p-stock').value),
    category: document.getElementById('p-category').value,
    sku: document.getElementById('p-sku').value,
    image_url: document.getElementById('p-image').value
  };
  try {
    if (pid) {
      await apiFetch(`/api/products/${pid}`, { method: 'PATCH', body: JSON.stringify(body) });
      showToast('Producto actualizado ✓');
    } else {
      await apiFetch('/api/products', { method: 'POST', body: JSON.stringify(body) });
      showToast('Producto creado ✓');
    }
    closeModal('modal-product');
    await loadAll();
  } catch (err) {
    showToast(err.message, 'error');
  }
}

function editProduct(pid) {
  const p = allProducts.find(x => x.id === pid);
  if (!p) return;
  document.getElementById('product-id').value = p.id;
  document.getElementById('p-name').value = p.name;
  document.getElementById('p-description').value = p.description;
  document.getElementById('p-price').value = p.price;
  document.getElementById('p-stock').value = p.stock;
  document.getElementById('p-category').value = p.category;
  document.getElementById('p-sku').value = p.sku;
  document.getElementById('p-image').value = p.image_url;
  document.getElementById('modal-product-title').textContent = 'Editar Producto';
  showSection('products');
  showModal('modal-product');
}

async function deleteProduct(pid, name) {
  if (!confirm(`¿Eliminar "${name}"?`)) return;
  try {
    await apiFetch(`/api/products/${pid}`, { method: 'DELETE' });
    showToast('Producto eliminado');
    await loadAll();
  } catch (err) {
    showToast(err.message, 'error');
  }
}

// ── Orders ─────────────────────────────────────────────────────────────────
async function loadOrders() {
  try {
    const data = await apiFetch('/api/orders');
    allOrders = data.orders;
    renderOrders(allOrders);
  } catch (e) { console.error('loadOrders:', e); }
}

const STATUS_LABELS = {
  pending: 'Pendiente', processing: 'En proceso',
  shipped: 'Enviado', delivered: 'Entregado', cancelled: 'Cancelado'
};

function renderOrders(orders) {
  const tbody = document.getElementById('orders-body');
  if (!orders.length) {
    tbody.innerHTML = `<tr><td colspan="7"><div class="empty-state"><div class="empty-icon">🛒</div>No hay pedidos aún</div></td></tr>`;
    return;
  }
  tbody.innerHTML = orders.map(o => `
    <tr>
      <td><code>${o.id.slice(0,8)}</code></td>
      <td>${escHtml(o.customer_name)}</td>
      <td>${o.items.length} item${o.items.length !== 1 ? 's' : ''}</td>
      <td>$${o.total.toFixed(2)}</td>
      <td><span class="badge badge-${o.status}">${STATUS_LABELS[o.status] || o.status}</span></td>
      <td>${new Date(o.created_at).toLocaleDateString('es-ES')}</td>
      <td>
        <select onchange="updateOrderStatus('${o.id}', this.value)" style="width:auto">
          ${['pending','processing','shipped','delivered','cancelled'].map(s =>
            `<option value="${s}" ${s === o.status ? 'selected' : ''}>${STATUS_LABELS[s]}</option>`
          ).join('')}
        </select>
      </td>
    </tr>
  `).join('');
}

function filterOrders() {
  const status = document.getElementById('order-status-filter').value;
  renderOrders(status ? allOrders.filter(o => o.status === status) : allOrders);
}

async function updateOrderStatus(oid, status) {
  try {
    await apiFetch(`/api/orders/${oid}/status?status=${status}`, { method: 'PATCH' });
    showToast(`Estado actualizado: ${STATUS_LABELS[status]}`);
    await loadAll();
  } catch (err) {
    showToast(err.message, 'error');
    await loadOrders();
  }
}

function addOrderItem() {
  const opts = allProducts.map(p =>
    `<option value="${p.id}">${escHtml(p.name)} ($${p.price.toFixed(2)})</option>`
  ).join('');
  const row = document.createElement('div');
  row.className = 'order-item-row';
  row.innerHTML = `
    <select class="order-product-select" required>${opts}</select>
    <input type="number" class="order-qty" min="1" value="1" required />
    <button type="button" class="btn-icon" onclick="removeOrderItem(this)">✕</button>
  `;
  document.getElementById('order-items').appendChild(row);
}

function removeOrderItem(btn) {
  const rows = document.querySelectorAll('.order-item-row');
  if (rows.length > 1) btn.closest('.order-item-row').remove();
}

function resetOrderItems() {
  const container = document.getElementById('order-items');
  const opts = allProducts.map(p =>
    `<option value="${p.id}">${escHtml(p.name)} ($${p.price.toFixed(2)})</option>`
  ).join('') || '<option value="">Sin productos</option>';
  container.innerHTML = `
    <div class="order-item-row">
      <select class="order-product-select" required>${opts}</select>
      <input type="number" class="order-qty" min="1" value="1" required />
      <button type="button" class="btn-icon" onclick="removeOrderItem(this)">✕</button>
    </div>
  `;
}

async function saveOrder(e) {
  e.preventDefault();
  const rows = document.querySelectorAll('.order-item-row');
  const items = Array.from(rows).map(row => ({
    product_id: row.querySelector('.order-product-select').value,
    quantity: parseInt(row.querySelector('.order-qty').value)
  }));
  const body = {
    customer_name: document.getElementById('o-name').value,
    customer_email: document.getElementById('o-email').value,
    shipping_address: document.getElementById('o-address').value,
    items
  };
  try {
    const order = await apiFetch('/api/orders', { method: 'POST', body: JSON.stringify(body) });
    showToast(`Pedido creado: $${order.total.toFixed(2)} ✓`);
    closeModal('modal-order');
    await loadAll();
  } catch (err) {
    showToast(err.message, 'error');
  }
}

// ── Automation ─────────────────────────────────────────────────────────────
async function bulkPriceUpdate() {
  const category = document.getElementById('bulk-category').value;
  const discount = parseFloat(document.getElementById('bulk-discount').value);
  if (!category) return showToast('Selecciona una categoría', 'warning');
  if (!discount || discount <= 0 || discount > 100) return showToast('Descuento inválido (1-100%)', 'warning');
  try {
    const res = await apiFetch('/api/automation/bulk-price-update', {
      method: 'POST',
      body: JSON.stringify({ category, discount_percent: discount })
    });
    showToast(`${res.message} (${discount}% de descuento)`);
    await loadAll();
  } catch (err) {
    showToast(err.message, 'error');
  }
}

async function autoRestock() {
  const threshold = parseInt(document.getElementById('restock-threshold')?.value ?? 5);
  const quantity = parseInt(document.getElementById('restock-quantity')?.value ?? 50);
  try {
    const res = await apiFetch(`/api/automation/restock?threshold=${threshold}&restock_quantity=${quantity}`, {
      method: 'POST'
    });
    if (res.restocked.length === 0) {
      showToast('No hay productos que necesiten restock', 'info');
    } else {
      showToast(`${res.message}`, 'success');
    }
    await loadAll();
  } catch (err) {
    showToast(err.message, 'error');
  }
}

async function createAlert() {
  const product_id = document.getElementById('alert-product').value;
  const target_price = parseFloat(document.getElementById('alert-price').value);
  const email = document.getElementById('alert-email').value;
  if (!product_id || !email) return showToast('Completa todos los campos', 'warning');
  try {
    await apiFetch('/api/automation/price-alerts', {
      method: 'POST',
      body: JSON.stringify({ product_id, target_price, email })
    });
    showToast('Alerta de precio creada ✓');
    await loadAlerts();
  } catch (err) {
    showToast(err.message, 'error');
  }
}

async function loadAlerts() {
  try {
    const data = await apiFetch('/api/automation/price-alerts');
    const container = document.getElementById('alerts-list');
    if (!data.alerts.length) {
      container.innerHTML = '<div style="color:var(--text-muted);font-size:12px;margin-top:0.5rem">Sin alertas configuradas</div>';
      return;
    }
    container.innerHTML = data.alerts.map(a => {
      const product = allProducts.find(p => p.id === a.product_id);
      return `
        <div class="alert-item">
          <span>${product ? escHtml(product.name) : a.product_id.slice(0,8)} — $${a.target_price.toFixed(2)}</span>
          <span style="color:var(--text-muted)">${a.email}</span>
        </div>
      `;
    }).join('');
  } catch (e) { console.error('loadAlerts:', e); }
}

// ── Analytics ──────────────────────────────────────────────────────────────
async function loadAnalytics() {
  try {
    const data = await apiFetch('/api/analytics/summary');
    document.getElementById('stat-products').textContent = data.products.total;
    document.getElementById('stat-orders').textContent = data.orders.total;
    document.getElementById('stat-revenue').textContent = `$${data.orders.total_revenue.toFixed(2)}`;
    document.getElementById('stat-low-stock').textContent = data.products.low_stock;

    renderBarChart('orders-chart', data.orders.by_status, STATUS_LABELS, [
      '#6366f1','#f59e0b','#3b82f6','#10b981','#ef4444'
    ]);

    const catData = {};
    const catColors = ['#6366f1','#10b981','#f59e0b','#3b82f6','#ef4444','#a78bfa'];
    Object.entries(data.products.categories).forEach(([k, v]) => { catData[k] = v.count; });
    renderBarChart('categories-chart', catData, {}, catColors);
  } catch (e) { console.error('loadAnalytics:', e); }
}

function renderBarChart(containerId, data, labels, colors) {
  const container = document.getElementById(containerId);
  const entries = Object.entries(data);
  if (!entries.length) {
    container.innerHTML = '<div style="color:var(--text-muted);text-align:center;padding:1rem">Sin datos</div>';
    return;
  }
  const maxVal = Math.max(...entries.map(([, v]) => v), 1);
  container.innerHTML = entries.map(([key, val], i) => `
    <div class="chart-bar-row">
      <div class="chart-label">${escHtml(labels[key] || key)}</div>
      <div class="chart-bar-wrap">
        <div class="chart-bar" style="width:${(val / maxVal * 100).toFixed(1)}%;background:${colors[i % colors.length]}"></div>
      </div>
      <div class="chart-value">${val}</div>
    </div>
  `).join('');
}

// ── Logs ───────────────────────────────────────────────────────────────────
async function loadLogs() {
  try {
    const eventType = document.getElementById('log-type-filter').value;
    const url = `/api/automation/logs?limit=100${eventType ? `&event_type=${eventType}` : ''}`;
    const data = await apiFetch(url);
    const container = document.getElementById('logs-container');
    if (!data.logs.length) {
      container.innerHTML = '<div class="empty-state"><div class="empty-icon">📋</div>No hay logs de automatización</div>';
      return;
    }
    container.innerHTML = data.logs.map(l => `
      <div class="log-entry ${l.event_type}">
        <div class="log-time">${new Date(l.timestamp).toLocaleString('es-ES')}</div>
        <div class="log-type">${l.event_type}</div>
        <div class="log-message">${escHtml(l.message)}</div>
      </div>
    `).join('');
  } catch (e) { console.error('loadLogs:', e); }
}

async function clearLogs() {
  if (!confirm('¿Eliminar todos los logs?')) return;
  try {
    await apiFetch('/api/automation/logs', { method: 'DELETE' });
    showToast('Logs eliminados');
    await loadLogs();
  } catch (err) {
    showToast(err.message, 'error');
  }
}

// ── Utility ────────────────────────────────────────────────────────────────
function escHtml(str) {
  return String(str ?? '')
    .replace(/&/g, '&amp;')
    .replace(/</g, '&lt;')
    .replace(/>/g, '&gt;')
    .replace(/"/g, '&quot;');
}

// Close modals when clicking backdrop
document.addEventListener('click', e => {
  if (e.target.classList.contains('modal')) {
    e.target.classList.add('hidden');
  }
});
