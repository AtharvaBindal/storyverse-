# Storyverse — V0.7: Timeline & Temporal Canon

**Storyverse** is a local-first, offline-ready cosmic worldbuilding and novel-management platform running privately on your Windows computer in Google Chrome.

No internet connection, paid APIs, subscriptions, or cloud hosting are required after installation.

---

## What Works in V0.7

- **Universes, Series, Books & Parts (V0.1 + V0.2)** — Flexible story hierarchy, collapsible tree, drag-and-drop + ↑/↓ reordering, breadcrumbs, and cross-hierarchy search.
- **Character Studio (V0.3)** — Reusable 9-tab character dossiers, Original vs Current state tracking, portrait uploads, reference-only dialogue samples, and multi-book links.
- **World Builder (V0.4)** — Flexible cosmologies (34 preset + custom location types), cycle-safe hierarchy tree, Planet Details with custom units, Civilizations, Species, explicit character-world links, and Visual Maps with click-to-place markers.
- **Lore Database & Canon Management (V0.5)** — 7 core structured categories + custom categories, strict canon management, source references, version history, SQLite FTS5 search, and cross-module integration.
- **Relationships & Bloodlines (V0.6)** — 35 preset + custom relationship types, reverse labels without duplicate rows, interactive SVG graph, multi-generation Family Tree Builder, bloodlines & nested branches, extinction/resurrection/transcendence events, and explicit inherited trait expressions.
- **Timeline & Temporal Canon (New in V0.7)** —
  - **Multiple Time Systems & Calendars:** Create custom calendars for universes, dimensions, planets, civilizations, or locations — zero Earth-time hardcoding, full support for incomplete calendars, custom months, and custom units.
  - **Bidirectional Time Conversions & Calculator:** Constant, variable, conditional, stasis, and reversed time ratios. Always preserves **both** experienced/local and external/reference clock labels and warns on ambiguity or non-linear rules.
  - **Parallel Timelines & Branching:** Main, alternate, historical, future, simulation, branching, and time-loop timelines with side-by-side comparison (*Shared / Only in A / Only in B*).
  - **Events & Multi-Clock Timestamps:** Exact, approximate, estimated, disputed, unknown, mythological, or relative dates; multiple clocks per event preserving conflicting proposed dates side by side; cross-module participant links; and chronology sources.
  - **Character Experienced Time & Knowledge Boundaries:** Track chronological vs subjective age, stasis, and dimensional deltas. Record **explicit** knowledge records (*how learned, accuracy, completeness, belief, correction*) — an event occurring never implies a character knows it.
  - **Deterministic Continuity Warnings:** Flags circular event ordering, disputed timestamps, conflicting source dates, missing time systems, ambiguous conversions, and uncorrected false beliefs without ever rewriting canon.
- **Dashboard (Live Data)** — Real counts across every module including time systems, timelines, events, disputed events, knowledge records, and continuity warnings.
- **V0.1–V0.7 Backup/Restore & JSON Transfer** — Exports `schema_version: 7`; imports V0.1–V0.7 JSON files; restores older SQLite backups with automatic non-destructive migrations.

---

## How to Run & Stop

- **Start:** Double-click **`run.bat`** (starts `http://127.0.0.1:8765` and opens Chrome).
- **Stop:** Click **Shut Down Storyverse** in **Settings**, or double-click **`stop.bat`**.
- **Run Automated Tests:** `.\.venv\Scripts\pytest.exe -v` (isolated temporary DB; never touches your real data).

---

## Known Limitations (V0.7)

- Chapters & Scenes (V0.8), full Continuity rule engine, and AI writing models are deferred to future versions.
- Calendar Grid visualization, zoomable visual SVG temporal-relationship graph, and automatic age math from arbitrary custom calendars are kept as future enhancements; V0.7 prioritizes reliable multi-clock records, side-by-side parallel lanes, and deterministic warnings without fabricating dates.
- JSON export/import transfers structured metadata only; local images remain in `data/uploads/`. Use SQLite backups + copy `data/uploads/` for full binary snapshots.
- Single-user local-only application bound strictly to `127.0.0.1`.
