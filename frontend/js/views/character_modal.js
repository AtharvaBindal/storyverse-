/**
 * Character creation modal (V0.3).
 * Allows saving incomplete profiles — only Name is strictly required (Universe recommended).
 */

import { api } from "../api.js";
import { closeModal, escapeHtml, icon, openModal, showToast } from "../ui.js";

export const CHAR_CATEGORIES = ["Protagonist", "Antagonist", "Supporting", "Minor", "Historical", "Other"];
export const CHAR_STATUSES = ["Alive", "Deceased", "Missing", "Unknown", "Dormant", "Transcended", "Other"];
export const CHAR_IMPORTANCE = ["Primary", "Secondary", "Supporting", "Minor", "Background"];
export const CANON_STATUSES = ["Confirmed", "Uncertain", "Speculative", "Retconned"];
export const SKILL_CATEGORIES = ["Combat", "Intelligence", "Leadership", "Technology", "Strategy", "Survival", "Diplomacy", "Custom"];
export const DEV_TYPES = [
  "Milestone",
  "Personality Change",
  "Ability Acquired",
  "Ability Lost",
  "Physical Transformation",
  "Major Injury",
  "Revelation",
  "Belief Change",
  "Goal Change",
  "Life Event",
  "Affiliation Change",
  "Status Change",
];

export async function openCreateCharacterModal({ defaultUniverseId = null, onSaved = null } = {}) {
  let universes = [];
  try {
    universes = await api.listUniverses({ sort: "name_asc" });
  } catch (err) {
    showToast(err.message, "error");
    return;
  }

  let selectedFile = null;
  const initUni = defaultUniverseId ?? (universes[0]?.id ?? "");

  const modalRoot = openModal({
    title: "Create New Character",
    bodyHtml: `
      <form id="char-create-form" class="form-grid" novalidate>
        <div class="callout callout--info">
          ${icon("info")}
          <div>Only a name is required to start. You can fill in Appearance, Personality, Abilities, Dialogue Style, Goals, and Development History at any time.</div>
        </div>
        <div class="field">
          <label class="field__label" for="char-full-name">Full Name *</label>
          <input id="char-full-name" class="input" type="text" maxlength="200" placeholder="e.g., Kaelen Voss" required />
          <div class="field__error" id="char-name-err"></div>
        </div>
        <div class="form-row">
          <div class="field">
            <label class="field__label" for="char-universe">Universe</label>
            <select id="char-universe" class="select">
              <option value="">— Unassigned —</option>
              ${universes.map((u) => `<option value="${u.id}" ${String(initUni) === String(u.id) ? "selected" : ""}>${escapeHtml(u.name)}</option>`).join("")}
            </select>
          </div>
          <div class="field">
            <label class="field__label" for="char-species">Species (optional)</label>
            <input id="char-species" class="input" type="text" maxlength="120" placeholder="e.g., Human, Voidborn, Unknown" />
          </div>
        </div>
        <div class="form-row">
          <div class="field">
            <label class="field__label" for="char-category">Category</label>
            <input id="char-category" class="input" list="char-cat-list" value="Supporting" />
            <datalist id="char-cat-list">${CHAR_CATEGORIES.map((c) => `<option value="${c}"></option>`).join("")}</datalist>
          </div>
          <div class="field">
            <label class="field__label" for="char-status">Status</label>
            <input id="char-status" class="input" list="char-status-list" value="Alive" />
            <datalist id="char-status-list">${CHAR_STATUSES.map((s) => `<option value="${s}"></option>`).join("")}</datalist>
          </div>
        </div>
        <div class="form-row">
          <div class="field">
            <label class="field__label" for="char-importance">Importance</label>
            <select id="char-importance" class="select">
              ${CHAR_IMPORTANCE.map((lv) => `<option value="${lv}" ${lv === "Secondary" ? "selected" : ""}>${lv}</option>`).join("")}
            </select>
          </div>
          <div class="field">
            <label class="field__label" for="char-canon">Canon Certainty</label>
            <select id="char-canon" class="select">
              ${CANON_STATUSES.map((cn) => `<option value="${cn}">${cn}</option>`).join("")}
            </select>
          </div>
        </div>
        <div class="field">
          <label class="field__label" for="char-short-desc">Short Description (optional)</label>
          <textarea id="char-short-desc" class="textarea" maxlength="5000" placeholder="Brief introduction or mystery hook..."></textarea>
        </div>
        <div class="field">
          <label class="field__label">Profile Portrait (optional)</label>
          <div class="cover-uploader">
            <div class="cover-uploader__preview" id="char-img-preview">${icon("users")}</div>
            <div class="cover-uploader__meta">
              <div class="field__hint" id="char-img-name">PNG, JPG, WebP, or GIF (max 5 MB).</div>
              <div class="cover-uploader__actions">
                <label class="btn btn--secondary btn--sm" for="char-img-input">${icon("upload")} <span>Choose Image</span></label>
                <input id="char-img-input" type="file" accept=".png,.jpg,.jpeg,.webp,.gif,image/*" hidden />
              </div>
            </div>
          </div>
          <div class="field__error" id="char-form-err"></div>
        </div>
        <label style="display:flex;align-items:center;gap:8px;font-size:0.86rem;color:var(--text-secondary);cursor:pointer;">
          <input type="checkbox" id="char-mystery" style="accent-color:var(--accent-primary-bright);" />
          <span>Mark as mysterious / deliberately incomplete identity</span>
        </label>
      </form>
    `,
    footerHtml: `
      <button type="button" class="btn btn--ghost" data-modal-close>Cancel</button>
      <button type="button" class="btn btn--primary" id="save-char-btn">Create Character</button>
    `,
  });

  const nameInput = modalRoot.querySelector("#char-full-name");
  const nameErr = modalRoot.querySelector("#char-name-err");
  const formErr = modalRoot.querySelector("#char-form-err");
  const saveBtn = modalRoot.querySelector("#save-char-btn");
  const imgInput = modalRoot.querySelector("#char-img-input");

  imgInput.addEventListener("change", () => {
    const file = imgInput.files?.[0];
    if (!file) return;
    if (file.size > 5 * 1024 * 1024) {
      formErr.textContent = "Portrait image must be 5 MB or smaller.";
      imgInput.value = "";
      return;
    }
    selectedFile = file;
    const reader = new FileReader();
    reader.onload = (e) => {
      modalRoot.querySelector("#char-img-preview").innerHTML = `<img src="${e.target.result}" alt="Preview" />`;
    };
    reader.readAsDataURL(file);
    modalRoot.querySelector("#char-img-name").textContent = `Selected: ${file.name}`;
  });

  nameInput.focus();

  const submit = async () => {
    nameErr.textContent = "";
    formErr.textContent = "";
    const fullName = nameInput.value.trim();
    if (!fullName) {
      nameErr.textContent = "Please enter a character name.";
      nameInput.focus();
      return;
    }
    saveBtn.disabled = true;
    saveBtn.textContent = "Creating...";
    try {
      const uniVal = modalRoot.querySelector("#char-universe").value;
      let created = await api.createCharacter({
        full_name: fullName,
        universe_id: uniVal ? Number(uniVal) : null,
        species: modalRoot.querySelector("#char-species").value.trim(),
        category: modalRoot.querySelector("#char-category").value.trim() || "Supporting",
        status: modalRoot.querySelector("#char-status").value.trim() || "Alive",
        importance: modalRoot.querySelector("#char-importance").value,
        canon_status: modalRoot.querySelector("#char-canon").value,
        short_description: modalRoot.querySelector("#char-short-desc").value.trim(),
        is_mystery: modalRoot.querySelector("#char-mystery").checked,
      });
      if (selectedFile) {
        created = await api.uploadCharacterImage(created.id, selectedFile);
      }
      closeModal();
      showToast(`Created character "${created.full_name}".`, "success");
      onSaved?.(created);
    } catch (err) {
      formErr.textContent = err.message;
      saveBtn.disabled = false;
      saveBtn.textContent = "Create Character";
    }
  };

  saveBtn.addEventListener("click", submit);
  modalRoot.querySelector("#char-create-form").addEventListener("submit", (e) => {
    e.preventDefault();
    submit();
  });
}
