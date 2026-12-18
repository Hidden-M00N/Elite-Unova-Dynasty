/**
 * Views 1-3: Dashboard, My Profile, Connected Platforms (+ Universal Connect Wizard).
 */

import { apiRequest, closeModal, escapeHtml, openModal, showToast } from "./api.js";
import { renderHorizontalBars, renderLineTrendChart, renderReadinessGauge } from "./charts.js";
import { renderPlatformLogo } from "./logos.js";

export function statusBadgeClass(status) {
  switch (status) {
    case "Connected": return "badge-success";
    case "Connected (Demo)": return "badge-info";
    case "Manual Data Required": return "badge-warning";
    case "Sync Failed": return "badge-danger";
    default: return "badge-neutral";
  }
}

export function openConnectPlatformModal(state, onStateUpdate, prefillUrl = "") {
  const categories = state.catalogs?.platformCategories || [
    "Coding Platforms",
    "Aptitude Platforms",
    "Mock Interview Platforms",
    "Project Hosting Platforms",
    "Learning Platforms",
    "Skill Assessment Platforms",
  ];

  openModal(
    `<div>
      <div class="card-header">
        <div>
          <h3 class="card-title">Connect New Platform</h3>
          <p class="card-sub">Connect any coding, aptitude, interview, project, or learning website.</p>
        </div>
        <button class="btn btn-sm" id="close-connect-modal">Close</button>
      </div>
      <div id="connect-step-1">
        <div class="form-group">
          <label class="form-label">Quick Presets (or enter any custom website URL below)</label>
          <div class="row-wrap">
            ${[
              ["LeetCode", "https://leetcode.com"],
              ["Codeforces", "https://codeforces.com"],
              ["GitHub", "https://github.com"],
              ["IndiaBIX", "https://www.indiabix.com"],
              ["Pramp", "https://www.pramp.com"],
              ["Coursera", "https://www.coursera.org"],
            ].map(([lbl, u]) => `<button type="button" class="btn btn-sm quick-url-btn" data-url="${u}">${lbl}</button>`).join("")}
          </div>
        </div>
        <div class="form-group">
          <label class="form-label" for="conn-url-input">Website URL</label>
          <input id="conn-url-input" class="input" placeholder="e.g. https://leetcode.com or https://myprepportal.com" value="${escapeHtml(prefillUrl)}" />
        </div>
        <div class="row-wrap" style="justify-content:flex-end;">
          <button type="button" class="btn" id="cancel-step-1">Cancel</button>
          <button type="button" class="btn btn-primary" id="identify-url-btn">Identify Website & Continue</button>
        </div>
      </div>
      <div id="connect-step-2" style="display:none;"></div>
    </div>`,
    () => {
      document.getElementById("close-connect-modal")?.addEventListener("click", closeModal);
      document.getElementById("cancel-step-1")?.addEventListener("click", closeModal);
      document.querySelectorAll(".quick-url-btn").forEach((btn) => {
        btn.addEventListener("click", () => {
          const inp = document.getElementById("conn-url-input");
          if (inp) inp.value = btn.dataset.url || "";
        });
      });

      document.getElementById("identify-url-btn")?.addEventListener("click", async () => {
        const url = document.getElementById("conn-url-input")?.value.trim();
        if (!url) return showToast("Please enter a website URL.", "error");
        try {
          const detected = await apiRequest("/api/platforms/identify", {
            method: "POST",
            body: JSON.stringify({ url }),
          });
          const step1 = document.getElementById("connect-step-1");
          const step2 = document.getElementById("connect-step-2");
          if (!step1 || !step2) return;
          step1.style.display = "none";
          step2.style.display = "block";
          step2.innerHTML = `
            <div class="card" style="background:var(--bg-subtle);margin-bottom:14px;">
              <div class="row-wrap" style="align-items:center;">
                ${renderPlatformLogo(detected.logoKey, detected.name)}
                <div>
                  <div style="font-weight:700;">${escapeHtml(detected.name)} <span class="badge ${detected.recognized ? "badge-success" : "badge-neutral"}">${detected.recognized ? "Recognised Platform" : "Custom Website"}</span></div>
                  <div style="font-size:0.78rem;color:var(--text-soft);">${escapeHtml(detected.domain)} · ${escapeHtml(detected.oauthLabel)}</div>
                </div>
              </div>
            </div>

            <div class="grid-2">
              <div class="form-group">
                <label class="form-label" for="conn-name-input">Platform Name</label>
                <input id="conn-name-input" class="input" value="${escapeHtml(detected.name)}" />
              </div>
              <div class="form-group">
                <label class="form-label" for="conn-cat-input">Category</label>
                <select id="conn-cat-input" class="input">
                  ${categories.map((c) => `<option value="${escapeHtml(c)}" ${c === detected.suggestedCategory ? "selected" : ""}>${escapeHtml(c)}</option>`).join("")}
                  <option value="Other Preparation Websites">Other Preparation Websites</option>
                </select>
              </div>
            </div>
            <div class="grid-2">
              <div class="form-group">
                <label class="form-label" for="conn-user-input">Username / Handle</label>
                <input id="conn-user-input" class="input" placeholder="e.g. aarav_codes" value="${escapeHtml(state.profile?.email?.split("@")[0] || "")}" />
              </div>
              <div class="form-group">
                <label class="form-label" for="conn-prof-url">Profile URL (optional)</label>
                <input id="conn-prof-url" class="input" value="${escapeHtml(detected.cleanedUrl)}" />
              </div>
            </div>

            <div class="card" style="border-color:var(--primary);background:var(--primary-soft);margin-bottom:14px;">
              <div style="font-weight:700;margin-bottom:6px;">Authorisation & Consent Screen</div>
              <p style="font-size:0.84rem;margin:0 0 8px;">
                <strong>PLACEMENT PULSE wants permission to access your preparation information from ${escapeHtml(detected.name)}.</strong>
              </p>
              <div style="font-size:0.8rem;color:var(--text-muted);margin-bottom:8px;">Minimum requested permissions:</div>
              <ul style="margin:0 0 10px 18px;padding:0;font-size:0.8rem;">
                ${(detected.requestedPermissions || []).map((p) => `<li>${escapeHtml(p)}</li>`).join("")}
              </ul>
              <div style="font-size:0.76rem;color:var(--text-soft);margin-bottom:10px;">
                Security Guarantee: Placement Pulse never asks for external website passwords or session cookies. Unsupported OAuth integrations clearly use Demo Connection or Manual Import.
              </div>
              <div class="form-group" style="margin-bottom:0;">
                <label class="form-label" for="conn-auth-mode">Connection Mode</label>
                <select id="conn-auth-mode" class="input">
                  ${detected.supportsPublicApi ? `<option value="public_api">Official Public Read-Only API (Live)</option>` : ""}
                  <option value="demo" ${!detected.supportsPublicApi ? "selected" : ""}>Demo Connection (Clearly Labelled Simulated Sync)</option>
                  <option value="manual">Manual Data Import (CSV / JSON / Manual Entry)</option>
                </select>
              </div>
            </div>

            <div class="row-wrap" style="justify-content:space-between;">
              <button type="button" class="btn" id="back-step-1">Back</button>
              <div class="row-wrap">
                <button type="button" class="btn" id="cancel-step-2">Cancel Connection</button>
                <button type="button" class="btn btn-primary" id="authorise-conn-btn">Authorise Access</button>
              </div>
            </div>
          `;

          document.getElementById("back-step-1")?.addEventListener("click", () => {
            step2.style.display = "none";
            step1.style.display = "block";
          });
          document.getElementById("cancel-step-2")?.addEventListener("click", closeModal);
          document.getElementById("authorise-conn-btn")?.addEventListener("click", async () => {
            const btn = document.getElementById("authorise-conn-btn");
            if (btn) btn.disabled = true;
            try {
              const payload = {
                url,
                name: document.getElementById("conn-name-input")?.value.trim(),
                category: document.getElementById("conn-cat-input")?.value,
                username: document.getElementById("conn-user-input")?.value.trim(),
                profileUrl: document.getElementById("conn-prof-url")?.value.trim(),
                authMode: document.getElementById("conn-auth-mode")?.value,
              };
              const res = await apiRequest("/api/platforms/connect", {
                method: "POST",
                body: JSON.stringify(payload),
              });
              closeModal();
              onStateUpdate(res.state);
              showToast(`Connected ${payload.name} (${res.connection.status})`, "success");
            } catch (err) {
              showToast(err.message, "error");
              if (btn) btn.disabled = false;
            }
          });
        } catch (err) {
          showToast(err.message, "error");
        }
      });
    }
  );
}

export function renderDashboardView(state, { navigate, onStateUpdate }) {
  const d = state.dashboard;
  const p = state.profile;
  const comps = d.componentScores;
  const platforms = state.connectedPlatforms || [];
  const categories = state.catalogs?.platformCategories || [];

  const grouped = {};
  categories.forEach((c) => { grouped[c] = []; });
  platforms.forEach((c) => {
    const cat = grouped[c.category] ? c.category : "Learning Platforms";
    grouped[cat].push(c);
  });

  const html = `
    <div class="stack-lg">
      ${state.user?.isDemoAccount ? `
        <div class="demo-banner">
          <div>
            <strong>Demonstration Profile Active (${escapeHtml(p.fullName)} · ${escapeHtml(p.targetJobRole)}):</strong>
            Statistics marked <em>Demo</em> represent sample platform syncs. Edit your profile or connect real handles anytime.
          </div>
          <button class="btn btn-sm" data-nav="profile">Edit Profile / Role</button>
        </div>
      ` : ""}

      <!-- Overall Preparation Hero -->
      <div class="grid-3">
        <div class="card" style="display:flex;align-items:center;gap:18px;">
          ${renderReadinessGauge(d.readinessScore)}
          <div>
            <span class="badge ${d.readinessScore >= 75 ? "badge-success" : d.readinessScore >= 55 ? "badge-primary" : "badge-warning"}">${escapeHtml(d.statusLabel)}</span>
            <h3 style="margin:6px 0 4px;font-size:1.1rem;">Overall Preparation</h3>
            <p style="margin:0;font-size:0.82rem;color:var(--text-soft);">
              Target: <strong>${escapeHtml(p.targetJobRole)}</strong><br/>
              Streak: <strong>${d.streakDays} day(s)</strong> · Connected: <strong>${platforms.length}</strong>
            </p>
          </div>
        </div>

        <div class="card">
          <div class="card-header" style="margin-bottom:8px;">
            <div>
              <h3 class="card-title">Readiness Breakdown</h3>
              <p class="card-sub">Live weighted placement pillars</p>
            </div>
          </div>
          ${renderHorizontalBars([
            { label: "Target Role Skills", value: comps.roleReadiness, color: "#4f46e5" },
            { label: "DSA & Coding", value: comps.coding, color: "#0d9488" },
            { label: "Projects & Applied Tech", value: comps.projects, color: "#0284c7" },
            { label: "Aptitude", value: comps.aptitude, color: "#d97706" },
            { label: "Mock Interviews", value: comps.interviews, color: "#9333ea" },
          ])}
        </div>

        <div class="card">
          <div class="card-header" style="margin-bottom:8px;">
            <div>
              <h3 class="card-title">Daily & Weekly Progress</h3>
              <p class="card-sub">Consistent goal execution</p>
            </div>
            <button class="btn btn-sm" data-nav="goals">Planner</button>
          </div>
          <div class="stack-sm">
            <div>
              <div style="display:flex;justify-content:space-between;font-size:0.82rem;"><span>Daily Tasks</span><strong>${d.dailyProgress}%</strong></div>
              <div class="progress-track"><div class="progress-fill" style="width:${d.dailyProgress}%;background:var(--success);"></div></div>
            </div>
            <div>
              <div style="display:flex;justify-content:space-between;font-size:0.82rem;"><span>Weekly Targets</span><strong>${d.weeklyProgress}%</strong></div>
              <div class="progress-track"><div class="progress-fill" style="width:${d.weeklyProgress}%;"></div></div>
            </div>
            <div>
              <div style="display:flex;justify-content:space-between;font-size:0.82rem;"><span>All Goals Completion</span><strong>${d.overallGoalCompletion}%</strong></div>
              <div class="progress-track"><div class="progress-fill" style="width:${d.overallGoalCompletion}%;background:#0284c7;"></div></div>
            </div>
            <div style="margin-top:6px;">
              <button class="btn btn-primary btn-sm" data-nav="rescue" style="width:100%;">Open Placement Rescue Mode</button>
            </div>
          </div>
        </div>
      </div>

      <!-- Strong, Weak, Missing & Next Steps -->
      <div class="grid-4">
        <div class="card">
          <h4 class="card-title" style="color:var(--success);margin-bottom:10px;">Strong Areas</h4>
          ${d.strongAreas.length
            ? `<ul style="margin:0;padding-left:18px;font-size:0.84rem;" class="stack-sm">${d.strongAreas.map((s) => `<li>${escapeHtml(s)}</li>`).join("")}</ul>`
            : `<p style="font-size:0.84rem;color:var(--text-soft);">Solve problems or log skills to surface strong areas.</p>`}
        </div>
        <div class="card">
          <h4 class="card-title" style="color:var(--danger);margin-bottom:10px;">Weak Areas</h4>
          ${d.weakAreas.length
            ? `<ul style="margin:0;padding-left:18px;font-size:0.84rem;" class="stack-sm">${d.weakAreas.map((s) => `<li>${escapeHtml(s)}</li>`).join("")}</ul>`
            : `<p style="font-size:0.84rem;color:var(--text-soft);">No critical weak areas flagged right now.</p>`}
        </div>
        <div class="card">
          <h4 class="card-title" style="color:var(--warning);margin-bottom:10px;">Missing Skills (${escapeHtml(p.targetJobRole)})</h4>
          ${d.missingSkills.length
            ? `<div class="row-wrap">${d.missingSkills.map((m) => `<span class="badge badge-warning">${escapeHtml(m)}</span>`).join("")}</div>`
            : `<p style="font-size:0.84rem;color:var(--success);">All required role skills are covered on your profile!</p>`}
        </div>
        <div class="card">
          <h4 class="card-title" style="color:var(--primary);margin-bottom:10px;">Recommended Next Steps</h4>
          <ol style="margin:0;padding-left:18px;font-size:0.83rem;" class="stack-sm">
            ${d.recommendedNextSteps.map((n) => `<li>${escapeHtml(n)}</li>`).join("")}
          </ol>
        </div>
      </div>

      <!-- RECOMMENDED FOR YOU -->
      <div class="card">
        <div class="card-header">
          <div>
            <h3 class="card-title">RECOMMENDED FOR YOU</h3>
            <p class="card-sub">Personalised actions based on your target role (${escapeHtml(p.targetJobRole)}), weak topics, and skill gaps</p>
          </div>
          <div class="row-wrap">
            <button class="btn btn-sm" data-nav="website-recs">All Website Recs</button>
            <button class="btn btn-sm btn-primary" data-nav="learn-grow">Learn & Grow Courses</button>
          </div>
        </div>
        <div class="grid-3">
          ${(d.recommendedForYou || []).map((rec) => `
            <div class="card card-hover" style="background:var(--bg-subtle);display:flex;flex-direction:column;justify-content:space-between;gap:10px;">
              <div>
                <span class="badge badge-primary">${escapeHtml(rec.type)}</span>
                <h4 style="margin:8px 0 6px;font-size:0.96rem;">${escapeHtml(rec.title)}</h4>
                <div class="why-box"><strong>Why:</strong> ${escapeHtml(rec.why)}</div>
              </div>
              <div class="row-wrap" style="justify-content:space-between;">
                <button class="btn btn-sm btn-primary" data-nav="${escapeHtml(rec.targetView)}">${escapeHtml(rec.ctaLabel)}</button>
                <div class="row-wrap" style="gap:4px;">
                  <button class="btn btn-sm dash-fb-btn" data-id="${escapeHtml(rec.id)}" data-fb="Helpful" title="Helpful">Helpful</button>
                  <button class="btn btn-sm dash-fb-btn" data-id="${escapeHtml(rec.id)}" data-fb="Not Relevant" title="Hide">Dismiss</button>
                </div>
              </div>
            </div>
          `).join("")}
        </div>
      </div>

      <!-- MY CONNECTED PLATFORMS -->
      <div class="card">
        <div class="card-header">
          <div>
            <h3 class="card-title">MY CONNECTED PLATFORMS</h3>
            <p class="card-sub">Grouped across all 6 preparation categories (${platforms.length} connected)</p>
          </div>
          <div class="row-wrap">
            <button class="btn btn-sm" data-nav="platforms">Manage All</button>
            <button class="btn btn-sm btn-primary" id="dash-connect-btn">+ CONNECT NEW PLATFORM</button>
          </div>
        </div>
        <div class="stack-md">
          ${categories.map((cat) => {
            const items = grouped[cat] || [];
            return `
              <div style="border:1px solid var(--border);border-radius:12px;padding:14px;">
                <div style="display:flex;align-items:center;justify-content:space-between;margin-bottom:10px;">
                  <strong style="font-size:0.92rem;">${escapeHtml(cat)}</strong>
                  <span class="badge badge-neutral">${items.length} connected</span>
                </div>
                ${items.length ? `
                  <div class="grid-3">
                    ${items.map((c) => `
                      <div class="card" style="padding:14px;background:var(--bg-subtle);">
                        <div class="row-wrap" style="justify-content:space-between;align-items:flex-start;">
                          <div class="row-wrap">
                            ${renderPlatformLogo(c.logoKey, c.name)}
                            <div>
                              <div style="font-weight:700;font-size:0.92rem;">${escapeHtml(c.name)}</div>
                              <div style="font-size:0.76rem;color:var(--text-soft);">@${escapeHtml(c.username || "student")}</div>
                            </div>
                          </div>
                          <span class="badge ${statusBadgeClass(c.status)}">${escapeHtml(c.status)}</span>
                        </div>
                        <div style="font-size:0.75rem;color:var(--text-soft);margin:10px 0;">
                          Category: ${escapeHtml(c.category)}<br/>
                          Last Sync: ${c.lastSync ? escapeHtml(c.lastSync.replace("T", " ")) : "Never"}
                        </div>
                        <div class="row-wrap">
                          <a class="btn btn-sm" href="${escapeHtml(c.profileUrl || c.url)}" target="_blank" rel="noopener noreferrer">View Profile</a>
                          <a class="btn btn-sm" href="${escapeHtml(c.url)}" target="_blank" rel="noopener noreferrer">Visit Website</a>
                        </div>
                      </div>
                    `).join("")}
                  </div>
                ` : `<div style="font-size:0.82rem;color:var(--text-soft);">No platforms connected in ${escapeHtml(cat)} yet.</div>`}
              </div>
            `;
          }).join("")}
        </div>
      </div>

      <!-- Recent Activity & Readiness Trend -->
      <div class="grid-2">
        <div class="card">
          <div class="card-header">
            <div><h3 class="card-title">Readiness Score Trend</h3><p class="card-sub">Weekly trajectory across preparation milestones</p></div>
            <button class="btn btn-sm" data-nav="analytics">Full Analytics</button>
          </div>
          ${renderLineTrendChart(state.readinessHistory, [
            { key: "score", label: "Overall Readiness", color: "#4f46e5" },
            { key: "coding", label: "Coding", color: "#0d9488" },
          ])}
        </div>
        <div class="card">
          <div class="card-header">
            <div><h3 class="card-title">Recent Activities</h3><p class="card-sub">Latest syncs, practice logs & evaluations</p></div>
          </div>
          <div class="stack-sm">
            ${(d.recentActivities || []).map((act) => `
              <div style="display:flex;justify-content:space-between;gap:12px;padding:8px 0;border-bottom:1px solid var(--border);font-size:0.84rem;">
                <div>
                  <div style="font-weight:600;">${escapeHtml(act.title)}</div>
                  <div style="font-size:0.77rem;color:var(--text-soft);">${escapeHtml(act.detail)}</div>
                </div>
                <span style="font-size:0.74rem;color:var(--text-soft);white-space:nowrap;">${escapeHtml((act.timestamp || "").replace("T", " ").slice(0, 16))}</span>
              </div>
            `).join("")}
          </div>
        </div>
      </div>
    </div>
  `;

  return {
    html,
    mount() {
      document.querySelectorAll("[data-nav]").forEach((el) => {
        el.addEventListener("click", () => navigate(el.dataset.nav));
      });
      document.getElementById("dash-connect-btn")?.addEventListener("click", () => openConnectPlatformModal(state, onStateUpdate));
      document.querySelectorAll(".dash-fb-btn").forEach((btn) => {
        btn.addEventListener("click", async () => {
          try {
            const res = await apiRequest("/api/recommendations/feedback", {
              method: "POST",
              body: JSON.stringify({ id: btn.dataset.id, feedback: btn.dataset.fb }),
            });
            onStateUpdate(res.state);
            showToast(`Feedback recorded: ${btn.dataset.fb}`, "success");
          } catch (e) {
            showToast(e.message, "error");
          }
        });
      });
    },
  };
}

export function renderProfileView(state, { onStateUpdate }) {
  const p = state.profile;
  const roles = state.catalogs?.roles || [];
  const skills = p.existingTechnicalSkills || [];

  const html = `
    <div class="stack-lg">
      <div class="card">
        <div class="card-header">
          <div>
            <h3 class="card-title">Student Profile & Career Preferences</h3>
            <p class="card-sub">Changing your Target Job Role or Skills dynamically updates every recommendation, skill gap, and rescue plan.</p>
          </div>
        </div>
        <form id="profile-form" class="stack-md">
          <div class="grid-3">
            <div class="form-group">
              <label class="form-label" for="prof-name">Full Name</label>
              <input id="prof-name" class="input" value="${escapeHtml(p.fullName)}" required />
            </div>
            <div class="form-group">
              <label class="form-label" for="prof-email">Email</label>
              <input id="prof-email" type="email" class="input" value="${escapeHtml(p.email)}" required />
            </div>
            <div class="form-group">
              <label class="form-label" for="prof-college">College</label>
              <input id="prof-college" class="input" value="${escapeHtml(p.college)}" />
            </div>
            <div class="form-group">
              <label class="form-label" for="prof-degree">Degree</label>
              <input id="prof-degree" class="input" value="${escapeHtml(p.degree)}" />
            </div>
            <div class="form-group">
              <label class="form-label" for="prof-dept">Department</label>
              <input id="prof-dept" class="input" value="${escapeHtml(p.department)}" />
            </div>
            <div class="form-group">
              <label class="form-label" for="prof-grad">Graduation Year</label>
              <input id="prof-grad" type="number" class="input" value="${escapeHtml(p.graduationYear)}" />
            </div>
            <div class="form-group">
              <label class="form-label" for="prof-year">Current Academic Year</label>
              <input id="prof-year" class="input" value="${escapeHtml(p.currentAcademicYear)}" />
            </div>
            <div class="form-group">
              <label class="form-label" for="prof-role">Target Job Role (Key Recommendation Input)</label>
              <select id="prof-role" class="input">
                ${roles.map((r) => `<option value="${escapeHtml(r)}" ${r === p.targetJobRole ? "selected" : ""}>${escapeHtml(r)}</option>`).join("")}
              </select>
            </div>
            <div class="form-group">
              <label class="form-label" for="prof-companies">Preferred Companies (comma-separated)</label>
              <input id="prof-companies" class="input" value="${escapeHtml((p.preferredCompanies || []).join(", "))}" />
            </div>
          </div>

          <div class="form-group">
            <label class="form-label" for="prof-goals">Career Goals</label>
            <textarea id="prof-goals" class="input" rows="2">${escapeHtml(p.careerGoals)}</textarea>
          </div>

          <div class="grid-3">
            <div class="form-group">
              <label class="form-label" for="prof-interests">Technical Interests (comma-separated)</label>
              <input id="prof-interests" class="input" value="${escapeHtml((p.technicalInterests || []).join(", "))}" />
            </div>
            <div class="form-group">
              <label class="form-label" for="prof-langs">Programming Languages (comma-separated)</label>
              <input id="prof-langs" class="input" value="${escapeHtml((p.programmingLanguages || []).join(", "))}" />
            </div>
            <div class="form-group">
              <label class="form-label" for="prof-methods">Preferred Learning Methods (comma-separated)</label>
              <input id="prof-methods" class="input" value="${escapeHtml((p.preferredLearningMethods || []).join(", "))}" />
            </div>
          </div>

          <div class="card" style="background:var(--bg-subtle);">
            <div class="card-header">
              <div>
                <h4 class="card-title">Existing Technical Skills & Self-Assessed Proficiency</h4>
                <p class="card-sub">Adjust levels or add new skills to refine Role Skill Gap Analysis</p>
              </div>
              <div class="row-wrap">
                <input id="new-skill-name" class="input" style="width:180px;" placeholder="Add skill (e.g. React)" />
                <input id="new-skill-lvl" type="number" min="10" max="100" value="60" class="input" style="width:80px;" />
                <button type="button" class="btn btn-sm" id="add-skill-btn">+ Add Skill</button>
              </div>
            </div>
            <div id="skills-editor-grid" class="grid-3">
              ${skills.map((s, idx) => `
                <div class="card" style="padding:12px;">
                  <div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:6px;">
                    <strong style="font-size:0.86rem;">${escapeHtml(s.name)}</strong>
                    <button type="button" class="btn btn-sm btn-danger-outline remove-skill-btn" data-idx="${idx}">×</button>
                  </div>
                  <div style="display:flex;align-items:center;gap:8px;">
                    <input type="range" min="0" max="100" value="${s.level}" class="skill-range-inp" data-idx="${idx}" style="flex:1;" />
                    <span class="skill-val-lbl" style="font-size:0.8rem;font-weight:700;width:36px;">${s.level}%</span>
                  </div>
                </div>
              `).join("")}
            </div>
          </div>

          <div class="row-wrap" style="justify-content:flex-end;">
            <button type="submit" class="btn btn-primary">Save Profile & Recalculate Recommendations</button>
          </div>
        </form>
      </div>
    </div>
  `;

  return {
    html,
    mount() {
      let editableSkills = skills.map((s) => ({ ...s }));

      const rebindSkillInputs = () => {
        const grid = document.getElementById("skills-editor-grid");
        if (!grid) return;
        grid.innerHTML = editableSkills.map((s, idx) => `
          <div class="card" style="padding:12px;">
            <div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:6px;">
              <strong style="font-size:0.86rem;">${escapeHtml(s.name)}</strong>
              <button type="button" class="btn btn-sm btn-danger-outline remove-skill-btn" data-idx="${idx}">×</button>
            </div>
            <div style="display:flex;align-items:center;gap:8px;">
              <input type="range" min="0" max="100" value="${s.level}" class="skill-range-inp" data-idx="${idx}" style="flex:1;" />
              <span class="skill-val-lbl" style="font-size:0.8rem;font-weight:700;width:36px;">${s.level}%</span>
            </div>
          </div>
        `).join("");

        grid.querySelectorAll(".skill-range-inp").forEach((inp) => {
          inp.addEventListener("input", () => {
            const idx = Number(inp.dataset.idx);
            editableSkills[idx].level = Number(inp.value);
            const lbl = inp.parentElement?.querySelector(".skill-val-lbl");
            if (lbl) lbl.textContent = `${inp.value}%`;
          });
        });
        grid.querySelectorAll(".remove-skill-btn").forEach((btn) => {
          btn.addEventListener("click", () => {
            editableSkills.splice(Number(btn.dataset.idx), 1);
            rebindSkillInputs();
          });
        });
      };

      rebindSkillInputs();

      document.getElementById("add-skill-btn")?.addEventListener("click", () => {
        const name = document.getElementById("new-skill-name")?.value.trim();
        const lvl = Number(document.getElementById("new-skill-lvl")?.value || 60);
        if (!name) return showToast("Enter a skill name.", "error");
        editableSkills.push({ name, level: Math.max(0, Math.min(100, lvl)) });
        document.getElementById("new-skill-name").value = "";
        rebindSkillInputs();
      });

      document.getElementById("profile-form")?.addEventListener("submit", async (e) => {
        e.preventDefault();
        const splitCsv = (id) => (document.getElementById(id)?.value || "").split(",").map((s) => s.trim()).filter(Boolean);
        try {
          const res = await apiRequest("/api/profile", {
            method: "PUT",
            body: JSON.stringify({
              fullName: document.getElementById("prof-name")?.value.trim(),
              email: document.getElementById("prof-email")?.value.trim(),
              college: document.getElementById("prof-college")?.value.trim(),
              degree: document.getElementById("prof-degree")?.value.trim(),
              department: document.getElementById("prof-dept")?.value.trim(),
              graduationYear: Number(document.getElementById("prof-grad")?.value || 2027),
              currentAcademicYear: document.getElementById("prof-year")?.value.trim(),
              targetJobRole: document.getElementById("prof-role")?.value,
              preferredCompanies: splitCsv("prof-companies"),
              careerGoals: document.getElementById("prof-goals")?.value.trim(),
              technicalInterests: splitCsv("prof-interests"),
              programmingLanguages: splitCsv("prof-langs"),
              preferredLearningMethods: splitCsv("prof-methods"),
              existingTechnicalSkills: editableSkills,
            }),
          });
          onStateUpdate(res.state);
          showToast("Profile updated! Recommendations & Readiness recalculated.", "success");
        } catch (err) {
          showToast(err.message, "error");
        }
      });
    },
  };
}

export function renderPlatformsView(state, { onStateUpdate }) {
  const platforms = state.connectedPlatforms || [];

  const html = `
    <div class="stack-lg">
      <div class="card">
        <div class="card-header">
          <div>
            <h3 class="card-title">Connected Platforms & Universal Integration Hub</h3>
            <p class="card-sub">Authorise public APIs, manage clearly labelled demo syncs, or import manual CSV/JSON logs.</p>
          </div>
          <button class="btn btn-primary" id="plat-connect-new">+ CONNECT NEW PLATFORM</button>
        </div>

        <div class="grid-2">
          ${platforms.map((c) => `
            <div class="card" style="background:var(--bg-subtle);">
              <div class="row-wrap" style="justify-content:space-between;align-items:flex-start;">
                <div class="row-wrap">
                  ${renderPlatformLogo(c.logoKey, c.name)}
                  <div>
                    <div style="font-weight:700;font-size:1rem;">${escapeHtml(c.name)}</div>
                    <div style="font-size:0.78rem;color:var(--text-soft);">${escapeHtml(c.category)} · @${escapeHtml(c.username || "student")}</div>
                  </div>
                </div>
                <span class="badge ${statusBadgeClass(c.status)}">${escapeHtml(c.status)}</span>
              </div>

              <div style="font-size:0.81rem;margin:12px 0;color:var(--text-muted);" class="stack-sm">
                <div><strong>Profile URL:</strong> <a href="${escapeHtml(c.profileUrl || c.url)}" target="_blank" rel="noopener noreferrer">${escapeHtml(c.profileUrl || c.url)}</a></div>
                <div><strong>Mode:</strong> ${escapeHtml(c.connectionType || "Standard")}</div>
                <div><strong>Data Imported:</strong> ${escapeHtml(c.importedSummary || "None yet")}</div>
                <div><strong>Last Sync:</strong> ${c.lastSync ? escapeHtml(c.lastSync.replace("T", " ")) : "Never"}</div>
              </div>

              <div class="row-wrap">
                <button class="btn btn-sm btn-primary plat-sync-btn" data-id="${escapeHtml(c.id)}">Synchronise Now</button>
                <button class="btn btn-sm plat-view-data-btn" data-id="${escapeHtml(c.id)}">View Imported Data</button>
                <a class="btn btn-sm" href="${escapeHtml(c.url)}" target="_blank" rel="noopener noreferrer">Visit Website</a>
                ${c.status !== "Disconnected"
                  ? `<button class="btn btn-sm btn-danger-outline plat-disc-btn" data-id="${escapeHtml(c.id)}">Disconnect</button>`
                  : `<button class="btn btn-sm btn-danger-outline plat-del-btn" data-id="${escapeHtml(c.id)}">Remove</button>`}
              </div>
            </div>
          `).join("")}
        </div>
      </div>
    </div>
  `;

  return {
    html,
    mount() {
      document.getElementById("plat-connect-new")?.addEventListener("click", () => openConnectPlatformModal(state, onStateUpdate));

      document.querySelectorAll(".plat-sync-btn").forEach((btn) => {
        btn.addEventListener("click", async () => {
          btn.disabled = true;
          try {
            const res = await apiRequest(`/api/platforms/${btn.dataset.id}/sync`, { method: "POST", body: JSON.stringify({}) });
            onStateUpdate(res.state);
            showToast(`Synchronised ${res.connection.name}: ${res.connection.status}`, res.connection.status === "Sync Failed" ? "error" : "success");
          } catch (e) {
            showToast(e.message, "error");
            btn.disabled = false;
          }
        });
      });

      document.querySelectorAll(".plat-disc-btn").forEach((btn) => {
        btn.addEventListener("click", async () => {
          try {
            const res = await apiRequest(`/api/platforms/${btn.dataset.id}/disconnect`, { method: "POST", body: JSON.stringify({}) });
            onStateUpdate(res.state);
            showToast("Platform disconnected.", "info");
          } catch (e) {
            showToast(e.message, "error");
          }
        });
      });

      document.querySelectorAll(".plat-del-btn").forEach((btn) => {
        btn.addEventListener("click", async () => {
          try {
            const res = await apiRequest(`/api/platforms/${btn.dataset.id}`, { method: "DELETE" });
            onStateUpdate(res.state);
            showToast("Platform removed.", "info");
          } catch (e) {
            showToast(e.message, "error");
          }
        });
      });

      document.querySelectorAll(".plat-view-data-btn").forEach((btn) => {
        btn.addEventListener("click", () => {
          const conn = platforms.find((p) => p.id === btn.dataset.id);
          if (!conn) return;
          openModal(
            `<div>
              <div class="card-header">
                <div>
                  <h3 class="card-title">${escapeHtml(conn.name)} — Imported Data</h3>
                  <p class="card-sub">${escapeHtml(conn.connectionType)} · Status: ${escapeHtml(conn.status)}</p>
                </div>
                <button class="btn btn-sm" id="close-imp-modal">Close</button>
              </div>
              <p style="font-size:0.84rem;">${escapeHtml(conn.importedSummary || "No summary recorded.")}</p>
              <pre style="background:var(--bg-subtle);padding:12px;border-radius:10px;overflow:auto;font-size:0.8rem;border:1px solid var(--border);">${escapeHtml(JSON.stringify(conn.importedData || {}, null, 2))}</pre>
            </div>`,
            () => document.getElementById("close-imp-modal")?.addEventListener("click", closeModal)
          );
        });
      });
    },
  };
}
