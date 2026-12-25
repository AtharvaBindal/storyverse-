/**
 * Shared client state for Storyverse V0.2 hierarchy navigation.
 */

export const state = {
  currentRoute: "dashboard",
  theme: "cosmic",
  universesView: {
    tab: "universes", // "universes" | "projects" | "search"
    selectedUniverseId: null,
    selectedSeriesId: null,
    selectedProjectId: null,
    universeDetailTab: "overview", // "overview" | "series" | "projects" | "tree"
    universeSearch: "",
    universeSort: "updated_desc",
    projectSearch: "",
    projectSort: "updated_desc",
    projectTypeFilter: "",
    projectStatusFilter: "",
    projectScopeFilter: "", // "" | "books" | "standalone"
    projectUniverseFilter: "", // "" | "unassigned" | universe id
    globalSearch: {
      q: "",
      universeId: "",
      seriesId: "",
      entityType: "",
      projectType: "",
      status: "",
      sort: "updated_desc",
    },
  },
  charactersView: {
    selectedCharacterId: null,
    activeTab: "overview",
    layout: "grid", // "grid" | "list"
    search: "",
    universeId: "",
    category: "",
    status: "",
    species: "",
    importance: "",
    seriesId: "",
    projectId: "",
    sort: "updated_desc",
    page: 0,
    pageSize: 24,
  },
  worldsView: {
    tab: "locations", // "locations" | "tree" | "civilizations" | "species" | "search"
    selectedLocationId: null,
    selectedCivId: null,
    selectedSpeciesId: null,
    universeId: "",
    locationType: "",
    search: "",
    sort: "updated_desc",
    civStatus: "",
    speciesStatus: "",
    worldSearchEntity: "",
  },
  loreView: {
    selectedLoreId: null,
    layout: "grid", // "grid" | "list"
    search: "",
    category: "",
    universeId: "",
    canonStatus: "",
    sort: "updated_desc",
  },
  relationshipsView: {
    tab: "directory", // "directory" | "family-tree" | "bloodlines" | "traits" | "ancestry" | "search"
    layout: "list", // "list" | "graph"
    selectedRelId: null,
    selectedBloodlineId: null,
    selectedCharId: null,
    familyMaxGen: 3,
    search: "",
    universeId: "",
    category: "",
    status: "",
    sort: "updated_desc",
    blSearch: "",
    blStatus: "",
    blSort: "updated_desc",
    traitSearch: "",
    traitCategory: "",
    globalQuery: "",
  },
  timelineView: {
    tab: "main", // "main" | "parallel" | "character" | "location" | "systems" | "conversions" | "knowledge" | "warnings"
    selectedEventId: null,
    search: "",
    universeId: "",
    timelineId: "",
    characterId: "",
    locationId: "",
    category: "",
    canonStatus: "",
    precision: "",
    sort: "chrono_asc",
    compareA: "",
    compareB: "",
    zoom: 1,
    page: 0,
    pageSize: 30,
  },
  storiesView: {
    selectedProjectId: null,
    selectedChapterId: null,
    editorTab: "prose", // "overview" | "prose" | "scenes" | "treatment" | "continuity" | "revisions"
    distractionFree: false,
    search: "",
    statusFilter: "",
    sort: "number_asc",
    page: 0,
    pageSize: 40,
  },
  continuityView: {
    tab: "search", // "search" | "issues" | "graph" | "threads" | "canon" | "reports" | "impact" | "duplicates" | "runs"
    q: "",
    entityType: "",
    universeId: "",
    canonStatus: "",
    issueCategory: "",
    issueSeverity: "",
    issueStatus: "",
    issueSearch: "",
    focusNode: "",
    reportCharId: "",
    impactType: "character",
    impactId: "",
  },
  aiView: {
    tab: "workspace", // "workspace" | "profiles" | "proposals" | "sessions" | "settings"
    mode: "master_ai",
    selectedCharIds: [],
    chapterId: "",
    locationId: "",
    instructions: "",
    isNonCanon: false,
    lastPackage: null,
    lastOutput: "",
    profileCharId: "",
    behaviorMode: "Normal Dialogue",
  },
};

export function applyTheme(themeName) {
  const valid = ["cosmic", "nebula", "eclipse"].includes(themeName)
    ? themeName
    : "cosmic";
  state.theme = valid;
  document.documentElement.setAttribute("data-theme", valid);
}
