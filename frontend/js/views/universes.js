/**
 * Storyverse V0.2 — My Universes, Projects, Unified Search, and Universe Detail
 * with 4 tabs: Overview, Series, Projects, and All Content (Hierarchy Tree).
 */

import { api } from "../api.js";
import { state } from "../state.js";
import {
  bindBreadcrumb,
  debounce,
  escapeHtml,
  formatDateTime,
  formatRelativeTime,
  icon,
  projectTypeBadgeClass,
  renderBreadcrumb,
  renderErrorState,
  renderLoading,
  statusBadgeClass,
} from "../ui.js";
import {
  PROJECT_STATUSES,
  PROJECT_TYPES,
  confirmDeleteProject,
  openProjectModal,
  openSafeDeleteSeriesModal,
  openSafeDeleteUniverseModal,
  openSeriesModal,
  openUniverseModal,
} from "./modals.js";
import { renderProjectDetail } from "./project_detail.js";
import { renderSeriesDetail } from "./series_detail.js";

function universeInitial(name) {
  const cleaned = (name || "U").trim();
  return cleaned ? cleaned[0].toUpperCase() : "U";
}

function renderProjectCard(project, { showUniverseLabel = true } = {}) {
  const tags = (project.tags || "")
    .split(",")
    .map((t) => t.trim())
    .filter(Boolean)
    .slice(0, 3);
  return `
    <article class="panel panel--interactive project-card" data-open-project="${project.id}" style="cursor:pointer;">
      <div class="project-card__top">
        <div>
          <div class="action-row" style="gap:6px;">
            ${project.is_series_book && project.book_number ? `<span class="badge badge--book">Book ${project.book_number}</span>` : ""}
            <span class="${projectTypeBadgeClass(project.project_type)}">${escapeHtml(project.project_type)}</span>
            <span class="${statusBadgeClass(project.status)}">${escapeHtml(project.status)}</span>
          </div>
          <h4 class="project-card__title">${escapeHtml(project.title)}</h4>
        </div>
        <div class="card-actions">
          <button type="button" class="icon-btn" data-edit-project="${project.id}" title="Edit" aria-label="Edit ${escapeHtml(project.title)}">${icon("edit")}</button>
          <button type="button" class="icon-btn icon-btn--danger" data-delete-project="${project.id}" title="Delete" aria-label="Delete ${escapeHtml(project.title)}">${icon("trash")}</button>
        </div>
      </div>
      <p class="project-card__desc">${
        project.description ? escapeHtml(project.description) : '<span style="color:var(--text-muted)">No description added yet.</span>'
      }</p>
      <div class="metric-chips">
        <span class="metric-chip">${project.part_count} part${project.part_count === 1 ? "" : "s"}</span>
        ${project.series_name ? `<span class="metric-chip">${icon("book").replace("<svg", '<svg width="12" height="12"')} ${escapeHtml(project.series_name)}</span>` : `<span class="metric-chip">Standalone</span>`}
        ${project.genre ? `<span class="metric-chip">${escapeHtml(project.genre)}</span>` : ""}
      </div>
      ${tags.length ? `<div class="tag-row">${tags.map((t) => `<span class="tag-pill">#${escapeHtml(t)}</span>`).join("")}</div>` : ""}
      <div class="project-card__footer">
        ${
          showUniverseLabel
            ? project.universe_name
              ? `<span class="project-card__universe">${icon("orbit").replace("<svg", '<svg width="13" height="13"')} ${escapeHtml(project.universe_name)}</span>`
              : `<span class="badge badge--warning">Unassigned</span>`
            : `<span>Created ${formatRelativeTime(project.created_at)}</span>`
        }
        <span title="${escapeHtml(formatDateTime(project.updated_at))}">Updated ${formatRelativeTime(project.updated_at)}</span>
      </div>
    </article>
  `;
}

function renderSeriesCard(series) {
  return `
    <article class="panel panel--interactive series-card" data-open-series="${series.id}">
      <div class="series-card__cover">
        ${
          series.cover_image_path
            ? `<img src="${escapeHtml(series.cover_image_path)}" alt="${escapeHtml(series.name)} cover" />`
            : `<div class="universe-card__sigil">${escapeHtml(universeInitial(series.name))}</div>`
        }
        <span class="series-card__order">Series #${series.series_order}</span>
        <span class="series-card__status ${statusBadgeClass(series.status)}">${escapeHtml(series.status)}</span>
      </div>
      <div class="universe-card__body">
        <h3 class="universe-card__title">${escapeHtml(series.name)}</h3>
        <p class="universe-card__desc">${series.description ? escapeHtml(series.description) : '<span style="color:var(--text-muted)">No description added yet.</span>'}</p>
        <div class="metric-chips">
          <span class="metric-chip">${series.book_count} book${series.book_count === 1 ? "" : "s"}</span>
          <span class="metric-chip">${series.part_count} part${series.part_count === 1 ? "" : "s"}</span>
        </div>
      </div>
      <div class="universe-card__footer">
        <span class="universe-card__updated">Updated ${formatRelativeTime(series.updated_at)}</span>
        <div class="card-actions">
          <button type="button" class="icon-btn" data-edit-series="${series.id}" title="Edit series">${icon("edit")}</button>
          <button type="button" class="icon-btn icon-btn--danger" data-delete-series="${series.id}" title="Delete series">${icon("trash")}</button>
        </div>
      </div>
    </article>
  `;
}

export async function renderUniversesView(container) {
  const uv = state.universesView;
  const rerun = () => {
    if (document.body.contains(container)) renderUniversesView(container);
  };

  if (uv.selectedProjectId) {
    await renderProjectDetail(container, uv.selectedProjectId, rerun);
    return;
  }
  if (uv.selectedSeriesId) {
    await renderSeriesDetail(container, uv.selectedSeriesId, rerun);
    return;
  }
  if (uv.selectedUniverseId) {
    await renderUniverseDetail(container, uv.selectedUniverseId, rerun);
    return;
  }

  renderLoading(container, "Loading your Storyverse archive...");

  let allUniverses = [];
  let allSeries = [];
  let filteredUniverses = [];
  let projects = [];
  let searchResult = null;

  try {
    [allUniverses, allSeries] = await Promise.all([
      api.listUniverses({ sort: "name_asc" }),
      api.listSeries({ sort: "name_asc" }),
    ]);

    if (uv.tab === "universes") {
      filteredUniverses = await api.listUniverses({
        search: uv.universeSearch,
        sort: uv.universeSort,
      });
    } else if (uv.tab === "projects") {
      const unassignedOnly = uv.projectUniverseFilter === "unassigned";
      const universeId = !unassignedOnly && uv.projectUniverseFilter ? Number(uv.projectUniverseFilter) : null;
      projects = await api.listProjects({
        universeId,
        unassignedOnly,
        standaloneOnly: uv.projectScopeFilter === "standalone",
        projectType: uv.projectTypeFilter,
        status: uv.projectStatusFilter,
        search: uv.projectSearch,
        sort: uv.projectSort,
      });
      if (uv.projectScopeFilter === "books") {
        projects = projects.filter((p) => p.is_series_book);
      }
    } else if (uv.tab === "search") {
      searchResult = await api.search(uv.globalSearch);
    }
  } catch (err) {
    renderErrorState(container, err.message, rerun);
    return;
  }

  const headerBar = `
    <div class="section-bar">
      <div class="segmented" role="tablist">
        <button type="button" class="segmented__btn ${uv.tab === "universes" ? "is-active" : ""}" data-tab="universes">
          Universes (${allUniverses.length})
        </button>
        <button type="button" class="segmented__btn ${uv.tab === "projects" ? "is-active" : ""}" data-tab="projects">
          All Projects
        </button>
        <button type="button" class="segmented__btn ${uv.tab === "search" ? "is-active" : ""}" data-tab="search">
          Search All
        </button>
      </div>
      <div class="action-row">
        <button type="button" class="btn btn--ghost btn--sm" data-action="new-series">${icon("book")} <span>New Series</span></button>
        <button type="button" class="btn btn--secondary btn--sm" data-action="new-project">${icon("plus")} <span>New Project</span></button>
        <button type="button" class="btn btn--primary btn--sm" data-action="new-universe">${icon("orbit")} <span>New Universe</span></button>
      </div>
    </div>
  `;

  if (uv.tab === "universes") {
    const cardsHtml = filteredUniverses.length
      ? `<div class="universe-grid">
          ${filteredUniverses
            .map(
              (uni) => `
            <article class="panel panel--interactive universe-card" data-open-universe="${uni.id}">
              <div class="universe-card__cover">
                ${
                  uni.cover_image_path
                    ? `<img src="${escapeHtml(uni.cover_image_path)}" alt="${escapeHtml(uni.name)} cover" />`
                    : `<div class="universe-card__sigil">${escapeHtml(universeInitial(uni.name))}</div>`
                }
                <span class="universe-card__count">${uni.series_count} series · ${uni.project_count} proj</span>
              </div>
              <div class="universe-card__body">
                <h3 class="universe-card__title">${escapeHtml(uni.name)}</h3>
                <p class="universe-card__desc">${uni.description ? escapeHtml(uni.description) : '<span style="color:var(--text-muted)">No description added yet.</span>'}</p>
                <div class="metric-chips">
                  <span class="metric-chip">${uni.series_count} series</span>
                  <span class="metric-chip">${uni.book_count} books</span>
                  <span class="metric-chip">${uni.standalone_count} standalone</span>
                  <span class="metric-chip">${uni.part_count} parts</span>
                </div>
              </div>
              <div class="universe-card__footer">
                <span class="universe-card__updated">Updated ${formatRelativeTime(uni.updated_at)}</span>
                <div class="card-actions">
                  <button type="button" class="icon-btn" data-edit-universe="${uni.id}" title="Edit universe">${icon("edit")}</button>
                  <button type="button" class="icon-btn icon-btn--danger" data-delete-universe="${uni.id}" title="Delete universe">${icon("trash")}</button>
                </div>
              </div>
            </article>
          `
            )
            .join("")}
        </div>`
      : `<div class="empty-state">
          <div class="empty-state__icon">${icon("orbit")}</div>
          <div class="empty-state__title">${uv.universeSearch ? "No matching universes" : "Your multiverse begins here"}</div>
          <p class="empty-state__desc">${uv.universeSearch ? "Try another search keyword." : "Create your first universe to organize series, books, standalone projects, and parts."}</p>
          <div class="empty-state__actions">
            ${uv.universeSearch ? `<button type="button" class="btn btn--ghost" data-clear-search>Clear Search</button>` : `<button type="button" class="btn btn--primary" data-action="new-universe">${icon("orbit")} <span>Create Your First Universe</span></button>`}
          </div>
        </div>`;

    container.innerHTML = `
      <div class="stack view-enter">
        ${headerBar}
        <div class="toolbar">
          <div class="search-box">
            <span class="search-box__icon">${icon("search")}</span>
            <input id="universe-search-input" class="input" type="search" placeholder="Search universes..." value="${escapeHtml(uv.universeSearch)}" />
          </div>
          <select id="universe-sort-select" class="select">
            <option value="updated_desc" ${uv.universeSort === "updated_desc" ? "selected" : ""}>Recently Updated</option>
            <option value="created_desc" ${uv.universeSort === "created_desc" ? "selected" : ""}>Newest Created</option>
            <option value="name_asc" ${uv.universeSort === "name_asc" ? "selected" : ""}>Name (A–Z)</option>
            <option value="name_desc" ${uv.universeSort === "name_desc" ? "selected" : ""}>Name (Z–A)</option>
            <option value="projects_desc" ${uv.universeSort === "projects_desc" ? "selected" : ""}>Most Content</option>
          </select>
        </div>
        ${cardsHtml}
      </div>
    `;

    const si = container.querySelector("#universe-search-input");
    si.addEventListener("input", debounce(() => { uv.universeSearch = si.value; rerun(); }, 260));
    if (uv.universeSearch) { si.focus(); si.setSelectionRange(si.value.length, si.value.length); }
    container.querySelector("#universe-sort-select").addEventListener("change", (e) => { uv.universeSort = e.target.value; rerun(); });
    container.querySelector("[data-clear-search]")?.addEventListener("click", () => { uv.universeSearch = ""; rerun(); });

    const uniMap = new Map(filteredUniverses.map((u) => [u.id, u]));
    container.querySelectorAll("[data-open-universe]").forEach((card) => {
      card.addEventListener("click", (e) => {
        if (e.target.closest("button")) return;
        uv.selectedUniverseId = Number(card.dataset.openUniverse);
        uv.universeDetailTab = "overview";
        rerun();
      });
    });
    container.querySelectorAll("[data-edit-universe]").forEach((btn) => {
      btn.addEventListener("click", (e) => {
        e.stopPropagation();
        openUniverseModal({ universe: uniMap.get(Number(btn.dataset.editUniverse)), onSaved: rerun });
      });
    });
    container.querySelectorAll("[data-delete-universe]").forEach((btn) => {
      btn.addEventListener("click", (e) => {
        e.stopPropagation();
        openSafeDeleteUniverseModal(uniMap.get(Number(btn.dataset.deleteUniverse)), rerun);
      });
    });
  } else if (uv.tab === "projects") {
    const cardsHtml = projects.length
      ? `<div class="project-grid">${projects.map((p) => renderProjectCard(p, { showUniverseLabel: true })).join("")}</div>`
      : `<div class="empty-state">
          <div class="empty-state__icon">${icon("feather")}</div>
          <div class="empty-state__title">No matching projects</div>
          <p class="empty-state__desc">Adjust your filters or create a new project/book.</p>
          <div class="empty-state__actions">
            <button type="button" class="btn btn--primary btn--sm" data-action="new-project">${icon("plus")} <span>New Project</span></button>
          </div>
        </div>`;

    container.innerHTML = `
      <div class="stack view-enter">
        ${headerBar}
        <div class="toolbar">
          <div class="search-box">
            <span class="search-box__icon">${icon("search")}</span>
            <input id="proj-search" class="input" type="search" placeholder="Search title, genre, tags, description..." value="${escapeHtml(uv.projectSearch)}" />
          </div>
          <select id="proj-uni" class="select">
            <option value="">All Universes</option>
            <option value="unassigned" ${uv.projectUniverseFilter === "unassigned" ? "selected" : ""}>Unassigned</option>
            ${allUniverses.map((u) => `<option value="${u.id}" ${String(uv.projectUniverseFilter) === String(u.id) ? "selected" : ""}>${escapeHtml(u.name)}</option>`).join("")}
          </select>
          <select id="proj-scope" class="select">
            <option value="">Books &amp; Standalone</option>
            <option value="books" ${uv.projectScopeFilter === "books" ? "selected" : ""}>Series Books Only</option>
            <option value="standalone" ${uv.projectScopeFilter === "standalone" ? "selected" : ""}>Standalone Only</option>
          </select>
          <select id="proj-type" class="select">
            <option value="">All Types</option>
            ${PROJECT_TYPES.map((t) => `<option value="${t}" ${uv.projectTypeFilter === t ? "selected" : ""}>${t}</option>`).join("")}
          </select>
          <select id="proj-status" class="select">
            <option value="">All Statuses</option>
            ${PROJECT_STATUSES.map((st) => `<option value="${st}" ${uv.projectStatusFilter === st ? "selected" : ""}>${st}</option>`).join("")}
          </select>
          <select id="proj-sort" class="select">
            <option value="updated_desc" ${uv.projectSort === "updated_desc" ? "selected" : ""}>Recently Updated</option>
            <option value="created_desc" ${uv.projectSort === "created_desc" ? "selected" : ""}>Newest Created</option>
            <option value="title_asc" ${uv.projectSort === "title_asc" ? "selected" : ""}>Title (A–Z)</option>
            <option value="title_desc" ${uv.projectSort === "title_desc" ? "selected" : ""}>Title (Z–A)</option>
          </select>
        </div>
        ${cardsHtml}
      </div>
    `;

    const ps = container.querySelector("#proj-search");
    ps.addEventListener("input", debounce(() => { uv.projectSearch = ps.value; rerun(); }, 260));
    if (uv.projectSearch) { ps.focus(); ps.setSelectionRange(ps.value.length, ps.value.length); }
    container.querySelector("#proj-uni").addEventListener("change", (e) => { uv.projectUniverseFilter = e.target.value; rerun(); });
    container.querySelector("#proj-scope").addEventListener("change", (e) => { uv.projectScopeFilter = e.target.value; rerun(); });
    container.querySelector("#proj-type").addEventListener("change", (e) => { uv.projectTypeFilter = e.target.value; rerun(); });
    container.querySelector("#proj-status").addEventListener("change", (e) => { uv.projectStatusFilter = e.target.value; rerun(); });
    container.querySelector("#proj-sort").addEventListener("change", (e) => { uv.projectSort = e.target.value; rerun(); });

    bindProjectCards(container, projects, rerun);
  } else {
    // Unified Cross-Hierarchy Search tab
    const gs = uv.globalSearch;
    const resultsHtml = searchResult?.items?.length
      ? `<div class="search-results-list">
          ${searchResult.items
            .map(
              (item) => `
            <article class="panel panel--interactive search-result-card"
              data-sr-type="${escapeHtml(item.entity_type)}"
              data-sr-uni="${item.universe_id ?? ""}"
              data-sr-series="${item.series_id ?? ""}"
              data-sr-project="${item.project_id ?? ""}"
              data-sr-id="${item.id}">
              <div style="min-width:0;flex:1;">
                <div class="action-row" style="gap:7px;margin-bottom:5px;">
                  <span class="${item.entity_type === "book" ? "badge badge--book" : item.entity_type === "series" ? "badge badge--series" : item.entity_type === "part" ? "badge badge--short" : "badge badge--novel"}">${escapeHtml(item.display_type)}</span>
                  ${item.number_label ? `<span class="metric-chip">${escapeHtml(item.number_label)}</span>` : ""}
                  ${item.status ? `<span class="${statusBadgeClass(item.status)}">${escapeHtml(item.status)}</span>` : ""}
                </div>
                <div style="font-weight:700;font-size:1.02rem;">${escapeHtml(item.title)}</div>
                ${item.description ? `<p class="ordered-row__desc" style="margin-top:4px;">${escapeHtml(item.description)}</p>` : ""}
                <div class="search-result-card__path">
                  ${item.universe_name ? `<span>Universe: <strong>${escapeHtml(item.universe_name)}</strong></span>` : ""}
                  ${item.series_name && item.entity_type !== "series" ? `<span>· Series: <strong>${escapeHtml(item.series_name)}</strong></span>` : ""}
                  ${item.project_title && item.entity_type === "part" ? `<span>· Book/Project: <strong>${escapeHtml(item.project_title)}</strong></span>` : ""}
                  <span>· Type: ${escapeHtml(item.display_type)}</span>
                </div>
              </div>
              <div style="font-size:0.78rem;color:var(--text-muted);flex-shrink:0;">
                ${formatRelativeTime(item.updated_at)}
              </div>
            </article>
          `
            )
            .join("")}
        </div>`
      : `<div class="empty-state">
          <div class="empty-state__icon">${icon("search")}</div>
          <div class="empty-state__title">No matching content found</div>
          <p class="empty-state__desc">Search across universes, series, books, standalone projects, and parts.</p>
        </div>`;

    container.innerHTML = `
      <div class="stack view-enter">
        ${headerBar}
        <div class="toolbar">
          <div class="search-box">
            <span class="search-box__icon">${icon("search")}</span>
            <input id="gs-q" class="input" type="search" placeholder="Search universes, series, books, projects, and parts..." value="${escapeHtml(gs.q)}" />
          </div>
          <select id="gs-kind" class="select">
            <option value="">All Levels</option>
            <option value="universe" ${gs.entityType === "universe" ? "selected" : ""}>Universes</option>
            <option value="series" ${gs.entityType === "series" ? "selected" : ""}>Series</option>
            <option value="book" ${gs.entityType === "book" ? "selected" : ""}>Books</option>
            <option value="project" ${gs.entityType === "project" ? "selected" : ""}>Standalone Projects</option>
            <option value="part" ${gs.entityType === "part" ? "selected" : ""}>Parts</option>
          </select>
          <select id="gs-uni" class="select">
            <option value="">All Universes</option>
            ${allUniverses.map((u) => `<option value="${u.id}" ${String(gs.universeId) === String(u.id) ? "selected" : ""}>${escapeHtml(u.name)}</option>`).join("")}
          </select>
          <select id="gs-series" class="select">
            <option value="">All Series</option>
            ${allSeries.map((s) => `<option value="${s.id}" ${String(gs.seriesId) === String(s.id) ? "selected" : ""}>${escapeHtml(s.name)}</option>`).join("")}
          </select>
          <select id="gs-status" class="select">
            <option value="">Any Status</option>
            ${PROJECT_STATUSES.map((st) => `<option value="${st}" ${gs.status === st ? "selected" : ""}>${st}</option>`).join("")}
            <option value="In Progress" ${gs.status === "In Progress" ? "selected" : ""}>In Progress</option>
          </select>
          <select id="gs-sort" class="select">
            <option value="updated_desc" ${gs.sort === "updated_desc" ? "selected" : ""}>Recently Updated</option>
            <option value="title_asc" ${gs.sort === "title_asc" ? "selected" : ""}>Alphabetical (A–Z)</option>
            <option value="title_desc" ${gs.sort === "title_desc" ? "selected" : ""}>Alphabetical (Z–A)</option>
          </select>
        </div>
        <div style="font-size:0.84rem;color:var(--text-muted);">
          Showing ${searchResult?.items?.length || 0} of ${searchResult?.total || 0} result(s)
        </div>
        ${resultsHtml}
      </div>
    `;

    const gq = container.querySelector("#gs-q");
    gq.addEventListener("input", debounce(() => { gs.q = gq.value; rerun(); }, 260));
    if (gs.q) { gq.focus(); gq.setSelectionRange(gq.value.length, gq.value.length); }
    container.querySelector("#gs-kind").addEventListener("change", (e) => { gs.entityType = e.target.value; rerun(); });
    container.querySelector("#gs-uni").addEventListener("change", (e) => { gs.universeId = e.target.value; rerun(); });
    container.querySelector("#gs-series").addEventListener("change", (e) => { gs.seriesId = e.target.value; rerun(); });
    container.querySelector("#gs-status").addEventListener("change", (e) => { gs.status = e.target.value; rerun(); });
    container.querySelector("#gs-sort").addEventListener("change", (e) => { gs.sort = e.target.value; rerun(); });

    container.querySelectorAll("[data-sr-type]").forEach((card) => {
      card.addEventListener("click", () => {
        const type = card.dataset.srType;
        if (type === "universe") {
          uv.selectedUniverseId = Number(card.dataset.srId);
        } else if (type === "series") {
          uv.selectedSeriesId = Number(card.dataset.srId);
        } else if (type === "book" || type === "project" || type === "part") {
          uv.selectedProjectId = Number(card.dataset.srProject || card.dataset.srId);
        }
        rerun();
      });
    });
  }

  // Header actions
  container.querySelectorAll("[data-tab]").forEach((btn) => {
    btn.addEventListener("click", () => { uv.tab = btn.dataset.tab; rerun(); });
  });
  container.querySelectorAll('[data-action="new-universe"]').forEach((btn) => {
    btn.addEventListener("click", () => openUniverseModal({ onSaved: rerun }));
  });
  container.querySelectorAll('[data-action="new-series"]').forEach((btn) => {
    btn.addEventListener("click", () => openSeriesModal({ onSaved: rerun }));
  });
  container.querySelectorAll('[data-action="new-project"]').forEach((btn) => {
    btn.addEventListener("click", () => openProjectModal({ onSaved: rerun }));
  });
}

function bindProjectCards(container, projects, onRefresh) {
  const byId = new Map(projects.map((p) => [p.id, p]));
  container.querySelectorAll("[data-open-project]").forEach((card) => {
    card.addEventListener("click", (e) => {
      if (e.target.closest("button")) return;
      state.universesView.selectedProjectId = Number(card.dataset.openProject);
      onRefresh();
    });
  });
  container.querySelectorAll("[data-edit-project]").forEach((btn) => {
    btn.addEventListener("click", (e) => {
      e.stopPropagation();
      const proj = byId.get(Number(btn.dataset.editProject));
      if (proj) openProjectModal({ project: proj, onSaved: onRefresh });
    });
  });
  container.querySelectorAll("[data-delete-project]").forEach((btn) => {
    btn.addEventListener("click", (e) => {
      e.stopPropagation();
      const proj = byId.get(Number(btn.dataset.deleteProject));
      if (proj) confirmDeleteProject(proj, onRefresh);
    });
  });
}

async function renderUniverseDetail(container, universeId, onNavigate) {
  const uv = state.universesView;
  const activeTab = uv.universeDetailTab || "overview";
  renderLoading(container, "Opening universe...");

  let universe;
  let seriesList = [];
  let projects = [];
  let treeData = null;

  try {
    universe = await api.getUniverse(universeId, { touch: true });
    if (activeTab === "overview") {
      [seriesList, projects] = await Promise.all([
        api.listSeries({ universeId, sort: "updated_desc", limit: 4 }),
        api.listProjects({ universeId, sort: "updated_desc", limit: 6 }),
      ]);
    } else if (activeTab === "series") {
      seriesList = await api.listSeries({ universeId, sort: "order_asc" });
    } else if (activeTab === "projects") {
      projects = await api.listProjects({
        universeId,
        standaloneOnly: uv.projectScopeFilter === "standalone",
        projectType: uv.projectTypeFilter,
        status: uv.projectStatusFilter,
        search: uv.projectSearch,
        sort: uv.projectSort,
      });
      if (uv.projectScopeFilter === "books") {
        projects = projects.filter((p) => p.is_series_book);
      }
    } else if (activeTab === "tree") {
      treeData = await api.getUniverseTree(universeId);
    }
  } catch (err) {
    uv.selectedUniverseId = null;
    renderErrorState(container, err.message, onNavigate);
    return;
  }

  const crumbs = [
    {
      label: "Storyverse",
      onClick: () => {
        uv.selectedUniverseId = null;
        uv.selectedSeriesId = null;
        uv.selectedProjectId = null;
        onNavigate();
      },
    },
    { label: universe.name },
  ];

  let tabBodyHtml = "";

  if (activeTab === "overview") {
    const recentItemsHtml = projects.length
      ? `<div class="activity-list">${projects
          .map(
            (p) => `
          <div class="activity-row" data-open-project="${p.id}">
            <div class="activity-row__main">
              <div class="activity-row__title">${escapeHtml(p.title)}</div>
              <div class="activity-row__meta">${p.series_name ? `In series <strong>${escapeHtml(p.series_name)}</strong>` : "Standalone project"} · ${p.part_count} part(s)</div>
            </div>
            <div class="activity-row__side">
              <span class="${statusBadgeClass(p.status)}">${escapeHtml(p.status)}</span>
              <span class="activity-row__meta">${formatRelativeTime(p.updated_at)}</span>
            </div>
          </div>
        `
          )
          .join("")}</div>`
      : `<div class="empty-state" style="padding:26px;"><div class="empty-state__title">No projects yet</div><p class="empty-state__desc">Add a series or standalone project to begin structuring ${escapeHtml(universe.name)}.</p></div>`;

    tabBodyHtml = `
      <section class="stat-grid">
        <article class="panel stat-card">
          <div class="stat-card__top"><span class="stat-card__label">Series</span><span class="stat-card__icon">${icon("book")}</span></div>
          <div class="stat-card__value">${universe.series_count}</div>
          <div class="stat-card__meta">Multi-book arcs</div>
        </article>
        <article class="panel stat-card">
          <div class="stat-card__top"><span class="stat-card__label">Series Books</span><span class="stat-card__icon">${icon("layers")}</span></div>
          <div class="stat-card__value">${universe.book_count}</div>
          <div class="stat-card__meta">Books linked to series</div>
        </article>
        <article class="panel stat-card">
          <div class="stat-card__top"><span class="stat-card__label">Standalone Projects</span><span class="stat-card__icon">${icon("feather")}</span></div>
          <div class="stat-card__value">${universe.standalone_count}</div>
          <div class="stat-card__meta">Novels, short stories, etc.</div>
        </article>
        <article class="panel stat-card">
          <div class="stat-card__top"><span class="stat-card__label">Total Parts</span><span class="stat-card__icon">${icon("fileText")}</span></div>
          <div class="stat-card__value">${universe.part_count}</div>
          <div class="stat-card__meta">Across all projects</div>
        </article>
      </section>

      <article class="panel">
        <div class="panel__header">
          <div>
            <h3 class="panel__title">Recently Updated Content</h3>
            <p class="panel__subtitle">Latest books and standalone projects inside ${escapeHtml(universe.name)}</p>
          </div>
          <button type="button" class="btn btn--ghost btn--sm" data-switch-tab="tree">${icon("tree")} <span>View Hierarchy Tree</span></button>
        </div>
        <div class="panel__body">${recentItemsHtml}</div>
      </article>
    `;
  } else if (activeTab === "series") {
    tabBodyHtml = seriesList.length
      ? `<div class="series-grid">${seriesList.map(renderSeriesCard).join("")}</div>`
      : `<div class="empty-state">
          <div class="empty-state__icon">${icon("book")}</div>
          <div class="empty-state__title">No series in ${escapeHtml(universe.name)} yet</div>
          <p class="empty-state__desc">Create a series to group and order multiple books inside this universe.</p>
          <div class="empty-state__actions">
            <button type="button" class="btn btn--primary btn--sm" data-action="new-series">${icon("plus")} <span>Create First Series</span></button>
          </div>
        </div>`;
  } else if (activeTab === "projects") {
    tabBodyHtml = `
      <div class="toolbar">
        <div class="search-box">
          <span class="search-box__icon">${icon("search")}</span>
          <input id="ud-proj-search" class="input" type="search" placeholder="Search projects in ${escapeHtml(universe.name)}..." value="${escapeHtml(uv.projectSearch)}" />
        </div>
        <select id="ud-proj-scope" class="select">
          <option value="">All Projects</option>
          <option value="books" ${uv.projectScopeFilter === "books" ? "selected" : ""}>Series Books</option>
          <option value="standalone" ${uv.projectScopeFilter === "standalone" ? "selected" : ""}>Standalone Only</option>
        </select>
        <select id="ud-proj-type" class="select">
          <option value="">All Types</option>
          ${PROJECT_TYPES.map((t) => `<option value="${t}" ${uv.projectTypeFilter === t ? "selected" : ""}>${t}</option>`).join("")}
        </select>
        <select id="ud-proj-status" class="select">
          <option value="">All Statuses</option>
          ${PROJECT_STATUSES.map((st) => `<option value="${st}" ${uv.projectStatusFilter === st ? "selected" : ""}>${st}</option>`).join("")}
        </select>
        <select id="ud-proj-sort" class="select">
          <option value="updated_desc" ${uv.projectSort === "updated_desc" ? "selected" : ""}>Recently Updated</option>
          <option value="title_asc" ${uv.projectSort === "title_asc" ? "selected" : ""}>Title (A–Z)</option>
          <option value="title_desc" ${uv.projectSort === "title_desc" ? "selected" : ""}>Title (Z–A)</option>
        </select>
      </div>
      ${
        projects.length
          ? `<div class="project-grid">${projects.map((p) => renderProjectCard(p, { showUniverseLabel: false })).join("")}</div>`
          : `<div class="empty-state"><div class="empty-state__icon">${icon("feather")}</div><div class="empty-state__title">No matching projects</div><p class="empty-state__desc">Create a standalone novel, short story, or worldbuilding document.</p></div>`
      }
    `;
  } else if (activeTab === "tree" && treeData) {
    const renderProjectTreeNode = (proj, isBook = false) => {
      const hasParts = proj.parts && proj.parts.length > 0;
      const childrenHtml = hasParts
        ? proj.parts
            .map(
              (pt) => `
            <div class="tree-node">
              <div class="tree-node__row">
                <span class="tree-toggle tree-toggle--spacer">${icon("chevronRight")}</span>
                <div class="tree-node__label" data-tree-open-project="${proj.id}">
                  <span class="badge badge--short">Part ${pt.part_number}</span>
                  <span class="tree-node__title">${escapeHtml(pt.title)}</span>
                  <span class="${statusBadgeClass(pt.status)}">${escapeHtml(pt.status)}</span>
                </div>
              </div>
            </div>
          `
            )
            .join("")
        : "";
      return `
        <div class="tree-node">
          <div class="tree-node__row">
            ${
              hasParts
                ? `<button type="button" class="tree-toggle" aria-expanded="true" data-tree-toggle>${icon("chevronRight")}</button>`
                : `<span class="tree-toggle tree-toggle--spacer">${icon("chevronRight")}</span>`
            }
            <div class="tree-node__label" data-tree-open-project="${proj.id}">
              <span class="${isBook ? "badge badge--book" : projectTypeBadgeClass(proj.project_type)}">${isBook && proj.book_number ? `Book ${proj.book_number}` : escapeHtml(proj.project_type)}</span>
              <span class="tree-node__title">${escapeHtml(proj.title)}</span>
              <span class="${statusBadgeClass(proj.status)}">${escapeHtml(proj.status)}</span>
              <span style="font-size:0.76rem;color:var(--text-muted)">(${proj.part_count} part${proj.part_count === 1 ? "" : "s"})</span>
            </div>
          </div>
          ${hasParts ? `<div class="tree-node__children">${childrenHtml}</div>` : ""}
        </div>
      `;
    };

    const seriesTreeHtml = treeData.series
      .map((s) => {
        const hasBooks = s.books.length > 0;
        return `
          <div class="tree-node">
            <div class="tree-node__row">
              ${
                hasBooks
                  ? `<button type="button" class="tree-toggle" aria-expanded="true" data-tree-toggle>${icon("chevronRight")}</button>`
                  : `<span class="tree-toggle tree-toggle--spacer">${icon("chevronRight")}</span>`
              }
              <div class="tree-node__label" data-tree-open-series="${s.id}">
                <span class="badge badge--series">Series #${s.series_order}</span>
                <span class="tree-node__title">${escapeHtml(s.name)}</span>
                <span class="${statusBadgeClass(s.status)}">${escapeHtml(s.status)}</span>
                <span style="font-size:0.76rem;color:var(--text-muted)">(${s.book_count} book${s.book_count === 1 ? "" : "s"})</span>
              </div>
            </div>
            ${
              hasBooks
                ? `<div class="tree-node__children">${s.books.map((b) => renderProjectTreeNode(b, true)).join("")}</div>`
                : ""
            }
          </div>
        `;
      })
      .join("");

    const standaloneTreeHtml = treeData.standalone_projects
      .map((p) => renderProjectTreeNode(p, false))
      .join("");

    const emptyTree = !treeData.series.length && !treeData.standalone_projects.length;
    tabBodyHtml = emptyTree
      ? `<div class="empty-state"><div class="empty-state__icon">${icon("tree")}</div><div class="empty-state__title">No content in this universe yet</div><p class="empty-state__desc">Add a series or standalone project to visualize the full collapsible hierarchy.</p></div>`
      : `
        <div class="section-bar">
          <p class="panel__subtitle">Collapsible hierarchy tree for <strong>${escapeHtml(universe.name)}</strong>. Click any item to open it.</p>
          <div class="action-row">
            <button type="button" class="btn btn--ghost btn--sm" data-tree-expand-all>Expand All</button>
            <button type="button" class="btn btn--ghost btn--sm" data-tree-collapse-all>Collapse All</button>
          </div>
        </div>
        <div class="tree-root">
          ${treeData.series.length ? `<div class="tree-section-label">Series (${treeData.series.length})</div>${seriesTreeHtml}` : ""}
          ${treeData.standalone_projects.length ? `<div class="tree-section-label">Standalone Projects (${treeData.standalone_projects.length})</div>${standaloneTreeHtml}` : ""}
        </div>
      `;
  }

  container.innerHTML = `
    <div class="stack view-enter">
      ${renderBreadcrumb(crumbs)}

      <div class="section-bar">
        <button type="button" class="btn btn--ghost btn--sm" data-action="back">${icon("arrowLeft")} <span>All Universes</span></button>
        <div class="action-row">
          <button type="button" class="btn btn--ghost btn--sm" data-action="edit-universe">${icon("edit")} <span>Edit Universe</span></button>
          <button type="button" class="btn btn--danger btn--sm" data-action="delete-universe">${icon("trash")} <span>Delete</span></button>
          <button type="button" class="btn btn--secondary btn--sm" data-action="new-series">${icon("book")} <span>New Series</span></button>
          <button type="button" class="btn btn--primary btn--sm" data-action="new-project">${icon("plus")} <span>New Project</span></button>
        </div>
      </div>

      <section class="universe-hero">
        <div class="universe-hero__media">
          ${
            universe.cover_image_path
              ? `<img src="${escapeHtml(universe.cover_image_path)}" alt="${escapeHtml(universe.name)} cover" />`
              : `<div class="universe-card__sigil" style="width:74px;height:74px;font-size:2rem;">${escapeHtml(universeInitial(universe.name))}</div>`
          }
        </div>
        <div class="universe-hero__info">
          <div>
            <h2 class="universe-hero__title">${escapeHtml(universe.name)}</h2>
            <p class="universe-hero__desc">${universe.description ? escapeHtml(universe.description) : "No description added yet."}</p>
          </div>
          <div class="universe-hero__meta">
            <div class="metric-chips">
              <span class="metric-chip">${universe.series_count} series</span>
              <span class="metric-chip">${universe.book_count} books</span>
              <span class="metric-chip">${universe.standalone_count} standalone</span>
              <span class="metric-chip">${universe.part_count} parts</span>
            </div>
            <span style="font-size:0.8rem;color:var(--text-muted)">Created ${formatDateTime(universe.created_at)}</span>
          </div>
        </div>
      </section>

      <div class="segmented" role="tablist">
        <button type="button" class="segmented__btn ${activeTab === "overview" ? "is-active" : ""}" data-ud-tab="overview">Overview</button>
        <button type="button" class="segmented__btn ${activeTab === "series" ? "is-active" : ""}" data-ud-tab="series">Series (${universe.series_count})</button>
        <button type="button" class="segmented__btn ${activeTab === "projects" ? "is-active" : ""}" data-ud-tab="projects">Projects (${universe.project_count})</button>
        <button type="button" class="segmented__btn ${activeTab === "tree" ? "is-active" : ""}" data-ud-tab="tree">All Content</button>
      </div>

      ${tabBodyHtml}
    </div>
  `;

  bindBreadcrumb(container, crumbs);

  container.querySelector('[data-action="back"]').addEventListener("click", () => {
    uv.selectedUniverseId = null;
    uv.projectSearch = "";
    onNavigate();
  });
  container.querySelector('[data-action="edit-universe"]').addEventListener("click", () => {
    openUniverseModal({ universe, onSaved: onNavigate });
  });
  container.querySelector('[data-action="delete-universe"]').addEventListener("click", () => {
    openSafeDeleteUniverseModal(universe, () => { uv.selectedUniverseId = null; onNavigate(); });
  });
  container.querySelectorAll('[data-action="new-series"]').forEach((btn) => {
    btn.addEventListener("click", () => openSeriesModal({ defaultUniverseId: universe.id, onSaved: onNavigate }));
  });
  container.querySelectorAll('[data-action="new-project"]').forEach((btn) => {
    btn.addEventListener("click", () => openProjectModal({ defaultUniverseId: universe.id, onSaved: onNavigate }));
  });
  container.querySelectorAll("[data-ud-tab], [data-switch-tab]").forEach((btn) => {
    btn.addEventListener("click", () => {
      uv.universeDetailTab = btn.dataset.udTab || btn.dataset.switchTab;
      onNavigate();
    });
  });

  if (activeTab === "overview") {
    container.querySelectorAll("[data-open-project]").forEach((row) => {
      row.addEventListener("click", () => { uv.selectedProjectId = Number(row.dataset.openProject); onNavigate(); });
    });
  } else if (activeTab === "series") {
    const serMap = new Map(seriesList.map((s) => [s.id, s]));
    container.querySelectorAll("[data-open-series]").forEach((card) => {
      card.addEventListener("click", (e) => {
        if (e.target.closest("button")) return;
        uv.selectedSeriesId = Number(card.dataset.openSeries);
        onNavigate();
      });
    });
    container.querySelectorAll("[data-edit-series]").forEach((btn) => {
      btn.addEventListener("click", (e) => {
        e.stopPropagation();
        openSeriesModal({ series: serMap.get(Number(btn.dataset.editSeries)), onSaved: onNavigate });
      });
    });
    container.querySelectorAll("[data-delete-series]").forEach((btn) => {
      btn.addEventListener("click", (e) => {
        e.stopPropagation();
        openSafeDeleteSeriesModal(serMap.get(Number(btn.dataset.deleteSeries)), onNavigate);
      });
    });
  } else if (activeTab === "projects") {
    const ps = container.querySelector("#ud-proj-search");
    ps.addEventListener("input", debounce(() => { uv.projectSearch = ps.value; onNavigate(); }, 260));
    if (uv.projectSearch) { ps.focus(); ps.setSelectionRange(ps.value.length, ps.value.length); }
    container.querySelector("#ud-proj-scope").addEventListener("change", (e) => { uv.projectScopeFilter = e.target.value; onNavigate(); });
    container.querySelector("#ud-proj-type").addEventListener("change", (e) => { uv.projectTypeFilter = e.target.value; onNavigate(); });
    container.querySelector("#ud-proj-status").addEventListener("change", (e) => { uv.projectStatusFilter = e.target.value; onNavigate(); });
    container.querySelector("#ud-proj-sort").addEventListener("change", (e) => { uv.projectSort = e.target.value; onNavigate(); });
    bindProjectCards(container, projects, onNavigate);
  } else if (activeTab === "tree") {
    container.querySelectorAll("[data-tree-toggle]").forEach((btn) => {
      btn.addEventListener("click", (e) => {
        e.stopPropagation();
        const expanded = btn.getAttribute("aria-expanded") === "true";
        btn.setAttribute("aria-expanded", String(!expanded));
        const children = btn.closest(".tree-node")?.querySelector(":scope > .tree-node__children");
        if (children) children.hidden = expanded;
      });
    });
    container.querySelector("[data-tree-expand-all]")?.addEventListener("click", () => {
      container.querySelectorAll("[data-tree-toggle]").forEach((b) => b.setAttribute("aria-expanded", "true"));
      container.querySelectorAll(".tree-node__children").forEach((c) => { c.hidden = false; });
    });
    container.querySelector("[data-tree-collapse-all]")?.addEventListener("click", () => {
      container.querySelectorAll("[data-tree-toggle]").forEach((b) => b.setAttribute("aria-expanded", "false"));
      container.querySelectorAll(".tree-node__children").forEach((c) => { c.hidden = true; });
    });
    container.querySelectorAll("[data-tree-open-series]").forEach((el) => {
      el.addEventListener("click", () => { uv.selectedSeriesId = Number(el.dataset.treeOpenSeries); onNavigate(); });
    });
    container.querySelectorAll("[data-tree-open-project]").forEach((el) => {
      el.addEventListener("click", () => { uv.selectedProjectId = Number(el.dataset.treeOpenProject); onNavigate(); });
    });
  }
}
