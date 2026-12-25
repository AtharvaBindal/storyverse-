/**
 * Storyverse V0.7 — Timeline & Temporal Canon
 * Views: Main Timeline, Parallel Lanes & Compare, Time Systems & Calendars,
 * Temporal Conversions & Calculator, Character Knowledge Explorer,
 * Continuity Warnings, and Event Detail Workspace.
 */

import { api } from "../api.js";
import { navigate } from "../router.js";
import { state } from "../state.js";
import {
  confirmDialog,
  debounce,
  escapeHtml,
  formatDateTime,
  icon,
  openModal,
  renderErrorState,
  renderLoading,
  showToast,
} from "../ui.js";

const EVENT_CATS = ["Historical", "Personal", "Battle", "Discovery", "Political", "Dimensional", "Temporal", "Birth", "Death", "Bloodline Extinction", "Bloodline Resurrection", "Bloodline Merging", "Bloodline Splitting", "Transcendence", "Inheritance Change", "Lore", "Other"];
const DUR_TYPES = ["Instantaneous", "Range", "Approximate", "Unknown", "Ongoing", "Repeating", "Simultaneous"];
const PRECISIONS = ["Exact Date", "Exact Time", "Approximate Date", "Estimated Range", "Before Event", "After Event", "During Event", "Unknown", "Disputed", "Mythological", "Custom"];
const CANON_OPTS = ["Unconfirmed", "Confirmed Canon", "Provisional Canon", "Rumour", "Theory", "Disputed", "Deprecated", "Non-Canon"];
const CLOCK_ROLES = ["Primary Story-World", "Reference System", "Local System", "Participant Experienced", "Observer External"];
const PART_ROLES = ["Participant", "Witness", "Victim", "Observer", "Creator/Initiator", "Learned Later", "Indirectly Affected", "Custom"];
const EV_REL_TYPES = ["Before", "After", "During", "Overlaps", "Caused", "Alternate Version Of", "Repeats", "Consequence Of", "Simultaneous With", "Custom"];
const TL_TYPES = ["Main", "Alternate", "Historical", "Future", "Simulation", "Branching", "Time Loop", "Custom"];
const TL_STATUSES = ["Confirmed", "Provisional", "Hypothetical", "Abandoned", "Non-Canon"];
const TEMP_CONDS = ["Normal", "Time Dilation", "Time Acceleration", "Time Slowing", "Temporal Stasis", "Temporal Isolation", "Reversed Time Flow", "Variable Time Ratio", "Localized Time Distortion", "Time Loop", "Temporal Anomaly"];
const KNOW_METHODS = ["Witnessed", "Told", "Discovered Independently", "Inferred", "Rumour", "Record/Archive", "Vision/Anomaly", "Unknown", "Other"];
const KNOW_ACC = ["Unknown", "Accurate", "Partially Accurate", "Inaccurate"];
const KNOW_COMP = ["Unknown", "Complete", "Partial", "Fragmentary"];

function slug(v) {
  return String(v || "").toLowerCase().replace(/[^a-z0-9]+/g, "-").replace(/^-|-$/g, "");
}

export async function openCreateEventModal({ defaultTimelineId = null, onSaved } = {}) {
  const [universes, timeSystems, timelines, projects] = await Promise.all([
    api.listUniverses({ sort: "name_asc" }),
    api.listTimeSystems(),
    api.listTimelines(),
    api.listProjects({ sort: "title_asc" }),
  ]);
  const { close, overlay } = openModal({
    title: "Create Timeline Event",
    subtitle: "Exact dates are optional — record approximate, disputed, legendary, or relative chronology freely.",
    size: "lg",
    bodyHtml: `
      <form id="ev-create-form" class="form-grid">
        <div class="form-row">
          <div class="field"><label class="field__label">Event Name *</label><input name="name" class="input" required placeholder="e.g. Shattering of the Spire" /></div>
          <div class="field"><label class="field__label">Category</label><select name="category" class="select">${EVENT_CATS.map((c) => `<option value="${c}">${c}</option>`).join("")}</select></div>
        </div>
        <div class="form-row">
          <div class="field"><label class="field__label">Universe</label><select name="universe_id" class="select"><option value="">Unassigned</option>${universes.map((u) => `<option value="${u.id}">${escapeHtml(u.name)}</option>`).join("")}</select></div>
          <div class="field"><label class="field__label">Primary Time System</label><select name="primary_time_system_id" class="select"><option value="">None / Undecided</option>${timeSystems.map((t) => `<option value="${t.id}">${escapeHtml(t.name)}</option>`).join("")}</select></div>
        </div>
        <div class="form-row">
          <div class="field"><label class="field__label">Primary Date Label</label><input name="primary_date_label" class="input" placeholder="e.g. Cycle 402, Day 14 (or leave blank)" /></div>
          <div class="field"><label class="field__label">Sort Position (optional numeric order)</label><input name="sort_order_num" type="number" step="any" class="input" placeholder="e.g. 402.14" /></div>
        </div>
        <div class="form-row">
          <div class="field"><label class="field__label">Date Precision</label><select name="date_precision" class="select">${PRECISIONS.map((p) => `<option value="${p}" ${p === "Approximate Date" ? "selected" : ""}>${p}</option>`).join("")}</select></div>
          <div class="field"><label class="field__label">Duration Type</label><select name="duration_type" class="select">${DUR_TYPES.map((d) => `<option value="${d}">${d}</option>`).join("")}</select></div>
        </div>
        <div class="form-row">
          <div class="field"><label class="field__label">Canon Status</label><select name="canon_status" class="select">${CANON_OPTS.map((c) => `<option value="${c}">${c}</option>`).join("")}</select></div>
          <div class="field"><label class="field__label">Assign to Timeline</label><select name="timeline_id" class="select"><option value="">None yet</option>${timelines.map((t) => `<option value="${t.id}" ${String(defaultTimelineId) === String(t.id) ? "selected" : ""}>${escapeHtml(t.name)} (${escapeHtml(t.timeline_type)})</option>`).join("")}</select></div>
        </div>
        <div class="form-row">
          <div class="field"><label class="field__label">Associated Project (optional)</label><select name="project_id" class="select"><option value="">None</option>${projects.map((p) => `<option value="${p.id}">${escapeHtml(p.title)}</option>`).join("")}</select></div>
          <div class="field" style="padding-top:24px;"><label style="display:flex;align-items:center;gap:8px;font-size:0.88rem;"><input type="checkbox" name="is_temporal_anomaly" /> Mark as Temporal Anomaly / Loop</label></div>
        </div>
        <div class="field"><label class="field__label">Description</label><textarea name="description" class="textarea" rows="3"></textarea></div>
        <div class="modal__footer">
          <button type="button" class="btn btn--ghost" data-modal-cancel>Cancel</button>
          <button type="submit" class="btn btn--primary">Create Event</button>
        </div>
      </form>
    `,
  });
  overlay.querySelector("[data-modal-cancel]").addEventListener("click", close);
  overlay.querySelector("#ev-create-form").addEventListener("submit", async (e) => {
    e.preventDefault();
    const fd = new FormData(e.target);
    try {
      const created = await api.createEvent({
        name: String(fd.get("name")),
        category: String(fd.get("category")),
        universe_id: fd.get("universe_id") ? Number(fd.get("universe_id")) : null,
        primary_time_system_id: fd.get("primary_time_system_id") ? Number(fd.get("primary_time_system_id")) : null,
        project_id: fd.get("project_id") ? Number(fd.get("project_id")) : null,
        timeline_ids: fd.get("timeline_id") ? [Number(fd.get("timeline_id"))] : [],
        primary_date_label: String(fd.get("primary_date_label") || ""),
        sort_order_num: fd.get("sort_order_num") ? Number(fd.get("sort_order_num")) : null,
        date_precision: String(fd.get("date_precision")),
        duration_type: String(fd.get("duration_type")),
        canon_status: String(fd.get("canon_status")),
        is_temporal_anomaly: fd.get("is_temporal_anomaly") === "on",
        description: String(fd.get("description") || ""),
      });
      close();
      showToast("Event created.", "success");
      onSaved?.(created);
    } catch (err) {
      showToast(err.message, "error");
    }
  });
}

async function openCreateTimelineModal(onSaved) {
  const [universes, timeSystems] = await Promise.all([api.listUniverses({ sort: "name_asc" }), api.listTimeSystems()]);
  const { close, overlay } = openModal({
    title: "Create Timeline",
    subtitle: "Create main, alternate, historical, simulation, branching, or time-loop chronologies.",
    bodyHtml: `
      <form id="tl-create-form" class="form-grid">
        <div class="field"><label class="field__label">Timeline Name *</label><input name="name" class="input" required placeholder="e.g. Prime Chronology" /></div>
        <div class="form-row">
          <div class="field"><label class="field__label">Type</label><select name="timeline_type" class="select">${TL_TYPES.map((t) => `<option value="${t}">${t}</option>`).join("")}</select></div>
          <div class="field"><label class="field__label">Status</label><select name="status" class="select">${TL_STATUSES.map((s) => `<option value="${s}">${s}</option>`).join("")}</select></div>
        </div>
        <div class="form-row">
          <div class="field"><label class="field__label">Universe</label><select name="universe_id" class="select"><option value="">Unassigned</option>${universes.map((u) => `<option value="${u.id}">${escapeHtml(u.name)}</option>`).join("")}</select></div>
          <div class="field"><label class="field__label">Primary Display Clock</label><select name="primary_time_system_id" class="select"><option value="">None</option>${timeSystems.map((t) => `<option value="${t.id}">${escapeHtml(t.name)}</option>`).join("")}</select></div>
        </div>
        <div class="field"><label class="field__label">Description</label><textarea name="description" class="textarea" rows="2"></textarea></div>
        <div class="modal__footer">
          <button type="button" class="btn btn--ghost" data-modal-cancel>Cancel</button>
          <button type="submit" class="btn btn--primary">Create Timeline</button>
        </div>
      </form>
    `,
  });
  overlay.querySelector("[data-modal-cancel]").addEventListener("click", close);
  overlay.querySelector("#tl-create-form").addEventListener("submit", async (e) => {
    e.preventDefault();
    const fd = new FormData(e.target);
    try {
      const created = await api.createTimeline({
        name: String(fd.get("name")),
        timeline_type: String(fd.get("timeline_type")),
        status: String(fd.get("status")),
        universe_id: fd.get("universe_id") ? Number(fd.get("universe_id")) : null,
        primary_time_system_id: fd.get("primary_time_system_id") ? Number(fd.get("primary_time_system_id")) : null,
        description: String(fd.get("description") || ""),
      });
      close();
      showToast("Timeline created.", "success");
      onSaved?.(created);
    } catch (err) { showToast(err.message, "error"); }
  });
}

async function openCreateTimeSystemModal(onSaved) {
  const universes = await api.listUniverses({ sort: "name_asc" });
  const { close, overlay } = openModal({
    title: "Create Time System / Calendar",
    subtitle: "Define custom fictional calendars — Earth time is never assumed.",
    size: "lg",
    bodyHtml: `
      <form id="ts-create-form" class="form-grid">
        <div class="form-row">
          <div class="field"><label class="field__label">Time System Name *</label><input name="name" class="input" required placeholder="e.g. Outer Dimension Clock" /></div>
          <div class="field"><label class="field__label">Calendar Name</label><input name="calendar_name" class="input" placeholder="e.g. Astral Reckoning" /></div>
        </div>
        <div class="form-row">
          <div class="field"><label class="field__label">Calendar Type</label><select name="calendar_type" class="select">${["Standard", "Planetary", "Civilizational", "Ancient", "Dimensional", "Custom"].map((t) => `<option value="${t}">${t}</option>`).join("")}</select></div>
          <div class="field"><label class="field__label">Scope</label><select name="scope_entity_type" class="select">${["Universe", "Dimension", "Realm", "Planet", "Civilization", "Location", "Artificial Environment", "Custom"].map((s) => `<option value="${s}">${s}</option>`).join("")}</select></div>
        </div>
        <div class="form-row">
          <div class="field"><label class="field__label">Universe</label><select name="universe_id" class="select"><option value="">Global / Unset</option>${universes.map((u) => `<option value="${u.id}">${escapeHtml(u.name)}</option>`).join("")}</select></div>
          <div class="field"><label class="field__label">Epoch / Starting Reference</label><input name="epoch_reference" class="input" placeholder="e.g. Founding of the First Beacon" /></div>
        </div>
        <div class="form-row">
          <div class="field"><label class="field__label">Year Length Note</label><input name="year_length_note" class="input" placeholder="e.g. 420 local days (or leave blank if undecided)" /></div>
          <div class="field"><label class="field__label">Day Length Note</label><input name="day_length_note" class="input" placeholder="e.g. 30 cycles" /></div>
        </div>
        <div class="field"><label class="field__label">Custom Months (one per line: Name: Days)</label><textarea name="months_text" class="textarea" rows="3" placeholder="Dawnmoon: 40&#10;Emberturn: 42"></textarea></div>
        <div class="field"><label class="field__label">Date Format Pattern</label><input name="date_format_pattern" class="input" placeholder="e.g. Year {Y}, {M} {D}" /></div>
        <label style="display:flex;align-items:center;gap:8px;font-size:0.86rem;"><input type="checkbox" name="is_complete" /> Calendar definition is complete</label>
        <div class="modal__footer">
          <button type="button" class="btn btn--ghost" data-modal-cancel>Cancel</button>
          <button type="submit" class="btn btn--primary">Create Time System</button>
        </div>
      </form>
    `,
  });
  overlay.querySelector("[data-modal-cancel]").addEventListener("click", close);
  overlay.querySelector("#ts-create-form").addEventListener("submit", async (e) => {
    e.preventDefault();
    const fd = new FormData(e.target);
    const months = String(fd.get("months_text") || "")
      .split("\n").map((l) => l.trim()).filter(Boolean)
      .map((line) => {
        const [nm, daysStr] = line.split(":");
        const d = parseInt((daysStr || "").trim(), 10);
        return { name: nm.trim(), days: Number.isNaN(d) ? null : d, notes: "" };
      });
    try {
      const created = await api.createTimeSystem({
        name: String(fd.get("name")),
        calendar_name: String(fd.get("calendar_name") || ""),
        calendar_type: String(fd.get("calendar_type")),
        scope_entity_type: String(fd.get("scope_entity_type")),
        universe_id: fd.get("universe_id") ? Number(fd.get("universe_id")) : null,
        epoch_reference: String(fd.get("epoch_reference") || ""),
        year_length_note: String(fd.get("year_length_note") || ""),
        day_length_note: String(fd.get("day_length_note") || ""),
        date_format_pattern: String(fd.get("date_format_pattern") || ""),
        is_complete: fd.get("is_complete") === "on",
        months,
      });
      close();
      showToast("Time system created.", "success");
      onSaved?.(created);
    } catch (err) { showToast(err.message, "error"); }
  });
}

export async function renderTimelineView(container) {
  const tv = state.timelineView;
  const rerun = () => {
    if (document.body.contains(container)) renderTimelineView(container);
  };

  if (tv.selectedEventId) {
    await renderEventDetail(container, tv.selectedEventId, rerun);
    return;
  }

  renderLoading(container, "Loading Timeline & Temporal Canon...");

  const tabsHtml = `
    <div class="section-bar" style="flex-wrap:wrap;gap:12px;">
      <div class="segmented" style="flex-wrap:wrap;">
        <button type="button" class="segmented__btn ${tv.tab === "main" ? "is-active" : ""}" data-tl-tab="main">Main Timeline</button>
        <button type="button" class="segmented__btn ${tv.tab === "parallel" ? "is-active" : ""}" data-tl-tab="parallel">Parallel Lanes</button>
        <button type="button" class="segmented__btn ${tv.tab === "systems" ? "is-active" : ""}" data-tl-tab="systems">Time Systems</button>
        <button type="button" class="segmented__btn ${tv.tab === "conversions" ? "is-active" : ""}" data-tl-tab="conversions">Conversions</button>
        <button type="button" class="segmented__btn ${tv.tab === "knowledge" ? "is-active" : ""}" data-tl-tab="knowledge">Knowledge</button>
        <button type="button" class="segmented__btn ${tv.tab === "warnings" ? "is-active" : ""}" data-tl-tab="warnings">Warnings</button>
      </div>
      <div class="action-row">
        <button type="button" class="btn btn--ghost btn--sm" data-action="new-ts">${icon("clock")} <span>Time System</span></button>
        <button type="button" class="btn btn--secondary btn--sm" data-action="new-tl">${icon("layers")} <span>Timeline</span></button>
        <button type="button" class="btn btn--primary btn--sm" data-action="new-ev">${icon("plus")} <span>New Event</span></button>
      </div>
    </div>
  `;

  let bodyHtml = "";
  let bindTab = () => {};

  try {
    if (tv.tab === "main") {
      const [evRes, universes, timelines, charRes, locs] = await Promise.all([
        api.listEvents({
          search: tv.search, universeId: tv.universeId, timelineId: tv.timelineId,
          characterId: tv.characterId, locationId: tv.locationId, category: tv.category,
          canonStatus: tv.canonStatus, precision: tv.precision, sort: tv.sort,
          limit: tv.pageSize, offset: tv.page * tv.pageSize,
        }),
        api.listUniverses({ sort: "name_asc" }),
        api.listTimelines(),
        api.listCharacters({ limit: 200, sort: "name_asc" }),
        api.listLocations({}),
      ]);
      const items = evRes.items || [];
      const chars = charRes.items || [];
      const totalPages = Math.max(1, Math.ceil((evRes.total || 0) / tv.pageSize));
      bodyHtml = `
        <div class="toolbar">
          <div class="search-box">
            <span class="search-box__icon">${icon("search")}</span>
            <input id="tl-ev-search" class="input" type="search" placeholder="Search events, dates, tags..." value="${escapeHtml(tv.search)}" />
          </div>
          <select id="tl-f-uni" class="select"><option value="">All Universes</option>${universes.map((u) => `<option value="${u.id}" ${String(tv.universeId) === String(u.id) ? "selected" : ""}>${escapeHtml(u.name)}</option>`).join("")}</select>
          <select id="tl-f-tl" class="select"><option value="">All Timelines</option>${timelines.map((t) => `<option value="${t.id}" ${String(tv.timelineId) === String(t.id) ? "selected" : ""}>${escapeHtml(t.name)}</option>`).join("")}</select>
          <select id="tl-f-ch" class="select"><option value="">All Characters</option>${chars.map((c) => `<option value="${c.id}" ${String(tv.characterId) === String(c.id) ? "selected" : ""}>${escapeHtml(c.full_name)}</option>`).join("")}</select>
          <select id="tl-f-loc" class="select"><option value="">All Locations</option>${locs.map((l) => `<option value="${l.id}" ${String(tv.locationId) === String(l.id) ? "selected" : ""}>${escapeHtml(l.name)}</option>`).join("")}</select>
          <select id="tl-f-prec" class="select"><option value="">Any Precision</option>${PRECISIONS.map((p) => `<option value="${p}" ${tv.precision === p ? "selected" : ""}>${p}</option>`).join("")}</select>
          <select id="tl-f-sort" class="select">
            <option value="chrono_asc" ${tv.sort === "chrono_asc" ? "selected" : ""}>Chronological</option>
            <option value="updated_desc" ${tv.sort === "updated_desc" ? "selected" : ""}>Recently Updated</option>
            <option value="name_asc" ${tv.sort === "name_asc" ? "selected" : ""}>Name (A–Z)</option>
          </select>
        </div>
        ${
          items.length
            ? `<div class="timeline-spine">${items.map((ev) => `
                <article class="timeline-card ${ev.is_temporal_anomaly ? "timeline-card--anomaly" : ""}" data-open-ev="${ev.id}">
                  <div class="section-bar" style="margin-bottom:4px;">
                    <div class="action-row" style="gap:8px;flex-wrap:wrap;">
                      <strong>${escapeHtml(ev.name)}</strong>
                      <span class="badge badge--novel">${escapeHtml(ev.category)}</span>
                      <span class="badge tl-prec-${slug(ev.date_precision)}">${escapeHtml(ev.date_precision)}</span>
                      <span class="badge canon-${slug(ev.canon_status)}">${escapeHtml(ev.canon_status)}</span>
                      ${ev.is_temporal_anomaly ? `<span class="badge badge--warning">Anomaly</span>` : ""}
                      ${ev.disputed_timestamp_count ? `<span class="badge tl-prec-disputed">${ev.disputed_timestamp_count} disputed clock(s)</span>` : ""}
                    </div>
                    <span style="font-size:0.84rem;color:var(--accent-secondary);font-weight:600;">${escapeHtml(ev.primary_date_label || "Date Undecided")}</span>
                  </div>
                  ${ev.description ? `<p style="font-size:0.86rem;color:var(--text-secondary);margin-bottom:6px;">${escapeHtml(ev.description)}</p>` : ""}
                  <div class="metric-chips">
                    ${ev.primary_time_system_name ? `<span class="metric-chip">${escapeHtml(ev.primary_time_system_name)}</span>` : ""}
                    ${ev.timeline_names.map((tn) => `<span class="metric-chip">${escapeHtml(tn)}</span>`).join("")}
                    <span class="metric-chip">${ev.participant_count} link(s)</span>
                    <span class="metric-chip">${ev.timestamp_count} clock(s)</span>
                  </div>
                </article>
              `).join("")}</div>
              ${totalPages > 1 ? `<div class="section-bar" style="justify-content:center;gap:12px;">
                <button type="button" class="btn btn--ghost btn--sm" data-ev-page="${tv.page - 1}" ${tv.page === 0 ? "disabled" : ""}>Previous</button>
                <span class="field__hint">Page ${tv.page + 1} of ${totalPages}</span>
                <button type="button" class="btn btn--ghost btn--sm" data-ev-page="${tv.page + 1}" ${tv.page + 1 >= totalPages ? "disabled" : ""}>Next</button>
              </div>` : ""}`
            : `<div class="empty-state">
                <div class="empty-state__icon">${icon("clock")}</div>
                <div class="empty-state__title">No events recorded yet</div>
                <p class="empty-state__desc">Add historical, personal, dimensional, or anomalous events — exact dates are never mandatory.</p>
                <button type="button" class="btn btn--primary btn--sm" data-action="new-ev">${icon("plus")} <span>Create First Event</span></button>
              </div>`
        }
      `;
      bindTab = () => {
        const si = container.querySelector("#tl-ev-search");
        si?.addEventListener("input", debounce(() => { tv.search = si.value; tv.page = 0; rerun(); }, 250));
        [["#tl-f-uni", "universeId"], ["#tl-f-tl", "timelineId"], ["#tl-f-ch", "characterId"], ["#tl-f-loc", "locationId"], ["#tl-f-prec", "precision"], ["#tl-f-sort", "sort"]]
          .forEach(([sel, key]) => container.querySelector(sel)?.addEventListener("change", (e) => { tv[key] = e.target.value; tv.page = 0; rerun(); }));
        container.querySelectorAll("[data-open-ev]").forEach((el) => el.addEventListener("click", () => { tv.selectedEventId = Number(el.dataset.openEv); rerun(); }));
        container.querySelectorAll("[data-ev-page]").forEach((b) => b.addEventListener("click", () => { tv.page = Number(b.dataset.evPage); rerun(); }));
      };
    } else if (tv.tab === "parallel") {
      const timelines = await api.listTimelines();
      const laneData = await Promise.all(timelines.map(async (tl) => ({ tl, events: (await api.listEvents({ timelineId: tl.id, limit: 40 })).items || [] })));
      let compareHtml = "";
      if (tv.compareA && tv.compareB && tv.compareA !== tv.compareB) {
        const cmp = await api.compareTimelines(Number(tv.compareA), Number(tv.compareB));
        compareHtml = `
          <div class="dashboard-grid" style="margin-top:14px;">
            <div class="panel panel__body--padded"><h4 class="panel__title">Only in ${escapeHtml(cmp.timeline_a.name)} (${cmp.only_in_a.length})</h4>${cmp.only_in_a.map((e) => `<div class="field__hint">• ${escapeHtml(e.name)}</div>`).join("") || `<p class="field__hint">None</p>`}</div>
            <div class="panel panel__body--padded"><h4 class="panel__title">Only in ${escapeHtml(cmp.timeline_b.name)} (${cmp.only_in_b.length})</h4>${cmp.only_in_b.map((e) => `<div class="field__hint">• ${escapeHtml(e.name)}</div>`).join("") || `<p class="field__hint">None</p>`}</div>
            <div class="panel panel__body--padded" style="grid-column:1 / -1;"><h4 class="panel__title">Shared Events (${cmp.shared_events.length})</h4>${cmp.shared_events.map((e) => `<span class="badge badge--series" style="margin-right:6px;">${escapeHtml(e.name)}</span>`).join("") || `<p class="field__hint">None</p>`}</div>
          </div>
        `;
      }
      bodyHtml = `
        ${
          laneData.length
            ? `<div class="timeline-lanes">${laneData.map(({ tl, events }) => `
                <section class="timeline-lane">
                  <div class="section-bar">
                    <div><strong>${escapeHtml(tl.name)}</strong><div class="field__hint">${escapeHtml(tl.timeline_type)} · ${escapeHtml(tl.status)}${tl.parent_timeline_name ? ` · Branched from ${escapeHtml(tl.parent_timeline_name)}` : ""}</div></div>
                    <div class="action-row" style="gap:4px;">
                      <button type="button" class="btn btn--ghost btn--sm" data-branch-tl="${tl.id}">Branch</button>
                      <button type="button" class="icon-btn" data-del-tl="${tl.id}">${icon("trash")}</button>
                    </div>
                  </div>
                  ${events.map((e) => `<button type="button" class="panel panel--interactive" style="padding:9px 12px;text-align:left;cursor:pointer;" data-open-ev="${e.id}"><div style="font-weight:600;font-size:0.86rem;">${escapeHtml(e.name)}</div><div class="field__hint">${escapeHtml(e.primary_date_label || e.date_precision)}</div></button>`).join("") || `<p class="field__hint">No events in this timeline yet.</p>`}
                </section>
              `).join("")}</div>
              <section class="panel panel__body--padded">
                <h3 class="panel__title" style="margin-bottom:8px;">Compare Two Timelines</h3>
                <div class="action-row" style="flex-wrap:wrap;gap:8px;">
                  <select id="cmp-a" class="select"><option value="">Select Timeline A...</option>${timelines.map((t) => `<option value="${t.id}" ${String(tv.compareA) === String(t.id) ? "selected" : ""}>${escapeHtml(t.name)}</option>`).join("")}</select>
                  <select id="cmp-b" class="select"><option value="">Select Timeline B...</option>${timelines.map((t) => `<option value="${t.id}" ${String(tv.compareB) === String(t.id) ? "selected" : ""}>${escapeHtml(t.name)}</option>`).join("")}</select>
                  <button type="button" class="btn btn--secondary btn--sm" id="btn-cmp-tl">Compare</button>
                </div>
                ${compareHtml}
              </section>`
            : `<div class="empty-state"><div class="empty-state__title">No timelines yet</div><p class="empty-state__desc">Create a Main timeline or branch alternate timelines.</p></div>`
        }
      `;
      bindTab = () => {
        container.querySelectorAll("[data-open-ev]").forEach((el) => el.addEventListener("click", () => { tv.selectedEventId = Number(el.dataset.openEv); rerun(); }));
        container.querySelectorAll("[data-del-tl]").forEach((b) => b.addEventListener("click", async () => {
          if (await confirmDialog({ title: "Delete Timeline?", message: "Removes the timeline container. Events remain safe in the database.", confirmText: "Delete", danger: true })) {
            await api.deleteTimeline(Number(b.dataset.delTl));
            rerun();
          }
        }));
        container.querySelectorAll("[data-branch-tl]").forEach((b) => b.addEventListener("click", () => {
          const srcId = Number(b.dataset.branchTl);
          const { close, overlay } = openModal({
            title: "Branch Timeline",
            bodyHtml: `<form id="branch-form" class="form-grid"><input name="name" class="input" required placeholder="New branch name *" /><textarea name="origin_note" class="textarea" rows="2" placeholder="Why did this timeline diverge?"></textarea><div class="modal__footer"><button type="button" class="btn btn--ghost" data-cancel>Cancel</button><button type="submit" class="btn btn--primary">Create Branch</button></div></form>`,
          });
          overlay.querySelector("[data-cancel]").addEventListener("click", close);
          overlay.querySelector("#branch-form").addEventListener("submit", async (e) => {
            e.preventDefault();
            const fd = new FormData(e.target);
            await api.branchTimeline(srcId, { name: String(fd.get("name")), origin_note: String(fd.get("origin_note") || "") });
            close();
            showToast("Branched timeline created.", "success");
            rerun();
          });
        }));
        container.querySelector("#btn-cmp-tl")?.addEventListener("click", () => {
          tv.compareA = container.querySelector("#cmp-a").value;
          tv.compareB = container.querySelector("#cmp-b").value;
          rerun();
        });
      };
    } else if (tv.tab === "systems") {
      const systems = await api.listTimeSystems();
      bodyHtml = systems.length
        ? `<div class="stack">${systems.map((ts) => `
            <article class="panel panel__body--padded">
              <div class="section-bar" style="margin-bottom:6px;">
                <div class="action-row" style="gap:8px;flex-wrap:wrap;">
                  <strong>${escapeHtml(ts.name)}</strong>
                  <span class="badge badge--novel">${escapeHtml(ts.calendar_type)}</span>
                  <span class="badge badge--series">${escapeHtml(ts.scope_entity_type)}</span>
                  ${ts.is_complete ? `<span class="badge rel-status-active">Complete</span>` : `<span class="badge badge--warning">Incomplete / Draft</span>`}
                </div>
                <button type="button" class="icon-btn" data-del-ts="${ts.id}">${icon("trash")}</button>
              </div>
              <div class="field__hint">${ts.calendar_name ? `Calendar: ${escapeHtml(ts.calendar_name)} · ` : ""}${ts.year_length_note ? `Year: ${escapeHtml(ts.year_length_note)} · ` : ""}${ts.day_length_note ? `Day: ${escapeHtml(ts.day_length_note)} · ` : ""}${ts.epoch_reference ? `Epoch: ${escapeHtml(ts.epoch_reference)}` : ""}</div>
              ${ts.months.length ? `<div class="metric-chips" style="margin-top:8px;">${ts.months.map((m) => `<span class="metric-chip">${escapeHtml(m.name)}${m.days ? `: ${m.days}d` : ""}</span>`).join("")}</div>` : ""}
              <div style="margin-top:10px;">
                <div class="field__label" style="margin-bottom:4px;">Custom Units (${ts.units.length})</div>
                <div class="metric-chips" style="margin-bottom:8px;">${ts.units.map((u) => `<span class="badge loc-type-pill">${escapeHtml(u.name)}${u.units_per_parent ? ` (${u.units_per_parent} / ${escapeHtml(u.parent_unit_name || "parent")})` : ""} <button type="button" style="border:none;background:transparent;color:inherit;cursor:pointer;padding:0;" data-del-unit="${u.id}">×</button></span>`).join("") || `<span class="field__hint">No custom units yet.</span>`}</div>
                <form class="action-row" style="flex-wrap:wrap;gap:6px;" data-add-unit-form="${ts.id}">
                  <input name="name" class="input" placeholder="Unit name (e.g. Pulse)" style="max-width:150px;" required />
                  <input name="units_per_parent" type="number" step="any" class="input" placeholder="Per parent" style="max-width:110px;" />
                  <input name="parent_unit_name" class="input" placeholder="Parent unit" style="max-width:130px;" />
                  <button type="submit" class="btn btn--secondary btn--sm">Add Unit</button>
                </form>
              </div>
            </article>
          `).join("")}</div>`
        : `<div class="empty-state"><div class="empty-state__title">No time systems yet</div><p class="empty-state__desc">Define custom planetary, dimensional, ancient, or standard calendars without Earth-time assumptions.</p><button type="button" class="btn btn--primary btn--sm" data-action="new-ts">${icon("plus")} <span>Create Time System</span></button></div>`;
      bindTab = () => {
        container.querySelectorAll("[data-del-ts]").forEach((b) => b.addEventListener("click", async () => {
          if (await confirmDialog({ title: "Delete Time System?", message: "Events keep their text date labels even if a time system is removed.", confirmText: "Delete", danger: true })) {
            await api.deleteTimeSystem(Number(b.dataset.delTs)); rerun();
          }
        }));
        container.querySelectorAll("[data-del-unit]").forEach((b) => b.addEventListener("click", async () => { await api.deleteTimeUnit(Number(b.dataset.delUnit)); rerun(); }));
        container.querySelectorAll("[data-add-unit-form]").forEach((f) => f.addEventListener("submit", async (e) => {
          e.preventDefault();
          const fd = new FormData(f);
          await api.addTimeUnit(Number(f.dataset.addUnitForm), {
            name: String(fd.get("name")),
            units_per_parent: fd.get("units_per_parent") ? Number(fd.get("units_per_parent")) : null,
            parent_unit_name: String(fd.get("parent_unit_name") || ""),
          });
          showToast("Time unit added.", "success"); rerun();
        }));
      };
    } else if (tv.tab === "conversions") {
      const [systems, convs] = await Promise.all([api.listTimeSystems(), api.listTimeConversions()]);
      bodyHtml = `
        <section class="panel panel__body--padded">
          <h3 class="panel__title" style="margin-bottom:10px;">Define Temporal Conversion Rule</h3>
          ${systems.length >= 2 ? `
            <form id="conv-create-form" class="form-grid">
              <div class="form-row">
                <select name="source_time_system_id" class="select" required>${systems.map((s) => `<option value="${s.id}">${escapeHtml(s.name)}</option>`).join("")}</select>
                <select name="target_time_system_id" class="select" required>${systems.map((s, i) => `<option value="${s.id}" ${i === 1 ? "selected" : ""}>${escapeHtml(s.name)}</option>`).join("")}</select>
              </div>
              <div class="form-row">
                <input name="source_quantity" type="number" step="any" class="input" value="1" required />
                <input name="source_unit" class="input" value="hour" placeholder="Source unit" required />
                <input name="target_quantity" type="number" step="any" class="input" value="12" required />
                <input name="target_unit" class="input" value="hour" placeholder="Target unit" required />
              </div>
              <div class="form-row">
                <select name="temporal_condition" class="select">${TEMP_CONDS.map((c) => `<option value="${c}">${c}</option>`).join("")}</select>
                <select name="conversion_type" class="select"><option value="constant">Constant Ratio</option><option value="variable">Variable Ratio</option><option value="conditional">Conditional</option></select>
              </div>
              <div class="form-row">
                <input name="condition_rules" class="input" placeholder="Condition rules (if variable)" />
                <input name="exceptions" class="input" placeholder="Exceptions (optional)" />
              </div>
              <label style="display:flex;align-items:center;gap:6px;font-size:0.84rem;"><input type="checkbox" name="is_ambiguous" /> Flag as ambiguous / disputed</label>
              <div><button type="submit" class="btn btn--primary btn--sm">Save Conversion Rule</button></div>
            </form>
          ` : `<p class="field__hint">Create at least two Time Systems first to define ratios between clocks.</p>`}
        </section>

        <div class="stack">
          ${convs.map((c) => `
            <article class="panel panel__body--padded">
              <div class="section-bar">
                <div>
                  <strong>${c.source_quantity} ${escapeHtml(c.source_unit)} (${escapeHtml(c.source_time_system_name)}) ↔ ${c.target_quantity} ${escapeHtml(c.target_unit)} (${escapeHtml(c.target_time_system_name)})</strong>
                  <div class="metric-chips" style="margin-top:6px;">
                    <span class="badge badge--novel">${escapeHtml(c.temporal_condition)}</span>
                    <span class="badge badge--series">${escapeHtml(c.conversion_type)}</span>
                    ${c.is_ambiguous ? `<span class="badge tl-prec-disputed">Ambiguous</span>` : ""}
                  </div>
                </div>
                <button type="button" class="icon-btn" data-del-conv="${c.id}">${icon("trash")}</button>
              </div>
              <form class="action-row" style="margin-top:10px;flex-wrap:wrap;gap:8px;" data-calc-form="${c.id}">
                <input name="val" type="number" step="any" class="input" value="1" style="max-width:100px;" />
                <select name="dir" class="select" style="max-width:220px;"><option value="forward">${escapeHtml(c.source_time_system_name)} → ${escapeHtml(c.target_time_system_name)}</option><option value="reverse">${escapeHtml(c.target_time_system_name)} → ${escapeHtml(c.source_time_system_name)}</option></select>
                <button type="submit" class="btn btn--secondary btn--sm">Calculate</button>
                <span class="field__hint" data-calc-out="${c.id}"></span>
              </form>
            </article>
          `).join("") || `<p class="field__hint">No conversion rules defined yet.</p>`}
        </div>
      `;
      bindTab = () => {
        container.querySelector("#conv-create-form")?.addEventListener("submit", async (e) => {
          e.preventDefault();
          const fd = new FormData(e.target);
          await api.createTimeConversion({
            source_time_system_id: Number(fd.get("source_time_system_id")),
            target_time_system_id: Number(fd.get("target_time_system_id")),
            source_quantity: Number(fd.get("source_quantity")),
            source_unit: String(fd.get("source_unit")),
            target_quantity: Number(fd.get("target_quantity")),
            target_unit: String(fd.get("target_unit")),
            temporal_condition: String(fd.get("temporal_condition")),
            conversion_type: String(fd.get("conversion_type")),
            condition_rules: String(fd.get("condition_rules") || ""),
            exceptions: String(fd.get("exceptions") || ""),
            is_ambiguous: fd.get("is_ambiguous") === "on",
          });
          showToast("Conversion rule saved.", "success"); rerun();
        });
        container.querySelectorAll("[data-del-conv]").forEach((b) => b.addEventListener("click", async () => { await api.deleteTimeConversion(Number(b.dataset.delConv)); rerun(); }));
        container.querySelectorAll("[data-calc-form]").forEach((f) => f.addEventListener("submit", async (e) => {
          e.preventDefault();
          const fd = new FormData(f);
          const id = Number(f.dataset.calcForm);
          const res = await api.calculateTimeConversion({ conversion_id: id, input_value: Number(fd.get("val")), direction: String(fd.get("dir")) });
          const out = container.querySelector(`[data-calc-out="${id}"]`);
          out.textContent = res.output_value === null
            ? `Stasis / non-linear (${res.warnings.join(" ")})`
            : `${res.input_value} ${res.input_unit} [${res.input_clock_name}] = ${res.output_value} ${res.output_unit} [${res.output_clock_name}]${res.warnings.length ? ` ⚠ ${res.warnings[0]}` : ""}`;
        }));
      };
    } else if (tv.tab === "knowledge") {
      const [records, charRes, evRes, timeSystems] = await Promise.all([
        api.listKnowledgeRecords(), api.listCharacters({ limit: 200 }), api.listEvents({ limit: 200 }), api.listTimeSystems(),
      ]);
      const chars = charRes.items || [];
      const evs = evRes.items || [];
      bodyHtml = `
        <div class="callout callout--info">${icon("info")}<div><strong>Knowledge Boundary Rule:</strong> An event occurring never means a character knows about it. Track when, how, and how accurately each character learned something.</div></div>
        <section class="panel panel__body--padded">
          <h3 class="panel__title" style="margin-bottom:8px;">Record Character Knowledge</h3>
          ${chars.length ? `
            <form id="kn-form" class="form-grid">
              <div class="form-row">
                <select name="character_id" class="select" required>${chars.map((c) => `<option value="${c.id}">${escapeHtml(c.full_name)}</option>`).join("")}</select>
                <select name="event_id" class="select"><option value="">Linked Event (optional)</option>${evs.map((e) => `<option value="${e.id}">${escapeHtml(e.name)}</option>`).join("")}</select>
              </div>
              <div class="form-row">
                <input name="information_title" class="input" required placeholder="What did they learn? *" />
                <input name="learned_date_label" class="input" placeholder="When? (in their clock)" />
              </div>
              <div class="form-row">
                <select name="how_learned" class="select">${KNOW_METHODS.map((m) => `<option value="${m}">${m}</option>`).join("")}</select>
                <select name="is_accurate" class="select">${KNOW_ACC.map((a) => `<option value="${a}">${a}</option>`).join("")}</select>
                <select name="completeness" class="select">${KNOW_COMP.map((c) => `<option value="${c}">${c}</option>`).join("")}</select>
                <select name="time_system_id" class="select"><option value="">Clock (optional)</option>${timeSystems.map((t) => `<option value="${t.id}">${escapeHtml(t.name)}</option>`).join("")}</select>
              </div>
              <textarea name="character_belief" class="textarea" rows="2" placeholder="Their interpretation or belief (even if inaccurate)..."></textarea>
              <div><button type="submit" class="btn btn--primary btn--sm">Save Knowledge Record</button></div>
            </form>
          ` : `<p class="field__hint">Create a character first in Character Studio.</p>`}
        </section>
        <div class="stack">${records.map((k) => `
          <article class="panel panel__body--padded">
            <div class="section-bar">
              <div><strong>${escapeHtml(k.character_name)}</strong> learned <em>${escapeHtml(k.information_title)}</em></div>
              <button type="button" class="icon-btn" data-del-kn="${k.id}">${icon("trash")}</button>
            </div>
            <div class="metric-chips" style="margin-top:6px;">
              <span class="badge badge--novel">${escapeHtml(k.how_learned)}</span>
              <span class="badge badge--series">Accuracy: ${escapeHtml(k.is_accurate)}</span>
              <span class="metric-chip">${escapeHtml(k.completeness)}</span>
              ${k.learned_date_label ? `<span class="metric-chip">${escapeHtml(k.learned_date_label)}</span>` : ""}
              ${k.event_name ? `<span class="metric-chip">Event: ${escapeHtml(k.event_name)}</span>` : ""}
            </div>
            ${k.character_belief ? `<p class="field__hint" style="margin-top:6px;">Belief: ${escapeHtml(k.character_belief)}</p>` : ""}
          </article>
        `).join("") || `<p class="field__hint">No character knowledge records yet.</p>`}</div>
      `;
      bindTab = () => {
        container.querySelector("#kn-form")?.addEventListener("submit", async (e) => {
          e.preventDefault();
          const fd = new FormData(e.target);
          await api.createKnowledgeRecord({
            character_id: Number(fd.get("character_id")),
            event_id: fd.get("event_id") ? Number(fd.get("event_id")) : null,
            information_title: String(fd.get("information_title")),
            learned_date_label: String(fd.get("learned_date_label") || ""),
            time_system_id: fd.get("time_system_id") ? Number(fd.get("time_system_id")) : null,
            how_learned: String(fd.get("how_learned")),
            is_accurate: String(fd.get("is_accurate")),
            completeness: String(fd.get("completeness")),
            character_belief: String(fd.get("character_belief") || ""),
          });
          showToast("Knowledge record saved.", "success"); rerun();
        });
        container.querySelectorAll("[data-del-kn]").forEach((b) => b.addEventListener("click", async () => { await api.deleteKnowledgeRecord(Number(b.dataset.delKn)); rerun(); }));
      };
    } else if (tv.tab === "warnings") {
      const warnings = await api.listTemporalWarnings();
      bodyHtml = warnings.length
        ? `<div class="stack">${warnings.map((w) => `
            <article class="warn-card warn-card--${w.severity}">
              <div class="action-row" style="gap:8px;margin-bottom:4px;">
                <span class="badge ${w.severity === "error" ? "badge--danger" : w.severity === "warning" ? "tl-prec-disputed" : "loc-type-pill"}">${escapeHtml(w.severity.toUpperCase())}</span>
                <strong>${escapeHtml(w.code)}</strong>
              </div>
              <p style="font-size:0.88rem;color:var(--text-secondary);">${escapeHtml(w.message)}</p>
            </article>
          `).join("")}</div>`
        : `<div class="empty-state"><div class="empty-state__title">No chronology warnings detected</div><p class="empty-state__desc">Storyverse checks circular event ordering, disputed timestamps, conflicting source dates, missing clocks, ambiguous conversions, and uncorrected false beliefs.</p></div>`;
    }
  } catch (err) {
    renderErrorState(container, err.message, rerun);
    return;
  }

  container.innerHTML = `<div class="stack view-enter">${tabsHtml}${bodyHtml}</div>`;
  container.querySelectorAll("[data-tl-tab]").forEach((b) => b.addEventListener("click", () => { tv.tab = b.dataset.tlTab; rerun(); }));
  container.querySelectorAll('[data-action="new-ev"]').forEach((b) => b.addEventListener("click", () => openCreateEventModal({ onSaved: (ev) => { tv.selectedEventId = ev.id; rerun(); } })));
  container.querySelectorAll('[data-action="new-tl"]').forEach((b) => b.addEventListener("click", () => openCreateTimelineModal(rerun)));
  container.querySelectorAll('[data-action="new-ts"]').forEach((b) => b.addEventListener("click", () => openCreateTimeSystemModal(rerun)));
  bindTab();
}

async function renderEventDetail(container, eventId, rerun) {
  renderLoading(container, "Opening event dossier...");
  let ev, timeSystems, allEvents, charRes, locs, timelines;
  try {
    [ev, timeSystems, allEvents, charRes, locs, timelines] = await Promise.all([
      api.getEvent(eventId), api.listTimeSystems(), api.listEvents({ limit: 200 }),
      api.listCharacters({ limit: 200, sort: "name_asc" }), api.listLocations({}), api.listTimelines(),
    ]);
  } catch (err) {
    renderErrorState(container, err.message, () => { state.timelineView.selectedEventId = null; rerun(); });
    return;
  }
  const tv = state.timelineView;
  const chars = charRes.items || [];
  container.innerHTML = `
    <div class="stack view-enter">
      <div class="section-bar">
        <button type="button" class="btn btn--ghost btn--sm" id="ev-back">${icon("arrowLeft")} <span>Back to Timeline</span></button>
        <button type="button" class="btn btn--danger btn--sm" id="ev-del">${icon("trash")} <span>Delete Event</span></button>
      </div>
      <section class="panel panel__body--padded">
        <h2 style="font-size:1.4rem;font-weight:800;margin-bottom:6px;">${escapeHtml(ev.name)}</h2>
        <div class="metric-chips" style="margin-bottom:14px;">
          <span class="badge badge--novel">${escapeHtml(ev.category)}</span>
          <span class="badge tl-prec-${slug(ev.date_precision)}">${escapeHtml(ev.date_precision)}</span>
          <span class="badge canon-${slug(ev.canon_status)}">${escapeHtml(ev.canon_status)}</span>
          ${ev.is_temporal_anomaly ? `<span class="badge badge--warning">Temporal Anomaly</span>` : ""}
        </div>
        <form id="ev-edit-form" class="form-grid">
          <div class="form-row">
            <div class="field"><label class="field__label">Primary Date Label</label><input name="primary_date_label" class="input" value="${escapeHtml(ev.primary_date_label)}" /></div>
            <div class="field"><label class="field__label">Precision</label><select name="date_precision" class="select">${PRECISIONS.map((p) => `<option value="${p}" ${ev.date_precision === p ? "selected" : ""}>${p}</option>`).join("")}</select></div>
            <div class="field"><label class="field__label">Canon Status</label><select name="canon_status" class="select">${CANON_OPTS.map((c) => `<option value="${c}" ${ev.canon_status === c ? "selected" : ""}>${c}</option>`).join("")}</select></div>
          </div>
          <div class="form-row">
            <div class="field"><label class="field__label">Earliest Possible</label><input name="earliest_date_label" class="input" value="${escapeHtml(ev.earliest_date_label)}" /></div>
            <div class="field"><label class="field__label">Latest Possible</label><input name="latest_date_label" class="input" value="${escapeHtml(ev.latest_date_label)}" /></div>
            <div class="field"><label class="field__label">Estimated Date</label><input name="estimated_date_label" class="input" value="${escapeHtml(ev.estimated_date_label)}" /></div>
          </div>
          <div class="field"><label class="field__label">Description</label><textarea name="description" class="textarea" rows="3">${escapeHtml(ev.description)}</textarea></div>
          <div class="field"><label class="field__label">Uncertainty / Notes</label><textarea name="uncertainty_notes" class="textarea" rows="2">${escapeHtml(ev.uncertainty_notes)}</textarea></div>
          <div><button type="submit" class="btn btn--primary btn--sm">Save Event</button></div>
        </form>
      </section>

      <div class="dashboard-grid">
        <!-- Multiple Clocks / Timestamps -->
        <section class="panel panel__body--padded">
          <h3 class="panel__title" style="margin-bottom:8px;">Multi-Clock Timestamps (${ev.timestamps.length})</h3>
          <div class="stack" style="gap:8px;margin-bottom:12px;">
            ${ev.timestamps.map((t) => `<div class="ordered-row" style="padding:10px 12px;"><div class="ordered-row__main"><strong>${escapeHtml(t.date_label)}${t.elapsed_label ? ` (${escapeHtml(t.elapsed_label)})` : ""}</strong><div class="ordered-row__meta"><span>${escapeHtml(t.clock_role)}</span>${t.time_system_name ? `<span>${escapeHtml(t.time_system_name)}</span>` : ""}${t.is_disputed ? `<span class="badge tl-prec-disputed">Disputed</span>` : ""}</div></div><button type="button" class="icon-btn" data-del-evts="${t.id}">${icon("trash")}</button></div>`).join("") || `<p class="field__hint">Record experienced vs reference clocks or conflicting proposed dates here.</p>`}
          </div>
          <form id="ev-ts-form" class="form-grid">
            <div class="form-row">
              <select name="clock_role" class="select">${CLOCK_ROLES.map((r) => `<option value="${r}">${r}</option>`).join("")}</select>
              <select name="time_system_id" class="select"><option value="">Time System</option>${timeSystems.map((s) => `<option value="${s.id}">${escapeHtml(s.name)}</option>`).join("")}</select>
            </div>
            <div class="form-row">
              <input name="date_label" class="input" required placeholder="Timestamp label *" />
              <input name="elapsed_label" class="input" placeholder="Elapsed (e.g. 12 hours local)" />
            </div>
            <label style="display:flex;align-items:center;gap:6px;font-size:0.84rem;"><input type="checkbox" name="is_disputed" /> Mark as disputed / conflicting</label>
            <button type="submit" class="btn btn--secondary btn--sm">Add Clock Reading</button>
          </form>
        </section>

        <!-- Participants -->
        <section class="panel panel__body--padded">
          <h3 class="panel__title" style="margin-bottom:8px;">Participants &amp; Entities (${ev.participants.length})</h3>
          <div class="stack" style="gap:8px;margin-bottom:12px;">
            ${ev.participants.map((p) => `<div class="ordered-row" style="padding:10px 12px;"><div class="ordered-row__main"><strong>${escapeHtml(p.entity_label)}</strong><div class="ordered-row__meta"><span>${escapeHtml(p.entity_type)}</span><span>${escapeHtml(p.role)}</span></div></div><button type="button" class="icon-btn" data-del-part="${p.id}">${icon("trash")}</button></div>`).join("") || `<p class="field__hint">No entities linked yet.</p>`}
          </div>
          <form id="ev-part-form" class="form-grid">
            <div class="form-row">
              <select name="character_id" class="select"><option value="">Pick character...</option>${chars.map((c) => `<option value="${c.id}">${escapeHtml(c.full_name)}</option>`).join("")}</select>
              <select name="role" class="select">${PART_ROLES.map((r) => `<option value="${r}">${r}</option>`).join("")}</select>
            </div>
            <div class="form-row">
              <select name="location_id" class="select"><option value="">...or pick location</option>${locs.map((l) => `<option value="${l.id}">${escapeHtml(l.name)}</option>`).join("")}</select>
              <button type="submit" class="btn btn--secondary btn--sm">Link Entity</button>
            </div>
          </form>
        </section>
      </div>

      <!-- Relative Ordering & Chronology Sources -->
      <div class="dashboard-grid">
        <section class="panel panel__body--padded">
          <h3 class="panel__title" style="margin-bottom:8px;">Event Ordering &amp; Links (${ev.outgoing_relations.length + ev.incoming_relations.length})</h3>
          <div class="stack" style="gap:6px;margin-bottom:12px;">
            ${ev.outgoing_relations.map((r) => `<div class="ordered-row" style="padding:8px 12px;"><span>This event <strong>${escapeHtml(r.relation_type)}</strong> ${escapeHtml(r.target_event_name)}</span><button type="button" class="icon-btn" data-del-evrel="${r.id}">${icon("trash")}</button></div>`).join("")}
            ${ev.incoming_relations.map((r) => `<div class="ordered-row" style="padding:8px 12px;"><span>${escapeHtml(r.source_event_name)} <strong>${escapeHtml(r.relation_type)}</strong> this event</span><button type="button" class="icon-btn" data-del-evrel="${r.id}">${icon("trash")}</button></div>`).join("")}
          </div>
          <form id="ev-rel-form" class="action-row" style="flex-wrap:wrap;gap:6px;">
            <select name="relation_type" class="select">${EV_REL_TYPES.map((t) => `<option value="${t}">${t}</option>`).join("")}</select>
            <select name="target_event_id" class="select" required><option value="">Target event...</option>${(allEvents.items || []).filter((x) => x.id !== ev.id).map((x) => `<option value="${x.id}">${escapeHtml(x.name)}</option>`).join("")}</select>
            <button type="submit" class="btn btn--secondary btn--sm">Add Relation</button>
          </form>
        </section>

        <section class="panel panel__body--padded">
          <h3 class="panel__title" style="margin-bottom:8px;">Chronology Sources (${ev.sources.length})</h3>
          <div class="stack" style="gap:6px;margin-bottom:12px;">
            ${ev.sources.map((s) => `<div class="ordered-row" style="padding:8px 12px;"><div><strong>${escapeHtml(s.source_label)}</strong>${s.proposed_date_label ? ` — ${escapeHtml(s.proposed_date_label)}` : ""}</div><button type="button" class="icon-btn" data-del-src="${s.id}">${icon("trash")}</button></div>`).join("") || `<p class="field__hint">Conflicting proposed dates are preserved side by side.</p>`}
          </div>
          <form id="ev-src-form" class="form-grid">
            <div class="form-row">
              <input name="source_label" class="input" required placeholder="Source label *" />
              <input name="proposed_date_label" class="input" placeholder="Proposed date" />
            </div>
            <button type="submit" class="btn btn--secondary btn--sm">Add Source</button>
          </form>
        </section>
      </div>
    </div>
  `;

  container.querySelector("#ev-back").addEventListener("click", () => { tv.selectedEventId = null; rerun(); });
  container.querySelector("#ev-del").addEventListener("click", async () => {
    if (await confirmDialog({ title: "Delete Event?", message: "Removes this event and its timestamps/links.", confirmText: "Delete", danger: true })) {
      await api.deleteEvent(ev.id); tv.selectedEventId = null; showToast("Event deleted.", "success"); rerun();
    }
  });
  container.querySelector("#ev-edit-form").addEventListener("submit", async (e) => {
    e.preventDefault();
    const fd = new FormData(e.target);
    await api.updateEvent(ev.id, {
      primary_date_label: String(fd.get("primary_date_label") || ""),
      date_precision: String(fd.get("date_precision")),
      canon_status: String(fd.get("canon_status")),
      earliest_date_label: String(fd.get("earliest_date_label") || ""),
      latest_date_label: String(fd.get("latest_date_label") || ""),
      estimated_date_label: String(fd.get("estimated_date_label") || ""),
      description: String(fd.get("description") || ""),
      uncertainty_notes: String(fd.get("uncertainty_notes") || ""),
    });
    showToast("Event updated.", "success"); rerun();
  });
  container.querySelector("#ev-ts-form").addEventListener("submit", async (e) => {
    e.preventDefault();
    const fd = new FormData(e.target);
    await api.addEventTimestamp(ev.id, {
      clock_role: String(fd.get("clock_role")),
      time_system_id: fd.get("time_system_id") ? Number(fd.get("time_system_id")) : null,
      date_label: String(fd.get("date_label")),
      elapsed_label: String(fd.get("elapsed_label") || ""),
      is_disputed: fd.get("is_disputed") === "on",
    });
    showToast("Clock timestamp added.", "success"); rerun();
  });
  container.querySelectorAll("[data-del-evts]").forEach((b) => b.addEventListener("click", async () => { await api.deleteEventTimestamp(Number(b.dataset.delEvts)); rerun(); }));
  container.querySelector("#ev-part-form").addEventListener("submit", async (e) => {
    e.preventDefault();
    const fd = new FormData(e.target);
    const chId = fd.get("character_id"), lId = fd.get("location_id");
    if (!chId && !lId) { showToast("Pick a character or location.", "info"); return; }
    try {
      await api.addEventParticipant(ev.id, {
        entity_type: chId ? "character" : "location",
        entity_id: Number(chId || lId),
        role: String(fd.get("role")),
      });
      showToast("Entity linked.", "success"); rerun();
    } catch (err) { showToast(err.message, "error"); }
  });
  container.querySelectorAll("[data-del-part]").forEach((b) => b.addEventListener("click", async () => { await api.deleteEventParticipant(Number(b.dataset.delPart)); rerun(); }));
  container.querySelector("#ev-rel-form").addEventListener("submit", async (e) => {
    e.preventDefault();
    const fd = new FormData(e.target);
    try {
      await api.addEventRelationship({ source_event_id: ev.id, target_event_id: Number(fd.get("target_event_id")), relation_type: String(fd.get("relation_type")) });
      showToast("Event relationship added.", "success"); rerun();
    } catch (err) { showToast(err.message, "error"); }
  });
  container.querySelectorAll("[data-del-evrel]").forEach((b) => b.addEventListener("click", async () => { await api.deleteEventRelationship(Number(b.dataset.delEvrel)); rerun(); }));
  container.querySelector("#ev-src-form").addEventListener("submit", async (e) => {
    e.preventDefault();
    const fd = new FormData(e.target);
    await api.addChronologySource(ev.id, { source_label: String(fd.get("source_label")), proposed_date_label: String(fd.get("proposed_date_label") || "") });
    showToast("Source added.", "success"); rerun();
  });
  container.querySelectorAll("[data-del-src]").forEach((b) => b.addEventListener("click", async () => { await api.deleteChronologySource(Number(b.dataset.delSrc)); rerun(); }));
}
