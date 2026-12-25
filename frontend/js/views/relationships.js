/**
 * Storyverse V0.6 — Relationships & Bloodlines
 * Tabs: Directory (List + SVG Graph), Family Tree Builder, Bloodlines,
 * Inherited Traits, Search; plus full Relationship & Bloodline detail workspaces.
 */

import { api } from "../api.js";
import { navigate } from "../router.js";
import { state } from "../state.js";
import {
  confirmDialog,
  debounce,
  escapeHtml,
  formatDateTime,
  formatRelativeTime,
  icon,
  openModal,
  renderErrorState,
  renderLoading,
  showToast,
} from "../ui.js";

const REL_STATUSES = ["Active", "Former", "Broken", "Complicated", "Unknown", "Secret", "Other"];
const REL_CATS = ["Family", "Social", "Romantic", "Political", "Custom"];
const LINEAGE_KINDS = ["", "Biological", "Adoptive", "Step", "Guardian", "Disputed", "Unknown"];
const IMPORTANCE_LEVELS = ["Primary", "Major", "Secondary", "Minor", "Background"];
const BL_STATUSES = ["Active", "Declining", "Extinct", "Dormant", "Resurrected", "Transcended", "Unknown", "Other"];
const MEMBER_TYPES = ["Biological", "Adoptive", "Disputed", "Unknown", "Married-In", "Ritual/Bound"];
const EVENT_TYPES = ["Extinction", "Resurrection", "Merging", "Splitting", "Transformation", "Transcendence", "Restoration", "Rediscovery", "Other"];
const TRAIT_CATS = ["Physical", "Biological", "Ability", "Energy Compatibility", "Resistance", "Genetic Modification", "Ancestral Property", "Weakness", "Hereditary Condition", "Custom"];
const EXPR_STATES = ["Expressed", "Dormant", "Suppressed", "Altered", "Awakened", "Absent", "Unknown"];
const CANON_OPTS = ["Confirmed Canon", "Provisional Canon", "Unconfirmed", "Rumour", "Theory", "Disputed", "Deprecated", "Non-Canon"];

function slug(v) {
  return String(v || "").toLowerCase().replace(/[^a-z0-9]+/g, "-").replace(/^-|-$/g, "");
}

function charAvatar(c) {
  if (c?.profile_image_path) {
    return `<span class="rel-char-dot"><img src="${escapeHtml(c.profile_image_path)}" alt="" /></span>`;
  }
  const ch = (c?.full_name || "?").trim()[0]?.toUpperCase() || "?";
  return `<span class="rel-char-dot">${escapeHtml(ch)}</span>`;
}

function relStatusBadge(status) {
  return `<span class="badge rel-status-${slug(status)}">${escapeHtml(status || "Active")}</span>`;
}

function blStatusBadge(status) {
  return `<span class="badge bl-status-${slug(status)}">${escapeHtml(status || "Active")}</span>`;
}

async function fetchCommonRefs() {
  const [charRes, universes, relTypes, projects, loreRes] = await Promise.all([
    api.listCharacters({ limit: 200, sort: "name_asc" }),
    api.listUniverses({ sort: "name_asc" }),
    api.listRelationshipTypes(),
    api.listProjects({ sort: "title_asc" }),
    api.listLore({ limit: 200, sort: "name_asc" }),
  ]);
  return {
    characters: charRes.items || [],
    universes: universes || [],
    relTypes: relTypes || [],
    projects: projects || [],
    loreItems: loreRes.items || [],
  };
}

export async function openCreateRelationshipModal({ defaultSourceId = null, defaultCategory = "", onSaved } = {}) {
  let refs;
  try {
    refs = await fetchCommonRefs();
  } catch (err) {
    showToast(err.message, "error");
    return;
  }
  if (refs.characters.length < 2) {
    showToast("Create at least two characters in Character Studio before linking a relationship.", "info");
    return;
  }
  const charOpts = (selectedId) =>
    refs.characters.map((c) => `<option value="${c.id}" ${String(selectedId) === String(c.id) ? "selected" : ""}>${escapeHtml(c.full_name)}</option>`).join("");
  const typeOpts = refs.relTypes
    .filter((t) => !defaultCategory || t.category === defaultCategory)
    .map((t) => `<option value="${escapeHtml(t.name)}" data-rev="${escapeHtml(t.reverse_name)}" data-cat="${escapeHtml(t.category)}" data-bidir="${t.is_bidirectional}">${escapeHtml(t.name)} (${escapeHtml(t.category)}${t.is_bidirectional ? " · Mutual" : ` → ${escapeHtml(t.reverse_name)}`})</option>`)
    .join("");

  const { close, overlay } = openModal({
    title: "Create Character Relationship",
    subtitle: "Stored once with automatic reverse label lookup and circular-ancestry safety.",
    size: "lg",
    bodyHtml: `
      <form id="rel-create-form" class="form-grid">
        <div class="form-row">
          <div class="field">
            <label class="field__label">First Character (Source) *</label>
            <select name="source_character_id" class="select" required>${charOpts(defaultSourceId)}</select>
          </div>
          <div class="field">
            <label class="field__label">Second Character (Target) *</label>
            <select name="target_character_id" class="select" required>${charOpts(refs.characters.find((c) => c.id !== Number(defaultSourceId))?.id)}</select>
          </div>
        </div>
        <div class="form-row">
          <div class="field">
            <label class="field__label">Relationship Type *</label>
            <select name="relationship_type" id="rel-type-sel" class="select">${typeOpts}</select>
          </div>
          <div class="field">
            <label class="field__label">Reverse Label (from Target's perspective)</label>
            <input name="reverse_label" id="rel-rev-input" class="input" placeholder="e.g. Child, Student, Subordinate" />
          </div>
        </div>
        <div class="form-row">
          <div class="field">
            <label class="field__label">Lineage Kind (for Family links)</label>
            <select name="lineage_kind" class="select">
              ${LINEAGE_KINDS.map((k) => `<option value="${k}">${k || "— Not specified —"}</option>`).join("")}
            </select>
          </div>
          <div class="field">
            <label class="field__label">Status</label>
            <select name="status" class="select">${REL_STATUSES.map((s) => `<option value="${s}">${s}</option>`).join("")}</select>
          </div>
        </div>
        <div class="form-row">
          <div class="field">
            <label class="field__label">Importance</label>
            <select name="importance" class="select">${IMPORTANCE_LEVELS.map((i) => `<option value="${i}" ${i === "Secondary" ? "selected" : ""}>${i}</option>`).join("")}</select>
          </div>
          <div class="field">
            <label class="field__label">Canon Status</label>
            <select name="canon_status" class="select">${CANON_OPTS.map((c) => `<option value="${c}">${c}</option>`).join("")}</select>
          </div>
        </div>
        <div class="form-row">
          <div class="field"><label class="field__label">Start Reference (optional)</label><input name="start_ref" class="input" placeholder="e.g. Year 204 / Book 1" /></div>
          <div class="field"><label class="field__label">End Reference (optional)</label><input name="end_ref" class="input" placeholder="Leave blank if ongoing" /></div>
        </div>
        <div class="form-row">
          <div class="field">
            <label class="field__label">Directionality</label>
            <label style="display:flex;align-items:center;gap:8px;font-size:0.88rem;padding-top:8px;">
              <input type="checkbox" name="is_mutual" id="rel-mutual-chk" /> Mutual / Bidirectional
            </label>
          </div>
          <div class="field">
            <label class="field__label">Associated Faction / Lore (optional)</label>
            <select name="faction_lore_id" class="select">
              <option value="">None</option>
              ${refs.loreItems.map((l) => `<option value="${l.id}">${escapeHtml(l.name)} (${escapeHtml(l.category)})</option>`).join("")}
            </select>
          </div>
        </div>
        <div class="field"><label class="field__label">Description</label><textarea name="description" class="textarea" rows="3" placeholder="How are these characters connected?"></textarea></div>
        <div class="field"><label class="field__label">Author Notes</label><textarea name="notes" class="textarea" rows="2"></textarea></div>
        <div class="modal__footer">
          <button type="button" class="btn btn--ghost" data-modal-cancel>Cancel</button>
          <button type="submit" class="btn btn--primary">Create Relationship</button>
        </div>
      </form>
    `,
  });

  const sel = overlay.querySelector("#rel-type-sel");
  const revIn = overlay.querySelector("#rel-rev-input");
  const mutChk = overlay.querySelector("#rel-mutual-chk");
  const syncType = () => {
    const opt = sel.selectedOptions[0];
    if (!opt) return;
    revIn.value = opt.dataset.rev || "";
    mutChk.checked = opt.dataset.bidir === "true";
  };
  sel.addEventListener("change", syncType);
  syncType();
  overlay.querySelector("[data-modal-cancel]").addEventListener("click", close);
  overlay.querySelector("#rel-create-form").addEventListener("submit", async (e) => {
    e.preventDefault();
    const fd = new FormData(e.target);
    const opt = sel.selectedOptions[0];
    try {
      const created = await api.createRelationship({
        source_character_id: Number(fd.get("source_character_id")),
        target_character_id: Number(fd.get("target_character_id")),
        relationship_type: String(fd.get("relationship_type") || ""),
        reverse_label: String(fd.get("reverse_label") || ""),
        category: opt?.dataset?.cat || "Social",
        is_mutual: mutChk.checked,
        lineage_kind: String(fd.get("lineage_kind") || ""),
        status: String(fd.get("status") || "Active"),
        importance: String(fd.get("importance") || "Secondary"),
        canon_status: String(fd.get("canon_status") || "Confirmed Canon"),
        start_ref: String(fd.get("start_ref") || ""),
        end_ref: String(fd.get("end_ref") || ""),
        faction_lore_id: fd.get("faction_lore_id") ? Number(fd.get("faction_lore_id")) : null,
        description: String(fd.get("description") || ""),
        notes: String(fd.get("notes") || ""),
      });
      close();
      showToast("Relationship created.", "success");
      onSaved?.(created);
    } catch (err) {
      showToast(err.message, "error");
    }
  });
}

function openCustomTypeModal(onSaved) {
  const { close, overlay } = openModal({
    title: "Add Custom Relationship Type",
    subtitle: "Define directed or bidirectional connection labels for any universe.",
    bodyHtml: `
      <form id="rel-type-form" class="form-grid">
        <div class="form-row">
          <div class="field"><label class="field__label">Type Name *</label><input name="name" class="input" required placeholder="e.g. Soul-Bonded, Oath-Brother" /></div>
          <div class="field"><label class="field__label">Reverse Name *</label><input name="reverse_name" class="input" required placeholder="e.g. Soul-Bonded, Liege" /></div>
        </div>
        <div class="form-row">
          <div class="field">
            <label class="field__label">Category</label>
            <select name="category" class="select">${REL_CATS.map((c) => `<option value="${c}">${c}</option>`).join("")}</select>
          </div>
          <div class="field" style="padding-top:24px;display:flex;gap:14px;">
            <label style="display:flex;align-items:center;gap:6px;font-size:0.86rem;"><input type="checkbox" name="is_bidirectional" checked /> Mutual</label>
            <label style="display:flex;align-items:center;gap:6px;font-size:0.86rem;"><input type="checkbox" name="is_ancestry" /> Ancestry link</label>
          </div>
        </div>
        <div class="modal__footer">
          <button type="button" class="btn btn--ghost" data-modal-cancel>Cancel</button>
          <button type="submit" class="btn btn--primary">Save Type</button>
        </div>
      </form>
    `,
  });
  overlay.querySelector("[data-modal-cancel]").addEventListener("click", close);
  overlay.querySelector("#rel-type-form").addEventListener("submit", async (e) => {
    e.preventDefault();
    const fd = new FormData(e.target);
    try {
      await api.createRelationshipType({
        name: String(fd.get("name") || ""),
        reverse_name: String(fd.get("reverse_name") || ""),
        category: String(fd.get("category") || "Custom"),
        is_bidirectional: fd.get("is_bidirectional") === "on",
        is_ancestry: fd.get("is_ancestry") === "on",
      });
      close();
      showToast("Custom relationship type saved.", "success");
      onSaved?.();
    } catch (err) {
      showToast(err.message, "error");
    }
  });
}

export async function openCreateBloodlineModal(onSaved) {
  let universes = [];
  let chars = [];
  let locs = [];
  let civs = [];
  let species = [];
  try {
    [universes, { items: chars }, locs, civs, species] = await Promise.all([
      api.listUniverses({ sort: "name_asc" }),
      api.listCharacters({ limit: 200, sort: "name_asc" }),
      api.listLocations({}),
      api.listCivilizations({}),
      api.listSpecies({}),
    ]);
  } catch (err) {
    showToast(err.message, "error");
    return;
  }
  const { close, overlay } = openModal({
    title: "Create Bloodline / Lineage",
    subtitle: "Track dynasties, royal houses, ancestral lines, extinct or transcended lineages.",
    size: "lg",
    bodyHtml: `
      <form id="bl-create-form" class="form-grid">
        <div class="form-row">
          <div class="field"><label class="field__label">Bloodline Name *</label><input name="name" class="input" required placeholder="e.g. House Aetheris" /></div>
          <div class="field"><label class="field__label">Alternative Names</label><input name="alt_names" class="input" placeholder="Comma-separated" /></div>
        </div>
        <div class="form-row">
          <div class="field"><label class="field__label">Universe</label><select name="universe_id" class="select"><option value="">Unassigned</option>${universes.map((u) => `<option value="${u.id}">${escapeHtml(u.name)}</option>`).join("")}</select></div>
          <div class="field"><label class="field__label">Status</label><select name="status" class="select">${BL_STATUSES.map((s) => `<option value="${s}">${s}</option>`).join("")}</select></div>
        </div>
        <div class="form-row">
          <div class="field"><label class="field__label">Founding Ancestor</label><select name="founding_ancestor_id" class="select"><option value="">Unknown / Unset</option>${chars.map((c) => `<option value="${c.id}">${escapeHtml(c.full_name)}</option>`).join("")}</select></div>
          <div class="field"><label class="field__label">Primary Ancestral Location</label><select name="primary_location_id" class="select"><option value="">None</option>${locs.map((l) => `<option value="${l.id}">${escapeHtml(l.name)} (${escapeHtml(l.location_type)})</option>`).join("")}</select></div>
        </div>
        <div class="form-row">
          <div class="field"><label class="field__label">Civilization</label><select name="civilization_id" class="select"><option value="">None</option>${civs.map((c) => `<option value="${c.id}">${escapeHtml(c.name)}</option>`).join("")}</select></div>
          <div class="field"><label class="field__label">Species</label><select name="species_id" class="select"><option value="">None</option>${species.map((s) => `<option value="${s.id}">${escapeHtml(s.name)}</option>`).join("")}</select></div>
        </div>
        <div class="field"><label class="field__label">Origin</label><textarea name="origin" class="textarea" rows="2"></textarea></div>
        <div class="field"><label class="field__label">Description</label><textarea name="description" class="textarea" rows="3"></textarea></div>
        <div class="modal__footer">
          <button type="button" class="btn btn--ghost" data-modal-cancel>Cancel</button>
          <button type="submit" class="btn btn--primary">Create Bloodline</button>
        </div>
      </form>
    `,
  });
  overlay.querySelector("[data-modal-cancel]").addEventListener("click", close);
  overlay.querySelector("#bl-create-form").addEventListener("submit", async (e) => {
    e.preventDefault();
    const fd = new FormData(e.target);
    try {
      const created = await api.createBloodline({
        name: String(fd.get("name") || ""),
        alt_names: String(fd.get("alt_names") || ""),
        universe_id: fd.get("universe_id") ? Number(fd.get("universe_id")) : null,
        status: String(fd.get("status") || "Active"),
        founding_ancestor_id: fd.get("founding_ancestor_id") ? Number(fd.get("founding_ancestor_id")) : null,
        primary_location_id: fd.get("primary_location_id") ? Number(fd.get("primary_location_id")) : null,
        civilization_id: fd.get("civilization_id") ? Number(fd.get("civilization_id")) : null,
        species_id: fd.get("species_id") ? Number(fd.get("species_id")) : null,
        origin: String(fd.get("origin") || ""),
        description: String(fd.get("description") || ""),
      });
      close();
      showToast("Bloodline created.", "success");
      onSaved?.(created);
    } catch (err) {
      showToast(err.message, "error");
    }
  });
}

function renderRelationshipGraphSvg(items) {
  if (!items.length) return `<p class="field__hint" style="padding:24px;">No relationships to plot in graph view.</p>`;
  const nodesMap = new Map();
  items.forEach((r) => {
    nodesMap.set(r.source_character.id, r.source_character);
    nodesMap.set(r.target_character.id, r.target_character);
  });
  const nodes = Array.from(nodesMap.values()).slice(0, 28);
  const pos = new Map();
  const cx = 390, cy = 220, rad = Math.min(165, 95 + nodes.length * 6);
  nodes.forEach((n, idx) => {
    const angle = (Math.PI * 2 * idx) / nodes.length - Math.PI / 2;
    pos.set(n.id, { x: cx + rad * Math.cos(angle), y: cy + rad * Math.sin(angle) });
  });
  const edgesSvg = items
    .filter((r) => pos.has(r.source_character.id) && pos.has(r.target_character.id))
    .map((r) => {
      const a = pos.get(r.source_character.id);
      const b = pos.get(r.target_character.id);
      const mx = (a.x + b.x) / 2, my = (a.y + b.y) / 2;
      const stroke = r.category === "Family" ? "#38bdf8" : r.category === "Romantic" ? "#f472b6" : r.category === "Political" ? "#fbbf24" : "#a78bfa";
      return `<line x1="${a.x.toFixed(1)}" y1="${a.y.toFixed(1)}" x2="${b.x.toFixed(1)}" y2="${b.y.toFixed(1)}" stroke="${stroke}" stroke-opacity="0.6" stroke-width="1.8" ${r.is_mutual ? "" : 'stroke-dasharray="5,3"'} />
        <text x="${mx.toFixed(1)}" y="${(my - 4).toFixed(1)}" text-anchor="middle" fill="#cbd5e1" font-size="10">${escapeHtml(r.relationship_type)}</text>`;
    })
    .join("");
  const nodesSvg = nodes
    .map((n) => {
      const p = pos.get(n.id);
      return `<g data-graph-char="${n.id}" style="cursor:pointer;">
        <circle cx="${p.x.toFixed(1)}" cy="${p.y.toFixed(1)}" r="20" fill="#1e1b4b" stroke="#a78bfa" stroke-width="2" />
        <text x="${p.x.toFixed(1)}" y="${(p.y + 4).toFixed(1)}" text-anchor="middle" fill="#fff" font-size="11" font-weight="700">${escapeHtml((n.full_name || "?").slice(0, 2).toUpperCase())}</text>
        <text x="${p.x.toFixed(1)}" y="${(p.y + 34).toFixed(1)}" text-anchor="middle" fill="#e2e8f0" font-size="11">${escapeHtml(n.full_name.slice(0, 18))}</text>
      </g>`;
    })
    .join("");
  return `<div class="graph-svg-wrap"><svg viewBox="0 0 780 440" role="img" aria-label="Character relationship graph">${edgesSvg}${nodesSvg}</svg></div>
    <p class="field__hint" style="margin-top:8px;">Solid lines = mutual relationships · Dashed lines = directed relationships · Blue = Family · Violet = Social · Pink = Romantic · Amber = Political. Click any node to open its Character Studio profile.</p>`;
}

export async function renderRelationshipsView(container) {
  const rv = state.relationshipsView;
  const rerun = () => {
    if (document.body.contains(container)) renderRelationshipsView(container);
  };

  if (rv.selectedRelId) {
    await renderRelationshipDetail(container, rv.selectedRelId, rerun);
    return;
  }
  if (rv.selectedBloodlineId) {
    await renderBloodlineDetail(container, rv.selectedBloodlineId, rerun);
    return;
  }

  renderLoading(container, "Loading Relationships & Bloodlines...");

  const navTabs = `
    <div class="section-bar" style="flex-wrap:wrap;gap:12px;">
      <div class="segmented" style="flex-wrap:wrap;">
        <button type="button" class="segmented__btn ${rv.tab === "directory" ? "is-active" : ""}" data-rel-tab="directory">Directory</button>
        <button type="button" class="segmented__btn ${rv.tab === "family-tree" ? "is-active" : ""}" data-rel-tab="family-tree">Family Tree</button>
        <button type="button" class="segmented__btn ${rv.tab === "bloodlines" ? "is-active" : ""}" data-rel-tab="bloodlines">Bloodlines</button>
        <button type="button" class="segmented__btn ${rv.tab === "traits" ? "is-active" : ""}" data-rel-tab="traits">Inherited Traits</button>
        <button type="button" class="segmented__btn ${rv.tab === "search" ? "is-active" : ""}" data-rel-tab="search">Search</button>
      </div>
      <div class="action-row">
        <button type="button" class="btn btn--ghost btn--sm" data-action="new-rel-type">${icon("plus")} <span>Custom Type</span></button>
        <button type="button" class="btn btn--secondary btn--sm" data-action="new-bloodline">${icon("tree")} <span>New Bloodline</span></button>
        <button type="button" class="btn btn--primary btn--sm" data-action="new-rel">${icon("network")} <span>New Relationship</span></button>
      </div>
    </div>
  `;

  let bodyHtml = "";
  let bindTab = () => {};

  try {
    if (rv.tab === "directory") {
      const [listRes, universes] = await Promise.all([
        api.listRelationships({ search: rv.search, universeId: rv.universeId, category: rv.category, status: rv.status, sort: rv.sort }),
        api.listUniverses({ sort: "name_asc" }),
      ]);
      const items = listRes.items || [];
      const contentHtml = items.length
        ? rv.layout === "graph"
          ? renderRelationshipGraphSvg(items)
          : `<div class="ordered-list">${items.map((r) => `
              <article class="panel panel--interactive rel-pair-card" data-open-rel="${r.id}">
                <div class="rel-pair-flow">
                  <span class="rel-char-pill">${charAvatar(r.source_character)}<span>${escapeHtml(r.source_character.full_name)}</span></span>
                  <span class="rel-arrow">${escapeHtml(r.relationship_type)}${r.is_mutual ? " ↔" : ` → (${escapeHtml(r.reverse_label)})`}</span>
                  <span class="rel-char-pill">${charAvatar(r.target_character)}<span>${escapeHtml(r.target_character.full_name)}</span></span>
                </div>
                <div class="action-row" style="gap:6px;">
                  <span class="badge badge--novel">${escapeHtml(r.category)}</span>
                  ${r.lineage_kind ? `<span class="badge loc-type-pill">${escapeHtml(r.lineage_kind)}</span>` : ""}
                  ${relStatusBadge(r.status)}
                  ${r.history_count ? `<span class="metric-chip">${r.history_count} history</span>` : ""}
                  <span style="font-size:0.78rem;color:var(--text-muted);">${formatRelativeTime(r.updated_at)}</span>
                </div>
              </article>
            `).join("")}</div>`
        : `<div class="empty-state">
            <div class="empty-state__icon">${icon("network")}</div>
            <div class="empty-state__title">${rv.search || rv.category || rv.status ? "No matching relationships" : "No relationships recorded yet"}</div>
            <p class="empty-state__desc">Connect characters from your Character Studio with family, social, romantic, political, or custom relationship types.</p>
            <button type="button" class="btn btn--primary btn--sm" data-action="new-rel">${icon("plus")} <span>Create First Relationship</span></button>
          </div>`;
      bodyHtml = `
        <div class="toolbar">
          <div class="search-box">
            <span class="search-box__icon">${icon("search")}</span>
            <input id="rel-search" class="input" type="search" placeholder="Search character names, types, descriptions..." value="${escapeHtml(rv.search)}" />
          </div>
          <select id="rel-f-uni" class="select"><option value="">All Universes</option>${universes.map((u) => `<option value="${u.id}" ${String(rv.universeId) === String(u.id) ? "selected" : ""}>${escapeHtml(u.name)}</option>`).join("")}</select>
          <select id="rel-f-cat" class="select"><option value="">All Categories</option>${REL_CATS.map((c) => `<option value="${c}" ${rv.category === c ? "selected" : ""}>${c}</option>`).join("")}</select>
          <select id="rel-f-status" class="select"><option value="">All Statuses</option>${REL_STATUSES.map((s) => `<option value="${s}" ${rv.status === s ? "selected" : ""}>${s}</option>`).join("")}</select>
          <select id="rel-sort" class="select">
            <option value="updated_desc" ${rv.sort === "updated_desc" ? "selected" : ""}>Recently Updated</option>
            <option value="name_asc" ${rv.sort === "name_asc" ? "selected" : ""}>Character (A–Z)</option>
            <option value="type_asc" ${rv.sort === "type_asc" ? "selected" : ""}>Type (A–Z)</option>
          </select>
          <div class="segmented">
            <button type="button" class="segmented__btn ${rv.layout === "list" ? "is-active" : ""}" data-rel-layout="list">List</button>
            <button type="button" class="segmented__btn ${rv.layout === "graph" ? "is-active" : ""}" data-rel-layout="graph">Graph</button>
          </div>
        </div>
        ${contentHtml}
      `;
      bindTab = () => {
        const si = container.querySelector("#rel-search");
        si?.addEventListener("input", debounce(() => { rv.search = si.value; rerun(); }, 250));
        container.querySelector("#rel-f-uni")?.addEventListener("change", (e) => { rv.universeId = e.target.value; rerun(); });
        container.querySelector("#rel-f-cat")?.addEventListener("change", (e) => { rv.category = e.target.value; rerun(); });
        container.querySelector("#rel-f-status")?.addEventListener("change", (e) => { rv.status = e.target.value; rerun(); });
        container.querySelector("#rel-sort")?.addEventListener("change", (e) => { rv.sort = e.target.value; rerun(); });
        container.querySelectorAll("[data-rel-layout]").forEach((b) => b.addEventListener("click", () => { rv.layout = b.dataset.relLayout; rerun(); }));
        container.querySelectorAll("[data-open-rel]").forEach((card) => card.addEventListener("click", () => { rv.selectedRelId = Number(card.dataset.openRel); rerun(); }));
        container.querySelectorAll("[data-graph-char]").forEach((g) => g.addEventListener("click", () => navigate("characters", { characterId: Number(g.dataset.graphChar), characterTab: "overview" })));
      };
    } else if (rv.tab === "family-tree") {
      const charRes = await api.listCharacters({ limit: 200, sort: "name_asc" });
      const chars = charRes.items || [];
      if (!rv.selectedCharId && chars.length) rv.selectedCharId = chars[0].id;
      let tree = null;
      if (rv.selectedCharId) {
        tree = await api.getFamilyTree(rv.selectedCharId, rv.familyMaxGen);
      }
      const renderNode = (node, rootFlag = false) => `
        <div class="family-node ${rootFlag ? "family-node--root" : ""} ${node.is_inferred_sibling ? "family-node--inferred" : ""}" data-focus-char="${node.character.id}">
          <div style="display:flex;justify-content:center;margin-bottom:6px;">${charAvatar(node.character)}</div>
          <div style="font-weight:700;font-size:0.9rem;">${escapeHtml(node.character.full_name)}</div>
          <div style="font-size:0.75rem;color:var(--accent-secondary);margin-top:2px;">${rootFlag ? "Selected Character" : escapeHtml(node.relation_label)}</div>
          <div style="display:flex;flex-wrap:wrap;justify-content:center;gap:4px;margin-top:6px;">
            ${node.lineage_kind ? `<span class="badge loc-type-pill">${escapeHtml(node.lineage_kind)}</span>` : ""}
            ${node.is_inferred_sibling ? `<span class="badge badge--series">Inferred</span>` : ""}
          </div>
        </div>
      `;
      const outlineTree = (nodes, depth = 0) =>
        nodes.length
          ? `<ul style="margin:6px 0 0 ${depth ? 18 : 0}px;padding-left:14px;border-left:1px solid var(--border-subtle);list-style:none;">
              ${nodes.map((n) => `
                <li style="margin:6px 0;">
                  <button type="button" class="breadcrumb-bar__btn" data-focus-char="${n.character.id}">${escapeHtml(n.character.full_name)}</button>
                  <span class="field__hint">${escapeHtml(n.relation_label)}${n.lineage_kind ? ` · ${escapeHtml(n.lineage_kind)}` : ""}</span>
                  ${n.children?.length ? outlineTree(n.children, depth + 1) : ""}
                </li>
              `).join("")}
            </ul>`
          : `<p class="field__hint">None recorded.</p>`;

      bodyHtml = `
        <div class="toolbar">
          <select id="ft-char" class="select" style="min-width:240px;">
            ${chars.length ? chars.map((c) => `<option value="${c.id}" ${String(rv.selectedCharId) === String(c.id) ? "selected" : ""}>${escapeHtml(c.full_name)}</option>`).join("") : `<option value="">No characters available</option>`}
          </select>
          <select id="ft-gen" class="select">
            ${[1, 2, 3, 4, 5, 6].map((g) => `<option value="${g}" ${rv.familyMaxGen === g ? "selected" : ""}>${g} Generation${g === 1 ? "" : "s"}</option>`).join("")}
          </select>
          ${tree ? `<button type="button" class="btn btn--secondary btn--sm" data-add-family="${tree.root.id}">${icon("plus")} <span>Add Family Link</span></button>
            <button type="button" class="btn btn--ghost btn--sm" data-open-char-studio="${tree.root.id}">${icon("users")} <span>Open Profile</span></button>` : ""}
        </div>
        ${
          tree
            ? `<div class="family-tree-stage">
                ${tree.grandparents.length ? `<div class="family-tier"><div class="family-tier__label">Grandparents</div><div class="family-tier__nodes">${tree.grandparents.map((n) => renderNode(n)).join("")}</div></div><div class="family-connector"></div>` : ""}
                <div class="family-tier">
                  <div class="family-tier__label">Parents &amp; Guardians (${tree.parents.length || "Unknown / Unset"})</div>
                  <div class="family-tier__nodes">${tree.parents.length ? tree.parents.map((n) => renderNode(n)).join("") : `<div class="field__hint">No parents recorded (unknown ancestry is preserved without inventing members).</div>`}</div>
                </div>
                <div class="family-connector"></div>
                <div class="family-tier">
                  <div class="family-tier__label">Focus Generation</div>
                  <div class="family-tier__nodes">
                    ${tree.siblings.map((n) => renderNode(n)).join("")}
                    ${renderNode({ character: tree.root }, true)}
                    ${tree.spouses.map((n) => renderNode(n)).join("")}
                  </div>
                </div>
                <div class="family-connector"></div>
                <div class="family-tier">
                  <div class="family-tier__label">Children &amp; Wards (${tree.children.length})</div>
                  <div class="family-tier__nodes">${tree.children.length ? tree.children.map((n) => renderNode(n)).join("") : `<div class="field__hint">No children recorded.</div>`}</div>
                </div>
                ${tree.grandchildren.length ? `<div class="family-connector"></div><div class="family-tier"><div class="family-tier__label">Grandchildren</div><div class="family-tier__nodes">${tree.grandchildren.map((n) => renderNode(n)).join("")}</div></div>` : ""}
              </div>
              <div class="dashboard-grid">
                <section class="panel panel__body--padded"><h3 class="panel__title">Ancestry Outline (${rv.familyMaxGen} gen)</h3>${outlineTree(tree.ancestors)}</section>
                <section class="panel panel__body--padded"><h3 class="panel__title">Descendants Outline (${rv.familyMaxGen} gen)</h3>${outlineTree(tree.descendants)}</section>
              </div>`
            : `<div class="empty-state"><div class="empty-state__title">No characters yet</div><p class="empty-state__desc">Create characters in Character Studio to build family trees.</p></div>`
        }
      `;
      bindTab = () => {
        container.querySelector("#ft-char")?.addEventListener("change", (e) => { rv.selectedCharId = Number(e.target.value); rerun(); });
        container.querySelector("#ft-gen")?.addEventListener("change", (e) => { rv.familyMaxGen = Number(e.target.value); rerun(); });
        container.querySelectorAll("[data-focus-char]").forEach((el) => el.addEventListener("click", () => { rv.selectedCharId = Number(el.dataset.focusChar); rerun(); }));
        container.querySelector("[data-add-family]")?.addEventListener("click", (e) => {
          openCreateRelationshipModal({ defaultSourceId: Number(e.currentTarget.dataset.addFamily), defaultCategory: "Family", onSaved: rerun });
        });
        container.querySelector("[data-open-char-studio]")?.addEventListener("click", (e) => {
          navigate("characters", { characterId: Number(e.currentTarget.dataset.openCharStudio), characterTab: "overview" });
        });
      };
    } else if (rv.tab === "bloodlines") {
      const [bloodlines, universes] = await Promise.all([
        api.listBloodlines({ search: rv.blSearch, universeId: rv.universeId, status: rv.blStatus, sort: rv.blSort }),
        api.listUniverses({ sort: "name_asc" }),
      ]);
      bodyHtml = `
        <div class="toolbar">
          <div class="search-box">
            <span class="search-box__icon">${icon("search")}</span>
            <input id="bl-search" class="input" type="search" placeholder="Search bloodlines, alt names, origins..." value="${escapeHtml(rv.blSearch)}" />
          </div>
          <select id="bl-f-uni" class="select"><option value="">All Universes</option>${universes.map((u) => `<option value="${u.id}" ${String(rv.universeId) === String(u.id) ? "selected" : ""}>${escapeHtml(u.name)}</option>`).join("")}</select>
          <select id="bl-f-status" class="select"><option value="">All Statuses</option>${BL_STATUSES.map((s) => `<option value="${s}" ${rv.blStatus === s ? "selected" : ""}>${s}</option>`).join("")}</select>
          <select id="bl-sort" class="select">
            <option value="updated_desc" ${rv.blSort === "updated_desc" ? "selected" : ""}>Recently Updated</option>
            <option value="name_asc" ${rv.blSort === "name_asc" ? "selected" : ""}>Name (A–Z)</option>
            <option value="status_asc" ${rv.blSort === "status_asc" ? "selected" : ""}>Status</option>
          </select>
        </div>
        ${
          bloodlines.length
            ? `<div class="char-grid">${bloodlines.map((bl) => `
                <article class="panel panel--interactive universe-card__body" style="padding:18px;cursor:pointer;" data-open-bl="${bl.id}">
                  <div style="display:flex;justify-content:space-between;align-items:flex-start;gap:8px;">
                    <h3 class="universe-card__title">${escapeHtml(bl.name)}</h3>
                    ${blStatusBadge(bl.status)}
                  </div>
                  ${bl.alt_names ? `<div class="field__hint">aka ${escapeHtml(bl.alt_names)}</div>` : ""}
                  <p class="universe-card__desc" style="-webkit-line-clamp:2;min-height:2.4em;">${escapeHtml(bl.description || bl.origin || "No description yet.")}</p>
                  <div class="metric-chips">
                    ${bl.universe_name ? `<span class="metric-chip">${escapeHtml(bl.universe_name)}</span>` : ""}
                    <span class="metric-chip">${bl.branch_count} branch${bl.branch_count === 1 ? "" : "es"}</span>
                    <span class="metric-chip">${bl.member_count} member${bl.member_count === 1 ? "" : "s"}</span>
                    <span class="metric-chip">${bl.trait_count} trait${bl.trait_count === 1 ? "" : "s"}</span>
                    ${bl.event_count ? `<span class="metric-chip">${bl.event_count} events</span>` : ""}
                  </div>
                </article>
              `).join("")}</div>`
            : `<div class="empty-state">
                <div class="empty-state__icon">${icon("tree")}</div>
                <div class="empty-state__title">No bloodlines recorded yet</div>
                <p class="empty-state__desc">Create dynasties, royal houses, ancestral branches, and extinct or resurrected lineages.</p>
                <button type="button" class="btn btn--primary btn--sm" data-action="new-bloodline">${icon("plus")} <span>Create First Bloodline</span></button>
              </div>`
        }
      `;
      bindTab = () => {
        const si = container.querySelector("#bl-search");
        si?.addEventListener("input", debounce(() => { rv.blSearch = si.value; rerun(); }, 250));
        container.querySelector("#bl-f-uni")?.addEventListener("change", (e) => { rv.universeId = e.target.value; rerun(); });
        container.querySelector("#bl-f-status")?.addEventListener("change", (e) => { rv.blStatus = e.target.value; rerun(); });
        container.querySelector("#bl-sort")?.addEventListener("change", (e) => { rv.blSort = e.target.value; rerun(); });
        container.querySelectorAll("[data-open-bl]").forEach((el) => el.addEventListener("click", () => { rv.selectedBloodlineId = Number(el.dataset.openBl); rerun(); }));
      };
    } else if (rv.tab === "traits") {
      const [traits, universes, loreRes] = await Promise.all([
        api.listInheritedTraits({ search: rv.traitSearch, universeId: rv.universeId, category: rv.traitCategory }),
        api.listUniverses({ sort: "name_asc" }),
        api.listLore({ limit: 200, sort: "name_asc" }),
      ]);
      const loreItems = loreRes.items || [];
      bodyHtml = `
        <div class="callout callout--info">
          ${icon("info")}
          <div><strong>Explicit Expression Guarantee:</strong> Inherited traits are never automatically assigned to every descendant. Define inheritance conditions and exceptions here, then record each character's actual expression (Expressed, Dormant, Suppressed, Altered, Awakened, Absent, or Unknown).</div>
        </div>
        <div class="toolbar">
          <div class="search-box">
            <span class="search-box__icon">${icon("search")}</span>
            <input id="tr-search" class="input" type="search" placeholder="Search inherited traits, conditions, exceptions..." value="${escapeHtml(rv.traitSearch)}" />
          </div>
          <select id="tr-f-cat" class="select"><option value="">All Categories</option>${TRAIT_CATS.map((c) => `<option value="${c}" ${rv.traitCategory === c ? "selected" : ""}>${c}</option>`).join("")}</select>
          <button type="button" class="btn btn--primary btn--sm" id="btn-new-trait">${icon("plus")} <span>New Inherited Trait</span></button>
        </div>
        ${
          traits.length
            ? `<div class="ordered-list">${traits.map((tr) => `
                <article class="panel panel__body--padded">
                  <div class="section-bar" style="margin-bottom:6px;">
                    <div class="action-row" style="gap:8px;">
                      <strong>${escapeHtml(tr.name)}</strong>
                      <span class="badge badge--novel">${escapeHtml(tr.category)}</span>
                      <span class="badge canon-${slug(tr.canon_status)}">${escapeHtml(tr.canon_status)}</span>
                      ${tr.linked_lore_name ? `<span class="badge loc-type-pill">Lore: ${escapeHtml(tr.linked_lore_name)}</span>` : ""}
                    </div>
                    <button type="button" class="icon-btn" data-del-trait="${tr.id}" title="Delete trait">${icon("trash")}</button>
                  </div>
                  ${tr.description ? `<p style="font-size:0.88rem;color:var(--text-secondary);margin-bottom:6px;">${escapeHtml(tr.description)}</p>` : ""}
                  <div style="display:flex;flex-wrap:wrap;gap:14px;font-size:0.82rem;color:var(--text-muted);">
                    ${tr.inheritance_conditions ? `<span><strong>Conditions:</strong> ${escapeHtml(tr.inheritance_conditions)}</span>` : ""}
                    ${tr.known_exceptions ? `<span><strong>Exceptions:</strong> ${escapeHtml(tr.known_exceptions)}</span>` : ""}
                    <span>${tr.bloodline_count} bloodline(s) · ${tr.expression_count} character expression(s)</span>
                  </div>
                </article>
              `).join("")}</div>`
            : `<div class="empty-state"><div class="empty-state__title">No inherited traits yet</div><p class="empty-state__desc">Define physical, biological, energy, or ability traits with explicit inheritance conditions and exceptions.</p></div>`
        }
      `;
      bindTab = () => {
        const si = container.querySelector("#tr-search");
        si?.addEventListener("input", debounce(() => { rv.traitSearch = si.value; rerun(); }, 250));
        container.querySelector("#tr-f-cat")?.addEventListener("change", (e) => { rv.traitCategory = e.target.value; rerun(); });
        container.querySelector("#btn-new-trait")?.addEventListener("click", () => {
          const { close, overlay } = openModal({
            title: "Create Inherited Trait",
            bodyHtml: `
              <form id="trait-form" class="form-grid">
                <div class="form-row">
                  <div class="field"><label class="field__label">Trait Name *</label><input name="name" class="input" required /></div>
                  <div class="field"><label class="field__label">Category</label><select name="category" class="select">${TRAIT_CATS.map((c) => `<option value="${c}">${c}</option>`).join("")}</select></div>
                </div>
                <div class="form-row">
                  <div class="field"><label class="field__label">Universe</label><select name="universe_id" class="select"><option value="">Global / Unset</option>${universes.map((u) => `<option value="${u.id}">${escapeHtml(u.name)}</option>`).join("")}</select></div>
                  <div class="field"><label class="field__label">Linked Lore / Power System</label><select name="linked_lore_id" class="select"><option value="">None</option>${loreItems.map((l) => `<option value="${l.id}">${escapeHtml(l.name)} (${escapeHtml(l.category)})</option>`).join("")}</select></div>
                </div>
                <div class="field"><label class="field__label">Description</label><textarea name="description" class="textarea" rows="2"></textarea></div>
                <div class="field"><label class="field__label">Inheritance Conditions</label><textarea name="inheritance_conditions" class="textarea" rows="2" placeholder="When is this trait passed down or awakened?"></textarea></div>
                <div class="field"><label class="field__label">Known Exceptions</label><textarea name="known_exceptions" class="textarea" rows="2" placeholder="When does it skip generations or remain dormant?"></textarea></div>
                <div class="field"><label class="field__label">Canon Status</label><select name="canon_status" class="select">${CANON_OPTS.map((c) => `<option value="${c}">${c}</option>`).join("")}</select></div>
                <div class="modal__footer">
                  <button type="button" class="btn btn--ghost" data-modal-cancel>Cancel</button>
                  <button type="submit" class="btn btn--primary">Save Trait</button>
                </div>
              </form>
            `,
          });
          overlay.querySelector("[data-modal-cancel]").addEventListener("click", close);
          overlay.querySelector("#trait-form").addEventListener("submit", async (e) => {
            e.preventDefault();
            const fd = new FormData(e.target);
            try {
              await api.createInheritedTrait({
                name: String(fd.get("name") || ""),
                category: String(fd.get("category") || "Physical"),
                universe_id: fd.get("universe_id") ? Number(fd.get("universe_id")) : null,
                linked_lore_id: fd.get("linked_lore_id") ? Number(fd.get("linked_lore_id")) : null,
                description: String(fd.get("description") || ""),
                inheritance_conditions: String(fd.get("inheritance_conditions") || ""),
                known_exceptions: String(fd.get("known_exceptions") || ""),
                canon_status: String(fd.get("canon_status") || "Confirmed Canon"),
              });
              close();
              showToast("Inherited trait created.", "success");
              rerun();
            } catch (err) {
              showToast(err.message, "error");
            }
          });
        });
        container.querySelectorAll("[data-del-trait]").forEach((btn) => {
          btn.addEventListener("click", async () => {
            const ok = await confirmDialog({ title: "Delete Trait?", message: "This removes the trait definition and its bloodline/character expression links.", confirmText: "Delete", danger: true });
            if (!ok) return;
            await api.deleteInheritedTrait(Number(btn.dataset.delTrait));
            showToast("Trait deleted.", "success");
            rerun();
          });
        });
      };
    } else if (rv.tab === "search") {
      const results = rv.globalQuery.trim()
        ? await api.searchRelationships({ q: rv.globalQuery, universeId: rv.universeId, status: rv.status })
        : [];
      bodyHtml = `
        <div class="toolbar">
          <div class="search-box">
            <span class="search-box__icon">${icon("search")}</span>
            <input id="rel-gq" class="input" type="search" placeholder="Search relationships, bloodlines, branches, traits, events..." value="${escapeHtml(rv.globalQuery)}" />
          </div>
          <button type="button" class="btn btn--primary btn--sm" id="rel-gq-btn">Search</button>
        </div>
        ${
          results.length
            ? `<div class="ordered-list">${results.map((hit) => `
                <article class="panel panel--interactive panel__body--padded" style="cursor:pointer;" data-hit-type="${hit.entity_type}" data-hit-id="${hit.id}" data-hit-parent="${hit.parent_id ?? ""}">
                  <div class="section-bar" style="margin-bottom:4px;">
                    <strong>${escapeHtml(hit.title)}</strong>
                    <div class="action-row" style="gap:6px;">
                      <span class="badge badge--novel">${escapeHtml(hit.entity_type)}</span>
                      ${hit.status ? `<span class="badge badge--series">${escapeHtml(hit.status)}</span>` : ""}
                    </div>
                  </div>
                  <div class="field__hint">${escapeHtml(hit.subtitle)}${hit.universe_name ? ` · ${escapeHtml(hit.universe_name)}` : ""}</div>
                </article>
              `).join("")}</div>`
            : `<div class="empty-state"><div class="empty-state__title">${rv.globalQuery ? "No matching records" : "Search across Relationships & Bloodlines"}</div><p class="empty-state__desc">Find connections, dynasties, branches, inherited traits, and extinction/resurrection events.</p></div>`
        }
      `;
      bindTab = () => {
        const go = () => { rv.globalQuery = container.querySelector("#rel-gq").value; rerun(); };
        container.querySelector("#rel-gq-btn")?.addEventListener("click", go);
        container.querySelector("#rel-gq")?.addEventListener("keydown", (e) => { if (e.key === "Enter") go(); });
        container.querySelectorAll("[data-hit-type]").forEach((el) => {
          el.addEventListener("click", () => {
            const t = el.dataset.hitType;
            if (t === "relationship") rv.selectedRelId = Number(el.dataset.hitId);
            else if (t === "bloodline") rv.selectedBloodlineId = Number(el.dataset.hitId);
            else if (t === "branch" || t === "event") rv.selectedBloodlineId = Number(el.dataset.hitParent);
            else if (t === "trait") rv.tab = "traits";
            rerun();
          });
        });
      };
    }
  } catch (err) {
    renderErrorState(container, err.message, rerun);
    return;
  }

  container.innerHTML = `<div class="stack view-enter">${navTabs}${bodyHtml}</div>`;
  container.querySelectorAll("[data-rel-tab]").forEach((b) => b.addEventListener("click", () => { rv.tab = b.dataset.relTab; rerun(); }));
  container.querySelectorAll('[data-action="new-rel"]').forEach((b) => b.addEventListener("click", () => openCreateRelationshipModal({ onSaved: rerun })));
  container.querySelectorAll('[data-action="new-rel-type"]').forEach((b) => b.addEventListener("click", () => openCustomTypeModal(rerun)));
  container.querySelectorAll('[data-action="new-bloodline"]').forEach((b) => b.addEventListener("click", () => openCreateBloodlineModal((bl) => { rv.selectedBloodlineId = bl.id; rerun(); })));
  bindTab();
}

async function renderRelationshipDetail(container, relId, rerun) {
  renderLoading(container, "Loading relationship details...");
  let rel, projects;
  try {
    [rel, projects] = await Promise.all([api.getRelationship(relId), api.listProjects({ sort: "title_asc" })]);
  } catch (err) {
    renderErrorState(container, err.message, () => { state.relationshipsView.selectedRelId = null; rerun(); });
    return;
  }
  const rv = state.relationshipsView;
  container.innerHTML = `
    <div class="stack view-enter">
      <div class="section-bar">
        <button type="button" class="btn btn--ghost btn--sm" id="rel-back">${icon("arrowLeft")} <span>Back to Relationships</span></button>
        <button type="button" class="btn btn--danger btn--sm" id="rel-del">${icon("trash")} <span>Delete Relationship</span></button>
      </div>
      <section class="panel panel__body--padded">
        <div class="rel-pair-flow" style="margin-bottom:12px;">
          <button type="button" class="rel-char-pill" style="cursor:pointer;" data-open-ch="${rel.source_character.id}">${charAvatar(rel.source_character)}<span>${escapeHtml(rel.source_character.full_name)}</span></button>
          <span class="rel-arrow">${escapeHtml(rel.relationship_type)} ${rel.is_mutual ? "↔" : `→ (${escapeHtml(rel.reverse_label)})`}</span>
          <button type="button" class="rel-char-pill" style="cursor:pointer;" data-open-ch="${rel.target_character.id}">${charAvatar(rel.target_character)}<span>${escapeHtml(rel.target_character.full_name)}</span></button>
        </div>
        <div class="metric-chips" style="margin-bottom:14px;">
          <span class="badge badge--novel">${escapeHtml(rel.category)}</span>
          ${rel.lineage_kind ? `<span class="badge loc-type-pill">${escapeHtml(rel.lineage_kind)}</span>` : ""}
          ${relStatusBadge(rel.status)}
          <span class="badge badge--series">${escapeHtml(rel.importance)}</span>
          <span class="badge canon-${slug(rel.canon_status)}">${escapeHtml(rel.canon_status)}</span>
        </div>
        <form id="rel-edit-form" class="form-grid">
          <div class="form-row">
            <div class="field"><label class="field__label">Status</label><select name="status" class="select">${REL_STATUSES.map((s) => `<option value="${s}" ${rel.status === s ? "selected" : ""}>${s}</option>`).join("")}</select></div>
            <div class="field"><label class="field__label">Importance</label><select name="importance" class="select">${IMPORTANCE_LEVELS.map((i) => `<option value="${i}" ${rel.importance === i ? "selected" : ""}>${i}</option>`).join("")}</select></div>
          </div>
          <div class="form-row">
            <div class="field"><label class="field__label">Start Reference</label><input name="start_ref" class="input" value="${escapeHtml(rel.start_ref)}" /></div>
            <div class="field"><label class="field__label">End Reference</label><input name="end_ref" class="input" value="${escapeHtml(rel.end_ref)}" /></div>
          </div>
          <div class="field"><label class="field__label">Description</label><textarea name="description" class="textarea" rows="3">${escapeHtml(rel.description)}</textarea></div>
          <div class="field"><label class="field__label">Author Notes</label><textarea name="notes" class="textarea" rows="2">${escapeHtml(rel.notes)}</textarea></div>
          <div><button type="submit" class="btn btn--primary btn--sm">Save Changes</button></div>
        </form>
      </section>

      <section class="panel panel__body--padded">
        <h3 class="panel__title" style="margin-bottom:10px;">Relationship History (${rel.history.length})</h3>
        <div class="dev-timeline" style="margin-bottom:16px;">
          ${rel.history.length
            ? rel.history.map((h) => `
              <div class="dev-entry">
                <div class="section-bar" style="margin-bottom:4px;">
                  <strong>${escapeHtml(h.title)}</strong>
                  <button type="button" class="icon-btn" data-del-hist="${h.id}">${icon("trash")}</button>
                </div>
                <div class="field__hint">${h.state_before || h.state_after ? `${escapeHtml(h.state_before || "?")} → ${escapeHtml(h.state_after || "?")}` : ""}${h.project_title ? ` · ${escapeHtml(h.project_title)}` : ""}${h.timeline_reference ? ` · ${escapeHtml(h.timeline_reference)}` : ""} · ${formatDateTime(h.created_at)}</div>
                ${h.description ? `<p style="margin-top:6px;font-size:0.88rem;color:var(--text-secondary);">${escapeHtml(h.description)}</p>` : ""}
              </div>
            `).join("")
            : `<p class="field__hint">No historical shifts recorded yet (e.g., Friends → Enemies, Mentorship → Betrayal).</p>`}
        </div>
        <form id="rel-hist-form" class="form-grid">
          <div class="form-row">
            <div class="field"><label class="field__label">Milestone Title *</label><input name="title" class="input" required placeholder="e.g. Betrayal at the Spire" /></div>
            <div class="field"><label class="field__label">Timeline Reference</label><input name="timeline_reference" class="input" placeholder="e.g. Year 218" /></div>
          </div>
          <div class="form-row">
            <div class="field"><label class="field__label">State Before</label><input name="state_before" class="input" placeholder="e.g. Best Friends" /></div>
            <div class="field"><label class="field__label">State After</label><input name="state_after" class="input" placeholder="e.g. Bitter Rivals" /></div>
          </div>
          <div class="field"><label class="field__label">Associated Project</label><select name="project_id" class="select"><option value="">None</option>${projects.map((p) => `<option value="${p.id}">${escapeHtml(p.title)}</option>`).join("")}</select></div>
          <div class="field"><label class="field__label">Description</label><textarea name="description" class="textarea" rows="2"></textarea></div>
          <div><button type="submit" class="btn btn--secondary btn--sm">${icon("plus")} <span>Add History Entry</span></button></div>
        </form>
      </section>
    </div>
  `;
  container.querySelector("#rel-back").addEventListener("click", () => { rv.selectedRelId = null; rerun(); });
  container.querySelectorAll("[data-open-ch]").forEach((b) => b.addEventListener("click", () => navigate("characters", { characterId: Number(b.dataset.openCh), characterTab: "overview" })));
  container.querySelector("#rel-del").addEventListener("click", async () => {
    const ok = await confirmDialog({ title: "Delete Relationship?", message: "This removes the connection and its history entries. Characters are never deleted.", confirmText: "Delete", danger: true });
    if (!ok) return;
    await api.deleteRelationship(rel.id);
    rv.selectedRelId = null;
    showToast("Relationship deleted.", "success");
    rerun();
  });
  container.querySelector("#rel-edit-form").addEventListener("submit", async (e) => {
    e.preventDefault();
    const fd = new FormData(e.target);
    try {
      await api.updateRelationship(rel.id, {
        status: String(fd.get("status")),
        importance: String(fd.get("importance")),
        start_ref: String(fd.get("start_ref") || ""),
        end_ref: String(fd.get("end_ref") || ""),
        description: String(fd.get("description") || ""),
        notes: String(fd.get("notes") || ""),
      });
      showToast("Relationship updated.", "success");
      rerun();
    } catch (err) {
      showToast(err.message, "error");
    }
  });
  container.querySelector("#rel-hist-form").addEventListener("submit", async (e) => {
    e.preventDefault();
    const fd = new FormData(e.target);
    try {
      await api.addRelationshipHistory(rel.id, {
        title: String(fd.get("title")),
        state_before: String(fd.get("state_before") || ""),
        state_after: String(fd.get("state_after") || ""),
        project_id: fd.get("project_id") ? Number(fd.get("project_id")) : null,
        timeline_reference: String(fd.get("timeline_reference") || ""),
        description: String(fd.get("description") || ""),
      });
      showToast("History entry added.", "success");
      rerun();
    } catch (err) {
      showToast(err.message, "error");
    }
  });
  container.querySelectorAll("[data-del-hist]").forEach((btn) => btn.addEventListener("click", async () => {
    await api.deleteRelationshipHistory(Number(btn.dataset.delHist));
    showToast("History entry deleted.", "success");
    rerun();
  }));
}

async function renderBloodlineDetail(container, blId, rerun) {
  renderLoading(container, "Loading bloodline archive...");
  let bl, lineage, charRes, allTraits, locs;
  try {
    [bl, lineage, charRes, allTraits, locs] = await Promise.all([
      api.getBloodline(blId),
      api.getBloodlineLineage(blId),
      api.listCharacters({ limit: 200, sort: "name_asc" }),
      api.listInheritedTraits({}),
      api.listLocations({}),
    ]);
  } catch (err) {
    renderErrorState(container, err.message, () => { state.relationshipsView.selectedBloodlineId = null; rerun(); });
    return;
  }
  const rv = state.relationshipsView;
  const chars = charRes.items || [];
  container.innerHTML = `
    <div class="stack view-enter">
      <div class="section-bar">
        <button type="button" class="btn btn--ghost btn--sm" id="bl-back">${icon("arrowLeft")} <span>Back to Bloodlines</span></button>
        <div class="action-row">
          ${blStatusBadge(bl.status)}
          <button type="button" class="btn btn--danger btn--sm" id="bl-del">${icon("trash")} <span>Delete Bloodline</span></button>
        </div>
      </div>

      <section class="panel panel__body--padded">
        <h2 style="font-size:1.45rem;font-weight:800;margin-bottom:4px;">${escapeHtml(bl.name)}</h2>
        ${bl.alt_names ? `<div class="field__hint" style="margin-bottom:8px;">Alternative names: ${escapeHtml(bl.alt_names)}</div>` : ""}
        <div class="metric-chips" style="margin-bottom:14px;">
          ${bl.universe_name ? `<span class="metric-chip">${escapeHtml(bl.universe_name)}</span>` : ""}
          ${bl.founding_ancestor_name ? `<span class="metric-chip">Founder: ${escapeHtml(bl.founding_ancestor_name)}</span>` : ""}
          ${bl.primary_location_name ? `<span class="metric-chip">Origin Seat: ${escapeHtml(bl.primary_location_name)}</span>` : ""}
          ${bl.civilization_name ? `<span class="metric-chip">Civ: ${escapeHtml(bl.civilization_name)}</span>` : ""}
          ${bl.species_name ? `<span class="metric-chip">Species: ${escapeHtml(bl.species_name)}</span>` : ""}
        </div>
        <form id="bl-edit-form" class="form-grid">
          <div class="form-row">
            <div class="field"><label class="field__label">Status</label><select name="status" class="select">${BL_STATUSES.map((s) => `<option value="${s}" ${bl.status === s ? "selected" : ""}>${s}</option>`).join("")}</select></div>
            <div class="field"><label class="field__label">Canon Status</label><select name="canon_status" class="select">${CANON_OPTS.map((c) => `<option value="${c}" ${bl.canon_status === c ? "selected" : ""}>${c}</option>`).join("")}</select></div>
          </div>
          <div class="field"><label class="field__label">Description</label><textarea name="description" class="textarea" rows="2">${escapeHtml(bl.description)}</textarea></div>
          <div class="field"><label class="field__label">Historical Background</label><textarea name="historical_background" class="textarea" rows="2">${escapeHtml(bl.historical_background)}</textarea></div>
          <div class="form-row">
            <div class="field"><label class="field__label">Special Characteristics</label><textarea name="special_characteristics" class="textarea" rows="2">${escapeHtml(bl.special_characteristics)}</textarea></div>
            <div class="field"><label class="field__label">Political Significance</label><textarea name="political_significance" class="textarea" rows="2">${escapeHtml(bl.political_significance)}</textarea></div>
          </div>
          <div><button type="submit" class="btn btn--primary btn--sm">Save Bloodline Details</button></div>
        </form>
      </section>

      <div class="dashboard-grid">
        <!-- Branches -->
        <section class="panel panel__body--padded">
          <h3 class="panel__title" style="margin-bottom:10px;">Branches (${bl.branches.length})</h3>
          <div class="stack" style="gap:10px;margin-bottom:14px;">
            ${bl.branches.length ? bl.branches.map((br) => `
              <div class="branch-card">
                <div class="section-bar" style="margin-bottom:4px;">
                  <strong>${escapeHtml(br.name)}</strong>
                  <div class="action-row" style="gap:6px;">${blStatusBadge(br.status)}<button type="button" class="icon-btn" data-del-br="${br.id}">${icon("trash")}</button></div>
                </div>
                <div class="field__hint">${br.parent_branch_name ? `Sub-branch of ${escapeHtml(br.parent_branch_name)} · ` : ""}${br.member_count} member(s)${br.founding_character_name ? ` · Founder: ${escapeHtml(br.founding_character_name)}` : ""}</div>
                ${br.description ? `<p style="font-size:0.84rem;color:var(--text-secondary);margin-top:4px;">${escapeHtml(br.description)}</p>` : ""}
              </div>
            `).join("") : `<p class="field__hint">No branches yet (e.g., Northern Branch, Royal Branch, Lost Branch).</p>`}
          </div>
          <form id="br-add-form" class="form-grid">
            <div class="form-row">
              <input name="name" class="input" required placeholder="Branch name *" />
              <select name="status" class="select">${BL_STATUSES.map((s) => `<option value="${s}">${s}</option>`).join("")}</select>
            </div>
            <div class="form-row">
              <select name="parent_branch_id" class="select"><option value="">Direct branch of ${escapeHtml(bl.name)}</option>${bl.branches.map((br) => `<option value="${br.id}">Sub-branch of ${escapeHtml(br.name)}</option>`).join("")}</select>
              <select name="founding_character_id" class="select"><option value="">Founder (optional)</option>${chars.map((c) => `<option value="${c.id}">${escapeHtml(c.full_name)}</option>`).join("")}</select>
            </div>
            <button type="submit" class="btn btn--secondary btn--sm">${icon("plus")} <span>Add Branch</span></button>
          </form>
        </section>

        <!-- Members -->
        <section class="panel panel__body--padded">
          <h3 class="panel__title" style="margin-bottom:10px;">Lineage Members (${bl.memberships.length})</h3>
          <div class="stack" style="gap:8px;margin-bottom:14px;">
            ${bl.memberships.length ? bl.memberships.map((m) => `
              <div class="ordered-row" style="padding:10px 12px;">
                <div class="ordered-row__main">
                  <button type="button" class="breadcrumb-bar__btn" style="text-align:left;padding:0;" data-open-ch="${m.character.id}">${escapeHtml(m.character.full_name)}</button>
                  <div class="ordered-row__meta">
                    <span>${escapeHtml(m.lineage_type)}</span>
                    ${m.branch_name ? `<span>Branch: ${escapeHtml(m.branch_name)}</span>` : ""}
                    ${m.generation_label ? `<span>${escapeHtml(m.generation_label)}</span>` : ""}
                    ${m.is_confirmed ? "" : `<span class="badge canon-disputed">Disputed</span>`}
                  </div>
                </div>
                <button type="button" class="icon-btn" data-del-mem="${m.id}">${icon("trash")}</button>
              </div>
            `).join("") : `<p class="field__hint">No characters assigned to this bloodline yet.</p>`}
          </div>
          <form id="mem-add-form" class="form-grid">
            <div class="form-row">
              <select name="character_id" class="select" required><option value="">Select character...</option>${chars.map((c) => `<option value="${c.id}">${escapeHtml(c.full_name)}</option>`).join("")}</select>
              <select name="branch_id" class="select"><option value="">Main Bloodline</option>${bl.branches.map((br) => `<option value="${br.id}">${escapeHtml(br.name)}</option>`).join("")}</select>
            </div>
            <div class="form-row">
              <select name="lineage_type" class="select">${MEMBER_TYPES.map((t) => `<option value="${t}">${t}</option>`).join("")}</select>
              <input name="generation_label" class="input" placeholder="Generation (e.g. Gen 2)" />
            </div>
            <label style="display:flex;align-items:center;gap:6px;font-size:0.84rem;"><input type="checkbox" name="is_confirmed" checked /> Ancestry Confirmed</label>
            <button type="submit" class="btn btn--secondary btn--sm">${icon("plus")} <span>Add Member</span></button>
          </form>
        </section>
      </div>

      <!-- Inherited Traits -->
      <section class="panel panel__body--padded">
        <h3 class="panel__title" style="margin-bottom:8px;">Associated Inherited Traits (${bl.traits.length})</h3>
        <div class="metric-chips" style="margin-bottom:12px;">
          ${bl.traits.length ? bl.traits.map((bt) => `
            <span class="badge badge--novel" style="gap:6px;">
              ${escapeHtml(bt.trait.name)}${bt.branch_name ? ` (${escapeHtml(bt.branch_name)})` : ""}
              <button type="button" style="border:none;background:transparent;color:inherit;cursor:pointer;padding:0;" data-del-bt="${bt.id}">×</button>
            </span>
          `).join("") : `<span class="field__hint">No inherited traits linked yet.</span>`}
        </div>
        <form id="bt-add-form" class="action-row" style="flex-wrap:wrap;gap:8px;">
          <select name="trait_id" class="select" required><option value="">Select inherited trait...</option>${allTraits.map((t) => `<option value="${t.id}">${escapeHtml(t.name)} (${escapeHtml(t.category)})</option>`).join("")}</select>
          <select name="branch_id" class="select"><option value="">All Branches</option>${bl.branches.map((br) => `<option value="${br.id}">${escapeHtml(br.name)}</option>`).join("")}</select>
          <button type="submit" class="btn btn--secondary btn--sm">Link Trait</button>
        </form>
      </section>

      <!-- Historical Events (Extinction, Resurrection, Transcendence...) -->
      <section class="panel panel__body--padded">
        <h3 class="panel__title" style="margin-bottom:10px;">Bloodline Historical Events (${bl.events.length})</h3>
        <div class="dev-timeline" style="margin-bottom:14px;">
          ${bl.events.length ? bl.events.map((ev) => `
            <div class="dev-entry">
              <div class="section-bar" style="margin-bottom:4px;">
                <div class="action-row" style="gap:8px;">
                  <strong>${escapeHtml(ev.name)}</strong>
                  <span class="badge badge--series">${escapeHtml(ev.event_type)}</span>
                  ${ev.status_before || ev.status_after ? `<span class="badge loc-type-pill">${escapeHtml(ev.status_before || "?")} → ${escapeHtml(ev.status_after || "?")}</span>` : ""}
                </div>
                <button type="button" class="icon-btn" data-del-ev="${ev.id}">${icon("trash")}</button>
              </div>
              <div class="field__hint">${ev.branch_name ? `Branch: ${escapeHtml(ev.branch_name)} · ` : ""}${ev.timeline_reference ? `${escapeHtml(ev.timeline_reference)} · ` : ""}${ev.location_name ? `${escapeHtml(ev.location_name)} · ` : ""}${formatDateTime(ev.created_at)}</div>
              ${ev.description ? `<p style="font-size:0.86rem;color:var(--text-secondary);margin-top:6px;">${escapeHtml(ev.description)}</p>` : ""}
            </div>
          `).join("") : `<p class="field__hint">Record extinction, resurrection, merging, splitting, transformation, or transcendence events here without losing prior history.</p>`}
        </div>
        <form id="ev-add-form" class="form-grid">
          <div class="form-row">
            <input name="name" class="input" required placeholder="Event name (e.g. Great Purge, Bloodline Awakening) *" />
            <select name="event_type" class="select">${EVENT_TYPES.map((t) => `<option value="${t}">${t}</option>`).join("")}</select>
          </div>
          <div class="form-row">
            <select name="status_after" class="select"><option value="">No status change</option>${BL_STATUSES.map((s) => `<option value="${s}">→ ${s}</option>`).join("")}</select>
            <select name="branch_id" class="select"><option value="">Main Bloodline</option>${bl.branches.map((br) => `<option value="${br.id}">${escapeHtml(br.name)}</option>`).join("")}</select>
          </div>
          <div class="form-row">
            <input name="timeline_reference" class="input" placeholder="Timeline ref (optional)" />
            <select name="location_id" class="select"><option value="">Location (optional)</option>${locs.map((l) => `<option value="${l.id}">${escapeHtml(l.name)}</option>`).join("")}</select>
          </div>
          <textarea name="description" class="textarea" rows="2" placeholder="Describe what happened..."></textarea>
          <label style="display:flex;align-items:center;gap:6px;font-size:0.84rem;"><input type="checkbox" name="apply_status_to_bloodline" checked /> Update current bloodline/branch status to "Status After" (preserves history)</label>
          <div><button type="submit" class="btn btn--secondary btn--sm">${icon("plus")} <span>Record Event</span></button></div>
        </form>
      </section>

      <!-- Ancestry Explorer -->
      <section class="panel panel__body--padded">
        <h3 class="panel__title" style="margin-bottom:8px;">Ancestry &amp; Trait Expression Explorer</h3>
        ${
          lineage.members.length
            ? `<div class="ordered-list">${lineage.members.map((m) => `
                <div class="ordered-row" style="padding:10px 14px;">
                  <div class="ordered-row__main">
                    <strong>${escapeHtml(m.character.full_name)}</strong>
                    <div class="ordered-row__meta">
                      <span>${escapeHtml(m.lineage_type)}</span>
                      ${m.branch_name ? `<span>${escapeHtml(m.branch_name)}</span>` : ""}
                      ${m.generation_label ? `<span>${escapeHtml(m.generation_label)}</span>` : ""}
                    </div>
                  </div>
                  <div class="action-row" style="flex-wrap:wrap;gap:6px;">
                    ${(m.expressions || []).map((ex) => `<span class="trait-expr-chip">${escapeHtml(ex.trait_name)}: ${escapeHtml(ex.expression_status)}</span>`).join("") || `<span class="field__hint">No explicit trait expressions</span>`}
                  </div>
                </div>
              `).join("")}</div>`
            : `<p class="field__hint">Add members to explore ancestry paths and explicit trait expressions.</p>`
        }
      </section>
    </div>
  `;

  container.querySelector("#bl-back").addEventListener("click", () => { rv.selectedBloodlineId = null; rerun(); });
  container.querySelectorAll("[data-open-ch]").forEach((b) => b.addEventListener("click", () => navigate("characters", { characterId: Number(b.dataset.openCh), characterTab: "overview" })));
  container.querySelector("#bl-del").addEventListener("click", async () => {
    const ok = await confirmDialog({ title: "Delete Bloodline?", message: "Removes this bloodline, its branches, and events. Characters remain untouched.", confirmText: "Delete", danger: true });
    if (!ok) return;
    await api.deleteBloodline(bl.id);
    rv.selectedBloodlineId = null;
    showToast("Bloodline deleted.", "success");
    rerun();
  });
  container.querySelector("#bl-edit-form").addEventListener("submit", async (e) => {
    e.preventDefault();
    const fd = new FormData(e.target);
    await api.updateBloodline(bl.id, {
      status: String(fd.get("status")),
      canon_status: String(fd.get("canon_status")),
      description: String(fd.get("description") || ""),
      historical_background: String(fd.get("historical_background") || ""),
      special_characteristics: String(fd.get("special_characteristics") || ""),
      political_significance: String(fd.get("political_significance") || ""),
    });
    showToast("Bloodline updated.", "success");
    rerun();
  });
  container.querySelector("#br-add-form").addEventListener("submit", async (e) => {
    e.preventDefault();
    const fd = new FormData(e.target);
    try {
      await api.createBloodlineBranch(bl.id, {
        name: String(fd.get("name")),
        status: String(fd.get("status")),
        parent_branch_id: fd.get("parent_branch_id") ? Number(fd.get("parent_branch_id")) : null,
        founding_character_id: fd.get("founding_character_id") ? Number(fd.get("founding_character_id")) : null,
      });
      showToast("Branch added.", "success");
      rerun();
    } catch (err) { showToast(err.message, "error"); }
  });
  container.querySelectorAll("[data-del-br]").forEach((b) => b.addEventListener("click", async () => { await api.deleteBloodlineBranch(Number(b.dataset.delBr)); rerun(); }));
  container.querySelector("#mem-add-form").addEventListener("submit", async (e) => {
    e.preventDefault();
    const fd = new FormData(e.target);
    try {
      await api.addBloodlineMember(bl.id, {
        character_id: Number(fd.get("character_id")),
        branch_id: fd.get("branch_id") ? Number(fd.get("branch_id")) : null,
        lineage_type: String(fd.get("lineage_type")),
        generation_label: String(fd.get("generation_label") || ""),
        is_confirmed: fd.get("is_confirmed") === "on",
      });
      showToast("Member added.", "success");
      rerun();
    } catch (err) { showToast(err.message, "error"); }
  });
  container.querySelectorAll("[data-del-mem]").forEach((b) => b.addEventListener("click", async () => { await api.deleteBloodlineMember(Number(b.dataset.delMem)); rerun(); }));
  container.querySelector("#bt-add-form").addEventListener("submit", async (e) => {
    e.preventDefault();
    const fd = new FormData(e.target);
    try {
      await api.linkBloodlineTrait(bl.id, {
        trait_id: Number(fd.get("trait_id")),
        branch_id: fd.get("branch_id") ? Number(fd.get("branch_id")) : null,
      });
      showToast("Trait linked.", "success");
      rerun();
    } catch (err) { showToast(err.message, "error"); }
  });
  container.querySelectorAll("[data-del-bt]").forEach((b) => b.addEventListener("click", async () => { await api.unlinkBloodlineTrait(Number(b.dataset.delBt)); rerun(); }));
  container.querySelector("#ev-add-form").addEventListener("submit", async (e) => {
    e.preventDefault();
    const fd = new FormData(e.target);
    try {
      await api.addBloodlineEvent(bl.id, {
        name: String(fd.get("name")),
        event_type: String(fd.get("event_type")),
        status_before: bl.status,
        status_after: String(fd.get("status_after") || ""),
        branch_id: fd.get("branch_id") ? Number(fd.get("branch_id")) : null,
        location_id: fd.get("location_id") ? Number(fd.get("location_id")) : null,
        timeline_reference: String(fd.get("timeline_reference") || ""),
        description: String(fd.get("description") || ""),
        apply_status_to_bloodline: fd.get("apply_status_to_bloodline") === "on",
      });
      showToast("Historical event recorded.", "success");
      rerun();
    } catch (err) { showToast(err.message, "error"); }
  });
  container.querySelectorAll("[data-del-ev]").forEach((b) => b.addEventListener("click", async () => { await api.deleteBloodlineEvent(Number(b.dataset.delEv)); rerun(); }));
}
