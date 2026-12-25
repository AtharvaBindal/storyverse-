# Storyverse — V0.6: Relationships & Bloodlines

**Storyverse** is a local-first, offline-ready cosmic worldbuilding and novel-management platform running privately on your Windows computer in Google Chrome.

No internet connection, paid APIs, subscriptions, or cloud hosting are required after installation.

---

## What Works in V0.6

- **Universes, Series, Books & Parts (V0.1 + V0.2)** — Flexible story hierarchy, collapsible tree, drag-and-drop + ↑/↓ reordering, breadcrumbs, and cross-hierarchy search.
- **Character Studio (V0.3)** — Reusable 9-tab character dossiers, Original vs Current state tracking, portrait uploads, reference-only dialogue samples, and multi-book links.
- **World Builder (V0.4)** — Flexible cosmologies (34 preset + custom location types), cycle-safe hierarchy tree, Planet Details with custom units, Civilizations, Species, explicit character-world links, and Visual Maps with click-to-place markers.
- **Lore Database & Canon Management (V0.5)** — 7 core structured categories + custom categories, strict canon management, source references, version history, SQLite FTS5 search, and cross-module integration.
- **Relationships & Bloodlines (New in V0.6)** —
  - **Character Relationship Manager:** 35 preset types across *Family, Social, Romantic, Political* + custom types. Stores directed and mutual relationships **once** (no duplicate reciprocal rows) with automatic reverse labels (`Parent`↔`Child`, `Mentor`↔`Student`, etc.) and **relationship history** logs.
  - **Interactive Relationship Graph & Directory:** Search, filter, sort, toggle between List view and an offline SVG Constellation Graph.
  - **Family Tree Builder:** Multi-generation explorer supporting biological, adoptive, step, guardian, disputed, and multiple parent figures, inferred shared-parent siblings/half-siblings, circular-ancestry prevention, and direct add/edit links from the tree.
  - **Bloodlines & Independent Branches:** Track dynasties, royal houses, nested branches with independent survival status, members (biological/adoptive/disputed), and historical **Extinction, Resurrection, Merging, Splitting, Transformation & Transcendence** events that never erase prior history.
  - **Inherited Traits:** Define conditions, exceptions, and linked lore/power systems. Traits are **never auto-assigned** to descendants — record explicit expressions (*Expressed, Dormant, Suppressed, Altered, Awakened, Absent, Unknown*) per character.
  - **Character Studio Integration:** Live Family, Social, Romantic, Political, Bloodline, and Trait Expression summaries directly in each Character Overview tab.
- **Dashboard (Live Data)** — Real counts across every module including relationships, family links, bloodlines, branches, active/extinct/resurrected lineages, and recently updated bloodlines.
- **V0.1–V0.6 Backup/Restore & JSON Transfer** — Exports `schema_version: 6`; imports V0.1–V0.6 JSON files; restores older SQLite backups with automatic non-destructive migrations.

---

## How to Run & Stop

- **Start:** Double-click **`run.bat`** (starts `http://127.0.0.1:8765` and opens Chrome).
- **Stop:** Click **Shut Down Storyverse** in **Settings**, or double-click **`stop.bat`**.
- **Run Automated Tests:** `.\.venv\Scripts\pytest.exe -v` (isolated temporary DB; never touches your real data).

---

## Known Limitations (V0.6)

- Full Timeline Engine (V0.7), Chapters/Scenes (V0.8), Continuity checker, and AI writing models are deferred to future versions.
- JSON export/import transfers structured metadata only; local images remain in `data/uploads/`. Use SQLite backups + copy `data/uploads/` for full binary snapshots.
- Single-user local-only application bound strictly to `127.0.0.1`.
