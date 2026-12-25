/**
 * Storyverse V0.9 — Search & Continuity Engine
 * Tabs: Global FTS5 Search, Issues Dashboard, Knowledge Graph, Plot Threads,
 * Canon Audit, Character Continuity Reports, Change Impact, Duplicates/Orphans, Analysis History.
 */

import { api } from "../api.js";
import { navigate } from "../router.js";
import { state } from "../state.js";
import {
  confirmDialog,
  escapeHtml,
  formatDateTime,
  icon,
  openModal,
  renderErrorState,
  renderLoading,
  showToast,
} from "../ui.js";

const CATS = ["Character", "Knowledge", "Timeline", "World", "Lore", "Story"];
const SEVS = ["Critical", "High", "Medium", "Low", "Informational"];
const ISSUE_STATUSES = ["New", "Under Review", "Confirmed", "Intentional", "Resolved", "Dismissed", "Needs More Information"];
const THREAD_CATS = ["Mystery", "Foreshadowing", "Unresolved Conflict", "Character Goal", "Promise", "Secret", "Prophecy", "Investigation", "Setup & Payoff", "Long-Term Arc"];
const THREAD_STATUSES = ["Planned", "Introduced", "Developing", "Complicated", "Resolved", "Abandoned", "Intentionally Unresolved", "Deferred to Future Story"];

function highlight(text, query) {
  const safe = escapeHtml(text || "");
  const clean = (query || "").trim().replace(/^"|"$/g, "");
  if (!clean) return safe;
  const words = clean.split(/\s+/).filter((w) => w.length >= 2).map((w) => w.replace(/[.*+?^${}()|[\]\\]/g, "\\$&"));
  if (!words.length) return safe;
  return safe.replace(new RegExp(`(${words.join("|")})`, "gi"), `<mark class="search-hl">$1</mark>`);
}

function openRecord(entityType, entityId, routeHint) {
  const et = String(entityType || "").toLowerCase();
  if (et === "character") navigate("characters", { characterId: entityId, characterTab: "overview" });
  else if (et === "universe") navigate("universes", { universeId: entityId, resetHierarchy: true });
  else if (et === "location") navigate("worlds", { locationId: entityId, civId: null, speciesId: null });
  else if (et === "lore" || et === "faction" || et === "technology" || et === "artifact") navigate("lore", { loreId: entityId });
  else if (et === "bloodline") navigate("relationships", { bloodlineId: entityId, relId: null });
  else if (et === "event") navigate("timeline", { eventId: entityId });
  else if (et === "chapter") navigate("stories", { chapterId: entityId });
  else navigate(routeHint || "dashboard");
}

function renderGraphSvg(graph) {
  if (!graph.nodes.length) return `<p class="field__hint" style="padding:22px;">No connected entities found yet. Create links between characters, events, lore, locations, or chapters to explore the graph.</p>`;
  const cx = 390, cy = 220, rad = Math.min(170, 95 + graph.nodes.length * 4);
  const pos = new Map();
  graph.nodes.forEach((n, idx) => {
    const angle = (Math.PI * 2 * idx) / graph.nodes.length - Math.PI / 2;
    pos.set(n.id, { x: cx + rad * Math.cos(angle), y: cy + rad * Math.sin(angle) });
  });
  const edges = graph.edges.map((e) => {
    const a = pos.get(e.source), b = pos.get(e.target);
    if (!a || !b) return "";
    return `<line x1="${a.x.toFixed(1)}" y1="${a.y.toFixed(1)}" x2="${b.x.toFixed(1)}" y2="${b.y.toFixed(1)}" stroke="#8b5cf6" stroke-opacity="0.55" stroke-width="1.5" />
      <text x="${((a.x + b.x) / 2).toFixed(1)}" y="${((a.y + b.y) / 2 - 4).toFixed(1)}" text-anchor="middle" fill="#cbd5e1" font-size="9">${escapeHtml(e.label)}</text>`;
  }).join("");
  const nodes = graph.nodes.map((n) => {
    const p = pos.get(n.id);
    const fill = n.entity_type === "character" ? "#312e81" : n.entity_type === "event" ? "#701a75" : n.entity_type === "lore" ? "#1e3a8a" : n.entity_type === "location" ? "#064e3b" : "#3f3f46";
    return `<g data-gn-type="${escapeHtml(n.entity_type)}" data-gn-id="${n.entity_id}" style="cursor:pointer;">
      <circle cx="${p.x.toFixed(1)}" cy="${p.y.toFixed(1)}" r="18" fill="${fill}" stroke="#c4b5fd" stroke-width="1.8" />
      <text x="${p.x.toFixed(1)}" y="${(p.y + 3).toFixed(1)}" text-anchor="middle" fill="#fff" font-size="9" font-weight="700">${escapeHtml(n.entity_type.slice(0, 3).toUpperCase())}</text>
      <text x="${p.x.toFixed(1)}" y="${(p.y + 31).toFixed(1)}" text-anchor="middle" fill="#e2e8f0" font-size="10">${escapeHtml(n.label.slice(0, 18))}</text>
    </g>`;
  }).join("");
  return `<div class="graph-svg-wrap"><svg viewBox="0 0 780 440">${edges}${nodes}</svg></div>`;
}

export async function renderContinuityView(container) {
  const cv = state.continuityView;
  const rerun = () => {
    if (document.body.contains(container)) renderContinuityView(container);
  };

  renderLoading(container, "Loading Search & Continuity Engine...");

  const tabsHtml = `
    <div class="section-bar" style="flex-wrap:wrap;gap:10px;">
      <div class="segmented" style="flex-wrap:wrap;">
        ${[["search", "Global Search"], ["issues", "Issues"], ["graph", "Knowledge Graph"], ["threads", "Plot Threads"], ["canon", "Canon Audit"], ["reports", "Char Reports"], ["impact", "Impact"], ["duplicates", "Duplicates"], ["runs", "Scan History"]]
          .map(([id, lbl]) => `<button type="button" class="segmented__btn ${cv.tab === id ? "is-active" : ""}" data-c-tab="${id}">${lbl}</button>`).join("")}
      </div>
      <button type="button" class="btn btn--primary btn--sm" id="btn-run-scan">${icon("shield")} <span>Run Continuity Scan</span></button>
    </div>
  `;

  let bodyHtml = "";
  let bindTab = () => {};

  try {
    if (cv.tab === "search") {
      const [universes, res] = await Promise.all([
        api.listUniverses({ sort: "name_asc" }),
        cv.q.trim() ? api.globalSearch({ q: cv.q, universeId: cv.universeId, entityType: cv.entityType, canonStatus: cv.canonStatus }) : Promise.resolve({ items: [], total: 0 }),
      ]);
      bodyHtml = `
        <form id="gs-form" class="toolbar">
          <div class="search-box">
            <span class="search-box__icon">${icon("search")}</span>
            <input id="gs-input" class="input" type="search" placeholder='Search across ALL modules (supports "exact phrase" and multi-keyword)...' value="${escapeHtml(cv.q)}" />
          </div>
          <select id="gs-uni" class="select"><option value="">All Universes</option>${universes.map((u) => `<option value="${u.id}" ${String(cv.universeId) === String(u.id) ? "selected" : ""}>${escapeHtml(u.name)}</option>`).join("")}</select>
          <select id="gs-type" class="select"><option value="">All Types</option>${["universe", "series", "project", "part", "chapter", "scene", "character", "bloodline", "location", "civilization", "species", "lore", "event", "timeline", "knowledge", "plot_thread"].map((t) => `<option value="${t}" ${cv.entityType === t ? "selected" : ""}>${t}</option>`).join("")}</select>
          <button type="submit" class="btn btn--primary btn--sm">Search</button>
        </form>
        ${res.items.length ? `<div class="stack">${res.items.map((hit) => `
          <article class="panel panel--interactive panel__body--padded" style="cursor:pointer;" data-hit-et="${escapeHtml(hit.entity_type)}" data-hit-id="${hit.entity_id}" data-hit-rt="${escapeHtml(hit.route_hint)}">
            <div class="section-bar" style="margin-bottom:4px;">
              <strong>${highlight(hit.title, cv.q)}</strong>
              <div class="action-row" style="gap:6px;">
                <span class="badge badge--novel">${escapeHtml(hit.entity_type)}</span>
                ${hit.canon_status ? `<span class="badge badge--series">${escapeHtml(hit.canon_status)}</span>` : ""}
              </div>
            </div>
            <p style="font-size:0.86rem;color:var(--text-secondary);">${highlight(hit.excerpt, cv.q)}</p>
            ${hit.universe_name ? `<div class="field__hint" style="margin-top:4px;">Universe: ${escapeHtml(hit.universe_name)}</div>` : ""}
          </article>
        `).join("")}</div>` : `<div class="empty-state"><div class="empty-state__title">${cv.q ? "No matches found" : "Unified SQLite FTS5 Search"}</div><p class="empty-state__desc">Search universes, books, chapters, prose, scenes, characters, bloodlines, worlds, lore, events, knowledge records, and plot threads locally.</p></div>`}
      `;
      bindTab = () => {
        container.querySelector("#gs-form").addEventListener("submit", (e) => {
          e.preventDefault();
          cv.q = container.querySelector("#gs-input").value;
          cv.universeId = container.querySelector("#gs-uni").value;
          cv.entityType = container.querySelector("#gs-type").value;
          rerun();
        });
        container.querySelectorAll("[data-hit-et]").forEach((el) => el.addEventListener("click", () => openRecord(el.dataset.hitEt, Number(el.dataset.hitId), el.dataset.hitRt)));
      };
    } else if (cv.tab === "issues") {
      const issues = await api.listContinuityIssues({ category: cv.issueCategory, severity: cv.issueSeverity, status: cv.issueStatus, search: cv.issueSearch });
      bodyHtml = `
        <div class="toolbar">
          <input id="is-q" class="input" placeholder="Search issues..." value="${escapeHtml(cv.issueSearch)}" />
          <select id="is-cat" class="select"><option value="">All Categories</option>${CATS.map((c) => `<option value="${c}" ${cv.issueCategory === c ? "selected" : ""}>${c}</option>`).join("")}</select>
          <select id="is-sev" class="select"><option value="">All Severities</option>${SEVS.map((s) => `<option value="${s}" ${cv.issueSeverity === s ? "selected" : ""}>${s}</option>`).join("")}</select>
          <select id="is-st" class="select"><option value="">All Statuses</option>${ISSUE_STATUSES.map((s) => `<option value="${s}" ${cv.issueStatus === s ? "selected" : ""}>${s}</option>`).join("")}</select>
        </div>
        ${issues.length ? `<div class="stack">${issues.map((iss) => `
          <article class="panel panel__body--padded">
            <div class="section-bar" style="margin-bottom:6px;flex-wrap:wrap;gap:8px;">
              <div class="action-row" style="gap:6px;flex-wrap:wrap;">
                <span class="badge sev-${iss.severity.toLowerCase()}">${escapeHtml(iss.severity)}</span>
                <span class="badge badge--novel">${escapeHtml(iss.category)}</span>
                <span class="badge badge--series">${escapeHtml(iss.confidence)}</span>
                <strong>${escapeHtml(iss.title)}</strong>
              </div>
              <select class="select" style="max-width:190px;" data-iss-status="${iss.id}">
                ${ISSUE_STATUSES.map((s) => `<option value="${s}" ${iss.status === s ? "selected" : ""}>${s}</option>`).join("")}
              </select>
            </div>
            <p style="font-size:0.86rem;color:var(--text-secondary);margin-bottom:8px;">${escapeHtml(iss.explanation)}</p>
            ${iss.evidence.length ? `<div class="stack" style="gap:6px;margin-bottom:8px;">${iss.evidence.map((ev) => `
              <div class="evidence-box">
                <button type="button" class="breadcrumb-bar__btn" data-open-ev-et="${escapeHtml(ev.entity_type)}" data-open-ev-id="${ev.entity_id}">${escapeHtml(ev.entity_label)}</button>
                <span class="field__hint"> · ${escapeHtml(ev.evidence_role)}${ev.canon_status ? ` [${escapeHtml(ev.canon_status)}]` : ""}</span>
                <div class="field__hint">${escapeHtml(ev.excerpt)}</div>
              </div>
            `).join("")}</div>` : ""}
            ${iss.intentional_explanation ? `<div class="field__hint"><strong>Intentional Note:</strong> ${escapeHtml(iss.intentional_explanation)}</div>` : ""}
          </article>
        `).join("")}</div>` : `<div class="empty-state"><div class="empty-state__title">No continuity issues found</div><p class="empty-state__desc">Click "Run Continuity Scan" to inspect Character, Knowledge, Timeline, World, Lore, and Story continuity with full evidence traceability.</p></div>`}
      `;
      bindTab = () => {
        ["#is-cat", "#is-sev", "#is-st"].forEach((s, i) => container.querySelector(s)?.addEventListener("change", (e) => {
          if (i === 0) cv.issueCategory = e.target.value;
          else if (i === 1) cv.issueSeverity = e.target.value;
          else cv.issueStatus = e.target.value;
          rerun();
        }));
        container.querySelector("#is-q")?.addEventListener("keydown", (e) => { if (e.key === "Enter") { cv.issueSearch = e.target.value; rerun(); } });
        container.querySelectorAll("[data-open-ev-et]").forEach((b) => b.addEventListener("click", () => openRecord(b.dataset.openEvEt, Number(b.dataset.openEvId))));
        container.querySelectorAll("[data-iss-status]").forEach((sel) => sel.addEventListener("change", async () => {
          const newStatus = sel.value;
          let explanation = undefined;
          if (newStatus === "Intentional") {
            explanation = window.prompt("Optional explanation for why this is intentional (preserved in history):") || "";
          }
          await api.updateContinuityIssue(Number(sel.dataset.issStatus), { status: newStatus, intentional_explanation: explanation });
          showToast(`Issue marked ${newStatus}.`, "success");
          rerun();
        }));
      };
    } else if (cv.tab === "graph") {
      const graph = await api.getKnowledgeGraph({});
      bodyHtml = `
        <section class="panel panel__body--padded">
          <h3 class="panel__title" style="margin-bottom:8px;">Focused Knowledge Graph (${graph.nodes.length} nodes, ${graph.edges.length} edges)</h3>
          ${renderGraphSvg(graph)}
        </section>
        ${graph.isolated_entities.length ? `<section class="panel panel__body--padded"><h3 class="panel__title" style="margin-bottom:8px;">Isolated Entities (${graph.isolated_entities.length})</h3><div class="metric-chips">${graph.isolated_entities.map((n) => `<button type="button" class="badge badge--series" style="cursor:pointer;" data-gn-type="${n.entity_type}" data-gn-id="${n.entity_id}">${escapeHtml(n.entity_type)}: ${escapeHtml(n.label)}</button>`).join("")}</div></section>` : ""}
      `;
      bindTab = () => {
        container.querySelectorAll("[data-gn-type]").forEach((el) => el.addEventListener("click", () => openRecord(el.dataset.gnType, Number(el.dataset.gnId))));
      };
    } else if (cv.tab === "threads") {
      const [threads, universes] = await Promise.all([api.listPlotThreads(), api.listUniverses({ sort: "name_asc" })]);
      bodyHtml = `
        <section class="panel panel__body--padded">
          <h3 class="panel__title" style="margin-bottom:8px;">Add Plot Thread</h3>
          <form id="pt-form" class="form-grid">
            <div class="form-row">
              <input name="name" class="input" required placeholder="Thread / mystery / prophecy name *" />
              <select name="category" class="select">${THREAD_CATS.map((c) => `<option value="${c}">${c}</option>`).join("")}</select>
              <select name="status" class="select">${THREAD_STATUSES.map((s) => `<option value="${s}">${s}</option>`).join("")}</select>
            </div>
            <div class="form-row">
              <select name="universe_id" class="select"><option value="">Universe (optional)</option>${universes.map((u) => `<option value="${u.id}">${escapeHtml(u.name)}</option>`).join("")}</select>
              <input name="expected_payoff" class="input" placeholder="Expected payoff / resolution" />
            </div>
            <textarea name="description" class="textarea" rows="2"></textarea>
            <div><button type="submit" class="btn btn--primary btn--sm">${icon("plus")} <span>Create Thread</span></button></div>
          </form>
        </section>
        <div class="stack">${threads.map((t) => `
          <article class="panel panel__body--padded">
            <div class="section-bar">
              <div><strong>${escapeHtml(t.name)}</strong> <span class="badge badge--novel">${escapeHtml(t.category)}</span> <span class="badge badge--series">${escapeHtml(t.status)}</span></div>
              <button type="button" class="icon-btn" data-del-pt="${t.id}">${icon("trash")}</button>
            </div>
            ${t.description ? `<p class="field__hint" style="margin-top:4px;">${escapeHtml(t.description)}</p>` : ""}
          </article>
        `).join("") || `<p class="field__hint">No plot threads tracked yet.</p>`}</div>
      `;
      bindTab = () => {
        container.querySelector("#pt-form").addEventListener("submit", async (e) => {
          e.preventDefault();
          const fd = new FormData(e.target);
          await api.createPlotThread({
            name: String(fd.get("name")), category: String(fd.get("category")), status: String(fd.get("status")),
            universe_id: fd.get("universe_id") ? Number(fd.get("universe_id")) : null,
            expected_payoff: String(fd.get("expected_payoff") || ""), description: String(fd.get("description") || ""),
          });
          showToast("Plot thread created.", "success"); rerun();
        });
        container.querySelectorAll("[data-del-pt]").forEach((b) => b.addEventListener("click", async () => { await api.deletePlotThread(Number(b.dataset.delPt)); rerun(); }));
      };
    } else if (cv.tab === "canon") {
      const audit = await api.getCanonAudit();
      bodyHtml = `
        <div class="dashboard-grid">
          <section class="panel panel__body--padded"><h3 class="panel__title">Deprecated / Non-Canon (${audit.deprecated_or_non_canon.length})</h3>${audit.deprecated_or_non_canon.map((x) => `<div class="field__hint">• ${escapeHtml(x.name)} (${escapeHtml(x.canon_status)})</div>`).join("") || `<p class="field__hint">None.</p>`}</section>
          <section class="panel panel__body--padded"><h3 class="panel__title">Unconfirmed / Disputed (${audit.unconfirmed_or_disputed.length})</h3>${audit.unconfirmed_or_disputed.map((x) => `<div class="field__hint">• ${escapeHtml(x.name)} (${escapeHtml(x.canon_status)})</div>`).join("") || `<p class="field__hint">None.</p>`}</section>
          <section class="panel panel__body--padded" style="grid-column:1 / -1;"><h3 class="panel__title">Lore Without Source References (${audit.lore_without_sources.length})</h3>${audit.lore_without_sources.map((x) => `<span class="badge badge--series" style="margin:3px;">${escapeHtml(x.name)} (${escapeHtml(x.category)})</span>`).join("") || `<p class="field__hint">All lore entries have sources.</p>`}</section>
        </div>
      `;
    } else if (cv.tab === "reports") {
      const chars = (await api.listCharacters({ limit: 200 })).items || [];
      if (!cv.reportCharId && chars.length) cv.reportCharId = String(chars[0].id);
      const rep = cv.reportCharId ? await api.getCharacterContinuityReport(Number(cv.reportCharId)) : null;
      bodyHtml = `
        <select id="rep-ch-sel" class="select" style="max-width:280px;">${chars.map((c) => `<option value="${c.id}" ${String(cv.reportCharId) === String(c.id) ? "selected" : ""}>${escapeHtml(c.full_name)}</option>`).join("")}</select>
        ${rep ? `<section class="panel panel__body--padded"><h3 class="panel__title">${escapeHtml(rep.character.full_name)} — Continuity Report</h3><div class="metric-chips" style="margin:10px 0;"><span class="metric-chip">Status: ${escapeHtml(rep.character.status)}</span><span class="metric-chip">Appearances: ${rep.appearance_count}</span><span class="metric-chip">Events: ${rep.events.length}</span><span class="metric-chip">Knowledge: ${rep.knowledge.length}</span><span class="metric-chip">Issues: ${rep.issues.length}</span></div></section>` : `<p class="field__hint">Create a character first.</p>`}
      `;
      bindTab = () => container.querySelector("#rep-ch-sel")?.addEventListener("change", (e) => { cv.reportCharId = e.target.value; rerun(); });
    } else if (cv.tab === "impact") {
      const chars = (await api.listCharacters({ limit: 200 })).items || [];
      const impact = cv.impactId ? await api.getChangeImpact(cv.impactType, Number(cv.impactId)) : null;
      bodyHtml = `
        <div class="action-row" style="flex-wrap:wrap;gap:8px;">
          <select id="imp-type" class="select"><option value="character">Character</option><option value="lore">Lore</option><option value="location">Location</option></select>
          <select id="imp-id" class="select">${chars.map((c) => `<option value="${c.id}">${escapeHtml(c.full_name)}</option>`).join("")}</select>
          <button type="button" class="btn btn--secondary btn--sm" id="imp-go">Analyze Impact</button>
        </div>
        ${impact ? `<section class="panel panel__body--padded"><h3 class="panel__title">Total Affected Downstream Records: ${impact.total_affected}</h3>${Object.entries(impact.affected).filter(([, arr]) => arr.length).map(([k, arr]) => `<div style="margin-top:8px;"><strong>${k}:</strong> ${arr.map((x) => escapeHtml(x.label)).join(", ")}</div>`).join("") || `<p class="field__hint">No dependent records found.</p>`}</section>` : ""}
      `;
      bindTab = () => {
        container.querySelector("#imp-go")?.addEventListener("click", () => {
          cv.impactType = container.querySelector("#imp-type").value;
          cv.impactId = container.querySelector("#imp-id").value;
          rerun();
        });
      };
    } else if (cv.tab === "duplicates") {
      const d = await api.getDuplicatesAndOrphans();
      bodyHtml = `
        <div class="dashboard-grid">
          <section class="panel panel__body--padded"><h3 class="panel__title">Potential Duplicates (${d.potential_duplicates.length})</h3>${d.potential_duplicates.map((x) => `<div class="field__hint">• ${escapeHtml(x.entity_type)}: ${escapeHtml(x.normalized_name)} (${x.matches.length} records)</div>`).join("") || `<p class="field__hint">No duplicates detected.</p>`}</section>
          <section class="panel panel__body--padded"><h3 class="panel__title">Orphan / Unlinked Entities (${d.orphans.length})</h3>${d.orphans.map((x) => `<div class="field__hint">• ${escapeHtml(x.entity_type)}: ${escapeHtml(x.label)} — ${escapeHtml(x.reason)}</div>`).join("") || `<p class="field__hint">No orphan records detected.</p>`}</section>
        </div>
      `;
    } else if (cv.tab === "runs") {
      const runs = await api.listContinuityRuns();
      bodyHtml = runs.length ? `<div class="stack">${runs.map((r) => `<article class="panel panel__body--padded"><strong>Run #${r.id}</strong> (${escapeHtml(r.scope_type)}) · ${r.rules_executed} rules · ${r.entities_examined} entities · ${r.issues_found} issue(s) · ${formatDateTime(r.created_at)}</article>`).join("")}</div>` : `<p class="field__hint">No continuity scans run yet.</p>`;
    }
  } catch (err) {
    renderErrorState(container, err.message, rerun);
    return;
  }

  container.innerHTML = `<div class="stack view-enter">${tabsHtml}${bodyHtml}</div>`;
  container.querySelectorAll("[data-c-tab]").forEach((b) => b.addEventListener("click", () => { cv.tab = b.dataset.cTab; rerun(); }));
  container.querySelector("#btn-run-scan").addEventListener("click", async () => {
    const run = await api.runContinuityScan({ scope_type: "all", categories: CATS });
    showToast(`Scan complete: ${run.issues_found} issue(s) across ${run.entities_examined} entities.`, "success");
    cv.tab = "issues";
    rerun();
  });
  bindTab();
}
