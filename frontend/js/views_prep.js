/**
 * Views 4-8: DSA & Coding Tracker, Aptitude Practice, Mock Interviews, Projects & Skills, Goals & Planner.
 */

import { apiRequest, closeModal, escapeHtml, openModal, showToast } from "./api.js";
import { renderDailyActivityBars, renderHorizontalBars } from "./charts.js";
import { renderPlatformLogo } from "./logos.js";

export function renderDsaView(state, { onStateUpdate }) {
  const coding = state.coding;
  const diff = coding.difficultyBreakdown || { Easy: { solved: 0, attempted: 0 }, Medium: { solved: 0, attempted: 0 }, Hard: { solved: 0, attempted: 0 } };

  const html = `
    <div class="stack-lg">
      <!-- Top KPIs -->
      <div class="grid-4">
        <div class="card">
          <div class="kpi-label">Unique Solved / Attempted</div>
          <div class="kpi-value" style="color:var(--primary);">${coding.uniqueSolved} <span style="font-size:1rem;color:var(--text-soft);">/ ${coding.uniqueAttempted}</span></div>
          <div style="font-size:0.78rem;color:var(--text-soft);margin-top:4px;">Deduplicated across ${coding.platformStats.length} platform(s) (${coding.duplicatesRemoved} overlap removed)</div>
        </div>
        <div class="card">
          <div class="kpi-label">Overall Success Rate</div>
          <div class="kpi-value" style="color:var(--success);">${coding.overallSuccessRate}%</div>
          <div style="font-size:0.78rem;color:var(--text-soft);margin-top:4px;">Based on logged unique problems</div>
        </div>
        <div class="card">
          <div class="kpi-label">Difficulty Solved</div>
          <div class="row-wrap" style="margin-top:8px;">
            <span class="badge badge-success">Easy: ${diff.Easy.solved}/${diff.Easy.attempted}</span>
            <span class="badge badge-warning">Med: ${diff.Medium.solved}/${diff.Medium.attempted}</span>
            <span class="badge badge-danger">Hard: ${diff.Hard.solved}/${diff.Hard.attempted}</span>
          </div>
        </div>
        <div class="card">
          <div class="kpi-label">14-Day Coding Activity</div>
          ${renderDailyActivityBars(coding.dailyActivity)}
        </div>
      </div>

      <!-- Actions & Platform Comparison -->
      <div class="grid-2">
        <div class="card">
          <div class="card-header">
            <div><h3 class="card-title">Log Coding Problem or Import CSV/JSON</h3><p class="card-sub">Supports any platform & automatically discovers new topics</p></div>
            <button class="btn btn-sm" id="dsa-import-btn">Import CSV / JSON</button>
          </div>
          <form id="add-problem-form" class="grid-2" style="gap:10px;">
            <div class="form-group" style="margin-bottom:0;">
              <label class="form-label" for="prob-title">Problem Title</label>
              <input id="prob-title" class="input" placeholder="e.g. Dijkstra Shortest Path" required />
            </div>
            <div class="form-group" style="margin-bottom:0;">
              <label class="form-label" for="prob-platform">Source Platform</label>
              <input id="prob-platform" class="input" value="LeetCode" />
            </div>
            <div class="form-group" style="margin-bottom:0;">
              <label class="form-label" for="prob-topic">Topic / Tag (Baseline or Custom)</label>
              <input id="prob-topic" class="input" placeholder="e.g. Graphs, Topological Sort, Segment Tree" required />
            </div>
            <div class="form-group" style="margin-bottom:0;">
              <label class="form-label" for="prob-diff">Difficulty & Status</label>
              <div class="row-wrap" style="gap:6px;">
                <select id="prob-diff" class="input" style="flex:1;"><option>Easy</option><option selected>Medium</option><option>Hard</option></select>
                <select id="prob-status" class="input" style="flex:1;"><option>Solved</option><option>Attempted</option></select>
              </div>
            </div>
            <div class="form-group" style="margin-bottom:0;">
              <label class="form-label" for="prob-time">Time (mins, optional)</label>
              <input id="prob-time" type="number" class="input" placeholder="25" />
            </div>
            <div style="display:flex;align-items:flex-end;">
              <button type="submit" class="btn btn-primary" style="width:100%;">Add to Tracker</button>
            </div>
          </form>
        </div>

        <div class="card">
          <div class="card-header">
            <div><h3 class="card-title">Cross-Platform Performance</h3><p class="card-sub">Platform-wise statistics with source attribution preserved</p></div>
          </div>
          ${coding.platformStats.length ? `
            <div class="table-wrap">
              <table class="data-table">
                <thead><tr><th>Platform</th><th>Solved / Attempted</th><th>Success Rate</th><th>Avg Time</th></tr></thead>
                <tbody>
                  ${coding.platformStats.map((ps) => `
                    <tr>
                      <td><strong>${escapeHtml(ps.platform)}</strong></td>
                      <td>${ps.solved} / ${ps.attempted}</td>
                      <td><span class="badge ${ps.successRate >= 70 ? "badge-success" : "badge-warning"}">${ps.successRate}%</span></td>
                      <td>${ps.avgTimeMinutes != null ? `${ps.avgTimeMinutes} min` : "—"}</td>
                    </tr>
                  `).join("")}
                </tbody>
              </table>
            </div>
          ` : `<p style="color:var(--text-soft);font-size:0.85rem;">No coding problems logged yet.</p>`}
        </div>
      </div>

      <!-- Intelligent Weak Topic Detection -->
      <div class="card">
        <div class="card-header">
          <div><h3 class="card-title">Intelligent Weak Topic Detection</h3><p class="card-sub">Identifies repeated unsuccessful attempts, low success rates, and stale practice areas</p></div>
        </div>
        ${coding.weakTopics.length ? `
          <div class="grid-3">
            ${coding.weakTopics.map((wt) => `
              <div class="card" style="background:var(--danger-soft);border-color:rgba(225,29,72,0.25);">
                <div style="display:flex;justify-content:space-between;align-items:center;">
                  <strong>${escapeHtml(wt.category)}</strong>
                  <span class="badge badge-danger">${wt.successRate}% success</span>
                </div>
                <div style="font-size:0.79rem;color:var(--text-muted);margin:6px 0;">Solved ${wt.solved}/${wt.attempted} · Last: ${escapeHtml(wt.lastPracticed || "N/A")}</div>
                <ul style="margin:0;padding-left:16px;font-size:0.79rem;">
                  ${wt.reasons.map((r) => `<li>${escapeHtml(r)}</li>`).join("")}
                </ul>
              </div>
            `).join("")}
          </div>
        ` : `<p style="color:var(--success);font-size:0.86rem;">No weak topics flagged across practised problems.</p>`}
      </div>

      <!-- Full Dynamic Taxonomy Table -->
      <div class="card">
        <div class="card-header">
          <div>
            <h3 class="card-title">Universal DSA & Coding Taxonomy (${coding.categoryStats.length} Categories)</h3>
            <p class="card-sub">Baseline taxonomy + dynamically discovered platform topics</p>
          </div>
          <div class="row-wrap">
            <select id="dsa-filter-select" class="input" style="width:190px;">
              <option value="all">All Categories</option>
              <option value="practiced">Practised Only</option>
              <option value="unpracticed">Unpractised Only</option>
            </select>
          </div>
        </div>
        <div id="dsa-taxonomy-list" class="stack-sm">
          ${coding.categoryStats.map((cat, idx) => `
            <details class="card dsa-cat-row" data-attempted="${cat.attempted}" style="padding:12px 16px;" ${cat.attempted > 0 && idx < 4 ? "open" : ""}>
              <summary style="cursor:pointer;display:flex;align-items:center;justify-content:space-between;gap:12px;list-style:none;">
                <div class="row-wrap">
                  <strong>${escapeHtml(cat.category)}</strong>
                  <span class="badge badge-neutral">${cat.subtopicsCount} subtopics</span>
                  <span class="badge ${cat.trend === "Needs Focus" ? "badge-danger" : cat.trend === "Improving" ? "badge-success" : cat.trend === "Stale" ? "badge-warning" : "badge-neutral"}">${escapeHtml(cat.trend)}</span>
                </div>
                <div class="row-wrap" style="font-size:0.82rem;">
                  <span>Solved: <strong>${cat.solved}/${cat.attempted}</strong></span>
                  <span>Success: <strong>${cat.successRate != null ? `${cat.successRate}%` : "—"}</strong></span>
                  <span>Avg Time: <strong>${cat.avgTimeMinutes != null ? `${cat.avgTimeMinutes}m` : "—"}</strong></span>
                </div>
              </summary>
              <div class="table-wrap" style="margin-top:12px;">
                <table class="data-table">
                  <thead><tr><th>Subtopic</th><th>Solved / Attempted</th><th>E / M / H</th><th>Success</th><th>Accuracy</th><th>Avg Time</th><th>Last Practised</th><th>Platforms</th></tr></thead>
                  <tbody>
                    ${cat.subtopics.map((sub) => `
                      <tr>
                        <td>${escapeHtml(sub.subtopic)}</td>
                        <td>${sub.solved} / ${sub.attempted}</td>
                        <td>${sub.easy} / ${sub.medium} / ${sub.hard}</td>
                        <td>${sub.successRate != null ? `${sub.successRate}%` : "—"}</td>
                        <td>${sub.accuracy != null ? `${sub.accuracy}%` : "—"}</td>
                        <td>${sub.avgTimeMinutes != null ? `${sub.avgTimeMinutes} min` : "—"}</td>
                        <td>${escapeHtml(sub.lastPracticed || "—")}</td>
                        <td>${sub.platforms.length ? escapeHtml(sub.platforms.join(", ")) : "—"}</td>
                      </tr>
                    `).join("")}
                  </tbody>
                </table>
              </div>
            </details>
          `).join("")}
        </div>
      </div>
    </div>
  `;

  return {
    html,
    mount() {
      document.getElementById("dsa-filter-select")?.addEventListener("change", (e) => {
        const val = e.target.value;
        document.querySelectorAll(".dsa-cat-row").forEach((el) => {
          const att = Number(el.dataset.attempted || 0);
          el.style.display = val === "all" || (val === "practiced" && att > 0) || (val === "unpracticed" && att === 0) ? "block" : "none";
        });
      });

      document.getElementById("add-problem-form")?.addEventListener("submit", async (e) => {
        e.preventDefault();
        try {
          const res = await apiRequest("/api/coding/problems", {
            method: "POST",
            body: JSON.stringify({
              title: document.getElementById("prob-title")?.value.trim(),
              platform: document.getElementById("prob-platform")?.value.trim(),
              rawTopic: document.getElementById("prob-topic")?.value.trim(),
              difficulty: document.getElementById("prob-diff")?.value,
              status: document.getElementById("prob-status")?.value,
              timeMinutes: document.getElementById("prob-time")?.value || null,
            }),
          });
          onStateUpdate(res.state);
          showToast("Problem added to DSA Tracker!", "success");
        } catch (err) {
          showToast(err.message, "error");
        }
      });

      document.getElementById("dsa-import-btn")?.addEventListener("click", () => {
        openModal(
          `<div>
            <div class="card-header">
              <div><h3 class="card-title">Import Coding Data (CSV or JSON)</h3><p class="card-sub">Paste CSV (title,topic,platform,difficulty,status) or JSON array</p></div>
              <button class="btn btn-sm" id="close-dsa-imp">Close</button>
            </div>
            <div class="form-group">
              <label class="form-label">Default Platform</label>
              <input id="imp-coding-plat" class="input" value="LeetCode" />
            </div>
            <div class="form-group">
              <label class="form-label">CSV / JSON Data</label>
              <textarea id="imp-coding-text" class="input" rows="6">title,topic,platform,difficulty,status,timeMinutes\nWord Ladder,BFS,LeetCode,Hard,Solved,35\nSubsets II,Backtracking,GeeksforGeeks,Medium,Solved,20</textarea>
            </div>
            <div class="row-wrap" style="justify-content:flex-end;">
              <button class="btn btn-primary" id="submit-coding-imp">Import Problems</button>
            </div>
          </div>`,
          () => {
            document.getElementById("close-dsa-imp")?.addEventListener("click", closeModal);
            document.getElementById("submit-coding-imp")?.addEventListener("click", async () => {
              try {
                const res = await apiRequest("/api/coding/import", {
                  method: "POST",
                  body: JSON.stringify({
                    platform: document.getElementById("imp-coding-plat")?.value.trim(),
                    data: document.getElementById("imp-coding-text")?.value,
                  }),
                });
                closeModal();
                onStateUpdate(res.state);
                showToast(`Imported ${res.importedCount} problem(s)!`, "success");
              } catch (err) {
                showToast(err.message, "error");
              }
            });
          }
        );
      });
    },
  };
}

export function renderAptitudeView(state, { onStateUpdate }) {
  const apt = state.aptitude;
  const taxonomy = state.catalogs?.aptitudeTaxonomy || {};
  const sections = Object.keys(taxonomy);

  const html = `
    <div class="stack-lg">
      <div class="grid-3">
        <div class="card">
          <div class="kpi-label">Total Practice Tests</div>
          <div class="kpi-value" style="color:var(--primary);">${apt.totalAttempts}</div>
          <div style="font-size:0.78rem;color:var(--text-soft);">Supports IndiaBIX, PrepInsta, FACE Prep, Testbook & custom sites</div>
        </div>
        <div class="card">
          <div class="kpi-label">Overall Accuracy</div>
          <div class="kpi-value" style="color:var(--success);">${apt.overallAccuracy}%</div>
          <div style="font-size:0.78rem;color:var(--text-soft);">Avg Time: ${apt.avgTimeMinutes != null ? `${apt.avgTimeMinutes} mins/test` : "—"}</div>
        </div>
        <div class="card">
          <div class="kpi-label">Detected Weak Aptitude Topics</div>
          ${apt.weakTopics.length
            ? `<div class="row-wrap" style="margin-top:8px;">${apt.weakTopics.map((w) => `<span class="badge badge-danger">${escapeHtml(w.topic)} (${w.avgAccuracy}%)</span>`).join("")}</div>`
            : `<p style="font-size:0.84rem;color:var(--success);margin-top:8px;">All practised topics are above 68% accuracy.</p>`}
        </div>
      </div>

      <div class="grid-2">
        <div class="card">
          <div class="card-header">
            <div><h3 class="card-title">Log Aptitude Test Score</h3><p class="card-sub">Manual entry for IndiaBIX, PrepInsta, FACE Prep, Testbook, etc.</p></div>
            <button class="btn btn-sm" id="apt-import-btn">Import CSV / JSON</button>
          </div>
          <form id="apt-form" class="grid-2" style="gap:10px;">
            <div class="form-group" style="margin-bottom:0;">
              <label class="form-label">Platform</label>
              <select id="apt-platform" class="input"><option>IndiaBIX</option><option>PrepInsta</option><option>FACE Prep</option><option>Testbook</option><option>Custom Platform</option></select>
            </div>
            <div class="form-group" style="margin-bottom:0;">
              <label class="form-label">Section</label>
              <select id="apt-section" class="input">${sections.map((s) => `<option>${escapeHtml(s)}</option>`).join("")}</select>
            </div>
            <div class="form-group" style="margin-bottom:0;">
              <label class="form-label">Topic</label>
              <select id="apt-topic" class="input"></select>
            </div>
            <div class="form-group" style="margin-bottom:0;">
              <label class="form-label">Score / Total / Time (min)</label>
              <div class="row-wrap" style="gap:6px;">
                <input id="apt-score" type="number" class="input" value="15" min="0" style="flex:1;" />
                <input id="apt-total" type="number" class="input" value="20" min="1" style="flex:1;" />
                <input id="apt-time" type="number" class="input" value="18" min="1" style="flex:1;" />
              </div>
            </div>
            <div style="grid-column:span 2;display:flex;justify-content:flex-end;">
              <button type="submit" class="btn btn-primary">Save Aptitude Result</button>
            </div>
          </form>
        </div>

        <div class="card">
          <div class="card-header">
            <div><h3 class="card-title">Section-wise Accuracy</h3><p class="card-sub">Quantitative, Logical, Verbal & Data Interpretation</p></div>
          </div>
          ${renderHorizontalBars(apt.sections.map((s) => ({
            label: `${s.section} (${s.attempts} tests)`,
            value: s.avgAccuracy ?? 0,
            displayValue: s.avgAccuracy != null ? `${s.avgAccuracy}%` : "No tests yet",
          })))}
        </div>
      </div>

      <div class="card">
        <h3 class="card-title" style="margin-bottom:10px;">Recent Aptitude Attempts</h3>
        <div class="table-wrap">
          <table class="data-table">
            <thead><tr><th>Date</th><th>Platform</th><th>Section</th><th>Topic</th><th>Score</th><th>Accuracy</th><th>Time</th></tr></thead>
            <tbody>
              ${(apt.recentAttempts || []).map((a) => `
                <tr>
                  <td>${escapeHtml(a.date)}</td>
                  <td><strong>${escapeHtml(a.platform)}</strong></td>
                  <td>${escapeHtml(a.section)}</td>
                  <td>${escapeHtml(a.topic)}</td>
                  <td>${a.score} / ${a.total}</td>
                  <td><span class="badge ${a.accuracy >= 75 ? "badge-success" : a.accuracy >= 60 ? "badge-warning" : "badge-danger"}">${a.accuracy}%</span></td>
                  <td>${a.timeTakenMinutes != null ? `${a.timeTakenMinutes}m` : "—"}</td>
                </tr>
              `).join("")}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  `;

  return {
    html,
    mount() {
      const secSel = document.getElementById("apt-section");
      const topSel = document.getElementById("apt-topic");
      const syncTopics = () => {
        if (!secSel || !topSel) return;
        const list = taxonomy[secSel.value] || [];
        topSel.innerHTML = list.map((t) => `<option>${escapeHtml(t)}</option>`).join("");
      };
      syncTopics();
      secSel?.addEventListener("change", syncTopics);

      document.getElementById("apt-form")?.addEventListener("submit", async (e) => {
        e.preventDefault();
        try {
          const res = await apiRequest("/api/aptitude/attempts", {
            method: "POST",
            body: JSON.stringify({
              platform: document.getElementById("apt-platform")?.value,
              section: secSel?.value,
              topic: topSel?.value,
              score: Number(document.getElementById("apt-score")?.value || 0),
              total: Number(document.getElementById("apt-total")?.value || 20),
              timeTakenMinutes: Number(document.getElementById("apt-time")?.value || 20),
            }),
          });
          onStateUpdate(res.state);
          showToast("Aptitude test score logged!", "success");
        } catch (err) {
          showToast(err.message, "error");
        }
      });

      document.getElementById("apt-import-btn")?.addEventListener("click", () => {
        openModal(
          `<div>
            <div class="card-header">
              <div><h3 class="card-title">Import Aptitude Data (CSV / JSON)</h3></div>
              <button class="btn btn-sm" id="close-apt-imp">Close</button>
            </div>
            <div class="form-group">
              <label class="form-label">CSV or JSON</label>
              <textarea id="imp-apt-text" class="input" rows="5">platform,section,topic,score,total,timeTakenMinutes\nPrepInsta,Quantitative Aptitude,Permutations and Combinations,14,20,22</textarea>
            </div>
            <div class="row-wrap" style="justify-content:flex-end;"><button class="btn btn-primary" id="submit-apt-imp">Import</button></div>
          </div>`,
          () => {
            document.getElementById("close-apt-imp")?.addEventListener("click", closeModal);
            document.getElementById("submit-apt-imp")?.addEventListener("click", async () => {
              try {
                const res = await apiRequest("/api/aptitude/import", {
                  method: "POST",
                  body: JSON.stringify({ data: document.getElementById("imp-apt-text")?.value }),
                });
                closeModal();
                onStateUpdate(res.state);
                showToast(`Imported ${res.importedCount} aptitude test(s)!`, "success");
              } catch (err) {
                showToast(err.message, "error");
              }
            });
          }
        );
      });
    },
  };
}

export function renderInterviewsView(state, { onStateUpdate }) {
  const history = state.mockInterviews || [];

  const html = `
    <div class="stack-lg">
      <div class="card">
        <div class="card-header">
          <div>
            <h3 class="card-title">AI Mock Interview Simulator</h3>
            <p class="card-sub">Tailored to <strong>${escapeHtml(state.profile?.targetJobRole)}</strong> — practice HR, Technical, or DSA rounds with instant rubric feedback</p>
          </div>
          <div class="row-wrap">
            <select id="int-mode-select" class="input" style="width:160px;">
              <option value="Technical">Technical Round</option>
              <option value="DSA">DSA Round</option>
              <option value="HR">HR Round</option>
            </select>
            <button class="btn btn-primary" id="start-ai-int-btn">Start AI Interview</button>
          </div>
        </div>
        <div id="active-interview-box" style="display:none;"></div>
      </div>

      <div class="card">
        <div class="card-header">
          <div><h3 class="card-title">Interview History & Evaluation Rubrics (${history.length})</h3><p class="card-sub">Includes AI Mock Interviews and synced external interview platforms</p></div>
        </div>
        <div class="stack-md">
          ${history.map((item) => `
            <div class="card" style="background:var(--bg-subtle);">
              <div class="row-wrap" style="justify-content:space-between;margin-bottom:8px;">
                <div>
                  <strong>${escapeHtml(item.mode)} Interview — ${escapeHtml(item.role)}</strong>
                  <div style="font-size:0.78rem;color:var(--text-soft);">${escapeHtml(item.source)} · ${escapeHtml(item.date)}</div>
                </div>
                <span class="badge ${item.overallScore >= 75 ? "badge-success" : "badge-primary"}">Overall: ${item.overallScore}/100</span>
              </div>
              <div class="grid-4" style="margin:10px 0;">
                <div style="font-size:0.8rem;">Technical: <strong>${item.technicalScore}</strong></div>
                <div style="font-size:0.8rem;">Communication: <strong>${item.communicationScore}</strong></div>
                <div style="font-size:0.8rem;">Problem Solving: <strong>${item.problemSolvingScore}</strong></div>
                <div style="font-size:0.8rem;">Confidence: <strong>${item.confidenceScore}</strong></div>
              </div>
              <p style="font-size:0.84rem;margin:0 0 8px;">${escapeHtml(item.feedback)}</p>
              <div class="grid-2" style="font-size:0.8rem;">
                <div><strong style="color:var(--success);">Strengths:</strong> ${(item.strengths || []).map(escapeHtml).join(" · ")}</div>
                <div><strong style="color:var(--warning);">Improvement Areas:</strong> ${(item.improvementAreas || []).map(escapeHtml).join(" · ")}</div>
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
      document.getElementById("start-ai-int-btn")?.addEventListener("click", async () => {
        const mode = document.getElementById("int-mode-select")?.value || "Technical";
        const box = document.getElementById("active-interview-box");
        if (!box) return;
        try {
          const data = await apiRequest("/api/interviews/questions", {
            method: "POST",
            body: JSON.stringify({ mode }),
          });
          box.style.display = "block";
          box.innerHTML = `
            <form id="submit-int-form" class="stack-md" style="margin-top:12px;border-top:1px solid var(--border);padding-top:14px;">
              ${data.questions.map((q, i) => `
                <div class="form-group">
                  <label class="form-label">Question ${i + 1}: ${escapeHtml(q.prompt)}</label>
                  <textarea class="input int-answer-box" rows="3" placeholder="Type your structured answer here (mention approach, trade-offs, complexity, or STAR details)..." required></textarea>
                </div>
              `).join("")}
              <div class="row-wrap" style="justify-content:flex-end;">
                <button type="button" class="btn" id="cancel-int-btn">Cancel</button>
                <button type="submit" class="btn btn-primary">Submit & Get AI Feedback</button>
              </div>
            </form>
          `;
          document.getElementById("cancel-int-btn")?.addEventListener("click", () => { box.style.display = "none"; });
          document.getElementById("submit-int-form")?.addEventListener("submit", async (e) => {
            e.preventDefault();
            const answers = Array.from(document.querySelectorAll(".int-answer-box")).map((el) => el.value);
            const qa = data.questions.map((q, idx) => ({ ...q, answer: answers[idx] || "" }));
            try {
              const res = await apiRequest("/api/interviews/evaluate", {
                method: "POST",
                body: JSON.stringify({ mode, qa }),
              });
              onStateUpdate(res.state);
              showToast(`Interview evaluated! Score: ${res.interview.overallScore}/100`, "success");
            } catch (err) {
              showToast(err.message, "error");
            }
          });
        } catch (err) {
          showToast(err.message, "error");
        }
      });
    },
  };
}

export function renderProjectsView(state, { onStateUpdate }) {
  const projects = state.projects || [];

  const html = `
    <div class="stack-lg">
      <div class="card">
        <div class="card-header">
          <div>
            <h3 class="card-title">Add Project & Run AI Project Evaluator</h3>
            <p class="card-sub">Evaluates engineering depth, architecture, documentation, tests & target-role fit (never commit count alone)</p>
          </div>
        </div>
        <form id="add-project-form" class="stack-sm">
          <div class="grid-3">
            <div class="form-group" style="margin-bottom:0;">
              <label class="form-label">Project Name</label>
              <input id="prj-name" class="input" placeholder="e.g. Distributed Task Queue API" required />
            </div>
            <div class="form-group" style="margin-bottom:0;">
              <label class="form-label">Platform</label>
              <select id="prj-plat" class="input"><option>GitHub</option><option>GitLab</option><option>Bitbucket</option><option>Other</option></select>
            </div>
            <div class="form-group" style="margin-bottom:0;">
              <label class="form-label">Repository URL</label>
              <input id="prj-repo" class="input" placeholder="https://github.com/user/repo" />
            </div>
          </div>
          <div class="form-group" style="margin-bottom:0;">
            <label class="form-label">Project Description</label>
            <textarea id="prj-desc" class="input" rows="2" placeholder="Describe architecture, problem solved, APIs, database schema..." required></textarea>
          </div>
          <div class="grid-3">
            <div class="form-group" style="margin-bottom:0;">
              <label class="form-label">Languages (comma-separated)</label>
              <input id="prj-langs" class="input" placeholder="Python, SQL" />
            </div>
            <div class="form-group" style="margin-bottom:0;">
              <label class="form-label">Frameworks & Tools</label>
              <input id="prj-tools" class="input" placeholder="FastAPI, Docker, PostgreSQL" />
            </div>
            <div class="form-group" style="margin-bottom:0;">
              <label class="form-label">Core Technologies / Concepts</label>
              <input id="prj-techs" class="input" placeholder="REST APIs, Authentication, Testing" />
            </div>
          </div>
          <div class="row-wrap" style="justify-content:space-between;margin-top:6px;">
            <div class="row-wrap">
              <label style="font-size:0.84rem;"><input type="checkbox" id="prj-readme" checked /> Has README</label>
              <label style="font-size:0.84rem;"><input type="checkbox" id="prj-tests" /> Has Automated Tests</label>
              <input id="prj-deploy" class="input" style="width:220px;" placeholder="Deployed URL (optional)" />
            </div>
            <button type="submit" class="btn btn-primary">Add & Evaluate Project</button>
          </div>
        </form>
      </div>

      <div class="grid-2">
        ${projects.map((p) => {
          const ev = p.evaluation || {};
          return `
            <div class="card">
              <div class="row-wrap" style="justify-content:space-between;align-items:flex-start;">
                <div class="row-wrap">
                  ${renderPlatformLogo((p.platform || "github").toLowerCase(), p.platform)}
                  <div>
                    <h4 style="margin:0;font-size:1rem;">${escapeHtml(p.name)}</h4>
                    <div style="font-size:0.78rem;color:var(--text-soft);">${escapeHtml(p.platform)} · ${escapeHtml(p.status)} ${p.isDemo ? "· Demo" : ""}</div>
                  </div>
                </div>
                <span class="badge ${ev.score >= 75 ? "badge-success" : "badge-primary"}">AI Score: ${ev.score || 0}/100</span>
              </div>
              <p style="font-size:0.85rem;margin:10px 0;">${escapeHtml(p.description)}</p>
              <div class="row-wrap" style="margin-bottom:10px;">
                ${[...(p.languages || []), ...(p.frameworks || []), ...(p.technologies || [])].slice(0, 7).map((t) => `<span class="badge badge-neutral">${escapeHtml(t)}</span>`).join("")}
              </div>
              <div class="why-box" style="margin-bottom:10px;"><strong>AI Project Verdict:</strong> ${escapeHtml(ev.verdict || "")}</div>
              <div class="stack-sm" style="font-size:0.8rem;">
                <div><strong>Missing Features:</strong> ${(ev.missingFeatures || []).map(escapeHtml).join(" · ")}</div>
                <div><strong>Technical Improvements:</strong> ${(ev.technicalImprovements || []).map(escapeHtml).join(" · ")}</div>
                <div><strong>Suggested Tech to Learn:</strong> ${(ev.recommendedTechnologies || []).map(escapeHtml).join(", ")}</div>
                <div><strong>Docs Advice:</strong> ${(ev.documentationSuggestions || []).map(escapeHtml).join(" · ")}</div>
                <div><strong>Role-Aligned Idea:</strong> ${(ev.targetRoleProjectIdeas || []).map(escapeHtml).join(" · ")}</div>
              </div>
              <div class="row-wrap" style="margin-top:12px;">
                ${p.repoUrl ? `<a class="btn btn-sm" href="${escapeHtml(p.repoUrl)}" target="_blank" rel="noopener noreferrer">Open Repository</a>` : ""}
                <button class="btn btn-sm reeval-proj-btn" data-id="${escapeHtml(p.id)}">Re-evaluate for ${escapeHtml(state.profile?.targetJobRole)}</button>
              </div>
            </div>
          `;
        }).join("")}
      </div>
    </div>
  `;

  return {
    html,
    mount() {
      const splitCsv = (id) => (document.getElementById(id)?.value || "").split(",").map((s) => s.trim()).filter(Boolean);
      document.getElementById("add-project-form")?.addEventListener("submit", async (e) => {
        e.preventDefault();
        try {
          const res = await apiRequest("/api/projects", {
            method: "POST",
            body: JSON.stringify({
              name: document.getElementById("prj-name")?.value.trim(),
              platform: document.getElementById("prj-plat")?.value,
              repoUrl: document.getElementById("prj-repo")?.value.trim(),
              description: document.getElementById("prj-desc")?.value.trim(),
              languages: splitCsv("prj-langs"),
              frameworks: splitCsv("prj-tools"),
              technologies: splitCsv("prj-techs"),
              hasReadme: document.getElementById("prj-readme")?.checked,
              hasTests: document.getElementById("prj-tests")?.checked,
              deployedUrl: document.getElementById("prj-deploy")?.value.trim(),
            }),
          });
          onStateUpdate(res.state);
          showToast("Project added and evaluated!", "success");
        } catch (err) {
          showToast(err.message, "error");
        }
      });

      document.querySelectorAll(".reeval-proj-btn").forEach((btn) => {
        btn.addEventListener("click", async () => {
          try {
            const res = await apiRequest(`/api/projects/${btn.dataset.id}/evaluate`, { method: "POST", body: JSON.stringify({}) });
            onStateUpdate(res.state);
            showToast("Project re-evaluated against current target role!", "success");
          } catch (e) {
            showToast(e.message, "error");
          }
        });
      });
    },
  };
}

export function renderGoalsView(state, { onStateUpdate }) {
  const goals = state.goals || [];
  const doneCount = goals.filter((g) => g.completed).length;
  const pct = goals.length ? Math.round((doneCount / goals.length) * 100) : 0;

  const html = `
    <div class="stack-lg">
      <div class="grid-3">
        <div class="card"><div class="kpi-label">Preparation Streak</div><div class="kpi-value" style="color:var(--warning);">${state.streakDays || 0} Days</div></div>
        <div class="card"><div class="kpi-label">Completed Goals</div><div class="kpi-value" style="color:var(--success);">${doneCount} / ${goals.length}</div></div>
        <div class="card"><div class="kpi-label">Completion Rate</div><div class="kpi-value" style="color:var(--primary);">${pct}%</div></div>
      </div>

      <div class="card">
        <h3 class="card-title" style="margin-bottom:10px;">Add New Preparation Goal</h3>
        <form id="goal-form" class="row-wrap">
          <input id="goal-title" class="input" style="flex:2;min-width:220px;" placeholder="e.g. Solve 3 Dynamic Programming Medium problems" required />
          <select id="goal-cadence" class="input" style="width:130px;"><option>Daily</option><option>Weekly</option><option>Monthly</option></select>
          <select id="goal-cat" class="input" style="width:170px;"><option>Coding Goals</option><option>Aptitude Goals</option><option>Interview Goals</option><option>Project Goals</option><option>Learning Goals</option></select>
          <button type="submit" class="btn btn-primary">Add Goal</button>
        </form>
      </div>

      <div class="grid-3">
        ${["Daily", "Weekly", "Monthly"].map((cadence) => {
          const items = goals.filter((g) => g.cadence === cadence);
          return `
            <div class="card">
              <div class="card-header">
                <h4 class="card-title">${cadence} Targets</h4>
                <span class="badge badge-neutral">${items.filter((i) => i.completed).length}/${items.length}</span>
              </div>
              <div class="stack-sm">
                ${items.length ? items.map((g) => `
                  <div style="display:flex;align-items:flex-start;justify-content:space-between;gap:8px;padding:8px;border:1px solid var(--border);border-radius:9px;background:var(--bg-subtle);">
                    <label style="display:flex;gap:8px;cursor:pointer;font-size:0.84rem;">
                      <input type="checkbox" class="goal-toggle-chk" data-id="${escapeHtml(g.id)}" ${g.completed ? "checked" : ""} />
                      <span style="${g.completed ? "text-decoration:line-through;color:var(--text-soft);" : ""}">
                        <strong>${escapeHtml(g.title)}</strong><br/>
                        <span style="font-size:0.74rem;color:var(--text-soft);">${escapeHtml(g.category)}</span>
                      </span>
                    </label>
                    <button class="btn btn-sm btn-danger-outline goal-del-btn" data-id="${escapeHtml(g.id)}">×</button>
                  </div>
                `).join("") : `<div style="font-size:0.83rem;color:var(--text-soft);">No ${cadence.toLowerCase()} goals yet.</div>`}
              </div>
            </div>
          `;
        }).join("")}
      </div>
    </div>
  `;

  return {
    html,
    mount() {
      document.getElementById("goal-form")?.addEventListener("submit", async (e) => {
        e.preventDefault();
        try {
          const res = await apiRequest("/api/goals", {
            method: "POST",
            body: JSON.stringify({
              title: document.getElementById("goal-title")?.value.trim(),
              cadence: document.getElementById("goal-cadence")?.value,
              category: document.getElementById("goal-cat")?.value,
            }),
          });
          onStateUpdate(res.state);
          showToast("Goal added!", "success");
        } catch (err) {
          showToast(err.message, "error");
        }
      });

      document.querySelectorAll(".goal-toggle-chk").forEach((chk) => {
        chk.addEventListener("change", async () => {
          try {
            const res = await apiRequest(`/api/goals/${chk.dataset.id}`, {
              method: "PATCH",
              body: JSON.stringify({ completed: chk.checked }),
            });
            onStateUpdate(res.state);
          } catch (err) {
            showToast(err.message, "error");
          }
        });
      });

      document.querySelectorAll(".goal-del-btn").forEach((btn) => {
        btn.addEventListener("click", async () => {
          try {
            const res = await apiRequest(`/api/goals/${btn.dataset.id}`, { method: "DELETE" });
            onStateUpdate(res.state);
          } catch (err) {
            showToast(err.message, "error");
          }
        });
      });
    },
  };
}
