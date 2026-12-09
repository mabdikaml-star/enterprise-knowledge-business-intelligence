/* ==========================================================================
   Reports Centre (Module H)
   Renders the report catalogue with CSV / Excel / PDF download buttons.
   ========================================================================== */

(function () {
  "use strict";

  const E = window.EKBI;

  const FORMAT_ICON = { csv: "⤓", xlsx: "▦", pdf: "≣" };

  function render(reports) {
    const grid = document.getElementById("report-grid");
    if (!grid) return;

    grid.innerHTML = reports.map((report) => `
      <article class="card report-card">
        <div class="card-head">
          <h3>${E.esc(report.title)}</h3>
          <span class="badge badge-grey">${E.esc(report.module)}</span>
        </div>
        <p>${E.esc(report.description)}</p>
        <div class="report-meta">
          ${E.number(report.rows)} rows · ${report.department_scoped ? "Scoped to your department" : "Company-wide"}
        </div>
        <div class="report-formats">
          ${report.formats.map((format) =>
            `<a class="format-btn" href="/api/reports/${encodeURIComponent(report.code)}/download?format=${format}"
                title="Download ${E.esc(report.title)} as ${format.toUpperCase()}">
                ${FORMAT_ICON[format] || "⤓"} ${format.toUpperCase()}
              </a>`).join("")}
        </div>
      </article>`).join("");
  }

  async function load() {
    try {
      const data = await E.get("/api/reports");
      render(data.reports);

      const rows = data.reports.reduce((sum, r) => sum + Number(r.rows || 0), 0);
      E.kpi("kpi-rep-count", E.number(data.reports.length), "Available to you");
      E.kpi("kpi-rep-formats", E.number(data.formats.length), data.formats.map((f) => f.label).join(", "));
      E.kpi("kpi-rep-rows", E.number(rows), "Across all reports");
      E.kpi("kpi-rep-audited", "100%", "Written to the audit trail");

      E.setText("reports-summary-line",
        `${data.reports.length} reports, each available as CSV, Excel or PDF.` +
        (data.scope === "department" ? ` Your exports are scoped to ${data.department}.` : ""));
      E.setText("reports-scope",
        data.scope === "department" ? `Department scope · ${data.department}` : "Company-wide scope");

      E.markLoaded("Live data");
    } catch (err) {
      const grid = document.getElementById("report-grid");
      if (grid) {
        grid.innerHTML = `<div class="notice notice-danger">Unable to load reports: ${E.esc(err.message)}</div>`;
      }
      E.setText("reports-summary-line", "The Reports Centre is unavailable right now.");
    }
  }

  document.addEventListener("DOMContentLoaded", load);
})();
