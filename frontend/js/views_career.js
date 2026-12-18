/**
 * Views 9-13: Analytics & Reports, Placement Rescue Mode, Job Readiness, Website Recommendations, Learn & Grow.
 */

import { apiRequest, closeModal, escapeHtml, openModal, showToast } from "./api.js";
import { renderDailyActivityBars, renderHorizontalBars, renderLineTrendChart } from "./charts.js";
import { renderPlatformLogo } from "./logos.js";
import { openConnectPlatformModal } from "./views_core.js";

export function renderAnalyticsView(state) {
  const coding = state.coding;
  const apt = state.aptitude;
  const jr = state.jobReadiness;
  const practicedCats = (coding.categoryStats || []).filter((c) => c.attempted > 0);
  const interviews = state.mockInterviews || [];

  const html = `
    <div class="stack-lg">
      <div class="card">
        <div class="card-header">
          <div>
            <h3 class="card-title">Analytics & Placement Readiness Reports</h3>
            <p class="card-sub">Interactive visualization across Coding, Aptitude, Interviews, Technical Skills & Readiness History</p>
          </div>
          <div class="row-wrap">
            <a class="btn btn-primary btn-sm" href="/api/reports/export" download="placement-pulse-report.json">Export JSON Report</a>
            <button class="btn btn-sm" id="print-report-btn">Print / Save PDF</button>
          </div>
        </div>
      </div>

      <div class="grid-2">
        <div class="card">
          <h4 class="card-title" style="margin-bottom:10px;">Readiness Score & Multi-Pillar Trends</h4>
          ${renderLineTrendChart(state.readinessHistory, [
            { key: "score", label: "Readiness", color: "#4f46e5" },
            { key: "coding", label: "Coding", color: "#0d9488" },
            { key: "aptitude", label: "Aptitude", color: "#d97706" },
            { key: "projects", label: "Projects", color: "#0284c7" },
          ])}
        </div>

        <div class="card">
          <h4 class="card-title" style="margin-bottom:10px;">Topic Comparisons (Practised DSA Categories)</h4>
          ${renderHorizontalBars(practicedCats.slice(0, 7).map((c) => ({
            label: `${c.category} (${c.solved}/${c.attempted})`,
            value: c.successRate || 0,
            displayValue: `${c.successRate || 0}%`,
          })))}
        </div>
      </div>

      <div class="grid-3">
        <div class="card">
          <h4 class="card-title" style="margin-bottom:10px;">Aptitude Section Performance</h4>
          ${renderHorizontalBars((apt.sections || []).map((s) => ({
            label: s.section,
            value: s.avgAccuracy || 0,
            displayValue: s.avgAccuracy != null ? `${s.avgAccuracy}%` : "No data",
          })))}
        </div>

        <div class="card">
          <h4 class="card-title" style="margin-bottom:10px;">Target Role Skill Coverage</h4>
          ${renderHorizontalBars((jr.comparisons || []).slice(0, 6).map((c) => ({
            label: c.skill,
            value: c.currentLevel,
            displayValue: `${c.currentLevel}% / ${c.targetLevel}%`,
          })))}
        </div>

        <div class="card">
          <h4 class="card-title" style="margin-bottom:10px;">Daily Coding Activity & Interview Scores</h4>
          ${renderDailyActivityBars(coding.dailyActivity)}
          <div style="margin-top:12px;font-size:0.82rem;color:var(--text-muted);">
            Mock Interviews Logged: <strong>${interviews.length}</strong><br/>
            Latest Interview Score: <strong>${interviews.length ? `${interviews[0].overallScore}/100 (${interviews[0].mode})` : "None yet"}</strong>
          </div>
        </div>
      </div>
    </div>
  `;

  return {
    html,
    mount() {
      document.getElementById("print-report-btn")?.addEventListener("click", () => window.print());
    },
  };
}

export function renderRescueView(state, { navigate, onStateUpdate }) {
  const plan = state.rescuePlan;

  const html = `
    <div class="stack-lg">
      <div class="card">
        <div class="card-header">
          <div>
            <h3 class="card-title">Placement Rescue Mode — AI 7-Day Improvement Plan</h3>
            <p class="card-sub">Analyses all coding, aptitude, interview, and role skill data to target your highest-impact weakness.</p>
          </div>
          <button class="btn btn-primary" id="gen-rescue-btn">${plan ? "Recalculate & Regenerate 7-Day Plan" : "Generate My 7-Day Rescue Plan"}</button>
        </div>
        ${!plan ? `
          <div style="padding:24px;text-align:center;background:var(--bg-subtle);border-radius:12px;border:1px dashed var(--border);">
            <h4 style="margin:0 0 8px;">Ready to generate your personalized 7-day sprint</h4>
            <p style="font-size:0.86rem;color:var(--text-soft);max-width:560px;margin:0 auto 14px;">
              Placement Pulse will inspect your lowest-performing DSA topics, role skill gaps, and aptitude accuracy to build a day-by-day recovery plan with curated links.
            </p>
            <button class="btn btn-primary" id="gen-rescue-empty-btn">Diagnose Weakness & Build Plan</button>
          </div>
        ` : `
          <div class="why-box" style="margin-bottom:16px;">
            <strong>Detected Weakness: ${escapeHtml(plan.detectedWeakness)}</strong> (Target Role: ${escapeHtml(plan.targetRole)})<br/>
            <span>${escapeHtml(plan.reason)}</span>
          </div>
          <div style="margin-bottom:16px;">
            <div style="display:flex;justify-content:space-between;font-size:0.85rem;margin-bottom:5px;">
              <span><strong>7-Day Rescue Progress</strong></span>
              <strong>${plan.completionPercent}% Completed</strong>
            </div>
            <div class="progress-track"><div class="progress-fill" style="width:${plan.completionPercent}%;background:var(--success);"></div></div>
          </div>
          <div class="stack-sm">
            ${(plan.days || []).map((d) => `
              <div class="card" style="padding:14px;background:${d.completed ? "var(--success-soft)" : "var(--bg-subtle)"};">
                <div class="row-wrap" style="justify-content:space-between;align-items:flex-start;">
                  <label style="display:flex;gap:10px;cursor:pointer;flex:1;">
                    <input type="checkbox" class="rescue-day-chk" data-day="${d.day}" ${d.completed ? "checked" : ""} />
                    <div>
                      <div style="font-weight:700;">Day ${d.day}: ${escapeHtml(d.title)}</div>
                      <div style="font-size:0.83rem;color:var(--text-muted);margin-top:2px;">${escapeHtml(d.task)}</div>
                    </div>
                  </label>
                  <div class="row-wrap">
                    ${(d.resources || []).map((r) => r.url.startsWith("#")
                      ? `<button class="btn btn-sm rescue-nav-btn" data-nav="${escapeHtml(r.url.slice(1))}">${escapeHtml(r.name)}</button>`
                      : `<a class="btn btn-sm" href="${escapeHtml(r.url)}" target="_blank" rel="noopener noreferrer">${escapeHtml(r.name)}</a>`
                    ).join("")}
                  </div>
                </div>
              </div>
            `).join("")}
          </div>
        `}
      </div>
    </div>
  `;

  return {
    html,
    mount() {
      const triggerGen = async () => {
        try {
          const res = await apiRequest("/api/rescue/generate", { method: "POST", body: JSON.stringify({}) });
          onStateUpdate(res.state);
          showToast(`7-Day Rescue Plan generated for ${res.rescuePlan.detectedWeakness}!`, "success");
        } catch (err) {
          showToast(err.message, "error");
        }
      };
      document.getElementById("gen-rescue-btn")?.addEventListener("click", triggerGen);
      document.getElementById("gen-rescue-empty-btn")?.addEventListener("click", triggerGen);

      document.querySelectorAll(".rescue-day-chk").forEach((chk) => {
        chk.addEventListener("change", async () => {
          try {
            const res = await apiRequest(`/api/rescue/days/${chk.dataset.day}`, {
              method: "PATCH",
              body: JSON.stringify({ completed: chk.checked }),
            });
            onStateUpdate(res.state);
          } catch (err) {
            showToast(err.message, "error");
          }
        });
      });
      document.querySelectorAll(".rescue-nav-btn").forEach((b) => {
        b.addEventListener("click", () => navigate(b.dataset.nav));
      });
    },
  };
}

export function renderJobReadinessView(state, { navigate, onStateUpdate }) {
  const jr = state.jobReadiness;
  const roles = state.catalogs?.roles || [];
  const custom = state.customJobRole || {};

  const html = `
    <div class="stack-lg">
      <div class="grid-3">
        <div class="card">
          <div class="kpi-label">Target Role</div>
          <div class="kpi-value" style="font-size:1.35rem;margin-top:6px;">${escapeHtml(jr.targetRole)}</div>
          <div class="form-group" style="margin-top:10px;margin-bottom:0;">
            <label class="form-label" for="jr-role-switch">Switch Target Role</label>
            <select id="jr-role-switch" class="input">
              ${roles.map((r) => `<option value="${escapeHtml(r)}" ${r === state.profile?.targetJobRole ? "selected" : ""}>${escapeHtml(r)}</option>`).join("")}
            </select>
          </div>
        </div>
        <div class="card">
          <div class="kpi-label">Role Readiness</div>
          <div class="kpi-value" style="color:var(--success);">${jr.roleReadiness}%</div>
          <p style="font-size:0.8rem;color:var(--text-soft);margin-top:6px;">${escapeHtml(jr.description)}</p>
        </div>
        <div class="card">
          <div class="kpi-label">Skill Gap Percentage</div>
          <div class="kpi-value" style="color:${jr.skillGapPercent > 40 ? "var(--danger)" : "var(--warning)"};">${jr.skillGapPercent}%</div>
          <div style="font-size:0.8rem;color:var(--text-soft);margin-top:6px;">
            Matched: <strong>${jr.matchedSkills.length}</strong> · Missing: <strong>${jr.missingSkills.length}</strong>
          </div>
        </div>
      </div>

      <!-- Required vs Current Proficiency -->
      <div class="grid-2">
        <div class="card">
          <div class="card-header">
            <div><h3 class="card-title">Role-Based Skill Gap Analysis</h3><p class="card-sub">Required skills vs your current proficiency</p></div>
          </div>
          <div class="table-wrap">
            <table class="data-table">
              <thead><tr><th>Skill</th><th>Priority</th><th>Current</th><th>Target</th><th>Status</th></tr></thead>
              <tbody>
                ${(jr.comparisons || []).map((c) => `
                  <tr>
                    <td><strong>${escapeHtml(c.skill)}</strong></td>
                    <td><span class="badge ${c.priority === "Critical" ? "badge-danger" : c.priority === "High" ? "badge-warning" : "badge-neutral"}">${escapeHtml(c.priority)}</span></td>
                    <td>${c.currentLevel}%</td>
                    <td>${c.targetLevel}%</td>
                    <td><span class="badge ${c.status === "Ready" ? "badge-success" : c.status === "Missing" ? "badge-danger" : "badge-warning"}">${escapeHtml(c.status)}</span></td>
                  </tr>
                `).join("")}
              </tbody>
            </table>
          </div>
        </div>

        <div class="stack-md">
          <div class="card">
            <h3 class="card-title" style="margin-bottom:10px;">Recommended Learning Path</h3>
            ${jr.recommendedLearningPath?.length ? `
              <div class="stack-sm">
                ${jr.recommendedLearningPath.map((step) => `
                  <div style="padding:10px;border:1px solid var(--border);border-radius:10px;background:var(--bg-subtle);">
                    <div style="display:flex;justify-content:space-between;font-size:0.85rem;">
                      <strong>Step ${step.step}: ${escapeHtml(step.skill)}</strong>
                      <span class="badge badge-primary">${escapeHtml(step.priority)}</span>
                    </div>
                    <div style="font-size:0.8rem;color:var(--text-muted);margin-top:4px;">${escapeHtml(step.action)}</div>
                  </div>
                `).join("")}
              </div>
            ` : `<p style="color:var(--success);font-size:0.85rem;">You meet all benchmark targets for this role!</p>`}
            <div class="row-wrap" style="margin-top:12px;">
              <button class="btn btn-sm btn-primary" data-nav="learn-grow">Explore Matching Courses</button>
              <button class="btn btn-sm" data-nav="website-recs">Recommended Websites</button>
            </div>
          </div>

          <div class="card">
            <h3 class="card-title" style="margin-bottom:6px;">Custom Role / Job Description Parser</h3>
            <p class="card-sub" style="margin-bottom:10px;">Paste a job description or add custom required skills to analyze against your profile.</p>
            <form id="custom-jd-form" class="stack-sm">
              <input id="jd-role-name" class="input" placeholder="Custom Role Title (e.g. Platform Engineer)" value="${escapeHtml(custom.roleName || "")}" />
              <textarea id="jd-text" class="input" rows="3" placeholder="Paste job description text (e.g. Seeking Backend Developer with Python, SQL, REST APIs, Docker, Kubernetes, CI/CD)...">${escapeHtml(custom.jobDescription || "")}</textarea>
              <input id="jd-manual-skills" class="input" placeholder="Or comma-separated skills (e.g. Go, Kafka, SQL, Docker)" value="${escapeHtml((custom.manualSkills || []).map((s) => s.skill).join(", "))}" />
              <label style="font-size:0.82rem;"><input type="checkbox" id="jd-activate" ${state.profile?.targetJobRole === "Custom Role" ? "checked" : ""} /> Switch active Target Role to Custom Role</label>
              <button type="submit" class="btn btn-primary btn-sm">Analyze Job Requirements</button>
            </form>
          </div>
        </div>
      </div>
    </div>
  `;

  return {
    html,
    mount() {
      document.querySelectorAll("[data-nav]").forEach((el) => el.addEventListener("click", () => navigate(el.dataset.nav)));

      document.getElementById("jr-role-switch")?.addEventListener("change", async (e) => {
        try {
          const res = await apiRequest("/api/profile", {
            method: "PUT",
            body: JSON.stringify({ targetJobRole: e.target.value }),
          });
          onStateUpdate(res.state);
          showToast(`Target role changed to ${e.target.value}`, "success");
        } catch (err) {
          showToast(err.message, "error");
        }
      });

      document.getElementById("custom-jd-form")?.addEventListener("submit", async (e) => {
        e.preventDefault();
        const manualCsv = (document.getElementById("jd-manual-skills")?.value || "")
          .split(",")
          .map((s) => s.trim())
          .filter(Boolean)
          .map((skill) => ({ skill, priority: "High", targetLevel: 75 }));

        try {
          const res = await apiRequest("/api/job-readiness/custom", {
            method: "PUT",
            body: JSON.stringify({
              roleName: document.getElementById("jd-role-name")?.value.trim() || "Custom Role",
              jobDescription: document.getElementById("jd-text")?.value,
              manualSkills: manualCsv.length ? manualCsv : null,
              activateCustomRole: document.getElementById("jd-activate")?.checked,
            }),
          });
          onStateUpdate(res.state);
          showToast("Custom job requirements analyzed!", "success");
        } catch (err) {
          showToast(err.message, "error");
        }
      });
    },
  };
}

export function renderWebsiteRecsView(state, { onStateUpdate }) {
  const recs = state.recommendations?.websiteRecommendations || [];
  const categories = ["All Categories", ...Array.from(new Set(recs.map((r) => r.category)))];

  const html = `
    <div class="stack-lg">
      <div class="card">
        <div class="card-header">
          <div>
            <h3 class="card-title">Personalized Website Recommendation Engine</h3>
            <p class="card-sub">Every website is mapped to your target role (<strong>${escapeHtml(state.profile?.targetJobRole)}</strong>), weak topics, and missing skills.</p>
          </div>
          <select id="web-rec-cat-filter" class="input" style="width:230px;">
            ${categories.map((c) => `<option>${escapeHtml(c)}</option>`).join("")}
          </select>
        </div>

        <div id="web-rec-grid" class="grid-2">
          ${recs.map((r) => `
            <div class="card web-rec-card" data-category="${escapeHtml(r.category)}" style="background:var(--bg-subtle);display:flex;flex-direction:column;justify-content:space-between;gap:12px;">
              <div>
                <div class="row-wrap" style="justify-content:space-between;align-items:flex-start;">
                  <div class="row-wrap">
                    ${renderPlatformLogo(r.logoKey, r.name)}
                    <div>
                      <div style="font-weight:700;font-size:1rem;">${escapeHtml(r.name)}</div>
                      <div style="font-size:0.78rem;color:var(--text-soft);">${escapeHtml(r.category)} · ${escapeHtml(r.difficulty)}</div>
                    </div>
                  </div>
                  ${r.userState?.saved ? `<span class="badge badge-primary">Saved</span>` : ""}
                </div>
                <div style="font-size:0.82rem;margin:10px 0 6px;"><strong>Recommended Topic:</strong> ${escapeHtml(r.topic)}</div>
                <div class="why-box" style="margin-bottom:8px;"><strong>Why Recommended:</strong> ${escapeHtml(r.why)}</div>
                <div style="font-size:0.81rem;color:var(--text-muted);"><strong>What You Can Learn:</strong> ${escapeHtml(r.whatYouLearn)}</div>
              </div>

              <div class="stack-sm">
                <div class="row-wrap">
                  <a class="btn btn-sm btn-primary" href="${escapeHtml(r.url)}" target="_blank" rel="noopener noreferrer">Visit Website</a>
                  ${r.supportsConnect && !r.isConnected
                    ? `<button class="btn btn-sm rec-connect-btn" data-url="${escapeHtml(r.url)}">Connect Platform</button>`
                    : (r.isConnected ? `<span class="badge badge-success">Connected</span>` : "")}
                  <button class="btn btn-sm rec-action-btn" data-id="${escapeHtml(r.id)}" data-action="saved">${r.userState?.saved ? "Saved ✓" : "Save"}</button>
                  <button class="btn btn-sm rec-action-btn" data-id="${escapeHtml(r.id)}" data-action="interested">Interested</button>
                  <button class="btn btn-sm rec-action-btn" data-id="${escapeHtml(r.id)}" data-action="completed">Mark Completed</button>
                  <button class="btn btn-sm rec-action-btn" data-id="${escapeHtml(r.id)}" data-action="hidden">Hide</button>
                </div>
                <div class="row-wrap" style="font-size:0.76rem;color:var(--text-soft);">
                  <span>Feedback:</span>
                  ${["Helpful", "Not Relevant", "Already Know This", "Want More Resources"].map((fb) => `
                    <button class="btn btn-sm rec-fb-btn" data-id="${escapeHtml(r.id)}" data-fb="${fb}" style="${r.userState?.feedback === fb ? "border-color:var(--primary);color:var(--primary);" : ""}">${fb}</button>
                  `).join("")}
                </div>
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
      document.getElementById("web-rec-cat-filter")?.addEventListener("change", (e) => {
        const val = e.target.value;
        document.querySelectorAll(".web-rec-card").forEach((card) => {
          card.style.display = val === "All Categories" || card.dataset.category === val ? "flex" : "none";
        });
      });

      document.querySelectorAll(".rec-connect-btn").forEach((btn) => {
        btn.addEventListener("click", () => openConnectPlatformModal(state, onStateUpdate, btn.dataset.url || ""));
      });

      const sendUpdate = async (id, patch) => {
        try {
          const res = await apiRequest("/api/recommendations/feedback", {
            method: "POST",
            body: JSON.stringify({ id, ...patch }),
          });
          onStateUpdate(res.state);
          showToast("Recommendation preference updated!", "success");
        } catch (err) {
          showToast(err.message, "error");
        }
      };

      document.querySelectorAll(".rec-action-btn").forEach((btn) => {
        btn.addEventListener("click", () => {
          const act = btn.dataset.action;
          if (act === "saved") sendUpdate(btn.dataset.id, { saved: true, feedback: "Save for Later" });
          else if (act === "interested") sendUpdate(btn.dataset.id, { interested: true });
          else if (act === "completed") sendUpdate(btn.dataset.id, { status: "Completed" });
          else if (act === "hidden") sendUpdate(btn.dataset.id, { hidden: true });
        });
      });

      document.querySelectorAll(".rec-fb-btn").forEach((btn) => {
        btn.addEventListener("click", () => sendUpdate(btn.dataset.id, { feedback: btn.dataset.fb }));
      });
    },
  };
}

export function renderLearnGrowView(state, { onStateUpdate }) {
  const courses = state.recommendations?.courseRecommendations || [];
  const platforms = ["All Platforms", ...Array.from(new Set(courses.map((c) => c.platformName)))];

  const html = `
    <div class="stack-lg">
      <!-- Featured NPTEL & SWAYAM Banner -->
      <div class="card" style="background:linear-gradient(120deg, var(--primary-soft), var(--bg-surface));">
        <div class="card-header" style="margin-bottom:8px;">
          <div>
            <h3 class="card-title">LEARN & GROW — AI Course & Certification Discovery</h3>
            <p class="card-sub">NPTEL & SWAYAM are enabled by default for every student alongside international and technical learning platforms.</p>
          </div>
        </div>
        <div class="row-wrap">
          <a class="btn btn-sm btn-primary" href="https://www.nptel.ac.in/courses" target="_blank" rel="noopener noreferrer">Browse Official NPTEL Courses</a>
          <a class="btn btn-sm btn-primary" href="https://swayam.gov.in/" target="_blank" rel="noopener noreferrer">Browse Official SWAYAM Portal</a>
          <select id="course-plat-filter" class="input" style="width:200px;">
            ${platforms.map((p) => `<option>${escapeHtml(p)}</option>`).join("")}
          </select>
          <input id="course-search-inp" class="input" style="width:230px;" placeholder="Filter by skill or keyword..." />
        </div>
      </div>

      <div id="course-grid" class="grid-2">
        ${courses.map((c) => `
          <div class="card course-card" data-platform="${escapeHtml(c.platformName)}" data-search="${escapeHtml((c.name + " " + (c.skills || []).join(" ") + " " + c.institution).toLowerCase())}" style="display:flex;flex-direction:column;justify-content:space-between;gap:12px;">
            <div>
              <div class="row-wrap" style="justify-content:space-between;align-items:flex-start;">
                <div class="row-wrap">
                  ${renderPlatformLogo(c.logoKey, c.platformName)}
                  <div>
                    <div style="font-weight:700;font-size:1rem;">${escapeHtml(c.name)}</div>
                    <div style="font-size:0.78rem;color:var(--text-soft);">${escapeHtml(c.platformName)} · ${escapeHtml(c.institution)}</div>
                  </div>
                </div>
                <span class="badge ${c.trackingStatus === "In Progress" || c.trackingStatus === "Enrolled" ? "badge-success" : "badge-neutral"}">${escapeHtml(c.trackingStatus)}</span>
              </div>

              <p style="font-size:0.83rem;margin:10px 0 8px;">${escapeHtml(c.description)}</p>

              <div class="why-box" style="margin-bottom:8px;">
                <strong>Why should you take this course?</strong><br/>
                ${escapeHtml(c.whyTake)}
              </div>

              <div class="row-wrap" style="margin-bottom:8px;">
                ${(c.skills || []).map((s) => `<span class="badge badge-primary">${escapeHtml(s)}</span>`).join("")}
              </div>

              <div style="font-size:0.78rem;color:var(--text-soft);">
                Duration: <strong>${escapeHtml(c.duration)}</strong> · Level: <strong>${escapeHtml(c.difficulty)}</strong> · Certificate: <strong>${c.certificateAvailable ? "Available" : "No"}</strong><br/>
                Fee Info: ${escapeHtml(c.feeInfo)}
              </div>
            </div>

            <div class="stack-sm">
              <div class="row-wrap">
                <a class="btn btn-sm" href="${escapeHtml(c.courseUrl)}" target="_blank" rel="noopener noreferrer">Explore Course</a>
                <button class="btn btn-sm view-syllabus-btn" data-id="${escapeHtml(c.id)}">View Syllabus</button>
                <a class="btn btn-sm btn-primary" href="${escapeHtml(c.enrolmentUrl)}" target="_blank" rel="noopener noreferrer" title="Opens official enrolment page; update status manually after enrolling">Apply / Enrol ↗</a>
                <button class="btn btn-sm save-course-btn" data-id="${escapeHtml(c.id)}" data-saved="${c.saved ? "1" : "0"}">${c.saved ? "Saved ✓" : "Save Course"}</button>
              </div>
              <div class="row-wrap" style="justify-content:space-between;">
                <select class="input course-status-sel" data-id="${escapeHtml(c.id)}" style="width:190px;padding:5px 8px;font-size:0.8rem;">
                  ${["Not Started", "Interested", "Planning to Enrol", "Enrolled", "In Progress", "Completed"].map((st) => `<option value="${st}" ${c.trackingStatus === st ? "selected" : ""}>Status: ${st}</option>`).join("")}
                </select>
                <div class="row-wrap" style="gap:4px;">
                  <button class="btn btn-sm course-fb-btn" data-id="course_${escapeHtml(c.id)}" data-fb="Helpful">Helpful</button>
                  <button class="btn btn-sm course-fb-btn" data-id="course_${escapeHtml(c.id)}" data-fb="Already Know This">Already Know</button>
                </div>
              </div>
            </div>
          </div>
        `).join("")}
      </div>
    </div>
  `;

  return {
    html,
    mount() {
      const applyFilter = () => {
        const plat = document.getElementById("course-plat-filter")?.value || "All Platforms";
        const q = (document.getElementById("course-search-inp")?.value || "").trim().toLowerCase();
        document.querySelectorAll(".course-card").forEach((card) => {
          const pOk = plat === "All Platforms" || card.dataset.platform === plat;
          const qOk = !q || (card.dataset.search || "").includes(q);
          card.style.display = pOk && qOk ? "flex" : "none";
        });
      };
      document.getElementById("course-plat-filter")?.addEventListener("change", applyFilter);
      document.getElementById("course-search-inp")?.addEventListener("input", applyFilter);

      document.querySelectorAll(".view-syllabus-btn").forEach((btn) => {
        btn.addEventListener("click", () => {
          const c = courses.find((x) => x.id === btn.dataset.id);
          if (!c) return;
          openModal(
            `<div>
              <div class="card-header">
                <div><h3 class="card-title">${escapeHtml(c.name)}</h3><p class="card-sub">${escapeHtml(c.platformName)} · ${escapeHtml(c.institution)}</p></div>
                <button class="btn btn-sm" id="close-syl-modal">Close</button>
              </div>
              <ul style="padding-left:20px;font-size:0.88rem;" class="stack-sm">
                ${(c.syllabus || []).map((s) => `<li>${escapeHtml(s)}</li>`).join("")}
              </ul>
              <div class="row-wrap" style="justify-content:flex-end;margin-top:16px;">
                <a class="btn btn-primary" href="${escapeHtml(c.enrolmentUrl)}" target="_blank" rel="noopener noreferrer">Open Official Enrolment Page ↗</a>
              </div>
            </div>`,
            () => document.getElementById("close-syl-modal")?.addEventListener("click", closeModal)
          );
        });
      });

      document.querySelectorAll(".course-status-sel").forEach((sel) => {
        sel.addEventListener("change", async () => {
          try {
            const res = await apiRequest(`/api/courses/${sel.dataset.id}/status`, {
              method: "PUT",
              body: JSON.stringify({ status: sel.value }),
            });
            onStateUpdate(res.state);
            showToast(`Course status updated to ${sel.value}`, "success");
          } catch (err) {
            showToast(err.message, "error");
          }
        });
      });

      document.querySelectorAll(".save-course-btn").forEach((btn) => {
        btn.addEventListener("click", async () => {
          const isSaved = btn.dataset.saved === "1";
          try {
            const res = await apiRequest(`/api/courses/${btn.dataset.id}/status`, {
              method: "PUT",
              body: JSON.stringify({ saved: !isSaved }),
            });
            onStateUpdate(res.state);
            showToast(!isSaved ? "Course saved!" : "Removed from saved courses", "info");
          } catch (err) {
            showToast(err.message, "error");
          }
        });
      });

      document.querySelectorAll(".course-fb-btn").forEach((btn) => {
        btn.addEventListener("click", async () => {
          try {
            const res = await apiRequest("/api/recommendations/feedback", {
              method: "POST",
              body: JSON.stringify({ id: btn.dataset.id, feedback: btn.dataset.fb }),
            });
            onStateUpdate(res.state);
            showToast(`Feedback recorded: ${btn.dataset.fb}`, "success");
          } catch (err) {
            showToast(err.message, "error");
          }
        });
      });
    },
  };
}
