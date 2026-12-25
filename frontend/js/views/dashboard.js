/**
 * Dashboard view (V0.3): Live counts including Character Studio metrics,
 * category/status breakdowns, recently created/updated characters, and quick actions.
 */

import { api } from "../api.js";
import { navigate } from "../router.js";
import {
  escapeHtml,
  formatRelativeTime,
  icon,
  renderErrorState,
  renderLoading,
  statusBadgeClass,
} from "../ui.js";
import { openCreateCharacterModal } from "./character_modal.js";
import { openCreateLoreModal } from "./lore.js";
import { openProjectModal, openSeriesModal, openUniverseModal } from "./modals.js";

function renderActivityRows(items) {
  if (!items.length) return "";
  return `
    <div class="activity-list">
      ${items
        .map(
          (item) => `
        <div class="activity-row"
          data-act-type="${escapeHtml(item.entity_type)}"
          data-act-uni="${item.universe_id ?? ""}"
          data-act-series="${item.series_id ?? ""}"
          data-act-project="${item.project_id ?? ""}"
          data-act-id="${item.id}">
          <div class="activity-row__main">
            <div class="activity-row__title">${escapeHtml(item.title)}</div>
            <div class="activity-row__meta">${escapeHtml(item.subtitle)}</div>
          </div>
          <div class="activity-row__side">
            <div class="action-row" style="gap:6px;">
              <span class="${item.entity_type === "book" ? "badge badge--book" : item.entity_type === "series" ? "badge badge--series" : item.entity_type === "part" ? "badge badge--short" : "badge badge--novel"}">${escapeHtml(item.display_type)}</span>
              ${item.status ? `<span class="${statusBadgeClass(item.status)}">${escapeHtml(item.status)}</span>` : ""}
            </div>
            <span class="activity-row__meta">${formatRelativeTime(item.timestamp)}</span>
          </div>
        </div>
      `
        )
        .join("")}
    </div>
  `;
}

export async function renderDashboardView(container) {
  renderLoading(container, "Loading your universe overview...");

  let data;
  try {
    data = await api.getDashboard();
  } catch (err) {
    renderErrorState(container, err.message, () => renderDashboardView(container));
    return;
  }

  const {
    stats,
    recent_activity: recentActivity = [],
    recently_accessed: recentlyAccessed = [],
    recent_characters_created: recentCharsCreated = [],
    recent_characters_updated: recentCharsUpdated = [],
  } = data;

  const storageDisplay = stats.storage?.measured ? stats.storage.total_formatted : "—";
  const catPills = Object.entries(stats.characters_by_category || {})
    .map(([k, v]) => `<span class="badge badge--novel">${escapeHtml(k)}: ${v}</span>`)
    .join("");
  const statusPills = Object.entries(stats.characters_by_status || {})
    .map(([k, v]) => `<span class="badge badge--series">${escapeHtml(k)}: ${v}</span>`)
    .join("");

  const activityHtml = recentActivity.length
    ? renderActivityRows(recentActivity)
    : `<div class="empty-state" style="padding:26px;">
        <div class="empty-state__title" style="font-size:0.96rem;">No activity yet</div>
        <p class="empty-state__desc">Create a universe, series, project, or character to see real updates here.</p>
      </div>`;

  const accessedHtml = recentlyAccessed.length
    ? renderActivityRows(recentlyAccessed)
    : `<div class="empty-state" style="padding:26px;">
        <div class="empty-state__title" style="font-size:0.95rem;">Nothing opened yet</div>
        <p class="empty-state__desc">Open any universe, series, or project to jump back in quickly.</p>
      </div>`;

  const charListHtml = (list, label) =>
    list.length
      ? `<div class="activity-list">${list
          .map(
            (c) => `
          <div class="activity-row" data-open-char="${c.id}">
            <div class="activity-row__main">
              <div class="activity-row__title">${escapeHtml(c.full_name)}</div>
              <div class="activity-row__meta">${escapeHtml(c.universe_name || "Unassigned")} · ${escapeHtml(c.category)}</div>
            </div>
            <div class="activity-row__side">
              <span class="badge badge--series">${escapeHtml(c.status)}</span>
              <span class="activity-row__meta">${label} ${formatRelativeTime(label === "Created" ? c.created_at : c.updated_at)}</span>
            </div>
          </div>
        `
          )
          .join("")}</div>`
      : `<p class="field__hint">No characters recorded yet.</p>`;

  container.innerHTML = `
    <div class="stack view-enter">
      <!-- Cosmic Welcome Hero -->
      <section class="hero-card">
        <div>
          <div class="hero-card__eyebrow">
            ${icon("sparkles")}
            <span>Storyverse &middot; V1.0 Master AI Integration Ready</span>
          </div>
          <h2 class="hero-card__title">Architect Worlds &amp; Living Characters</h2>
          <p class="hero-card__desc">
            Manage interconnected universes, multi-book series, parts, and rich reusable character dossiers — completely local and offline-ready.
          </p>
          <div class="hero-card__actions">
            <button type="button" class="btn btn--primary" data-action="create-character">${icon("users")} <span>Create Character</span></button>
            <button type="button" class="btn btn--secondary" data-action="create-universe">${icon("orbit")} <span>Create Universe</span></button>
            <button type="button" class="btn btn--secondary" data-action="create-series">${icon("book")} <span>Create Series</span></button>
            <button type="button" class="btn btn--ghost" data-action="create-project">${icon("plus")} <span>Create Project</span></button>
          </div>
        </div>
        <div class="hero-orbit" aria-hidden="true">
          <div class="hero-orbit__ring hero-orbit__ring--2"><span class="hero-orbit__planet hero-orbit__planet--violet"></span></div>
          <div class="hero-orbit__ring hero-orbit__ring--1"><span class="hero-orbit__planet"></span></div>
          <div class="hero-orbit__core"></div>
        </div>
      </section>

      <!-- Live Statistics -->
      <section class="stat-grid stat-grid--5" aria-label="Workspace statistics">
        <article class="panel stat-card">
          <div class="stat-card__top"><span class="stat-card__label">Universes</span><span class="stat-card__icon">${icon("orbit")}</span></div>
          <div class="stat-card__value">${stats.total_universes}</div>
          <div class="stat-card__meta">Local fictional settings</div>
        </article>
        <article class="panel stat-card">
          <div class="stat-card__top"><span class="stat-card__label">Characters</span><span class="stat-card__icon">${icon("users")}</span></div>
          <div class="stat-card__value">${stats.total_characters ?? 0}</div>
          <div class="stat-card__meta">Reusable profiles</div>
        </article>
        <article class="panel stat-card">
          <div class="stat-card__top"><span class="stat-card__label">Series</span><span class="stat-card__icon">${icon("book")}</span></div>
          <div class="stat-card__value">${stats.total_series}</div>
          <div class="stat-card__meta">Multi-book arcs</div>
        </article>
        <article class="panel stat-card">
          <div class="stat-card__top"><span class="stat-card__label">Books &amp; Projects</span><span class="stat-card__icon">${icon("feather")}</span></div>
          <div class="stat-card__value">${stats.total_projects}</div>
          <div class="stat-card__meta">${stats.total_parts} total parts</div>
        </article>
        <article class="panel stat-card">
          <div class="stat-card__top"><span class="stat-card__label">Storage Used</span><span class="stat-card__icon">${icon("database")}</span></div>
          <div class="stat-card__value">${escapeHtml(storageDisplay)}</div>
          <div class="stat-card__meta">DB ${escapeHtml(stats.storage.database_formatted)}</div>
        </article>
      </section>

      <!-- Character Studio Overview -->
      <section class="panel panel__body--padded">
        <div class="section-bar" style="margin-bottom:14px;">
          <div>
            <h3 class="panel__title">Character Studio Breakdown</h3>
            <p class="panel__subtitle">Real counts by category and current status</p>
          </div>
          <button type="button" class="btn btn--ghost btn--sm" data-action="open-characters">${icon("users")} <span>Open Character Studio</span></button>
        </div>
        ${
          stats.total_characters
            ? `<div class="dashboard-grid">
                <div>
                  <div class="field__label" style="margin-bottom:8px;">By Category</div>
                  <div class="distribution-list" style="margin-bottom:16px;">${catPills}</div>
                  <div class="field__label" style="margin-bottom:8px;">Recently Created Characters</div>
                  ${charListHtml(recentCharsCreated, "Created")}
                </div>
                <div>
                  <div class="field__label" style="margin-bottom:8px;">By Status</div>
                  <div class="distribution-list" style="margin-bottom:16px;">${statusPills}</div>
                  <div class="field__label" style="margin-bottom:8px;">Recently Updated Characters</div>
                  ${charListHtml(recentCharsUpdated, "Updated")}
                </div>
              </div>`
            : `<div class="empty-state" style="padding:24px;">
                <div class="empty-state__title" style="font-size:0.95rem;">No characters created yet</div>
                <p class="empty-state__desc">Start your Character Studio with a single name — no fabricated sample characters are pre-loaded.</p>
                <button type="button" class="btn btn--primary btn--sm" data-action="create-character">${icon("users")} <span>Create First Character</span></button>
              </div>`
        }
      </section>

      <!-- World Builder Snapshot -->
      <section class="panel panel__body--padded">
        <div class="section-bar" style="margin-bottom:14px;">
          <div>
            <h3 class="panel__title">World Builder Snapshot</h3>
            <p class="panel__subtitle">Real counts for locations, planets, dimensions, civilizations, and species</p>
          </div>
          <div class="action-row">
            <button type="button" class="btn btn--ghost btn--sm" data-nav-world="locations">${icon("globe")} <span>World Explorer</span></button>
            <button type="button" class="btn btn--ghost btn--sm" data-nav-world="civilizations">${icon("shield")} <span>Civilizations</span></button>
            <button type="button" class="btn btn--ghost btn--sm" data-nav-world="species">${icon("users")} <span>Species</span></button>
          </div>
        </div>
        <div class="metric-chips" style="gap:10px;margin-bottom:14px;">
          <span class="badge loc-type-pill">Locations: ${stats.total_locations ?? 0}</span>
          <span class="badge loc-type-pill">Planets: ${stats.total_planets ?? 0}</span>
          <span class="badge loc-type-pill">Dimensions: ${stats.total_dimensions ?? 0}</span>
          <span class="badge badge--series">Civilizations: ${stats.total_civilizations ?? 0}</span>
          <span class="badge badge--novel">Species: ${stats.total_species ?? 0}</span>
        </div>
        ${
          (data.recent_locations || []).length
            ? `<div class="activity-list">${data.recent_locations
                .map(
                  (loc) => `
                <div class="activity-row" data-open-loc="${loc.id}">
                  <div class="activity-row__main">
                    <div class="activity-row__title">${escapeHtml(loc.name)}</div>
                    <div class="activity-row__meta">${escapeHtml(loc.universe_name || "Unassigned")}</div>
                  </div>
                  <div class="activity-row__side">
                    <span class="badge loc-type-pill">${escapeHtml(loc.location_type)}</span>
                    <span class="activity-row__meta">${formatRelativeTime(loc.updated_at)}</span>
                  </div>
                </div>
              `
                )
                .join("")}</div>`
            : `<p class="field__hint">No world locations created yet.</p>`
        }
      </section>

      <!-- Lore Database & Canon Snapshot -->
      <section class="panel panel__body--padded">
        <div class="section-bar" style="margin-bottom:14px;">
          <div>
            <h3 class="panel__title">Lore Database &amp; Canon Status</h3>
            <p class="panel__subtitle">Real counts for lore categories and confirmed vs provisional canon</p>
          </div>
          <div class="action-row">
            <button type="button" class="btn btn--secondary btn--sm" data-action="create-lore">${icon("plus")} <span>Create Lore</span></button>
            <button type="button" class="btn btn--ghost btn--sm" data-action="open-lore">${icon("book")} <span>Open Archive</span></button>
          </div>
        </div>
        <div class="metric-chips" style="gap:10px;margin-bottom:14px;">
          <span class="badge badge--series">Total Lore: ${stats.total_lore ?? 0}</span>
          <span class="badge badge--novel">Power Systems: ${stats.power_systems ?? 0}</span>
          <span class="badge badge--novel">Technologies: ${stats.technologies ?? 0}</span>
          <span class="badge badge--novel">Artifacts: ${stats.artifacts ?? 0}</span>
          <span class="badge badge--novel">Factions: ${stats.factions ?? 0}</span>
          <span class="badge badge--novel">Universal Laws: ${stats.universal_laws ?? 0}</span>
          <span class="badge canon-confirmed-canon">Confirmed Canon: ${stats.confirmed_canon ?? 0}</span>
          <span class="badge canon-provisional-canon">Provisional: ${stats.provisional_canon ?? 0}</span>
        </div>
        ${
          (data.recent_lore || []).length
            ? `<div class="activity-list">${data.recent_lore
                .map(
                  (le) => `
                <div class="activity-row" data-open-lore="${le.id}">
                  <div class="activity-row__main">
                    <div class="activity-row__title">${escapeHtml(le.name)}</div>
                    <div class="activity-row__meta">${escapeHtml(le.universe_name || "Unassigned")} · ${escapeHtml(le.category)}</div>
                  </div>
                  <div class="activity-row__side">
                    <span class="badge badge--series">${escapeHtml(le.canon_status)}</span>
                    <span class="activity-row__meta">${formatRelativeTime(le.updated_at)}</span>
                  </div>
                </div>
              `
                )
                .join("")}</div>`
            : `<p class="field__hint">No lore entries recorded yet.</p>`
        }
      </section>

      <!-- Relationships & Bloodlines Snapshot -->
      <section class="panel panel__body--padded">
        <div class="section-bar" style="margin-bottom:14px;">
          <div>
            <h3 class="panel__title">Relationships &amp; Bloodlines</h3>
            <p class="panel__subtitle">Real counts for connections, family trees, bloodlines, and lineage statuses</p>
          </div>
          <div class="action-row">
            <button type="button" class="btn btn--secondary btn--sm" data-nav-rel="family-tree">${icon("tree")} <span>Family Tree Builder</span></button>
            <button type="button" class="btn btn--ghost btn--sm" data-nav-rel="bloodlines">${icon("network")} <span>Bloodline Explorer</span></button>
          </div>
        </div>
        <div class="metric-chips" style="gap:10px;margin-bottom:14px;">
          <span class="badge badge--series">Relationships: ${stats.total_relationships ?? 0}</span>
          <span class="badge badge--novel">Family Links: ${stats.total_family_connections ?? 0}</span>
          <span class="badge badge--novel">Bloodlines: ${stats.total_bloodlines ?? 0}</span>
          <span class="badge badge--novel">Branches: ${stats.total_bloodline_branches ?? 0}</span>
          <span class="badge bl-status-active">Active: ${stats.active_bloodlines ?? 0}</span>
          <span class="badge bl-status-extinct">Extinct: ${stats.extinct_bloodlines ?? 0}</span>
          <span class="badge bl-status-resurrected">Resurrected: ${stats.resurrected_bloodlines ?? 0}</span>
        </div>
        ${
          (data.recent_lineages || []).length
            ? `<div class="activity-list">${data.recent_lineages
                .map(
                  (bl) => `
                <div class="activity-row" data-open-bl="${bl.id}">
                  <div class="activity-row__main">
                    <div class="activity-row__title">${escapeHtml(bl.name)}</div>
                    <div class="activity-row__meta">${escapeHtml(bl.universe_name || "Unassigned")} · ${bl.branch_count} branch(es) · ${bl.member_count} member(s)</div>
                  </div>
                  <div class="activity-row__side">
                    <span class="badge bl-status-${String(bl.status || "active").toLowerCase()}">${escapeHtml(bl.status)}</span>
                    <span class="activity-row__meta">${formatRelativeTime(bl.updated_at)}</span>
                  </div>
                </div>
              `
                )
                .join("")}</div>`
            : `<p class="field__hint">No bloodlines recorded yet.</p>`
        }
      </section>

      <!-- Timeline & Temporal Canon Snapshot -->
      <section class="panel panel__body--padded">
        <div class="section-bar" style="margin-bottom:14px;">
          <div>
            <h3 class="panel__title">Timeline &amp; Temporal Canon</h3>
            <p class="panel__subtitle">Real counts for time systems, timelines, events, knowledge records, and continuity warnings</p>
          </div>
          <div class="action-row">
            <button type="button" class="btn btn--secondary btn--sm" data-nav-tl="main">${icon("clock")} <span>Open Timeline</span></button>
            <button type="button" class="btn btn--ghost btn--sm" data-nav-tl="warnings">${icon("alert")} <span>Warnings (${stats.temporal_warnings_count ?? 0})</span></button>
          </div>
        </div>
        <div class="metric-chips" style="gap:10px;">
          <span class="badge badge--series">Time Systems: ${stats.total_time_systems ?? 0}</span>
          <span class="badge badge--novel">Timelines: ${stats.total_timelines ?? 0}</span>
          <span class="badge badge--novel">Events: ${stats.total_events ?? 0}</span>
          <span class="badge tl-prec-disputed">Disputed Events: ${stats.disputed_events ?? 0}</span>
          <span class="badge loc-type-pill">Knowledge Records: ${stats.total_knowledge_records ?? 0}</span>
          <span class="badge ${stats.temporal_warnings_count ? "tl-prec-disputed" : "rel-status-active"}">Warnings: ${stats.temporal_warnings_count ?? 0}</span>
        </div>
      </section>

      <!-- Stories & Chapters Snapshot -->
      <section class="panel panel__body--padded">
        <div class="section-bar" style="margin-bottom:14px;">
          <div>
            <h3 class="panel__title">Stories &amp; Chapters</h3>
            <p class="panel__subtitle">Live manuscript metrics across all books and series</p>
          </div>
          <button type="button" class="btn btn--secondary btn--sm" data-nav-stories>${icon("feather")} <span>Open Writing Workspace</span></button>
        </div>
        <div class="metric-chips" style="gap:10px;">
          <span class="badge badge--series">Chapters: ${stats.total_chapters ?? 0}</span>
          <span class="badge badge--novel">Scenes: ${stats.total_scenes ?? 0}</span>
          <span class="badge rel-status-active">Total Words: ${(stats.total_word_count ?? 0).toLocaleString()}</span>
        </div>
      </section>

      <!-- Search & Continuity Snapshot -->
      <section class="panel panel__body--padded">
        <div class="section-bar" style="margin-bottom:14px;">
          <div>
            <h3 class="panel__title">Search &amp; Continuity Engine</h3>
            <p class="panel__subtitle">Unified FTS5 search, evidence-based rule checks, and plot thread tracking</p>
          </div>
          <div class="action-row">
            <button type="button" class="btn btn--secondary btn--sm" data-nav-cont="search">${icon("search")} <span>Global Search</span></button>
            <button type="button" class="btn btn--ghost btn--sm" data-nav-cont="issues">${icon("shield")} <span>Issues (${stats.open_continuity_issues ?? 0})</span></button>
          </div>
        </div>
        <div class="metric-chips" style="gap:10px;">
          <span class="badge ${stats.open_continuity_issues ? "sev-high" : "rel-status-active"}">Open Continuity Issues: ${stats.open_continuity_issues ?? 0}</span>
          <span class="badge badge--novel">Plot Threads: ${stats.total_plot_threads ?? 0}</span>
          <span class="badge badge--series">Pending AI Proposals: ${stats.pending_ai_proposals ?? 0}</span>
        </div>
      </section>

      <!-- Recent Activity & Recently Accessed -->
      <section class="dashboard-grid">
        <article class="panel">
          <div class="panel__header">
            <div>
              <h3 class="panel__title">Recently Updated Content</h3>
              <p class="panel__subtitle">Latest changes across universes, series, books, and parts</p>
            </div>
            <button type="button" class="btn btn--ghost btn--sm" data-action="search-all">${icon("search")} <span>Search All</span></button>
          </div>
          <div class="panel__body">${activityHtml}</div>
        </article>
        <article class="panel">
          <div class="panel__header">
            <div>
              <h3 class="panel__title">Recently Accessed</h3>
              <p class="panel__subtitle">Jump right back into what you opened last</p>
            </div>
          </div>
          <div class="panel__body">${accessedHtml}</div>
        </article>
      </section>
    </div>
  `;

  container.querySelectorAll('[data-action="create-character"]').forEach((b) => {
    b.addEventListener("click", () => {
      openCreateCharacterModal({
        onSaved: (created) => navigate("characters", { characterId: created.id, characterTab: "overview" }),
      });
    });
  });
  container.querySelectorAll('[data-action="create-universe"]').forEach((b) => {
    b.addEventListener("click", () => openUniverseModal({ onSaved: () => renderDashboardView(container) }));
  });
  container.querySelectorAll('[data-action="create-series"]').forEach((b) => {
    b.addEventListener("click", () => openSeriesModal({ onSaved: () => renderDashboardView(container) }));
  });
  container.querySelectorAll('[data-action="create-project"]').forEach((b) => {
    b.addEventListener("click", () => openProjectModal({ onSaved: () => renderDashboardView(container) }));
  });
  container.querySelector('[data-action="open-characters"]')?.addEventListener("click", () => {
    navigate("characters", { characterId: null });
  });
  container.querySelectorAll('[data-action="create-lore"]').forEach((b) => {
    b.addEventListener("click", () => {
      openCreateLoreModal({ onSaved: (c) => navigate("lore", { loreId: c.id }) });
    });
  });
  container.querySelector('[data-action="open-lore"]')?.addEventListener("click", () => {
    navigate("lore", { loreId: null });
  });
  container.querySelectorAll("[data-open-lore]").forEach((row) => {
    row.addEventListener("click", () => navigate("lore", { loreId: Number(row.dataset.openLore) }));
  });
  container.querySelectorAll("[data-nav-rel]").forEach((b) => {
    b.addEventListener("click", () => navigate("relationships", { relTab: b.dataset.navRel, relId: null, bloodlineId: null }));
  });
  container.querySelectorAll("[data-open-bl]").forEach((row) => {
    row.addEventListener("click", () => navigate("relationships", { bloodlineId: Number(row.dataset.openBl), relId: null }));
  });
  container.querySelectorAll("[data-nav-tl]").forEach((b) => {
    b.addEventListener("click", () => navigate("timeline", { timelineTab: b.dataset.navTl, eventId: null }));
  });
  container.querySelectorAll("[data-nav-stories]").forEach((b) => {
    b.addEventListener("click", () => navigate("stories", { chapterId: null }));
  });
  container.querySelectorAll("[data-nav-cont]").forEach((b) => {
    b.addEventListener("click", () => navigate("continuity", { continuityTab: b.dataset.navCont }));
  });
  container.querySelector('[data-action="search-all"]')?.addEventListener("click", () => {
    navigate("universes", { tab: "search", resetHierarchy: true });
  });
  container.querySelectorAll("[data-nav-world]").forEach((b) => {
    b.addEventListener("click", () => {
      navigate("worlds", { worldTab: b.dataset.navWorld, locationId: null, civId: null, speciesId: null });
    });
  });
  container.querySelectorAll("[data-open-loc]").forEach((row) => {
    row.addEventListener("click", () => {
      navigate("worlds", { locationId: Number(row.dataset.openLoc), civId: null, speciesId: null });
    });
  });
  container.querySelectorAll("[data-open-char]").forEach((row) => {
    row.addEventListener("click", () => {
      navigate("characters", { characterId: Number(row.dataset.openChar), characterTab: "overview" });
    });
  });
  container.querySelectorAll("[data-act-type]").forEach((row) => {
    row.addEventListener("click", () => {
      const t = row.dataset.actType;
      if (t === "universe") navigate("universes", { resetHierarchy: true, universeId: Number(row.dataset.actId), universeDetailTab: "overview" });
      else if (t === "series") navigate("universes", { resetHierarchy: true, seriesId: Number(row.dataset.actId) });
      else navigate("universes", { resetHierarchy: true, projectId: Number(row.dataset.actProject || row.dataset.actId) });
    });
  });
}
