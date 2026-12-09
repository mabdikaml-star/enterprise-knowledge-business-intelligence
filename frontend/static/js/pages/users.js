/* ==========================================================================
   User Management (Administrator)
   ========================================================================== */

(function () {
  "use strict";

  const E = window.EKBI;

  const roleClass = {
    Administrator: "badge-red",
    Management: "badge-purple",
    Analyst: "badge-blue",
    "Department Employee": "badge-grey",
  };

  async function load() {
    try {
      const data = await E.get("/api/admin/users");
      const body = document.getElementById("users-body");

      body.innerHTML = data.users.map((u) => `
        <tr>
          <td class="mono">${E.esc(u.employee_number)}</td>
          <td><strong>${E.esc(u.full_name)}</strong><span class="sub">${E.esc(u.email)}</span></td>
          <td><span class="badge ${roleClass[u.role] || "badge-grey"}">${E.esc(u.role)}</span></td>
          <td class="small muted">${E.esc(u.department || "—")}</td>
          <td>${u.is_active
            ? '<span class="badge badge-green"><span class="status-dot ok"></span>Active</span>'
            : '<span class="badge badge-red"><span class="status-dot bad"></span>Inactive</span>'}</td>
          <td class="num small muted">${u.last_login_at ? E.date(u.last_login_at) : "—"}</td>
        </tr>`).join("");

      E.markLoaded("Live data");
    } catch (err) {
      E.error("users-body", err.message);
    }
  }

  document.addEventListener("DOMContentLoaded", load);
})();
