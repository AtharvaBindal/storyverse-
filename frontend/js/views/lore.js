/**
 * Storyverse V0.5 — Lore Database & Canon Management
 * Features:
 *  - Grid / List Explorer with FTS5 search, Category, Universe, Canon Status filters
 *  - Custom Lore Categories with configurable field definitions
 *  - Category-aware Detail Page (Power Systems, Technologies, Artifacts + Ownership History,
 *    Weapons, Factions, Universal Laws + Scope/Exceptions/Conflicts, Energy & Resources, Custom)
 *  - Canon Management (defaults to Unconfirmed, records change reason)
 *  - Source References, Lore Relationships, Cross-Module Links, and Version History Restore
 */

import { api } from "../api.js";
import { navigate } from "../router.js";
import { state } from "../state.js";
import {
  bindBreadcrumb,
  closeModal,
  confirmDialog,
  debounce,
  escapeHtml,
  formatDateTime,
  formatRelativeTime,
  icon,
  openModal,
  renderBreadcrumb,
  renderErrorState,
  renderLoading,
  showToast,
} from "../ui.js";

export const CANON_STATUSES = [
  "Confirmed Canon",
  "Provisional Canon",
  "Unconfirmed",
  "Rumour",
  "Theory",
  "Disputed",
  "Deprecated",
  "Non-Canon",
];

const LORE_REL_TYPES = [
  "Related To", "Derived From", "Created By", "Uses", "Requires",
  "Counters", "Enhances", "Controls", "Contains", "Part Of",
  "Originates From", "Replaced By", "Conflicts With",
];

const RULE_SCOPES = [
  "Entire Cosmology", "Universe", "Dimension", "Realm", "Planet",
  "Location", "Specific Civilization", "Specific Power System", "Custom Scope",
];

const CATEGORY_FIELDS = {
  "Power System": [
    { key: "power_source", label: "Source of Power" },
    { key: "how_obtained", label: "How It Is Obtained" },
    { key: "activation", label: "How It Is Activated" },
    { key: "requirements", label: "Requirements" },
    { key: "limitations", label: "Limitations", type: "textarea" },
    { key: "costs", label: "Costs & Risks", type: "textarea" },
    { key: "weaknesses", label: "Weaknesses" },
    { key: "advancement", label: "Advancement Methods" },
    { key: "known_users", label: "Known Users" },
  ],
  Technology: [
    { key: "tech_category", label: "Technology Category (Bio/Mech/AI/Dimensional/Temporal/...)" },
    { key: "function", label: "Function", type: "textarea" },
    { key: "operating_mechanism", label: "Operating Mechanism", type: "textarea" },
    { key: "energy_source", label: "Energy Source" },
    { key: "materials", label: "Materials" },
    { key: "requirements", label: "Requirements" },
    { key: "limitations_risks", label: "Limitations & Risks", type: "textarea" },
    { key: "development_stage", label: "Development Stage" },
    { key: "creator_civ", label: "Creator / Inventing Civilization" },
  ],
  Artifact: [
    { key: "classification", label: "Classification" },
    { key: "creator", label: "Creator" },
    { key: "artifact_status", label: "Current Status (Active/Dormant/Destroyed/Lost/Sealed/Unknown)" },
    { key: "current_location", label: "Current Location" },
    { key: "powers_functions", label: "Powers or Functions", type: "textarea" },
    { key: "activation_conditions", label: "Activation Conditions" },
    { key: "limitations_weaknesses", label: "Limitations & Weaknesses", type: "textarea" },
    { key: "historical_significance", label: "Historical Significance", type: "textarea" },
  ],
  Weapon: [
    { key: "weapon_category", label: "Category" },
    { key: "creator", label: "Creator" },
    { key: "material", label: "Material" },
    { key: "energy_source", label: "Energy Source" },
    { key: "operating_mechanism", label: "Operating Mechanism", type: "textarea" },
    { key: "capabilities", label: "Capabilities", type: "textarea" },
    { key: "limitations_weaknesses", label: "Limitations & Weaknesses" },
    { key: "current_owner", label: "Current Owner" },
    { key: "current_location", label: "Current Location" },
  ],
  Faction: [
    { key: "faction_status", label: "Status (Active/Dissolved/Defeated/Underground/Dormant/Unknown)" },
    { key: "founding_ref", label: "Founding Date / Timeline Reference" },
    { key: "founder", label: "Founder" },
    { key: "leader", label: "Current Leader" },
    { key: "headquarters", label: "Headquarters" },
    { key: "ideology", label: "Ideology", type: "textarea" },
    { key: "objectives", label: "Objectives", type: "textarea" },
    { key: "political_influence", label: "Political Influence" },
    { key: "military_capabilities", label: "Military Capabilities" },
    { key: "resources", label: "Resources" },
    { key: "allies_rivals_enemies", label: "Allies, Rivals & Enemies", type: "textarea" },
  ],
  "Universal Law": [
    { key: "rule_category", label: "Rule Category (Physical/Energy/Dimensional/Temporal/Magical/Causality/...)" },
    { key: "exact_definition", label: "Exact Definition", type: "textarea" },
    { key: "conditions", label: "Conditions", type: "textarea" },
    { key: "limitations", label: "Limitations" },
    { key: "violation_consequences", label: "Consequences of Violation", type: "textarea" },
  ],
  "Energy & Resource": [
    { key: "resource_type", label: "Energy / Resource Type" },
    { key: "sources", label: "Sources" },
    { key: "properties", label: "Properties", type: "textarea" },
    { key: "conversion_methods", label: "Conversion Methods" },
    { key: "consumption_storage", label: "Consumption & Storage" },
    { key: "regeneration", label: "Regeneration" },
    { key: "compatibility", label: "Compatibility & Incompatibility", type: "textarea" },
    { key: "environmental_effects", label: "Environmental Effects & Risks" },
  ],
};

function canonBadgeClass(status) {
  const slug = String(status || "Unconfirmed").toLowerCase().replace(/[^a-z0-9]+/g, "-");
  return `badge canon-${slug}`;
}

export async function openCreateLoreModal({ defaultUniverseId = "", defaultCategory = "Power System", onSaved = null } = {}) {
  const [universes, categories] = await Promise.all([
    api.listUniverses({ sort: "name_asc" }),
    api.listLoreCategories(),
  ]);

  const modalRoot = openModal({
    title: "Create Lore Entry",
    bodyHtml: `
      <form id="lore-create-form" class="form-grid" novalidate>
        <div class="callout callout--info">
          ${icon("info")}
          <div>New entries default to <strong>Unconfirmed</strong> so theories and drafts are never accidentally treated as Confirmed Canon.</div>
        </div>
        <div class="field"><label class="field__label">Lore Name *</label><input name="name" class="input" required placeholder="e.g., Aether Resonance, Chronos Law" /><div class="field__error" id="lore-name-err"></div></div>
        <div class="form-row">
          <div class="field"><label class="field__label">Category</label><select name="category" class="select">${categories.map((c) => `<option value="${escapeHtml(c.name)}" ${c.name === defaultCategory ? "selected" : ""}>${escapeHtml(c.name)}${c.is_custom ? " (Custom)" : ""}</option>`).join("")}</select></div>
          <div class="field"><label class="field__label">Universe (optional)</label><select name="universe_id" class="select"><option value="">— Unassigned —</option>${universes.map((u) => `<option value="${u.id}" ${String(defaultUniverseId) === String(u.id) ? "selected" : ""}>${escapeHtml(u.name)}</option>`).join("")}</select></div>
        </div>
        <div class="field"><label class="field__label">Canon Status</label><select name="canon_status" class="select">${CANON_STATUSES.map((s) => `<option value="${s}" ${s === "Unconfirmed" ? "selected" : ""}>${s}</option>`).join("")}</select></div>
        <div class="field"><label class="field__label">Short Summary</label><input name="short_summary" class="input" /></div>
        <div class="field"><label class="field__label">Description</label><textarea name="description" class="textarea"></textarea></div>
        <div class="field"><label class="field__label">Tags (comma-separated)</label><input name="tags" class="input" /></div>
      </form>
    `,
    footerHtml: `<button type="button" class="btn btn--ghost" data-modal-close>Cancel</button><button type="button" class="btn btn--primary" id="save-lore-btn">Create Lore</button>`,
  });

  const form = modalRoot.querySelector("#lore-create-form");
  const btn = modalRoot.querySelector("#save-lore-btn");
  const submit = async () => {
    const fd = new FormData(form);
    const name = String(fd.get("name") || "").trim();
    if (!name) { modalRoot.querySelector("#lore-name-err").textContent = "Name is required."; return; }
    btn.disabled = true;
    try {
      const uid = fd.get("universe_id");
      const created = await api.createLore({
        name,
        category: fd.get("category"),
        universe_id: uid ? Number(uid) : null,
        canon_status: fd.get("canon_status"),
        short_summary: fd.get("short_summary") || "",
        description: fd.get("description") || "",
        tags: fd.get("tags") || "",
      });
      closeModal();
      showToast(`Created lore entry "${created.name}".`, "success");
      onSaved?.(created);
    } catch (err) {
      modalRoot.querySelector("#lore-name-err").textContent = err.message;
      btn.disabled = false;
    }
  };
  btn.addEventListener("click", submit);
  form.addEventListener("submit", (e) => { e.preventDefault(); submit(); });
}

function openCustomCategoryModal(onCreated) {
  const modalRoot = openModal({
    title: "Create Custom Lore Category",
    bodyHtml: `
      <form id="lcat-form" class="form-grid">
        <div class="field"><label class="field__label">Category Name *</label><input name="name" class="input" required placeholder="e.g., Prophecy, Ancient Script, Cosmic Entity" /></div>
        <div class="field"><label class="field__label">Description</label><input name="description" class="input" /></div>
        <div class="field">
          <label class="field__label">Configurable Fields (one label per line)</label>
          <textarea name="fields_text" class="textarea" placeholder="Origin Era&#10;Interpreted Meaning&#10;Fulfillment Conditions"></textarea>
        </div>
        <div class="field__error" id="lcat-err"></div>
      </form>
    `,
    footerHtml: `<button type="button" class="btn btn--ghost" data-modal-close>Cancel</button><button type="button" class="btn btn--primary" id="save-lcat-btn">Create Category</button>`,
  });
  const form = modalRoot.querySelector("#lcat-form");
  const btn = modalRoot.querySelector("#save-lcat-btn");
  const submit = async () => {
    const fd = new FormData(form);
    const defs = String(fd.get("fields_text") || "")
      .split("\n")
      .map((l) => l.trim())
      .filter(Boolean)
      .map((label) => ({
        key: label.toLowerCase().replace(/[^a-z0-9]+/g, "_").replace(/^_|_$/g, "") || "field",
        label,
        type: "textarea",
      }));
    btn.disabled = true;
    try {
      const created = await api.createLoreCategory({
        name: String(fd.get("name") || "").trim(),
        description: String(fd.get("description") || ""),
        field_definitions: defs,
      });
      closeModal();
      showToast(`Created custom category "${created.name}".`, "success");
      onCreated?.(created);
    } catch (err) {
      modalRoot.querySelector("#lcat-err").textContent = err.message;
      btn.disabled = false;
    }
  };
  btn.addEventListener("click", submit);
  form.addEventListener("submit", (e) => { e.preventDefault(); submit(); });
}

export async function renderLoreView(container) {
  const lv = state.loreView;
  const rerun = () => {
    if (document.body.contains(container)) renderLoreView(container);
  };

  if (lv.selectedLoreId) {
    await renderLoreDetail(container, lv.selectedLoreId, rerun);
    return;
  }

  renderLoading(container, "Loading Lore Archive...");

  let entries = [];
  let categories = [];
  let universes = [];
  try {
    [entries, categories, universes] = await Promise.all([
      api.listLore({ search: lv.search, category: lv.category, universeId: lv.universeId, canonStatus: lv.canonStatus, sort: lv.sort }),
      api.listLoreCategories(),
      api.listUniverses({ sort: "name_asc" }),
    ]);
  } catch (err) {
    renderErrorState(container, err.message, rerun);
    return;
  }

  const listHtml = entries.length
    ? lv.layout === "list"
      ? `<div class="char-list">${entries.map((e) => `
          <article class="panel panel--interactive char-list-row" data-open-lore="${e.id}">
            <div style="min-width:0;flex:1;">
              <div class="action-row" style="gap:7px;">
                <strong>${escapeHtml(e.name)}</strong>
                <span class="badge badge--series">${escapeHtml(e.category)}</span>
                <span class="${canonBadgeClass(e.canon_status)}">${escapeHtml(e.canon_status)}</span>
              </div>
              <div style="font-size:0.81rem;color:var(--text-muted);margin-top:3px;">
                ${e.universe_name ? escapeHtml(e.universe_name) : "Unassigned"} · v${e.version_number}
                ${e.associated_locations?.length ? ` · Locations: ${escapeHtml(e.associated_locations.join(", "))}` : ""}
              </div>
            </div>
            <span style="font-size:0.78rem;color:var(--text-muted);">${formatRelativeTime(e.updated_at)}</span>
          </article>
        `).join("")}</div>`
      : `<div class="universe-grid">${entries.map((e) => `
          <article class="panel panel--interactive project-card" style="cursor:pointer;" data-open-lore="${e.id}">
            <div class="action-row" style="gap:6px;justify-content:space-between;">
              <span class="badge badge--series">${escapeHtml(e.category)}</span>
              <span class="${canonBadgeClass(e.canon_status)}">${escapeHtml(e.canon_status)}</span>
            </div>
            <h4 class="project-card__title">${escapeHtml(e.name)}</h4>
            <p class="project-card__desc">${e.short_summary || e.description ? escapeHtml(e.short_summary || e.description) : '<span style="color:var(--text-muted)">No summary yet.</span>'}</p>
            <div class="metric-chips">
              ${e.universe_name ? `<span class="metric-chip">${escapeHtml(e.universe_name)}</span>` : ""}
              <span class="metric-chip">v${e.version_number}</span>
              <span class="metric-chip">${e.relationship_count} links</span>
              <span class="metric-chip">${e.reference_count} refs</span>
            </div>
            <div class="project-card__footer">
              <span>${e.associated_locations?.length ? escapeHtml(e.associated_locations[0]) : ""}</span>
              <span>Updated ${formatRelativeTime(e.updated_at)}</span>
            </div>
          </article>
        `).join("")}</div>`
    : `<div class="empty-state">
        <div class="empty-state__icon">${icon("book")}</div>
        <div class="empty-state__title">${lv.search || lv.category || lv.canonStatus || lv.universeId ? "No matching lore entries" : "Your Lore Archive is empty"}</div>
        <p class="empty-state__desc">Document power systems, technologies, artifacts, weapons, factions, universal laws, energies, or custom categories with strict canon tracking.</p>
        <button type="button" class="btn btn--primary btn--sm" data-action="new-lore">${icon("plus")} <span>Create First Lore Entry</span></button>
      </div>`;

  container.innerHTML = `
    <div class="stack view-enter">
      <div class="section-bar">
        <div class="action-row">
          <div class="segmented">
            <button type="button" class="segmented__btn ${lv.layout === "grid" ? "is-active" : ""}" data-layout="grid">Grid</button>
            <button type="button" class="segmented__btn ${lv.layout === "list" ? "is-active" : ""}" data-layout="list">List</button>
          </div>
          <span style="font-size:0.86rem;color:var(--text-muted);">${entries.length} entr${entries.length === 1 ? "y" : "ies"}</span>
        </div>
        <div class="action-row">
          <button type="button" class="btn btn--ghost btn--sm" data-action="new-cat">${icon("plus")} <span>Custom Category</span></button>
          <button type="button" class="btn btn--primary btn--sm" data-action="new-lore">${icon("book")} <span>New Lore Entry</span></button>
        </div>
      </div>

      <div class="toolbar">
        <div class="search-box"><span class="search-box__icon">${icon("search")}</span><input id="lore-search" class="input" type="search" placeholder="Full-text search lore, rules, tags, mechanics..." value="${escapeHtml(lv.search)}" /></div>
        <select id="lore-cat" class="select"><option value="">All Categories</option>${categories.map((c) => `<option value="${escapeHtml(c.name)}" ${lv.category === c.name ? "selected" : ""}>${escapeHtml(c.name)}</option>`).join("")}</select>
        <select id="lore-uni" class="select"><option value="">All Universes</option>${universes.map((u) => `<option value="${u.id}" ${String(lv.universeId) === String(u.id) ? "selected" : ""}>${escapeHtml(u.name)}</option>`).join("")}</select>
        <select id="lore-canon" class="select"><option value="">All Canon Statuses</option>${CANON_STATUSES.map((s) => `<option value="${s}" ${lv.canonStatus === s ? "selected" : ""}>${s}</option>`).join("")}</select>
        <select id="lore-sort" class="select">
          <option value="updated_desc" ${lv.sort === "updated_desc" ? "selected" : ""}>Recently Updated</option>
          <option value="name_asc" ${lv.sort === "name_asc" ? "selected" : ""}>Name (A–Z)</option>
          <option value="name_desc" ${lv.sort === "name_desc" ? "selected" : ""}>Name (Z–A)</option>
        </select>
      </div>

      ${listHtml}
    </div>
  `;

  container.querySelectorAll("[data-layout]").forEach((b) => b.addEventListener("click", () => { lv.layout = b.dataset.layout; rerun(); }));
  container.querySelector('[data-action="new-lore"]')?.addEventListener("click", () => openCreateLoreModal({ defaultUniverseId: lv.universeId, onSaved: (c) => { lv.selectedLoreId = c.id; rerun(); } }));
  container.querySelector('[data-action="new-cat"]')?.addEventListener("click", () => openCustomCategoryModal(rerun));
  const ls = container.querySelector("#lore-search");
  ls.addEventListener("input", debounce(() => { lv.search = ls.value; rerun(); }, 250));
  if (lv.search) { ls.focus(); ls.setSelectionRange(ls.value.length, ls.value.length); }
  container.querySelector("#lore-cat").addEventListener("change", (e) => { lv.category = e.target.value; rerun(); });
  container.querySelector("#lore-uni").addEventListener("change", (e) => { lv.universeId = e.target.value; rerun(); });
  container.querySelector("#lore-canon").addEventListener("change", (e) => { lv.canonStatus = e.target.value; rerun(); });
  container.querySelector("#lore-sort").addEventListener("change", (e) => { lv.sort = e.target.value; rerun(); });
  container.querySelectorAll("[data-open-lore]").forEach((el) => el.addEventListener("click", () => { lv.selectedLoreId = Number(el.dataset.openLore); rerun(); }));
}

async function renderLoreDetail(container, loreId, onNavigate) {
  const lv = state.loreView;
  renderLoading(container, "Opening lore entry...");

  let entry;
  let categories = [];
  let allLore = [];
  let versions = [];
  let universes = [];
  let chars = { items: [] };
  let locs = [];
  let civs = [];
  let speciesList = [];
  let projects = [];
  try {
    [entry, categories, allLore, versions, universes, chars, locs, civs, speciesList, projects] = await Promise.all([
      api.getLore(loreId),
      api.listLoreCategories(),
      api.listLore({ limit: 300 }),
      api.listLoreVersions(loreId),
      api.listUniverses({ sort: "name_asc" }),
      api.listCharacters({ limit: 200 }),
      api.listLocations({ limit: 200 }),
      api.listCivilizations({}),
      api.listSpecies({}),
      api.listProjects({ limit: 200 }),
    ]);
  } catch (err) {
    lv.selectedLoreId = null;
    renderErrorState(container, err.message, onNavigate);
    return;
  }

  const refresh = () => renderLoreDetail(container, loreId, onNavigate);
  const catObj = categories.find((c) => c.name === entry.category);
  const fieldDefs = CATEGORY_FIELDS[entry.category] || catObj?.field_definitions || [];
  const isRule = entry.category === "Universal Law";
  const isArtifact = entry.category === "Artifact";

  const crumbs = [
    { label: "Storyverse", onClick: () => navigate("dashboard") },
    { label: "Lore Database", onClick: () => { lv.selectedLoreId = null; onNavigate(); } },
    { label: entry.name },
  ];

  const dynamicFieldsHtml = fieldDefs.map((f) => {
    const val = entry.details?.[f.key] ?? "";
    if (f.type === "textarea") {
      return `<div class="field"><label class="field__label">${escapeHtml(f.label)}</label><textarea data-detail-key="${escapeHtml(f.key)}" class="textarea" style="min-height:66px;">${escapeHtml(val)}</textarea></div>`;
    }
    return `<div class="field"><label class="field__label">${escapeHtml(f.label)}</label><input data-detail-key="${escapeHtml(f.key)}" class="input" value="${escapeHtml(val)}" /></div>`;
  }).join("");

  container.innerHTML = `
    <div class="stack view-enter">
      ${renderBreadcrumb(crumbs)}

      <div class="section-bar">
        <button type="button" class="btn btn--ghost btn--sm" data-back>${icon("arrowLeft")} <span>Back to Lore Archive</span></button>
        <button type="button" class="btn btn--danger btn--sm" id="del-lore-btn">${icon("trash")} <span>Delete Entry</span></button>
      </div>

      <section class="panel panel__body--padded">
        <div class="action-row" style="gap:8px;margin-bottom:8px;">
          <span class="badge badge--series">${escapeHtml(entry.category)}</span>
          <span class="${canonBadgeClass(entry.canon_status)}">${escapeHtml(entry.canon_status)}</span>
          <span class="metric-chip">Version ${entry.version_number}</span>
          ${entry.universe_name ? `<span class="metric-chip">${escapeHtml(entry.universe_name)}</span>` : ""}
        </div>
        <h2 class="universe-hero__title">${escapeHtml(entry.name)}</h2>
        <p class="universe-hero__desc">${escapeHtml(entry.short_summary || entry.description || "No description yet.")}</p>
      </section>

      <!-- Main Editable Lore + Canon + Category Mechanics -->
      <form id="lore-edit-form" class="panel panel__body--padded form-grid">
        <h3 class="panel__title">Overview, Canon &amp; Mechanics</h3>
        <div class="form-row">
          <div class="field"><label class="field__label">Name *</label><input name="name" class="input" value="${escapeHtml(entry.name)}" required /></div>
          <div class="field"><label class="field__label">Universe</label><select name="universe_id" class="select"><option value="">— Unassigned —</option>${universes.map((u) => `<option value="${u.id}" ${entry.universe_id === u.id ? "selected" : ""}>${escapeHtml(u.name)}</option>`).join("")}</select></div>
        </div>
        <div class="form-row">
          <div class="field"><label class="field__label">Canon Status</label><select name="canon_status" class="select">${CANON_STATUSES.map((s) => `<option value="${s}" ${entry.canon_status === s ? "selected" : ""}>${s}</option>`).join("")}</select></div>
          <div class="field"><label class="field__label">Reason for Status / Edit Change</label><input name="change_reason" class="input" placeholder="Why did this change?" value="${escapeHtml(entry.canon_change_reason)}" /></div>
        </div>
        <div class="field"><label class="field__label">Short Summary</label><input name="short_summary" class="input" value="${escapeHtml(entry.short_summary)}" /></div>
        <div class="field"><label class="field__label">Detailed Description</label><textarea name="description" class="textarea">${escapeHtml(entry.description)}</textarea></div>
        <div class="form-row">
          <div class="field"><label class="field__label">Origin</label><textarea name="origin" class="textarea" style="min-height:66px;">${escapeHtml(entry.origin)}</textarea></div>
          <div class="field"><label class="field__label">History</label><textarea name="history" class="textarea" style="min-height:66px;">${escapeHtml(entry.history)}</textarea></div>
        </div>
        ${isRule ? `
          <div style="border-top:1px solid var(--border-subtle);padding-top:12px;" class="form-grid">
            <h4 class="panel__title" style="font-size:0.95rem;">Rule Scope, Exceptions &amp; Conflicts</h4>
            <div class="field"><label class="field__label">Scope</label><select name="rule_scope" class="select"><option value="">— Choose Scope —</option>${RULE_SCOPES.map((sc) => `<option value="${sc}" ${entry.rule_scope === sc ? "selected" : ""}>${sc}</option>`).join("")}</select></div>
            <div class="field"><label class="field__label">Exceptions</label><textarea name="rule_exceptions" class="textarea" style="min-height:60px;">${escapeHtml(entry.rule_exceptions)}</textarea></div>
            <div class="field"><label class="field__label">Known Conflicting Rules (Never auto-resolved)</label><textarea name="rule_conflicts_note" class="textarea" style="min-height:60px;">${escapeHtml(entry.rule_conflicts_note)}</textarea></div>
          </div>
        ` : ""}
        ${dynamicFieldsHtml ? `<div style="border-top:1px solid var(--border-subtle);padding-top:12px;" class="form-grid"><h4 class="panel__title" style="font-size:0.95rem;">${escapeHtml(entry.category)} Fields</h4>${dynamicFieldsHtml}</div>` : ""}
        <div class="form-row">
          <div class="field"><label class="field__label">Tags</label><input name="tags" class="input" value="${escapeHtml(entry.tags)}" /></div>
          <div class="field"><label class="field__label">General Notes</label><input name="references_notes" class="input" value="${escapeHtml(entry.references_notes)}" /></div>
        </div>
        <div class="action-row"><button type="submit" class="btn btn--primary btn--sm">${icon("check")} <span>Save Changes (Records New Version)</span></button></div>
      </form>

      ${isArtifact ? `
        <section class="panel panel__body--padded stack" style="gap:10px;">
          <h3 class="panel__title">Artifact Ownership &amp; Location History (${entry.artifact_history.length})</h3>
          ${entry.artifact_history.map((h) => `<div class="activity-row" style="cursor:default;"><div><strong>${escapeHtml(h.owner_label || "Unknown owner")}</strong> · ${escapeHtml(h.location_label || "Unknown location")}<div class="activity-row__meta">${escapeHtml(h.era_reference)} ${escapeHtml(h.notes)}</div></div><button type="button" class="icon-btn icon-btn--danger" data-del-ah="${h.id}">${icon("trash")}</button></div>`).join("") || `<span class="field__hint">No ownership transfers recorded yet.</span>`}
          <form id="ah-form" class="toolbar">
            <input name="owner_label" class="input" placeholder="Owner" />
            <input name="location_label" class="input" placeholder="Location" />
            <input name="era_reference" class="input" placeholder="Era / Timeline ref" />
            <button type="submit" class="btn btn--secondary btn--sm">Log Transfer</button>
          </form>
        </section>
      ` : ""}

      <section class="dashboard-grid">
        <!-- Related Lore -->
        <div class="panel panel__body--padded stack" style="gap:10px;">
          <h3 class="panel__title">Related Lore (${entry.relationships.length})</h3>
          ${entry.relationships.map((r) => `<div class="activity-row" data-jump-lore="${r.other_lore_id}"><div><strong>${escapeHtml(r.other_lore_name)}</strong><div class="activity-row__meta">${escapeHtml(r.relation_type)} (${r.direction === "out" ? "outgoing" : "incoming"}) · ${escapeHtml(r.other_lore_canon_status)}</div></div><button type="button" class="icon-btn icon-btn--danger" data-del-lrel="${r.id}">${icon("trash")}</button></div>`).join("") || `<span class="field__hint">No related lore linked yet.</span>`}
          <form id="lrel-form" class="toolbar">
            <select name="target_lore_id" class="select" style="flex:1;">${allLore.filter((l) => l.id !== entry.id).map((l) => `<option value="${l.id}">${escapeHtml(l.name)}</option>`).join("")}</select>
            <select name="relation_type" class="select">${LORE_REL_TYPES.map((rt) => `<option value="${rt}">${rt}</option>`).join("")}</select>
            <button type="submit" class="btn btn--secondary btn--sm" ${allLore.length < 2 ? "disabled" : ""}>Link</button>
          </form>
        </div>

        <!-- Source References -->
        <div class="panel panel__body--padded stack" style="gap:10px;">
          <h3 class="panel__title">Source References (${entry.references.length})</h3>
          ${entry.references.map((rf) => `<div class="activity-row" style="cursor:default;"><div><strong>${escapeHtml(rf.reference_label)}</strong><div class="activity-row__meta">${escapeHtml(rf.source_type)} · ${escapeHtml(rf.canon_status)}</div></div><button type="button" class="icon-btn icon-btn--danger" data-del-ref="${rf.id}">${icon("trash")}</button></div>`).join("") || `<span class="field__hint">No sources added yet.</span>`}
          <form id="ref-form" class="form-grid">
            <div class="form-row">
              <select name="source_type" class="select"><option>Book</option><option>Part</option><option>Character</option><option>Location</option><option>Lore</option><option>Manual</option></select>
              <select name="canon_status" class="select">${CANON_STATUSES.map((s) => `<option value="${s}" ${s === "Unconfirmed" ? "selected" : ""}>${s}</option>`).join("")}</select>
            </div>
            <div class="toolbar"><input name="reference_label" class="input" placeholder="Source label or excerpt..." required /><button type="submit" class="btn btn--secondary btn--sm">Add Ref</button></div>
          </form>
        </div>
      </section>

      <!-- Connected Characters, Locations, Civilizations, Species, Books -->
      <section class="panel panel__body--padded stack" style="gap:10px;">
        <h3 class="panel__title">Connected Entities (${entry.associations.length})</h3>
        <div class="tag-row">${entry.associations.map((a) => `<span class="badge badge--novel" style="cursor:pointer;" data-nav-entity="${a.entity_type}" data-nav-eid="${a.entity_id}">${escapeHtml(a.entity_type)}: ${escapeHtml(a.entity_name)} <button type="button" data-del-lassoc="${a.id}" style="border:none;background:none;color:inherit;padding-left:4px;font-weight:700;">&times;</button></span>`).join("") || `<span class="field__hint">Link characters, locations, civilizations, species, or books below.</span>`}</div>
        <form id="lassoc-form" class="toolbar">
          <select id="lassoc-type" name="entity_type" class="select">
            <option value="character">Character</option>
            <option value="location">Location</option>
            <option value="civilization">Civilization</option>
            <option value="species">Species</option>
            <option value="project">Book / Project</option>
          </select>
          <select id="lassoc-id" name="entity_id" class="select" style="flex:1;"></select>
          <input name="role_note" class="input" placeholder="Role (optional)" style="max-width:160px;" />
          <button type="submit" class="btn btn--secondary btn--sm">Connect</button>
        </form>
      </section>

      <!-- Version History -->
      <section class="panel panel__body--padded stack" style="gap:10px;">
        <h3 class="panel__title">Version History (${versions.length})</h3>
        ${versions.map((v) => `
          <div class="activity-row" style="cursor:default;">
            <div>
              <strong>Version ${v.version_number}</strong> · <span class="${canonBadgeClass(v.snapshot?.canon_status)}">${escapeHtml(v.snapshot?.canon_status || "Unconfirmed")}</span>
              <div class="activity-row__meta">${escapeHtml(v.change_reason || "No reason recorded")} · ${formatDateTime(v.created_at)}</div>
            </div>
            <button type="button" class="btn btn--ghost btn--sm" data-restore-ver="${v.id}">Restore</button>
          </div>
        `).join("")}
      </section>
    </div>
  `;

  bindBreadcrumb(container, crumbs);
  container.querySelector("[data-back]").addEventListener("click", () => { lv.selectedLoreId = null; onNavigate(); });

  // Populate dynamic entity picker
  const typeSel = container.querySelector("#lassoc-type");
  const idSel = container.querySelector("#lassoc-id");
  const fillEntities = () => {
    const t = typeSel.value;
    const map = {
      character: chars.items.map((x) => [x.id, x.full_name]),
      location: locs.map((x) => [x.id, `${x.name} (${x.location_type})`]),
      civilization: civs.map((x) => [x.id, x.name]),
      species: speciesList.map((x) => [x.id, x.name]),
      project: projects.map((x) => [x.id, x.title]),
    };
    idSel.innerHTML = (map[t] || []).map(([id, nm]) => `<option value="${id}">${escapeHtml(nm)}</option>`).join("");
  };
  fillEntities();
  typeSel.addEventListener("change", fillEntities);

  container.querySelector("#del-lore-btn").addEventListener("click", async () => {
    if (!await confirmDialog({ title: `Delete "${entry.name}"?`, message: "Delete this lore entry and its version history? Linked characters and locations remain safe.", danger: true })) return;
    await api.deleteLore(entry.id);
    lv.selectedLoreId = null; onNavigate();
  });

  container.querySelector("#lore-edit-form").addEventListener("submit", async (e) => {
    e.preventDefault();
    const fd = new FormData(e.target);
    const details = {};
    e.target.querySelectorAll("[data-detail-key]").forEach((el) => { details[el.dataset.detailKey] = el.value; });
    const uid = fd.get("universe_id");
    const payload = {
      name: fd.get("name"),
      canon_status: fd.get("canon_status"),
      canon_change_reason: fd.get("change_reason") || "",
      change_reason: fd.get("change_reason") || "",
      short_summary: fd.get("short_summary") || "",
      description: fd.get("description") || "",
      origin: fd.get("origin") || "",
      history: fd.get("history") || "",
      tags: fd.get("tags") || "",
      references_notes: fd.get("references_notes") || "",
      details,
    };
    if (isRule) {
      payload.rule_scope = fd.get("rule_scope") || "";
      payload.rule_exceptions = fd.get("rule_exceptions") || "";
      payload.rule_conflicts_note = fd.get("rule_conflicts_note") || "";
    }
    if (uid) payload.universe_id = Number(uid); else payload.unassign_universe = true;
    try {
      await api.updateLore(entry.id, payload);
      showToast("Lore entry saved (previous version archived).", "success");
      refresh();
    } catch (err) { showToast(err.message, "error"); }
  });

  container.querySelector("#ah-form")?.addEventListener("submit", async (e) => {
    e.preventDefault();
    await api.addArtifactHistory(entry.id, Object.fromEntries(new FormData(e.target).entries()));
    refresh();
  });
  container.querySelectorAll("[data-del-ah]").forEach((b) => b.addEventListener("click", async () => { await api.deleteArtifactHistory(Number(b.dataset.delAh)); refresh(); }));

  container.querySelector("#lrel-form")?.addEventListener("submit", async (e) => {
    e.preventDefault();
    const fd = new FormData(e.target);
    try {
      await api.addLoreRelationship(entry.id, { target_lore_id: Number(fd.get("target_lore_id")), relation_type: fd.get("relation_type") });
      refresh();
    } catch (err) { showToast(err.message, "error"); }
  });
  container.querySelectorAll("[data-del-lrel]").forEach((b) => b.addEventListener("click", async (e) => { e.stopPropagation(); await api.deleteLoreRelationship(Number(b.dataset.delLrel)); refresh(); }));
  container.querySelectorAll("[data-jump-lore]").forEach((r) => r.addEventListener("click", (e) => { if (e.target.closest("button")) return; lv.selectedLoreId = Number(r.dataset.jumpLore); onNavigate(); }));

  container.querySelector("#ref-form")?.addEventListener("submit", async (e) => {
    e.preventDefault();
    await api.addLoreReference(entry.id, Object.fromEntries(new FormData(e.target).entries()));
    refresh();
  });
  container.querySelectorAll("[data-del-ref]").forEach((b) => b.addEventListener("click", async () => { await api.deleteLoreReference(Number(b.dataset.delRef)); refresh(); }));

  container.querySelector("#lassoc-form")?.addEventListener("submit", async (e) => {
    e.preventDefault();
    const fd = new FormData(e.target);
    if (!fd.get("entity_id")) return;
    try {
      await api.addLoreAssociation(entry.id, { entity_type: fd.get("entity_type"), entity_id: Number(fd.get("entity_id")), role_note: fd.get("role_note") || "" });
      refresh();
    } catch (err) { showToast(err.message, "error"); }
  });
  container.querySelectorAll("[data-del-lassoc]").forEach((b) => b.addEventListener("click", async (e) => { e.stopPropagation(); await api.deleteLoreAssociation(Number(b.dataset.delLassoc)); refresh(); }));
  container.querySelectorAll("[data-nav-entity]").forEach((el) => el.addEventListener("click", (e) => {
    if (e.target.closest("button")) return;
    const t = el.dataset.navEntity;
    const id = Number(el.dataset.navEid);
    if (t === "character") navigate("characters", { characterId: id });
    else if (t === "location") navigate("worlds", { locationId: id });
    else if (t === "civilization") navigate("worlds", { civId: id });
    else if (t === "species") navigate("worlds", { speciesId: id });
    else if (t === "project") navigate("universes", { projectId: id });
  }));

  container.querySelectorAll("[data-restore-ver]").forEach((b) => b.addEventListener("click", async () => {
    if (!await confirmDialog({ title: "Restore Previous Version?", message: "Your current lore state will be backed up as a new version before restoring this snapshot." })) return;
    await api.restoreLoreVersion(entry.id, Number(b.dataset.restoreVer));
    showToast("Previous version restored.", "success");
    refresh();
  }));
}
