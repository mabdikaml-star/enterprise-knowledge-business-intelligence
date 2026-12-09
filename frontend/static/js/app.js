/* ==========================================================================
   EKBI — shared front-end helpers (Phase 5)
   Formatting, API access, navigation and KPI utilities.
   ========================================================================== */

(function () {
  "use strict";

  const EKBI = {
    /* ------------------------------------------------------------------
       API
       ------------------------------------------------------------------ */
    async get(url) {
      const res = await fetch(url, {
        credentials: "same-origin",
        headers: { Accept: "application/json" },
      });
      let body = null;
      try {
        body = await res.json();
      } catch (_) {
        /* non-JSON response */
      }
      if (!res.ok || !body || body.success !== true) {
        const message = body?.error?.message || `Request failed with HTTP ${res.status}`;
        const error = new Error(message);
        error.status = res.status;
        error.code = body?.error?.code || "HTTP_ERROR";
        throw error;
      }
      return body.data;
    },

    /** Run several API calls in parallel and return their data in order. */
    async all(calls) {
      return Promise.all(calls.map((c) => (typeof c === "string" ? EKBI.get(c) : c)));
    },

    /* ------------------------------------------------------------------
       South African formatting
       ------------------------------------------------------------------ */
    zar(value) {
      const v = Number(value || 0);
      return new Intl.NumberFormat("en-ZA", {
        style: "currency",
        currency: "ZAR",
        minimumFractionDigits: 2,
      }).format(v);
    },

    /** Compact Rand for chart axes: R 1,2m / R 850k / R 320 */
    zarCompact(value) {
      const v = Math.abs(Number(value || 0));
      const sign = Number(value) < 0 ? "-" : "";
      if (v >= 1e6) return `${sign}R ${(v / 1e6).toFixed(1).replace(".", ",")}m`;
      if (v >= 1e3) return `${sign}R ${Math.round(v / 1e3)}k`;
      return `${sign}R ${Math.round(v)}`;
    },

    /** Whole number with SA thousands separators (space). */
    number(value) {
      return new Intl.NumberFormat("en-ZA", { maximumFractionDigits: 0 }).format(Number(value || 0));
    },

    /** Decimal number with 1 dp. */
    decimal(value, dp = 1) {
      return new Intl.NumberFormat("en-ZA", {
        minimumFractionDigits: dp,
        maximumFractionDigits: dp,
      }).format(Number(value || 0));
    },

    /** Percentage without the sign, e.g. 6.4 */
    pctValue(value) {
      return new Intl.NumberFormat("en-ZA", { minimumFractionDigits: 1, maximumFractionDigits: 1 }).format(
        Number(value || 0)
      );
    },

    /* ------------------------------------------------------------------
       Dates (DD/MM/YYYY)
       ------------------------------------------------------------------ */
    date(value) {
      if (!value) return "—";
      const d = value instanceof Date ? value : new Date(value);
      if (Number.isNaN(d.getTime())) return String(value);
      const dd = String(d.getDate()).padStart(2, "0");
      const mm = String(d.getMonth() + 1).padStart(2, "0");
      return `${dd}/${mm}/${d.getFullYear()}`;
    },

    monthShort(iso) {
      if (!iso) return "—";
      const names = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"];
      const [y, m] = String(iso).split("-");
      return `${names[Number(m) - 1] || ""} ${y}`;
    },

    monthLong(iso) {
      if (!iso) return "—";
      const names = ["January", "February", "March", "April", "May", "June",
        "July", "August", "September", "October", "November", "December"];
      const [y, m] = String(iso).split("-");
      return `${names[Number(m) - 1] || ""} ${y}`;
    },

    /* ------------------------------------------------------------------
       DOM helpers
       ------------------------------------------------------------------ */
    $(selector, root = document) {
      return root.querySelector(selector);
    },

    $$(selector, root = document) {
      return Array.from(root.querySelectorAll(selector));
    },

    setText(id, text) {
      const el = document.getElementById(id);
      if (el) el.textContent = text;
      return el;
    },

    setHtml(id, html) {
      const el = document.getElementById(id);
      if (el) el.innerHTML = html;
      return el;
    },

    /** Fill a KPI card value + footnote. */
    kpi(id, value, footHtml, options = {}) {
      const el = document.getElementById(id);
      if (el) {
        el.textContent = value;
        el.classList.toggle("negative", Boolean(options.negative));
      }
      if (footHtml !== undefined) {
        const foot = document.getElementById(`${id}-foot`);
        if (foot) foot.innerHTML = footHtml;
      }
    },

    /** Build a trend chip: up (green), down (red) or flat. */
    trend(value, suffix = "") {
      if (value === null || value === undefined || Number.isNaN(Number(value))) {
        return `<span class="trend flat">—</span>`;
      }
      const v = Number(value);
      if (v > 0) {
        return `<span class="trend up">▲ ${EKBI.pctValue(v)}%</span><span>${suffix}</span>`;
      }
      if (v < 0) {
        return `<span class="trend down">▼ ${EKBI.pctValue(Math.abs(v))}%</span><span>${suffix}</span>`;
      }
      return `<span class="trend flat">0.0%</span><span>${suffix}</span>`;
    },

    /** Status badge for inventory lines. */
    stockBadge(status) {
      const map = {
        "In Stock": "badge-green",
        "Low Stock": "badge-amber",
        "Out of Stock": "badge-red",
      };
      const dot = status === "In Stock" ? "ok" : status === "Low Stock" ? "warn" : "bad";
      return `<span class="badge ${map[status] || "badge-grey"}"><span class="status-dot ${dot}"></span>${status}</span>`;
    },

    /** Escape text before inserting into HTML. */
    esc(value) {
      return String(value ?? "")
        .replace(/&/g, "&amp;")
        .replace(/</g, "&lt;")
        .replace(/>/g, "&gt;")
        .replace(/"/g, "&quot;");
    },

    /** Render a standard error notice inside a container. */
    error(id, message) {
      const el = document.getElementById(id);
      if (el) {
        el.innerHTML = `<div class="notice notice-danger">
          <span>Unable to load data: ${EKBI.esc(message)}</span></div>`;
      }
    },

    /* ------------------------------------------------------------------
       Data freshness
       ------------------------------------------------------------------ */
    markLoaded(label = "Live data") {
      const el = document.getElementById("refresh-label");
      if (el) {
        const now = new Date();
        const hh = String(now.getHours()).padStart(2, "0");
        const mm = String(now.getMinutes()).padStart(2, "0");
        const ss = String(now.getSeconds()).padStart(2, "0");
        el.textContent = `${label} · ${hh}:${mm}:${ss}`;
      }
    },
  };

  /* ------------------------------------------------------------------------
     Navigation: collapsible sidebar (desktop) + off-canvas (mobile)
     ------------------------------------------------------------------------ */
  function initNavigation() {
    const app = document.getElementById("app");
    const toggle = document.getElementById("nav-toggle");
    if (!app || !toggle) return;

    toggle.addEventListener("click", () => {
      const isMobile = window.matchMedia("(max-width: 520px)").matches;
      if (isMobile) {
        const open = app.classList.toggle("nav-open");
        toggle.setAttribute("aria-expanded", String(open));
      } else {
        const collapsed = app.classList.toggle("collapsed");
        try {
          localStorage.setItem("ekbi.sidebar", collapsed ? "collapsed" : "open");
        } catch (_) {
          /* storage unavailable */
        }
      }
    });

    // Restore the desktop sidebar preference
    try {
      if (localStorage.getItem("ekbi.sidebar") === "collapsed" &&
          !window.matchMedia("(max-width: 520px)").matches) {
        app.classList.add("collapsed");
      }
    } catch (_) {
      /* ignore */
    }

    // Close the mobile drawer when a nav link is chosen
    document.querySelectorAll(".sidebar .nav-item").forEach((link) => {
      link.addEventListener("click", () => app.classList.remove("nav-open"));
    });
  }

  /* ------------------------------------------------------------------------
     Refresh button
     ------------------------------------------------------------------------ */
  function initRefresh() {
    const btn = document.getElementById("refresh-btn");
    if (btn) btn.addEventListener("click", () => window.location.reload());
  }

  document.addEventListener("DOMContentLoaded", () => {
    initNavigation();
    initRefresh();
  });

  window.EKBI = EKBI;
})();
