/**
 * Settings view: Application info, theme switcher, database location,
 * safe SQLite backup & restore, JSON export & import, and local shutdown.
 */

import { api } from "../api.js";
import { applyTheme } from "../state.js";
import {
  confirmDialog,
  escapeHtml,
  formatDateTime,
  icon,
  renderErrorState,
  renderLoading,
  showToast,
} from "../ui.js";

const THEMES = [
  {
    id: "cosmic",
    name: "Cosmic (Default)",
    desc: "Deep navy void with violet glows",
    swatchClass: "theme-option__swatch--cosmic",
  },
  {
    id: "nebula",
    name: "Deep Nebula",
    desc: "Rich indigo twilight and magenta accents",
    swatchClass: "theme-option__swatch--nebula",
  },
  {
    id: "eclipse",
    name: "Eclipse Slate",
    desc: "Minimal dark obsidian with subtle violet",
    swatchClass: "theme-option__swatch--eclipse",
  },
];

export async function renderSettingsView(container) {
  renderLoading(container, "Loading application settings...");

  let settingsData;
  let backups = [];
  try {
    [settingsData, backups] = await Promise.all([
      api.getSettings(),
      api.listBackups(),
    ]);
  } catch (err) {
    renderErrorState(container, err.message, () => renderSettingsView(container));
    return;
  }

  const { settings, info } = settingsData;
  applyTheme(settings.theme);

  const backupsHtml = backups.length
    ? `<div class="backup-list">
        ${backups
          .map(
            (b) => `
          <div class="backup-item">
            <div class="backup-item__main">
              <div class="backup-item__name" title="${escapeHtml(b.path)}">${escapeHtml(b.filename)}</div>
              <div class="backup-item__meta">${escapeHtml(b.size_formatted)} &middot; ${formatDateTime(b.created_at)}</div>
            </div>
            <div class="backup-item__actions">
              <a class="btn btn--ghost btn--sm" href="/api/backups/${encodeURIComponent(b.filename)}/download" download>
                ${icon("download")} <span>Save</span>
              </a>
              <button type="button" class="btn btn--secondary btn--sm" data-restore-backup="${escapeHtml(b.filename)}">
                ${icon("refresh")} <span>Restore</span>
              </button>
            </div>
          </div>
        `
          )
          .join("")}
      </div>`
    : `<div class="empty-state" style="padding:24px 18px;">
        <div class="empty-state__title" style="font-size:0.95rem;">No backups saved yet</div>
        <p class="empty-state__desc">Click "Create Backup" above to save a safe copy of your SQLite database.</p>
      </div>`;

  container.innerHTML = `
    <div class="settings-grid view-enter">
      <!-- Theme Selection -->
      <section class="panel settings-span-2">
        <div class="panel__header">
          <div>
            <h3 class="panel__title">Appearance &amp; Theme</h3>
            <p class="panel__subtitle">Choose your preferred cosmic visual palette. Saved automatically to SQLite.</p>
          </div>
        </div>
        <div class="panel__body">
          <div class="theme-grid">
            ${THEMES.map(
              (t) => `
              <button type="button" class="theme-option ${settings.theme === t.id ? "is-active" : ""}" data-select-theme="${t.id}">
                <div class="theme-option__swatch ${t.swatchClass}"></div>
                <div>
                  <div class="theme-option__name">${escapeHtml(t.name)}</div>
                  <div class="theme-option__desc">${escapeHtml(t.desc)}</div>
                </div>
              </button>
            `
            ).join("")}
          </div>
        </div>
      </section>

      <!-- Application & Database Information -->
      <section class="panel">
        <div class="panel__header">
          <div>
            <h3 class="panel__title">Application Information</h3>
            <p class="panel__subtitle">Local-first runtime details</p>
          </div>
          <span class="badge badge--novel">${escapeHtml(info.edition)}</span>
        </div>
        <div class="panel__body">
          <div class="kv-list">
            <div class="kv-row">
              <span class="kv-row__key">Application</span>
              <span class="kv-row__val">${escapeHtml(info.app_name)} v${escapeHtml(info.version)}</span>
            </div>
            <div class="kv-row">
              <span class="kv-row__key">Local Address</span>
              <span class="kv-row__val mono">http://${escapeHtml(info.server_host)}:${info.server_port}</span>
            </div>
            <div class="kv-row">
              <span class="kv-row__key">Database Contents</span>
              <span class="kv-row__val">${info.universe_count} univ, ${info.project_count} proj, ${info.character_count ?? 0} char, ${info.location_count ?? 0} loc, ${info.lore_count ?? 0} lore, ${info.relationship_count ?? 0} rel, ${info.bloodline_count ?? 0} bl, ${info.event_count ?? 0} ev</span>
            </div>
            <div class="kv-row">
              <span class="kv-row__key">Total Storage Used</span>
              <span class="kv-row__val">${escapeHtml(info.total_storage_formatted)}</span>
            </div>
            <div class="kv-row">
              <span class="kv-row__key">Database File</span>
              <span class="kv-row__val mono" style="font-size:0.77rem;">${escapeHtml(info.database_path)}</span>
            </div>
            <div class="kv-row">
              <span class="kv-row__key">Default Backups Folder</span>
              <span class="kv-row__val mono" style="font-size:0.77rem;">${escapeHtml(info.backups_dir)}</span>
            </div>
          </div>
          <div class="action-row" style="margin-top:16px;">
            <button type="button" class="btn btn--danger btn--sm" id="shutdown-btn">
              ${icon("power")} <span>Shut Down Storyverse</span>
            </button>
          </div>
        </div>
      </section>

      <!-- JSON Export & Import -->
      <section class="panel">
        <div class="panel__header">
          <div>
            <h3 class="panel__title">JSON Export &amp; Import</h3>
            <p class="panel__subtitle">Portable, human-readable export of universes and projects</p>
          </div>
        </div>
        <div class="panel__body">
          <div class="form-grid">
            <div class="callout callout--info">
              ${icon("info")}
              <div>
                Exports use <strong>V0.5 format</strong> (including full Lore Database, Canon Management, rules, versions, and references). Older <strong>V0.1–V0.4 JSON exports</strong> remain fully compatible.
              </div>
            </div>

            <div>
              <a href="/api/data/export" class="btn btn--secondary" download>
                ${icon("download")} <span>Export Data as JSON</span>
              </a>
            </div>

            <div style="border-top:1px solid var(--border-subtle); padding-top:14px;">
              <div class="field" style="margin-bottom:10px;">
                <label class="field__label" for="import-strategy">If duplicate names are found:</label>
                <select id="import-strategy" class="select">
                  <option value="skip">Skip duplicates (keep existing items unchanged)</option>
                  <option value="rename">Import duplicates with "(Imported)" suffix</option>
                </select>
              </div>
              <label style="display:flex; align-items:center; gap:8px; font-size:0.84rem; color:var(--text-secondary); margin-bottom:12px; cursor:pointer;">
                <input type="checkbox" id="import-theme-checkbox" style="accent-color:var(--accent-primary-bright);" />
                <span>Also apply theme preference from the JSON file</span>
              </label>
              <div class="action-row">
                <label class="btn btn--primary btn--sm" for="import-json-input">
                  ${icon("upload")} <span>Import JSON File</span>
                </label>
                <input id="import-json-input" type="file" accept=".json,application/json" hidden />
              </div>
              <div id="import-result" style="margin-top:12px;"></div>
            </div>
          </div>
        </div>
      </section>

      <!-- Safe SQLite Backup & Restore -->
      <section class="panel settings-span-2">
        <div class="panel__header">
          <div>
            <h3 class="panel__title">Database Backup &amp; Restore</h3>
            <p class="panel__subtitle">Uses SQLite's online backup API. Restoring always validates the file and saves a safety backup first.</p>
          </div>
        </div>
        <div class="panel__body">
          <div class="form-grid">
            <div class="form-row" style="align-items:end;">
              <div class="field">
                <label class="field__label" for="backup-custom-dir">Optional Backup Folder (leave blank for default backups folder)</label>
                <input
                  id="backup-custom-dir"
                  class="input mono"
                  type="text"
                  placeholder="e.g., D:\\MyBackups\\Storyverse"
                />
              </div>
              <div class="action-row">
                <button type="button" class="btn btn--primary" id="create-backup-btn">
                  ${icon("database")} <span>Create Backup</span>
                </button>
                <label class="btn btn--secondary" for="restore-upload-input">
                  ${icon("upload")} <span>Restore from .db File</span>
                </label>
                <input id="restore-upload-input" type="file" accept=".db" hidden />
              </div>
            </div>

            <div>
              <h4 class="panel__title" style="font-size:0.94rem; margin-bottom:10px;">Saved Backups (${backups.length})</h4>
              ${backupsHtml}
            </div>
          </div>
        </div>
      </section>
    </div>
  `;

  // Theme selection
  container.querySelectorAll("[data-select-theme]").forEach((btn) => {
    btn.addEventListener("click", async () => {
      const chosen = btn.dataset.selectTheme;
      try {
        await api.updateSettings({ theme: chosen });
        applyTheme(chosen);
        container.querySelectorAll("[data-select-theme]").forEach((b) => {
          b.classList.toggle("is-active", b.dataset.selectTheme === chosen);
        });
        showToast(`Theme updated to ${chosen}.`, "success");
      } catch (err) {
        showToast(err.message, "error");
      }
    });
  });

  // Create Backup
  const backupBtn = container.querySelector("#create-backup-btn");
  backupBtn.addEventListener("click", async () => {
    const customDir = container.querySelector("#backup-custom-dir").value.trim() || null;
    backupBtn.disabled = true;
    try {
      const res = await api.createBackup(customDir);
      showToast(res.message, "success", 5500);
      await renderSettingsView(container);
    } catch (err) {
      showToast(err.message, "error", 6000);
      backupBtn.disabled = false;
    }
  });

  // Restore from saved backup list
  container.querySelectorAll("[data-restore-backup]").forEach((btn) => {
    btn.addEventListener("click", async () => {
      const filename = btn.dataset.restoreBackup;
      const ok = await confirmDialog({
        title: "Restore Database Backup?",
        message: `Restore Storyverse from <strong>${escapeHtml(filename)}</strong>?<br/><br/>Before replacing your active database, Storyverse will validate the backup file and automatically create a safety backup of your current database.`,
        confirmLabel: "Validate & Restore",
        danger: true,
      });
      if (!ok) return;

      btn.disabled = true;
      try {
        const res = await api.restoreBackup(filename, true);
        showToast(res.message, "success", 6500);
        await renderSettingsView(container);
      } catch (err) {
        showToast(err.message, "error", 6000);
        btn.disabled = false;
      }
    });
  });

  // Restore from uploaded .db file
  const restoreUploadInput = container.querySelector("#restore-upload-input");
  restoreUploadInput.addEventListener("change", async () => {
    const file = restoreUploadInput.files?.[0];
    restoreUploadInput.value = "";
    if (!file) return;

    const ok = await confirmDialog({
      title: "Restore From Uploaded Backup?",
      message: `Validate and restore from <strong>${escapeHtml(file.name)}</strong>?<br/><br/>Your current database will be backed up automatically before restoration.`,
      confirmLabel: "Validate & Restore",
      danger: true,
    });
    if (!ok) return;

    try {
      const res = await api.restoreUploadedBackup(file, true);
      showToast(res.message, "success", 6500);
      await renderSettingsView(container);
    } catch (err) {
      showToast(err.message, "error", 6000);
    }
  });

  // JSON Import
  const importInput = container.querySelector("#import-json-input");
  const importResultEl = container.querySelector("#import-result");
  importInput.addEventListener("change", async () => {
    const file = importInput.files?.[0];
    importInput.value = "";
    if (!file) return;

    let parsed;
    try {
      const text = await file.text();
      parsed = JSON.parse(text);
    } catch {
      showToast("The selected file is not valid JSON.", "error");
      return;
    }

    const strategy = container.querySelector("#import-strategy").value;
    const importTheme = container.querySelector("#import-theme-checkbox").checked;

    try {
      const summary = await api.importData(parsed, strategy, importTheme);
      showToast(summary.message, "success", 6000);
      if (importTheme) {
        await renderSettingsView(container);
        return;
      }
      const warningHtml = summary.warnings?.length
        ? `<ul style="margin:8px 0 0 18px;padding:0;">${summary.warnings.map((w) => `<li>${escapeHtml(w)}</li>`).join("")}</ul>`
        : "";
      importResultEl.innerHTML = `
        <div class="callout ${summary.warnings?.length ? "callout--warning" : "callout--info"}">
          ${icon(summary.warnings?.length ? "alert" : "check")}
          <div>${escapeHtml(summary.message)}${warningHtml}</div>
        </div>
      `;
    } catch (err) {
      importResultEl.innerHTML = `
        <div class="callout callout--danger">
          ${icon("alert")}
          <div>${escapeHtml(err.message)}</div>
        </div>
      `;
      showToast(err.message, "error", 5500);
    }
  });

  // Graceful local shutdown
  container.querySelector("#shutdown-btn").addEventListener("click", async () => {
    const ok = await confirmDialog({
      title: "Shut Down Storyverse?",
      message: "This will safely stop the local Storyverse server. All your data is already saved in SQLite.",
      confirmLabel: "Shut Down",
      danger: true,
    });
    if (!ok) return;
    try {
      await api.shutdownServer();
      container.innerHTML = `
        <div class="panel coming-soon view-enter">
          <div class="coming-soon__icon">${icon("power")}</div>
          <h2 class="coming-soon__title">Storyverse Has Stopped</h2>
          <p class="coming-soon__desc">
            The local server shut down safely and all your data is saved. You can close this Chrome tab now. Double-click <code class="mono">run.bat</code> whenever you are ready to return.
          </p>
        </div>
      `;
    } catch (err) {
      showToast(err.message, "error");
    }
  });
}
