/**
 * Storyverse V0.4 — World Builder
 * Tabs: World Directory | Hierarchy Tree | Civilizations | Species | Search Worlds
 * Detail pages: Location (with type-aware sections, Planet Specs, Visual Maps & Markers),
 *               Civilization, and Species.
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

const CIV_STATUSES = ["Active", "Declining", "Fallen", "Extinct", "Dormant", "Unknown", "Other"];
const SPECIES_STATUSES = ["Existing", "Extinct", "Endangered", "Dormant", "Unknown", "Artificially Created", "Other"];
const CHAR_LOC_RELATIONS = [
  "Birthplace",
  "Homeworld",
  "Current Location",
  "Previous Location",
  "Important Location",
  "Controlled Location",
  "Historical Association",
];

function initial(name) {
  return (name || "W").trim()[0]?.toUpperCase() || "W";
}

/* ==================== CREATION MODALS ==================== */

async function openLocationModal({ defaultUniverseId = "", defaultParentId = "", onSaved = null } = {}) {
  const [universes, locTypes, allLocs] = await Promise.all([
    api.listUniverses({ sort: "name_asc" }),
    api.listLocationTypes(),
    api.listLocations({ sort: "name_asc", limit: 500 }),
  ]);

  const modalRoot = openModal({
    title: defaultParentId ? "Create Child Location" : "Create Location",
    bodyHtml: `
      <form id="loc-create-form" class="form-grid" novalidate>
        <div class="field">
          <label class="field__label">Location Name *</label>
          <input name="name" class="input" required placeholder="e.g., Planet 7, Outer Dimension, Spire Facility" />
          <div class="field__error" id="loc-name-err"></div>
        </div>
        <div class="form-row">
          <div class="field">
            <label class="field__label">Location Type</label>
            <select name="location_type" class="select">
              ${locTypes.map((t) => `<option value="${escapeHtml(t.name)}" ${t.name === "Planet" ? "selected" : ""}>${escapeHtml(t.name)} (${escapeHtml(t.category)})</option>`).join("")}
            </select>
          </div>
          <div class="field">
            <label class="field__label">Universe (optional)</label>
            <select name="universe_id" class="select">
              <option value="">— Unassigned —</option>
              ${universes.map((u) => `<option value="${u.id}" ${String(defaultUniverseId) === String(u.id) ? "selected" : ""}>${escapeHtml(u.name)}</option>`).join("")}
            </select>
          </div>
        </div>
        <div class="field">
          <label class="field__label">Parent Location (optional — flexible hierarchy)</label>
          <select name="parent_location_id" class="select">
            <option value="">— Top-Level / Independent —</option>
            ${allLocs.map((l) => `<option value="${l.id}" ${String(defaultParentId) === String(l.id) ? "selected" : ""}>${escapeHtml(l.name)} (${escapeHtml(l.location_type)})</option>`).join("")}
          </select>
        </div>
        <div class="field"><label class="field__label">Short Summary</label><input name="short_summary" class="input" placeholder="One-line overview..." /></div>
        <div class="field"><label class="field__label">Description</label><textarea name="description" class="textarea" placeholder="Detailed worldbuilding notes..."></textarea></div>
        <div class="field"><label class="field__label">Tags (comma-separated)</label><input name="tags" class="input" placeholder="e.g., ocean, capital, hazardous" /></div>
      </form>
    `,
    footerHtml: `
      <button type="button" class="btn btn--ghost" data-modal-close>Cancel</button>
      <button type="button" class="btn btn--primary" id="save-loc-btn">Create Location</button>
    `,
  });

  const form = modalRoot.querySelector("#loc-create-form");
  const saveBtn = modalRoot.querySelector("#save-loc-btn");
  const submit = async () => {
    const fd = new FormData(form);
    const name = String(fd.get("name") || "").trim();
    if (!name) {
      modalRoot.querySelector("#loc-name-err").textContent = "Please enter a location name.";
      return;
    }
    saveBtn.disabled = true;
    try {
      const uid = fd.get("universe_id");
      const pid = fd.get("parent_location_id");
      const created = await api.createLocation({
        name,
        location_type: fd.get("location_type"),
        universe_id: uid ? Number(uid) : null,
        parent_location_id: pid ? Number(pid) : null,
        short_summary: fd.get("short_summary") || "",
        description: fd.get("description") || "",
        tags: fd.get("tags") || "",
      });
      closeModal();
      showToast(`Created location "${created.name}".`, "success");
      onSaved?.(created);
    } catch (err) {
      modalRoot.querySelector("#loc-name-err").textContent = err.message;
      saveBtn.disabled = false;
    }
  };
  saveBtn.addEventListener("click", submit);
  form.addEventListener("submit", (e) => { e.preventDefault(); submit(); });
}

function openCustomTypeModal(onCreated) {
  const modalRoot = openModal({
    title: "Create Custom Location Type",
    bodyHtml: `
      <form id="custom-type-form" class="form-grid">
        <div class="field"><label class="field__label">Type Name *</label><input name="name" class="input" required placeholder="e.g., Dyson Ring, Sky Citadel, Void Well" /></div>
        <div class="field"><label class="field__label">Category</label><input name="category" class="input" value="Custom" /></div>
        <div class="field__error" id="ctype-err"></div>
      </form>
    `,
    footerHtml: `<button type="button" class="btn btn--ghost" data-modal-close>Cancel</button><button type="button" class="btn btn--primary" id="save-ctype-btn">Create Type</button>`,
  });
  const form = modalRoot.querySelector("#custom-type-form");
  const btn = modalRoot.querySelector("#save-ctype-btn");
  const submit = async () => {
    const fd = new FormData(form);
    btn.disabled = true;
    try {
      const res = await api.createLocationType({ name: String(fd.get("name") || "").trim(), category: String(fd.get("category") || "Custom") });
      closeModal();
      showToast(`Added custom location type "${res.name}".`, "success");
      onCreated?.(res);
    } catch (err) {
      modalRoot.querySelector("#ctype-err").textContent = err.message;
      btn.disabled = false;
    }
  };
  btn.addEventListener("click", submit);
  form.addEventListener("submit", (e) => { e.preventDefault(); submit(); });
}

async function openCivModal({ onSaved = null } = {}) {
  const [universes, locs] = await Promise.all([
    api.listUniverses({ sort: "name_asc" }),
    api.listLocations({ sort: "name_asc", limit: 300 }),
  ]);
  const modalRoot = openModal({
    title: "Create Civilization",
    bodyHtml: `
      <form id="civ-form" class="form-grid">
        <div class="field"><label class="field__label">Name *</label><input name="name" class="input" required /></div>
        <div class="form-row">
          <div class="field"><label class="field__label">Universe</label><select name="universe_id" class="select"><option value="">— Unassigned —</option>${universes.map((u) => `<option value="${u.id}">${escapeHtml(u.name)}</option>`).join("")}</select></div>
          <div class="field"><label class="field__label">Primary Location</label><select name="primary_location_id" class="select"><option value="">— None —</option>${locs.map((l) => `<option value="${l.id}">${escapeHtml(l.name)} (${escapeHtml(l.location_type)})</option>`).join("")}</select></div>
        </div>
        <div class="form-row">
          <div class="field"><label class="field__label">Status</label><select name="status" class="select">${CIV_STATUSES.map((s) => `<option value="${s}">${s}</option>`).join("")}</select></div>
          <div class="field"><label class="field__label">Technology Level</label><input name="technology_level" class="input" placeholder="e.g., Interstellar, Arcane, Medieval" /></div>
        </div>
        <div class="field"><label class="field__label">Description</label><textarea name="description" class="textarea"></textarea></div>
        <div class="field__error" id="civ-err"></div>
      </form>
    `,
    footerHtml: `<button type="button" class="btn btn--ghost" data-modal-close>Cancel</button><button type="button" class="btn btn--primary" id="save-civ-btn">Create Civilization</button>`,
  });
  const form = modalRoot.querySelector("#civ-form");
  const btn = modalRoot.querySelector("#save-civ-btn");
  const submit = async () => {
    const fd = new FormData(form);
    const name = String(fd.get("name") || "").trim();
    if (!name) { modalRoot.querySelector("#civ-err").textContent = "Name is required."; return; }
    btn.disabled = true;
    try {
      const uid = fd.get("universe_id");
      const pid = fd.get("primary_location_id");
      const created = await api.createCivilization({
        name,
        universe_id: uid ? Number(uid) : null,
        primary_location_id: pid ? Number(pid) : null,
        status: fd.get("status"),
        technology_level: fd.get("technology_level") || "",
        description: fd.get("description") || "",
      });
      closeModal();
      showToast(`Created civilization "${created.name}".`, "success");
      onSaved?.(created);
    } catch (err) {
      modalRoot.querySelector("#civ-err").textContent = err.message;
      btn.disabled = false;
    }
  };
  btn.addEventListener("click", submit);
  form.addEventListener("submit", (e) => { e.preventDefault(); submit(); });
}

async function openSpeciesModal({ onSaved = null } = {}) {
  const [universes, locs] = await Promise.all([
    api.listUniverses({ sort: "name_asc" }),
    api.listLocations({ sort: "name_asc", limit: 300 }),
  ]);
  const modalRoot = openModal({
    title: "Create Species",
    bodyHtml: `
      <form id="sp-form" class="form-grid">
        <div class="field"><label class="field__label">Species Name *</label><input name="name" class="input" required /></div>
        <div class="form-row">
          <div class="field"><label class="field__label">Universe</label><select name="universe_id" class="select"><option value="">— Unassigned —</option>${universes.map((u) => `<option value="${u.id}">${escapeHtml(u.name)}</option>`).join("")}</select></div>
          <div class="field"><label class="field__label">Homeworld (optional)</label><select name="homeworld_id" class="select"><option value="">— Unknown / None —</option>${locs.map((l) => `<option value="${l.id}">${escapeHtml(l.name)}</option>`).join("")}</select></div>
        </div>
        <div class="form-row">
          <div class="field"><label class="field__label">Classification</label><input name="classification" class="input" placeholder="e.g., Humanoid, Synthetic, Voidborn" /></div>
          <div class="field"><label class="field__label">Status</label><select name="status" class="select">${SPECIES_STATUSES.map((s) => `<option value="${s}">${s}</option>`).join("")}</select></div>
        </div>
        <div class="field"><label class="field__label">Description</label><textarea name="description" class="textarea"></textarea></div>
        <div class="field__error" id="sp-err"></div>
      </form>
    `,
    footerHtml: `<button type="button" class="btn btn--ghost" data-modal-close>Cancel</button><button type="button" class="btn btn--primary" id="save-sp-btn">Create Species</button>`,
  });
  const form = modalRoot.querySelector("#sp-form");
  const btn = modalRoot.querySelector("#save-sp-btn");
  const submit = async () => {
    const fd = new FormData(form);
    const name = String(fd.get("name") || "").trim();
    if (!name) { modalRoot.querySelector("#sp-err").textContent = "Species name is required."; return; }
    btn.disabled = true;
    try {
      const uid = fd.get("universe_id");
      const hwid = fd.get("homeworld_id");
      const created = await api.createSpecies({
        name,
        universe_id: uid ? Number(uid) : null,
        homeworld_id: hwid ? Number(hwid) : null,
        classification: fd.get("classification") || "",
        status: fd.get("status"),
        description: fd.get("description") || "",
      });
      closeModal();
      showToast(`Created species "${created.name}".`, "success");
      onSaved?.(created);
    } catch (err) {
      modalRoot.querySelector("#sp-err").textContent = err.message;
      btn.disabled = false;
    }
  };
  btn.addEventListener("click", submit);
  form.addEventListener("submit", (e) => { e.preventDefault(); submit(); });
}

/* ==================== MAIN VIEW ROUTER ==================== */

export async function renderWorldsView(container) {
  const wv = state.worldsView;
  const rerun = () => {
    if (document.body.contains(container)) renderWorldsView(container);
  };

  if (wv.selectedLocationId) {
    await renderLocationDetail(container, wv.selectedLocationId, rerun);
    return;
  }
  if (wv.selectedCivId) {
    await renderCivDetail(container, wv.selectedCivId, rerun);
    return;
  }
  if (wv.selectedSpeciesId) {
    await renderSpeciesDetail(container, wv.selectedSpeciesId, rerun);
    return;
  }

  renderLoading(container, "Loading World Builder...");

  let universes = [];
  let locTypes = [];
  let locations = [];
  let treeNodes = [];
  let civs = [];
  let speciesList = [];
  let searchRes = null;

  try {
    [universes, locTypes] = await Promise.all([
      api.listUniverses({ sort: "name_asc" }),
      api.listLocationTypes(),
    ]);
    if (wv.tab === "locations") {
      locations = await api.listLocations({
        universeId: wv.universeId,
        locationType: wv.locationType,
        search: wv.search,
        sort: wv.sort,
      });
    } else if (wv.tab === "tree") {
      treeNodes = await api.getLocationsTree(wv.universeId);
    } else if (wv.tab === "civilizations") {
      civs = await api.listCivilizations({ universeId: wv.universeId, status: wv.civStatus, search: wv.search });
    } else if (wv.tab === "species") {
      speciesList = await api.listSpecies({ universeId: wv.universeId, status: wv.speciesStatus, search: wv.search });
    } else if (wv.tab === "search") {
      searchRes = await api.searchWorlds({ q: wv.search, universeId: wv.universeId, entityType: wv.worldSearchEntity });
    }
  } catch (err) {
    renderErrorState(container, err.message, rerun);
    return;
  }

  const headerBar = `
    <div class="section-bar">
      <div class="segmented" style="flex-wrap:wrap;">
        <button type="button" class="segmented__btn ${wv.tab === "locations" ? "is-active" : ""}" data-wtab="locations">World Directory</button>
        <button type="button" class="segmented__btn ${wv.tab === "tree" ? "is-active" : ""}" data-wtab="tree">Hierarchy Tree</button>
        <button type="button" class="segmented__btn ${wv.tab === "civilizations" ? "is-active" : ""}" data-wtab="civilizations">Civilizations</button>
        <button type="button" class="segmented__btn ${wv.tab === "species" ? "is-active" : ""}" data-wtab="species">Species</button>
        <button type="button" class="segmented__btn ${wv.tab === "search" ? "is-active" : ""}" data-wtab="search">Search Worlds</button>
      </div>
      <div class="action-row">
        <button type="button" class="btn btn--ghost btn--sm" data-action="new-type">${icon("plus")} <span>Custom Type</span></button>
        <button type="button" class="btn btn--secondary btn--sm" data-action="new-civ">${icon("shield")} <span>New Civilization</span></button>
        <button type="button" class="btn btn--secondary btn--sm" data-action="new-species">${icon("users")} <span>New Species</span></button>
        <button type="button" class="btn btn--primary btn--sm" data-action="new-loc">${icon("globe")} <span>New Location</span></button>
      </div>
    </div>
  `;

  let bodyHtml = "";

  if (wv.tab === "locations") {
    bodyHtml = `
      <div class="toolbar">
        <div class="search-box"><span class="search-box__icon">${icon("search")}</span><input id="w-search" class="input" type="search" placeholder="Search locations, types, tags..." value="${escapeHtml(wv.search)}" /></div>
        <select id="w-uni" class="select"><option value="">All Universes</option>${universes.map((u) => `<option value="${u.id}" ${String(wv.universeId) === String(u.id) ? "selected" : ""}>${escapeHtml(u.name)}</option>`).join("")}</select>
        <select id="w-type" class="select"><option value="">All Types</option>${locTypes.map((t) => `<option value="${escapeHtml(t.name)}" ${wv.locationType === t.name ? "selected" : ""}>${escapeHtml(t.name)}</option>`).join("")}</select>
        <select id="w-sort" class="select">
          <option value="updated_desc" ${wv.sort === "updated_desc" ? "selected" : ""}>Recently Updated</option>
          <option value="name_asc" ${wv.sort === "name_asc" ? "selected" : ""}>Name (A–Z)</option>
          <option value="order_asc" ${wv.sort === "order_asc" ? "selected" : ""}>Sort Order</option>
        </select>
      </div>
      ${
        locations.length
          ? `<div class="universe-grid">${locations.map((l) => `
              <article class="panel panel--interactive universe-card" data-open-loc="${l.id}">
                <div class="universe-card__cover">
                  ${l.cover_image_path ? `<img src="${escapeHtml(l.cover_image_path)}" alt="${escapeHtml(l.name)}" />` : `<div class="universe-card__sigil">${escapeHtml(initial(l.name))}</div>`}
                  <span class="universe-card__count loc-type-pill">${escapeHtml(l.location_type)}</span>
                </div>
                <div class="universe-card__body">
                  <h3 class="universe-card__title">${escapeHtml(l.name)}</h3>
                  ${l.hierarchy_path ? `<div style="font-size:0.78rem;color:var(--accent-secondary);">${escapeHtml(l.hierarchy_path)}</div>` : ""}
                  <p class="universe-card__desc">${l.short_summary || l.description ? escapeHtml(l.short_summary || l.description) : '<span style="color:var(--text-muted)">No description yet.</span>'}</p>
                  <div class="metric-chips">
                    <span class="metric-chip">${l.child_count} child</span>
                    <span class="metric-chip">${l.civilization_count} civ</span>
                    <span class="metric-chip">${l.species_count} species</span>
                    <span class="metric-chip">${l.character_count} char</span>
                  </div>
                </div>
                <div class="universe-card__footer">
                  <span class="universe-card__updated">Updated ${formatRelativeTime(l.updated_at)}</span>
                </div>
              </article>
            `).join("")}</div>`
          : `<div class="empty-state">
              <div class="empty-state__icon">${icon("globe")}</div>
              <div class="empty-state__title">No world locations created yet</div>
              <p class="empty-state__desc">Create a Cosmology, Dimension, Galaxy, Planet, Region, City, Facility — or define your own custom location type.</p>
              <button type="button" class="btn btn--primary btn--sm" data-action="new-loc">${icon("plus")} <span>Create First Location</span></button>
            </div>`
      }
    `;
  } else if (wv.tab === "tree") {
    const renderNode = (node) => {
      const hasChildren = node.children?.length > 0;
      return `
        <div class="tree-node">
          <div class="tree-node__row">
            ${hasChildren ? `<button type="button" class="tree-toggle" aria-expanded="true" data-tree-toggle>${icon("chevronRight")}</button>` : `<span class="tree-toggle tree-toggle--spacer">${icon("chevronRight")}</span>`}
            <div class="tree-node__label" data-open-loc="${node.id}">
              <span class="badge loc-type-pill">${escapeHtml(node.location_type)}</span>
              <span class="tree-node__title">${escapeHtml(node.name)}</span>
              ${hasChildren ? `<span style="font-size:0.75rem;color:var(--text-muted);">(${node.children.length})</span>` : ""}
            </div>
            <button type="button" class="btn btn--ghost btn--sm" data-add-child="${node.id}" title="Add child location">${icon("plus")} <span>Child</span></button>
          </div>
          ${hasChildren ? `<div class="tree-node__children">${node.children.map(renderNode).join("")}</div>` : ""}
        </div>
      `;
    };
    bodyHtml = `
      <div class="section-bar">
        <select id="w-uni" class="select"><option value="">All Universes</option>${universes.map((u) => `<option value="${u.id}" ${String(wv.universeId) === String(u.id) ? "selected" : ""}>${escapeHtml(u.name)}</option>`).join("")}</select>
        <div class="action-row">
          <button type="button" class="btn btn--ghost btn--sm" data-expand-all>Expand All</button>
          <button type="button" class="btn btn--ghost btn--sm" data-collapse-all>Collapse All</button>
        </div>
      </div>
      ${treeNodes.length ? `<div class="tree-root">${treeNodes.map(renderNode).join("")}</div>` : `<div class="empty-state"><div class="empty-state__icon">${icon("tree")}</div><div class="empty-state__title">Hierarchy tree is empty</div><p class="empty-state__desc">Add top-level dimensions, galaxies, planets, or independent facilities to build your cosmology.</p></div>`}
    `;
  } else if (wv.tab === "civilizations") {
    bodyHtml = `
      <div class="toolbar">
        <div class="search-box"><span class="search-box__icon">${icon("search")}</span><input id="w-search" class="input" type="search" placeholder="Search civilizations..." value="${escapeHtml(wv.search)}" /></div>
        <select id="w-uni" class="select"><option value="">All Universes</option>${universes.map((u) => `<option value="${u.id}" ${String(wv.universeId) === String(u.id) ? "selected" : ""}>${escapeHtml(u.name)}</option>`).join("")}</select>
        <select id="w-civ-status" class="select"><option value="">All Statuses</option>${CIV_STATUSES.map((s) => `<option value="${s}" ${wv.civStatus === s ? "selected" : ""}>${s}</option>`).join("")}</select>
      </div>
      ${civs.length ? `<div class="universe-grid">${civs.map((cv) => `
        <article class="panel panel--interactive project-card" style="cursor:pointer;" data-open-civ="${cv.id}">
          <div class="action-row" style="gap:6px;"><span class="badge badge--series">${escapeHtml(cv.status)}</span>${cv.technology_level ? `<span class="metric-chip">${escapeHtml(cv.technology_level)}</span>` : ""}</div>
          <h4 class="project-card__title">${escapeHtml(cv.name)}</h4>
          <p class="project-card__desc">${cv.description ? escapeHtml(cv.description) : "No description yet."}</p>
          <div class="metric-chips"><span class="metric-chip">${cv.locations.length} location(s)</span><span class="metric-chip">${cv.characters.length} character(s)</span></div>
        </article>
      `).join("")}</div>` : `<div class="empty-state"><div class="empty-state__icon">${icon("shield")}</div><div class="empty-state__title">No civilizations yet</div><button type="button" class="btn btn--primary btn--sm" data-action="new-civ">Create Civilization</button></div>`}
    `;
  } else if (wv.tab === "species") {
    bodyHtml = `
      <div class="toolbar">
        <div class="search-box"><span class="search-box__icon">${icon("search")}</span><input id="w-search" class="input" type="search" placeholder="Search species..." value="${escapeHtml(wv.search)}" /></div>
        <select id="w-uni" class="select"><option value="">All Universes</option>${universes.map((u) => `<option value="${u.id}" ${String(wv.universeId) === String(u.id) ? "selected" : ""}>${escapeHtml(u.name)}</option>`).join("")}</select>
        <select id="w-sp-status" class="select"><option value="">All Statuses</option>${SPECIES_STATUSES.map((s) => `<option value="${s}" ${wv.speciesStatus === s ? "selected" : ""}>${s}</option>`).join("")}</select>
      </div>
      ${speciesList.length ? `<div class="universe-grid">${speciesList.map((sp) => `
        <article class="panel panel--interactive project-card" style="cursor:pointer;" data-open-sp="${sp.id}">
          <div class="action-row" style="gap:6px;"><span class="badge badge--novel">${escapeHtml(sp.status)}</span>${sp.classification ? `<span class="metric-chip">${escapeHtml(sp.classification)}</span>` : ""}</div>
          <h4 class="project-card__title">${escapeHtml(sp.name)}</h4>
          <p class="project-card__desc">${sp.description ? escapeHtml(sp.description) : "No description yet."}</p>
          <div class="metric-chips"><span class="metric-chip">${sp.homeworld_name ? `Home: ${escapeHtml(sp.homeworld_name)}` : "No homeworld"}</span><span class="metric-chip">${sp.characters.length} character(s)</span></div>
        </article>
      `).join("")}</div>` : `<div class="empty-state"><div class="empty-state__icon">${icon("users")}</div><div class="empty-state__title">No species records yet</div><button type="button" class="btn btn--primary btn--sm" data-action="new-species">Create Species</button></div>`}
    `;
  } else {
    bodyHtml = `
      <div class="toolbar">
        <div class="search-box"><span class="search-box__icon">${icon("search")}</span><input id="w-search" class="input" type="search" placeholder="Search locations, planets, dimensions, civilizations, species..." value="${escapeHtml(wv.search)}" /></div>
        <select id="w-entity" class="select">
          <option value="">All World Entities</option>
          <option value="location" ${wv.worldSearchEntity === "location" ? "selected" : ""}>Locations</option>
          <option value="planet" ${wv.worldSearchEntity === "planet" ? "selected" : ""}>Planets</option>
          <option value="dimension" ${wv.worldSearchEntity === "dimension" ? "selected" : ""}>Dimensions</option>
          <option value="civilization" ${wv.worldSearchEntity === "civilization" ? "selected" : ""}>Civilizations</option>
          <option value="species" ${wv.worldSearchEntity === "species" ? "selected" : ""}>Species</option>
        </select>
        <select id="w-uni" class="select"><option value="">All Universes</option>${universes.map((u) => `<option value="${u.id}" ${String(wv.universeId) === String(u.id) ? "selected" : ""}>${escapeHtml(u.name)}</option>`).join("")}</select>
      </div>
      ${searchRes?.items?.length ? `<div class="search-results-list">${searchRes.items.map((it) => `
        <article class="panel panel--interactive search-result-card" data-ws-type="${it.entity_type}" data-ws-id="${it.id}">
          <div>
            <div class="action-row" style="gap:6px;margin-bottom:4px;"><span class="badge loc-type-pill">${escapeHtml(it.display_type)}</span>${it.status ? `<span class="metric-chip">${escapeHtml(it.status)}</span>` : ""}</div>
            <strong>${escapeHtml(it.name)}</strong>
            ${it.hierarchy_path ? `<div class="search-result-card__path">${escapeHtml(it.hierarchy_path)}</div>` : ""}
          </div>
          <span style="font-size:0.78rem;color:var(--text-muted);">${formatRelativeTime(it.updated_at)}</span>
        </article>
      `).join("")}</div>` : `<div class="empty-state"><div class="empty-state__title">No worldbuilding results</div><p class="empty-state__desc">Try another keyword or create your first location, civilization, or species.</p></div>`}
    `;
  }

  container.innerHTML = `<div class="stack view-enter">${headerBar}${bodyHtml}</div>`;

  // Bind navigation & actions
  container.querySelectorAll("[data-wtab]").forEach((b) => b.addEventListener("click", () => { wv.tab = b.dataset.wtab; rerun(); }));
  container.querySelectorAll('[data-action="new-loc"]').forEach((b) => b.addEventListener("click", () => openLocationModal({ defaultUniverseId: wv.universeId, onSaved: (c) => { wv.selectedLocationId = c.id; rerun(); } })));
  container.querySelectorAll('[data-action="new-type"]').forEach((b) => b.addEventListener("click", () => openCustomTypeModal(rerun)));
  container.querySelectorAll('[data-action="new-civ"]').forEach((b) => b.addEventListener("click", () => openCivModal({ onSaved: (c) => { wv.selectedCivId = c.id; rerun(); } })));
  container.querySelectorAll('[data-action="new-species"]').forEach((b) => b.addEventListener("click", () => openSpeciesModal({ onSaved: (s) => { wv.selectedSpeciesId = s.id; rerun(); } })));

  const ws = container.querySelector("#w-search");
  if (ws) {
    ws.addEventListener("input", debounce(() => { wv.search = ws.value; rerun(); }, 260));
    if (wv.search) { ws.focus(); ws.setSelectionRange(ws.value.length, ws.value.length); }
  }
  container.querySelector("#w-uni")?.addEventListener("change", (e) => { wv.universeId = e.target.value; rerun(); });
  container.querySelector("#w-type")?.addEventListener("change", (e) => { wv.locationType = e.target.value; rerun(); });
  container.querySelector("#w-sort")?.addEventListener("change", (e) => { wv.sort = e.target.value; rerun(); });
  container.querySelector("#w-civ-status")?.addEventListener("change", (e) => { wv.civStatus = e.target.value; rerun(); });
  container.querySelector("#w-sp-status")?.addEventListener("change", (e) => { wv.speciesStatus = e.target.value; rerun(); });
  container.querySelector("#w-entity")?.addEventListener("change", (e) => { wv.worldSearchEntity = e.target.value; rerun(); });

  container.querySelectorAll("[data-open-loc]").forEach((el) => el.addEventListener("click", (e) => { if (e.target.closest("button[data-add-child]")) return; wv.selectedLocationId = Number(el.dataset.openLoc); rerun(); }));
  container.querySelectorAll("[data-add-child]").forEach((b) => b.addEventListener("click", (e) => { e.stopPropagation(); openLocationModal({ defaultParentId: Number(b.dataset.addChild), defaultUniverseId: wv.universeId, onSaved: rerun }); }));
  container.querySelectorAll("[data-open-civ]").forEach((el) => el.addEventListener("click", () => { wv.selectedCivId = Number(el.dataset.openCiv); rerun(); }));
  container.querySelectorAll("[data-open-sp]").forEach((el) => el.addEventListener("click", () => { wv.selectedSpeciesId = Number(el.dataset.openSp); rerun(); }));
  container.querySelectorAll("[data-ws-type]").forEach((el) => el.addEventListener("click", () => {
    const t = el.dataset.wsType;
    const id = Number(el.dataset.wsId);
    if (t === "location") wv.selectedLocationId = id;
    else if (t === "civilization") wv.selectedCivId = id;
    else wv.selectedSpeciesId = id;
    rerun();
  }));
  container.querySelectorAll("[data-tree-toggle]").forEach((btn) => btn.addEventListener("click", (e) => {
    e.stopPropagation();
    const exp = btn.getAttribute("aria-expanded") === "true";
    btn.setAttribute("aria-expanded", String(!exp));
    const ch = btn.closest(".tree-node")?.querySelector(":scope > .tree-node__children");
    if (ch) ch.hidden = exp;
  }));
  container.querySelector("[data-expand-all]")?.addEventListener("click", () => {
    container.querySelectorAll("[data-tree-toggle]").forEach((b) => b.setAttribute("aria-expanded", "true"));
    container.querySelectorAll(".tree-node__children").forEach((c) => { c.hidden = false; });
  });
  container.querySelector("[data-collapse-all]")?.addEventListener("click", () => {
    container.querySelectorAll("[data-tree-toggle]").forEach((b) => b.setAttribute("aria-expanded", "false"));
    container.querySelectorAll(".tree-node__children").forEach((c) => { c.hidden = true; });
  });
}

/* ==================== LOCATION DETAIL PAGE ==================== */

async function renderLocationDetail(container, locationId, onNavigate) {
  const wv = state.worldsView;
  renderLoading(container, "Opening location...");

  let loc;
  let allLocs = [];
  let locTypes = [];
  let allCivs = [];
  let allSpecies = [];
  let allCharsRes = { items: [] };
  try {
    [loc, allLocs, locTypes, allCivs, allSpecies, allCharsRes] = await Promise.all([
      api.getLocation(locationId, { touch: true }),
      api.listLocations({ sort: "name_asc", limit: 500 }),
      api.listLocationTypes(),
      api.listCivilizations({ sort: "name_asc" }),
      api.listSpecies({ sort: "name_asc" }),
      api.listCharacters({ sort: "name_asc", limit: 200 }),
    ]);
  } catch (err) {
    wv.selectedLocationId = null;
    renderErrorState(container, err.message, onNavigate);
    return;
  }

  const refresh = () => renderLocationDetail(container, locationId, onNavigate);
  const isPlanet = String(loc.location_type || "").toLowerCase() === "planet";
  const pd = loc.planet_details || {};

  const crumbs = [
    { label: "Storyverse", onClick: () => navigate("dashboard") },
    { label: "World Builder", onClick: () => { wv.selectedLocationId = null; onNavigate(); } },
    ...loc.breadcrumbs.map((b, idx) =>
      idx === loc.breadcrumbs.length - 1
        ? { label: b.name }
        : { label: b.name, onClick: () => { wv.selectedLocationId = b.id; onNavigate(); } }
    ),
  ];

  const mapsHtml = loc.maps.map((m) => `
    <div class="panel panel__body--padded stack" style="gap:12px;">
      <div class="section-bar">
        <div>
          <strong>${escapeHtml(m.title)}</strong> <span class="badge loc-type-pill">${escapeHtml(m.map_type)}</span>
          <span class="badge badge--warning" style="margin-left:6px;">Organizational Aid</span>
        </div>
        <button type="button" class="icon-btn icon-btn--danger" data-del-map="${m.id}" title="Delete map">${icon("trash")}</button>
      </div>
      <p class="field__hint">Click anywhere on the map image to place a marker linked to an existing location.</p>
      <div class="map-stage" data-map-stage="${m.id}">
        <img src="${escapeHtml(m.image_path)}" alt="${escapeHtml(m.title)}" />
        ${m.markers.map((mk) => `
          <div class="map-pin" style="left:${mk.x_percent}%;top:${mk.y_percent}%;" data-pin-loc="${mk.linked_location_id ?? ""}" data-pin-id="${mk.id}" title="${escapeHtml(mk.label)}${mk.linked_location_name ? ` → ${escapeHtml(mk.linked_location_name)}` : ""}">
            <div class="map-pin__dot"></div>
            <div class="map-pin__label">${escapeHtml(mk.label)}</div>
          </div>
        `).join("")}
      </div>
      ${m.markers.length ? `<div class="tag-row">${m.markers.map((mk) => `<span class="badge badge--series">${escapeHtml(mk.label)} (${mk.x_percent.toFixed(0)}%, ${mk.y_percent.toFixed(0)}%) <button type="button" data-del-marker="${mk.id}" style="border:none;background:none;color:inherit;padding-left:4px;font-weight:700;">&times;</button></span>`).join("")}</div>` : ""}
    </div>
  `).join("");

  container.innerHTML = `
    <div class="stack view-enter">
      ${renderBreadcrumb(crumbs)}

      <div class="section-bar">
        <button type="button" class="btn btn--ghost btn--sm" data-action="back">${icon("arrowLeft")} <span>Back to World Builder</span></button>
        <div class="action-row">
          <label class="btn btn--secondary btn--sm" for="loc-cover-input">${icon("upload")} <span>Cover Image</span></label>
          <input id="loc-cover-input" type="file" accept=".png,.jpg,.jpeg,.webp,.gif,image/*" hidden />
          <button type="button" class="btn btn--primary btn--sm" id="add-child-loc-btn">${icon("plus")} <span>Add Child Location</span></button>
          <button type="button" class="btn btn--danger btn--sm" id="del-loc-btn">${icon("trash")} <span>Delete</span></button>
        </div>
      </div>

      <section class="universe-hero">
        <div class="universe-hero__media">
          ${loc.cover_image_path ? `<img src="${escapeHtml(loc.cover_image_path)}" alt="${escapeHtml(loc.name)}" />` : `<div class="universe-card__sigil" style="width:74px;height:74px;font-size:2rem;">${escapeHtml(initial(loc.name))}</div>`}
        </div>
        <div class="universe-hero__info">
          <div>
            <div class="action-row" style="gap:7px;margin-bottom:8px;">
              <span class="badge loc-type-pill">${escapeHtml(loc.location_type)}</span>
              <span class="metric-chip">${escapeHtml(loc.canon_status)}</span>
              ${loc.universe_name ? `<span class="metric-chip">${escapeHtml(loc.universe_name)}</span>` : ""}
            </div>
            <h2 class="universe-hero__title">${escapeHtml(loc.name)}</h2>
            <p class="universe-hero__desc">${escapeHtml(loc.short_summary || loc.description || "No description yet.")}</p>
          </div>
          <div class="metric-chips">
            <span class="metric-chip">${loc.children.length} child locations</span>
            <span class="metric-chip">${loc.civilizations.length} civilizations</span>
            <span class="metric-chip">${loc.species.length} species</span>
            <span class="metric-chip">${loc.characters.length} characters</span>
            <span class="metric-chip">Created ${formatDateTime(loc.created_at)}</span>
          </div>
        </div>
      </section>

      <!-- Location Editor -->
      <form id="loc-edit-form" class="panel panel__body--padded form-grid">
        <h3 class="panel__title">Overview, Physical &amp; Geography</h3>
        <div class="form-row">
          <div class="field"><label class="field__label">Name *</label><input name="name" class="input" value="${escapeHtml(loc.name)}" required /></div>
          <div class="field"><label class="field__label">Location Type</label><select name="location_type" class="select">${locTypes.map((t) => `<option value="${escapeHtml(t.name)}" ${t.name === loc.location_type ? "selected" : ""}>${escapeHtml(t.name)}</option>`).join("")}</select></div>
        </div>
        <div class="form-row">
          <div class="field">
            <label class="field__label">Parent Location (cycle-safe)</label>
            <select name="parent_location_id" class="select">
              <option value="">— Top-Level / Independent —</option>
              ${allLocs.filter((l) => l.id !== loc.id).map((l) => `<option value="${l.id}" ${loc.parent_location_id === l.id ? "selected" : ""}>${escapeHtml(l.name)} (${escapeHtml(l.location_type)})</option>`).join("")}
            </select>
          </div>
          <div class="field"><label class="field__label">Tags</label><input name="tags" class="input" value="${escapeHtml(loc.tags)}" /></div>
        </div>
        <div class="field"><label class="field__label">Short Summary</label><input name="short_summary" class="input" value="${escapeHtml(loc.short_summary)}" /></div>
        <div class="field"><label class="field__label">Description</label><textarea name="description" class="textarea">${escapeHtml(loc.description)}</textarea></div>
        <div class="form-row">
          <div class="field"><label class="field__label">Physical Characteristics</label><textarea name="physical_characteristics" class="textarea" style="min-height:66px;">${escapeHtml(loc.physical_characteristics)}</textarea></div>
          <div class="field"><label class="field__label">Environmental Conditions</label><textarea name="environmental_conditions" class="textarea" style="min-height:66px;">${escapeHtml(loc.environmental_conditions)}</textarea></div>
        </div>
        <div class="form-row">
          <div class="field"><label class="field__label">Climate</label><input name="climate" class="input" value="${escapeHtml(loc.climate)}" /></div>
          <div class="field"><label class="field__label">Size / Dimensions</label><input name="size_dimensions" class="input" value="${escapeHtml(loc.size_dimensions)}" /></div>
        </div>
        <div class="form-row">
          <div class="field"><label class="field__label">Population</label><input name="population" class="input" value="${escapeHtml(loc.population)}" /></div>
          <div class="field"><label class="field__label">Current Condition</label><input name="current_condition" class="input" value="${escapeHtml(loc.current_condition)}" /></div>
        </div>
        <div class="field"><label class="field__label">Geography</label><textarea name="geography" class="textarea" style="min-height:66px;">${escapeHtml(loc.geography)}</textarea></div>
        <div class="field"><label class="field__label">Historical Notes</label><textarea name="historical_notes" class="textarea" style="min-height:66px;">${escapeHtml(loc.historical_notes)}</textarea></div>
        <div class="field"><label class="field__label">Notes &amp; References</label><textarea name="notes_references" class="textarea" style="min-height:66px;">${escapeHtml(loc.notes_references)}</textarea></div>
        <div class="action-row"><button type="submit" class="btn btn--primary btn--sm">${icon("check")} <span>Save Location</span></button></div>
      </form>

      ${isPlanet ? `
        <form id="planet-form" class="panel panel__body--padded form-grid">
          <h3 class="panel__title">Planet Details (Custom Fictional Units Supported)</h3>
          <div class="form-row">
            <div class="field"><label class="field__label">Planet Type</label><input name="planet_type" class="input" value="${escapeHtml(pd.planet_type || "")}" placeholder="e.g., Oceanic, Terrestrial, Artificial Shell" /></div>
            <div class="field"><label class="field__label">Diameter</label><input name="diameter" class="input" value="${escapeHtml(pd.diameter || "")}" placeholder="e.g., 14,200 km or 1.2 Standard" /></div>
          </div>
          <div class="form-row">
            <div class="field"><label class="field__label">Gravity</label><input name="gravity" class="input" value="${escapeHtml(pd.gravity || "")}" placeholder="e.g., 0.85 G" /></div>
            <div class="field"><label class="field__label">Temperature Range</label><input name="temperature_range" class="input" value="${escapeHtml(pd.temperature_range || "")}" /></div>
          </div>
          <div class="form-row">
            <div class="field"><label class="field__label">Day Length</label><input name="day_length" class="input" value="${escapeHtml(pd.day_length || "")}" /></div>
            <div class="field"><label class="field__label">Year Length</label><input name="year_length" class="input" value="${escapeHtml(pd.year_length || "")}" /></div>
          </div>
          <div class="form-row">
            <div class="field"><label class="field__label">Number of Moons</label><input name="moon_count" class="input" value="${escapeHtml(pd.moon_count || "")}" /></div>
            <div class="field"><label class="field__label">Technology Level</label><input name="technology_level" class="input" value="${escapeHtml(pd.technology_level || "")}" /></div>
          </div>
          <div class="form-row">
            <div class="field"><label class="field__label">Water Coverage</label><input name="water_coverage" class="input" value="${escapeHtml(pd.water_coverage || "")}" /></div>
            <div class="field"><label class="field__label">Land Coverage</label><input name="land_coverage" class="input" value="${escapeHtml(pd.land_coverage || "")}" /></div>
          </div>
          <div class="field"><label class="field__label">Atmosphere</label><textarea name="atmosphere" class="textarea" style="min-height:60px;">${escapeHtml(pd.atmosphere || "")}</textarea></div>
          <div class="field"><label class="field__label">Surface Composition &amp; Ecosystem</label><textarea name="ecosystem" class="textarea" style="min-height:60px;">${escapeHtml(pd.ecosystem || "")}</textarea></div>
          <div class="field"><label class="field__label">Environmental Dangers &amp; Landmarks</label><textarea name="environmental_dangers" class="textarea" style="min-height:60px;">${escapeHtml(pd.environmental_dangers || "")}</textarea></div>
          <div class="action-row"><button type="submit" class="btn btn--primary btn--sm">${icon("check")} <span>Save Planet Specs</span></button></div>
        </form>
      ` : ""}

      <!-- Child Locations -->
      <section class="panel panel__body--padded">
        <div class="section-bar" style="margin-bottom:10px;"><h3 class="panel__title">Child Locations (${loc.children.length})</h3></div>
        ${loc.children.length ? `<div class="ordered-list">${loc.children.map((ch, idx) => `
          <div class="ordered-row">
            <div class="order-num">${escapeHtml(ch.location_type)}</div>
            <div class="ordered-row__main" style="cursor:pointer;" data-open-child="${ch.id}"><strong>${escapeHtml(ch.name)}</strong></div>
            <div class="ordered-row__controls">
              <button type="button" class="icon-btn" data-ch-up="${ch.id}" ${idx === 0 ? "disabled" : ""}>${icon("arrowUp")}</button>
              <button type="button" class="icon-btn" data-ch-down="${ch.id}" ${idx === loc.children.length - 1 ? "disabled" : ""}>${icon("arrowDown")}</button>
            </div>
          </div>
        `).join("")}</div>` : `<span class="field__hint">No child locations yet.</span>`}
      </section>

      <!-- Linked Civilizations, Species & Characters -->
      <section class="dashboard-grid">
        <div class="panel panel__body--padded stack" style="gap:12px;">
          <h3 class="panel__title">Civilizations (${loc.civilizations.length})</h3>
          <div class="tag-row">${loc.civilizations.map((c) => `<span class="badge badge--series">${escapeHtml(c.name)} <button type="button" data-unlink-civ="${c.link_id}" style="border:none;background:none;color:inherit;padding-left:4px;font-weight:700;">&times;</button></span>`).join("") || `<span class="field__hint">None linked.</span>`}</div>
          <form id="link-civ-form" class="toolbar">
            <select name="civilization_id" class="select" style="flex:1;">${allCivs.map((c) => `<option value="${c.id}">${escapeHtml(c.name)}</option>`).join("")}</select>
            <button type="submit" class="btn btn--secondary btn--sm" ${!allCivs.length ? "disabled" : ""}>Link</button>
          </form>

          <h3 class="panel__title" style="margin-top:8px;">Species (${loc.species.length})</h3>
          <div class="tag-row">${loc.species.map((s) => `<span class="badge badge--novel">${escapeHtml(s.name)} <button type="button" data-unlink-sp="${s.link_id}" style="border:none;background:none;color:inherit;padding-left:4px;font-weight:700;">&times;</button></span>`).join("") || `<span class="field__hint">None linked.</span>`}</div>
          <form id="link-sp-form" class="toolbar">
            <select name="species_id" class="select" style="flex:1;">${allSpecies.map((s) => `<option value="${s.id}">${escapeHtml(s.name)}</option>`).join("")}</select>
            <button type="submit" class="btn btn--secondary btn--sm" ${!allSpecies.length ? "disabled" : ""}>Link</button>
          </form>
        </div>

        <div class="panel panel__body--padded stack" style="gap:12px;">
          <h3 class="panel__title">Associated Characters (${loc.characters.length})</h3>
          <div class="activity-list">${loc.characters.map((ch) => `<div class="activity-row" style="cursor:default;"><div><strong>${escapeHtml(ch.full_name)}</strong><div class="activity-row__meta">${escapeHtml(ch.relation_type)}</div></div><button type="button" class="icon-btn icon-btn--danger" data-unlink-char="${ch.link_id}">${icon("trash")}</button></div>`).join("") || `<span class="field__hint">No characters linked yet.</span>`}</div>
          <form id="link-char-form" class="toolbar">
            <select name="character_id" class="select" style="flex:1;">${allCharsRes.items.map((c) => `<option value="${c.id}">${escapeHtml(c.full_name)}</option>`).join("")}</select>
            <select name="relation_type" class="select">${CHAR_LOC_RELATIONS.map((r) => `<option value="${r}">${r}</option>`).join("")}</select>
            <button type="submit" class="btn btn--secondary btn--sm" ${!allCharsRes.items.length ? "disabled" : ""}>Link</button>
          </form>
        </div>
      </section>

      <!-- Visual Maps & Markers -->
      <section class="panel panel__body--padded stack" style="gap:14px;">
        <h3 class="panel__title">Visual Maps (${loc.maps.length})</h3>
        ${mapsHtml}
        <form id="map-upload-form" class="toolbar" style="border-top:1px solid var(--border-subtle);padding-top:12px;">
          <input name="title" class="input" placeholder="Map title..." style="max-width:200px;" required />
          <select name="map_type" class="select">
            <option>Planet Map</option><option>Region Map</option><option>City Map</option><option>Custom Map</option>
          </select>
          <input name="file" type="file" accept=".png,.jpg,.jpeg,.webp,.gif,image/*" required />
          <button type="submit" class="btn btn--primary btn--sm">${icon("upload")} <span>Upload Map</span></button>
        </form>
      </section>
    </div>
  `;

  bindBreadcrumb(container, crumbs);
  container.querySelector('[data-action="back"]').addEventListener("click", () => { wv.selectedLocationId = null; onNavigate(); });
  container.querySelector("#add-child-loc-btn").addEventListener("click", () => openLocationModal({ defaultParentId: loc.id, defaultUniverseId: loc.universe_id || "", onSaved: refresh }));

  container.querySelector("#loc-cover-input").addEventListener("change", async (e) => {
    const f = e.target.files?.[0];
    if (!f) return;
    try { await api.uploadLocationCover(loc.id, f); showToast("Cover updated.", "success"); refresh(); }
    catch (err) { showToast(err.message, "error"); }
  });

  container.querySelector("#del-loc-btn").addEventListener("click", async () => {
    const ok = await confirmDialog({
      title: `Delete "${loc.name}"?`,
      message: loc.children.length
        ? `This location has <strong>${loc.children.length} child location(s)</strong>. They will be safely promoted up one level.`
        : `Delete <strong>${escapeHtml(loc.name)}</strong> permanently?`,
      confirmLabel: "Delete Safely",
      danger: true,
    });
    if (!ok) return;
    try {
      const res = await api.deleteLocation(loc.id, { mode: "promote", confirm: true });
      showToast(res.message, "success");
      wv.selectedLocationId = loc.parent_location_id || null;
      onNavigate();
    } catch (err) { showToast(err.message, "error"); }
  });

  container.querySelector("#loc-edit-form").addEventListener("submit", async (e) => {
    e.preventDefault();
    const fd = new FormData(e.target);
    const pid = fd.get("parent_location_id");
    const payload = Object.fromEntries(fd.entries());
    if (pid) payload.parent_location_id = Number(pid);
    else { delete payload.parent_location_id; payload.make_root = true; }
    try { await api.updateLocation(loc.id, payload); showToast("Location saved.", "success"); refresh(); }
    catch (err) { showToast(err.message, "error"); }
  });

  container.querySelector("#planet-form")?.addEventListener("submit", async (e) => {
    e.preventDefault();
    try {
      await api.savePlanetDetails(loc.id, Object.fromEntries(new FormData(e.target).entries()));
      showToast("Planet specifications saved.", "success");
    } catch (err) { showToast(err.message, "error"); }
  });

  container.querySelectorAll("[data-open-child]").forEach((el) => el.addEventListener("click", () => { wv.selectedLocationId = Number(el.dataset.openChild); onNavigate(); }));
  const childIds = loc.children.map((c) => c.id);
  container.querySelectorAll("[data-ch-up]").forEach((btn) => btn.addEventListener("click", async () => {
    const i = childIds.indexOf(Number(btn.dataset.chUp));
    if (i > 0) { const n = [...childIds]; [n[i - 1], n[i]] = [n[i], n[i - 1]]; await api.reorderLocations(n); refresh(); }
  }));
  container.querySelectorAll("[data-ch-down]").forEach((btn) => btn.addEventListener("click", async () => {
    const i = childIds.indexOf(Number(btn.dataset.chDown));
    if (i >= 0 && i < childIds.length - 1) { const n = [...childIds]; [n[i], n[i + 1]] = [n[i + 1], n[i]]; await api.reorderLocations(n); refresh(); }
  }));

  container.querySelector("#link-civ-form")?.addEventListener("submit", async (e) => {
    e.preventDefault();
    const cid = new FormData(e.target).get("civilization_id");
    try { await api.linkLocationCiv({ location_id: loc.id, civilization_id: Number(cid) }); refresh(); }
    catch (err) { showToast(err.message, "error"); }
  });
  container.querySelectorAll("[data-unlink-civ]").forEach((b) => b.addEventListener("click", async () => { await api.unlinkLocationCiv(Number(b.dataset.unlinkCiv)); refresh(); }));

  container.querySelector("#link-sp-form")?.addEventListener("submit", async (e) => {
    e.preventDefault();
    const sid = new FormData(e.target).get("species_id");
    try { await api.linkLocationSpecies({ location_id: loc.id, species_id: Number(sid) }); refresh(); }
    catch (err) { showToast(err.message, "error"); }
  });
  container.querySelectorAll("[data-unlink-sp]").forEach((b) => b.addEventListener("click", async () => { await api.unlinkLocationSpecies(Number(b.dataset.unlinkSp)); refresh(); }));

  container.querySelector("#link-char-form")?.addEventListener("submit", async (e) => {
    e.preventDefault();
    const fd = new FormData(e.target);
    try { await api.linkCharacterLocation({ character_id: Number(fd.get("character_id")), location_id: loc.id, relation_type: fd.get("relation_type") }); refresh(); }
    catch (err) { showToast(err.message, "error"); }
  });
  container.querySelectorAll("[data-unlink-char]").forEach((b) => b.addEventListener("click", async () => { await api.unlinkCharacterLocation(Number(b.dataset.unlinkChar)); refresh(); }));

  container.querySelector("#map-upload-form").addEventListener("submit", async (e) => {
    e.preventDefault();
    const fd = new FormData(e.target);
    const f = fd.get("file");
    if (!f) return;
    try {
      await api.uploadMapAsset(loc.id, fd.get("title"), fd.get("map_type"), "", f);
      showToast("Map uploaded.", "success");
      refresh();
    } catch (err) { showToast(err.message, "error"); }
  });
  container.querySelectorAll("[data-del-map]").forEach((b) => b.addEventListener("click", async () => { await api.deleteMapAsset(Number(b.dataset.delMap)); refresh(); }));
  container.querySelectorAll("[data-del-marker]").forEach((b) => b.addEventListener("click", async () => { await api.deleteMapMarker(Number(b.dataset.delMarker)); refresh(); }));

  // Interactive click-to-place markers
  container.querySelectorAll("[data-map-stage]").forEach((stage) => {
    stage.addEventListener("click", async (e) => {
      if (e.target.closest(".map-pin")) {
        const lid = e.target.closest(".map-pin").dataset.pinLoc;
        if (lid) { wv.selectedLocationId = Number(lid); onNavigate(); }
        return;
      }
      const rect = stage.getBoundingClientRect();
      const xPct = Math.max(0, Math.min(100, ((e.clientX - rect.left) / rect.width) * 100));
      const yPct = Math.max(0, Math.min(100, ((e.clientY - rect.top) / rect.height) * 100));
      const mapId = Number(stage.dataset.mapStage);
      const mr = openModal({
        title: "Add Map Marker",
        bodyHtml: `
          <form id="marker-form" class="form-grid">
            <div class="field"><label class="field__label">Marker Label *</label><input name="label" class="input" required placeholder="e.g., Northern Citadel" /></div>
            <div class="field"><label class="field__label">Link to Location (optional)</label><select name="linked_location_id" class="select"><option value="">— None —</option>${allLocs.map((l) => `<option value="${l.id}">${escapeHtml(l.name)}</option>`).join("")}</select></div>
          </form>
        `,
        footerHtml: `<button type="button" class="btn btn--ghost" data-modal-close>Cancel</button><button type="button" class="btn btn--primary" id="save-mk-btn">Place Marker</button>`,
      });
      mr.querySelector("#save-mk-btn").addEventListener("click", async () => {
        const fd = new FormData(mr.querySelector("#marker-form"));
        const label = String(fd.get("label") || "").trim();
        if (!label) return;
        const linked = fd.get("linked_location_id");
        try {
          await api.addMapMarker(mapId, { label, x_percent: xPct, y_percent: yPct, linked_location_id: linked ? Number(linked) : null });
          closeModal();
          refresh();
        } catch (err) { showToast(err.message, "error"); }
      });
    });
  });
}

/* ==================== CIVILIZATION & SPECIES DETAIL ==================== */

async function renderCivDetail(container, civId, onNavigate) {
  const wv = state.worldsView;
  renderLoading(container, "Opening civilization...");
  let civ;
  let allChars = { items: [] };
  try {
    [civ, allChars] = await Promise.all([api.getCivilization(civId), api.listCharacters({ limit: 200 })]);
  } catch (err) { wv.selectedCivId = null; renderErrorState(container, err.message, onNavigate); return; }

  const refresh = () => renderCivDetail(container, civId, onNavigate);
  container.innerHTML = `
    <div class="stack view-enter">
      <div class="section-bar">
        <button type="button" class="btn btn--ghost btn--sm" data-back>${icon("arrowLeft")} <span>All Civilizations</span></button>
        <button type="button" class="btn btn--danger btn--sm" id="del-civ-btn">${icon("trash")} <span>Delete</span></button>
      </div>
      <form id="civ-edit-form" class="panel panel__body--padded form-grid">
        <h2 class="panel__title" style="font-size:1.45rem;">${escapeHtml(civ.name)}</h2>
        <div class="form-row">
          <div class="field"><label class="field__label">Name</label><input name="name" class="input" value="${escapeHtml(civ.name)}" required /></div>
          <div class="field"><label class="field__label">Status</label><select name="status" class="select">${CIV_STATUSES.map((s) => `<option value="${s}" ${civ.status === s ? "selected" : ""}>${s}</option>`).join("")}</select></div>
        </div>
        <div class="form-row">
          <div class="field"><label class="field__label">Government Type</label><input name="government_type" class="input" value="${escapeHtml(civ.government_type)}" /></div>
          <div class="field"><label class="field__label">Technology Level</label><input name="technology_level" class="input" value="${escapeHtml(civ.technology_level)}" /></div>
        </div>
        <div class="field"><label class="field__label">Description</label><textarea name="description" class="textarea">${escapeHtml(civ.description)}</textarea></div>
        <div class="form-row">
          <div class="field"><label class="field__label">Culture &amp; Traditions</label><textarea name="culture" class="textarea">${escapeHtml(civ.culture)}</textarea></div>
          <div class="field"><label class="field__label">Language &amp; Beliefs</label><textarea name="religion_beliefs" class="textarea">${escapeHtml(civ.religion_beliefs)}</textarea></div>
        </div>
        <div class="form-row">
          <div class="field"><label class="field__label">Economy</label><textarea name="economy" class="textarea">${escapeHtml(civ.economy)}</textarea></div>
          <div class="field"><label class="field__label">Military Structure</label><textarea name="military_structure" class="textarea">${escapeHtml(civ.military_structure)}</textarea></div>
        </div>
        <div class="field"><label class="field__label">Historical Background</label><textarea name="historical_background" class="textarea">${escapeHtml(civ.historical_background)}</textarea></div>
        <div class="action-row"><button type="submit" class="btn btn--primary btn--sm">${icon("check")} <span>Save Civilization</span></button></div>
      </form>
      <section class="panel panel__body--padded stack" style="gap:10px;">
        <h3 class="panel__title">Notable Characters (${civ.characters.length})</h3>
        <div class="tag-row">${civ.characters.map((c) => `<span class="badge badge--novel">${escapeHtml(c.full_name)} <button type="button" data-un-cc="${c.link_id}" style="border:none;background:none;color:inherit;padding-left:4px;font-weight:700;">&times;</button></span>`).join("") || `<span class="field__hint">No characters linked.</span>`}</div>
        <form id="cc-form" class="toolbar">
          <select name="character_id" class="select" style="flex:1;">${allChars.items.map((c) => `<option value="${c.id}">${escapeHtml(c.full_name)}</option>`).join("")}</select>
          <input name="role_note" class="input" placeholder="Role (optional)" />
          <button type="submit" class="btn btn--secondary btn--sm" ${!allChars.items.length ? "disabled" : ""}>Link Character</button>
        </form>
      </section>
    </div>
  `;
  container.querySelector("[data-back]").addEventListener("click", () => { wv.selectedCivId = null; onNavigate(); });
  container.querySelector("#del-civ-btn").addEventListener("click", async () => {
    if (!await confirmDialog({ title: `Delete "${civ.name}"?`, message: "Delete this civilization record? Linked locations and characters remain safe.", danger: true })) return;
    await api.deleteCivilization(civ.id);
    wv.selectedCivId = null; onNavigate();
  });
  container.querySelector("#civ-edit-form").addEventListener("submit", async (e) => {
    e.preventDefault();
    try { await api.updateCivilization(civ.id, Object.fromEntries(new FormData(e.target).entries())); showToast("Civilization saved.", "success"); refresh(); }
    catch (err) { showToast(err.message, "error"); }
  });
  container.querySelector("#cc-form").addEventListener("submit", async (e) => {
    e.preventDefault();
    const fd = new FormData(e.target);
    try { await api.linkCharacterCiv({ character_id: Number(fd.get("character_id")), civilization_id: civ.id, role_note: fd.get("role_note") || "" }); refresh(); }
    catch (err) { showToast(err.message, "error"); }
  });
  container.querySelectorAll("[data-un-cc]").forEach((b) => b.addEventListener("click", async () => { await api.unlinkCharacterCiv(Number(b.dataset.unCc)); refresh(); }));
}

async function renderSpeciesDetail(container, speciesId, onNavigate) {
  const wv = state.worldsView;
  renderLoading(container, "Opening species...");
  let sp;
  let allChars = { items: [] };
  try {
    [sp, allChars] = await Promise.all([api.getSpecies(speciesId), api.listCharacters({ limit: 200 })]);
  } catch (err) { wv.selectedSpeciesId = null; renderErrorState(container, err.message, onNavigate); return; }

  const refresh = () => renderSpeciesDetail(container, speciesId, onNavigate);
  container.innerHTML = `
    <div class="stack view-enter">
      <div class="section-bar">
        <button type="button" class="btn btn--ghost btn--sm" data-back>${icon("arrowLeft")} <span>All Species</span></button>
        <button type="button" class="btn btn--danger btn--sm" id="del-sp-btn">${icon("trash")} <span>Delete</span></button>
      </div>
      <form id="sp-edit-form" class="panel panel__body--padded form-grid">
        <h2 class="panel__title" style="font-size:1.45rem;">${escapeHtml(sp.name)}</h2>
        <div class="form-row">
          <div class="field"><label class="field__label">Species Name</label><input name="name" class="input" value="${escapeHtml(sp.name)}" required /></div>
          <div class="field"><label class="field__label">Status</label><select name="status" class="select">${SPECIES_STATUSES.map((s) => `<option value="${s}" ${sp.status === s ? "selected" : ""}>${s}</option>`).join("")}</select></div>
        </div>
        <div class="form-row">
          <div class="field"><label class="field__label">Classification</label><input name="classification" class="input" value="${escapeHtml(sp.classification)}" /></div>
          <div class="field"><label class="field__label">Lifespan</label><input name="lifespan" class="input" value="${escapeHtml(sp.lifespan)}" /></div>
        </div>
        <div class="field"><label class="field__label">Description</label><textarea name="description" class="textarea">${escapeHtml(sp.description)}</textarea></div>
        <div class="form-row">
          <div class="field"><label class="field__label">Physical Characteristics</label><textarea name="physical_characteristics" class="textarea">${escapeHtml(sp.physical_characteristics)}</textarea></div>
          <div class="field"><label class="field__label">Abilities &amp; Weaknesses</label><textarea name="abilities" class="textarea">${escapeHtml(sp.abilities)}</textarea></div>
        </div>
        <div class="field"><label class="field__label">Culture &amp; Evolutionary History</label><textarea name="evolutionary_history" class="textarea">${escapeHtml(sp.evolutionary_history)}</textarea></div>
        <div class="action-row"><button type="submit" class="btn btn--primary btn--sm">${icon("check")} <span>Save Species</span></button></div>
      </form>
      <section class="panel panel__body--padded stack" style="gap:10px;">
        <h3 class="panel__title">Linked Characters (${sp.characters.length})</h3>
        <p class="field__hint">Explicit links only — linking never overwrites a character's existing species text field.</p>
        <div class="tag-row">${sp.characters.map((c) => `<span class="badge badge--novel">${escapeHtml(c.full_name)} <button type="button" data-un-cs="${c.link_id}" style="border:none;background:none;color:inherit;padding-left:4px;font-weight:700;">&times;</button></span>`).join("") || `<span class="field__hint">No characters linked.</span>`}</div>
        <form id="cs-form" class="toolbar">
          <select name="character_id" class="select" style="flex:1;">${allChars.items.map((c) => `<option value="${c.id}">${escapeHtml(c.full_name)}</option>`).join("")}</select>
          <button type="submit" class="btn btn--secondary btn--sm" ${!allChars.items.length ? "disabled" : ""}>Link Character</button>
        </form>
      </section>
    </div>
  `;
  container.querySelector("[data-back]").addEventListener("click", () => { wv.selectedSpeciesId = null; onNavigate(); });
  container.querySelector("#del-sp-btn").addEventListener("click", async () => {
    if (!await confirmDialog({ title: `Delete "${sp.name}"?`, message: "Delete this species record? Characters remain safe.", danger: true })) return;
    await api.deleteSpecies(sp.id);
    wv.selectedSpeciesId = null; onNavigate();
  });
  container.querySelector("#sp-edit-form").addEventListener("submit", async (e) => {
    e.preventDefault();
    try { await api.updateSpecies(sp.id, Object.fromEntries(new FormData(e.target).entries())); showToast("Species saved.", "success"); refresh(); }
    catch (err) { showToast(err.message, "error"); }
  });
  container.querySelector("#cs-form").addEventListener("submit", async (e) => {
    e.preventDefault();
    const cid = new FormData(e.target).get("character_id");
    try { await api.linkCharacterSpecies({ character_id: Number(cid), species_id: sp.id }); refresh(); }
    catch (err) { showToast(err.message, "error"); }
  });
  container.querySelectorAll("[data-un-cs]").forEach((b) => b.addEventListener("click", async () => { await api.unlinkCharacterSpecies(Number(b.dataset.unCs)); refresh(); }));
}
