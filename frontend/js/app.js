/**
 * Placement Pulse main SPA entry, authentication shell, sidebar navigation (13 sections), and state orchestration.
 */

import { apiRequest, escapeHtml, getStoredToken, setStoredToken, showToast } from "./api.js";
import {
  openConnectPlatformModal,
  renderDashboardView,
  renderPlatformsView,
  renderProfileView,
} from "./views_core.js";
import {
  renderAptitudeView,
  renderDsaView,
  renderGoalsView,
  renderInterviewsView,
  renderProjectsView,
} from "./views_prep.js";
import {
  renderAnalyticsView,
  renderJobReadinessView,
  renderLearnGrowView,
  renderRescueView,
  renderWebsiteRecsView,
} from "./views_career.js";

const NAV_GROUPS = [
  {
    label: "Overview",
    items: [
      { id: "dashboard", label: "Dashboard", icon: "◈" },
      { id: "profile", label: "My Profile", icon: "◎" },
      { id: "platforms", label: "Connected Platforms", icon: "⇄" },
    ],
  },
  {
    label: "Preparation Modules",
    items: [
      { id: "dsa", label: "DSA & Coding", icon: "</>" },
      { id: "aptitude", label: "Aptitude", icon: "∑" },
      { id: "interviews", label: "Mock Interviews", icon: "◉" },
      { id: "projects", label: "Projects & Skills", icon: "▣" },
      { id: "goals", label: "Goals & Planner", icon: "✓" },
    ],
  },
  {
    label: "AI Guidance & Analytics",
    items: [
      { id: "analytics", label: "Analytics", icon: "◔" },
      { id: "rescue", label: "Placement Rescue", icon: "⚡" },
      { id: "job-readiness", label: "Job Readiness", icon: "★" },
      { id: "website-recs", label: "Website Recommendations", icon: "↗" },
      { id: "learn-grow", label: "Learn & Grow", icon: "✦" },
    ],
  },
];

let appState = null;
let currentView = localStorage.getItem("pp_active_view") || "dashboard";
let currentTheme = localStorage.getItem("pp_theme") || "light";
document.documentElement.setAttribute("data-theme", currentTheme);

function getViewMeta(viewId) {
  for (const g of NAV_GROUPS) {
    const found = g.items.find((i) => i.id === viewId);
    if (found) return found;
  }
  return NAV_GROUPS[0].items[0];
}

function renderAuthScreen() {
  const root = document.getElementById("app-root");
  if (!root) return;
  root.innerHTML = `
    <div class="auth-shell">
      <div class="auth-hero">
        <div>
          <div class="auth-brand">
            <div class="brand-mark">PP</div>
            <div>
              <div style="font-weight:800;font-size:1.15rem;">PLACEMENT PULSE</div>
              <div style="font-size:0.75rem;color:#94a3b8;">AI Career Readiness Ecosystem</div>
            </div>
          </div>
          <h1>One Platform.<br/>Every Resource.<br/>Your Path to Placement.</h1>
          <span class="auth-tagline">ONE PLATFORM. EVERY RESOURCE. YOUR PATH TO PLACEMENT.</span>
          <p style="color:#cbd5e1;max-width:500px;font-size:0.95rem;">
            Connect your coding, aptitude, mock interview, project hosting, and MOOC portals into one intelligent readiness engine that detects skill gaps and maps your fastest route to an offer.
          </p>
          <div class="auth-features">
            <div class="auth-feature-item"><strong>Universal Platform Sync</strong><span>Connect LeetCode, Codeforces, GitHub, IndiaBIX, NPTEL, SWAYAM & custom sites.</span></div>
            <div class="auth-feature-item"><strong>Dynamic DSA Tracker</strong><span>15+ taxonomy categories with cross-platform deduplication & weak-topic detection.</span></div>
            <div class="auth-feature-item"><strong>AI Rescue & Mock Rounds</strong><span>7-day recovery plans, AI interview evaluation, and role-based project feedback.</span></div>
            <div class="auth-feature-item"><strong>Learn & Grow Discovery</strong><span>Tailored NPTEL, SWAYAM, Coursera & cloud courses explained per skill gap.</span></div>
          </div>
        </div>
        <div style="font-size:0.78rem;color:#94a3b8;">Hackathon Prototype · Persistent Backend API · Role-Dynamic AI Engine</div>
      </div>

      <div class="auth-panel">
        <div class="auth-card">
          <div class="auth-tabs">
            <button class="auth-tab active" id="tab-login">Sign In</button>
            <button class="auth-tab" id="tab-register">Create Account</button>
          </div>

          <form id="login-form">
            <div class="form-group">
              <label class="form-label" for="login-email">Email</label>
              <input id="login-email" type="email" class="input" value="aarav.sharma@college.edu" required />
            </div>
            <div class="form-group">
              <label class="form-label" for="login-pass">Password</label>
              <input id="login-pass" type="password" class="input" value="demo1234" required />
            </div>
            <button type="submit" class="btn btn-primary" style="width:100%;margin-top:4px;">Sign In to Dashboard</button>
          </form>

          <form id="register-form" style="display:none;">
            <div class="form-group">
              <label class="form-label" for="reg-name">Full Name</label>
              <input id="reg-name" class="input" placeholder="Rohan Verma" required />
            </div>
            <div class="form-group">
              <label class="form-label" for="reg-email">College / Personal Email</label>
              <input id="reg-email" type="email" class="input" placeholder="rohan@college.edu" required />
            </div>
            <div class="grid-2" style="gap:10px;">
              <div class="form-group">
                <label class="form-label" for="reg-dept">Department</label>
                <input id="reg-dept" class="input" value="Computer Science" />
              </div>
              <div class="form-group">
                <label class="form-label" for="reg-role">Target Role</label>
                <select id="reg-role" class="input">
                  <option>Software Developer</option>
                  <option>Full Stack Developer</option>
                  <option>Backend Developer</option>
                  <option>Frontend Developer</option>
                  <option>Data Analyst</option>
                  <option>Data Scientist</option>
                  <option>AI/ML Engineer</option>
                  <option>Cybersecurity Analyst</option>
                  <option>Cloud Engineer</option>
                  <option>DevOps Engineer</option>
                </select>
              </div>
            </div>
            <div class="form-group">
              <label class="form-label" for="reg-pass">Password (min 6 chars)</label>
              <input id="reg-pass" type="password" class="input" minlength="6" required />
            </div>
            <button type="submit" class="btn btn-primary" style="width:100%;">Create Placement Pulse Account</button>
          </form>

          <div style="margin-top:18px;padding-top:16px;border-top:1px solid var(--border);">
            <div style="font-size:0.78rem;font-weight:700;color:var(--text-soft);text-transform:uppercase;margin-bottom:8px;">Instant Demo Profiles</div>
            <div class="grid-2" style="gap:8px;">
              <button class="btn btn-sm" id="demo-aarav-btn">Aarav (Backend Dev)</button>
              <button class="btn btn-sm" id="demo-priya-btn">Priya (Data Analyst)</button>
            </div>
          </div>
        </div>
      </div>
    </div>
  `;

  const loginTab = document.getElementById("tab-login");
  const regTab = document.getElementById("tab-register");
  const loginForm = document.getElementById("login-form");
  const regForm = document.getElementById("register-form");

  loginTab?.addEventListener("click", () => {
    loginTab.classList.add("active");
    regTab?.classList.remove("active");
    if (loginForm) loginForm.style.display = "block";
    if (regForm) regForm.style.display = "none";
  });
  regTab?.addEventListener("click", () => {
    regTab.classList.add("active");
    loginTab?.classList.remove("active");
    if (regForm) regForm.style.display = "block";
    if (loginForm) loginForm.style.display = "none";
  });

  loginForm?.addEventListener("submit", async (e) => {
    e.preventDefault();
    try {
      const res = await apiRequest("/api/auth/login", {
        method: "POST",
        body: JSON.stringify({
          email: document.getElementById("login-email")?.value.trim(),
          password: document.getElementById("login-pass")?.value,
        }),
      });
      setStoredToken(res.token);
      appState = res.state;
      renderShell();
    } catch (err) {
      showToast(err.message, "error");
    }
  });

  regForm?.addEventListener("submit", async (e) => {
    e.preventDefault();
    try {
      const res = await apiRequest("/api/auth/register", {
        method: "POST",
        body: JSON.stringify({
          fullName: document.getElementById("reg-name")?.value.trim(),
          email: document.getElementById("reg-email")?.value.trim(),
          department: document.getElementById("reg-dept")?.value.trim(),
          targetJobRole: document.getElementById("reg-role")?.value,
          password: document.getElementById("reg-pass")?.value,
        }),
      });
      setStoredToken(res.token);
      appState = res.state;
      currentView = "dashboard";
      renderShell();
      showToast("Welcome to Placement Pulse!", "success");
    } catch (err) {
      showToast(err.message, "error");
    }
  });

  const launchDemo = async (profile) => {
    try {
      const res = await apiRequest("/api/auth/demo", {
        method: "POST",
        body: JSON.stringify({ profile }),
      });
      setStoredToken(res.token);
      appState = res.state;
      currentView = "dashboard";
      renderShell();
    } catch (err) {
      showToast(err.message, "error");
    }
  };
  document.getElementById("demo-aarav-btn")?.addEventListener("click", () => launchDemo("aarav"));
  document.getElementById("demo-priya-btn")?.addEventListener("click", () => launchDemo("priya"));
}

function renderActivePage(viewId) {
  const container = document.getElementById("page-view-container");
  if (!container || !appState) return;

  const helpers = {
    navigate: (target) => {
      currentView = target;
      localStorage.setItem("pp_active_view", target);
      renderShell();
    },
    onStateUpdate: (newState) => {
      appState = newState;
      renderShell();
    },
  };

  let viewObj;
  switch (viewId) {
    case "profile": viewObj = renderProfileView(appState, helpers); break;
    case "platforms": viewObj = renderPlatformsView(appState, helpers); break;
    case "dsa": viewObj = renderDsaView(appState, helpers); break;
    case "aptitude": viewObj = renderAptitudeView(appState, helpers); break;
    case "interviews": viewObj = renderInterviewsView(appState, helpers); break;
    case "projects": viewObj = renderProjectsView(appState, helpers); break;
    case "goals": viewObj = renderGoalsView(appState, helpers); break;
    case "analytics": viewObj = renderAnalyticsView(appState, helpers); break;
    case "rescue": viewObj = renderRescueView(appState, helpers); break;
    case "job-readiness": viewObj = renderJobReadinessView(appState, helpers); break;
    case "website-recs": viewObj = renderWebsiteRecsView(appState, helpers); break;
    case "learn-grow": viewObj = renderLearnGrowView(appState, helpers); break;
    case "dashboard":
    default:
      viewObj = renderDashboardView(appState, helpers);
      break;
  }

  container.innerHTML = viewObj.html;
  if (typeof viewObj.mount === "function") viewObj.mount();
}

function renderShell() {
  const root = document.getElementById("app-root");
  if (!root || !appState) return;
  const meta = getViewMeta(currentView);
  const p = appState.profile || {};

  root.innerHTML = `
    <div class="app-layout">
      <aside class="sidebar" id="app-sidebar">
        <div class="sidebar-header">
          <div class="row-wrap" style="gap:10px;">
            <div class="brand-mark" style="width:34px;height:34px;font-size:0.9rem;">PP</div>
            <div>
              <div class="sidebar-brand-title">PLACEMENT PULSE</div>
              <div class="sidebar-brand-sub">Path to Placement</div>
            </div>
          </div>
        </div>
        <nav class="sidebar-nav" aria-label="Main Navigation">
          ${NAV_GROUPS.map((grp) => `
            <div class="nav-group-label">${escapeHtml(grp.label)}</div>
            ${grp.items.map((item) => {
              let badge = "";
              if (item.id === "platforms") badge = `<span class="nav-badge">${(appState.connectedPlatforms || []).length}</span>`;
              if (item.id === "dsa") badge = `<span class="nav-badge">${appState.coding?.uniqueSolved || 0}</span>`;
              return `<button class="nav-item ${currentView === item.id ? "active" : ""}" data-view="${item.id}">
                <span class="nav-icon">${escapeHtml(item.icon)}</span>
                <span>${escapeHtml(item.label)}</span>
                ${badge}
              </button>`;
            }).join("")}
          `).join("")}
        </nav>
        <div class="sidebar-footer">
          <div style="font-weight:700;color:#fff;">${escapeHtml(p.fullName || "Student")}</div>
          <div style="color:#94a3b8;font-size:0.74rem;margin-bottom:8px;">${escapeHtml(p.targetJobRole || "Software Developer")} · ${escapeHtml(p.graduationYear || "")}</div>
          <button class="btn btn-sm" id="logout-btn" style="width:100%;background:rgba(255,255,255,0.08);color:#fff;border-color:rgba(255,255,255,0.16);">Sign Out</button>
        </div>
      </aside>

      <div class="main-area">
        <header class="topbar">
          <div class="topbar-left">
            <button class="btn btn-sm mobile-menu-btn" id="mobile-menu-toggle" aria-label="Toggle navigation">☰</button>
            <div>
              <h1 class="topbar-title">${escapeHtml(meta.label)}</h1>
              <p class="topbar-subtitle">ONE PLATFORM. EVERY RESOURCE. YOUR PATH TO PLACEMENT.</p>
            </div>
          </div>
          <div class="topbar-actions">
            <span class="badge badge-primary">Readiness: ${appState.dashboard?.readinessScore ?? 0}/100</span>
            <button class="btn btn-sm btn-primary" id="top-connect-btn">+ CONNECT NEW PLATFORM</button>
            <button class="btn btn-sm" id="theme-toggle-btn">${currentTheme === "dark" ? "Light Mode" : "Dark Mode"}</button>
          </div>
        </header>
        <main class="page-content" id="page-view-container"></main>
      </div>
    </div>
  `;

  document.querySelectorAll(".nav-item[data-view]").forEach((btn) => {
    btn.addEventListener("click", () => {
      currentView = btn.dataset.view;
      localStorage.setItem("pp_active_view", currentView);
      document.getElementById("app-sidebar")?.classList.remove("open");
      renderShell();
    });
  });

  document.getElementById("mobile-menu-toggle")?.addEventListener("click", () => {
    document.getElementById("app-sidebar")?.classList.toggle("open");
  });

  document.getElementById("top-connect-btn")?.addEventListener("click", () => {
    openConnectPlatformModal(appState, (newState) => {
      appState = newState;
      renderShell();
    });
  });

  document.getElementById("theme-toggle-btn")?.addEventListener("click", () => {
    currentTheme = currentTheme === "dark" ? "light" : "dark";
    localStorage.setItem("pp_theme", currentTheme);
    document.documentElement.setAttribute("data-theme", currentTheme);
    renderShell();
  });

  document.getElementById("logout-btn")?.addEventListener("click", async () => {
    try { await apiRequest("/api/auth/logout", { method: "POST", body: "{}" }); } catch {}
    setStoredToken("");
    appState = null;
    renderAuthScreen();
  });

  renderActivePage(currentView);
}

async function boot() {
  if (!getStoredToken()) {
    renderAuthScreen();
    return;
  }
  try {
    appState = await apiRequest("/api/state");
    renderShell();
  } catch {
    setStoredToken("");
    renderAuthScreen();
  }
}

boot();
