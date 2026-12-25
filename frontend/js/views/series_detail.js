/**
 * Series Detail & Book Explorer view.
 * Supports drag-and-drop AND accessible Up/Down book reordering,
 * creating new books directly inside the series, attaching existing projects,
 * removing a book from the series without deleting it, and safe deletion.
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
  confirmDeleteProject,
  openAttachBookModal,
  openProjectModal,
  openSafeDeleteSeriesModal,
  openSeriesModal,
} from "./modals.js";

export async function renderSeriesDetail(container, seriesId, onNavigate) {
  renderLoading(container, "Opening series...");

  let series;
  let books = [];
  try {
    [series, books] = await Promise.all([
      api.getSeries(seriesId, { touch: true }),
      api.listProjects({ seriesId, sort: "book_order" }),
    ]);
  } catch (err) {
    state.universesView.selectedSeriesId = null;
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
    {
      label: series.universe_name || "Universe",
      onClick: () => {
        state.universesView.selectedUniverseId = series.universe_id;
        state.universesView.selectedSeriesId = null;
        state.universesView.selectedProjectId = null;
        state.universesView.universeDetailTab = "series";
        onNavigate();
      },
    },
    { label: series.name },
  ];

  const applyBookReorder = async (newIds) => {
    try {
      await api.reorderSeriesBooks(series.id, newIds);
      showToast("Book order updated.", "success", 2400);
      await renderSeriesDetail(container, seriesId, onNavigate);
    } catch (err) {
      showToast(err.message, "error");
    }
  };

  const booksHtml = books.length
    ? `<div class="ordered-list" id="books-ordered-list">
        ${books
          .map(
            (book, idx) => `
          <div class="ordered-row" data-book-id="${book.id}">
            <div class="drag-handle" title="Drag to reorder">${icon("grip")}</div>
            <div class="order-num">Book ${book.book_number ?? idx + 1}</div>
            <div class="ordered-row__main" style="cursor:pointer;" data-open-book="${book.id}">
              <div class="ordered-row__title">
                <span>${escapeHtml(book.title)}</span>
                <span class="${projectTypeBadgeClass(book.project_type)}">${escapeHtml(book.project_type)}</span>
                <span class="${statusBadgeClass(book.status)}">${escapeHtml(book.status)}</span>
              </div>
              <div class="ordered-row__desc">${
                book.description
                  ? escapeHtml(book.description)
                  : '<span style="color:var(--text-muted)">No description added yet.</span>'
              }</div>
              <div class="ordered-row__meta">
                <span>${book.part_count} part${book.part_count === 1 ? "" : "s"}</span>
                ${book.genre ? `<span>· ${escapeHtml(book.genre)}</span>` : ""}
                <span>· Updated ${formatRelativeTime(book.updated_at)}</span>
              </div>
            </div>
            <div class="ordered-row__controls">
              <button type="button" class="icon-btn" data-move-up="${book.id}" ${idx === 0 ? "disabled" : ""} title="Move book up" aria-label="Move ${escapeHtml(book.title)} up">${icon("arrowUp")}</button>
              <button type="button" class="icon-btn" data-move-down="${book.id}" ${idx === books.length - 1 ? "disabled" : ""} title="Move book down" aria-label="Move ${escapeHtml(book.title)} down">${icon("arrowDown")}</button>
              <button type="button" class="icon-btn" data-open-book="${book.id}" title="Open book & parts" aria-label="Open ${escapeHtml(book.title)}">${icon("chevronRight")}</button>
              <button type="button" class="icon-btn" data-detach-book="${book.id}" title="Remove from series (keeps project)" aria-label="Remove ${escapeHtml(book.title)} from series">${icon("unlink")}</button>
              <button type="button" class="icon-btn" data-edit-book="${book.id}" title="Edit book" aria-label="Edit ${escapeHtml(book.title)}">${icon("edit")}</button>
              <button type="button" class="icon-btn icon-btn--danger" data-delete-book="${book.id}" title="Delete book" aria-label="Delete ${escapeHtml(book.title)}">${icon("trash")}</button>
            </div>
          </div>
        `
          )
          .join("")}
      </div>`
    : `<div class="empty-state">
        <div class="empty-state__icon">${icon("book")}</div>
        <div class="empty-state__title">No books in this series yet</div>
        <p class="empty-state__desc">Create Book 1 directly inside <strong>${escapeHtml(series.name)}</strong>, or attach an existing standalone project without losing any of its details.</p>
        <div class="empty-state__actions">
          <button type="button" class="btn btn--primary btn--sm" data-action="new-book">${icon("plus")} <span>Create Book</span></button>
          <button type="button" class="btn btn--secondary btn--sm" data-action="attach-book">${icon("link")} <span>Add Existing Project</span></button>
        </div>
      </div>`;

  container.innerHTML = `
    <div class="stack view-enter">
      ${renderBreadcrumb(crumbs)}

      <div class="section-bar">
        <button type="button" class="btn btn--ghost btn--sm" data-action="back-uni">
          ${icon("arrowLeft")} <span>Back to ${escapeHtml(series.universe_name || "Universe")}</span>
        </button>
        <div class="action-row">
          <button type="button" class="btn btn--ghost btn--sm" data-action="edit-series">${icon("edit")} <span>Edit Series</span></button>
          <button type="button" class="btn btn--danger btn--sm" data-action="delete-series">${icon("trash")} <span>Delete Series</span></button>
          <button type="button" class="btn btn--secondary btn--sm" data-action="attach-book">${icon("link")} <span>Add Existing Project</span></button>
          <button type="button" class="btn btn--primary btn--sm" data-action="new-book">${icon("plus")} <span>New Book</span></button>
        </div>
      </div>

      <section class="universe-hero">
        <div class="universe-hero__media">
          ${
            series.cover_image_path
              ? `<img src="${escapeHtml(series.cover_image_path)}" alt="${escapeHtml(series.name)} cover" />`
              : `<div class="universe-card__sigil" style="width:74px;height:74px;font-size:1.8rem;">${escapeHtml((series.name || "S")[0].toUpperCase())}</div>`
          }
        </div>
        <div class="universe-hero__info">
          <div>
            <div class="action-row" style="margin-bottom:8px;">
              <span class="badge badge--series">Series #${series.series_order}</span>
              <span class="${statusBadgeClass(series.status)}">${escapeHtml(series.status)}</span>
            </div>
            <h2 class="universe-hero__title">${escapeHtml(series.name)}</h2>
            <p class="universe-hero__desc">${series.description ? escapeHtml(series.description) : "No description added yet."}</p>
          </div>
          <div class="universe-hero__meta">
            <div class="action-row">
              <span class="badge badge--book">${series.book_count} book${series.book_count === 1 ? "" : "s"}</span>
              <span class="metric-chip">${series.part_count} total part${series.part_count === 1 ? "" : "s"}</span>
              <span style="font-size:0.8rem;color:var(--text-muted)">Created ${formatDateTime(series.created_at)}</span>
              <span style="font-size:0.8rem;color:var(--text-muted)">Updated ${formatRelativeTime(series.updated_at)}</span>
            </div>
          </div>
        </div>
      </section>

      <div class="section-bar">
        <div>
          <h3 style="font-size:1.15rem;">Book Explorer</h3>
          <p class="panel__subtitle">Drag rows or use ↑/↓ buttons to reorder books. Click a book to manage its parts.</p>
        </div>
      </div>

      ${booksHtml}
    </div>
  `;

  bindBreadcrumb(container, crumbs);

  container.querySelector('[data-action="back-uni"]').addEventListener("click", () => {
    state.universesView.selectedUniverseId = series.universe_id;
    state.universesView.selectedSeriesId = null;
    state.universesView.universeDetailTab = "series";
    onNavigate();
  });

  container.querySelector('[data-action="edit-series"]').addEventListener("click", () => {
    openSeriesModal({
      series,
      onSaved: () => renderSeriesDetail(container, seriesId, onNavigate),
    });
  });

  container.querySelector('[data-action="delete-series"]').addEventListener("click", () => {
    openSafeDeleteSeriesModal(series, () => {
      state.universesView.selectedSeriesId = null;
      state.universesView.selectedUniverseId = series.universe_id;
      onNavigate();
    });
  });

  container.querySelectorAll('[data-action="new-book"]').forEach((btn) => {
    btn.addEventListener("click", () => {
      openProjectModal({
        defaultUniverseId: series.universe_id,
        defaultSeriesId: series.id,
        defaultType: "Book",
        onSaved: () => renderSeriesDetail(container, seriesId, onNavigate),
      });
    });
  });

  container.querySelectorAll('[data-action="attach-book"]').forEach((btn) => {
    btn.addEventListener("click", () => {
      openAttachBookModal(series, () => renderSeriesDetail(container, seriesId, onNavigate));
    });
  });

  const bookById = new Map(books.map((b) => [b.id, b]));
  const ids = books.map((b) => b.id);

  container.querySelectorAll("[data-open-book]").forEach((el) => {
    el.addEventListener("click", () => {
      state.universesView.selectedProjectId = Number(el.dataset.openBook);
      onNavigate();
    });
  });

  container.querySelectorAll("[data-edit-book]").forEach((btn) => {
    btn.addEventListener("click", () => {
      const book = bookById.get(Number(btn.dataset.editBook));
      if (book) {
        openProjectModal({
          project: book,
          onSaved: () => renderSeriesDetail(container, seriesId, onNavigate),
        });
      }
    });
  });

  container.querySelectorAll("[data-detach-book]").forEach((btn) => {
    btn.addEventListener("click", async () => {
      const book = bookById.get(Number(btn.dataset.detachBook));
      if (!book) return;
      const ok = await confirmDialog({
        title: `Remove "${book.title}" from series?`,
        message: `This will turn <strong>${escapeHtml(book.title)}</strong> into a standalone project inside <strong>${escapeHtml(series.universe_name || "its universe")}</strong>. No project details or parts will be deleted.`,
        confirmLabel: "Remove from Series",
      });
      if (!ok) return;
      try {
        await api.updateProject(book.id, { detach_series: true });
        showToast(`Moved "${book.title}" out of "${series.name}".`, "success");
        await renderSeriesDetail(container, seriesId, onNavigate);
      } catch (err) {
        showToast(err.message, "error");
      }
    });
  });

  container.querySelectorAll("[data-delete-book]").forEach((btn) => {
    btn.addEventListener("click", () => {
      const book = bookById.get(Number(btn.dataset.deleteBook));
      if (book) confirmDeleteProject(book, () => renderSeriesDetail(container, seriesId, onNavigate));
    });
  });

  container.querySelectorAll("[data-move-up]").forEach((btn) => {
    btn.addEventListener("click", () => {
      const id = Number(btn.dataset.moveUp);
      const idx = ids.indexOf(id);
      if (idx > 0) {
        const next = [...ids];
        [next[idx - 1], next[idx]] = [next[idx], next[idx - 1]];
        applyBookReorder(next);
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
        applyBookReorder(next);
      }
    });
  });

  const listEl = container.querySelector("#books-ordered-list");
  if (listEl) {
    enableDragReorder(listEl, ".ordered-row", "data-book-id", applyBookReorder);
  }
}
