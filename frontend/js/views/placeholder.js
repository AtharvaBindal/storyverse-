/**
 * Attractive, honest placeholder pages for future Storyverse modules.
 * No fake data or non-functional controls are shown here.
 */

import { escapeHtml, icon } from "../ui.js";

export const FUTURE_MODULES = {
  characters: {
    icon: "users",
    title: "Characters",
    version: "Planned for Upcoming Version",
    description:
      "Build deep character archives spanning thousands of protagonists, antagonists, bloodlines, species, arcs, and knowledge boundaries linked directly to your universes.",
    planned: [
      "Character profiles & aliases",
      "Bloodlines & family trees",
      "Arc & status tracking",
      "Character knowledge boundaries",
    ],
  },
  worlds: {
    icon: "globe",
    title: "Worlds",
    version: "Planned for Upcoming Version",
    description:
      "Map entire galaxies, dimensions, planets, regions, cities, and key facilities in a structured hierarchy that keeps every setting consistent.",
    planned: [
      "Dimensions & realms",
      "Planets & star systems",
      "Regions, cities & facilities",
      "Atmosphere, climate & rules",
    ],
  },
  lore: {
    icon: "book",
    title: "Lore",
    version: "Planned for Upcoming Version",
    description:
      "Catalog the encyclopedic backbone of your universe—power systems, technologies, artifacts, factions, cultures, and historical eras.",
    planned: [
      "Powers & magic systems",
      "Technologies & artifacts",
      "Factions & organizations",
      "Cross-linked codex entries",
    ],
  },
  relationships: {
    icon: "network",
    title: "Relationships",
    version: "Planned for Upcoming Version",
    description:
      "Model evolving alliances, rivalries, romances, loyalties, and faction diplomacy so Storyverse understands how every entity connects.",
    planned: [
      "Typed entity connections",
      "Relationship evolution over time",
      "Faction alliances & conflicts",
      "Interactive constellation map",
    ],
  },
  timeline: {
    icon: "clock",
    title: "Timeline",
    version: "Planned for Upcoming Version",
    description:
      "Track intricate histories across multiple calendars and time systems—linking pivotal events to chapters, worlds, and character lifespans.",
    planned: [
      "Custom calendars & eras",
      "Parallel universe timelines",
      "Event-to-chapter linking",
      "Age & sequence validation",
    ],
  },
  stories: {
    icon: "feather",
    title: "Stories & Chapters",
    version: "Planned for Upcoming Version",
    description:
      "Outline arcs, scenes, and hundreds or thousands of chapters inside your projects, eventually feeding structured context to a future Master AI writing assistant.",
    planned: [
      "Book & arc outliner",
      "Chapter & scene workspace",
      "POV & timeline binding",
      "AI-ready structured context export",
    ],
  },
  continuity: {
    icon: "shield",
    title: "Continuity",
    version: "Planned for Upcoming Version",
    description:
      "Protect canon integrity automatically by defining hard universe rules, flagging plot contradictions, and verifying what each character knows at any point in time.",
    planned: [
      "Canon facts & hard rules",
      "Knowledge boundary checks",
      "Contradiction warnings",
      "Timeline consistency audits",
    ],
  },
};

export function renderPlaceholderView(container, moduleInfo) {
  const pills = moduleInfo.planned
    .map((item) => `<span class="roadmap-pill">${escapeHtml(item)}</span>`)
    .join("");

  container.innerHTML = `
    <div class="view-enter">
      <section class="panel coming-soon">
        <div class="coming-soon__badge">
          ${icon("sparkles")}
          <span>${escapeHtml(moduleInfo.version)}</span>
        </div>
        <div class="coming-soon__icon">${icon(moduleInfo.icon)}</div>
        <h2 class="coming-soon__title">${escapeHtml(moduleInfo.title)}</h2>
        <p class="coming-soon__desc">${escapeHtml(moduleInfo.description)}</p>
        <div class="roadmap-pills">${pills}</div>
        <div class="callout callout--info" style="text-align:left; max-width:560px; margin:0 auto 26px;">
          ${icon("info")}
          <div>
            <strong>Storyverse V0.7</strong> includes Universes, Series, Books, Parts, Character Studio, World Builder, Lore Database, Relationships &amp; Bloodlines, and Timeline &amp; Temporal Canon. This module will be added in a future release without losing any of your existing data.
          </div>
        </div>
        <div class="empty-state__actions">
          <a href="#universes" class="btn btn--primary">
            ${icon("orbit")}
            <span>Go to My Universes</span>
          </a>
          <a href="#dashboard" class="btn btn--ghost">
            ${icon("dashboard")}
            <span>Back to Dashboard</span>
          </a>
        </div>
      </section>
    </div>
  `;
}
