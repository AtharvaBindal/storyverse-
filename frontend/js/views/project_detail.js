/**
 * Project / Book Detail & Part Explorer view.
 * Supports creating, renaming, editing, deleting, and reordering Parts via
 * both drag-and-drop and accessible Up/Down buttons.
 * Note: Chapter and scene management are intentionally deferred to a future version.
 */

import { api } from "../api.js";
import { state } from "../state.js";
import {
  bindBreadcrumb,
  confirmDialog,
  enableDragReorder,
  escapeHtml,
  formatDateTime,
  formatRelativeTime,
  icon,
  projectTypeBadgeClass,
  renderBreadcrumb,
  renderErrorState,
  renderLoading,
  showToast,
  statusBadgeClass,
} from "../ui.js";
import {
  confirmDeletePart,
  confirmDeleteProject,
  openPartModal,
  openProjectModal,
} from "./modals.js";

export async function renderProjectDetail(container, projectId, onNavigate) {
  renderLoading(container, "Opening project...");

  let project;
  let parts = [];
  try {
    [project, parts] = await Promise.all([
      api.getProject(projectId, { touch: true }),
      api.listParts({ projectId, sort: "order_asc" }),
    ]);
  } catch (err) {
    state.universesView.selectedProjectId = null;
    renderErrorState(container, err.message, () => onNavigate());
    return;
  }

  const crumbs = [
    {
      label: "Storyverse",
      onClick: () => {
        state.universesView.selectedUniverseId = null;
        state.universesView.selectedSeriesId = null;
        state.universesView.selectedProjectId = null;
        onNavigate();
      },
    },
  ];
  if (project.universe_id) {
    crumbs.push({
      label: project.universe_name || "Universe",
      onClick: () => {
        state.universesView.selectedUniverseId = project.universe_id;
        state.universesView.selectedSeriesId = null;
        state.universesView.selectedProjectId = null;
        onNavigate();
      },
    });
  }
  if (project.series_id) {
    crumbs.push({
      label: project.series_name || "Series",
      onClick: () => {
        state.universesView.selectedSeriesId = project.series_id;
        state.universesView.selectedProjectId = null;
        onNavigate();
      },
    });
  }
  crumbs.push({ label: project.title });

  const tags = (project.tags || "")
    .split(",")
    .map((t) => t.trim())
    .filter(Boolean);

  const applyPartReorder = async (newIds) => {
    try {
      await api.reorderParts(project.id, newIds);
      showToast("Part order updated.", "success", 2200);
      await renderProjectDetail(container, projectId, onNavigate);
    } catch (err) {
      showToast(err.message, "error");
    }
  };

  const partsHtml = parts.length
    ? `<div class="ordered-list" id="parts-ordered-list">
        ${parts
          .map(
            (part, idx) => `
          <div class="ordered-row" data-part-id="${part.id}">
            <div class="drag-handle" title="Drag to reorder">${icon("grip")}</div>
            <div class="order-num">Part ${part.part_number}</div>
            <div class="ordered-row__main">
              <div class="ordered-row__title">
                <span>${escapeHtml(part.title)}</span>
                <span class="${statusBadgeClass(part.status)}">${escapeHtml(part.status)}</span>
              </div>
              <div class="ordered-row__desc">${
                part.description
                  ? escapeHtml(part.description)
                  : '<span style="color:var(--text-muted)">No description added yet.</span>'
              }</div>
              <div class="ordered-row__meta">
                <span>Created ${formatRelativeTime(part.created_at)}</span>
                <span>· Updated ${formatRelativeTime(part.updated_at)}</span>
              </div>
            </div>
            <div class="ordered-row__controls">
              <button type="button" class="icon-btn" data-move-up="${part.id}" ${idx === 0 ? "disabled" : ""} title="Move part up" aria-label="Move ${escapeHtml(part.title)} up">${icon("arrowUp")}</button>
              <button type="button" class="icon-btn" data-move-down="${part.id}" ${idx === parts.length - 1 ? "disabled" : ""} title="Move part down" aria-label="Move ${escapeHtml(part.title)} down">${icon("arrowDown")}</button>
              <button type="button" class="icon-btn" data-edit-part="${part.id}" title="Edit part" aria-label="Edit ${escapeHtml(part.title)}">${icon("edit")}</button>
              <button type="button" class="icon-btn icon-btn--danger" data-delete-part="${part.id}" title="Delete part" aria-label="Delete ${escapeHtml(part.title)}">${icon("trash")}</button>
            </div>
          </div>
        `
          )
          .join("")}
      </div>`
    : `<div class="empty-state">
        <div class="empty-state__icon">${icon("fileText")}</div>
        <div class="empty-state__title">No parts added yet</div>
        <p class="empty-state__desc">Parts are optional high-level sections inside a book or project. Chapter and scene writing will arrive in a future Storyverse version.</p>
        <div class="empty-state__actions">
          <button type="button" class="btn btn--primary btn--sm" data-action="new-part">${icon("plus")} <span>Add First Part</span></button>
        </div>
      </div>`;

  container.innerHTML = `
    <div class="stack view-enter">
      ${renderBreadcrumb(crumbs)}

      <div class="section-bar">
        <button type="button" class="btn btn--ghost btn--sm" data-action="back">
          ${icon("arrowLeft")} <span>${project.series_id ? `Back to ${escapeHtml(project.series_name)}` : project.universe_id ? `Back to ${escapeHtml(project.universe_name)}` : "Back"}</span>
        </button>
        <div class="action-row">
          ${
            project.series_id
              ? `<button type="button" class="btn btn--ghost btn--sm" data-action="detach-series">${icon("unlink")} <span>Remove from Series</span></button>`
              : ""
          }
          <button type="button" class="btn btn--ghost btn--sm" data-action="edit-project">${icon("edit")} <span>Edit Details</span></button>
          <button type="button" class="btn btn--danger btn--sm" data-action="delete-project">${icon("trash")} <span>Delete</span></button>
          <button type="button" class="btn btn--primary btn--sm" data-action="new-part">${icon("plus")} <span>Add Part</span></button>
        </div>
      </div>

      <section class="universe-hero">
        <div class="universe-hero__media">
          ${
            project.cover_image_path
              ? `<img src="${escapeHtml(project.cover_image_path)}" alt="${escapeHtml(project.title)} cover" />`
              : `<div class="universe-card__sigil" style="width:74px;height:74px;font-size:1.8rem;">${escapeHtml((project.title || "P")[0].toUpperCase())}</div>`
          }
        </div>
        <div class="universe-hero__info">
          <div>
            <div class="action-row" style="margin-bottom:8px;">
              ${project.is_series_book && project.book_number ? `<span class="badge badge--book">Book ${project.book_number}</span>` : ""}
              <span class="${projectTypeBadgeClass(project.project_type)}">${escapeHtml(project.project_type)}</span>
              <span class="${statusBadgeClass(project.status)}">${escapeHtml(project.status)}</span>
              ${project.genre ? `<span class="metric-chip">${escapeHtml(project.genre)}</span>` : ""}
            </div>
            <h2 class="universe-hero__title">${escapeHtml(project.title)}</h2>
            <p class="universe-hero__desc">${project.description ? escapeHtml(project.description) : "No description added yet."}</p>
            ${
              tags.length
                ? `<div class="tag-row" style="margin-top:12px;">${tags.map((t) => `<span class="tag-pill">#${escapeHtml(t)}</span>`).join("")}</div>`
                : ""
            }
          </div>
          <div class="universe-hero__meta">
            <div class="action-row">
              <span class="metric-chip">${parts.length} part${parts.length === 1 ? "" : "s"}</span>
              ${project.start_date ? `<span style="font-size:0.8rem;color:var(--text-muted)">Start: ${escapeHtml(project.start_date)}</span>` : ""}
              ${project.target_completion_date ? `<span style="font-size:0.8rem;color:var(--text-muted)">Target: ${escapeHtml(project.target_completion_date)}</span>` : ""}
              <span style="font-size:0.8rem;color:var(--text-muted)">Created ${formatDateTime(project.created_at)}</span>
            </div>
          </div>
        </div>
      </section>

      <div class="section-bar">
        <div>
          <h3 style="font-size:1.15rem;">Part Explorer (${parts.length})</h3>
          <p class="panel__subtitle">Drag rows or use ↑/↓ buttons to reorder parts.</p>
        </div>
      </div>

      ${partsHtml}
    </div>
  `;

  bindBreadcrumb(container, crumbs);

  container.querySelector('[data-action="back"]').addEventListener("click", () => {
    state.universesView.selectedProjectId = null;
    if (project.series_id) {
      state.universesView.selectedSeriesId = project.series_id;
    } else if (project.universe_id) {
      state.universesView.selectedUniverseId = project.universe_id;
    }
    onNavigate();
  });

  container.querySelector('[data-action="edit-project"]').addEventListener("click", () => {
    openProjectModal({
      project,
      onSaved: () => renderProjectDetail(container, projectId, onNavigate),
    });
  });

  container.querySelector('[data-action="detach-series"]')?.addEventListener("click", async () => {
    const ok = await confirmDialog({
      title: `Remove "${project.title}" from "${project.series_name}"?`,
      message: `This converts it into a standalone project inside <strong>${escapeHtml(project.universe_name || "its universe")}</strong> without deleting anything.`,
      confirmLabel: "Remove from Series",
    });
    if (!ok) return;
    try {
      await api.updateProject(project.id, { detach_series: true });
      showToast(`Converted "${project.title}" to a standalone project.`, "success");
      await renderProjectDetail(container, projectId, onNavigate);
    } catch (err) {
      showToast(err.message, "error");
    }
  });

  container.querySelector('[data-action="delete-project"]').addEventListener("click", () => {
    confirmDeleteProject(project, () => {
      state.universesView.selectedProjectId = null;
      onNavigate();
    });
  });

  container.querySelectorAll('[data-action="new-part"]').forEach((btn) => {
    btn.addEventListener("click", () => {
      openPartModal({
        projectId: project.id,
        onSaved: () => renderProjectDetail(container, projectId, onNavigate),
      });
    });
  });

  const partById = new Map(parts.map((pt) => [pt.id, pt]));
  const ids = parts.map((pt) => pt.id);

  container.querySelectorAll("[data-edit-part]").forEach((btn) => {
    btn.addEventListener("click", () => {
      const part = partById.get(Number(btn.dataset.editPart));
      if (part) {
        openPartModal({
          projectId: project.id,
          part,
          onSaved: () => renderProjectDetail(container, projectId, onNavigate),
        });
      }
    });
  });

  container.querySelectorAll("[data-delete-part]").forEach((btn) => {
    btn.addEventListener("click", () => {
      const part = partById.get(Number(btn.dataset.deletePart));
      if (part) confirmDeletePart(part, () => renderProjectDetail(container, projectId, onNavigate));
    });
  });

  container.querySelectorAll("[data-move-up]").forEach((btn) => {
    btn.addEventListener("click", () => {
      const id = Number(btn.dataset.moveUp);
      const idx = ids.indexOf(id);
      if (idx > 0) {
        const next = [...ids];
        [next[idx - 1], next[idx]] = [next[idx], next[idx - 1]];
        applyPartReorder(next);
      }
    });
  });

  container.querySelectorAll("[data-move-down]").forEach((btn) => {
    btn.addEventListener("click", () => {
      const id = Number(btn.dataset.moveDown);
      const idx = ids.indexOf(id);
      if (idx !== -1 && idx < ids.length - 1) {
        const next = [...ids];
        [next[idx], next[idx + 1]] = [next[idx + 1], next[idx]];
        applyPartReorder(next);
      }
    });
  });

  const listEl = container.querySelector("#parts-ordered-list");
  if (listEl) {
    enableDragReorder(listEl, ".ordered-row", "data-part-id", applyPartReorder);
  }
}
