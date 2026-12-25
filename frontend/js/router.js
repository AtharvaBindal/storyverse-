/**
 * Client-side hash router for Storyverse V0.2.
 */

import { state } from "./state.js";
import { renderDashboardView } from "./views/dashboard.js";
import { renderUniversesView } from "./views/universes.js";
import { renderCharactersView } from "./views/characters.js";
import { renderWorldsView } from "./views/worlds.js";
import { renderLoreView } from "./views/lore.js";
import { renderRelationshipsView } from "./views/relationships.js";
import { renderTimelineView } from "./views/timeline.js";
import { renderStoriesView } from "./views/stories.js";
import { renderContinuityView } from "./views/continuity.js";
import { renderAIStudioView } from "./views/ai_studio.js";
import { renderSettingsView } from "./views/settings.js";
import { FUTURE_MODULES, renderPlaceholderView } from "./views/placeholder.js";

const ROUTE_META = {
  dashboard: {
    title: "Dashboard",
    subtitle: "Your local cosmic command center",
  },
  universes: {
    title: "My Universes",
    subtitle: "Explore universes, series, books, standalone projects, and parts",
  },
  characters: {
    title: "Character Studio",
    subtitle: "Create, organize, and track evolving characters across your universes",
  },
  worlds: {
    title: "World Builder",
    subtitle: "Flexible cosmologies, planets, civilizations, species, and visual maps",
  },
  lore: {
    title: "Lore Database",
    subtitle: "Structured world rules, powers, technologies, artifacts, factions, and canon control",
  },
  relationships: {
    title: "Relationships & Bloodlines",
    subtitle: "Character connections, family trees, bloodlines, branches, and inherited traits",
  },
  timeline: {
    title: "Timeline & Temporal Canon",
    subtitle: "Multiple calendars, temporal conversions, parallel timelines, events, and character knowledge",
  },
  stories: {
    title: "Stories & Chapters",
    subtitle: "Write chapters, scenes, treatments, revisions, and track book progress",
  },
  continuity: {
    title: "Search & Continuity Engine",
    subtitle: "Global FTS5 search, knowledge graph, continuity audits, plot threads, and impact analysis",
  },
  ai: {
    title: "Master AI Studio",
    subtitle: "Local Ollama integration, context inspection, knowledge firewall, proposals & MCP",
  },
  settings: {
    title: "Settings",
    subtitle: "Appearance, database backups, JSON transfer, and system info",
  },
};

export function navigate(route, options = {}) {
  const cleanRoute = ROUTE_META[route] ? route : "dashboard";
  const uv = state.universesView;

  if (options.resetHierarchy) {
    uv.selectedUniverseId = null;
    uv.selectedSeriesId = null;
    uv.selectedProjectId = null;
  }
  if (options.universeId !== undefined) uv.selectedUniverseId = options.universeId;
  if (options.seriesId !== undefined) uv.selectedSeriesId = options.seriesId;
  if (options.projectId !== undefined) uv.selectedProjectId = options.projectId;
  if (options.universeDetailTab) uv.universeDetailTab = options.universeDetailTab;
  if (options.tab) uv.tab = options.tab;
  if (options.characterId !== undefined) state.charactersView.selectedCharacterId = options.characterId;
  if (options.characterTab) state.charactersView.activeTab = options.characterTab;
  if (options.worldTab) state.worldsView.tab = options.worldTab;
  if (options.locationId !== undefined) state.worldsView.selectedLocationId = options.locationId;
  if (options.civId !== undefined) state.worldsView.selectedCivId = options.civId;
  if (options.speciesId !== undefined) state.worldsView.selectedSpeciesId = options.speciesId;
  if (options.loreId !== undefined) state.loreView.selectedLoreId = options.loreId;
  if (options.relTab) state.relationshipsView.tab = options.relTab;
  if (options.relId !== undefined) state.relationshipsView.selectedRelId = options.relId;
  if (options.bloodlineId !== undefined) state.relationshipsView.selectedBloodlineId = options.bloodlineId;
  if (options.familyCharId !== undefined) state.relationshipsView.selectedCharId = options.familyCharId;
  if (options.timelineTab) state.timelineView.tab = options.timelineTab;
  if (options.eventId !== undefined) state.timelineView.selectedEventId = options.eventId;
  if (options.timelineCharId !== undefined) state.timelineView.characterId = options.timelineCharId;
  if (options.storyProjectId !== undefined) state.storiesView.selectedProjectId = options.storyProjectId;
  if (options.chapterId !== undefined) state.storiesView.selectedChapterId = options.chapterId;
  if (options.continuityTab) state.continuityView.tab = options.continuityTab;
  if (options.aiTab) state.aiView.tab = options.aiTab;

  if (window.location.hash !== `#${cleanRoute}`) {
    window.location.hash = `#${cleanRoute}`;
  } else {
    renderCurrentRoute();
  }
}

export async function renderCurrentRoute() {
  const rawHash = (window.location.hash || "#dashboard").replace(/^#/, "").trim();
  const route = ROUTE_META[rawHash] ? rawHash : "dashboard";
  state.currentRoute = route;

  document.querySelectorAll(".nav-item[data-route]").forEach((el) => {
    el.classList.toggle("is-active", el.getAttribute("data-route") === route);
  });

  document.getElementById("sidebar")?.classList.remove("is-open");
  document.getElementById("sidebar-scrim")?.classList.remove("is-open");

  const meta = ROUTE_META[route];
  document.getElementById("page-title").textContent = meta.title;
  document.getElementById("page-subtitle").textContent = meta.subtitle;

  const container = document.getElementById("app-view");
  if (!container) return;

  if (route === "dashboard") {
    await renderDashboardView(container);
  } else if (route === "universes") {
    await renderUniversesView(container);
  } else if (route === "characters") {
    await renderCharactersView(container);
  } else if (route === "worlds") {
    await renderWorldsView(container);
  } else if (route === "lore") {
    await renderLoreView(container);
  } else if (route === "relationships") {
    await renderRelationshipsView(container);
  } else if (route === "timeline") {
    await renderTimelineView(container);
  } else if (route === "stories") {
    await renderStoriesView(container);
  } else if (route === "continuity") {
    await renderContinuityView(container);
  } else if (route === "ai") {
    await renderAIStudioView(container);
  } else if (route === "settings") {
    await renderSettingsView(container);
  } else if (FUTURE_MODULES[route]) {
    renderPlaceholderView(container, FUTURE_MODULES[route]);
  } else {
    await renderDashboardView(container);
  }

  container.scrollTop = 0;
  window.scrollTo({ top: 0, behavior: "instant" });
}
