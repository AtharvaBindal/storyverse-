# Storyverse — V1.0: Master AI Integration Ready

**Storyverse** is a local-first, offline-ready cosmic worldbuilding and novel-management platform running privately on your Windows computer in Google Chrome.

No internet connection, paid APIs, subscriptions, or cloud hosting are required after installation.

---

## What Works in V1.0 (Complete 10-Version Platform)

- **Universes, Series, Books & Parts (V0.1 + V0.2)** — Flexible story hierarchy, collapsible tree, drag-and-drop + ↑/↓ reordering, breadcrumbs, and cross-hierarchy search.
- **Character Studio (V0.3)** — Reusable 9-tab character dossiers, Original vs Current state tracking, portrait uploads, reference-only dialogue samples, and multi-book links.
- **World Builder (V0.4)** — Flexible cosmologies (34 preset + custom location types), cycle-safe hierarchy tree, Planet Details with custom units, Civilizations, Species, explicit character-world links, and Visual Maps with click-to-place markers.
- **Lore Database & Canon Management (V0.5)** — 7 core structured categories + custom categories, strict canon management, source references, version history, SQLite FTS5 search, and cross-module integration.
- **Relationships & Bloodlines (V0.6)** — 35 preset + custom relationship types, reverse labels without duplicate rows, interactive SVG graph, multi-generation Family Tree Builder, bloodlines & nested branches, extinction/resurrection/transcendence events, and explicit inherited trait expressions.
- **Timeline & Temporal Canon (V0.7)** — Multiple custom time systems/calendars, bidirectional conversion calculator, parallel/branched timelines with compare, multi-clock events, experienced vs chronological age, explicit knowledge boundaries, and deterministic warnings.
- **Story & Chapter Manager (V0.8)** — Flexible structure with custom labels, separate Synopsis/Treatment/Prose/Notes, rich-text editor with `409`-safe autosave & Focus Mode, Scene Manager (split/combine/dup/reorder), independent publication/reading/chronology order, revisions, and TXT/MD import/export.
- **Search & Continuity Engine (V0.9)** — Unified SQLite FTS5 global search, focused Knowledge Graph, 6-category evidence-based continuity rule engine, Issue Management, Character Continuity Reports, Canon Audit, Plot Threads, Change Impact, Duplicate/Orphan Detection.
- **Master AI Studio (New in V1.0)** —
  - **Modular AI Provider Architecture:** Local **Ollama** primary provider (`http://127.0.0.1:11434`, zero API key) + consent-gated optional OpenAI-compatible provider. Storyverse stays 100% usable even when Ollama is not installed.
  - **Token-Budgeted Context Retrieval Engine:** Assembles ONLY relevant scene/chapter/character context with honest approximate token counts (`~4 chars/token`) and flags budget overages instead of silently dropping canon.
  - **Character Knowledge Firewall:** Strictly separates *knows*, *partial/inaccurate beliefs*, and *withheld unknown events* for every character.
  - **5-Mode Master AI Orchestrator:** *Master AI (Multi-Character), Scene Generation, Chapter Generation, Character Dialogue, Character Simulation* enforcing 6-level author instruction priority.
  - **Approval & Canon Write-Back:** AI outputs are NEVER written directly to canon; every proposal requires explicit author confirmation and auto-archives existing chapter drafts first.
  - **Standalone Read-Only MCP Server:** `python backend/mcp_server.py` (Python stdlib JSON-RPC 2.0 over stdio, **16 read-only tools** pointing to `http://127.0.0.1:8765`).
- **V0.1–V1.0 Backup/Restore & JSON Transfer** — Exports `schema_version: 10`; imports V0.1–V1.0 JSON files; restores older SQLite backups with automatic non-destructive migrations.

---

## How to Run & Stop

- **Start:** Double-click **`run.bat`** (starts `http://127.0.0.1:8765` and opens Chrome).
- **Stop:** Click **Shut Down Storyverse** in **Settings**, or double-click **`stop.bat`**.
- **Run Automated Tests:** `.\.venv\Scripts\pytest.exe -v` (isolated temporary DB; never touches your real data).

---

## Connecting Local Ollama & MCP Clients (Optional)

1. Install [Ollama](https://ollama.com) and pull a model matching your hardware (e.g., `ollama pull llama3.2:3b` for 16 GB RAM integrated-GPU laptops).
2. Open **AI Studio → AI Settings & MCP** inside Storyverse — it auto-detects `http://127.0.0.1:11434`.
3. To connect an MCP-compatible AI client (read-only), point it at: `python backend/mcp_server.py`.

## Known Limitations (V1.0)

- Local `ollama` is not installed on this development machine, so live LLM generation quality has not been tested against a real downloaded model; all orchestration, context retrieval, firewall, consent, approval, and MCP protocols are tested with deterministic mocks.
- Remote OpenAI-compatible HTTP calls are intentionally blocked until runtime API key handling and explicit external consent are configured.
- Storyverse binds strictly to `127.0.0.1` for single-user local privacy.
- JSON export/import transfers structured metadata only; local images remain in `data/uploads/`. Use SQLite backups + copy `data/uploads/` for full binary snapshots.
- Single-user local-only application bound strictly to `127.0.0.1`.
