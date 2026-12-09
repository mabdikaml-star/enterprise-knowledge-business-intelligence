/* ==========================================================================
   Executive Dashboard (Module A)
   Loads KPIs, charts and alert tables from the EKBI API.
   ========================================================================== */

(function () {
  "use strict";

  const E = window.EKBI;
  const C = E.charts;

  function hideLoading(container) {
    const loader = container.querySelector(".chart-loading");
    if (loader) loader.remove();
  }

  function renderKpis(data) {
    const t = data.totals;

    E.kpi("kpi-revenue", E.zar(t.revenue_ex_vat),
      `${E.trend(data.trends.revenue.mom_change_pct, "vs previous month")}`);

    E.kpi("kpi-profit", E.zar(t.net_profit),
      `${E.pctValue(t.net_margin_pct)}% net margin · ${E.pctValue(t.gross_margin_pct)}% gross`,
      { negative: t.net_profit < 0 });

    E.kpi("kpi-orders", E.number(t.orders),
      `${E.trend(data.trends.orders.mom_change_pct, "vs previous month")}`);

    E.kpi("kpi-inventory", E.zar(t.inventory_value),
      `${E.number(data.alerts.out_of_stock)} out of stock · ${E.number(data.alerts.low_stock)} low`);

    E.kpi("kpi-customers", E.number(t.active_customers), `Across all provinces`);
    E.kpi("kpi-suppliers", E.number(t.active_suppliers), `Approved vendors`);
    E.kpi("kpi-low", E.number(data.alerts.low_stock), "Below reorder level",
      { negative: data.alerts.low_stock > 0 });
    E.kpi("kpi-out", E.number(data.alerts.out_of_stock), "Zero on hand",
      { negative: data.alerts.out_of_stock > 0 });

    E.setText("period-badge", data.period.label);
    E.setText("scope-badge", data.scope === "department" ? "My department" : "Company-wide");
    E.setText("period-line",
      `Latest trading period ${data.period.label} · compared with ${data.period.previous_label} and ${data.period.year_ago_label}.`);
    E.setText("performance-note", `${data.period.label} · ex-VAT`);
  }

  function renderPerformanceChart(monthly) {
    const labels = monthly.map((m) => E.monthShort(m.month));
    C.combo("chart-performance", labels,
      [
        { label: "Income", data: monthly.map((m) => m.income), color: C.COLOR.blue },
        { label: "Expenses", data: monthly.map((m) => m.expenses), color: C.COLOR.slate },
      ],
      [
        { label: "Profit", data: monthly.map((m) => m.profit), color: C.COLOR.green },
      ]);
    hideLoading(document.getElementById("chart-performance").closest("[data-chart]"));
  }

  function renderCategoryChart(categories) {
    const labels = categories.map((c) => c.category);
    const values = categories.map((c) => c.revenue);
    C.doughnut("chart-category", labels, values, { cutout: "58%" });
    hideLoading(document.getElementById("chart-category").closest("[data-chart]"));
  }

  function renderOrdersChart(monthly) {
    const labels = monthly.map((m) => E.monthShort(m.month));
    C.bar("chart-orders", labels,
      [{ label: "Orders", data: monthly.map((m) => m.orders), color: C.COLOR.sky }],
      { money: false });
    hideLoading(document.getElementById("chart-orders").closest("[data-chart]"));
  }

  function renderAlerts(alerts) {
    const target = document.getElementById("alerts-list");
    if (!alerts.length) {
      target.innerHTML = `<div class="empty-state">No stock alerts — every line is above its reorder level.</div>`;
      return;
    }
    target.innerHTML = `
      <table class="table table-compact">
        <thead><tr><th>Product</th><th>Warehouse</th><th class="num">On hand</th><th>Status</th></tr></thead>
        <tbody>
          ${alerts.slice(0, 8).map((a) => `
            <tr>
              <td><strong>${E.esc(a.product_name)}</strong><span class="sub">${E.esc(a.sku)}</span></td>
              <td class="small muted">${E.esc(a.warehouse)}</td>
              <td class="num">${E.number(a.quantity_on_hand)}</td>
              <td>${E.stockBadge(a.status)}</td>
            </tr>`).join("")}
        </tbody>
      </table>`;
  }

  function renderTopProducts(products) {
    const body = document.getElementById("top-products");
    body.innerHTML = products.map((p) => `
      <tr>
        <td><strong>${E.esc(p.product_name)}</strong><span class="sub">${E.esc(p.category)}</span></td>
        <td class="num">${E.number(p.units_sold)}</td>
        <td class="num">${E.zar(p.revenue)}</td>
        <td class="num">${p.margin_pct === null ? "—" : E.pctValue(p.margin_pct) + "%"}</td>
      </tr>`).join("");
  }

  function renderRecentMonths(monthly) {
    const body = document.getElementById("recent-months");
    const rows = monthly.slice(-8).reverse();
    body.innerHTML = rows.map((row, i) => {
      const prev = monthly[monthly.length - 2 - i];
      const change = prev && prev.revenue_ex_vat
        ? ((row.revenue_ex_vat - prev.revenue_ex_vat) / prev.revenue_ex_vat) * 100
        : null;
      return `
        <tr>
          <td>${E.monthLong(row.month)}</td>
          <td class="num">${E.zar(row.revenue_ex_vat)}</td>
          <td class="num">${E.number(row.orders)}</td>
          <td class="num">${E.trend(change)}</td>
        </tr>`;
    }).join("");
  }

  async function load() {
    try {
      const [kpiData, financeMonthly, categories, salesMonthly, alerts] = await E.all([
        "/api/kpis",
        "/api/finance/monthly",
        "/api/sales/by-category",
        "/api/sales/monthly",
        "/api/inventory/alerts",
      ]);

      const [topProducts] = await E.all(["/api/sales/top-products?limit=8&order=desc"]);

      renderKpis(kpiData);
      renderPerformanceChart(financeMonthly.monthly);
      renderCategoryChart(categories.categories);
      renderOrdersChart(salesMonthly.monthly);
      renderAlerts(alerts.alerts);
      renderTopProducts(topProducts.products);
      renderRecentMonths(salesMonthly.monthly);

      E.markLoaded("Live data");
    } catch (err) {
      E.error("alerts-list", err.message);
      E.setText("period-line", `Unable to load dashboard data: ${err.message}`);
    }
  }

  document.addEventListener("DOMContentLoaded", load);
})();
