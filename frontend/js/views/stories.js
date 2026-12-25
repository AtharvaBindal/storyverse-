/**
 * Storyverse V0.8 — Story & Chapter Manager
 * Project selector, customizable labels, Story Progress Dashboard, Chapter Explorer,
 * TXT/MD import with preview, and full Chapter Writing Workspace:
 * Prose Editor (rich-text + autosave + distraction-free), Scenes, Treatment,
 * Continuity Preview, Entity Links, and Revisions/Alternate Drafts.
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

const CH_STATUSES = ["Planned", "Outlined", "In Progress", "Draft Complete", "Under Revision", "Reviewed", "Finalized", "Published", "On Hold", "Abandoned"];
const SC_STATUSES = ["Planned", "Outlined", "Drafting", "Draft Complete", "Under Revision", "Finalized", "Cut"];
const POV_MODES = ["First Person", "Second Person", "Third Person Limited", "Third Person Omniscient", "Multiple POV", "Unreliable Narrator", "Custom"];
const TENSES = ["Past", "Present", "Future", "Mixed", "Custom"];
const CHRONO_MODES = ["Standard", "Flashback", "Flash-Forward", "Simultaneous", "Alternate Timeline", "Time Loop", "Non-Linear"];
const SC_ROLES = ["Main Participant", "Supporting Participant", "Observer", "Antagonist", "Narrator", "Off-Screen Participant", "Custom"];
const CANON_OPTS = ["Unconfirmed", "Confirmed Canon", "Provisional Canon", "Rumour", "Theory", "Disputed", "Deprecated", "Non-Canon"];

function countText(txt) {
  const clean = (txt || "").trim();
  if (!clean) return { words: 0, chars: 0 };
  return { words: (clean.match(/\S+/g) || []).length, chars: clean.length };
}

export async function renderStoriesView(container) {
  const sv = state.storiesView;
  const rerun = () => {
    if (document.body.contains(container)) renderStoriesView(container);
  };

  if (sv.selectedChapterId) {
    await renderChapterWorkspace(container, sv.selectedChapterId, rerun);
    return;
  }

  renderLoading(container, "Loading Stories & Chapters...");

  let projects = [];
  try {
    projects = await api.listProjects({ sort: "title_asc" });
  } catch (err) {
    renderErrorState(container, err.message, rerun);
    return;
  }

  if (!projects.length) {
    container.innerHTML = `
      <div class="empty-state view-enter">
        <div class="empty-state__icon">${icon("feather")}</div>
        <div class="empty-state__title">No books or projects yet</div>
        <p class="empty-state__desc">Create a Novel, Book, Series, or Short Story in My Universes first, then write chapters and scenes here.</p>
        <button type="button" class="btn btn--primary" id="go-uni">${icon("orbit")} <span>Go to My Universes</span></button>
      </div>
    `;
    container.querySelector("#go-uni").addEventListener("click", () => navigate("universes"));
    return;
  }

  if (!sv.selectedProjectId || !projects.some((p) => String(p.id) === String(sv.selectedProjectId))) {
    sv.selectedProjectId = projects[0].id;
  }
  const pid = Number(sv.selectedProjectId);

  let labels, progress, chRes, parts;
  try {
    [labels, progress, chRes, parts] = await Promise.all([
      api.getStructureLabels(pid),
      api.getStoryProgress({ projectId: pid }),
      api.listChapters({
        projectId: pid, search: sv.search, status: sv.statusFilter,
        sort: sv.sort, limit: sv.pageSize, offset: sv.page * sv.pageSize,
      }),
      api.listParts({ projectId: pid }),
    ]);
  } catch (err) {
    renderErrorState(container, err.message, rerun);
    return;
  }

  const chapters = chRes.items || [];
  const totalPages = Math.max(1, Math.ceil((chRes.total || 0) / sv.pageSize));
  const chLbl = labels.chapter_label || "Chapter";
  const scLbl = labels.scene_label || "Scene";
  const ptLbl = labels.part_label || "Part";

  container.innerHTML = `
    <div class="stack view-enter">
      <div class="section-bar" style="flex-wrap:wrap;gap:10px;">
        <div class="action-row" style="flex-wrap:wrap;gap:8px;">
          <select id="st-proj-sel" class="select" style="min-width:240px;">
            ${projects.map((p) => `<option value="${p.id}" ${Number(sv.selectedProjectId) === p.id ? "selected" : ""}>${escapeHtml(p.title)} (${escapeHtml(p.project_type)})</option>`).join("")}
          </select>
          <button type="button" class="btn btn--ghost btn--sm" id="st-labels-btn">${icon("edit")} <span>Customize Labels</span></button>
        </div>
        <div class="action-row" style="flex-wrap:wrap;gap:8px;">
          <button type="button" class="btn btn--ghost btn--sm" id="st-import-btn">${icon("upload")} <span>Import TXT/MD</span></button>
          <a class="btn btn--secondary btn--sm" href="/api/projects/${pid}/export-manuscript" download>${icon("download")} <span>Export ${escapeHtml(labels.book_label || "Book")}</span></a>
          <button type="button" class="btn btn--primary btn--sm" id="st-new-ch">${icon("plus")} <span>New ${escapeHtml(chLbl)}</span></button>
        </div>
      </div>

      <!-- Story Progress Dashboard -->
      <section class="stat-grid stat-grid--5">
        <article class="panel stat-card"><div class="stat-card__label">${escapeHtml(chLbl)}s</div><div class="stat-card__value">${progress.total_chapters}</div><div class="stat-card__meta">${progress.planned_chapters} planned · ${progress.outlined_chapters} outlined</div></article>
        <article class="panel stat-card"><div class="stat-card__label">Drafted / Final</div><div class="stat-card__value">${progress.drafted_chapters} / ${progress.finalized_chapters}</div><div class="stat-card__meta">${progress.awaiting_revision} awaiting revision</div></article>
        <article class="panel stat-card"><div class="stat-card__label">Total Words</div><div class="stat-card__value">${progress.total_words.toLocaleString()}</div><div class="stat-card__meta">Avg ${progress.average_chapter_words.toLocaleString()} / ${escapeHtml(chLbl.toLowerCase())}</div></article>
        <article class="panel stat-card"><div class="stat-card__label">${escapeHtml(scLbl)}s</div><div class="stat-card__value">${progress.scene_count}</div><div class="stat-card__meta">${parts.length} ${escapeHtml(ptLbl.toLowerCase())}(s)</div></article>
        <article class="panel stat-card"><div class="stat-card__label">Completion</div><div class="stat-card__value">${progress.completion_pct}%</div><div class="stat-card__meta">Finalized or published</div></article>
      </section>

      <div class="toolbar">
        <div class="search-box">
          <span class="search-box__icon">${icon("search")}</span>
          <input id="st-search" class="input" type="search" placeholder="Search ${escapeHtml(chLbl.toLowerCase())} title, code, summary, or prose..." value="${escapeHtml(sv.search)}" />
        </div>
        <select id="st-status" class="select"><option value="">All Statuses</option>${CH_STATUSES.map((s) => `<option value="${s}" ${sv.statusFilter === s ? "selected" : ""}>${s}</option>`).join("")}</select>
        <select id="st-sort" class="select">
          <option value="number_asc" ${sv.sort === "number_asc" ? "selected" : ""}>Publication Order</option>
          <option value="reading_order" ${sv.sort === "reading_order" ? "selected" : ""}>Reading Order</option>
          <option value="updated_desc" ${sv.sort === "updated_desc" ? "selected" : ""}>Recently Edited</option>
          <option value="words_desc" ${sv.sort === "words_desc" ? "selected" : ""}>Longest First</option>
        </select>
      </div>

      ${
        chapters.length
          ? `<div class="ordered-list">${chapters.map((ch, idx) => `
              <article class="ordered-row" style="cursor:pointer;" data-open-ch="${ch.id}">
                <span class="order-num">${escapeHtml(chLbl.slice(0, 2).toUpperCase())} ${ch.chapter_number}</span>
                <div class="ordered-row__main">
                  <div class="ordered-row__title">
                    <span>${escapeHtml(ch.title)}</span>
                    <span class="badge badge--novel">${escapeHtml(ch.status)}</span>
                    ${ch.is_nonlinear ? `<span class="badge tl-prec-mythological">${escapeHtml(ch.narrative_type)}</span>` : ""}
                    <span class="badge canon-${String(ch.canon_status).toLowerCase().replace(/\s+/g, "-")}">${escapeHtml(ch.canon_status)}</span>
                  </div>
                  ${ch.summary ? `<div class="ordered-row__desc">${escapeHtml(ch.summary)}</div>` : ""}
                  <div class="ordered-row__meta">
                    <span>${ch.word_count.toLocaleString()} words</span>
                    <span>${ch.scene_count} ${escapeHtml(scLbl.toLowerCase())}(s)</span>
                    ${ch.part_title ? `<span>${escapeHtml(ptLbl)}: ${escapeHtml(ch.part_title)}</span>` : ""}
                    ${ch.chronology_label ? `<span>Chronology: ${escapeHtml(ch.chronology_label)}</span>` : ""}
                    <span>POV: ${escapeHtml(ch.pov_mode)}</span>
                  </div>
                </div>
                <div class="ordered-row__controls" onclick="event.stopPropagation();">
                  <button type="button" class="icon-btn" data-move-ch="${ch.id}" data-dir="-1" ${idx === 0 ? "disabled" : ""} title="Move up">${icon("arrowUp")}</button>
                  <button type="button" class="icon-btn" data-move-ch="${ch.id}" data-dir="1" ${idx === chapters.length - 1 ? "disabled" : ""} title="Move down">${icon("arrowDown")}</button>
                </div>
              </article>
            `).join("")}</div>
            ${totalPages > 1 ? `<div class="section-bar" style="justify-content:center;gap:12px;">
              <button type="button" class="btn btn--ghost btn--sm" data-ch-page="${sv.page - 1}" ${sv.page === 0 ? "disabled" : ""}>Previous</button>
              <span class="field__hint">Page ${sv.page + 1} of ${totalPages}</span>
              <button type="button" class="btn btn--ghost btn--sm" data-ch-page="${sv.page + 1}" ${sv.page + 1 >= totalPages ? "disabled" : ""}>Next</button>
            </div>` : ""}`
          : `<div class="empty-state">
              <div class="empty-state__icon">${icon("feather")}</div>
              <div class="empty-state__title">No ${escapeHtml(chLbl.toLowerCase())}s yet</div>
              <p class="empty-state__desc">Start outlining, writing treatments, scenes, and full prose drafts.</p>
              <button type="button" class="btn btn--primary btn--sm" id="st-new-ch-empty">${icon("plus")} <span>Create First ${escapeHtml(chLbl)}</span></button>
            </div>`
      }
    </div>
  `;

  container.querySelector("#st-proj-sel").addEventListener("change", (e) => { sv.selectedProjectId = Number(e.target.value); sv.page = 0; rerun(); });
  container.querySelector("#st-search").addEventListener("input", debounce((e) => { sv.search = e.target.value; sv.page = 0; rerun(); }, 250));
  container.querySelector("#st-status").addEventListener("change", (e) => { sv.statusFilter = e.target.value; sv.page = 0; rerun(); });
  container.querySelector("#st-sort").addEventListener("change", (e) => { sv.sort = e.target.value; rerun(); });
  container.querySelectorAll("[data-open-ch]").forEach((el) => el.addEventListener("click", () => { sv.selectedChapterId = Number(el.dataset.openCh); sv.editorTab = "prose"; rerun(); }));
  container.querySelectorAll("[data-ch-page]").forEach((b) => b.addEventListener("click", () => { sv.page = Number(b.dataset.chPage); rerun(); }));

  container.querySelectorAll("[data-move-ch]").forEach((btn) => {
    btn.addEventListener("click", async () => {
      const cid = Number(btn.dataset.moveCh);
      const dir = Number(btn.dataset.dir);
      const ids = chapters.map((c) => c.id);
      const idx = ids.indexOf(cid);
      const next = idx + dir;
      if (next < 0 || next >= ids.length) return;
      [ids[idx], ids[next]] = [ids[next], ids[idx]];
      await api.reorderChapters(ids);
      rerun();
    });
  });

  const openNewCh = () => {
    const { close, overlay } = openModal({
      title: `Create New ${chLbl}`,
      bodyHtml: `
        <form id="new-ch-form" class="form-grid">
          <div class="field"><label class="field__label">Title *</label><input name="title" class="input" required placeholder="e.g. Ashes Over Meridian" /></div>
          <div class="form-row">
            <div class="field"><label class="field__label">${escapeHtml(ptLbl)} (optional)</label><select name="part_id" class="select"><option value="">None (No ${escapeHtml(ptLbl.toLowerCase())})</option>${parts.map((p) => `<option value="${p.id}">${escapeHtml(p.title)}</option>`).join("")}</select></div>
            <div class="field"><label class="field__label">Status</label><select name="status" class="select">${CH_STATUSES.map((s) => `<option value="${s}">${s}</option>`).join("")}</select></div>
          </div>
          <div class="form-row">
            <div class="field"><label class="field__label">POV Mode</label><select name="pov_mode" class="select">${POV_MODES.map((m) => `<option value="${m}" ${m === "Third Person Limited" ? "selected" : ""}>${m}</option>`).join("")}</select></div>
            <div class="field"><label class="field__label">Narrative Order Type</label><select name="narrative_type" class="select">${CHRONO_MODES.map((m) => `<option value="${m}">${m}</option>`).join("")}</select></div>
          </div>
          <div class="field"><label class="field__label">Summary</label><textarea name="summary" class="textarea" rows="2"></textarea></div>
          <div class="modal__footer"><button type="button" class="btn btn--ghost" data-cancel>Cancel</button><button type="submit" class="btn btn--primary">Create ${escapeHtml(chLbl)}</button></div>
        </form>
      `,
    });
    overlay.querySelector("[data-cancel]").addEventListener("click", close);
    overlay.querySelector("#new-ch-form").addEventListener("submit", async (e) => {
      e.preventDefault();
      const fd = new FormData(e.target);
      const nt = String(fd.get("narrative_type"));
      const created = await api.createChapter({
        project_id: pid,
        part_id: fd.get("part_id") ? Number(fd.get("part_id")) : null,
        title: String(fd.get("title")),
        status: String(fd.get("status")),
        pov_mode: String(fd.get("pov_mode")),
        narrative_type: nt,
        is_nonlinear: nt !== "Standard",
        summary: String(fd.get("summary") || ""),
      });
      close();
      sv.selectedChapterId = created.id;
      sv.editorTab = "prose";
      showToast(`${chLbl} created.`, "success");
      rerun();
    });
  };
  container.querySelector("#st-new-ch")?.addEventListener("click", openNewCh);
  container.querySelector("#st-new-ch-empty")?.addEventListener("click", openNewCh);

  container.querySelector("#st-labels-btn").addEventListener("click", () => {
    const { close, overlay } = openModal({
      title: "Customize Structure Labels",
      subtitle: "Rename hierarchy labels for this project (e.g. Volume / Arc / Episode / Sequence).",
      bodyHtml: `
        <form id="lbl-form" class="form-grid">
          <div class="form-row">
            <div class="field"><label class="field__label">Book Label</label><input name="book_label" class="input" value="${escapeHtml(labels.book_label)}" /></div>
            <div class="field"><label class="field__label">Part Label</label><input name="part_label" class="input" value="${escapeHtml(labels.part_label)}" /></div>
          </div>
          <div class="form-row">
            <div class="field"><label class="field__label">Chapter Label</label><input name="chapter_label" class="input" value="${escapeHtml(labels.chapter_label)}" /></div>
            <div class="field"><label class="field__label">Scene Label</label><input name="scene_label" class="input" value="${escapeHtml(labels.scene_label)}" /></div>
          </div>
          <div class="modal__footer"><button type="button" class="btn btn--ghost" data-cancel>Cancel</button><button type="submit" class="btn btn--primary">Save Labels</button></div>
        </form>
      `,
    });
    overlay.querySelector("[data-cancel]").addEventListener("click", close);
    overlay.querySelector("#lbl-form").addEventListener("submit", async (e) => {
      e.preventDefault();
      const fd = new FormData(e.target);
      await api.saveStructureLabels(pid, {
        book_label: String(fd.get("book_label") || "Book"),
        part_label: String(fd.get("part_label") || "Part"),
        chapter_label: String(fd.get("chapter_label") || "Chapter"),
        scene_label: String(fd.get("scene_label") || "Scene"),
      });
      close(); showToast("Labels saved.", "success"); rerun();
    });
  });

  container.querySelector("#st-import-btn").addEventListener("click", () => {
    const { close, overlay } = openModal({
      title: "Import TXT / Markdown Chapter",
      subtitle: "Preview and check for duplicates before importing.",
      bodyHtml: `
        <form id="imp-ch-form" class="form-grid">
          <input type="file" id="imp-ch-file" accept=".txt,.md,.markdown" class="input" required />
          <div class="field"><label class="field__label">Duplicate Strategy</label><select name="dup" class="select"><option value="skip">Skip if duplicate</option><option value="rename">Rename imported copy</option></select></div>
          <div id="imp-preview" class="field__hint">Select a local .txt or .md file to preview.</div>
          <div class="modal__footer"><button type="button" class="btn btn--ghost" data-cancel>Cancel</button><button type="submit" class="btn btn--primary" id="imp-commit-btn" disabled>Import Chapter</button></div>
        </form>
      `,
    });
    let fileText = "", fileName = "";
    overlay.querySelector("[data-cancel]").addEventListener("click", close);
    overlay.querySelector("#imp-ch-file").addEventListener("change", async (e) => {
      const f = e.target.files?.[0];
      if (!f) return;
      fileName = f.name;
      fileText = await f.text();
      const pv = await api.importChapterText({ project_id: pid, filename: fileName, content: fileText, commit: false });
      overlay.querySelector("#imp-preview").innerHTML = `<strong>${escapeHtml(pv.title)}</strong> · ${pv.word_count.toLocaleString()} words${pv.is_duplicate ? ` · <span class="badge tl-prec-disputed">Duplicate detected</span>` : ""}<br>${escapeHtml(pv.excerpt)}...`;
      overlay.querySelector("#imp-commit-btn").disabled = false;
    });
    overlay.querySelector("#imp-ch-form").addEventListener("submit", async (e) => {
      e.preventDefault();
      const dup = new FormData(e.target).get("dup");
      const res = await api.importChapterText({ project_id: pid, filename: fileName, content: fileText, commit: true, duplicate_strategy: String(dup) });
      close();
      showToast(res.skipped ? "Skipped duplicate chapter." : `Imported '${res.title}' (${res.word_count} words).`, "success");
      rerun();
    });
  });
}

async function renderChapterWorkspace(container, chapterId, rerun) {
  renderLoading(container, "Opening chapter workspace...");
  const sv = state.storiesView;
  let ch, charRes, locs, evRes, loreRes, timelines;
  try {
    [ch, charRes, locs, evRes, loreRes, timelines] = await Promise.all([
      api.getChapter(chapterId),
      api.listCharacters({ limit: 200, sort: "name_asc" }),
      api.listLocations({}),
      api.listEvents({ limit: 200 }),
      api.listLore({ limit: 200 }),
      api.listTimelines(),
    ]);
  } catch (err) {
    renderErrorState(container, err.message, () => { sv.selectedChapterId = null; rerun(); });
    return;
  }

  const chars = charRes.items || [];
  const evs = evRes.items || [];
  const loreItems = loreRes.items || [];
  const tab = sv.editorTab || "prose";
  let versionSeq = ch.version_seq;
  let isDirty = false;
  let autoTimer = null;

  let tabHtml = "";
  let bindTab = () => {};

  if (tab === "prose") {
    tabHtml = `
      <div class="${sv.distractionFree ? "workspace-focus" : ""}">
        <div class="editor-toolbar">
          <button type="button" class="editor-tool-btn" data-cmd="formatBlock" data-val="H2">H2</button>
          <button type="button" class="editor-tool-btn" data-cmd="formatBlock" data-val="H3">H3</button>
          <button type="button" class="editor-tool-btn" data-cmd="formatBlock" data-val="P">P</button>
          <button type="button" class="editor-tool-btn" data-cmd="bold"><strong>B</strong></button>
          <button type="button" class="editor-tool-btn" data-cmd="italic"><em>I</em></button>
          <button type="button" class="editor-tool-btn" data-cmd="underline"><u>U</u></button>
          <button type="button" class="editor-tool-btn" data-cmd="insertUnorderedList">• List</button>
          <button type="button" class="editor-tool-btn" data-cmd="insertOrderedList">1. List</button>
          <button type="button" class="editor-tool-btn" data-cmd="formatBlock" data-val="BLOCKQUOTE">❝ Quote</button>
          <button type="button" class="editor-tool-btn" data-cmd="undo">↶</button>
          <button type="button" class="editor-tool-btn" data-cmd="redo">↷</button>
          <input id="find-in-ch" class="input" placeholder="Find in chapter..." style="max-width:170px;padding:4px 8px;font-size:0.8rem;margin-left:auto;" />
          <button type="button" class="btn btn--ghost btn--sm" id="toggle-focus">${sv.distractionFree ? "Exit Focus" : "Focus Mode"}</button>
          <button type="button" class="btn btn--primary btn--sm" id="btn-save-prose">Save Draft</button>
        </div>
        <div id="prose-editor" class="prose-editor" contenteditable="true" spellcheck="true">${ch.content.prose_html || (ch.content.prose_text ? `<p>${escapeHtml(ch.content.prose_text).replace(/\n/g, "<br>")}</p>` : "")}</div>
        <div class="editor-statusbar">
          <span id="save-status" class="save-pill--saved">Saved (v${versionSeq})</span>
          <span id="wc-status">${ch.word_count.toLocaleString()} words · ${ch.char_count.toLocaleString()} chars</span>
        </div>
      </div>
    `;
    bindTab = () => {
      const editor = container.querySelector("#prose-editor");
      const statusEl = container.querySelector("#save-status");
      const wcEl = container.querySelector("#wc-status");

      const doSave = async () => {
        if (!editor || !document.body.contains(editor)) return;
        const prose_html = editor.innerHTML;
        const prose_text = editor.innerText || "";
        statusEl.className = "save-pill--saving";
        statusEl.textContent = "Saving...";
        try {
          const saved = await api.saveChapterContent(ch.id, {
            synopsis: ch.content.synopsis, prose_html, prose_text,
            author_notes: ch.content.author_notes, continuity_notes: ch.content.continuity_notes,
            revision_notes: ch.content.revision_notes, expected_version_seq: versionSeq,
          });
          versionSeq = saved.version_seq;
          ch.content.prose_html = prose_html;
          ch.content.prose_text = prose_text;
          isDirty = false;
          statusEl.className = "save-pill--saved";
          statusEl.textContent = `Saved (v${versionSeq})`;
          wcEl.textContent = `${saved.word_count.toLocaleString()} words · ${saved.char_count.toLocaleString()} chars`;
        } catch (err) {
          statusEl.className = "save-pill--error";
          statusEl.textContent = `Save failed (text preserved): ${err.message}`;
          showToast(err.message, "error");
        }
      };

      editor.addEventListener("input", () => {
        isDirty = true;
        const { words, chars: clen } = countText(editor.innerText || "");
        wcEl.textContent = `${words.toLocaleString()} words · ${clen.toLocaleString()} chars`;
        statusEl.className = "save-pill--dirty";
        statusEl.textContent = "Unsaved changes...";
        clearTimeout(autoTimer);
        autoTimer = setTimeout(() => { if (isDirty) doSave(); }, 2500);
      });
      container.querySelector("#btn-save-prose").addEventListener("click", doSave);
      container.querySelector("#toggle-focus").addEventListener("click", () => { sv.distractionFree = !sv.distractionFree; rerun(); });
      container.querySelectorAll("[data-cmd]").forEach((btn) => {
        btn.addEventListener("click", () => {
          editor.focus();
          document.execCommand(btn.dataset.cmd, false, btn.dataset.val || null);
        });
      });
      container.querySelector("#find-in-ch").addEventListener("keydown", (e) => {
        if (e.key === "Enter" && e.target.value) {
          window.find?.(e.target.value);
        }
      });
    };
  } else if (tab === "overview") {
    tabHtml = `
      <form id="ch-meta-form" class="panel panel__body--padded form-grid">
        <h3 class="panel__title">Metadata, POV &amp; Chronology</h3>
        <div class="form-row">
          <div class="field"><label class="field__label">Title</label><input name="title" class="input" value="${escapeHtml(ch.title)}" /></div>
          <div class="field"><label class="field__label">Status</label><select name="status" class="select">${CH_STATUSES.map((s) => `<option value="${s}" ${ch.status === s ? "selected" : ""}>${s}</option>`).join("")}</select></div>
          <div class="field"><label class="field__label">Canon Status</label><select name="canon_status" class="select">${CANON_OPTS.map((c) => `<option value="${c}" ${ch.canon_status === c ? "selected" : ""}>${c}</option>`).join("")}</select></div>
        </div>
        <div class="form-row">
          <div class="field"><label class="field__label">POV Mode</label><select name="pov_mode" class="select">${POV_MODES.map((m) => `<option value="${m}" ${ch.pov_mode === m ? "selected" : ""}>${m}</option>`).join("")}</select></div>
          <div class="field"><label class="field__label">Tense</label><select name="tense" class="select">${TENSES.map((t) => `<option value="${t}" ${ch.tense === t ? "selected" : ""}>${t}</option>`).join("")}</select></div>
          <div class="field"><label class="field__label">Primary Focus Character</label><select name="primary_character_id" class="select"><option value="">None</option>${chars.map((c) => `<option value="${c.id}" ${ch.primary_character_id === c.id ? "selected" : ""}>${escapeHtml(c.full_name)}</option>`).join("")}</select></div>
        </div>
        <div class="form-row">
          <div class="field"><label class="field__label">Reading Order # (Independent)</label><input name="reading_order_num" type="number" step="any" class="input" value="${ch.reading_order_num ?? ""}" /></div>
          <div class="field"><label class="field__label">Fictional Chronology Label</label><input name="chronology_label" class="input" value="${escapeHtml(ch.chronology_label)}" placeholder="e.g. Year 402 — 3 yrs before Ch 1" /></div>
          <div class="field"><label class="field__label">Narrative Type</label><select name="narrative_type" class="select">${CHRONO_MODES.map((m) => `<option value="${m}" ${ch.narrative_type === m ? "selected" : ""}>${m}</option>`).join("")}</select></div>
        </div>
        <div class="field"><label class="field__label">Separate Synopsis</label><textarea name="synopsis" class="textarea" rows="3">${escapeHtml(ch.content.synopsis)}</textarea></div>
        <div class="form-row">
          <div class="field"><label class="field__label">Author Notes</label><textarea name="author_notes" class="textarea" rows="2">${escapeHtml(ch.content.author_notes)}</textarea></div>
          <div class="field"><label class="field__label">Continuity Notes</label><textarea name="continuity_notes" class="textarea" rows="2">${escapeHtml(ch.content.continuity_notes)}</textarea></div>
        </div>
        <div><button type="submit" class="btn btn--primary btn--sm">Save Overview &amp; Notes</button></div>
      </form>
      <section class="panel panel__body--padded">
        <h3 class="panel__title" style="margin-bottom:8px;">Linked Storyverse Entities (${ch.entity_links.length})</h3>
        <div class="metric-chips" style="margin-bottom:10px;">
          ${ch.entity_links.map((lk) => `<span class="badge badge--novel">${escapeHtml(lk.entity_type)}: ${escapeHtml(lk.entity_label)} <button type="button" style="border:none;background:transparent;color:inherit;cursor:pointer;padding:0;" data-del-slink="${lk.id}">×</button></span>`).join("") || `<span class="field__hint">Link characters, lore, locations, or events without duplicating them.</span>`}
        </div>
        <form id="ch-link-form" class="action-row" style="flex-wrap:wrap;gap:8px;">
          <select name="entity_type" class="select" id="ch-link-type">
            <option value="character">Character</option><option value="lore">Lore</option><option value="location">Location</option><option value="event">Event</option>
          </select>
          <select name="entity_id" class="select" id="ch-link-id">${chars.map((c) => `<option value="${c.id}">${escapeHtml(c.full_name)}</option>`).join("")}</select>
          <button type="submit" class="btn btn--secondary btn--sm">Link Entity</button>
        </form>
      </section>
    `;
    bindTab = () => {
      container.querySelector("#ch-meta-form").addEventListener("submit", async (e) => {
        e.preventDefault();
        const fd = new FormData(e.target);
        const nt = String(fd.get("narrative_type"));
        await api.updateChapter(ch.id, {
          title: String(fd.get("title")), status: String(fd.get("status")), canon_status: String(fd.get("canon_status")),
          pov_mode: String(fd.get("pov_mode")), tense: String(fd.get("tense")),
          primary_character_id: fd.get("primary_character_id") ? Number(fd.get("primary_character_id")) : null,
          reading_order_num: fd.get("reading_order_num") ? Number(fd.get("reading_order_num")) : null,
          chronology_label: String(fd.get("chronology_label") || ""), narrative_type: nt, is_nonlinear: nt !== "Standard",
        });
        await api.saveChapterContent(ch.id, {
          ...ch.content, synopsis: String(fd.get("synopsis") || ""),
          author_notes: String(fd.get("author_notes") || ""),
          continuity_notes: String(fd.get("continuity_notes") || ""),
        });
        showToast("Chapter overview saved.", "success"); rerun();
      });
      const typeSel = container.querySelector("#ch-link-type");
      const idSel = container.querySelector("#ch-link-id");
      typeSel.addEventListener("change", () => {
        const list = typeSel.value === "character" ? chars.map((x) => [x.id, x.full_name]) : typeSel.value === "lore" ? loreItems.map((x) => [x.id, x.name]) : typeSel.value === "location" ? locs.map((x) => [x.id, x.name]) : evs.map((x) => [x.id, x.name]);
        idSel.innerHTML = list.map(([id, nm]) => `<option value="${id}">${escapeHtml(nm)}</option>`).join("");
      });
      container.querySelector("#ch-link-form").addEventListener("submit", async (e) => {
        e.preventDefault();
        const fd = new FormData(e.target);
        try {
          await api.addStoryLink({ scope_type: "chapter", scope_id: ch.id, entity_type: String(fd.get("entity_type")), entity_id: Number(fd.get("entity_id")) });
          showToast("Entity linked.", "success"); rerun();
        } catch (err) { showToast(err.message, "error"); }
      });
      container.querySelectorAll("[data-del-slink]").forEach((b) => b.addEventListener("click", async () => { await api.deleteStoryLink(Number(b.dataset.delSlink)); rerun(); }));
    };
  } else if (tab === "scenes") {
    tabHtml = `
      <div class="stack">
        ${ch.scenes.map((sc, i) => `
          <article class="panel panel__body--padded">
            <div class="section-bar" style="margin-bottom:6px;">
              <div><strong>Scene ${sc.scene_number}: ${escapeHtml(sc.title)}</strong> <span class="badge badge--novel">${escapeHtml(sc.status)}</span> <span class="badge loc-type-pill">${escapeHtml(sc.chronology_type)}</span></div>
              <div class="action-row" style="gap:4px;">
                <button type="button" class="icon-btn" data-sc-move="${sc.id}" data-dir="-1" ${i === 0 ? "disabled" : ""}>${icon("arrowUp")}</button>
                <button type="button" class="icon-btn" data-sc-move="${sc.id}" data-dir="1" ${i === ch.scenes.length - 1 ? "disabled" : ""}>${icon("arrowDown")}</button>
                <button type="button" class="btn btn--ghost btn--sm" data-sc-dup="${sc.id}">Dup</button>
                <button type="button" class="btn btn--ghost btn--sm" data-sc-split="${sc.id}">Split</button>
                <button type="button" class="icon-btn" data-sc-del="${sc.id}">${icon("trash")}</button>
              </div>
            </div>
            <div class="field__hint">${sc.location_name ? `Location: ${escapeHtml(sc.location_name)} · ` : ""}${sc.pov_character_name ? `POV: ${escapeHtml(sc.pov_character_name)} · ` : ""}${sc.time_label ? `Time: ${escapeHtml(sc.time_label)} · ` : ""}${sc.word_count} words</div>
            <div class="metric-chips" style="margin:6px 0;">
              ${sc.participants.map((p) => `<span class="badge badge--series">${escapeHtml(p.character_name)} (${escapeHtml(p.role)})</span>`).join("")}
            </div>
            <textarea class="textarea" rows="3" data-sc-draft="${sc.id}" placeholder="Scene draft...">${escapeHtml(sc.draft_text)}</textarea>
            <div style="margin-top:6px;"><button type="button" class="btn btn--secondary btn--sm" data-sc-save="${sc.id}">Save Scene Draft</button></div>
          </article>
        `).join("") || `<p class="field__hint">No scenes yet. Add scenes to outline, reorder, split, combine, and assign multiple participants.</p>`}
        <form id="sc-add-form" class="panel panel__body--padded form-grid">
          <h3 class="panel__title">Add Scene</h3>
          <div class="form-row">
            <input name="title" class="input" required placeholder="Scene title *" />
            <select name="chronology_type" class="select">${CHRONO_MODES.map((m) => `<option value="${m}">${m}</option>`).join("")}</select>
            <select name="location_id" class="select"><option value="">Location (optional)</option>${locs.map((l) => `<option value="${l.id}">${escapeHtml(l.name)}</option>`).join("")}</select>
          </div>
          <div class="form-row">
            <select name="pov_character_id" class="select"><option value="">POV Character</option>${chars.map((c) => `<option value="${c.id}">${escapeHtml(c.full_name)}</option>`).join("")}</select>
            <input name="time_label" class="input" placeholder="Scene time/date" />
            <select name="event_id" class="select"><option value="">Linked Event</option>${evs.map((e) => `<option value="${e.id}">${escapeHtml(e.name)}</option>`).join("")}</select>
          </div>
          <textarea name="summary" class="textarea" rows="2" placeholder="Scene summary..."></textarea>
          <div><button type="submit" class="btn btn--primary btn--sm">${icon("plus")} <span>Add Scene</span></button></div>
        </form>
      </div>
    `;
    bindTab = () => {
      container.querySelector("#sc-add-form").addEventListener("submit", async (e) => {
        e.preventDefault();
        const fd = new FormData(e.target);
        await api.createScene(ch.id, {
          title: String(fd.get("title")), chronology_type: String(fd.get("chronology_type")),
          location_id: fd.get("location_id") ? Number(fd.get("location_id")) : null,
          pov_character_id: fd.get("pov_character_id") ? Number(fd.get("pov_character_id")) : null,
          event_id: fd.get("event_id") ? Number(fd.get("event_id")) : null,
          time_label: String(fd.get("time_label") || ""), summary: String(fd.get("summary") || ""),
        });
        showToast("Scene added.", "success"); rerun();
      });
      container.querySelectorAll("[data-sc-save]").forEach((b) => b.addEventListener("click", async () => {
        const sid = Number(b.dataset.scSave);
        const txt = container.querySelector(`[data-sc-draft="${sid}"]`).value;
        await api.updateScene(sid, { draft_text: txt });
        showToast("Scene draft saved.", "success"); rerun();
      }));
      container.querySelectorAll("[data-sc-dup]").forEach((b) => b.addEventListener("click", async () => { await api.duplicateScene(Number(b.dataset.scDup)); rerun(); }));
      container.querySelectorAll("[data-sc-split]").forEach((b) => b.addEventListener("click", async () => { await api.splitScene(Number(b.dataset.scSplit)); showToast("Scene split.", "success"); rerun(); }));
      container.querySelectorAll("[data-sc-del]").forEach((b) => b.addEventListener("click", async () => {
        if (await confirmDialog({ title: "Delete Scene?", message: "Removes this scene permanently.", confirmText: "Delete", danger: true })) {
          await api.deleteScene(Number(b.dataset.scDel)); rerun();
        }
      }));
      container.querySelectorAll("[data-sc-move]").forEach((b) => b.addEventListener("click", async () => {
        const sid = Number(b.dataset.scMove), dir = Number(b.dataset.dir);
        const ids = ch.scenes.map((s) => s.id), idx = ids.indexOf(sid), nxt = idx + dir;
        if (nxt < 0 || nxt >= ids.length) return;
        [ids[idx], ids[nxt]] = [ids[nxt], ids[idx]];
        await api.reorderScenes(ids); rerun();
      }));
    };
  } else if (tab === "treatment") {
    const tr = ch.treatment;
    const tf = (k, lbl) => `<div class="field"><label class="field__label">${lbl}</label><textarea name="${k}" class="textarea" rows="3">${escapeHtml(tr[k] || "")}</textarea></div>`;
    tabHtml = `
      <form id="ch-treat-form" class="panel panel__body--padded form-grid">
        <h3 class="panel__title">Structured Chapter Treatment (Separate from Prose)</h3>
        ${tf("one_paragraph_outline", "One-Paragraph Outline")}
        ${tf("detailed_treatment", "Detailed Chapter Treatment")}
        ${tf("scene_by_scene_treatment", "Scene-by-Scene Treatment")}
        <div class="form-row">${tf("character_focus_treatment", "Character Focus")}${tf("plot_focus_treatment", "Plot Focus")}</div>
        <div class="form-row">${tf("conflict_resolution", "Conflict & Resolution")}${tf("objectives", "Chapter Objectives")}</div>
        <div class="form-row">${tf("setup_payoff", "Setup & Payoff")}${tf("foreshadowing", "Foreshadowing")}</div>
        <div class="form-row">${tf("revelations", "Important Revelations")}${tf("emotional_progression", "Emotional Progression")}</div>
        ${tf("consequences", "Consequences of the Chapter")}
        <div><button type="submit" class="btn btn--primary btn--sm">Save Treatment</button></div>
      </form>
    `;
    bindTab = () => {
      container.querySelector("#ch-treat-form").addEventListener("submit", async (e) => {
        e.preventDefault();
        const fd = new FormData(e.target);
        const payload = { template_name: tr.template_name || "Standard Treatment" };
        for (const [k, v] of fd.entries()) payload[k] = String(v);
        await api.saveChapterTreatment(ch.id, payload);
        showToast("Treatment saved.", "success");
      });
    };
  } else if (tab === "continuity") {
    const cont = await api.getChapterContinuity(ch.id);
    tabHtml = `
      <div class="stack">
        <section class="panel panel__body--padded">
          <h3 class="panel__title" style="margin-bottom:8px;">Deterministic Continuity Warnings (${cont.warnings.length})</h3>
          ${cont.warnings.length ? cont.warnings.map((w) => `<div class="warn-card warn-card--${w.severity}" style="margin-bottom:8px;"><strong>${escapeHtml(w.code)}</strong><div class="field__hint">${escapeHtml(w.message)}</div></div>`).join("") : `<p class="field__hint">No deterministic continuity warnings detected for this chapter.</p>`}
        </section>
        <section class="panel panel__body--padded">
          <h3 class="panel__title" style="margin-bottom:8px;">Characters &amp; Recorded Knowledge Boundaries (${cont.characters.length})</h3>
          ${cont.characters.map((c) => `<div class="ordered-row" style="padding:10px 12px;margin-bottom:8px;"><div><strong>${escapeHtml(c.full_name)}</strong> (${escapeHtml(c.status)})<div class="field__hint">${c.knowledge.length ? c.knowledge.map((k) => `${escapeHtml(k.title)} [${escapeHtml(k.is_accurate)}]`).join(" · ") : "No explicit knowledge records yet."}</div></div></div>`).join("") || `<p class="field__hint">No characters linked to this chapter/scenes yet.</p>`}
        </section>
      </div>
    `;
  } else if (tab === "revisions") {
    const revs = await api.listRevisions("chapter", ch.id);
    tabHtml = `
      <section class="panel panel__body--padded">
        <h3 class="panel__title" style="margin-bottom:10px;">Save Revision / Alternate Draft</h3>
        <form id="rev-save-form" class="action-row" style="flex-wrap:wrap;gap:8px;">
          <input name="label" class="input" placeholder="Label (e.g. Draft 2, Alternate Ending)" style="max-width:260px;" />
          <input name="notes" class="input" placeholder="Revision notes..." style="max-width:260px;" />
          <label style="display:flex;align-items:center;gap:6px;font-size:0.84rem;"><input type="checkbox" name="alt" /> Alternate Draft</label>
          <button type="submit" class="btn btn--primary btn--sm">Save Revision</button>
        </form>
      </section>
      <div class="stack" style="margin-top:12px;">
        ${revs.map((r) => `
          <article class="panel panel__body--padded">
            <div class="section-bar">
              <div><strong>${escapeHtml(r.revision_label)}</strong> ${r.is_alternate_draft ? `<span class="badge badge--series">Alternate</span>` : ""} <span class="field__hint">· ${r.word_count.toLocaleString()} words · ${formatDateTime(r.created_at)}</span></div>
              <button type="button" class="btn btn--secondary btn--sm" data-restore-rev="${r.id}">Restore</button>
            </div>
            ${r.revision_notes ? `<p class="field__hint" style="margin-top:4px;">${escapeHtml(r.revision_notes)}</p>` : ""}
          </article>
        `).join("") || `<p class="field__hint">No revisions saved yet.</p>`}
      </div>
    `;
    bindTab = () => {
      container.querySelector("#rev-save-form").addEventListener("submit", async (e) => {
        e.preventDefault();
        const fd = new FormData(e.target);
        await api.saveRevision({
          scope_type: "chapter", scope_id: ch.id,
          revision_label: String(fd.get("label") || ""),
          revision_notes: String(fd.get("notes") || ""),
          is_alternate_draft: fd.get("alt") === "on",
        });
        showToast("Revision saved.", "success"); rerun();
      });
      container.querySelectorAll("[data-restore-rev]").forEach((b) => b.addEventListener("click", async () => {
        if (await confirmDialog({ title: "Restore Revision?", message: "Your current draft will be auto-archived first before restoring.", confirmText: "Restore" })) {
          await api.restoreRevision(Number(b.dataset.restoreRev));
          showToast("Revision restored (prior draft archived).", "success"); rerun();
        }
      }));
    };
  }

  container.innerHTML = `
    <div class="stack view-enter">
      <div class="section-bar" style="flex-wrap:wrap;gap:8px;">
        <div class="action-row">
          <button type="button" class="btn btn--ghost btn--sm" id="ch-back">${icon("arrowLeft")} <span>All Chapters</span></button>
          ${ch.prev_chapter_id ? `<button type="button" class="btn btn--ghost btn--sm" data-jump-ch="${ch.prev_chapter_id}">← Prev</button>` : ""}
          ${ch.next_chapter_id ? `<button type="button" class="btn btn--ghost btn--sm" data-jump-ch="${ch.next_chapter_id}">Next →</button>` : ""}
        </div>
        <div class="action-row">
          <a class="btn btn--ghost btn--sm" href="/api/chapters/${ch.id}/export" download>${icon("download")} <span>Export MD</span></a>
          <button type="button" class="btn btn--danger btn--sm" id="ch-del">${icon("trash")} <span>Delete</span></button>
        </div>
      </div>

      <div>
        <h2 style="font-size:1.35rem;font-weight:800;">Ch ${ch.chapter_number}: ${escapeHtml(ch.title)}</h2>
        <div class="field__hint">${escapeHtml(ch.project_title)} · ${ch.word_count.toLocaleString()} words · ${ch.scenes.length} scene(s) · ${escapeHtml(ch.status)}</div>
      </div>

      <div class="segmented" style="flex-wrap:wrap;">
        ${[["prose", "Prose Editor"], ["overview", "Overview & Links"], ["scenes", `Scenes (${ch.scenes.length})`], ["treatment", "Treatment"], ["continuity", "Continuity"], ["revisions", `Revisions (${ch.revision_count})`]]
          .map(([id, label]) => `<button type="button" class="segmented__btn ${tab === id ? "is-active" : ""}" data-ed-tab="${id}">${label}</button>`).join("")}
      </div>

      ${tabHtml}
    </div>
  `;

  container.querySelector("#ch-back").addEventListener("click", () => { sv.selectedChapterId = null; sv.distractionFree = false; rerun(); });
  container.querySelectorAll("[data-jump-ch]").forEach((b) => b.addEventListener("click", () => { sv.selectedChapterId = Number(b.dataset.jumpCh); rerun(); }));
  container.querySelectorAll("[data-ed-tab]").forEach((b) => b.addEventListener("click", () => { sv.editorTab = b.dataset.edTab; rerun(); }));
  container.querySelector("#ch-del").addEventListener("click", async () => {
    if (await confirmDialog({ title: "Delete Chapter?", message: "Removes this chapter, scenes, treatments, and revisions permanently.", confirmText: "Delete", danger: true })) {
      await api.deleteChapter(ch.id); sv.selectedChapterId = null; showToast("Chapter deleted.", "success"); rerun();
    }
  });
  bindTab();
}
