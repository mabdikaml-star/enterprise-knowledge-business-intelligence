/* ==========================================================================
   Decision Support System (Module G)
   Renders prioritised recommendations, their evidence and the rulebook.
   ========================================================================== */

(function () {
  "use strict";

  const E = window.EKBI;
  let severityFilter = "all";
  let payload = null;

  const LABEL = { critical: "Critical", warning: "Warning", info: "Awareness" };

  function kpi(id, value, foot, negative) {
    const el = document.getElementById(id);
    if (!el) return;
    el.textContent = value;
    el.classList.toggle("negative", Boolean(negative));
    const footEl = document.getElementById(`${id}-foot`);
    if (footEl && foot) footEl.textContent = foot;
  }

  function render() {
    if (!payload) return;
    const items = payload.items.filter((item) =>
      severityFilter === "all" || item.severity === severityFilter);

    const list = document.getElementById("rec-list");
    if (!items.length) {
      list.innerHTML = '<div class="empty-state">No recommendations at this severity. ' +
        'That is a good sign — it means the underlying rules found nothing to flag.</div>';
      return;
    }

    list.innerHTML = items.map((item) => {
      const evidence = (item.evidence || []).map((row) =>
        `<li><span>${E.esc(row.metric)}:</span> <strong>${E.esc(String(row.value))}</strong></li>`
      ).join("");
      return `
        <article class="rec ${E.esc(item.severity)}">
          <div class="rec-stripe"></div>
          <div class="rec-body">
            <div class="rec-head">
              <h4>${E.esc(item.title)}</h4>
              <span class="badge badge-${item.severity === "critical" ? "red" : item.severity === "warning" ? "amber" : "blue"}">
                ${LABEL[item.severity] || item.severity}
              </span>
              <span class="rec-rule">${E.esc(item.rule.replace(/_/g, " "))}</span>
            </div>
            <ul class="rec-evidence">${evidence}</ul>
            <div class="rec-action"><strong>Recommended action.</strong> ${E.esc(item.recommended_action)}</div>
            <div class="rec-foot">
              <span>Impact: ${E.esc(item.impact || "—")}</span>
              <a href="${E.esc(item.link)}">Open ${E.esc(item.module)} →</a>
            </div>
          </div>
        </article>`;
    }).join("");
  }

  function renderRules(rules, thresholds) {
    const body = document.getElementById("rule-body");
    if (!body) return;
    body.innerHTML = rules.map((rule) => `
      <tr>
        <td><strong class="small">${E.esc(rule.name)}</strong><span class="sub">${E.esc(rule.id)}</span></td>
        <td class="small muted">${E.esc(rule.description)}</td>
        <td class="small muted">${E.esc(rule.module)}</td>
      </tr>`).join("");

    const thresholdList = document.getElementById("dss-thresholds");
    if (thresholdList && thresholds) {
      thresholdList.innerHTML = Object.keys(thresholds).map((key) =>
        `<li><span>${E.esc(key.replace(/_/g, " "))}:</span> <strong>${E.esc(String(thresholds[key]))}</strong></li>`
      ).join("");
    }
  }

  function wireFilters() {
    const container = document.getElementById("dss-filters");
    if (!container) return;
    container.querySelectorAll("[data-severity]").forEach((chip) => {
      chip.addEventListener("click", () => {
        severityFilter = chip.dataset.severity;
        container.querySelectorAll("[data-severity]").forEach((other) =>
          other.classList.toggle("active", other === chip));
        render();
      });
    });
  }

  async function load() {
    try {
      const [data, rulebook] = await E.all([
        "/api/dss/recommendations",
        "/api/dss/rules",
      ]);
      payload = data;

      kpi("kpi-rec-critical", E.number(data.counts.critical), "Act this week", data.counts.critical > 0);
      kpi("kpi-rec-warning", E.number(data.counts.warning), "Act this month");
      kpi("kpi-rec-info", E.number(data.counts.info), "Monitor");
      kpi("kpi-rec-rules", E.number(rulebook.rules.length), "In the rulebook");

      E.setText("dss-summary-line",
        `${data.total} recommendations from ${rulebook.rules.length} rules — ` +
        `${data.counts.critical} critical, ${data.counts.warning} warnings, ${data.counts.info} for awareness.`);
      E.setText("dss-period", data.period ? `Trading month ${E.monthLong(data.period)}` : "Current");

      render();
      renderRules(rulebook.rules, rulebook.thresholds);
      E.markLoaded("Live data");
    } catch (err) {
      const list = document.getElementById("rec-list");
      if (list) {
        list.innerHTML = `<div class="notice notice-danger">Unable to run the decision rules: ${E.esc(err.message)}</div>`;
      }
      E.setText("dss-summary-line", "Decision support is unavailable right now.");
    }
  }

  document.addEventListener("DOMContentLoaded", () => {
    wireFilters();
    load();
  });
})();
