/* ==========================================================================
   Financial Intelligence (Module E)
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

  function varianceBadge(variance) {
    if (variance === null || variance === undefined) return "—";
    if (variance > 0) {
      return `<span class="badge badge-red">+${E.zar(Math.abs(variance))}</span>`;
    }
    return `<span class="badge badge-green">-${E.zar(Math.abs(variance))}</span>`;
  }

  async function load() {
    try {
      const [summary, monthly, budget] = await E.all([
        "/api/finance/summary",
        "/api/finance/monthly",
        "/api/finance/budget-vs-actual",
      ]);

      E.kpi("kpi-fin-income", E.zar(summary.total_income), `${summary.income_by_category.length} income categories`);
      E.kpi("kpi-fin-expenses", E.zar(summary.total_expenses), `${summary.expenses_by_category.length} expense categories`);
      E.kpi("kpi-fin-result", E.zar(summary.net_result),
        `${summary.net_result >= 0 ? "Profit" : "Loss"} for the period`,
        { negative: summary.net_result < 0 });
      E.kpi("kpi-fin-margin", `${E.pctValue(summary.net_margin_pct)}%`, "Net margin on income",
        { negative: summary.net_margin_pct < 0 });

      E.setText("finance-summary-line",
        `${E.zar(summary.total_income)} income against ${E.zar(summary.total_expenses)} expenses across ${monthly.monthly.length} months.`);

      const labels = monthly.monthly.map((m) => E.monthShort(m.month));
      C.combo("chart-fin-performance", labels,
        [
          { label: "Income", data: monthly.monthly.map((m) => m.income), color: C.COLOR.green },
          { label: "Expenses", data: monthly.monthly.map((m) => m.expenses), color: C.COLOR.slate },
        ],
        [{ label: "Profit", data: monthly.monthly.map((m) => m.profit), color: C.COLOR.blue }]);
      hideLoading("chart-fin-performance");

      const expenses = [...summary.expenses_by_category].sort((a, b) => b.total - a.total);
      C.bar("chart-fin-expenses",
        expenses.map((x) => x.category),
        [{ label: "Expenses", data: expenses.map((x) => x.total), color: C.COLOR.red }],
        { horizontal: true });
      hideLoading("chart-fin-expenses");

      document.getElementById("budget-body").innerHTML = budget.budget.slice(0, 24).map((b) => `
        <tr>
          <td>${E.esc(b.department_name)}</td>
          <td class="small muted">${E.esc(b.category)}</td>
          <td class="small muted">${b.budget_year}-${String(b.budget_month).padStart(2, "0")}</td>
          <td class="num">${E.zar(b.budgeted_amount)}</td>
          <td class="num">${E.zar(b.actual_amount)}</td>
          <td class="num">${varianceBadge(b.variance)}</td>
          <td class="num">${b.variance_pct === null ? "—" : E.pctValue(b.variance_pct) + "%"}</td>
        </tr>`).join("");

      document.getElementById("income-body").innerHTML = summary.income_by_category.map((c) => `
        <tr>
          <td><strong>${E.esc(c.category)}</strong></td>
          <td class="num">${E.number(c.transactions)}</td>
          <td class="num">${E.zar(c.total)}</td>
        </tr>`).join("");

      E.markLoaded("Live data");
    } catch (err) {
      E.error("budget-body", err.message);
      E.setText("finance-summary-line", `Unable to load financial data: ${err.message}`);
    }
  }

  document.addEventListener("DOMContentLoaded", load);
})();
