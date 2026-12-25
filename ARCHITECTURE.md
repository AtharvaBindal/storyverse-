# Storyverse — Architecture Decisions (V0.1)

This document records the core technical decisions made for Storyverse V0.1 so future versions can expand cleanly without rewrites.

## 1. Local-First Single-Process Architecture
- **FastAPI** serves both the REST API (`/api/*`) and the static frontend (`/`, `/css/*`, `/js/*`, `/assets/*`, `/uploads/*`) bound strictly to `127.0.0.1:8765`.
- **Why:** Beginners only need to start one process (`run.bat`). Zero CORS issues, zero internet required, and never exposed to the public internet.

## 2. Database & Migration Strategy
- **SQLite** stored at `data/storyverse.db` with `PRAGMA foreign_keys=ON`, `PRAGMA journal_mode=WAL`, and `PRAGMA busy_timeout=5000`.
- **SQLAlchemy 2.x ORM** keeps models declarative and modular (`models/universe.py`, `models/project.py`, `models/settings.py`).
- **Alembic** manages schema evolution (`backend/migrations/versions/0001_initial_schema.py`). On startup, `alembic upgrade head` runs non-destructively — `drop_all()` is never used.

## 3. Safe Universe Deletion
- `projects.universe_id` is nullable with `ON DELETE SET NULL`.
- Deleting a universe with projects requires explicit confirmation (`confirm: true`) and an explicit mode:
  1. `unassign` — keep all projects safe as Unassigned (recommended default).
  2. `reassign` — move all projects to another chosen universe.
  3. `delete_projects` — permanently remove both the universe and its projects.

## 4. Safe Backup, Restore & JSON Transfer
- **Backup** uses Python's `sqlite3.Connection.backup()` online backup API to prevent corrupt copies while the server is running.
- **Restore** validates the SQLite magic header, runs `PRAGMA integrity_check`, verifies required tables exist, creates a mandatory `pre_restore_safety_*.db` backup of the live database, disposes pooled SQLAlchemy connections, swaps the DB file cleanly, rebinds the engine, and runs pending migrations.
- **JSON Export/Import** uses a versioned format (`format: "storyverse-export"`, `schema_version: 1`). Import validates every field and defaults to `skip` for duplicates (with optional `rename` mode) so existing data is never silently overwritten.

## 5. Offline-First Frontend
- Built with pure **HTML5, CSS3, and Vanilla ES Modules** — no build step, no npm, no CDN fonts or icons.
- Modular separation: `api.js` (REST client), `state.js` (view state & theme), `ui.js` (icons, modals, toasts, escaping), `router.js` (hash navigation), and dedicated files under `js/views/`.
- All dynamic text passes through `escapeHtml()` to prevent XSS.

## 6. Path to Future Versions
- New domain modules (Characters, Worlds, Lore, Relationships, Timeline, Chapters, Continuity, AI Context Export) will each add:
  - A model file in `backend/app/models/` + Alembic migration (new tables referencing `universes.id` and `projects.id`).
  - A schema, service, and router module.
## 7. V0.2 Hierarchy Extension (`0002_v02_hierarchy_schema`)
- Added `series` table (`universe_id` FK `ON DELETE RESTRICT`, `series_order`, `status`, `cover_image_path`, `last_accessed_at`).
- Extended `projects` table non-destructively via Alembic `batch_alter_table` (`series_id` nullable FK `ON DELETE SET NULL`, `book_number`, `status`, `cover_image_path`, `genre`, `tags`, `start_date`, `target_completion_date`, `last_accessed_at`).
- Added `parts` table (`project_id` FK `ON DELETE CASCADE`, `part_number`, `status`). Deleting a project explicitly informs the user how many parts will be removed.
- Added `last_accessed_at` to `universes`, `series`, and `projects` for a genuine Dashboard **Recently Accessed** list.
- Added batched SQL count queries (`_get_universe_counts_map`, `_get_series_counts_map`, `_get_part_counts_map`) and `joinedload` eager loading to prevent N+1 queries on large universes.
- Restoring an older V0.1 SQLite backup works seamlessly because `backup_service.py` checks core V0.1 tables and runs `alembic upgrade head` automatically post-restore.
- JSON export uses `schema_version: 2`, while import remains backward-compatible with V0.1 (`schema_version: 1`) exports.

## 8. V0.3 Character Studio (`0003_v03_character_studio`)
- Added 13 modular tables (`characters`, `character_aliases`, `character_appearance`, `character_personality`, `character_psychology`, `character_background`, `character_abilities`, `character_skills`, `character_dialogue_profiles`, `character_dialogue_samples`, `character_goals`, `character_development`, `character_project_associations`) without altering existing V0.1/V0.2 tables.
- Characters are canonical, reusable entities (`character_project_associations` enforces unique `(character_id, project_id)` links).
- Preserves original baseline (`original_status`, `original_location`) separately from current state and timestamped `character_development` history.
- Master-AI readiness: `canon_status` marks confirmed vs uncertain details; `character_dialogue_samples.is_reference_only` defaults to `True` so author samples are never confused with story canon; every character profile is retrievable individually via `GET /api/characters/{id}`.
- Export upgraded to `schema_version: 3` while preserving full import compatibility for `schema_version: 1` (V0.1) and `schema_version: 2` (V0.2).

## 9. V0.4 World Builder (`0004_v04_world_builder`)
- Added 12 modular tables (`location_types`, `locations`, `planet_details`, `civilizations`, `species`, `location_civilizations`, `location_species`, `character_locations`, `character_species`, `character_civilizations`, `map_assets`, `map_markers`).
- Flexible self-referential `locations.parent_location_id` with `_assert_no_cycle()` server-side check preventing circular ancestry.
- Safe location deletion (`promote` children up one level by default, or explicit `delete_children`).
- Visual maps (`map_assets`) explicitly set `is_organizational_aid = True` so maps are organizational references, not automatic canon.
- Explicit links between V0.3 `characters` and `locations`/`civilizations`/`species` never mutate `characters.species`.
- Export upgraded to `schema_version: 4` while preserving full import compatibility with V0.1, V0.2, and V0.3 JSON files.

## 10. V0.5 Lore Database & Canon Management (`0005_v05_lore_database`)
- Added 7 normalized tables (`lore_categories`, `lore_entries`, `lore_relationships`, `lore_references`, `lore_versions`, `lore_entity_associations`, `artifact_history_events`) plus the **SQLite FTS5** virtual table `lore_fts`.
- New lore entries default strictly to `Unconfirmed` canon status so drafts, rumours, and theories are never auto-promoted to Confirmed Canon.
- Every significant update and restore archives a full JSON snapshot in `lore_versions` before applying changes.
- Universal Laws track explicit `rule_scope`, `rule_exceptions`, and `rule_conflicts_note` without attempting to guess or auto-resolve contradictions.
- Export upgraded to `schema_version: 5` while maintaining import compatibility for V0.1–V0.4 JSON exports.

## 11. V0.6 Relationships & Bloodlines (`0006_v06_relationships_bloodlines`)
- Added 10 normalized tables (`relationship_types`, `character_relationships`, `relationship_history`, `bloodlines`, `bloodline_branches`, `bloodline_memberships`, `inherited_traits`, `bloodline_traits`, `character_trait_expressions`, `bloodline_historical_events`).
- Directed and mutual relationships are stored **once** with `reverse_label` computed dynamically from the target character's view; exact and reciprocal duplicates are rejected.
- Biological/ancestry `Parent`↔`Child` and `Grandparent`↔`Grandchild` links run graph reachability cycle checks (`_would_create_ancestry_cycle`) while allowing adoptive/step/guardian figures and multiple parents.
- Circular bloodline branch nesting is rejected (`_branch_creates_cycle`).
- Extinct, resurrected, and transcended bloodlines persist permanently with full event history.
- Inherited traits are **never auto-assigned** to descendants; `character_trait_expressions` records explicit per-character states (*Expressed/Dormant/Suppressed/Altered/Awakened/Absent/Unknown*).
- Export upgraded to `schema_version: 6` while maintaining full import compatibility for V0.1–V0.5 JSON exports.

## 12. V0.7 Timeline & Temporal Canon (`0007_v07_timeline_temporal_canon`)
- Added 12 normalized tables (`time_systems`, `time_units`, `time_conversions`, `timelines`, `events`, `timeline_events`, `event_timestamps`, `event_participants`, `event_relationships`, `chronology_sources`, `character_experienced_time`, `character_knowledge_records`).
- Zero Earth-time hardcoding; incomplete calendar definitions and approximate/disputed/mythological/relative dates are first-class.
- Bidirectional conversion calculator (`POST /api/time-conversions/calculate`) preserves both clock labels, inverts sign on reversed time flow, refuses numeric fabrication during Temporal Stasis, and surfaces ambiguity/condition warnings.
- Deterministic continuity warning engine (`GET /api/temporal-warnings`) flags circular event ordering, disputed timestamps, conflicting source dates, missing clocks, ambiguous conversions, and uncorrected false beliefs without ever rewriting canon.
- Knowledge boundary guarantee: creating an event NEVER auto-creates a `character_knowledge_records` row.
- Export upgraded to `schema_version: 7` while preserving full import compatibility for V0.1–V0.6 JSON exports.

## 13. V0.8 Story & Chapter Manager (`0008_v08_story_chapter_manager`)
- Added 9 normalized tables (`project_structure_labels`, `chapters`, `chapter_content`, `chapter_treatments`, `treatment_templates`, `scenes`, `scene_participants`, `story_entity_links`, `story_revisions`).
- Preserves three independent orderings: book/publication order (`chapter_number`), narrative/reading order (`reading_order_num`), and fictional chronology (`timeline_id`, `chronology_label`, `narrative_type`, `is_nonlinear`).
- Keeps Synopsis, Structured Treatment, Prose Draft, Author Notes, Continuity Notes, and Revision Notes in separate columns/tables.
- Autosave enforces optimistic concurrency (`expected_version_seq`) returning `HTTP 409 Conflict` instead of silently overwriting newer edits.
- Revision restore auto-archives the current draft before replacing it.
- Export upgraded to `schema_version: 8` while preserving full import compatibility for V0.1–V0.7 JSON exports.

## 14. V0.9 Search & Continuity Engine (`0009_v09_search_continuity_engine`)
- Added 7 normalized tables (`continuity_runs`, `continuity_issues`, `issue_evidence`, `issue_status_history`, `plot_threads`, `plot_thread_links`, `entity_merge_logs`) plus the unified **SQLite FTS5** virtual table `global_search_fts`.
- Deterministic issue `fingerprint` preserves author decisions (`Intentional`, `Resolved`, `Dismissed`) and explanations across re-scans.
- Every finding requires traceable `issue_evidence` rows linked to source records.
- Master-AI-ready endpoints (`/api/ai-context/character/{id}` and `/api/ai-context/chapter/{id}`) return structured, canon-tagged, source-attributed context without requiring full-database loads.
- Export upgraded to `schema_version: 9` while preserving full import compatibility for V0.1–V0.8 JSON exports.

## 15. V1.0 Master AI Integration Ready (`0010_v10_master_ai_integration`)
- Added 9 normalized tables (`ai_provider_configs`, `character_ai_profiles`, `ai_sessions`, `ai_messages`, `ai_context_packages`, `ai_context_sources`, `ai_proposals`, `ai_approval_history`, `ai_retrieval_logs`).
- Modular provider abstraction (`ai_providers.py`) keeps local Ollama as primary provider (zero API key) and blocks non-local OpenAI-compatible endpoints unless `external_consent_given=True`.
- Character Knowledge Firewall isolates unlearned events from individual character voices.
- Controlled Approval & Canon Write-Back requires `confirm=True` and archives pre-approval chapter revisions before applying prose.
- Standalone stdlib-only MCP server (`backend/mcp_server.py`) exposes 16 read-only tools over JSON-RPC 2.0 stdio.
- Export upgraded to `schema_version: 10` while preserving full import compatibility for V0.1–V0.9 JSON exports.




