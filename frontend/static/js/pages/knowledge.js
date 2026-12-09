/* ==========================================================================
   Knowledge Management Portal (Module F)
   Document library: search, filter, preview, download, upload and versioning.
   ========================================================================== */

(function () {
  "use strict";

  const E = window.EKBI;

  const state = {
    q: "",
    category_id: "",
    department_id: "",
    access_level: "",
    lifecycle_status: "",
    tag: "",
    sort: "recent",
    page: 1,
    per_page: 10,
  };

  const els = {};

  function cache() {
    [
      "doc-search", "doc-category", "doc-department", "doc-access", "doc-status", "doc-sort",
      "doc-search-btn", "doc-clear-btn", "doc-count", "doc-list", "doc-pager", "tag-row",
      "knowledge-summary-line", "doc-drawer", "drawer-backdrop", "drawer-body", "drawer-title",
      "drawer-number", "drawer-close", "upload-modal", "upload-open", "upload-close",
      "upload-cancel", "upload-form", "upload-message", "upload-existing-note",
      "upload-document-id", "up-department", "up-category", "up-title", "up-file",
      "upload-submit",
    ].forEach((id) => { els[id] = document.getElementById(id); });
  }

  /* ---------------------------------------------------------------------- */
  /* Helpers                                                                */
  /* ---------------------------------------------------------------------- */
  function badgeFor(level) {
    if (level === "Public") return '<span class="badge badge-green">Public</span>';
    if (level === "Restricted") return '<span class="badge badge-red">Restricted</span>';
    return '<span class="badge badge-amber">Department</span>';
  }

  function statusBadge(status) {
    if (status === "Approved") return '<span class="badge badge-green">Approved</span>';
    if (status === "Archived") return '<span class="badge badge-grey">Archived</span>';
    return '<span class="badge badge-blue">Draft</span>';
  }

  function iconClass(level) {
    if (level === "Public") return "doc-icon public";
    if (level === "Restricted") return "doc-icon restricted";
    return "doc-icon";
  }

  function typeLabel(type) {
    return (type || "file").slice(0, 4);
  }

  function highlight(text, term) {
    const safe = E.esc(text || "");
    if (!term) return safe;
    const escaped = term.replace(/[.*+?^${}()|[\]\\]/g, "\\$&");
    return safe.replace(new RegExp(`(${escaped})`, "ig"), "<mark>$1</mark>");
  }

  function buildQuery() {
    const params = new URLSearchParams();
    Object.keys(state).forEach((key) => {
      if (state[key] !== "" && state[key] !== null && state[key] !== undefined) {
        params.set(key, state[key]);
      }
    });
    return params.toString();
  }

  /* ---------------------------------------------------------------------- */
  /* Library statistics + filter vocabularies                                */
  /* ---------------------------------------------------------------------- */
  async function loadStats() {
    const data = await E.get("/api/knowledge/stats");
    const stats = data.stats;

    E.kpi("kpi-doc-total", E.number(stats.total), `${E.number(stats.total_size_bytes / 1024)} KB stored`);
    E.kpi("kpi-doc-public", E.number(stats.public), "Visible to everyone");
    E.kpi("kpi-doc-department", E.number(stats.department), "Same department + Management");
    E.kpi("kpi-doc-restricted", E.number(stats.restricted), "Owner or Administrator");

    const draft = stats.draft || 0;
    E.setText("knowledge-summary-line",
      `${stats.total} documents in your visible scope · ${draft} in draft · ` +
      `${stats.retention_alerts} approaching their retention date.`);

    fillSelect(els["doc-category"], stats.categories, "document_category_id", "category_name", "All categories");
    fillSelect(els["doc-department"], stats.departments, "department_id", "department_name", "All departments");

    // Upload form uses the same vocabularies
    fillSelect(els["up-category"], data.categories, "document_category_id", "category_name", "Select a category", true);
    if (els["up-department"]) {
      const current = (document.body.dataset.userDepartmentId || "");
      fillSelect(els["up-department"], stats.departments, "department_id", "department_name", "Select a department", true);
      if (current) els["up-department"].value = current;
    }

    renderTagChips(stats.tags || []);
  }

  function fillSelect(select, rows, valueKey, labelKey, placeholder, required) {
    if (!select) return;
    const previous = select.value;
    select.innerHTML = "";
    if (!required) {
      const opt = document.createElement("option");
      opt.value = "";
      opt.textContent = placeholder;
      select.appendChild(opt);
    }
    (rows || []).forEach((row) => {
      const opt = document.createElement("option");
      opt.value = String(row[valueKey]);
      opt.textContent = row[labelKey];
      select.appendChild(opt);
    });
    if (previous) select.value = previous;
  }

  function renderTagChips(tags) {
    if (!els["tag-row"]) return;
    const top = (tags || []).filter((t) => t.documents > 0).slice(0, 12);
    els["tag-row"].innerHTML = top.map((t) =>
      `<button type="button" class="chip${state.tag === t.tag_name ? " active" : ""}" data-tag="${E.esc(t.tag_name)}">
        ${E.esc(t.tag_name)} <span class="muted">${t.documents}</span>
      </button>`).join("");
    els["tag-row"].querySelectorAll("[data-tag]").forEach((chip) => {
      chip.addEventListener("click", () => {
        state.tag = state.tag === chip.dataset.tag ? "" : chip.dataset.tag;
        state.page = 1;
        renderTagChips(tags);
        fetchList();
      });
    });
  }

  /* ---------------------------------------------------------------------- */
  /* Search                                                                 */
  /* ---------------------------------------------------------------------- */
  function readFilters() {
    state.q = els["doc-search"].value.trim();
    state.category_id = els["doc-category"].value;
    state.department_id = els["doc-department"].value;
    state.access_level = els["doc-access"].value;
    state.lifecycle_status = els["doc-status"].value;
    state.sort = els["doc-sort"].value;
  }

  async function fetchList() {
    if (els["doc-list"]) {
      els["doc-list"].innerHTML = '<div class="empty-state">Searching…</div>';
    }
    const data = await E.get(`/api/knowledge/documents?${buildQuery()}`);
    renderResults(data);
  }

  function renderResults(data) {
    const items = data.items || [];
    if (els["doc-count"]) {
      const contentNote = data.query && data.content_matches
        ? ` · ${data.content_matches} matched inside file contents` : "";
      els["doc-count"].textContent = `${data.total} document${data.total === 1 ? "" : "s"}${contentNote}`;
    }

    if (!items.length) {
      els["doc-list"].innerHTML =
        '<div class="empty-state">No documents match these filters. Try a broader keyword or clear the filters.</div>';
      els["doc-pager"].innerHTML = "";
      return;
    }

    els["doc-list"].innerHTML = items.map((doc) => {
      const description = doc.description
        ? `<span class="doc-snippet">${highlight(doc.description, state.q)}</span>` : "";
      const tags = (doc.tags || []).map((t) =>
        `<button type="button" class="chip" data-tag="${E.esc(t.tag_name)}">${E.esc(t.tag_name)}</button>`).join("");
      return `
        <article class="doc-row">
          <span class="${iconClass(doc.access_level)}" title="${E.esc(doc.access_level)} access">${E.esc(typeLabel(doc.file_type))}</span>
          <div>
            <a class="doc-title" href="#" data-doc="${doc.document_id}">${highlight(doc.title, state.q)}</a>
            ${description}
            <div class="doc-meta">
              <span class="mono">${E.esc(doc.document_number)}</span>
              <span>${E.esc(doc.category_name)}</span>
              <span>${E.esc(doc.department_name)}</span>
              ${badgeFor(doc.access_level)}
              ${statusBadge(doc.lifecycle_status)}
              <span>v${E.number(doc.version_number)}</span>
              <span>Updated ${E.date(doc.updated_at)}</span>
              <span>${E.esc(doc.size_label)}</span>
            </div>
            ${tags ? `<div class="chip-row" style="margin-top:0.4rem;">${tags}</div>` : ""}
          </div>
          <div class="doc-actions">
            <button class="btn btn-sm btn-outline" type="button" data-doc="${doc.document_id}">View</button>
            ${doc.may_download ? `<a class="btn btn-sm btn-ghost" href="/api/knowledge/documents/${doc.document_id}/download"
               title="Download this document" aria-label="Download ${E.esc(doc.title)}">⤓</a>` : ""}
          </div>
        </article>`;
    }).join("");

    els["doc-list"].querySelectorAll("[data-doc]").forEach((node) => {
      node.addEventListener("click", (event) => {
        event.preventDefault();
        openDrawer(Number(node.dataset.doc));
      });
    });
    els["doc-list"].querySelectorAll("[data-tag]").forEach((chip) => {
      chip.addEventListener("click", (event) => {
        event.stopPropagation();
        state.tag = chip.dataset.tag;
        state.page = 1;
        fetchList();
      });
    });

    renderPager(data);
    E.markLoaded("Live data");
  }

  function renderPager(data) {
    if (!els["doc-pager"]) return;
    if (!data.pages || data.pages <= 1) {
      els["doc-pager"].innerHTML = "";
      return;
    }
    const parts = [`<span class="small muted">Page ${data.page} of ${data.pages}</span>`];
    parts.push(`<button type="button" data-page="${data.page - 1}" ${data.page <= 1 ? "disabled" : ""}>‹ Previous</button>`);
    parts.push(`<button type="button" data-page="${data.page + 1}" ${data.page >= data.pages ? "disabled" : ""}>Next ›</button>`);
    els["doc-pager"].innerHTML = parts.join("");
    els["doc-pager"].querySelectorAll("[data-page]").forEach((btn) => {
      btn.addEventListener("click", () => {
        state.page = Number(btn.dataset.page);
        fetchList();
        document.getElementById("doc-list").scrollIntoView({ behavior: "smooth", block: "start" });
      });
    });
  }

  /* ---------------------------------------------------------------------- */
  /* Detail drawer                                                          */
  /* ---------------------------------------------------------------------- */
  let lastFocused = null;

  async function openDrawer(documentId) {
    lastFocused = document.activeElement;
    els["doc-drawer"].classList.add("open");
    els["drawer-backdrop"].classList.add("open");
    els["doc-drawer"].setAttribute("aria-hidden", "false");
    els["drawer-title"].textContent = "Loading…";
    els["drawer-number"].textContent = "—";
    els["drawer-body"].innerHTML = '<div class="empty-state">Loading document…</div>';

    try {
      const data = await E.get(`/api/knowledge/documents/${documentId}`);
      const doc = data.document;
      els["drawer-title"].textContent = doc.title;
      els["drawer-number"].textContent = doc.document_number;

      const tags = (doc.tags || []).map((t) => `<span class="chip">${E.esc(t.tag_name)}</span>`).join("");
      const versions = (doc.versions || []).map((v) => `
        <div class="version-row">
          <div>
            <strong>v${E.number(v.version_number)}</strong>
            <span class="muted small"> · ${E.date(v.created_at)} · ${E.esc(v.uploaded_by_name || "—")}</span>
            ${v.change_notes ? `<span class="sub">${E.esc(v.change_notes)}</span>` : ""}
          </div>
          <span class="small muted">${E.esc(v.file_name)} · ${E.esc(v.size_label || "")}</span>
        </div>`).join("");

      els["drawer-body"].innerHTML = `
        <p class="small muted">${E.esc(doc.description || "No description recorded.")}</p>
        <div class="chip-row">${tags}</div>
        <dl class="detail-grid">
          <div><dt>Category</dt><dd>${E.esc(doc.category_name)}</dd></div>
          <div><dt>Department</dt><dd>${E.esc(doc.department_name)}</dd></div>
          <div><dt>Owner</dt><dd>${E.esc(doc.owner_name)}</dd></div>
          <div><dt>Access level</dt><dd>${badgeFor(doc.access_level)}</dd></div>
          <div><dt>Status</dt><dd>${statusBadge(doc.lifecycle_status)}</dd></div>
          <div><dt>Current version</dt><dd>v${E.number(doc.version_number)}</dd></div>
          <div><dt>Effective date</dt><dd>${E.date(doc.effective_date)}</dd></div>
          <div><dt>Retention until</dt><dd>${E.date(doc.retention_until)}${doc.retention_days_left !== null && doc.retention_days_left <= 90
            ? ' <span class="badge badge-amber">review soon</span>' : ""}</dd></div>
          <div><dt>Last accessed</dt><dd>${doc.access_count ? E.date(doc.last_accessed) : "Never"}</dd></div>
          <div><dt>File</dt><dd>${E.esc(doc.file_name)} · ${E.esc(doc.size_label)}</dd></div>
        </dl>
        <div class="doc-actions" style="justify-content:flex-start; margin-bottom:1rem;">
          ${doc.may_download ? `<a class="btn btn-sm btn-primary" href="/api/knowledge/documents/${doc.document_id}/download">Download</a>` : ""}
          ${document.getElementById("upload-open") ? `<button class="btn btn-sm btn-outline" type="button" id="drawer-version">Upload new version</button>` : ""}
        </div>
        <h4 class="small" style="margin:0.6rem 0 0.3rem;">Preview</h4>
        <div class="doc-preview" id="doc-preview">Loading preview…</div>
        <h4 class="small" style="margin:1.1rem 0 0.3rem;">Version history</h4>
        <div>${versions || '<p class="small muted">No version records.</p>'}</div>
        <h4 class="small" style="margin:1.1rem 0 0.3rem;">Recent access</h4>
        <div id="drawer-access"><p class="small muted">Loading…</p></div>`;

      const versionBtn = document.getElementById("drawer-version");
      if (versionBtn) {
        versionBtn.addEventListener("click", () => openUploadModal(doc));
      }
      loadPreview(documentId);
      loadAccessTrail(documentId);
    } catch (err) {
      els["drawer-body"].innerHTML =
        `<div class="notice notice-danger">Unable to open this document: ${E.esc(err.message)}</div>`;
    }
  }

  async function loadPreview(documentId) {
    const box = document.getElementById("doc-preview");
    if (!box) return;
    try {
      const data = await E.get(`/api/knowledge/documents/${documentId}/content`);
      if (!data.previewable) {
        box.textContent = data.message || "Preview not available for this file type.";
        box.style.fontFamily = "inherit";
        return;
      }
      box.textContent = (data.content || "").slice(0, 4000);
    } catch (err) {
      box.textContent = `Preview unavailable: ${err.message}`;
    }
  }

  async function loadAccessTrail(documentId) {
    const box = document.getElementById("drawer-access");
    if (!box) return;
    try {
      const data = await E.get(`/api/knowledge/access-log?document_id=${documentId}&limit=8`);
      if (!data.events.length) {
        box.innerHTML = '<p class="small muted">No access recorded yet.</p>';
        return;
      }
      box.innerHTML = data.events.map((event) => `
        <div class="version-row">
          <span><strong>${E.esc(event.access_type)}</strong> · ${E.esc(event.user_name)}</span>
          <span class="small muted">${E.date(event.accessed_at)}</span>
        </div>`).join("");
    } catch (err) {
      box.innerHTML = `<p class="small muted">Access trail unavailable: ${E.esc(err.message)}</p>`;
    }
  }

  function closeDrawer() {
    els["doc-drawer"].classList.remove("open");
    els["drawer-backdrop"].classList.remove("open");
    els["doc-drawer"].setAttribute("aria-hidden", "true");
    if (lastFocused && typeof lastFocused.focus === "function") lastFocused.focus();
  }

  /* ---------------------------------------------------------------------- */
  /* Upload                                                                 */
  /* ---------------------------------------------------------------------- */
  function openUploadModal(existing) {
    const modal = els["upload-modal"];
    if (!modal) return;
    els["upload-form"].reset();
    els["upload-message"].style.display = "none";
    els["upload-existing-note"].style.display = "none";
    els["upload-document-id"].value = "";

    if (existing) {
      els["upload-document-id"].value = String(existing.document_id);
      els["up-title"].value = existing.title;
      els["up-category"].value = String(existing.document_category_id);
      els["up-department"].value = String(existing.department_id);
      els["up-access"].value = existing.access_level;
      els["up-status"].value = existing.lifecycle_status;
      els["upload-existing-note"].style.display = "flex";
      els["upload-existing-note"].innerHTML =
        `<span>Adding a new version to <strong>${E.esc(existing.document_number)}</strong>. ` +
        `The current file stays on record as v${E.number(existing.version_number)}.</span>`;
      document.getElementById("upload-title").textContent = "Upload a new version";
    } else {
      document.getElementById("upload-title").textContent = "Upload a document";
    }

    modal.classList.add("open");
    modal.setAttribute("aria-hidden", "false");
    els["up-file"].focus();
  }

  function closeUploadModal() {
    const modal = els["upload-modal"];
    if (!modal) return;
    modal.classList.remove("open");
    modal.setAttribute("aria-hidden", "true");
  }

  async function submitUpload(event) {
    event.preventDefault();
    const form = els["upload-form"];
    const message = els["upload-message"];
    message.style.display = "none";

    const fileInput = els["up-file"];
    if (!fileInput.files || !fileInput.files.length) {
      message.textContent = "Choose a file to upload.";
      message.style.display = "flex";
      return;
    }
    if (fileInput.files[0].size > 5 * 1024 * 1024) {
      message.textContent = "That file is larger than the 5 MB limit.";
      message.style.display = "flex";
      return;
    }

    els["upload-submit"].disabled = true;
    els["upload-submit"].textContent = "Uploading…";
    try {
      const response = await fetch("/api/knowledge/documents", {
        method: "POST",
        body: new FormData(form),
        credentials: "same-origin",
        headers: { Accept: "application/json" },
      });
      const body = await response.json();
      if (!response.ok || !body.success) {
        throw new Error(body?.error?.message || `Upload failed (HTTP ${response.status})`);
      }
      closeUploadModal();
      state.q = "";
      state.page = 1;
      els["doc-search"].value = "";
      await fetchList();
      await loadStats();
      openDrawer(body.data.document.document_id);
    } catch (err) {
      message.textContent = err.message;
      message.style.display = "flex";
    } finally {
      els["upload-submit"].disabled = false;
      els["upload-submit"].textContent = "Upload document";
    }
  }

  /* ---------------------------------------------------------------------- */
  /* Wiring                                                                 */
  /* ---------------------------------------------------------------------- */
  function init() {
    cache();
    if (!els["doc-list"]) return;

    if (els["doc-search-btn"]) {
      els["doc-search-btn"].addEventListener("click", () => {
        readFilters();
        state.page = 1;
        fetchList();
      });
    }
    if (els["doc-search"]) {
      els["doc-search"].addEventListener("keydown", (event) => {
        if (event.key === "Enter") {
          event.preventDefault();
          readFilters();
          state.page = 1;
          fetchList();
        }
      });
    }
    if (els["doc-clear-btn"]) {
      els["doc-clear-btn"].addEventListener("click", () => {
        ["doc-search", "doc-category", "doc-department", "doc-access", "doc-status"].forEach((id) => {
          if (els[id]) els[id].value = "";
        });
        els["doc-sort"].value = "recent";
        state.q = ""; state.category_id = ""; state.department_id = "";
        state.access_level = ""; state.lifecycle_status = ""; state.tag = "";
        state.sort = "recent"; state.page = 1;
        fetchList();
      });
    }

    if (els["upload-open"]) els["upload-open"].addEventListener("click", () => openUploadModal());
    if (els["upload-close"]) els["upload-close"].addEventListener("click", closeUploadModal);
    if (els["upload-cancel"]) els["upload-cancel"].addEventListener("click", closeUploadModal);
    if (els["upload-form"]) els["upload-form"].addEventListener("submit", submitUpload);
    if (els["upload-modal"]) {
      els["upload-modal"].addEventListener("click", (event) => {
        if (event.target === els["upload-modal"]) closeUploadModal();
      });
    }

    if (els["drawer-close"]) els["drawer-close"].addEventListener("click", closeDrawer);
    if (els["drawer-backdrop"]) els["drawer-backdrop"].addEventListener("click", closeDrawer);
    document.addEventListener("keydown", (event) => {
      if (event.key === "Escape") {
        closeDrawer();
        closeUploadModal();
      }
    });

    loadStats().then(fetchList).catch((err) => {
      els["doc-list"].innerHTML =
        `<div class="notice notice-danger">Unable to load the document library: ${E.esc(err.message)}</div>`;
      E.setText("knowledge-summary-line", "The knowledge portal could not be reached.");
    });
  }

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", init);
  } else {
    init();
  }
})();
