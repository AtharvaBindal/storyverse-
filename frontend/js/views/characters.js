/**
 * Storyverse V0.3 — Character Studio
 * Directory (Grid/List, multi-field Search, Filters, Sorting, Pagination)
 * and 9-Tab Character Profile Workspace.
 */

import { api } from "../api.js";
import { navigate } from "../router.js";
import { state } from "../state.js";
import {
  bindBreadcrumb,
  confirmDialog,
  debounce,
  escapeHtml,
  formatDateTime,
  formatRelativeTime,
  icon,
  renderBreadcrumb,
  renderErrorState,
  renderLoading,
  showToast,
} from "../ui.js";
import {
  CANON_STATUSES,
  CHAR_CATEGORIES,
  CHAR_IMPORTANCE,
  CHAR_STATUSES,
  DEV_TYPES,
  SKILL_CATEGORIES,
  openCreateCharacterModal,
} from "./character_modal.js";

function charInitial(name) {
  const cleaned = (name || "?").trim();
  return cleaned ? cleaned[0].toUpperCase() : "?";
}

function listToCsv(arr) {
  return Array.isArray(arr) ? arr.join(", ") : "";
}

function csvToList(text) {
  return String(text || "")
    .split(/[,\n]/)
    .map((s) => s.trim())
    .filter(Boolean);
}

const CHAR_TABS = [
  { id: "overview", label: "Overview" },
  { id: "appearance", label: "Appearance" },
  { id: "personality", label: "Personality" },
  { id: "psychology", label: "Psychology" },
  { id: "background", label: "Background" },
  { id: "abilities", label: "Abilities & Skills" },
  { id: "dialogue", label: "Dialogue Style" },
  { id: "goals", label: "Goals & Motivations" },
  { id: "development", label: "Development History" },
];

export async function renderCharactersView(container) {
  const cv = state.charactersView;
  const rerun = () => {
    if (document.body.contains(container)) renderCharactersView(container);
  };

  if (cv.selectedCharacterId) {
    await renderCharacterDetail(container, cv.selectedCharacterId, rerun);
    return;
  }

  renderLoading(container, "Loading Character Studio...");

  let listRes;
  let universes = [];
  let seriesList = [];
  let projects = [];
  try {
    [listRes, universes, seriesList, projects] = await Promise.all([
      api.listCharacters({
        search: cv.search,
        universeId: cv.universeId,
        category: cv.category,
        status: cv.status,
        species: cv.species,
        importance: cv.importance,
        seriesId: cv.seriesId,
        projectId: cv.projectId,
        sort: cv.sort,
        limit: cv.pageSize,
        offset: cv.page * cv.pageSize,
      }),
      api.listUniverses({ sort: "name_asc" }),
      api.listSeries({ sort: "name_asc" }),
      api.listProjects({ sort: "title_asc" }),
    ]);
  } catch (err) {
    renderErrorState(container, err.message, rerun);
    return;
  }

  const { total, items } = listRes;
  const totalPages = Math.max(1, Math.ceil(total / cv.pageSize));

  const bodyHtml = items.length
    ? cv.layout === "list"
      ? `<div class="char-list">
          ${items
            .map(
              (ch) => `
            <article class="panel panel--interactive char-list-row" data-open-char="${ch.id}">
              <div class="char-list-row__thumb">
                ${
                  ch.profile_image_path
                    ? `<img src="${escapeHtml(ch.profile_image_path)}" alt="${escapeHtml(ch.full_name)}" />`
                    : escapeHtml(charInitial(ch.full_name))
                }
              </div>
              <div style="min-width:0;flex:1;">
                <div style="display:flex;flex-wrap:wrap;align-items:center;gap:8px;">
                  <strong>${escapeHtml(ch.full_name)}</strong>
                  <span class="badge badge--novel">${escapeHtml(ch.category)}</span>
                  <span class="badge badge--series">${escapeHtml(ch.status)}</span>
                  ${ch.is_mystery ? `<span class="badge badge--warning">Mystery</span>` : ""}
                </div>
                <div style="font-size:0.81rem;color:var(--text-muted);margin-top:2px;">
                  ${ch.universe_name ? escapeHtml(ch.universe_name) : "Unassigned"}
                  ${ch.species ? ` · ${escapeHtml(ch.species)}` : ""}
                  ${ch.aliases?.length ? ` · aka ${escapeHtml(ch.aliases.slice(0, 2).join(", "))}` : ""}
                </div>
              </div>
              <div class="metric-chips">
                <span class="metric-chip">${ch.ability_count} abilities</span>
                <span class="metric-chip">${ch.association_count} links</span>
              </div>
              <div style="font-size:0.78rem;color:var(--text-muted);flex-shrink:0;">
                ${formatRelativeTime(ch.updated_at)}
              </div>
            </article>
          `
            )
            .join("")}
        </div>`
      : `<div class="char-grid">
          ${items
            .map(
              (ch) => `
            <article class="panel panel--interactive char-card" data-open-char="${ch.id}">
              <div class="char-card__portrait">
                ${
                  ch.profile_image_path
                    ? `<img src="${escapeHtml(ch.profile_image_path)}" alt="${escapeHtml(ch.full_name)}" />`
                    : `<div class="char-card__avatar">${escapeHtml(charInitial(ch.full_name))}</div>`
                }
                <div class="char-card__badges">
                  <span class="badge badge--novel" style="background:rgba(8,10,28,0.8);">${escapeHtml(ch.category)}</span>
                  <span class="badge badge--series" style="background:rgba(8,10,28,0.8);">${escapeHtml(ch.status)}</span>
                </div>
              </div>
              <div class="universe-card__body">
                <h3 class="universe-card__title">${escapeHtml(ch.full_name)}</h3>
                ${
                  ch.aliases?.length
                    ? `<div style="font-size:0.78rem;color:var(--accent-secondary);">aka ${escapeHtml(ch.aliases.slice(0, 2).join(", "))}</div>`
                    : ""
                }
                <p class="universe-card__desc" style="-webkit-line-clamp:2;min-height:2.4em;">
                  ${ch.short_description ? escapeHtml(ch.short_description) : '<span style="color:var(--text-muted)">No summary yet.</span>'}
                </p>
                <div class="metric-chips">
                  ${ch.universe_name ? `<span class="metric-chip">${escapeHtml(ch.universe_name)}</span>` : `<span class="metric-chip">Unassigned</span>`}
                  ${ch.species ? `<span class="metric-chip">${escapeHtml(ch.species)}</span>` : ""}
                  ${ch.is_mystery ? `<span class="badge badge--warning">Mystery</span>` : ""}
                </div>
              </div>
              <div class="universe-card__footer">
                <span class="universe-card__updated">${ch.ability_count} abilities · ${ch.development_count} logs</span>
                <span class="universe-card__updated">${formatRelativeTime(ch.updated_at)}</span>
              </div>
            </article>
          `
            )
            .join("")}
        </div>`
    : `<div class="empty-state">
        <div class="empty-state__icon">${icon("users")}</div>
        <div class="empty-state__title">${cv.search || cv.universeId || cv.category || cv.status ? "No matching characters" : "Your Character Studio is empty"}</div>
        <p class="empty-state__desc">
          ${cv.search || cv.universeId || cv.category || cv.status ? "Try adjusting your search or filters." : "Create reusable character profiles with only a name to start, then enrich appearance, personality, abilities, dialogue style, and development history over time."}
        </p>
        <div class="empty-state__actions">
          ${cv.search || cv.universeId || cv.category || cv.status ? `<button type="button" class="btn btn--ghost" data-clear-filters>Clear Filters</button>` : `<button type="button" class="btn btn--primary" data-action="new-char">${icon("plus")} <span>Create First Character</span></button>`}
        </div>
      </div>`;

  container.innerHTML = `
    <div class="stack view-enter">
      <div class="section-bar">
        <div class="action-row">
          <div class="segmented">
            <button type="button" class="segmented__btn ${cv.layout === "grid" ? "is-active" : ""}" data-layout="grid">Grid View</button>
            <button type="button" class="segmented__btn ${cv.layout === "list" ? "is-active" : ""}" data-layout="list">List View</button>
          </div>
          <span style="font-size:0.86rem;color:var(--text-muted);">${total} character${total === 1 ? "" : "s"}</span>
        </div>
        <button type="button" class="btn btn--primary btn--sm" data-action="new-char">
          ${icon("plus")} <span>New Character</span>
        </button>
      </div>

      <div class="toolbar">
        <div class="search-box">
          <span class="search-box__icon">${icon("search")}</span>
          <input id="char-search" class="input" type="search" placeholder="Search name, alias, species, trait, ability, universe..." value="${escapeHtml(cv.search)}" />
        </div>
        <select id="char-f-uni" class="select">
          <option value="">All Universes</option>
          ${universes.map((u) => `<option value="${u.id}" ${String(cv.universeId) === String(u.id) ? "selected" : ""}>${escapeHtml(u.name)}</option>`).join("")}
        </select>
        <select id="char-f-cat" class="select">
          <option value="">All Categories</option>
          ${CHAR_CATEGORIES.map((c) => `<option value="${c}" ${cv.category === c ? "selected" : ""}>${c}</option>`).join("")}
        </select>
        <select id="char-f-status" class="select">
          <option value="">All Statuses</option>
          ${CHAR_STATUSES.map((s) => `<option value="${s}" ${cv.status === s ? "selected" : ""}>${s}</option>`).join("")}
        </select>
        <select id="char-f-imp" class="select">
          <option value="">Any Importance</option>
          ${CHAR_IMPORTANCE.map((lv) => `<option value="${lv}" ${cv.importance === lv ? "selected" : ""}>${lv}</option>`).join("")}
        </select>
        <select id="char-f-series" class="select">
          <option value="">All Series</option>
          ${seriesList.map((s) => `<option value="${s.id}" ${String(cv.seriesId) === String(s.id) ? "selected" : ""}>${escapeHtml(s.name)}</option>`).join("")}
        </select>
        <select id="char-f-proj" class="select">
          <option value="">All Books/Projects</option>
          ${projects.map((p) => `<option value="${p.id}" ${String(cv.projectId) === String(p.id) ? "selected" : ""}>${escapeHtml(p.title)}</option>`).join("")}
        </select>
        <select id="char-sort" class="select">
          <option value="updated_desc" ${cv.sort === "updated_desc" ? "selected" : ""}>Recently Updated</option>
          <option value="created_desc" ${cv.sort === "created_desc" ? "selected" : ""}>Newest Created</option>
          <option value="name_asc" ${cv.sort === "name_asc" ? "selected" : ""}>Name (A–Z)</option>
          <option value="name_desc" ${cv.sort === "name_desc" ? "selected" : ""}>Name (Z–A)</option>
        </select>
      </div>

      ${bodyHtml}

      ${
        totalPages > 1
          ? `<div class="section-bar" style="justify-content:center;gap:12px;">
              <button type="button" class="btn btn--ghost btn--sm" data-page="${cv.page - 1}" ${cv.page === 0 ? "disabled" : ""}>Previous</button>
              <span style="font-size:0.86rem;color:var(--text-secondary);">Page ${cv.page + 1} of ${totalPages}</span>
              <button type="button" class="btn btn--ghost btn--sm" data-page="${cv.page + 1}" ${cv.page + 1 >= totalPages ? "disabled" : ""}>Next</button>
            </div>`
          : ""
      }
    </div>
  `;

  container.querySelector('[data-action="new-char"]')?.addEventListener("click", () => {
    openCreateCharacterModal({
      onSaved: (created) => {
        cv.selectedCharacterId = created.id;
        cv.activeTab = "overview";
        rerun();
      },
    });
  });

  container.querySelectorAll("[data-layout]").forEach((b) => {
    b.addEventListener("click", () => { cv.layout = b.dataset.layout; rerun(); });
  });

  const si = container.querySelector("#char-search");
  si.addEventListener("input", debounce(() => { cv.search = si.value; cv.page = 0; rerun(); }, 260));
  if (cv.search) { si.focus(); si.setSelectionRange(si.value.length, si.value.length); }

  const bindFilter = (selector, key) => {
    container.querySelector(selector)?.addEventListener("change", (e) => {
      cv[key] = e.target.value;
      cv.page = 0;
      rerun();
    });
  };
  bindFilter("#char-f-uni", "universeId");
  bindFilter("#char-f-cat", "category");
  bindFilter("#char-f-status", "status");
  bindFilter("#char-f-imp", "importance");
  bindFilter("#char-f-series", "seriesId");
  bindFilter("#char-f-proj", "projectId");
  bindFilter("#char-sort", "sort");

  container.querySelector("[data-clear-filters]")?.addEventListener("click", () => {
    Object.assign(cv, { search: "", universeId: "", category: "", status: "", species: "", importance: "", seriesId: "", projectId: "", page: 0 });
    rerun();
  });

  container.querySelectorAll("[data-page]").forEach((btn) => {
    btn.addEventListener("click", () => {
      const next = Number(btn.dataset.page);
      if (next >= 0 && next < totalPages) {
        cv.page = next;
        rerun();
      }
    });
  });

  container.querySelectorAll("[data-open-char]").forEach((card) => {
    card.addEventListener("click", () => {
      cv.selectedCharacterId = Number(card.dataset.openChar);
      cv.activeTab = "overview";
      rerun();
    });
  });
}

/* ==================== 9-TAB CHARACTER DETAIL STUDIO ==================== */

async function renderCharacterDetail(container, characterId, onNavigate) {
  const cv = state.charactersView;
  const tab = cv.activeTab || "overview";
  renderLoading(container, "Opening character dossier...");

  let ch;
  let universes = [];
  let seriesList = [];
  let projects = [];
  let partsList = [];
  let connections = null;
  let allTraits = [];
  let charTimeline = null;
  try {
    [ch, universes, seriesList, projects] = await Promise.all([
      api.getCharacter(characterId, { touch: true }),
      api.listUniverses({ sort: "name_asc" }),
      api.listSeries({ sort: "name_asc" }),
      api.listProjects({ sort: "title_asc" }),
    ]);
    if (tab === "overview") {
      [connections, allTraits, charTimeline] = await Promise.all([
        api.getCharacterConnections(characterId),
        api.listInheritedTraits({}),
        api.getCharacterTimeline(characterId),
      ]);
    }
    if (tab === "development") {
      partsList = await api.listParts({ limit: 300 });
    }
  } catch (err) {
    cv.selectedCharacterId = null;
    renderErrorState(container, err.message, onNavigate);
    return;
  }

  const refresh = () => renderCharacterDetail(container, characterId, onNavigate);

  const crumbs = [
    { label: "Storyverse", onClick: () => navigate("dashboard") },
    { label: "Character Studio", onClick: () => { cv.selectedCharacterId = null; onNavigate(); } },
    { label: ch.full_name },
  ];

  let tabContent = "";

  if (tab === "overview") {
    tabContent = `
      <div class="stack">
        <!-- Original vs Current State -->
        <section class="panel panel__body--padded">
          <h3 class="panel__title" style="margin-bottom:10px;">Original vs Current State</h3>
          <div class="state-compare">
            <div class="state-box">
              <div class="state-box__label">Original Baseline</div>
              <div><strong>Status:</strong> ${escapeHtml(ch.original_status || "—")}</div>
              <div><strong>Location:</strong> ${escapeHtml(ch.original_location || "—")}</div>
            </div>
            <div class="state-box" style="border-color:var(--border-strong);">
              <div class="state-box__label" style="color:var(--accent-secondary);">Current State</div>
              <div><strong>Status:</strong> ${escapeHtml(ch.status || "—")}</div>
              <div><strong>Location:</strong> ${escapeHtml(ch.current_location || "—")}</div>
            </div>
          </div>
          <p class="field__hint" style="margin-top:8px;">Updating current status or location preserves original baseline values. Record major transformations in Development History.</p>
        </section>

        <!-- Basic Info Editor -->
        <section class="panel panel__body--padded">
          <h3 class="panel__title" style="margin-bottom:14px;">Basic Information</h3>
          <form id="char-basic-form" class="form-grid">
            <div class="form-row">
              <div class="field"><label class="field__label">Full Name *</label><input name="full_name" class="input" value="${escapeHtml(ch.full_name)}" required /></div>
              <div class="field">
                <label class="field__label">Universe</label>
                <select name="universe_id" class="select">
                  <option value="">— Unassigned —</option>
                  ${universes.map((u) => `<option value="${u.id}" ${ch.universe_id === u.id ? "selected" : ""}>${escapeHtml(u.name)}</option>`).join("")}
                </select>
              </div>
            </div>
            <div class="form-row">
              <div class="field"><label class="field__label">First Name</label><input name="first_name" class="input" value="${escapeHtml(ch.first_name)}" /></div>
              <div class="field"><label class="field__label">Last Name</label><input name="last_name" class="input" value="${escapeHtml(ch.last_name)}" /></div>
            </div>
            <div class="form-row">
              <div class="field"><label class="field__label">Species</label><input name="species" class="input" value="${escapeHtml(ch.species)}" /></div>
              <div class="field"><label class="field__label">Gender (optional)</label><input name="gender" class="input" value="${escapeHtml(ch.gender)}" /></div>
            </div>
            <div class="form-row">
              <div class="field"><label class="field__label">Age</label><input name="age" class="input" value="${escapeHtml(ch.age)}" /></div>
              <div class="field"><label class="field__label">Date of Birth</label><input name="date_of_birth" class="input" value="${escapeHtml(ch.date_of_birth)}" /></div>
            </div>
            <div class="form-row">
              <div class="field"><label class="field__label">Place of Birth</label><input name="place_of_birth" class="input" value="${escapeHtml(ch.place_of_birth)}" /></div>
              <div class="field"><label class="field__label">Current Location</label><input name="current_location" class="input" value="${escapeHtml(ch.current_location)}" /></div>
            </div>
            <div class="form-row">
              <div class="field"><label class="field__label">Original Location</label><input name="original_location" class="input" value="${escapeHtml(ch.original_location)}" /></div>
              <div class="field"><label class="field__label">Original Status</label><input name="original_status" class="input" list="ov-status-list" value="${escapeHtml(ch.original_status)}" /></div>
            </div>
            <div class="form-row">
              <div class="field"><label class="field__label">Category</label><input name="category" class="input" list="ov-cat-list" value="${escapeHtml(ch.category)}" /></div>
              <div class="field"><label class="field__label">Current Status</label><input name="status" class="input" list="ov-status-list" value="${escapeHtml(ch.status)}" /></div>
            </div>
            <datalist id="ov-cat-list">${CHAR_CATEGORIES.map((c) => `<option value="${c}"></option>`).join("")}</datalist>
            <datalist id="ov-status-list">${CHAR_STATUSES.map((s) => `<option value="${s}"></option>`).join("")}</datalist>
            <div class="form-row">
              <div class="field">
                <label class="field__label">Importance</label>
                <select name="importance" class="select">${CHAR_IMPORTANCE.map((lv) => `<option value="${lv}" ${ch.importance === lv ? "selected" : ""}>${lv}</option>`).join("")}</select>
              </div>
              <div class="field">
                <label class="field__label">Canon Certainty</label>
                <select name="canon_status" class="select">${CANON_STATUSES.map((cn) => `<option value="${cn}" ${ch.canon_status === cn ? "selected" : ""}>${cn}</option>`).join("")}</select>
              </div>
            </div>
            <div class="field"><label class="field__label">Short Description</label><textarea name="short_description" class="textarea">${escapeHtml(ch.short_description)}</textarea></div>
            <label style="display:flex;align-items:center;gap:8px;font-size:0.86rem;cursor:pointer;">
              <input type="checkbox" name="is_mystery" ${ch.is_mystery ? "checked" : ""} style="accent-color:var(--accent-primary-bright);" />
              <span>Mark as mysterious / deliberately unknown information</span>
            </label>
            <div class="action-row"><button type="submit" class="btn btn--primary btn--sm">${icon("check")} <span>Save Basic Info</span></button></div>
          </form>
        </section>

        <!-- Aliases, Nicknames & Titles -->
        <section class="panel panel__body--padded">
          <h3 class="panel__title" style="margin-bottom:10px;">Aliases, Nicknames &amp; Titles</h3>
          <div class="tag-row" style="margin-bottom:14px;">
            ${ch.aliases.length ? ch.aliases.map((a) => `<span class="badge badge--series">${escapeHtml(a.alias_type)}: ${escapeHtml(a.value)}${a.is_secret ? " (Secret)" : ""} <button type="button" data-del-alias="${a.id}" style="border:none;background:none;color:inherit;padding:0 0 0 4px;font-weight:700;" aria-label="Remove alias">&times;</button></span>`).join("") : `<span class="field__hint">No aliases added yet.</span>`}
          </div>
          <form id="alias-add-form" class="toolbar">
            <select name="alias_type" class="select" style="min-width:120px;">
              <option value="Alias">Alias</option>
              <option value="Nickname">Nickname</option>
              <option value="Title">Title</option>
            </select>
            <input name="value" class="input" placeholder="Add alias, nickname, or title..." style="flex:1;" required />
            <label style="display:flex;align-items:center;gap:6px;font-size:0.82rem;color:var(--text-secondary);">
              <input type="checkbox" name="is_secret" style="accent-color:var(--accent-primary-bright);" /> Secret
            </label>
            <button type="submit" class="btn btn--secondary btn--sm">Add</button>
          </form>
        </section>

        <!-- Reusable Series / Book Associations -->
        <section class="panel panel__body--padded">
          <h3 class="panel__title" style="margin-bottom:10px;">Story Appearances (Reusable Character Links)</h3>
          <div class="activity-list" style="margin-bottom:14px;">
            ${ch.associations.length ? ch.associations.map((a) => `<div class="activity-row" style="cursor:default;"><div class="activity-row__main"><div class="activity-row__title">${escapeHtml(a.project_title || a.series_name || "Linked Story")}</div><div class="activity-row__meta">${a.series_name ? `Series: ${escapeHtml(a.series_name)}` : ""}${a.role_note ? ` · Role: ${escapeHtml(a.role_note)}` : ""}</div></div><button type="button" class="icon-btn icon-btn--danger" data-del-assoc="${a.id}" title="Remove link">${icon("trash")}</button></div>`).join("") : `<span class="field__hint">Not yet linked to any series or books.</span>`}
          </div>
          <form id="assoc-add-form" class="toolbar">
            <select name="project_id" class="select" style="flex:1;">
              <option value="">— Link to Book / Project —</option>
              ${projects.map((p) => `<option value="${p.id}">${escapeHtml(p.title)} (${escapeHtml(p.project_type)})</option>`).join("")}
            </select>
            <select name="series_id" class="select" style="flex:1;">
              <option value="">— Or Series —</option>
              ${seriesList.map((s) => `<option value="${s.id}">${escapeHtml(s.name)}</option>`).join("")}
            </select>
            <input name="role_note" class="input" placeholder="Role note (optional)" style="max-width:180px;" />
            <button type="submit" class="btn btn--secondary btn--sm">Link Story</button>
          </form>
        </section>

        <!-- Integrated V0.6 Relationships, Bloodlines & Trait Expressions -->
        <section class="panel panel__body--padded">
          <div class="section-bar" style="margin-bottom:12px;">
            <div>
              <h3 class="panel__title">Relationships, Family &amp; Bloodlines</h3>
              <p class="panel__subtitle">${connections?.total_relationships ?? 0} connection(s) · ${(connections?.bloodlines || []).length} bloodline(s) · ${(connections?.trait_expressions || []).length} recorded trait expression(s)</p>
            </div>
            <div class="action-row">
              <button type="button" class="btn btn--secondary btn--sm" data-open-family-tree="${ch.id}">${icon("tree")} <span>Family Tree</span></button>
              <button type="button" class="btn btn--ghost btn--sm" data-open-rel-hub="${ch.id}">${icon("network")} <span>Relationship Explorer</span></button>
            </div>
          </div>
          ${
            connections && (connections.total_relationships || connections.bloodlines.length)
              ? `<div class="stack" style="gap:10px;margin-bottom:14px;">
                  ${["family", "social", "romantic", "political", "custom"]
                    .filter((k) => (connections[k] || []).length)
                    .map(
                      (k) => `
                        <div>
                          <div class="field__label" style="margin-bottom:5px;text-transform:capitalize;">${k}</div>
                          <div class="metric-chips">
                            ${connections[k]
                              .map(
                                (item) => `<button type="button" class="badge badge--novel" style="cursor:pointer;" data-open-rel-detail="${item.relationship_id}">${escapeHtml(item.display_label)}: ${escapeHtml(item.other_character.full_name)} (${escapeHtml(item.status)})</button>`
                              )
                              .join("")}
                          </div>
                        </div>
                      `
                    )
                    .join("")}
                  ${
                    connections.bloodlines.length
                      ? `<div>
                          <div class="field__label" style="margin-bottom:5px;">Bloodlines</div>
                          <div class="metric-chips">
                            ${connections.bloodlines
                              .map(
                                (b) => `<button type="button" class="badge badge--series" style="cursor:pointer;" data-open-bloodline-ref="${b.bloodline_id}">${escapeHtml(b.bloodline_name)}${b.branch_name ? ` · ${escapeHtml(b.branch_name)}` : ""} (${escapeHtml(b.lineage_type)}${b.is_confirmed ? "" : " · Disputed"})</button>`
                              )
                              .join("")}
                          </div>
                        </div>`
                      : ""
                  }
                </div>`
              : `<p class="field__hint" style="margin-bottom:12px;">No relationships or bloodlines recorded for this character yet.</p>`
          }
          <div style="border-top:1px solid var(--border-subtle);padding-top:12px;">
            <div class="field__label" style="margin-bottom:6px;">Explicit Inherited Trait Expressions</div>
            <div class="metric-chips" style="margin-bottom:10px;">
              ${
                (connections?.trait_expressions || []).length
                  ? connections.trait_expressions
                      .map(
                        (ex) => `<span class="trait-expr-chip">${escapeHtml(ex.trait_name)}: ${escapeHtml(ex.expression_status)} <button type="button" style="border:none;background:transparent;color:inherit;cursor:pointer;padding:0;" data-del-expr="${ex.id}">×</button></span>`
                      )
                      .join("")
                  : `<span class="field__hint">None explicitly recorded (bloodline traits are never auto-assigned).</span>`
              }
            </div>
            ${
              allTraits.length
                ? `<form id="char-trait-expr-form" class="action-row" style="flex-wrap:wrap;gap:8px;">
                    <select name="trait_id" class="select" required>
                      <option value="">Select inherited trait...</option>
                      ${allTraits.map((t) => `<option value="${t.id}">${escapeHtml(t.name)} (${escapeHtml(t.category)})</option>`).join("")}
                    </select>
                    <select name="expression_status" class="select">
                      ${["Expressed", "Dormant", "Suppressed", "Altered", "Awakened", "Absent", "Unknown"].map((s) => `<option value="${s}">${s}</option>`).join("")}
                    </select>
                    <button type="submit" class="btn btn--secondary btn--sm">Record Expression</button>
                  </form>`
                : ""
            }
          </div>
        </section>
        <!-- Integrated V0.7 Experienced Time, Events & Knowledge Records -->
        <section class="panel panel__body--padded">
          <div class="section-bar" style="margin-bottom:10px;">
            <div>
              <h3 class="panel__title">Experienced Time, Events &amp; Knowledge</h3>
              <p class="panel__subtitle">${(charTimeline?.events || []).length} event(s) · ${(charTimeline?.knowledge_records || []).length} knowledge record(s)</p>
            </div>
            <button type="button" class="btn btn--ghost btn--sm" data-open-tl-view="${ch.id}">${icon("clock")} <span>Open Timeline</span></button>
          </div>
          <form id="char-exp-time-form" class="form-grid" style="margin-bottom:12px;">
            <div class="form-row">
              <div class="field"><label class="field__label">Chronological Age</label><input name="chronological_age_label" class="input" value="${escapeHtml(charTimeline?.experienced_time?.chronological_age_label || "")}" placeholder="e.g. 142 years external" /></div>
              <div class="field"><label class="field__label">Subjective / Experienced Age</label><input name="subjective_age_label" class="input" value="${escapeHtml(charTimeline?.experienced_time?.subjective_age_label || "")}" placeholder="e.g. 26 years local" /></div>
              <div class="field"><label class="field__label">Time in Stasis</label><input name="time_in_stasis" class="input" value="${escapeHtml(charTimeline?.experienced_time?.time_in_stasis || "")}" placeholder="e.g. 100 years" /></div>
            </div>
            <div class="field"><label class="field__label">Temporal Anomaly Delta / Dimensional Time</label><input name="time_in_other_dimensions" class="input" value="${escapeHtml(charTimeline?.experienced_time?.time_in_other_dimensions || "")}" placeholder="e.g. Spent 3 days in Realm B = 16 years external" /></div>
            <div><button type="submit" class="btn btn--secondary btn--sm">Save Experienced Time</button></div>
          </form>
          ${(charTimeline?.knowledge_records || []).length
            ? `<div class="metric-chips">${charTimeline.knowledge_records.map((k) => `<span class="badge badge--series">${escapeHtml(k.information_title)} (${escapeHtml(k.how_learned)} · ${escapeHtml(k.is_accurate)})</span>`).join("")}</div>`
            : `<p class="field__hint">No explicit knowledge records yet (events happening never imply this character knows about them).</p>`}
        </section>
      </div>
    `;
  } else if (tab === "appearance") {
    const ap = ch.appearance;
    tabContent = `
      <form id="char-appearance-form" class="panel panel__body--padded form-grid">
        <h3 class="panel__title">Physical Appearance</h3>
        <div class="form-row">
          <div class="field"><label class="field__label">Height</label><input name="height" class="input" value="${escapeHtml(ap.height)}" /></div>
          <div class="field"><label class="field__label">Weight (optional)</label><input name="weight" class="input" value="${escapeHtml(ap.weight)}" /></div>
        </div>
        <div class="form-row">
          <div class="field"><label class="field__label">Body Type</label><input name="body_type" class="input" value="${escapeHtml(ap.body_type)}" /></div>
          <div class="field"><label class="field__label">Skin Tone</label><input name="skin_tone" class="input" value="${escapeHtml(ap.skin_tone)}" /></div>
        </div>
        <div class="form-row">
          <div class="field"><label class="field__label">Hair Colour</label><input name="hair_colour" class="input" value="${escapeHtml(ap.hair_colour)}" /></div>
          <div class="field"><label class="field__label">Hair Style</label><input name="hair_style" class="input" value="${escapeHtml(ap.hair_style)}" /></div>
        </div>
        <div class="form-row">
          <div class="field"><label class="field__label">Eye Colour</label><input name="eye_colour" class="input" value="${escapeHtml(ap.eye_colour)}" /></div>
          <div class="field"><label class="field__label">Clothing Style</label><input name="clothing_style" class="input" value="${escapeHtml(ap.clothing_style)}" /></div>
        </div>
        <div class="field"><label class="field__label">Facial Features</label><textarea name="facial_features" class="textarea">${escapeHtml(ap.facial_features)}</textarea></div>
        <div class="form-row">
          <div class="field"><label class="field__label">Distinguishing Marks</label><textarea name="distinguishing_marks" class="textarea">${escapeHtml(ap.distinguishing_marks)}</textarea></div>
          <div class="field"><label class="field__label">Scars</label><textarea name="scars" class="textarea">${escapeHtml(ap.scars)}</textarea></div>
        </div>
        <div class="form-row">
          <div class="field"><label class="field__label">Tattoos</label><textarea name="tattoos" class="textarea">${escapeHtml(ap.tattoos)}</textarea></div>
          <div class="field"><label class="field__label">Accessories</label><textarea name="accessories" class="textarea">${escapeHtml(ap.accessories)}</textarea></div>
        </div>
        <div class="field"><label class="field__label">General Appearance Description</label><textarea name="general_description" class="textarea">${escapeHtml(ap.general_description)}</textarea></div>
        <div class="field">
          <label class="field__label">Custom Notes (one per line as "Label: Value")</label>
          <textarea name="custom_notes_text" class="textarea" placeholder="Voice: Low, gravelly&#10;Aura: Faint violet shimmer">${escapeHtml((ap.custom_notes || []).map((n) => `${n.label}: ${n.value}`).join("\n"))}</textarea>
        </div>
        <div class="action-row"><button type="submit" class="btn btn--primary btn--sm">${icon("check")} <span>Save Appearance</span></button></div>
      </form>
    `;
  } else if (tab === "personality") {
    const p = ch.personality;
    const listField = (name, label, placeholder = "Comma-separated entries...") =>
      `<div class="field"><label class="field__label">${label}</label><input name="${name}" class="input" placeholder="${placeholder}" value="${escapeHtml(listToCsv(p[name]))}" /></div>`;
    tabContent = `
      <form id="char-personality-form" class="panel panel__body--padded form-grid">
        <div>
          <h3 class="panel__title">Personality</h3>
          <p class="panel__subtitle">Separate multiple traits or entries with commas.</p>
        </div>
        <div class="form-row">${listField("primary_traits", "Primary Personality Traits")}${listField("secondary_traits", "Secondary Personality Traits")}</div>
        <div class="form-row">${listField("strengths", "Strengths")}${listField("weaknesses", "Weaknesses")}</div>
        <div class="form-row">${listField("fears", "Fears")}${listField("desires", "Desires")}</div>
        <div class="form-row">${listField("motivations", "Motivations")}${listField("ambitions", "Ambitions")}</div>
        <div class="form-row">${listField("beliefs", "Beliefs")}${listField("values", "Values")}</div>
        <div class="form-row">
          <div class="field"><label class="field__label">Moral Alignment / Philosophy</label><input name="moral_alignment" class="input" value="${escapeHtml(p.moral_alignment)}" /></div>
          <div class="field"><label class="field__label">Temperament</label><input name="temperament" class="input" value="${escapeHtml(p.temperament)}" /></div>
        </div>
        <div class="form-row">${listField("emotional_tendencies", "Emotional Tendencies")}${listField("insecurities", "Insecurities")}</div>
        <div class="form-row">${listField("habits", "Habits")}${listField("quirks", "Quirks")}</div>
        <div class="form-row">${listField("likes", "Likes")}${listField("dislikes", "Dislikes")}</div>
        <div class="form-row">${listField("internal_conflicts", "Internal Conflicts")}${listField("external_conflicts", "External Conflicts")}</div>
        <div class="field"><label class="field__label">Detailed Personality Description</label><textarea name="detailed_description" class="textarea" style="min-height:130px;">${escapeHtml(p.detailed_description)}</textarea></div>
        <div class="action-row"><button type="submit" class="btn btn--primary btn--sm">${icon("check")} <span>Save Personality</span></button></div>
      </form>
    `;
  } else if (tab === "psychology") {
    const psy = ch.psychology;
    const tf = (name, label) =>
      `<div class="field"><label class="field__label">${label}</label><textarea name="${name}" class="textarea" style="min-height:74px;">${escapeHtml(psy[name])}</textarea></div>`;
    tabContent = `
      <form id="char-psychology-form" class="panel panel__body--padded form-grid">
        <h3 class="panel__title">Psychology &amp; Behaviour</h3>
        <div class="form-row">${tf("decision_making_style", "Decision-Making Style")}${tf("reaction_under_pressure", "Reaction Under Pressure")}</div>
        <div class="form-row">${tf("response_to_danger", "Response to Danger")}${tf("response_to_betrayal", "Response to Betrayal")}</div>
        <div class="form-row">${tf("response_to_authority", "Response to Authority")}${tf("attitude_towards_power", "Attitude Towards Power")}</div>
        <div class="form-row">${tf("attitude_towards_death", "Attitude Towards Death")}${tf("attitude_towards_relationships", "Attitude Towards Relationships")}</div>
        <div class="form-row">${tf("social_behaviour", "Social Behaviour")}${tf("conflict_resolution_style", "Conflict Resolution Style")}</div>
        <div class="form-row">${tf("emotional_expression", "Emotional Expression")}${tf("psychological_vulnerabilities", "Psychological Vulnerabilities")}</div>
        ${tf("notes", "Additional Psychology Notes")}
        <div class="action-row"><button type="submit" class="btn btn--primary btn--sm">${icon("check")} <span>Save Psychology</span></button></div>
      </form>
    `;
  } else if (tab === "background") {
    const bg = ch.background;
    const tf = (name, label) =>
      `<div class="field"><label class="field__label">${label}</label><textarea name="${name}" class="textarea" style="min-height:78px;">${escapeHtml(bg[name])}</textarea></div>`;
    tabContent = `
      <form id="char-background-form" class="panel panel__body--padded form-grid">
        <h3 class="panel__title">Background &amp; History</h3>
        <div class="form-row">${tf("childhood", "Childhood")}${tf("family_background", "Family Background")}</div>
        <div class="form-row">${tf("education_training", "Education / Training")}${tf("childhood_events", "Important Childhood Events")}</div>
        <div class="form-row">${tf("past_experiences", "Past Experiences")}${tf("significant_historical_events", "Significant Historical Events")}</div>
        <div class="form-row">${tf("major_achievements", "Major Achievements")}${tf("major_failures", "Major Failures")}</div>
        <div class="form-row">${tf("previous_affiliations", "Previous Affiliations")}${tf("previous_occupations", "Previous Occupations")}</div>
        ${tf("traumatic_experiences", "Traumatic Experiences (Fictional Character Info)")}
        ${tf("personal_history_summary", "Personal History Summary")}
        <div class="field"><label class="field__label">Full Biography</label><textarea name="biography" class="textarea" style="min-height:150px;">${escapeHtml(bg.biography)}</textarea></div>
        <div class="action-row"><button type="submit" class="btn btn--primary btn--sm">${icon("check")} <span>Save Background</span></button></div>
      </form>
    `;
  } else if (tab === "abilities") {
    tabContent = `
      <div class="stack">
        <section class="panel panel__body--padded">
          <div class="section-bar" style="margin-bottom:14px;">
            <div>
              <h3 class="panel__title">Abilities (${ch.abilities.length})</h3>
              <p class="panel__subtitle">No universal power-ranking yet — focus on source, strengths, limitations, and mastery.</p>
            </div>
          </div>
          <div class="stack" style="gap:12px;margin-bottom:18px;">
            ${ch.abilities.length ? ch.abilities.map((ab) => `
              <div class="state-box">
                <div class="section-bar">
                  <div class="action-row" style="gap:8px;">
                    <strong>${escapeHtml(ab.name)}</strong>
                    ${ab.category ? `<span class="badge badge--series">${escapeHtml(ab.category)}</span>` : ""}
                    <span class="badge ${ab.is_active ? "badge--short" : "badge--warning"}">${ab.is_active ? "Active" : "Lost / Inactive"}</span>
                    <span class="metric-chip">${escapeHtml(ab.canon_status)}</span>
                  </div>
                  <div class="action-row">
                    <button type="button" class="btn btn--ghost btn--sm" data-toggle-ab="${ab.id}" data-cur-active="${ab.is_active}">${ab.is_active ? "Mark Lost" : "Restore"}</button>
                    <button type="button" class="icon-btn icon-btn--danger" data-del-ab="${ab.id}" title="Delete ability">${icon("trash")}</button>
                  </div>
                </div>
                ${ab.description ? `<p style="font-size:0.87rem;color:var(--text-secondary);margin-top:6px;">${escapeHtml(ab.description)}</p>` : ""}
                <div class="metric-chips" style="margin-top:8px;">
                  ${ab.power_source ? `<span class="metric-chip">Source: ${escapeHtml(ab.power_source)}</span>` : ""}
                  ${ab.current_mastery ? `<span class="metric-chip">Mastery: ${escapeHtml(ab.current_mastery)}</span>` : ""}
                  ${ab.limitations ? `<span class="metric-chip">Limits: ${escapeHtml(ab.limitations)}</span>` : ""}
                  ${ab.weaknesses ? `<span class="metric-chip">Weakness: ${escapeHtml(ab.weaknesses)}</span>` : ""}
                </div>
              </div>
            `).join("") : `<span class="field__hint">No abilities added yet.</span>`}
          </div>
          <form id="ability-add-form" class="form-grid" style="border-top:1px solid var(--border-subtle);padding-top:14px;">
            <h4 class="panel__title" style="font-size:0.95rem;">Add Ability</h4>
            <div class="form-row">
              <div class="field"><label class="field__label">Ability Name *</label><input name="name" class="input" required /></div>
              <div class="field"><label class="field__label">Category</label><input name="category" class="input" placeholder="e.g., Psychic, Kinetic, Tech" /></div>
            </div>
            <div class="form-row">
              <div class="field"><label class="field__label">Power Source</label><input name="power_source" class="input" /></div>
              <div class="field"><label class="field__label">Current Mastery</label><input name="current_mastery" class="input" placeholder="e.g., Novice, Adept, Master" /></div>
            </div>
            <div class="field"><label class="field__label">Description</label><textarea name="description" class="textarea" style="min-height:66px;"></textarea></div>
            <div class="form-row">
              <div class="field"><label class="field__label">Strengths</label><input name="strengths" class="input" /></div>
              <div class="field"><label class="field__label">Limitations</label><input name="limitations" class="input" /></div>
            </div>
            <div class="form-row">
              <div class="field"><label class="field__label">Weaknesses</label><input name="weaknesses" class="input" /></div>
              <div class="field"><label class="field__label">Restrictions</label><input name="restrictions" class="input" /></div>
            </div>
            <div class="form-row">
              <div class="field"><label class="field__label">Known Applications</label><input name="known_applications" class="input" /></div>
              <div class="field"><label class="field__label">Acquisition Method</label><input name="acquisition_method" class="input" /></div>
            </div>
            <div class="action-row"><button type="submit" class="btn btn--primary btn--sm">Add Ability</button></div>
          </form>
        </section>

        <section class="panel panel__body--padded">
          <h3 class="panel__title" style="margin-bottom:10px;">Conventional &amp; Custom Skills (${ch.skills.length})</h3>
          <div class="tag-row" style="margin-bottom:14px;">
            ${ch.skills.length ? ch.skills.map((s) => `<span class="badge badge--novel">${escapeHtml(s.category)}: ${escapeHtml(s.name)}${s.proficiency ? ` (${escapeHtml(s.proficiency)})` : ""} <button type="button" data-del-skill="${s.id}" style="border:none;background:none;color:inherit;padding-left:4px;font-weight:700;">&times;</button></span>`).join("") : `<span class="field__hint">No skills recorded yet.</span>`}
          </div>
          <form id="skill-add-form" class="toolbar">
            <select name="category" class="select">${SKILL_CATEGORIES.map((sc) => `<option value="${sc}">${sc}</option>`).join("")}</select>
            <input name="name" class="input" placeholder="Skill name..." style="flex:1;" required />
            <input name="proficiency" class="input" placeholder="Proficiency (optional)" style="max-width:170px;" />
            <button type="submit" class="btn btn--secondary btn--sm">Add Skill</button>
          </form>
        </section>
      </div>
    `;
  } else if (tab === "dialogue") {
    const dp = ch.dialogue_profile;
    tabContent = `
      <div class="stack">
        <form id="char-dialogue-form" class="panel panel__body--padded form-grid">
          <h3 class="panel__title">Dialogue &amp; Communication Style</h3>
          <div class="form-row">
            <div class="field"><label class="field__label">General Speaking Style</label><input name="speaking_style" class="input" value="${escapeHtml(dp.speaking_style)}" /></div>
            <div class="field"><label class="field__label">Tone</label><input name="tone" class="input" value="${escapeHtml(dp.tone)}" /></div>
          </div>
          <div class="form-row">
            <div class="field"><label class="field__label">Vocabulary Complexity</label><input name="vocabulary_complexity" class="input" value="${escapeHtml(dp.vocabulary_complexity)}" /></div>
            <div class="field"><label class="field__label">Sentence Length</label><input name="sentence_length" class="input" value="${escapeHtml(dp.sentence_length)}" /></div>
          </div>
          <div class="form-row">
            <div class="field"><label class="field__label">Accent / Dialect</label><input name="accent_dialect" class="input" value="${escapeHtml(dp.accent_dialect)}" /></div>
            <div class="field"><label class="field__label">Humour Style</label><input name="humour_style" class="input" value="${escapeHtml(dp.humour_style)}" /></div>
          </div>
          <div class="form-row">
            <div class="field"><label class="field__label">Common Expressions (comma-separated)</label><input name="common_expressions" class="input" value="${escapeHtml(listToCsv(dp.common_expressions))}" /></div>
            <div class="field"><label class="field__label">Speech Habits (comma-separated)</label><input name="speech_habits" class="input" value="${escapeHtml(listToCsv(dp.speech_habits))}" /></div>
          </div>
          <div class="form-row">
            <div class="field"><label class="field__label">Frequently Used Words / Phrases</label><input name="frequent_phrases" class="input" value="${escapeHtml(listToCsv(dp.frequent_phrases))}" /></div>
            <div class="field"><label class="field__label">Words / Expressions Avoided</label><input name="avoided_phrases" class="input" value="${escapeHtml(listToCsv(dp.avoided_phrases))}" /></div>
          </div>
          <div class="form-row">
            <div class="field"><label class="field__label">Behaviour During Arguments</label><textarea name="argument_behaviour" class="textarea" style="min-height:66px;">${escapeHtml(dp.argument_behaviour)}</textarea></div>
            <div class="field"><label class="field__label">Behaviour in Emotional Conversations</label><textarea name="emotional_conversation_behaviour" class="textarea" style="min-height:66px;">${escapeHtml(dp.emotional_conversation_behaviour)}</textarea></div>
          </div>
          <div class="form-row">
            <div class="field"><label class="field__label">Behaviour When Lying</label><textarea name="lying_behaviour" class="textarea" style="min-height:66px;">${escapeHtml(dp.lying_behaviour)}</textarea></div>
            <div class="field"><label class="field__label">Speaking to Authority</label><textarea name="authority_speech_behaviour" class="textarea" style="min-height:66px;">${escapeHtml(dp.authority_speech_behaviour)}</textarea></div>
          </div>
          <div class="field"><label class="field__label">Speaking to Friends</label><textarea name="friend_speech_behaviour" class="textarea" style="min-height:66px;">${escapeHtml(dp.friend_speech_behaviour)}</textarea></div>
          <div class="action-row"><button type="submit" class="btn btn--primary btn--sm">${icon("check")} <span>Save Dialogue Style</span></button></div>
        </form>

        <section class="panel panel__body--padded">
          <h3 class="panel__title" style="margin-bottom:6px;">Author Dialogue Samples (${ch.dialogue_samples.length})</h3>
          <div class="callout callout--info" style="margin-bottom:14px;">
            ${icon("info")}
            <div>Stored as <strong>non-canon reference material</strong> for future AI writing assistance — never automatically treated as established story canon.</div>
          </div>
          <div class="stack" style="gap:10px;margin-bottom:16px;">
            ${ch.dialogue_samples.length ? ch.dialogue_samples.map((ds) => `
              <div class="quote-card">
                <div class="quote-card__text">"${escapeHtml(ds.sample_text)}"</div>
                <div class="section-bar">
                  <div class="action-row" style="gap:6px;font-size:0.78rem;color:var(--text-muted);">
                    ${ds.context_label ? `<span><strong>Context:</strong> ${escapeHtml(ds.context_label)}</span>` : ""}
                    <span class="badge badge--warning">Reference Only</span>
                    ${ds.tone_notes ? `<span>· ${escapeHtml(ds.tone_notes)}</span>` : ""}
                  </div>
                  <button type="button" class="icon-btn icon-btn--danger" data-del-sample="${ds.id}" title="Delete sample">${icon("trash")}</button>
                </div>
              </div>
            `).join("") : `<span class="field__hint">No dialogue samples added yet.</span>`}
          </div>
          <form id="sample-add-form" class="form-grid" style="border-top:1px solid var(--border-subtle);padding-top:14px;">
            <div class="form-row">
              <div class="field"><label class="field__label">Context Label</label><input name="context_label" class="input" placeholder="e.g., Confronting a rival" /></div>
              <div class="field"><label class="field__label">Tone Notes</label><input name="tone_notes" class="input" placeholder="e.g., Quiet, dry, measured" /></div>
            </div>
            <div class="field"><label class="field__label">Example Dialogue *</label><textarea name="sample_text" class="textarea" required placeholder="Write a sample line or short exchange..."></textarea></div>
            <div class="action-row"><button type="submit" class="btn btn--secondary btn--sm">Add Reference Sample</button></div>
          </form>
        </section>
      </div>
    `;
  } else if (tab === "goals") {
    const g = ch.goals;
    tabContent = `
      <form id="char-goals-form" class="panel panel__body--padded form-grid">
        <h3 class="panel__title">Goals &amp; Motivations</h3>
        <div class="field"><label class="field__label">Primary Goal</label><textarea name="primary_goal" class="textarea" style="min-height:70px;">${escapeHtml(g.primary_goal)}</textarea></div>
        <div class="field"><label class="field__label">Secondary Goals (comma-separated)</label><input name="secondary_goals" class="input" value="${escapeHtml(listToCsv(g.secondary_goals))}" /></div>
        <div class="form-row">
          <div class="field"><label class="field__label">Long-Term Ambitions</label><textarea name="long_term_ambitions" class="textarea">${escapeHtml(g.long_term_ambitions)}</textarea></div>
          <div class="field"><label class="field__label">Short-Term Objectives</label><textarea name="short_term_objectives" class="textarea">${escapeHtml(g.short_term_objectives)}</textarea></div>
        </div>
        <div class="field"><label class="field__label">Personal Mission</label><textarea name="personal_mission" class="textarea">${escapeHtml(g.personal_mission)}</textarea></div>
        <div class="form-row">
          <div class="field"><label class="field__label">What the Character Wants</label><textarea name="wants" class="textarea">${escapeHtml(g.wants)}</textarea></div>
          <div class="field"><label class="field__label">What the Character Needs</label><textarea name="needs" class="textarea">${escapeHtml(g.needs)}</textarea></div>
        </div>
        <div class="form-row">
          <div class="field"><label class="field__label">Obstacles</label><textarea name="obstacles" class="textarea">${escapeHtml(g.obstacles)}</textarea></div>
          <div class="field"><label class="field__label">What They Are Willing to Sacrifice</label><textarea name="willing_to_sacrifice" class="textarea">${escapeHtml(g.willing_to_sacrifice)}</textarea></div>
        </div>
        <div class="action-row"><button type="submit" class="btn btn--primary btn--sm">${icon("check")} <span>Save Goals &amp; Motivations</span></button></div>
      </form>
    `;
  } else if (tab === "development") {
    tabContent = `
      <div class="stack">
        <section class="panel panel__body--padded">
          <h3 class="panel__title" style="margin-bottom:6px;">Character Development History (${ch.developments.length})</h3>
          <p class="panel__subtitle" style="margin-bottom:14px;">Preserves original baseline data while tracking every evolution, injury, revelation, and milestone across stories. (Full timeline engine arrives in V0.7.)</p>
          <div class="dev-timeline" style="margin-bottom:20px;">
            ${ch.developments.length ? ch.developments.map((d) => `
              <div class="dev-entry">
                <div class="section-bar">
                  <div class="action-row" style="gap:7px;">
                    <span class="badge badge--series">${escapeHtml(d.entry_type)}</span>
                    <span class="metric-chip">${escapeHtml(d.state_layer)}</span>
                    <span class="metric-chip">${escapeHtml(d.canon_status)}</span>
                    <strong>${escapeHtml(d.title)}</strong>
                  </div>
                  <button type="button" class="icon-btn icon-btn--danger" data-del-dev="${d.id}" title="Delete entry">${icon("trash")}</button>
                </div>
                ${d.description ? `<p style="font-size:0.88rem;color:var(--text-secondary);margin-top:8px;white-space:pre-wrap;">${escapeHtml(d.description)}</p>` : ""}
                <div class="metric-chips" style="margin-top:8px;">
                  ${d.timeline_reference ? `<span class="metric-chip">When: ${escapeHtml(d.timeline_reference)}</span>` : ""}
                  ${d.universe_name ? `<span class="metric-chip">${escapeHtml(d.universe_name)}</span>` : ""}
                  ${d.series_name ? `<span class="metric-chip">${escapeHtml(d.series_name)}</span>` : ""}
                  ${d.project_title ? `<span class="metric-chip">${escapeHtml(d.project_title)}</span>` : ""}
                  ${d.part_title ? `<span class="metric-chip">${escapeHtml(d.part_title)}</span>` : ""}
                  <span class="metric-chip">Logged ${formatRelativeTime(d.created_at)}</span>
                </div>
              </div>
            `).join("") : `<span class="field__hint">No development history entries logged yet.</span>`}
          </div>

          <form id="dev-add-form" class="form-grid" style="border-top:1px solid var(--border-subtle);padding-top:14px;">
            <h4 class="panel__title" style="font-size:0.95rem;">Record Development Entry</h4>
            <div class="form-row">
              <div class="field"><label class="field__label">Title *</label><input name="title" class="input" required placeholder="e.g., Lost left arm during orbital breach" /></div>
              <div class="field"><label class="field__label">Entry Type</label><select name="entry_type" class="select">${DEV_TYPES.map((t) => `<option value="${t}">${t}</option>`).join("")}</select></div>
            </div>
            <div class="form-row">
              <div class="field"><label class="field__label">State Layer</label><select name="state_layer" class="select"><option value="Historical">Historical</option><option value="Current">Current</option><option value="Original">Original</option></select></div>
              <div class="field"><label class="field__label">Date / Timeline Reference (optional)</label><input name="timeline_reference" class="input" placeholder="e.g., Year 412 AC / End of Act II" /></div>
            </div>
            <div class="form-row">
              <div class="field">
                <label class="field__label">Book / Project (optional)</label>
                <select name="project_id" class="select">
                  <option value="">— None —</option>
                  ${projects.map((p) => `<option value="${p.id}">${escapeHtml(p.title)}</option>`).join("")}
                </select>
              </div>
              <div class="field">
                <label class="field__label">Series (optional)</label>
                <select name="series_id" class="select">
                  <option value="">— None —</option>
                  ${seriesList.map((s) => `<option value="${s.id}">${escapeHtml(s.name)}</option>`).join("")}
                </select>
              </div>
            </div>
            <div class="form-row">
              <div class="field">
                <label class="field__label">Part (optional)</label>
                <select name="part_id" class="select">
                  <option value="">— None —</option>
                  ${partsList.map((pt) => `<option value="${pt.id}">Part ${pt.part_number}: ${escapeHtml(pt.title)} (${escapeHtml(pt.project_title || "")})</option>`).join("")}
                </select>
              </div>
              <div class="field">
                <label class="field__label">Canon Certainty</label>
                <select name="canon_status" class="select">${CANON_STATUSES.map((cn) => `<option value="${cn}">${cn}</option>`).join("")}</select>
              </div>
            </div>
            <div class="field"><label class="field__label">Description</label><textarea name="description" class="textarea"></textarea></div>
            <div class="action-row"><button type="submit" class="btn btn--primary btn--sm">Add Development Entry</button></div>
          </form>
        </section>
      </div>
    `;
  }

  container.innerHTML = `
    <div class="stack view-enter">
      ${renderBreadcrumb(crumbs)}

      <div class="section-bar">
        <button type="button" class="btn btn--ghost btn--sm" data-action="back-dir">${icon("arrowLeft")} <span>All Characters</span></button>
        <div class="action-row">
          <label class="btn btn--secondary btn--sm" for="char-detail-img-input">${icon("upload")} <span>${ch.profile_image_path ? "Change Portrait" : "Upload Portrait"}</span></label>
          <input id="char-detail-img-input" type="file" accept=".png,.jpg,.jpeg,.webp,.gif,image/*" hidden />
          ${ch.profile_image_path ? `<button type="button" class="btn btn--ghost btn--sm" id="char-remove-img-btn">Remove Portrait</button>` : ""}
          <button type="button" class="btn btn--danger btn--sm" id="char-delete-btn">${icon("trash")} <span>Delete</span></button>
        </div>
      </div>

      <section class="char-hero">
        <div class="char-hero__media">
          ${
            ch.profile_image_path
              ? `<img src="${escapeHtml(ch.profile_image_path)}" alt="${escapeHtml(ch.full_name)}" />`
              : `<div class="char-card__avatar" style="width:92px;height:92px;font-size:2.4rem;">${escapeHtml(charInitial(ch.full_name))}</div>`
          }
        </div>
        <div class="char-hero__body">
          <div>
            <div class="action-row" style="gap:7px;margin-bottom:8px;">
              <span class="badge badge--novel">${escapeHtml(ch.category)}</span>
              <span class="badge badge--series">${escapeHtml(ch.status)}</span>
              <span class="metric-chip">${escapeHtml(ch.importance)}</span>
              <span class="metric-chip">Canon: ${escapeHtml(ch.canon_status)}</span>
              <span class="metric-chip">ID #${ch.id}</span>
              ${ch.is_mystery ? `<span class="badge badge--warning">Mystery</span>` : ""}
            </div>
            <h2 class="universe-hero__title">${escapeHtml(ch.full_name)}</h2>
            ${ch.aliases.length ? `<div style="color:var(--accent-secondary);font-size:0.88rem;margin-bottom:6px;">${escapeHtml(ch.aliases.map((a) => a.value).join(" · "))}</div>` : ""}
            <p class="universe-hero__desc">${ch.short_description ? escapeHtml(ch.short_description) : "No short description added yet."}</p>
          </div>
          <div class="metric-chips">
            <span class="metric-chip">${ch.universe_name ? escapeHtml(ch.universe_name) : "Unassigned"}</span>
            ${ch.species ? `<span class="metric-chip">${escapeHtml(ch.species)}</span>` : ""}
            <span class="metric-chip">${ch.abilities.length} abilities</span>
            <span class="metric-chip">${ch.skills.length} skills</span>
            <span class="metric-chip">${ch.developments.length} dev entries</span>
            <span class="metric-chip">Created ${formatDateTime(ch.created_at)}</span>
          </div>
        </div>
      </section>

      <div class="char-tabs" role="tablist">
        ${CHAR_TABS.map((t) => `<button type="button" class="char-tabs__btn ${tab === t.id ? "is-active" : ""}" data-char-tab="${t.id}">${t.label}</button>`).join("")}
      </div>

      ${tabContent}
    </div>
  `;

  bindBreadcrumb(container, crumbs);
  container.querySelector('[data-action="back-dir"]').addEventListener("click", () => { cv.selectedCharacterId = null; onNavigate(); });
  container.querySelectorAll("[data-char-tab]").forEach((b) => {
    b.addEventListener("click", () => { cv.activeTab = b.dataset.charTab; refresh(); });
  });

  // Portrait upload/remove
  container.querySelector("#char-detail-img-input")?.addEventListener("change", async (e) => {
    const file = e.target.files?.[0];
    if (!file) return;
    try {
      await api.uploadCharacterImage(ch.id, file);
      showToast("Portrait updated.", "success");
      refresh();
    } catch (err) {
      showToast(err.message, "error");
    }
  });
  container.querySelector("#char-remove-img-btn")?.addEventListener("click", async () => {
    try {
      await api.removeCharacterImage(ch.id);
      showToast("Portrait removed.", "success");
      refresh();
    } catch (err) {
      showToast(err.message, "error");
    }
  });

  container.querySelector("#char-delete-btn").addEventListener("click", async () => {
    const ok = await confirmDialog({
      title: `Delete "${ch.full_name}"?`,
      message: `This will permanently delete <strong>${escapeHtml(ch.full_name)}</strong> along with ${ch.abilities.length} ability record(s), ${ch.developments.length} development entry(ies), and ${ch.associations.length} story link(s). Associated universes and books will NOT be deleted.`,
      confirmLabel: "Delete Character",
      danger: true,
    });
    if (!ok) return;
    try {
      const res = await api.deleteCharacter(ch.id);
      showToast(res.message, "success");
      cv.selectedCharacterId = null;
      onNavigate();
    } catch (err) {
      showToast(err.message, "error");
    }
  });

  // Tab-specific form bindings
  container.querySelector("#char-basic-form")?.addEventListener("submit", async (e) => {
    e.preventDefault();
    const fd = new FormData(e.target);
    const uniVal = fd.get("universe_id");
    const payload = {
      full_name: fd.get("full_name"),
      first_name: fd.get("first_name"),
      last_name: fd.get("last_name"),
      species: fd.get("species"),
      gender: fd.get("gender"),
      age: fd.get("age"),
      date_of_birth: fd.get("date_of_birth"),
      place_of_birth: fd.get("place_of_birth"),
      original_location: fd.get("original_location"),
      current_location: fd.get("current_location"),
      original_status: fd.get("original_status"),
      category: fd.get("category"),
      status: fd.get("status"),
      importance: fd.get("importance"),
      canon_status: fd.get("canon_status"),
      short_description: fd.get("short_description"),
      is_mystery: fd.get("is_mystery") === "on",
    };
    if (uniVal) payload.universe_id = Number(uniVal);
    else payload.unassign_universe = true;
    try {
      await api.updateCharacter(ch.id, payload);
      showToast("Basic information saved.", "success");
      refresh();
    } catch (err) {
      showToast(err.message, "error");
    }
  });

  container.querySelector("#alias-add-form")?.addEventListener("submit", async (e) => {
    e.preventDefault();
    const fd = new FormData(e.target);
    try {
      await api.addCharacterAlias(ch.id, { alias_type: fd.get("alias_type"), value: fd.get("value"), is_secret: fd.get("is_secret") === "on" });
      showToast("Alias added.", "success");
      refresh();
    } catch (err) {
      showToast(err.message, "error");
    }
  });
  container.querySelectorAll("[data-del-alias]").forEach((btn) => {
    btn.addEventListener("click", async () => {
      await api.deleteCharacterAlias(ch.id, Number(btn.dataset.delAlias));
      refresh();
    });
  });

  container.querySelector("#assoc-add-form")?.addEventListener("submit", async (e) => {
    e.preventDefault();
    const fd = new FormData(e.target);
    const pid = fd.get("project_id");
    const sid = fd.get("series_id");
    try {
      await api.addCharacterAssociation(ch.id, {
        project_id: pid ? Number(pid) : null,
        series_id: sid ? Number(sid) : null,
        role_note: fd.get("role_note") || "",
      });
      showToast("Linked character to story.", "success");
      refresh();
    } catch (err) {
      showToast(err.message, "error");
    }
  });
  container.querySelectorAll("[data-del-assoc]").forEach((btn) => {
    btn.addEventListener("click", async () => {
      await api.deleteCharacterAssociation(ch.id, Number(btn.dataset.delAssoc));
      refresh();
    });
  });

  container.querySelectorAll("[data-open-family-tree]").forEach((b) => {
    b.addEventListener("click", () => navigate("relationships", { relTab: "family-tree", familyCharId: Number(b.dataset.openFamilyTree), relId: null, bloodlineId: null }));
  });
  container.querySelectorAll("[data-open-rel-hub]").forEach((b) => {
    b.addEventListener("click", () => navigate("relationships", { relTab: "directory", relId: null, bloodlineId: null }));
  });
  container.querySelectorAll("[data-open-rel-detail]").forEach((b) => {
    b.addEventListener("click", () => navigate("relationships", { relId: Number(b.dataset.openRelDetail), bloodlineId: null }));
  });
  container.querySelectorAll("[data-open-bloodline-ref]").forEach((b) => {
    b.addEventListener("click", () => navigate("relationships", { bloodlineId: Number(b.dataset.openBloodlineRef), relId: null }));
  });
  container.querySelectorAll("[data-del-expr]").forEach((b) => {
    b.addEventListener("click", async () => {
      await api.deleteTraitExpression(Number(b.dataset.delExpr));
      showToast("Trait expression removed.", "success");
      refresh();
    });
  });
  container.querySelector("#char-trait-expr-form")?.addEventListener("submit", async (e) => {
    e.preventDefault();
    const fd = new FormData(e.target);
    try {
      await api.upsertTraitExpression(ch.id, {
        trait_id: Number(fd.get("trait_id")),
        expression_status: String(fd.get("expression_status") || "Expressed"),
      });
      showToast("Trait expression saved.", "success");
      refresh();
    } catch (err) {
      showToast(err.message, "error");
    }
  });

  container.querySelectorAll("[data-open-tl-view]").forEach((b) => {
    b.addEventListener("click", () => navigate("timeline", { timelineTab: "main", timelineCharId: String(b.dataset.openTlView), eventId: null }));
  });
  container.querySelector("#char-exp-time-form")?.addEventListener("submit", async (e) => {
    e.preventDefault();
    const fd = new FormData(e.target);
    try {
      await api.saveCharacterExperiencedTime(ch.id, {
        chronological_age_label: String(fd.get("chronological_age_label") || ""),
        subjective_age_label: String(fd.get("subjective_age_label") || ""),
        time_in_stasis: String(fd.get("time_in_stasis") || ""),
        time_in_other_dimensions: String(fd.get("time_in_other_dimensions") || ""),
      });
      showToast("Experienced time saved.", "success");
      refresh();
    } catch (err) {
      showToast(err.message, "error");
    }
  });
  container.querySelector("#char-appearance-form")?.addEventListener("submit", async (e) => {
    e.preventDefault();
    const fd = new FormData(e.target);
    const customNotes = String(fd.get("custom_notes_text") || "")
      .split("\n")
      .map((line) => line.trim())
      .filter(Boolean)
      .map((line) => {
        const idx = line.indexOf(":");
        if (idx === -1) return { label: line, value: "" };
        return { label: line.slice(0, idx).trim(), value: line.slice(idx + 1).trim() };
      });
    const payload = { custom_notes: customNotes };
    for (const [k, v] of fd.entries()) {
      if (k !== "custom_notes_text") payload[k] = v;
    }
    try {
      await api.saveCharacterSection(ch.id, "appearance", payload);
      showToast("Appearance saved.", "success");
    } catch (err) {
      showToast(err.message, "error");
    }
  });

  container.querySelector("#char-personality-form")?.addEventListener("submit", async (e) => {
    e.preventDefault();
    const fd = new FormData(e.target);
    const listKeys = [
      "primary_traits", "secondary_traits", "strengths", "weaknesses", "fears", "desires",
      "motivations", "ambitions", "beliefs", "values", "emotional_tendencies", "habits",
      "quirks", "likes", "dislikes", "insecurities", "internal_conflicts", "external_conflicts",
    ];
    const payload = {
      moral_alignment: fd.get("moral_alignment") || "",
      temperament: fd.get("temperament") || "",
      detailed_description: fd.get("detailed_description") || "",
    };
    listKeys.forEach((k) => { payload[k] = csvToList(fd.get(k)); });
    try {
      await api.saveCharacterSection(ch.id, "personality", payload);
      showToast("Personality saved.", "success");
    } catch (err) {
      showToast(err.message, "error");
    }
  });

  container.querySelector("#char-psychology-form")?.addEventListener("submit", async (e) => {
    e.preventDefault();
    const payload = Object.fromEntries(new FormData(e.target).entries());
    try {
      await api.saveCharacterSection(ch.id, "psychology", payload);
      showToast("Psychology saved.", "success");
    } catch (err) {
      showToast(err.message, "error");
    }
  });

  container.querySelector("#char-background-form")?.addEventListener("submit", async (e) => {
    e.preventDefault();
    const payload = Object.fromEntries(new FormData(e.target).entries());
    try {
      await api.saveCharacterSection(ch.id, "background", payload);
      showToast("Background saved.", "success");
    } catch (err) {
      showToast(err.message, "error");
    }
  });

  container.querySelector("#ability-add-form")?.addEventListener("submit", async (e) => {
    e.preventDefault();
    const payload = Object.fromEntries(new FormData(e.target).entries());
    try {
      await api.addCharacterAbility(ch.id, payload);
      showToast("Ability added.", "success");
      refresh();
    } catch (err) {
      showToast(err.message, "error");
    }
  });
  container.querySelectorAll("[data-toggle-ab]").forEach((btn) => {
    btn.addEventListener("click", async () => {
      const cur = btn.dataset.curActive === "true";
      await api.updateCharacterAbility(ch.id, Number(btn.dataset.toggleAb), { is_active: !cur });
      refresh();
    });
  });
  container.querySelectorAll("[data-del-ab]").forEach((btn) => {
    btn.addEventListener("click", async () => {
      await api.deleteCharacterAbility(ch.id, Number(btn.dataset.delAb));
      refresh();
    });
  });

  container.querySelector("#skill-add-form")?.addEventListener("submit", async (e) => {
    e.preventDefault();
    const payload = Object.fromEntries(new FormData(e.target).entries());
    try {
      await api.addCharacterSkill(ch.id, payload);
      showToast("Skill added.", "success");
      refresh();
    } catch (err) {
      showToast(err.message, "error");
    }
  });
  container.querySelectorAll("[data-del-skill]").forEach((btn) => {
    btn.addEventListener("click", async () => {
      await api.deleteCharacterSkill(ch.id, Number(btn.dataset.delSkill));
      refresh();
    });
  });

  container.querySelector("#char-dialogue-form")?.addEventListener("submit", async (e) => {
    e.preventDefault();
    const fd = new FormData(e.target);
    const listKeys = ["common_expressions", "speech_habits", "frequent_phrases", "avoided_phrases"];
    const payload = {};
    for (const [k, v] of fd.entries()) {
      payload[k] = listKeys.includes(k) ? csvToList(v) : v;
    }
    try {
      await api.saveCharacterSection(ch.id, "dialogue-profile", payload);
      showToast("Dialogue style saved.", "success");
    } catch (err) {
      showToast(err.message, "error");
    }
  });

  container.querySelector("#sample-add-form")?.addEventListener("submit", async (e) => {
    e.preventDefault();
    const payload = Object.fromEntries(new FormData(e.target).entries());
    payload.is_reference_only = true;
    try {
      await api.addDialogueSample(ch.id, payload);
      showToast("Dialogue sample saved (reference only).", "success");
      refresh();
    } catch (err) {
      showToast(err.message, "error");
    }
  });
  container.querySelectorAll("[data-del-sample]").forEach((btn) => {
    btn.addEventListener("click", async () => {
      await api.deleteDialogueSample(ch.id, Number(btn.dataset.delSample));
      refresh();
    });
  });

  container.querySelector("#char-goals-form")?.addEventListener("submit", async (e) => {
    e.preventDefault();
    const fd = new FormData(e.target);
    const payload = Object.fromEntries(fd.entries());
    payload.secondary_goals = csvToList(fd.get("secondary_goals"));
    try {
      await api.saveCharacterSection(ch.id, "goals", payload);
      showToast("Goals & motivations saved.", "success");
    } catch (err) {
      showToast(err.message, "error");
    }
  });

  container.querySelector("#dev-add-form")?.addEventListener("submit", async (e) => {
    e.preventDefault();
    const fd = new FormData(e.target);
    const pid = fd.get("project_id");
    const sid = fd.get("series_id");
    const ptid = fd.get("part_id");
    try {
      await api.addDevelopment(ch.id, {
        title: fd.get("title"),
        entry_type: fd.get("entry_type"),
        state_layer: fd.get("state_layer"),
        timeline_reference: fd.get("timeline_reference") || "",
        canon_status: fd.get("canon_status"),
        description: fd.get("description") || "",
        universe_id: ch.universe_id,
        series_id: sid ? Number(sid) : null,
        project_id: pid ? Number(pid) : null,
        part_id: ptid ? Number(ptid) : null,
      });
      showToast("Development entry recorded.", "success");
      refresh();
    } catch (err) {
      showToast(err.message, "error");
    }
  });
  container.querySelectorAll("[data-del-dev]").forEach((btn) => {
    btn.addEventListener("click", async () => {
      await api.deleteDevelopment(ch.id, Number(btn.dataset.delDev));
      refresh();
    });
  });
}
