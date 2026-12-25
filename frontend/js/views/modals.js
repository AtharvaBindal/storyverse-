/**
 * Shared modals for Storyverse V0.2:
 * Universe, Series, Project/Book, Part, Attach Existing Project, and Safe Deletion dialogs.
 */

import { api } from "../api.js";
import {
  closeModal,
  confirmDialog,
  escapeHtml,
  icon,
  openModal,
  showToast,
} from "../ui.js";

export const PROJECT_TYPES = ["Novel", "Book", "Series", "Short Story", "Worldbuilding", "Other"];
export const SERIES_STATUSES = ["Planning", "In Progress", "On Hold", "Completed"];
export const PROJECT_STATUSES = ["Planning", "Outlining", "Writing", "Editing", "Completed", "On Hold"];
export const PART_STATUSES = ["Planning", "Outlining", "Writing", "Completed", "On Hold"];

function bindCoverUploader(modalRoot, existingCoverPath) {
  const input = modalRoot.querySelector("#modal-cover-input");
  const preview = modalRoot.querySelector("#modal-cover-preview");
  const filenameEl = modalRoot.querySelector("#modal-cover-filename");
  const removeBtn = modalRoot.querySelector("#modal-remove-cover-btn");
  const errEl = modalRoot.querySelector("#modal-cover-error");

  const state = { selectedFile: null, removeExisting: false };
  if (!input) return state;

  input.addEventListener("change", () => {
    errEl.textContent = "";
    const file = input.files?.[0];
    if (!file) return;
    if (file.size > 5 * 1024 * 1024) {
      errEl.textContent = "Cover image must be 5 MB or smaller.";
      input.value = "";
      return;
    }
    state.selectedFile = file;
    state.removeExisting = false;
    const reader = new FileReader();
    reader.onload = (e) => {
      preview.innerHTML = `<img src="${e.target.result}" alt="Selected cover preview" />`;
    };
    reader.readAsDataURL(file);
    filenameEl.textContent = `Selected: ${file.name}`;
    removeBtn.hidden = false;
  });

  removeBtn?.addEventListener("click", () => {
    state.selectedFile = null;
    input.value = "";
    if (existingCoverPath) state.removeExisting = true;
    preview.innerHTML = icon("image");
    filenameEl.textContent = "Cover image will be removed on save.";
    removeBtn.hidden = true;
  });

  return state;
}

function coverUploaderHtml(existingCoverPath) {
  return `
    <div class="field">
      <label class="field__label">Cover Image (optional)</label>
      <div class="cover-uploader">
        <div class="cover-uploader__preview" id="modal-cover-preview">
          ${existingCoverPath ? `<img src="${escapeHtml(existingCoverPath)}" alt="Cover preview" />` : icon("image")}
        </div>
        <div class="cover-uploader__meta">
          <div class="field__hint" id="modal-cover-filename">
            ${existingCoverPath ? "Current cover image saved locally." : "PNG, JPG, WebP, or GIF (max 5 MB)."}
          </div>
          <div class="cover-uploader__actions">
            <label class="btn btn--secondary btn--sm" for="modal-cover-input">
              ${icon("upload")} <span>Choose Image</span>
            </label>
            <input id="modal-cover-input" type="file" accept=".png,.jpg,.jpeg,.webp,.gif,image/*" hidden />
            <button type="button" class="btn btn--ghost btn--sm" id="modal-remove-cover-btn" ${existingCoverPath ? "" : "hidden"}>
              Remove
            </button>
          </div>
        </div>
      </div>
      <div class="field__error" id="modal-cover-error"></div>
    </div>
  `;
}

/* ==================== UNIVERSE MODAL ==================== */

export function openUniverseModal({ universe = null, onSaved = null } = {}) {
  const isEdit = Boolean(universe);
  const modalRoot = openModal({
    title: isEdit ? "Edit Universe" : "Create New Universe",
    bodyHtml: `
      <form id="universe-form" class="form-grid" novalidate>
        <div class="field">
          <label class="field__label" for="universe-name">Universe Name *</label>
          <input id="universe-name" class="input" type="text" maxlength="160" placeholder="e.g., SPACE STORY" value="${escapeHtml(universe?.name || "")}" required />
          <div class="field__error" id="universe-name-error"></div>
        </div>
        <div class="field">
          <label class="field__label" for="universe-desc">Description</label>
          <textarea id="universe-desc" class="textarea" maxlength="5000" placeholder="Describe the core premise, tone, or rules of this universe...">${escapeHtml(universe?.description || "")}</textarea>
        </div>
        ${coverUploaderHtml(universe?.cover_image_path)}
      </form>
    `,
    footerHtml: `
      <button type="button" class="btn btn--ghost" data-modal-close>Cancel</button>
      <button type="button" class="btn btn--primary" id="save-universe-btn">${isEdit ? "Save Changes" : "Create Universe"}</button>
    `,
  });

  const nameInput = modalRoot.querySelector("#universe-name");
  const descInput = modalRoot.querySelector("#universe-desc");
  const nameErr = modalRoot.querySelector("#universe-name-error");
  const formErr = modalRoot.querySelector("#modal-cover-error");
  const saveBtn = modalRoot.querySelector("#save-universe-btn");
  const coverState = bindCoverUploader(modalRoot, universe?.cover_image_path);
  nameInput.focus();

  const submit = async () => {
    nameErr.textContent = "";
    formErr.textContent = "";
    const name = nameInput.value.trim();
    if (!name) {
      nameErr.textContent = "Please enter a name for this universe.";
      nameInput.focus();
      return;
    }
    saveBtn.disabled = true;
    saveBtn.textContent = isEdit ? "Saving..." : "Creating...";
    try {
      let saved = isEdit
        ? await api.updateUniverse(universe.id, { name, description: descInput.value.trim() })
        : await api.createUniverse({ name, description: descInput.value.trim() });
      if (isEdit && coverState.removeExisting && !coverState.selectedFile) {
        saved = await api.removeUniverseCover(saved.id);
      }
      if (coverState.selectedFile) {
        saved = await api.uploadUniverseCover(saved.id, coverState.selectedFile);
      }
      closeModal();
      showToast(isEdit ? `Updated "${saved.name}".` : `Created universe "${saved.name}".`, "success");
      onSaved?.(saved);
    } catch (err) {
      formErr.textContent = err.message;
      saveBtn.disabled = false;
      saveBtn.textContent = isEdit ? "Save Changes" : "Create Universe";
    }
  };

  saveBtn.addEventListener("click", submit);
  modalRoot.querySelector("#universe-form").addEventListener("submit", (e) => {
    e.preventDefault();
    submit();
  });
}

/* ==================== SERIES MODAL ==================== */

export async function openSeriesModal({
  series = null,
  defaultUniverseId = null,
  onSaved = null,
} = {}) {
  const isEdit = Boolean(series);
  let universes = [];
  try {
    universes = await api.listUniverses({ sort: "name_asc" });
  } catch (err) {
    showToast(err.message, "error");
    return;
  }
  if (!universes.length) {
    showToast("Create a universe first before creating a series.", "info");
    return;
  }

  const initUniId = isEdit ? series.universe_id : defaultUniverseId ?? universes[0].id;
  const modalRoot = openModal({
    title: isEdit ? "Edit Series" : "Create New Series",
    bodyHtml: `
      <form id="series-form" class="form-grid" novalidate>
        <div class="field">
          <label class="field__label" for="series-name">Series Name *</label>
          <input id="series-name" class="input" type="text" maxlength="160" placeholder="e.g., Rise of the Unit Spectre" value="${escapeHtml(series?.name || "")}" required />
          <div class="field__error" id="series-name-error"></div>
        </div>
        <div class="form-row">
          <div class="field">
            <label class="field__label" for="series-universe">Parent Universe *</label>
            <select id="series-universe" class="select">
              ${universes.map((u) => `<option value="${u.id}" ${Number(initUniId) === u.id ? "selected" : ""}>${escapeHtml(u.name)}</option>`).join("")}
            </select>
          </div>
          <div class="field">
            <label class="field__label" for="series-status">Status</label>
            <select id="series-status" class="select">
              ${SERIES_STATUSES.map((st) => `<option value="${st}" ${(series?.status || "Planning") === st ? "selected" : ""}>${st}</option>`).join("")}
            </select>
          </div>
        </div>
        <div class="field">
          <label class="field__label" for="series-order">Series Order (optional)</label>
          <input id="series-order" class="input" type="number" min="1" placeholder="Auto" value="${series?.series_order ?? ""}" />
        </div>
        <div class="field">
          <label class="field__label" for="series-desc">Description</label>
          <textarea id="series-desc" class="textarea" maxlength="5000" placeholder="Overview of this series arc...">${escapeHtml(series?.description || "")}</textarea>
        </div>
        ${coverUploaderHtml(series?.cover_image_path)}
      </form>
    `,
    footerHtml: `
      <button type="button" class="btn btn--ghost" data-modal-close>Cancel</button>
      <button type="button" class="btn btn--primary" id="save-series-btn">${isEdit ? "Save Changes" : "Create Series"}</button>
    `,
  });

  const nameInput = modalRoot.querySelector("#series-name");
  const uniSelect = modalRoot.querySelector("#series-universe");
  const statusSelect = modalRoot.querySelector("#series-status");
  const orderInput = modalRoot.querySelector("#series-order");
  const descInput = modalRoot.querySelector("#series-desc");
  const nameErr = modalRoot.querySelector("#series-name-error");
  const formErr = modalRoot.querySelector("#modal-cover-error");
  const saveBtn = modalRoot.querySelector("#save-series-btn");
  const coverState = bindCoverUploader(modalRoot, series?.cover_image_path);
  nameInput.focus();

  const submit = async () => {
    nameErr.textContent = "";
    formErr.textContent = "";
    const name = nameInput.value.trim();
    if (!name) {
      nameErr.textContent = "Please enter a name for this series.";
      nameInput.focus();
      return;
    }
    const orderRaw = orderInput.value.trim();
    const payload = {
      universe_id: Number(uniSelect.value),
      name,
      description: descInput.value.trim(),
      status: statusSelect.value,
      series_order: orderRaw ? Number(orderRaw) : null,
    };
    saveBtn.disabled = true;
    saveBtn.textContent = isEdit ? "Saving..." : "Creating...";
    try {
      let saved = isEdit
        ? await api.updateSeries(series.id, payload)
        : await api.createSeries(payload);
      if (isEdit && coverState.removeExisting && !coverState.selectedFile) {
        saved = await api.removeSeriesCover(saved.id);
      }
      if (coverState.selectedFile) {
        saved = await api.uploadSeriesCover(saved.id, coverState.selectedFile);
      }
      closeModal();
      showToast(isEdit ? `Updated series "${saved.name}".` : `Created series "${saved.name}".`, "success");
      onSaved?.(saved);
    } catch (err) {
      formErr.textContent = err.message;
      saveBtn.disabled = false;
      saveBtn.textContent = isEdit ? "Save Changes" : "Create Series";
    }
  };

  saveBtn.addEventListener("click", submit);
  modalRoot.querySelector("#series-form").addEventListener("submit", (e) => {
    e.preventDefault();
    submit();
  });
}

/* ==================== PROJECT / BOOK MODAL ==================== */

export async function openProjectModal({
  project = null,
  defaultUniverseId = null,
  defaultSeriesId = null,
  defaultType = null,
  onSaved = null,
} = {}) {
  const isEdit = Boolean(project);
  let universes = [];
  let allSeries = [];
  try {
    [universes, allSeries] = await Promise.all([
      api.listUniverses({ sort: "name_asc" }),
      api.listSeries({ sort: "name_asc" }),
    ]);
  } catch (err) {
    showToast(err.message, "error");
    return;
  }

  const initUniId = isEdit ? project.universe_id ?? "" : defaultUniverseId ?? "";
  const initSeriesId = isEdit ? project.series_id ?? "" : defaultSeriesId ?? "";
  const initType = project?.project_type || defaultType || (initSeriesId ? "Book" : "Novel");

  const modalRoot = openModal({
    title: isEdit ? "Edit Project / Book" : initSeriesId ? "Create New Book in Series" : "Create New Project",
    bodyHtml: `
      <form id="project-form" class="form-grid" novalidate>
        <div class="field">
          <label class="field__label" for="project-title">Title *</label>
          <input id="project-title" class="input" type="text" maxlength="200" placeholder="e.g., Book 1: Echoes of Vega" value="${escapeHtml(project?.title || "")}" required />
          <div class="field__error" id="project-title-error"></div>
        </div>

        <div class="form-row">
          <div class="field">
            <label class="field__label" for="project-universe">Universe</label>
            <select id="project-universe" class="select">
              <option value="">— Unassigned —</option>
              ${universes.map((u) => `<option value="${u.id}" ${String(initUniId) === String(u.id) ? "selected" : ""}>${escapeHtml(u.name)}</option>`).join("")}
            </select>
          </div>
          <div class="field">
            <label class="field__label" for="project-series">Series (optional)</label>
            <select id="project-series" class="select"></select>
          </div>
        </div>

        <div class="form-row">
          <div class="field">
            <label class="field__label" for="project-type">Project Type</label>
            <select id="project-type" class="select">
              ${PROJECT_TYPES.map((t) => `<option value="${t}" ${initType === t ? "selected" : ""}>${t}</option>`).join("")}
            </select>
          </div>
          <div class="field">
            <label class="field__label" for="project-status">Status</label>
            <select id="project-status" class="select">
              ${PROJECT_STATUSES.map((st) => `<option value="${st}" ${(project?.status || "Planning") === st ? "selected" : ""}>${st}</option>`).join("")}
            </select>
          </div>
        </div>

        <div class="form-row">
          <div class="field">
            <label class="field__label" for="project-book-num">Book Number (if in a series)</label>
            <input id="project-book-num" class="input" type="number" min="1" placeholder="Auto" value="${project?.book_number ?? ""}" />
          </div>
          <div class="field">
            <label class="field__label" for="project-genre">Genre (optional)</label>
            <input id="project-genre" class="input" type="text" maxlength="100" placeholder="e.g., Space Opera" value="${escapeHtml(project?.genre || "")}" />
          </div>
        </div>

        <div class="field">
          <label class="field__label" for="project-tags">Tags (comma-separated, optional)</label>
          <input id="project-tags" class="input" type="text" maxlength="500" placeholder="e.g., sci-fi, first contact, trilogy" value="${escapeHtml(project?.tags || "")}" />
        </div>

        <div class="form-row">
          <div class="field">
            <label class="field__label" for="project-start-date">Start Date (optional)</label>
            <input id="project-start-date" class="input" type="date" value="${escapeHtml(project?.start_date || "")}" />
          </div>
          <div class="field">
            <label class="field__label" for="project-target-date">Target Completion (optional)</label>
            <input id="project-target-date" class="input" type="date" value="${escapeHtml(project?.target_completion_date || "")}" />
          </div>
        </div>

        <div class="field">
          <label class="field__label" for="project-desc">Description</label>
          <textarea id="project-desc" class="textarea" maxlength="5000" placeholder="Brief synopsis or goals...">${escapeHtml(project?.description || "")}</textarea>
        </div>

        ${coverUploaderHtml(project?.cover_image_path)}
      </form>
    `,
    footerHtml: `
      <button type="button" class="btn btn--ghost" data-modal-close>Cancel</button>
      <button type="button" class="btn btn--primary" id="save-project-btn">${isEdit ? "Save Changes" : "Create Project"}</button>
    `,
  });

  const titleInput = modalRoot.querySelector("#project-title");
  const uniSelect = modalRoot.querySelector("#project-universe");
  const seriesSelect = modalRoot.querySelector("#project-series");
  const typeSelect = modalRoot.querySelector("#project-type");
  const statusSelect = modalRoot.querySelector("#project-status");
  const bookNumInput = modalRoot.querySelector("#project-book-num");
  const genreInput = modalRoot.querySelector("#project-genre");
  const tagsInput = modalRoot.querySelector("#project-tags");
  const startInput = modalRoot.querySelector("#project-start-date");
  const targetInput = modalRoot.querySelector("#project-target-date");
  const descInput = modalRoot.querySelector("#project-desc");
  const titleErr = modalRoot.querySelector("#project-title-error");
  const formErr = modalRoot.querySelector("#modal-cover-error");
  const saveBtn = modalRoot.querySelector("#save-project-btn");
  const coverState = bindCoverUploader(modalRoot, project?.cover_image_path);

  const populateSeriesOptions = (selectedSeriesId) => {
    const uid = uniSelect.value ? Number(uniSelect.value) : null;
    const eligible = uid ? allSeries.filter((s) => s.universe_id === uid) : allSeries;
    seriesSelect.innerHTML = [
      `<option value="">— Standalone (No series) —</option>`,
      ...eligible.map(
        (s) =>
          `<option value="${s.id}" ${String(selectedSeriesId) === String(s.id) ? "selected" : ""}>${escapeHtml(s.name)}${!uid && s.universe_name ? ` (${escapeHtml(s.universe_name)})` : ""}</option>`
      ),
    ].join("");
    bookNumInput.disabled = !seriesSelect.value;
  };

  populateSeriesOptions(initSeriesId);
  uniSelect.addEventListener("change", () => populateSeriesOptions(""));
  seriesSelect.addEventListener("change", () => {
    bookNumInput.disabled = !seriesSelect.value;
    if (seriesSelect.value) {
      const chosen = allSeries.find((s) => s.id === Number(seriesSelect.value));
      if (chosen && String(uniSelect.value) !== String(chosen.universe_id)) {
        uniSelect.value = String(chosen.universe_id);
      }
    }
  });
  titleInput.focus();

  const submit = async () => {
    titleErr.textContent = "";
    formErr.textContent = "";
    const title = titleInput.value.trim();
    if (!title) {
      titleErr.textContent = "Please enter a title.";
      titleInput.focus();
      return;
    }

    const uniVal = uniSelect.value;
    const serVal = seriesSelect.value;
    const bookNumVal = bookNumInput.value.trim();

    const payload = {
      title,
      description: descInput.value.trim(),
      project_type: typeSelect.value,
      status: statusSelect.value,
      genre: genreInput.value.trim(),
      tags: tagsInput.value.trim(),
    };

    if (startInput.value) payload.start_date = startInput.value;
    else if (isEdit) payload.clear_start_date = true;

    if (targetInput.value) payload.target_completion_date = targetInput.value;
    else if (isEdit) payload.clear_target_completion_date = true;

    if (serVal) {
      payload.series_id = Number(serVal);
      if (bookNumVal) payload.book_number = Number(bookNumVal);
    } else if (isEdit) {
      payload.detach_series = true;
    }

    if (!serVal) {
      if (uniVal) payload.universe_id = Number(uniVal);
      else if (isEdit) payload.unassign_universe = true;
      else payload.universe_id = null;
    }

    saveBtn.disabled = true;
    saveBtn.textContent = isEdit ? "Saving..." : "Creating...";
    try {
      let saved = isEdit
        ? await api.updateProject(project.id, payload)
        : await api.createProject(payload);
      if (isEdit && coverState.removeExisting && !coverState.selectedFile) {
        saved = await api.removeProjectCover(saved.id);
      }
      if (coverState.selectedFile) {
        saved = await api.uploadProjectCover(saved.id, coverState.selectedFile);
      }
      closeModal();
      showToast(isEdit ? `Updated "${saved.title}".` : `Created "${saved.title}".`, "success");
      onSaved?.(saved);
    } catch (err) {
      formErr.textContent = err.message;
      saveBtn.disabled = false;
      saveBtn.textContent = isEdit ? "Save Changes" : "Create Project";
    }
  };

  saveBtn.addEventListener("click", submit);
  modalRoot.querySelector("#project-form").addEventListener("submit", (e) => {
    e.preventDefault();
    submit();
  });
}

/* ==================== PART MODAL ==================== */

export function openPartModal({ projectId, part = null, onSaved = null } = {}) {
  const isEdit = Boolean(part);
  const modalRoot = openModal({
    title: isEdit ? `Edit Part ${part.part_number}` : "Create New Part",
    bodyHtml: `
      <form id="part-form" class="form-grid" novalidate>
        <div class="field">
          <label class="field__label" for="part-title">Part Title *</label>
          <input id="part-title" class="input" type="text" maxlength="200" placeholder="e.g., Part 1: Awakening" value="${escapeHtml(part?.title || "")}" required />
          <div class="field__error" id="part-title-error"></div>
        </div>
        <div class="form-row">
          <div class="field">
            <label class="field__label" for="part-number">Part Number (optional)</label>
            <input id="part-number" class="input" type="number" min="1" placeholder="Auto" value="${part?.part_number ?? ""}" />
          </div>
          <div class="field">
            <label class="field__label" for="part-status">Status</label>
            <select id="part-status" class="select">
              ${PART_STATUSES.map((st) => `<option value="${st}" ${(part?.status || "Planning") === st ? "selected" : ""}>${st}</option>`).join("")}
            </select>
          </div>
        </div>
        <div class="field">
          <label class="field__label" for="part-desc">Description</label>
          <textarea id="part-desc" class="textarea" maxlength="5000" placeholder="Outline what this part covers (no chapters/scenes yet)...">${escapeHtml(part?.description || "")}</textarea>
        </div>
        <div class="field__error" id="part-form-error"></div>
      </form>
    `,
    footerHtml: `
      <button type="button" class="btn btn--ghost" data-modal-close>Cancel</button>
      <button type="button" class="btn btn--primary" id="save-part-btn">${isEdit ? "Save Changes" : "Add Part"}</button>
    `,
  });

  const titleInput = modalRoot.querySelector("#part-title");
  const numInput = modalRoot.querySelector("#part-number");
  const statusSelect = modalRoot.querySelector("#part-status");
  const descInput = modalRoot.querySelector("#part-desc");
  const titleErr = modalRoot.querySelector("#part-title-error");
  const formErr = modalRoot.querySelector("#part-form-error");
  const saveBtn = modalRoot.querySelector("#save-part-btn");
  titleInput.focus();

  const submit = async () => {
    titleErr.textContent = "";
    formErr.textContent = "";
    const title = titleInput.value.trim();
    if (!title) {
      titleErr.textContent = "Please enter a title for this part.";
      titleInput.focus();
      return;
    }
    const numRaw = numInput.value.trim();
    const payload = {
      title,
      description: descInput.value.trim(),
      status: statusSelect.value,
      part_number: numRaw ? Number(numRaw) : null,
    };
    if (!isEdit) payload.project_id = projectId;

    saveBtn.disabled = true;
    try {
      const saved = isEdit
        ? await api.updatePart(part.id, payload)
        : await api.createPart(payload);
      closeModal();
      showToast(isEdit ? `Updated "${saved.title}".` : `Added "${saved.title}".`, "success");
      onSaved?.(saved);
    } catch (err) {
      formErr.textContent = err.message;
      saveBtn.disabled = false;
    }
  };

  saveBtn.addEventListener("click", submit);
  modalRoot.querySelector("#part-form").addEventListener("submit", (e) => {
    e.preventDefault();
    submit();
  });
}

/* ==================== ATTACH EXISTING PROJECT TO SERIES ==================== */

export async function openAttachBookModal(series, onAttached) {
  let projects = [];
  try {
    projects = await api.listProjects({ sort: "title_asc" });
  } catch (err) {
    showToast(err.message, "error");
    return;
  }
  const eligible = projects.filter((p) => p.series_id !== series.id);
  if (!eligible.length) {
    showToast("No other eligible projects exist to add to this series.", "info");
    return;
  }

  const modalRoot = openModal({
    title: `Add Existing Project to "${series.name}"`,
    bodyHtml: `
      <div class="form-grid">
        <div class="callout callout--info">
          ${icon("info")}
          <div>All existing details, parts, status, and cover images on the selected project will be preserved.</div>
        </div>
        <div class="field">
          <label class="field__label" for="attach-project-select">Choose Project</label>
          <select id="attach-project-select" class="select">
            ${eligible
              .map(
                (p) =>
                  `<option value="${p.id}">${escapeHtml(p.title)} (${escapeHtml(p.project_type)}${
                    p.series_name ? ` — currently in ${escapeHtml(p.series_name)}` : p.universe_name ? ` — ${escapeHtml(p.universe_name)}` : " — Unassigned"
                  })</option>`
              )
              .join("")}
          </select>
        </div>
        <div class="field__error" id="attach-err"></div>
      </div>
    `,
    footerHtml: `
      <button type="button" class="btn btn--ghost" data-modal-close>Cancel</button>
      <button type="button" class="btn btn--primary" id="attach-confirm-btn">Add to Series</button>
    `,
  });

  const select = modalRoot.querySelector("#attach-project-select");
  const errEl = modalRoot.querySelector("#attach-err");
  const confirmBtn = modalRoot.querySelector("#attach-confirm-btn");
  confirmBtn.addEventListener("click", async () => {
    confirmBtn.disabled = true;
    try {
      const updated = await api.attachBookToSeries(series.id, Number(select.value));
      closeModal();
      showToast(`Added "${updated.title}" to "${series.name}".`, "success");
      onAttached?.(updated);
    } catch (err) {
      errEl.textContent = err.message;
      confirmBtn.disabled = false;
    }
  });
}

/* ==================== SAFE DELETE MODALS ==================== */

export async function openSafeDeleteUniverseModal(universe, onDeleted) {
  let otherUniverses = [];
  let projects = [];
  let seriesList = [];
  try {
    const [allUni, projs, sers] = await Promise.all([
      api.listUniverses({ sort: "name_asc" }),
      api.listProjects({ universeId: universe.id }),
      api.listSeries({ universeId: universe.id }),
    ]);
    otherUniverses = allUni.filter((u) => u.id !== universe.id);
    projects = projs;
    seriesList = sers;
  } catch (err) {
    showToast(err.message, "error");
    return;
  }

  if (projects.length === 0 && seriesList.length === 0) {
    const ok = await confirmDialog({
      title: `Delete "${universe.name}"?`,
      message: `This universe is empty (0 series, 0 projects). Deleting it will permanently remove its details and cover image.`,
      confirmLabel: "Delete Universe",
      danger: true,
    });
    if (!ok) return;
    try {
      const res = await api.deleteUniverse(universe.id, { mode: "unassign", confirm: true });
      showToast(res.message, "success");
      onDeleted?.();
    } catch (err) {
      showToast(err.message, "error");
    }
    return;
  }

  const reassignDisabled = otherUniverses.length === 0;
  const modalRoot = openModal({
    title: `Safely Delete "${universe.name}"`,
    bodyHtml: `
      <div class="form-grid">
        <div class="callout callout--warning">
          ${icon("alert")}
          <div>
            <strong>${escapeHtml(universe.name)}</strong> contains <strong>${seriesList.length} series</strong> and <strong>${projects.length} project(s)</strong>.
            Choose what should happen to them so nothing is destroyed unexpectedly:
          </div>
        </div>
        <div class="option-list">
          <label class="option-card is-selected" data-mode="unassign">
            <input type="radio" name="delete-mode" value="unassign" checked />
            <div>
              <div class="option-card__title">Keep all projects as Unassigned (Recommended)</div>
              <div class="option-card__desc">Detaches and keeps all ${projects.length} project(s) and their parts safe. Removes ${seriesList.length} series container(s).</div>
            </div>
          </label>
          <label class="option-card ${reassignDisabled ? "" : ""}" data-mode="reassign" style="${reassignDisabled ? "opacity:0.5;cursor:not-allowed;" : ""}">
            <input type="radio" name="delete-mode" value="reassign" ${reassignDisabled ? "disabled" : ""} />
            <div style="flex:1;">
              <div class="option-card__title">Move all series &amp; projects to another universe</div>
              <div class="option-card__desc">${reassignDisabled ? "Create another universe first." : "Preserves every series, book, and part intact inside the destination universe."}</div>
              ${reassignDisabled ? "" : `<select id="reassign-target" class="select" style="margin-top:8px;" disabled>${otherUniverses.map((u) => `<option value="${u.id}">${escapeHtml(u.name)}</option>`).join("")}</select>`}
            </div>
          </label>
          <label class="option-card option-card--danger" data-mode="delete_projects">
            <input type="radio" name="delete-mode" value="delete_projects" />
            <div>
              <div class="option-card__title">Permanently delete universe, series, projects &amp; parts</div>
              <div class="option-card__desc">Removes everything inside ${escapeHtml(universe.name)}. Restore a backup from Settings to undo.</div>
            </div>
          </label>
        </div>
        <div class="field__error" id="delete-uni-error"></div>
      </div>
    `,
    footerHtml: `
      <button type="button" class="btn btn--ghost" data-modal-close>Cancel</button>
      <button type="button" class="btn btn--danger-solid" id="confirm-delete-uni-btn">Delete Universe Safely</button>
    `,
  });

  const targetSelect = modalRoot.querySelector("#reassign-target");
  const confirmBtn = modalRoot.querySelector("#confirm-delete-uni-btn");
  const errEl = modalRoot.querySelector("#delete-uni-error");

  modalRoot.querySelectorAll('input[name="delete-mode"]').forEach((radio) => {
    radio.addEventListener("change", () => {
      modalRoot.querySelectorAll(".option-card").forEach((c) => c.classList.toggle("is-selected", c.dataset.mode === radio.value));
      if (targetSelect) targetSelect.disabled = radio.value !== "reassign";
      confirmBtn.textContent = radio.value === "delete_projects" ? "Permanently Delete All" : "Delete Universe Safely";
    });
  });

  confirmBtn.addEventListener("click", async () => {
    const mode = modalRoot.querySelector('input[name="delete-mode"]:checked')?.value || "unassign";
    const payload = { mode, confirm: true };
    if (mode === "reassign") payload.target_universe_id = Number(targetSelect?.value);
    confirmBtn.disabled = true;
    errEl.textContent = "";
    try {
      const res = await api.deleteUniverse(universe.id, payload);
      closeModal();
      showToast(res.message, "success");
      onDeleted?.();
    } catch (err) {
      errEl.textContent = err.message;
      confirmBtn.disabled = false;
    }
  });
}

export async function openSafeDeleteSeriesModal(series, onDeleted) {
  let otherSeries = [];
  let books = [];
  try {
    const [allSeries, serBooks] = await Promise.all([
      api.listSeries({ sort: "name_asc" }),
      api.listProjects({ seriesId: series.id, sort: "book_order" }),
    ]);
    otherSeries = allSeries.filter((s) => s.id !== series.id);
    books = serBooks;
  } catch (err) {
    showToast(err.message, "error");
    return;
  }

  if (books.length === 0) {
    const ok = await confirmDialog({
      title: `Delete Series "${series.name}"?`,
      message: `This series has <strong>0 books</strong>. Deleting it will permanently remove the series container.`,
      confirmLabel: "Delete Series",
      danger: true,
    });
    if (!ok) return;
    try {
      const res = await api.deleteSeries(series.id, { mode: "detach_books", confirm: true });
      showToast(res.message, "success");
      onDeleted?.();
    } catch (err) {
      showToast(err.message, "error");
    }
    return;
  }

  const moveDisabled = otherSeries.length === 0;
  const modalRoot = openModal({
    title: `Safely Delete Series "${series.name}"`,
    bodyHtml: `
      <div class="form-grid">
        <div class="callout callout--warning">
          ${icon("alert")}
          <div>
            <strong>${escapeHtml(series.name)}</strong> contains <strong>${books.length} book(s)</strong>. Choose how to handle them:
          </div>
        </div>
        <div class="option-list">
          <label class="option-card is-selected" data-mode="detach_books">
            <input type="radio" name="delete-series-mode" value="detach_books" checked />
            <div>
              <div class="option-card__title">Keep books as standalone projects (Recommended)</div>
              <div class="option-card__desc">Deletes only the series. All ${books.length} book(s) and their parts stay safe in ${escapeHtml(series.universe_name || "the universe")}.</div>
            </div>
          </label>
          <label class="option-card" data-mode="move_books" style="${moveDisabled ? "opacity:0.5;cursor:not-allowed;" : ""}">
            <input type="radio" name="delete-series-mode" value="move_books" ${moveDisabled ? "disabled" : ""} />
            <div style="flex:1;">
              <div class="option-card__title">Move books to another series</div>
              <div class="option-card__desc">${moveDisabled ? "Create another series first." : "Appends all books into the chosen series safely."}</div>
              ${moveDisabled ? "" : `<select id="move-series-target" class="select" style="margin-top:8px;" disabled>${otherSeries.map((s) => `<option value="${s.id}">${escapeHtml(s.name)} (${escapeHtml(s.universe_name || "")})</option>`).join("")}</select>`}
            </div>
          </label>
          <label class="option-card option-card--danger" data-mode="delete_books">
            <input type="radio" name="delete-series-mode" value="delete_books" />
            <div>
              <div class="option-card__title">Permanently delete series AND all ${books.length} book(s)</div>
              <div class="option-card__desc">Also removes parts inside those books.</div>
            </div>
          </label>
        </div>
        <div class="field__error" id="delete-series-err"></div>
      </div>
    `,
    footerHtml: `
      <button type="button" class="btn btn--ghost" data-modal-close>Cancel</button>
      <button type="button" class="btn btn--danger-solid" id="confirm-delete-series-btn">Delete Series Safely</button>
    `,
  });

  const targetSelect = modalRoot.querySelector("#move-series-target");
  const confirmBtn = modalRoot.querySelector("#confirm-delete-series-btn");
  const errEl = modalRoot.querySelector("#delete-series-err");

  modalRoot.querySelectorAll('input[name="delete-series-mode"]').forEach((radio) => {
    radio.addEventListener("change", () => {
      modalRoot.querySelectorAll(".option-card").forEach((c) => c.classList.toggle("is-selected", c.dataset.mode === radio.value));
      if (targetSelect) targetSelect.disabled = radio.value !== "move_books";
      confirmBtn.textContent = radio.value === "delete_books" ? `Delete Series & ${books.length} Book(s)` : "Delete Series Safely";
    });
  });

  confirmBtn.addEventListener("click", async () => {
    const mode = modalRoot.querySelector('input[name="delete-series-mode"]:checked')?.value || "detach_books";
    const payload = { mode, confirm: true };
    if (mode === "move_books") payload.target_series_id = Number(targetSelect?.value);
    confirmBtn.disabled = true;
    errEl.textContent = "";
    try {
      const res = await api.deleteSeries(series.id, payload);
      closeModal();
      showToast(res.message, "success");
      onDeleted?.();
    } catch (err) {
      errEl.textContent = err.message;
      confirmBtn.disabled = false;
    }
  });
}

export async function confirmDeleteProject(project, onDeleted) {
  const partsNote = project.part_count
    ? ` and its <strong>${project.part_count} part(s)</strong>`
    : "";
  const ok = await confirmDialog({
    title: `Delete "${project.title}"?`,
    message: `Are you sure you want to permanently delete <strong>${escapeHtml(project.title)}</strong>${partsNote}?`,
    confirmLabel: "Delete Project",
    danger: true,
  });
  if (!ok) return;
  try {
    const res = await api.deleteProject(project.id);
    showToast(res.message, "success");
    onDeleted?.();
  } catch (err) {
    showToast(err.message, "error");
  }
}

export async function confirmDeletePart(part, onDeleted) {
  const ok = await confirmDialog({
    title: `Delete "${part.title}"?`,
    message: `Delete <strong>Part ${part.part_number}: ${escapeHtml(part.title)}</strong>? Remaining parts will be renumbered automatically.`,
    confirmLabel: "Delete Part",
    danger: true,
  });
  if (!ok) return;
  try {
    const res = await api.deletePart(part.id);
    showToast(res.message, "success");
    onDeleted?.();
  } catch (err) {
    showToast(err.message, "error");
  }
}
