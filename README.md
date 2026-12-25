# Storyverse — V0.5: Lore Database & Canon Management

**Storyverse** is a local-first, offline-ready cosmic worldbuilding and novel-management platform running privately on your Windows computer in Google Chrome.

No internet connection, paid APIs, subscriptions, or cloud hosting are required after installation.

---

## What Works in V0.5

- **Universes, Series, Books & Parts (V0.1 + V0.2)** — Flexible story hierarchy, collapsible tree, drag-and-drop + ↑/↓ reordering, breadcrumbs, and cross-hierarchy search.
- **Character Studio (V0.3)** — Reusable 9-tab character dossiers, Original vs Current state tracking, portrait uploads, reference-only dialogue samples, and multi-book links.
- **World Builder (V0.4)** — Flexible cosmologies (34 preset + custom location types), cycle-safe hierarchy tree, Planet Details with custom units, Civilizations, Species, explicit character-world links, and Visual Maps with click-to-place markers.
- **Lore Database & Canon Management (New in V0.5)** —
  - **7 Core Structured Categories:** *Power System, Technology, Artifact (+ ownership/location history), Weapon, Faction, Universal Law (+ Scope, Exceptions & Conflicts), Energy & Resource* — plus **Custom Categories** with configurable fields (no migrations needed).
  - **Strict Canon Management:** *Confirmed Canon, Provisional Canon, Unconfirmed (default), Rumour, Theory, Disputed, Deprecated, Non-Canon* with change reasons. Never auto-promotes rumours/theories or auto-resolves conflicting laws.
  - **Source References & Lore Relationships:** Track references (Book, Part, Character, Location, Lore, Manual) and typed directed lore links (blocks self-references and duplicates).
  - **Version History:** Every significant edit saves a snapshot; restore any older version safely (current state is archived first).
  - **SQLite FTS5 Search:** Fast full-text search across names, summaries, descriptions, tags, mechanics, and rule scopes with category, universe, and canon filters.
  - **Cross-Module Integration:** Connect lore entries directly to existing Characters, Locations, Civilizations, Species, and Books with click-through navigation.
- **Dashboard (Live Data)** — Real counts across every module including Lore categories and Confirmed/Provisional Canon.
- **V0.1–V0.5 Backup/Restore & JSON Transfer** — Exports `schema_version: 5`; imports V0.1–V0.5 JSON files; restores older SQLite backups with automatic non-destructive migrations.

---

## How to Run & Stop

- **Start:** Double-click **`run.bat`** (starts `http://127.0.0.1:8765` and opens Chrome).
- **Stop:** Click **Shut Down Storyverse** in **Settings**, or double-click **`stop.bat`**.
- **Run Automated Tests:** `.\.venv\Scripts\pytest.exe -v` (isolated temporary DB; never touches your real data).

---

## Known Limitations (V0.5)

- Full interactive Relationship Graph (V0.6), Timeline Engine (V0.7), Chapters/Scenes (V0.8), Continuity checker, and AI writing models are deferred to future versions.
- JSON export/import transfers structured metadata only; local images remain in `data/uploads/`. Use SQLite backups + copy `data/uploads/` for full binary snapshots.
- Single-user local-only application bound strictly to `127.0.0.1`.
