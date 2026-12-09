/* ==========================================================================
   Supplier Intelligence (Module D)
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

  function meterClass(pct) {
    if (pct === null || pct === undefined) return "";
    if (pct >= 90) return "good";
    if (pct >= 75) return "warn";
    return "bad";
  }

  async function load() {
    try {
      const [performance, spend] = await E.all([
        "/api/suppliers/performance",
        "/api/suppliers/spend-by-category",
      ]);

      const suppliers = performance.suppliers;
      const totalSpend = suppliers.reduce((sum, s) => sum + Number(s.total_spend || 0), 0);
      const totalOrders = suppliers.reduce((sum, s) => sum + Number(s.orders || 0), 0);
      const received = suppliers.reduce((sum, s) => sum + Number(s.received || 0), 0);
      const onTime = suppliers.reduce((sum, s) => sum + Number(s.on_time || 0), 0);
      const avgOnTime = received ? (onTime / received) * 100 : 0;

      E.kpi("kpi-sup-count", E.number(suppliers.length), `${E.number(spend.categories.length)} spend categories`);
      E.kpi("kpi-sup-spend", E.zar(totalSpend), "Incl. VAT · purchase orders");
      E.kpi("kpi-sup-ontime", `${E.pctValue(avgOnTime)}%`,
        `${E.number(received)} received orders`, { negative: avgOnTime < 80 });
      E.kpi("kpi-sup-orders", E.number(totalOrders),
        `${E.number(suppliers.reduce((s, x) => s + Number(x.pending || 0), 0))} pending`);

      E.setText("supplier-summary-line",
        `${suppliers.length} suppliers delivered ${E.number(received)} purchase orders with an average on-time rate of ${E.pctValue(avgOnTime)}%.`);

      document.getElementById("supplier-body").innerHTML = suppliers.map((s) => `
        <tr>
          <td><strong>${E.esc(s.supplier_name)}</strong><span class="sub">${E.esc(s.supplier_code)} · ${E.esc(s.province || "")}</span></td>
          <td class="small muted">${E.esc(s.category || "—")}</td>
          <td class="num">${E.number(s.orders)}</td>
          <td class="num">${E.zar(s.total_spend)}</td>
          <td>
            <div class="meter">
              <div class="meter-track">
                <div class="meter-fill ${meterClass(s.on_time_pct)}"
                     style="width:${Math.max(0, Math.min(100, s.on_time_pct || 0))}%;"></div>
              </div>
              <span class="meter-label">${s.on_time_pct === null ? "—" : E.pctValue(s.on_time_pct) + "%"}</span>
            </div>
          </td>
          <td class="num">${s.score_gap === null ? "—" : (s.score_gap > 0 ? "+" : "") + E.pctValue(s.score_gap)}</td>
        </tr>`).join("");

      C.doughnut("chart-supplier-category",
        spend.categories.map((c) => c.category),
        spend.categories.map((c) => c.total_spend),
        { cutout: "58%" });
      hideLoading("chart-supplier-category");

      E.markLoaded("Live data");
    } catch (err) {
      E.error("supplier-body", err.message);
      E.setText("supplier-summary-line", `Unable to load supplier data: ${err.message}`);
    }
  }

  document.addEventListener("DOMContentLoaded", load);
})();
