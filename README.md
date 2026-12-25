# Storyverse — V0.8: Story & Chapter Manager

**Storyverse** is a local-first, offline-ready cosmic worldbuilding and novel-management platform running privately on your Windows computer in Google Chrome.

No internet connection, paid APIs, subscriptions, or cloud hosting are required after installation.

---

## What Works in V0.8

- **Universes, Series, Books & Parts (V0.1 + V0.2)** — Flexible story hierarchy, collapsible tree, drag-and-drop + ↑/↓ reordering, breadcrumbs, and cross-hierarchy search.
- **Character Studio (V0.3)** — Reusable 9-tab character dossiers, Original vs Current state tracking, portrait uploads, reference-only dialogue samples, and multi-book links.
- **World Builder (V0.4)** — Flexible cosmologies (34 preset + custom location types), cycle-safe hierarchy tree, Planet Details with custom units, Civilizations, Species, explicit character-world links, and Visual Maps with click-to-place markers.
- **Lore Database & Canon Management (V0.5)** — 7 core structured categories + custom categories, strict canon management, source references, version history, SQLite FTS5 search, and cross-module integration.
- **Relationships & Bloodlines (V0.6)** — 35 preset + custom relationship types, reverse labels without duplicate rows, interactive SVG graph, multi-generation Family Tree Builder, bloodlines & nested branches, extinction/resurrection/transcendence events, and explicit inherited trait expressions.
- **Timeline & Temporal Canon (V0.7)** — Multiple custom time systems/calendars, bidirectional conversion calculator, parallel/branched timelines with compare, multi-clock events, experienced vs chronological age, explicit knowledge boundaries, and deterministic warnings.
- **Story & Chapter Manager (New in V0.8)** —
  - **Flexible Structure & Custom Labels:** Supports `Universe → Series → Books → Parts → Chapters → Scenes` plus standalone/partless books and custom labels (e.g. *Volume / Arc / Episode / Sequence*).
  - **Separate Writing Areas:** Keeps *Synopsis*, *Structured Treatment* (12 dedicated fields + custom templates), *Full Prose Draft*, *Author Notes*, *Continuity Notes*, and *Revision Notes* strictly separate.
  - **Rich-Text Chapter & Scene Editor:** Working formatting toolbar (H2/H3/P, Bold, Italic, Underline, UL/OL, Blockquote, Undo/Redo), Find-in-chapter, Distraction-Free Focus Mode, live word/char counts, and optimistic-concurrency autosave (`409 Conflict` stops stale overwrites and preserves user text).
  - **Scene Manager:** Create, reorder, duplicate, split, combine, delete, assign POV, location, event, chronology type, and multiple character participants with roles.
  - **Independent Orderings:** Stores publication order (`chapter_number`), `reading_order_num`, and fictional chronology (`chronology_label`, `timeline_id`, flashback/non-linear flags) independently.
  - **Revisions & Alternate Drafts:** Immutable chapter/scene revision snapshots, line-level diff compare, and safe restore (auto-archives current draft first).
  - **Deterministic Chapter Continuity Preview:** Surfaces characters' recorded knowledge boundaries, deceased characters present, deprecated/non-canon lore, disputed events, and non-linear scenes missing timestamps.
  - **Progress Dashboard & Import/Export:** Real book/series stats, TXT/Markdown import with preview + duplicate check, and Markdown export for chapters & full books.
- **Dashboard (Live Data)** — Real counts across every module including chapters, scenes, and total word count.
- **V0.1–V0.8 Backup/Restore & JSON Transfer** — Exports `schema_version: 8`; imports V0.1–V0.8 JSON files; restores older SQLite backups with automatic non-destructive migrations.

---

## How to Run & Stop

- **Start:** Double-click **`run.bat`** (starts `http://127.0.0.1:8765` and opens Chrome).
- **Stop:** Click **Shut Down Storyverse** in **Settings**, or double-click **`stop.bat`**.
- **Run Automated Tests:** `.\.venv\Scripts\pytest.exe -v` (isolated temporary DB; never touches your real data).

---

## Known Limitations (V0.8)

- Deep **Continuity Engine** (**V0.9**) and **Master AI** writing assistant are deferred to future versions.
- UI exposes full Chapter Prose Editor, Scene drafting/splitting/duplicating/reordering, Treatments, Continuity Preview, Revisions, and TXT/MD Import/Export; scene-level drag-and-drop and visual side-by-side revision diff UI remain future UX polish (backend `/api/revisions/compare` and `/api/scenes/{id}/combine` are live and tested).
- JSON export/import transfers structured metadata only; local images remain in `data/uploads/`. Use SQLite backups + copy `data/uploads/` for full binary snapshots.
- Single-user local-only application bound strictly to `127.0.0.1`.
