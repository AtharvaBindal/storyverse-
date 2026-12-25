# Storyverse — V0.9: Search & Continuity Engine

**Storyverse** is a local-first, offline-ready cosmic worldbuilding and novel-management platform running privately on your Windows computer in Google Chrome.

No internet connection, paid APIs, subscriptions, or cloud hosting are required after installation.

---

## What Works in V0.9 (All 10 Sidebar Modules Live!)

- **Universes, Series, Books & Parts (V0.1 + V0.2)** — Flexible story hierarchy, collapsible tree, drag-and-drop + ↑/↓ reordering, breadcrumbs, and cross-hierarchy search.
- **Character Studio (V0.3)** — Reusable 9-tab character dossiers, Original vs Current state tracking, portrait uploads, reference-only dialogue samples, and multi-book links.
- **World Builder (V0.4)** — Flexible cosmologies (34 preset + custom location types), cycle-safe hierarchy tree, Planet Details with custom units, Civilizations, Species, explicit character-world links, and Visual Maps with click-to-place markers.
- **Lore Database & Canon Management (V0.5)** — 7 core structured categories + custom categories, strict canon management, source references, version history, SQLite FTS5 search, and cross-module integration.
- **Relationships & Bloodlines (V0.6)** — 35 preset + custom relationship types, reverse labels without duplicate rows, interactive SVG graph, multi-generation Family Tree Builder, bloodlines & nested branches, extinction/resurrection/transcendence events, and explicit inherited trait expressions.
- **Timeline & Temporal Canon (V0.7)** — Multiple custom time systems/calendars, bidirectional conversion calculator, parallel/branched timelines with compare, multi-clock events, experienced vs chronological age, explicit knowledge boundaries, and deterministic warnings.
- **Story & Chapter Manager (V0.8)** — Flexible structure with custom labels, separate Synopsis/Treatment/Prose/Notes, rich-text editor with `409`-safe autosave & Focus Mode, Scene Manager (split/combine/dup/reorder), independent publication/reading/chronology order, revisions, and TXT/MD import/export.
- **Search & Continuity Engine (New in V0.9)** —
  - **Unified SQLite FTS5 Global Search:** Exact phrase, prefix, and multi-keyword search across all V0.1–V0.9 entities (including full chapter prose and scene drafts) with matching-term highlighting, filters, and click-through links.
  - **Focused Knowledge Graph:** Hop-limited SVG entity graph connecting characters, bloodlines, events, lore, locations, and chapters — plus isolated entity detection.
  - **6-Category Deterministic Continuity Rule Engine:** Scans *Character, Knowledge, Timeline, World, Lore,* and *Story* rules, assigns Severity & Confidence, and stores **traceable Evidence** pointing directly to source records.
  - **Issue Management & Audit Trail:** Supports *New, Under Review, Confirmed, Intentional, Resolved, Dismissed,* and *Needs More Information*. Re-scans preserve Intentional/Dismissed statuses and explanations via deterministic fingerprints.
  - **Character Continuity Reports, Canon Audit, Plot Thread Tracker, Change Impact Analysis, Duplicate/Orphan Detection** (never auto-merges!), and **Master-AI-ready structured context endpoints** (`/api/ai-context/*`).
- **Dashboard (Live Data)** — Real counts across every module including open continuity issues and plot threads.
- **V0.1–V0.9 Backup/Restore & JSON Transfer** — Exports `schema_version: 9`; imports V0.1–V0.9 JSON files; restores older SQLite backups with automatic non-destructive migrations.

---

## How to Run & Stop

- **Start:** Double-click **`run.bat`** (starts `http://127.0.0.1:8765` and opens Chrome).
- **Stop:** Click **Shut Down Storyverse** in **Settings**, or double-click **`stop.bat`**.
- **Run Automated Tests:** `.\.venv\Scripts\pytest.exe -v` (isolated temporary DB; never touches your real data).

---

## Known Limitations (V0.9)

- **Master AI Writing Assistant** is intentionally deferred (only clean, source-attributed retrieval endpoints `/api/ai-context/*` are built in V0.9).
- All continuity rules in V0.9 are deterministic database checks — they flag potential issues with evidence rather than guessing intent with an LLM.
- Plot thread entity linking and Cytoscape-style pan/zoom graph physics are future polish (V0.9 ships an offline circular SVG focused graph with click-through navigation).
- JSON export/import transfers structured metadata only; local images remain in `data/uploads/`. Use SQLite backups + copy `data/uploads/` for full binary snapshots.
- Single-user local-only application bound strictly to `127.0.0.1`.
