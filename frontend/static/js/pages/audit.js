/* ==========================================================================
   Audit Trail
   Administrators see every entry; Management sees an action summary.
   ========================================================================== */

(function () {
  "use strict";

  const E = window.EKBI;

  async function load() {
    try {
      const data = await E.get("/api/audit/recent?limit=100");

      E.setText("audit-mode", data.mode === "full" ? "Full detail" : "Action summary");

      if (data.mode === "full") {
        const entries = data.entries;
        const logins = entries.filter((e) => e.action === "LOGIN").length;
        const distinct = new Set(entries.map((e) => e.action)).size;

        E.kpi("kpi-audit-total", E.number(entries.length), "Loaded from the audit log");
        E.kpi("kpi-audit-logins", E.number(logins), "Successful authentication events");
        E.kpi("kpi-audit-actions", E.number(distinct), "Distinct event types");

        E.setText("audit-summary-line",
          `${entries.length} most recent events, from ${entries.length ? E.date(entries[entries.length - 1].created_at) : "—"} to ${entries.length ? E.date(entries[0].created_at) : "—"}.`);

        document.getElementById("audit-head").innerHTML =
          "<tr><th>When</th><th>User</th><th>Action</th><th>Entity</th><th>Details</th><th>IP</th></tr>";

        document.getElementById("audit-body").innerHTML = entries.map((e) => `
          <tr>
            <td class="nowrap small muted">${E.date(e.created_at)} ${String(e.created_at || "").slice(11, 16)}</td>
            <td>${e.user ? `<strong>${E.esc(e.user)}</strong>` : '<span class="muted">Anonymous</span>'}</td>
            <td><span class="badge ${e.action === "LOGIN_FAILED" ? "badge-red" : "badge-grey"}">${E.esc(e.action)}</span></td>
            <td class="small muted">${E.esc(e.entity_type || "—")}${e.entity_id ? ` #${e.entity_id}` : ""}</td>
            <td class="small muted">${E.esc(e.details || "—")}</td>
            <td class="mono small">${E.esc(e.ip_address || "—")}</td>
          </tr>`).join("");
      } else {
        const actions = data.actions;
        const total = actions.reduce((sum, a) => sum + a.count, 0);

        E.kpi("kpi-audit-total", E.number(total), "Events in the audit log");
        E.kpi("kpi-audit-logins", E.number((actions.find((a) => a.action === "LOGIN") || {}).count || 0),
          "Successful authentication events");
        E.kpi("kpi-audit-actions", E.number(actions.length), "Distinct event types");

        E.setText("audit-summary-line", "Management view: event counts by action type.");

        document.getElementById("audit-head").innerHTML =
          "<tr><th>Action</th><th class='num'>Events</th><th>Last occurred</th></tr>";

        document.getElementById("audit-body").innerHTML = actions.map((a) => `
          <tr>
            <td><span class="badge badge-grey">${E.esc(a.action)}</span></td>
            <td class="num">${E.number(a.count)}</td>
            <td class="small muted">${a.last_occurred ? E.date(a.last_occurred) : "—"}</td>
          </tr>`).join("");
      }

      E.markLoaded("Live data");
    } catch (err) {
      E.error("audit-body", err.message);
      E.setText("audit-summary-line", `Unable to load the audit trail: ${err.message}`);
    }
  }

  document.addEventListener("DOMContentLoaded", load);
})();
