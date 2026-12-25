/**
 * Storyverse main application bootstrap.
 * Hydrates icons, initializes subtle offline starfield, loads saved theme,
 * wires sidebar and topbar quick actions, and starts the router.
 */

import { api } from "./api.js";
import { navigate, renderCurrentRoute } from "./router.js";
import { applyTheme } from "./state.js";
import { hydrateIcons } from "./ui.js";
import { openProjectModal, openUniverseModal } from "./views/modals.js";

function initStarfield() {
  const canvas = document.getElementById("starfield-canvas");
  if (!canvas) return;
  const ctx = canvas.getContext("2d");
  if (!ctx) return;

  const prefersReducedMotion = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
  let width = 0;
  let height = 0;
  let stars = [];

  function resize() {
    const dpr = Math.min(window.devicePixelRatio || 1, 2);
    width = window.innerWidth;
    height = window.innerHeight;
    canvas.width = width * dpr;
    canvas.height = height * dpr;
    ctx.setTransform(dpr, 0, 0, dpr, 0, 0);

    const count = Math.min(110, Math.floor((width * height) / 14000));
    stars = Array.from({ length: count }, (_, idx) => {
      const hue = idx % 7 === 0 ? "196, 181, 253" : idx % 11 === 0 ? "125, 211, 252" : "244, 243, 255";
      return {
        x: Math.random() * width,
        y: Math.random() * height,
        r: Math.random() * 1.45 + 0.35,
        baseAlpha: Math.random() * 0.55 + 0.2,
        phase: Math.random() * Math.PI * 2,
        speed: Math.random() * 0.008 + 0.003,
        color: hue,
      };
    });
  }

  function draw(tick = 0) {
    ctx.clearRect(0, 0, width, height);
    for (const star of stars) {
      const alpha = prefersReducedMotion
        ? star.baseAlpha
        : star.baseAlpha * (0.65 + 0.35 * Math.sin(tick * star.speed + star.phase));
      ctx.beginPath();
      ctx.arc(star.x, star.y, star.r, 0, Math.PI * 2);
      ctx.fillStyle = `rgba(${star.color}, ${alpha.toFixed(3)})`;
      ctx.fill();
    }
  }

  resize();
  window.addEventListener("resize", () => {
    resize();
    if (prefersReducedMotion) draw(0);
  });

  if (prefersReducedMotion) {
    draw(0);
  } else {
    let tick = 0;
    const loop = () => {
      tick += 1;
      draw(tick);
      requestAnimationFrame(loop);
    };
    requestAnimationFrame(loop);
  }
}

function wireShellControls() {
  const sidebar = document.getElementById("sidebar");
  const scrim = document.getElementById("sidebar-scrim");
  const openBtn = document.getElementById("menu-toggle");
  const closeBtn = document.getElementById("sidebar-close");

  const toggleSidebar = (open) => {
    sidebar?.classList.toggle("is-open", open);
    scrim?.classList.toggle("is-open", open);
  };

  openBtn?.addEventListener("click", () => toggleSidebar(true));
  closeBtn?.addEventListener("click", () => toggleSidebar(false));
  scrim?.addEventListener("click", () => toggleSidebar(false));

  // Global topbar quick-create buttons
  document.getElementById("quick-new-universe")?.addEventListener("click", () => {
    openUniverseModal({
      onSaved: (created) => {
        navigate("universes", { resetHierarchy: true, tab: "universes", universeId: created.id });
      },
    });
  });

  document.getElementById("quick-new-project")?.addEventListener("click", () => {
    openProjectModal({
      onSaved: () => {
        renderCurrentRoute();
      },
    });
  });
}

async function bootstrap() {
  hydrateIcons(document);
  initStarfield();
  wireShellControls();

  // Apply persisted theme before rendering view
  try {
    const res = await api.getSettings();
    applyTheme(res.settings.theme);
  } catch {
    applyTheme("cosmic");
  }

  window.addEventListener("hashchange", renderCurrentRoute);
  if (!window.location.hash) {
    window.location.hash = "#dashboard";
  } else {
    await renderCurrentRoute();
  }
}

bootstrap();
