/* ==========================================================================
   Sales Intelligence (Module B)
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

  function productRows(products) {
    return products.map((p, i) => `
      <tr>
        <td class="muted">${i + 1}</td>
        <td><strong>${E.esc(p.product_name)}</strong><span class="sub">${E.esc(p.category)}</span></td>
        <td class="num">${E.number(p.units_sold)}</td>
        <td class="num">${E.zar(p.revenue)}</td>
        <td class="num">${p.margin_pct === null ? "—" : E.pctValue(p.margin_pct) + "%"}</td>
      </tr>`).join("");
  }

  async function load() {
    try {
      const [monthly, categories, best, worst, customers, statuses] = await E.all([
        "/api/sales/monthly",
        "/api/sales/by-category",
        "/api/sales/top-products?limit=10&order=desc",
        "/api/sales/top-products?limit=10&order=asc",
        "/api/sales/by-customer?limit=10",
        "/api/sales/by-status",
      ]);

      const rows = monthly.monthly;
      const revenue = rows.reduce((sum, r) => sum + Number(r.revenue_ex_vat), 0);
      const orders = rows.reduce((sum, r) => sum + Number(r.orders), 0);
      const units = rows.reduce((sum, r) => sum + Number(r.units_sold), 0);

      const last = rows[rows.length - 1];
      const prev = rows[rows.length - 2];
      const mom = prev && prev.revenue_ex_vat
        ? ((last.revenue_ex_vat - prev.revenue_ex_vat) / prev.revenue_ex_vat) * 100
        : null;

      E.kpi("kpi-sales-revenue", E.zar(revenue), `${E.trend(mom, "vs previous month")}`);
      E.kpi("kpi-sales-orders", E.number(orders), `${E.monthLong(last.month)} · ${E.number(last.orders)} orders`);
      E.kpi("kpi-sales-units", E.number(units), "Units across all products");
      E.kpi("kpi-sales-aov", E.zar(orders ? revenue / orders : 0), "Revenue per completed order");

      E.setText("sales-period", `${rows.length} trading months from ${E.monthLong(rows[0].month)} to ${E.monthLong(last.month)}.`);
      E.setText("sales-scope", "Company-wide");

      C.line("chart-sales-trend",
        rows.map((r) => E.monthShort(r.month)),
        [{ label: "Revenue", data: rows.map((r) => r.revenue_ex_vat), color: C.COLOR.blue, fill: true }]);
      hideLoading("chart-sales-trend");

      const sorted = [...categories.categories].sort((a, b) => b.revenue - a.revenue);
      C.bar("chart-sales-category",
        sorted.map((c) => c.category),
        [{ label: "Revenue", data: sorted.map((c) => c.revenue), color: C.COLOR.sky }],
        { horizontal: true, money: true });
      hideLoading("chart-sales-category");

      document.getElementById("best-sellers").innerHTML = productRows(best.products);
      document.getElementById("worst-sellers").innerHTML = productRows(worst.products);

      document.getElementById("top-customers").innerHTML = customers.customers.map((c) => `
        <tr>
          <td><strong>${E.esc(c.customer_name)}</strong><span class="sub">${E.esc(c.customer_code)}</span></td>
          <td><span class="badge badge-grey">${E.esc(c.customer_type)}</span></td>
          <td class="small muted">${E.esc(c.province)}</td>
          <td class="num">${E.number(c.orders)}</td>
          <td class="num">${E.zar(c.revenue)}</td>
        </tr>`).join("");

      C.doughnut("chart-sales-status",
        statuses.statuses.map((s) => s.status),
        statuses.statuses.map((s) => s.orders),
        { cutout: "60%" });
      hideLoading("chart-sales-status");

      E.markLoaded("Live data");
    } catch (err) {
      E.error("best-sellers", err.message);
      E.setText("sales-period", `Unable to load sales data: ${err.message}`);
    }
  }

  document.addEventListener("DOMContentLoaded", load);
})();
