/**
 * Storyverse V1.0 — Master AI Studio
 * Tabs: Story Workspace (5 modes + Context Package Inspector + Token Budget + Generate + Propose),
 * Character AI Profiles (+ Knowledge Firewall viewer), Proposals & Approvals,
 * Local Sessions, and AI Settings (Ollama detection, privacy consent, hardware guide, MCP setup).
 */

import { api } from "../api.js";
import { state } from "../state.js";
import {
  confirmDialog,
  escapeHtml,
  formatDateTime,
  icon,
  renderErrorState,
  renderLoading,
  showToast,
} from "../ui.js";

const MODES = [
  ["master_ai", "Master AI (Multi-Character)"],
  ["scene_generation", "Scene Generation"],
  ["character_dialogue", "Character Dialogue"],
  ["chapter_generation", "Chapter Generation"],
  ["character_simulation", "Character Simulation"],
];
const CHAR_MODES = ["Normal Dialogue", "Combat Behaviour", "Political Negotiation", "Emotional Conversation", "Historical Recollection", "Custom"];
const PROP_TYPES = ["save_draft", "add_to_chapter", "create_scene", "propose_lore", "propose_event", "propose_character_note"];

export async function renderAIStudioView(container) {
  const av = state.aiView;
  const rerun = () => {
    if (document.body.contains(container)) renderAIStudioView(container);
  };

  renderLoading(container, "Loading Master AI Studio...");

  let status;
  try {
    status = await api.getAIStatus();
  } catch (err) {
    renderErrorState(container, err.message, rerun);
    return;
  }

  const statusBanner = `
    <div class="callout ${status.available ? "callout--info" : "callout--warning"}" style="margin-bottom:4px;">
      ${icon(status.available ? "check" : "alert")}
      <div>
        <strong>Active Provider: ${escapeHtml(status.provider)}</strong> (${escapeHtml(status.base_url)}) —
        ${status.available ? `<span class="badge rel-status-active">Connected</span>` : `<span class="badge tl-prec-disputed">Unavailable</span>`}
        ${status.selected_model ? ` · Model: <code>${escapeHtml(status.selected_model)}</code>` : ""}
        <div class="field__hint" style="margin-top:2px;">${escapeHtml(status.message)}</div>
      </div>
    </div>
  `;

  const tabsHtml = `
    <div class="section-bar" style="flex-wrap:wrap;gap:10px;">
      <div class="segmented" style="flex-wrap:wrap;">
        ${[["workspace", "Story Workspace"], ["profiles", "Character AI Profiles"], ["proposals", "Proposals & Approvals"], ["sessions", "Sessions"], ["settings", "AI Settings & MCP"]]
          .map(([id, lbl]) => `<button type="button" class="segmented__btn ${av.tab === id ? "is-active" : ""}" data-ai-tab="${id}">${lbl}</button>`).join("")}
      </div>
      <span class="badge badge--series">Canon Protected · Author Approval Required</span>
    </div>
  `;

  let bodyHtml = "";
  let bindTab = () => {};

  try {
    if (av.tab === "workspace") {
      const [charRes, locs, chRes] = await Promise.all([
        api.listCharacters({ limit: 200, sort: "name_asc" }),
        api.listLocations({}),
        api.listChapters({ limit: 200 }),
      ]);
      const chars = charRes.items || [];
      const chapters = chRes.items || [];
      bodyHtml = `
        <section class="panel panel__body--padded form-grid">
          <div class="form-row">
            <div class="field">
              <label class="field__label">Generation Mode</label>
              <select id="ai-mode" class="select">${MODES.map(([v, l]) => `<option value="${v}" ${av.mode === v ? "selected" : ""}>${l}</option>`).join("")}</select>
            </div>
            <div class="field">
              <label class="field__label">Chapter (optional)</label>
              <select id="ai-ch" class="select"><option value="">None</option>${chapters.map((c) => `<option value="${c.id}" ${String(av.chapterId) === String(c.id) ? "selected" : ""}>Ch ${c.chapter_number}: ${escapeHtml(c.title)}</option>`).join("")}</select>
            </div>
            <div class="field">
              <label class="field__label">Location (optional)</label>
              <select id="ai-loc" class="select"><option value="">None</option>${locs.map((l) => `<option value="${l.id}" ${String(av.locationId) === String(l.id) ? "selected" : ""}>${escapeHtml(l.name)}</option>`).join("")}</select>
            </div>
          </div>
          <div class="field">
            <label class="field__label">Participating Characters (multi-select supported)</label>
            <div class="metric-chips">
              ${chars.length ? chars.map((c) => `<label class="badge ${av.selectedCharIds.includes(c.id) ? "badge--series" : "badge--novel"}" style="cursor:pointer;gap:6px;"><input type="checkbox" data-ai-char="${c.id}" ${av.selectedCharIds.includes(c.id) ? "checked" : ""} /> ${escapeHtml(c.full_name)}</label>`).join("") : `<span class="field__hint">No characters created yet.</span>`}
            </div>
          </div>
          <div class="field">
            <label class="field__label">Author Instructions (#1 Priority)</label>
            <textarea id="ai-instr" class="textarea" rows="3" placeholder="Describe the scene objective, conflict, dialogue beats, or emotional tone...">${escapeHtml(av.instructions)}</textarea>
          </div>
          <div class="section-bar" style="flex-wrap:wrap;gap:8px;">
            <label style="display:flex;align-items:center;gap:6px;font-size:0.84rem;"><input type="checkbox" id="ai-noncanon" ${av.isNonCanon ? "checked" : ""} /> Label as Non-Canon Alternate Scene</label>
            <div class="action-row">
              <button type="button" class="btn btn--secondary btn--sm" id="ai-btn-ctx">${icon("search")} <span>Build &amp; Inspect Context</span></button>
              <button type="button" class="btn btn--primary btn--sm" id="ai-btn-gen">${icon("sparkles")} <span>Generate Draft</span></button>
            </div>
          </div>
        </section>

        ${av.lastPackage ? `
          <section class="panel panel__body--padded">
            <div class="section-bar" style="margin-bottom:8px;">
              <h3 class="panel__title">Context Package #${av.lastPackage.package_id}</h3>
              <span class="badge ${av.lastPackage.over_budget ? "sev-high" : "rel-status-active"}">~${av.lastPackage.estimated_tokens} / ${av.lastPackage.context_limit_tokens} tokens (approx)</span>
            </div>
            <div class="metric-chips" style="margin-bottom:8px;">
              ${av.lastPackage.sources.map((s) => `<span class="metric-chip">${escapeHtml(s.entity_type)}: ${escapeHtml(s.entity_label)} (~${s.approx_tokens}t)</span>`).join("") || `<span class="field__hint">No entity records retrieved yet.</span>`}
            </div>
            ${av.lastPackage.missing_info.length ? `<div class="warn-card warn-card--warning" style="margin-bottom:8px;">${av.lastPackage.missing_info.map((m) => `<div>• ${escapeHtml(m)}</div>`).join("")}</div>` : ""}
            <details><summary class="field__hint" style="cursor:pointer;">Inspect Raw JSON Context Sent to AI</summary><pre class="diff-box" style="margin-top:6px;">${escapeHtml(JSON.stringify(av.lastPackage.sections, null, 2))}</pre></details>
          </section>
        ` : ""}

        ${av.lastOutput ? `
          <section class="panel panel__body--padded form-grid">
            <h3 class="panel__title">Generated Draft (Editable — Not Canon Until Approved)</h3>
            <textarea id="ai-out-edit" class="textarea" rows="8">${escapeHtml(av.lastOutput)}</textarea>
            <div class="action-row" style="flex-wrap:wrap;gap:8px;">
              <select id="prop-type" class="select">${PROP_TYPES.map((p) => `<option value="${p}">${p}</option>`).join("")}</select>
              <input id="prop-title" class="input" placeholder="Proposal title..." value="AI Generated Draft" style="max-width:240px;" />
              <button type="button" class="btn btn--secondary btn--sm" id="ai-btn-propose">Submit as Proposal</button>
            </div>
          </section>
        ` : ""}
      `;
      bindTab = () => {
        const readForm = () => {
          av.mode = container.querySelector("#ai-mode").value;
          av.chapterId = container.querySelector("#ai-ch").value;
          av.locationId = container.querySelector("#ai-loc").value;
          av.instructions = container.querySelector("#ai-instr").value;
          av.isNonCanon = container.querySelector("#ai-noncanon").checked;
          av.selectedCharIds = Array.from(container.querySelectorAll("[data-ai-char]:checked")).map((el) => Number(el.dataset.aiChar));
        };
        container.querySelector("#ai-btn-ctx").addEventListener("click", async () => {
          readForm();
          av.lastPackage = await api.buildAIContextPackage({
            task_label: `${av.mode}: ${av.instructions.slice(0, 60) || "Context check"}`,
            mode: av.mode, character_ids: av.selectedCharIds,
            location_id: av.locationId ? Number(av.locationId) : null,
            chapter_id: av.chapterId ? Number(av.chapterId) : null,
            author_instructions: av.instructions, is_non_canon: av.isNonCanon,
          });
          showToast(`Context built (~${av.lastPackage.estimated_tokens} approx tokens).`, "success");
          rerun();
        });
        container.querySelector("#ai-btn-gen").addEventListener("click", async () => {
          readForm();
          try {
            const res = await api.generateAIContent({
              mode: av.mode, character_ids: av.selectedCharIds,
              location_id: av.locationId ? Number(av.locationId) : null,
              chapter_id: av.chapterId ? Number(av.chapterId) : null,
              author_instructions: av.instructions, is_non_canon: av.isNonCanon,
            });
            av.lastPackage = res.context_package;
            av.lastOutput = res.generated_text;
            showToast(`Draft generated (${res.canon_label}).`, "success");
            rerun();
          } catch (err) {
            showToast(err.message, "error");
          }
        });
        container.querySelector("#ai-btn-propose")?.addEventListener("click", async () => {
          await api.createAIProposal({
            proposal_type: container.querySelector("#prop-type").value,
            title: container.querySelector("#prop-title").value || "AI Draft Proposal",
            target_entity_id: av.chapterId ? Number(av.chapterId) : null,
            target_entity_type: av.chapterId ? "chapter" : "",
            proposed_content: container.querySelector("#ai-out-edit").value,
            is_non_canon: av.isNonCanon,
          });
          showToast("Submitted to Proposals & Approvals queue.", "success");
          av.tab = "proposals"; rerun();
        });
      };
    } else if (av.tab === "profiles") {
      const chars = (await api.listCharacters({ limit: 200, sort: "name_asc" })).items || [];
      if (!av.profileCharId && chars.length) av.profileCharId = String(chars[0].id);
      const compiled = av.profileCharId ? await api.compileCharacterAIProfile(Number(av.profileCharId), av.behaviorMode) : null;
      bodyHtml = `
        <div class="action-row" style="flex-wrap:wrap;gap:8px;">
          <select id="cp-ch" class="select">${chars.map((c) => `<option value="${c.id}" ${String(av.profileCharId) === String(c.id) ? "selected" : ""}>${escapeHtml(c.full_name)}</option>`).join("")}</select>
          <select id="cp-mode" class="select">${CHAR_MODES.map((m) => `<option value="${m}" ${av.behaviorMode === m ? "selected" : ""}>${m}</option>`).join("")}</select>
          ${compiled ? `<button type="button" class="btn btn--secondary btn--sm" id="cp-save">Save Behavior Profile</button>` : ""}
        </div>
        ${compiled ? `
          <div class="dashboard-grid">
            <section class="panel panel__body--padded"><h3 class="panel__title" style="margin-bottom:8px;">Compiled AI Profile (~${compiled.approx_tokens} approx tokens)</h3><pre class="diff-box">${escapeHtml(compiled.compiled_instruction)}</pre></section>
            <section class="panel panel__body--padded"><h3 class="panel__title" style="margin-bottom:8px;">Knowledge Firewall</h3><div class="field__hint" style="margin-bottom:8px;">${escapeHtml(compiled.knowledge_firewall.rule)}</div><div><strong>Knows:</strong> ${compiled.knowledge_firewall.knows.length} fact(s)</div><div><strong>Partial / Inaccurate:</strong> ${compiled.knowledge_firewall.misunderstands_or_partial.length}</div><div><strong>Withheld Unknown Events:</strong> ${compiled.knowledge_firewall.withheld_unknown_events.length}</div></section>
          </div>
        ` : `<p class="field__hint">Create a character first in Character Studio.</p>`}
      `;
      bindTab = () => {
        container.querySelector("#cp-ch")?.addEventListener("change", (e) => { av.profileCharId = e.target.value; rerun(); });
        container.querySelector("#cp-mode")?.addEventListener("change", (e) => { av.behaviorMode = e.target.value; rerun(); });
        container.querySelector("#cp-save")?.addEventListener("click", async () => {
          await api.compileCharacterAIProfile(Number(av.profileCharId), av.behaviorMode, `${av.behaviorMode} Preset`);
          showToast("Behavior profile saved (canon untouched).", "success");
        });
      };
    } else if (av.tab === "proposals") {
      const props = await api.listAIProposals();
      bodyHtml = props.length ? `<div class="stack">${props.map((p) => `
        <article class="panel panel__body--padded">
          <div class="section-bar" style="margin-bottom:6px;">
            <div><strong>${escapeHtml(p.title)}</strong> <span class="badge badge--novel">${escapeHtml(p.proposal_type)}</span> <span class="badge ${p.status === "approved" ? "rel-status-active" : p.status === "rejected" ? "sev-critical" : "tl-prec-disputed"}">${escapeHtml(p.status)}</span> ${p.is_non_canon ? `<span class="badge badge--warning">Non-Canon</span>` : ""}</div>
            ${p.status === "pending" ? `<div class="action-row" style="gap:6px;"><button type="button" class="btn btn--primary btn--sm" data-approve-prop="${p.id}">Approve &amp; Apply</button><button type="button" class="btn btn--danger btn--sm" data-reject-prop="${p.id}">Reject</button></div>` : ""}
          </div>
          <p style="font-size:0.86rem;color:var(--text-secondary);white-space:pre-wrap;">${escapeHtml(p.proposed_content.slice(0, 500))}</p>
        </article>
      `).join("")}</div>` : `<div class="empty-state"><div class="empty-state__title">No AI proposals yet</div><p class="empty-state__desc">AI outputs are never applied to canon directly — submit drafts here for explicit approval.</p></div>`;
      bindTab = () => {
        container.querySelectorAll("[data-approve-prop]").forEach((b) => b.addEventListener("click", async () => {
          if (await confirmDialog({ title: "Approve & Apply Proposal?", message: "Existing chapter drafts are auto-archived before applying changes.", confirmText: "Approve" })) {
            await api.decideAIProposal(Number(b.dataset.approveProp), "approved", true, "Approved by author.");
            showToast("Proposal approved and applied.", "success"); rerun();
          }
        }));
        container.querySelectorAll("[data-reject-prop]").forEach((b) => b.addEventListener("click", async () => {
          await api.decideAIProposal(Number(b.dataset.rejectProp), "rejected", false, "Rejected by author.");
          showToast("Proposal rejected.", "info"); rerun();
        }));
      };
    } else if (av.tab === "sessions") {
      const sessions = await api.listAISessions();
      bodyHtml = `
        <form id="sess-form" class="action-row" style="gap:8px;flex-wrap:wrap;">
          <input name="name" class="input" required placeholder="New local session name..." style="max-width:280px;" />
          <button type="submit" class="btn btn--primary btn--sm">Create Session</button>
        </form>
        <div class="stack">${sessions.map((s) => `<article class="panel panel__body--padded"><div class="section-bar"><div><strong>${escapeHtml(s.name)}</strong> <span class="badge badge--series">${escapeHtml(s.mode)}</span> <span class="badge badge--warning">Non-Canon Memory</span></div><button type="button" class="icon-btn" data-del-sess="${s.id}">${icon("trash")}</button></div><div class="field__hint">${formatDateTime(s.updated_at)}</div></article>`).join("") || `<p class="field__hint">No AI sessions saved yet.</p>`}</div>
      `;
      bindTab = () => {
        container.querySelector("#sess-form").addEventListener("submit", async (e) => {
          e.preventDefault();
          await api.createAISession({ name: String(new FormData(e.target).get("name")) });
          rerun();
        });
        container.querySelectorAll("[data-del-sess]").forEach((b) => b.addEventListener("click", async () => { await api.deleteAISession(Number(b.dataset.delSess)); rerun(); }));
      };
    } else if (av.tab === "settings") {
      bodyHtml = `
        <form id="ai-cfg-form" class="panel panel__body--padded form-grid">
          <h3 class="panel__title">Provider &amp; Privacy Configuration</h3>
          <div class="form-row">
            <div class="field"><label class="field__label">Provider</label><select name="provider_type" class="select"><option value="ollama" ${status.provider === "ollama" ? "selected" : ""}>Ollama (Local, Free)</option><option value="openai_compatible" ${status.provider === "openai_compatible" ? "selected" : ""}>OpenAI-Compatible (Optional)</option></select></div>
            <div class="field"><label class="field__label">Local / Custom Endpoint</label><input name="base_url" class="input" value="${escapeHtml(status.base_url)}" /></div>
            <div class="field"><label class="field__label">Selected Model</label><input name="selected_model" class="input" value="${escapeHtml(status.selected_model)}" placeholder="e.g. llama3.2:3b" /></div>
          </div>
          <div class="form-row">
            <div class="field"><label class="field__label">Context Window (Tokens)</label><input name="context_window_tokens" type="number" class="input" value="${status.context_window_tokens}" /></div>
            <div class="field"><label class="field__label">Max Output Tokens</label><input name="max_output_tokens" type="number" class="input" value="${status.max_output_tokens}" /></div>
            <div class="field"><label class="field__label">Temperature</label><input name="temperature" type="number" step="0.1" class="input" value="${status.temperature}" /></div>
          </div>
          <label style="display:flex;align-items:center;gap:8px;font-size:0.86rem;"><input type="checkbox" name="external_consent_given" ${status.external_consent_given ? "checked" : ""} /> Allow sending story data to a non-local external endpoint (OFF by default for privacy)</label>
          <div><button type="submit" class="btn btn--primary btn--sm">Save AI Settings</button></div>
        </form>
        <section class="panel panel__body--padded">
          <h3 class="panel__title" style="margin-bottom:8px;">Hardware Model Guidance (16 GB RAM / Integrated Graphics)</h3>
          ${(status.hardware_guidance || []).map((g) => `<div class="evidence-box" style="margin-bottom:6px;"><strong>${escapeHtml(g.tier)}:</strong> <code>${escapeHtml(g.examples)}</code> — ${escapeHtml(g.note)}</div>`).join("")}
        </section>
        <section class="panel panel__body--padded">
          <h3 class="panel__title" style="margin-bottom:8px;">MCP Server Integration (Read-Only Local Stdio)</h3>
          <p class="field__hint" style="margin-bottom:8px;">Connect any MCP-compatible AI client to Storyverse's 16 read-only tools (zero write access without explicit approval):</p>
          <pre class="diff-box">python backend/mcp_server.py</pre>
        </section>
      `;
      bindTab = () => {
        container.querySelector("#ai-cfg-form").addEventListener("submit", async (e) => {
          e.preventDefault();
          const fd = new FormData(e.target);
          await api.saveAIConfig({
            provider_type: String(fd.get("provider_type")),
            base_url: String(fd.get("base_url")),
            selected_model: String(fd.get("selected_model") || ""),
            context_window_tokens: Number(fd.get("context_window_tokens")),
            max_output_tokens: Number(fd.get("max_output_tokens")),
            temperature: Number(fd.get("temperature")),
            external_consent_given: fd.get("external_consent_given") === "on",
          });
          showToast("AI settings saved.", "success"); rerun();
        });
      };
    }
  } catch (err) {
    renderErrorState(container, err.message, rerun);
    return;
  }

  container.innerHTML = `<div class="stack view-enter">${statusBanner}${tabsHtml}${bodyHtml}</div>`;
  container.querySelectorAll("[data-ai-tab]").forEach((b) => b.addEventListener("click", () => { av.tab = b.dataset.aiTab; rerun(); }));
  bindTab();
}
