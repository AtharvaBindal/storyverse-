"""Central configuration for Storyverse.

All paths are resolved relative to the project root so the application runs
cleanly regardless of the current working directory. Environment variables
allow tests to run against isolated temporary directories without touching
user data.
"""

from __future__ import annotations

import os
from pathlib import Path

APP_NAME = "Storyverse"
APP_VERSION = "1.0.0"
APP_EDITION = "V1.0 — Master AI Integration Ready"

SERVER_HOST = os.environ.get("STORYVERSE_HOST", "127.0.0.1")
SERVER_PORT = int(os.environ.get("STORYVERSE_PORT", "8765"))

# Project root: .../storyverse
BASE_DIR = Path(__file__).resolve().parents[2]
BACKEND_DIR = BASE_DIR / "backend"
FRONTEND_DIR = BASE_DIR / "frontend"

DATA_DIR = Path(os.environ.get("STORYVERSE_DATA_DIR", str(BASE_DIR / "data"))).resolve()
UPLOAD_DIR = Path(os.environ.get("STORYVERSE_UPLOAD_DIR", str(DATA_DIR / "uploads"))).resolve()
BACKUP_DIR = Path(os.environ.get("STORYVERSE_BACKUP_DIR", str(BASE_DIR / "backups"))).resolve()
DB_PATH = Path(os.environ.get("STORYVERSE_DB_PATH", str(DATA_DIR / "storyverse.db"))).resolve()

ALEMBIC_INI_PATH = BACKEND_DIR / "alembic.ini"

SUPPORTED_THEMES = ("cosmic", "nebula", "eclipse")
DEFAULT_THEME = "cosmic"

SUPPORTED_PROJECT_TYPES = (
    "Novel",
    "Book",
    "Series",
    "Short Story",
    "Worldbuilding",
    "Other",
)

SUPPORTED_SERIES_STATUSES = (
    "Planning",
    "In Progress",
    "On Hold",
    "Completed",
)

SUPPORTED_PROJECT_STATUSES = (
    "Planning",
    "Outlining",
    "Writing",
    "Editing",
    "Completed",
    "On Hold",
)

SUPPORTED_PART_STATUSES = (
    "Planning",
    "Outlining",
    "Writing",
    "Completed",
    "On Hold",
)

CHARACTER_CATEGORIES = (
    "Protagonist",
    "Antagonist",
    "Supporting",
    "Minor",
    "Historical",
    "Other",
)

CHARACTER_STATUSES = (
    "Alive",
    "Deceased",
    "Missing",
    "Unknown",
    "Dormant",
    "Transcended",
    "Other",
)

CHARACTER_IMPORTANCE_LEVELS = (
    "Primary",
    "Secondary",
    "Supporting",
    "Minor",
    "Background",
)

CANON_STATUSES = (
    "Confirmed",
    "Uncertain",
    "Speculative",
    "Retconned",
)

SKILL_CATEGORIES = (
    "Combat",
    "Intelligence",
    "Leadership",
    "Technology",
    "Strategy",
    "Survival",
    "Diplomacy",
    "Custom",
)

DEVELOPMENT_ENTRY_TYPES = (
    "Milestone",
    "Personality Change",
    "Ability Acquired",
    "Ability Lost",
    "Physical Transformation",
    "Major Injury",
    "Revelation",
    "Belief Change",
    "Goal Change",
    "Life Event",
    "Affiliation Change",
    "Status Change",
)

PRESET_LOCATION_TYPES: list[tuple[str, str]] = [
    # Cosmological
    ("Cosmology", "Cosmological"),
    ("Universe", "Cosmological"),
    ("Dimension", "Cosmological"),
    ("Realm", "Cosmological"),
    ("Plane", "Cosmological"),
    ("Pocket Dimension", "Cosmological"),
    ("Alternate Reality", "Cosmological"),
    # Astronomical
    ("Galaxy", "Astronomical"),
    ("Star System", "Astronomical"),
    ("Star", "Astronomical"),
    ("Planet", "Astronomical"),
    ("Moon", "Astronomical"),
    ("Asteroid", "Astronomical"),
    ("Space Station", "Astronomical"),
    ("Nebula", "Astronomical"),
    # Geographical
    ("Continent", "Geographical"),
    ("Country", "Geographical"),
    ("Region", "Geographical"),
    ("Island", "Geographical"),
    ("Ocean", "Geographical"),
    ("Mountain Range", "Geographical"),
    ("Forest", "Geographical"),
    ("Desert", "Geographical"),
    ("City", "Geographical"),
    ("Village", "Geographical"),
    ("Settlement", "Geographical"),
    # Artificial
    ("Facility", "Artificial"),
    ("Laboratory", "Artificial"),
    ("Research Station", "Artificial"),
    ("Fortress", "Artificial"),
    ("Palace", "Artificial"),
    ("Military Base", "Artificial"),
    ("Artificial World", "Artificial"),
    ("Dungeon", "Artificial"),
]

CIVILIZATION_STATUSES = ("Active", "Declining", "Fallen", "Extinct", "Dormant", "Unknown", "Other")
SPECIES_STATUSES = ("Existing", "Extinct", "Endangered", "Dormant", "Unknown", "Artificially Created", "Other")
CHAR_LOCATION_RELATIONS = (
    "Birthplace",
    "Homeworld",
    "Current Location",
    "Previous Location",
    "Important Location",
    "Controlled Location",
    "Historical Association",
)

LORE_CANON_STATUSES = (
    "Confirmed Canon",
    "Provisional Canon",
    "Unconfirmed",
    "Rumour",
    "Theory",
    "Disputed",
    "Deprecated",
    "Non-Canon",
)

LORE_RELATION_TYPES = (
    "Related To",
    "Derived From",
    "Created By",
    "Uses",
    "Requires",
    "Counters",
    "Enhances",
    "Controls",
    "Contains",
    "Part Of",
    "Originates From",
    "Replaced By",
    "Conflicts With",
)

PRESET_LORE_CATEGORIES: list[tuple[str, str]] = [
    ("Power System", "Sources, activation, costs, risks, and limitations of powers."),
    ("Technology", "Biological, mechanical, dimensional, temporal, or energy technologies."),
    ("Artifact", "Relics, ancient objects, and full ownership/location history."),
    ("Weapon", "Weapons and specialized equipment linked to owners and factions."),
    ("Faction", "Organizations, empires, orders, ideologies, allies, and rivals."),
    ("Universal Law", "Scoped physical, dimensional, temporal, magical, or causality rules."),
    ("Energy & Resource", "Fictional energy types, storage, conversion, and compatibility."),
]

# V0.6 Relationships & Bloodlines presets
# Tuple: (name, reverse_name, category, is_bidirectional_default, is_ancestry)
PRESET_RELATIONSHIP_TYPES: list[tuple[str, str, str, bool, bool]] = [
    # Family
    ("Parent", "Child", "Family", False, True),
    ("Child", "Parent", "Family", False, False),
    ("Sibling", "Sibling", "Family", True, False),
    ("Half-Sibling", "Half-Sibling", "Family", True, False),
    ("Step-Sibling", "Step-Sibling", "Family", True, False),
    ("Grandparent", "Grandchild", "Family", False, True),
    ("Grandchild", "Grandparent", "Family", False, False),
    ("Aunt/Uncle", "Niece/Nephew", "Family", False, False),
    ("Niece/Nephew", "Aunt/Uncle", "Family", False, False),
    ("Cousin", "Cousin", "Family", True, False),
    ("Spouse", "Spouse", "Family", True, False),
    ("Former Spouse", "Former Spouse", "Family", True, False),
    ("Adoptive Parent", "Adopted Child", "Family", False, False),
    ("Adopted Child", "Adoptive Parent", "Family", False, False),
    ("Guardian", "Ward", "Family", False, False),
    ("Ward", "Guardian", "Family", False, False),
    # Social
    ("Friend", "Friend", "Social", True, False),
    ("Best Friend", "Best Friend", "Social", True, False),
    ("Rival", "Rival", "Social", True, False),
    ("Enemy", "Enemy", "Social", True, False),
    ("Mentor", "Student", "Social", False, False),
    ("Student", "Mentor", "Social", False, False),
    ("Ally", "Ally", "Social", True, False),
    ("Acquaintance", "Acquaintance", "Social", True, False),
    # Romantic
    ("Romantic Partner", "Romantic Partner", "Romantic", True, False),
    ("Former Partner", "Former Partner", "Romantic", True, False),
    ("Fiancé", "Fiancé", "Romantic", True, False),
    ("Unrequited Love", "Admired By", "Romantic", False, False),
    # Political
    ("Leader", "Subordinate", "Political", False, False),
    ("Subordinate", "Leader", "Political", False, False),
    ("Political Ally", "Political Ally", "Political", True, False),
    ("Political Rival", "Political Rival", "Political", True, False),
    ("Commander", "Subordinate", "Political", False, False),
    ("Servant", "Master/Employer", "Political", False, False),
    ("Protector", "Protected", "Political", False, False),
]

RELATIONSHIP_CATEGORIES = ("Family", "Social", "Romantic", "Political", "Custom")
RELATIONSHIP_STATUSES = ("Active", "Former", "Broken", "Complicated", "Unknown", "Secret", "Other")
LINEAGE_KINDS = ("", "Biological", "Adoptive", "Step", "Guardian", "Disputed", "Unknown")
BLOODLINE_STATUSES = ("Active", "Declining", "Extinct", "Dormant", "Resurrected", "Transcended", "Unknown", "Other")
BLOODLINE_MEMBERSHIP_TYPES = ("Biological", "Adoptive", "Disputed", "Unknown", "Married-In", "Ritual/Bound")
BLOODLINE_EVENT_TYPES = (
    "Extinction",
    "Resurrection",
    "Merging",
    "Splitting",
    "Transformation",
    "Transcendence",
    "Restoration",
    "Rediscovery",
    "Other",
)
TRAIT_CATEGORIES = (
    "Physical",
    "Biological",
    "Ability",
    "Energy Compatibility",
    "Resistance",
    "Genetic Modification",
    "Ancestral Property",
    "Weakness",
    "Hereditary Condition",
    "Custom",
)
TRAIT_EXPRESSION_STATES = ("Expressed", "Dormant", "Suppressed", "Altered", "Awakened", "Absent", "Unknown")

# V0.7 Timeline & Temporal Canon constants
TIME_SYSTEM_SCOPES = (
    "Universe",
    "Dimension",
    "Realm",
    "Planet",
    "Civilization",
    "Location",
    "Artificial Environment",
    "Custom",
)
CALENDAR_TYPES = (
    "Standard",
    "Planetary",
    "Civilizational",
    "Ancient",
    "Dimensional",
    "Custom",
)
TEMPORAL_CONDITIONS = (
    "Normal",
    "Time Dilation",
    "Time Acceleration",
    "Time Slowing",
    "Temporal Stasis",
    "Temporal Isolation",
    "Reversed Time Flow",
    "Variable Time Ratio",
    "Localized Time Distortion",
    "Time Loop",
    "Temporal Anomaly",
)
CONVERSION_MODES = ("bidirectional", "source_to_target", "target_to_source", "reversed")
TIMELINE_TYPES = (
    "Main",
    "Alternate",
    "Historical",
    "Future",
    "Simulation",
    "Branching",
    "Time Loop",
    "Custom",
)
TIMELINE_STATUSES = ("Confirmed", "Provisional", "Hypothetical", "Abandoned", "Non-Canon")
EVENT_CATEGORIES = (
    "Historical",
    "Personal",
    "Battle",
    "Discovery",
    "Political",
    "Dimensional",
    "Temporal",
    "Birth",
    "Death",
    "Bloodline Extinction",
    "Bloodline Resurrection",
    "Bloodline Merging",
    "Bloodline Splitting",
    "Transcendence",
    "Inheritance Change",
    "Lore",
    "Other",
)
EVENT_DURATION_TYPES = (
    "Instantaneous",
    "Range",
    "Approximate",
    "Unknown",
    "Ongoing",
    "Repeating",
    "Simultaneous",
)
DATE_PRECISION_LEVELS = (
    "Exact Date",
    "Exact Time",
    "Approximate Date",
    "Estimated Range",
    "Before Event",
    "After Event",
    "During Event",
    "Unknown",
    "Disputed",
    "Mythological",
    "Custom",
)
CLOCK_ROLES = (
    "Primary Story-World",
    "Reference System",
    "Local System",
    "Participant Experienced",
    "Observer External",
)
EVENT_PARTICIPANT_ROLES = (
    "Participant",
    "Witness",
    "Victim",
    "Observer",
    "Creator/Initiator",
    "Learned Later",
    "Indirectly Affected",
    "Custom",
)
EVENT_RELATION_TYPES = (
    "Before",
    "After",
    "During",
    "Overlaps",
    "Caused",
    "Alternate Version Of",
    "Repeats",
    "Consequence Of",
    "Simultaneous With",
    "Custom",
)
KNOWLEDGE_METHODS = (
    "Witnessed",
    "Told",
    "Discovered Independently",
    "Inferred",
    "Rumour",
    "Record/Archive",
    "Vision/Anomaly",
    "Unknown",
    "Other",
)
KNOWLEDGE_ACCURACY = ("Accurate", "Partially Accurate", "Inaccurate", "Unknown")
KNOWLEDGE_COMPLETENESS = ("Complete", "Partial", "Fragmentary", "Unknown")

# V0.8 Story & Chapter Manager constants
CHAPTER_STATUSES = (
    "Planned",
    "Outlined",
    "In Progress",
    "Draft Complete",
    "Under Revision",
    "Reviewed",
    "Finalized",
    "Published",
    "On Hold",
    "Abandoned",
)
SCENE_STATUSES = (
    "Planned",
    "Outlined",
    "Drafting",
    "Draft Complete",
    "Under Revision",
    "Finalized",
    "Cut",
)
SCENE_PARTICIPANT_ROLES = (
    "Main Participant",
    "Supporting Participant",
    "Observer",
    "Antagonist",
    "Narrator",
    "Off-Screen Participant",
    "Custom",
)
NARRATIVE_PERSPECTIVES = (
    "First Person",
    "Second Person",
    "Third Person Limited",
    "Third Person Omniscient",
    "Multiple POV",
    "Unreliable Narrator",
    "Custom",
)
NARRATIVE_TENSES = ("Past", "Present", "Future", "Mixed", "Custom")
CHRONOLOGY_MODES = (
    "Standard",
    "Flashback",
    "Flash-Forward",
    "Simultaneous",
    "Alternate Timeline",
    "Time Loop",
    "Non-Linear",
)

# V0.9 Search & Continuity Engine constants
ISSUE_CATEGORIES = ("Character", "Knowledge", "Timeline", "World", "Lore", "Story")
ISSUE_SEVERITIES = ("Critical", "High", "Medium", "Low", "Informational")
ISSUE_CONFIDENCES = (
    "Confirmed conflict",
    "Strong potential conflict",
    "Possible conflict",
    "Needs manual review",
)
ISSUE_STATUSES = (
    "New",
    "Under Review",
    "Confirmed",
    "Intentional",
    "Resolved",
    "Dismissed",
    "Needs More Information",
)
PLOT_THREAD_CATEGORIES = (
    "Mystery",
    "Foreshadowing",
    "Unresolved Conflict",
    "Character Goal",
    "Promise",
    "Secret",
    "Prophecy",
    "Investigation",
    "Setup & Payoff",
    "Long-Term Arc",
)
PLOT_THREAD_STATUSES = (
    "Planned",
    "Introduced",
    "Developing",
    "Complicated",
    "Resolved",
    "Abandoned",
    "Intentionally Unresolved",
    "Deferred to Future Story",
)

# V1.0 Master AI Integration constants
AI_PROVIDERS = ("ollama", "openai_compatible", "custom")
AI_DEFAULT_OLLAMA_URL = os.environ.get("STORYVERSE_OLLAMA_URL", "http://127.0.0.1:11434")
AI_GENERATION_MODES = (
    "character_dialogue",
    "scene_generation",
    "chapter_generation",
    "character_simulation",
    "master_ai",
)
AI_CHARACTER_MODES = (
    "Normal Dialogue",
    "Combat Behaviour",
    "Political Negotiation",
    "Emotional Conversation",
    "Historical Recollection",
    "Custom",
)
AI_PROPOSAL_TYPES = (
    "save_draft",
    "add_to_chapter",
    "create_scene",
    "create_chapter",
    "propose_lore",
    "propose_event",
    "propose_character_note",
)
AI_PROPOSAL_STATUSES = ("pending", "approved", "rejected")
AI_MODEL_HARDWARE_GUIDANCE = [
    {"tier": "Lightweight (8–16 GB RAM, integrated GPU)", "examples": "llama3.2:3b, qwen2.5:3b, phi3:mini", "note": "Fastest on CPU/integrated graphics; good for summaries and short dialogue."},
    {"tier": "Balanced (16 GB RAM, CPU/GPU)", "examples": "llama3.1:8b, qwen2.5:7b, mistral:7b", "note": "Good balance of coherence and memory; expect slower token speeds without a dedicated GPU."},
    {"tier": "Heavy (32 GB+ RAM or dedicated GPU)", "examples": "qwen2.5:14b, gemma2:27b", "note": "Not recommended for 16 GB integrated-graphics laptops."},
]

MAX_COVER_IMAGE_BYTES = 5 * 1024 * 1024  # 5 MB
ALLOWED_IMAGE_EXTENSIONS = {
    ".png": "image/png",
    ".jpg": "image/jpeg",
    ".jpeg": "image/jpeg",
    ".webp": "image/webp",
    ".gif": "image/gif",
}


def ensure_directories() -> None:
    """Create required runtime directories if they do not exist."""
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
    BACKUP_DIR.mkdir(parents=True, exist_ok=True)


def get_database_url(db_path: Path | None = None) -> str:
    """Build a SQLAlchemy SQLite URL using forward slashes for Windows safety."""
    target = (db_path or DB_PATH).resolve()
    return f"sqlite:///{target.as_posix()}"
