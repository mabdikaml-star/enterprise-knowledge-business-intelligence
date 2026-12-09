/* ==========================================================================
   Inventory Intelligence (Module C)
   ========================================================================== */

(function () {
  "use strict";

  const E = window.EKBI;
  const C = E.charts;

  function hideLoading(canvasId) {
    const canvas = document.getElementById(canvasId);
    const box = canvas && canvas.closest("[data-chart]");
    if (box) {
      const loader = box.querySelector(".chart-loading");
      if (loader) loader.remove();
    }
  }

  async function loadSummary() {
    const summary = await E.get("/api/inventory/summary");

    E.kpi("kpi-inv-lines", E.number(summary.total_lines), `${summary.warehouses.length} warehouses`);
    E.kpi("kpi-inv-value", E.zar(summary.stock_at_cost),
      `Retail value ${E.zar(summary.stock_at_retail)}`);
    E.kpi("kpi-inv-low", E.number(summary.low_stock), "At or below reorder level",
      { negative: summary.low_stock > 0 });
    E.kpi("kpi-inv-out", E.number(summary.out_of_stock), "Zero on hand",
      { negative: summary.out_of_stock > 0 });

    E.setText("inventory-summary-line",
      `${E.number(summary.in_stock)} lines in stock, ${E.number(summary.low_stock)} low and ${E.number(summary.out_of_stock)} out of stock.`);
    E.setText("inv-low-badge", `${summary.low_stock} low`);
    E.setText("inv-out-badge", `${summary.out_of_stock} out of stock`);

    C.bar("chart-inv-warehouse",
      summary.warehouses.map((w) => w.warehouse),
      [{ label: "Units", data: summary.warehouses.map((w) => w.units), color: C.COLOR.blue }],
      { money: false, maxBarThickness: 42 });
    hideLoading("chart-inv-warehouse");

    C.doughnut("chart-inv-status",
      ["In Stock", "Low Stock", "Out of Stock"],
      [summary.in_stock, summary.low_stock, summary.out_of_stock],
      { colors: [C.COLOR.green, C.COLOR.amber, C.COLOR.red], cutout: "60%" });
    hideLoading("chart-inv-status");

    return summary;
  }

  async function loadAlerts() {
    const data = await E.get("/api/inventory/alerts");
    const body = document.getElementById("alerts-body");

    if (!data.alerts.length) {
      body.innerHTML = `<tr><td colspan="7" class="empty-state">No alerts — every line is above its reorder level.</td></tr>`;
      return;
    }

    body.innerHTML = data.alerts.map((a) => `
      <tr>
        <td><strong>${E.esc(a.product_name)}</strong><span class="sub">${E.esc(a.sku)}</span></td>
        <td class="small muted">${E.esc(a.category)}</td>
        <td class="small muted">${E.esc(a.warehouse)}</td>
        <td class="num">${E.number(a.quantity_on_hand)}</td>
        <td class="num">${E.number(a.reorder_level)}</td>
        <td class="num ${a.shortfall > 0 ? "" : ""}">${E.number(a.shortfall)}</td>
        <td>${E.stockBadge(a.status)}</td>
      </tr>`).join("");
  }

  async function loadStock(params = "") {
    const data = await E.get(`/api/inventory/stock?limit=100${params}`);
    const body = document.getElementById("stock-body");

    if (!data.stock.length) {
      body.innerHTML = `<tr><td colspan="9" class="empty-state">No stock lines match these filters.</td></tr>`;
      E.setText("stock-count", "");
      return;
    }

    body.innerHTML = data.stock.map((s) => `
      <tr>
        <td class="mono">${E.esc(s.sku)}</td>
        <td><strong>${E.esc(s.product_name)}</strong></td>
        <td class="small muted">${E.esc(s.category)}</td>
        <td class="small muted">${E.esc(s.warehouse)}</td>
        <td class="num">${E.number(s.quantity_on_hand)}</td>
        <td class="num">${E.number(s.quantity_reserved)}</td>
        <td class="num">${E.number(s.reorder_level)}</td>
        <td class="num">${E.zar(s.stock_value)}</td>
        <td>${E.stockBadge(s.status)}</td>
      </tr>`).join("");

    E.setText("stock-count", `Showing ${E.number(data.stock.length)} stock lines.`);
  }

  function initFilters() {
    const form = document.getElementById("stock-filters");
    const warehouse = document.getElementById("filter-warehouse");
    const status = document.getElementById("filter-status");

    form.addEventListener("submit", (event) => {
      event.preventDefault();
      const params = new URLSearchParams();
      if (warehouse.value) params.set("warehouse", warehouse.value);
      if (status.value) params.set("status", status.value);
      const query = params.toString();
      loadStock(query ? `&${query}` : "").catch((err) => E.error("stock-body", err.message));
    });

    document.getElementById("reset-filters").addEventListener("click", () => {
      warehouse.value = "";
      status.value = "";
      loadStock().catch((err) => E.error("stock-body", err.message));
    });
  }

  async function load() {
    try {
      await loadSummary();
      await loadAlerts();
      await loadStock();
      initFilters();
      E.markLoaded("Live data");
    } catch (err) {
      E.error("stock-body", err.message);
      E.setText("inventory-summary-line", `Unable to load inventory data: ${err.message}`);
    }
  }

  document.addEventListener("DOMContentLoaded", load);
})();
