/**
 * Crisp inline SVG platform brand logos + consistent fallback badge.
 */

const LOGO_META = {
  leetcode: { bg: "#FFF7ED", fg: "#EA580C", text: "LC", accent: "#FFA116" },
  geeksforgeeks: { bg: "#ECFDF5", fg: "#15803D", text: "GfG", accent: "#2F8D46" },
  codeforces: { bg: "#EFF6FF", fg: "#1D4ED8", text: "CF", accent: "#1F8ACB" },
  hackerrank: { bg: "#ECFDF5", fg: "#047857", text: "HR", accent: "#00EA64" },
  codechef: { bg: "#FEF3C7", fg: "#78350F", text: "CC", accent: "#5B4638" },
  indiabix: { bg: "#F0FDF4", fg: "#166534", text: "BIX", accent: "#4A7C59" },
  prepinsta: { bg: "#ECFDF5", fg: "#065F46", text: "PI", accent: "#10B981" },
  faceprep: { bg: "#FFFBEB", fg: "#B45309", text: "FP", accent: "#F59E0B" },
  testbook: { bg: "#F0F9FF", fg: "#0369A1", text: "TB", accent: "#0EA5E9" },
  pramp: { bg: "#EEF2FF", fg: "#4338CA", text: "PR", accent: "#6366F1" },
  interviewingio: { bg: "#FDF2F8", fg: "#BE185D", text: "i.io", accent: "#EC4899" },
  github: { bg: "#F1F5F9", fg: "#0F172A", text: "GH", accent: "#24292E" },
  gitlab: { bg: "#FFF7ED", fg: "#C2410C", text: "GL", accent: "#FC6D26" },
  bitbucket: { bg: "#EFF6FF", fg: "#1D4ED8", text: "BB", accent: "#0052CC" },
  nptel: { bg: "#FEF2F2", fg: "#991B1B", text: "NPTEL", accent: "#B91C1C" },
  swayam: { bg: "#FFF7ED", fg: "#C2410C", text: "SWM", accent: "#EA580C" },
  coursera: { bg: "#EFF6FF", fg: "#0056D2", text: "C", accent: "#0056D2" },
  edx: { bg: "#F1F5F9", fg: "#02262B", text: "edX", accent: "#02262B" },
  udemy: { bg: "#FAF5FF", fg: "#7E22CE", text: "U", accent: "#A435F0" },
  microsoft_learn: { bg: "#F0F9FF", fg: "#0078D4", text: "MS", accent: "#0078D4" },
  aws: { bg: "#FFFBEB", fg: "#B45309", text: "AWS", accent: "#FF9900" },
  cisco: { bg: "#ECFEFF", fg: "#0E7490", text: "CISCO", accent: "#049FD9" },
  freecodecamp: { bg: "#0A0A23", fg: "#FFFFFF", text: "fCC", accent: "#FFFFFF" },
  hackerearth: { bg: "#EEF2FF", fg: "#323754", text: "HE", accent: "#323754" },
  kaggle: { bg: "#ECFEFF", fg: "#0284C7", text: "K", accent: "#20BEFF" },
  python: { bg: "#EFF6FF", fg: "#2563EB", text: "Py", accent: "#3776AB" },
  react: { bg: "#ECFEFF", fg: "#0891B2", text: "Re", accent: "#61DAFB" },
  security: { bg: "#FFF1F2", fg: "#BE123C", text: "SEC", accent: "#E11D48" },
  resume: { bg: "#F5F3FF", fg: "#6D28D9", text: "CV", accent: "#7C3AED" },
};

export function renderPlatformLogo(logoKey, name = "Web") {
  const key = String(logoKey || "").toLowerCase();
  if (key === "github") {
    return `<div class="platform-logo-box" title="${name}" style="background:#0f172a;border-color:#0f172a;">
      <svg width="22" height="22" viewBox="0 0 24 24" fill="#ffffff" aria-hidden="true"><path d="M12 .5C5.65.5.5 5.65.5 12c0 5.08 3.29 9.39 7.86 10.91.58.11.79-.25.79-.56v-2.02c-3.2.7-3.87-1.36-3.87-1.36-.52-1.33-1.28-1.68-1.28-1.68-1.05-.72.08-.7.08-.7 1.16.08 1.77 1.19 1.77 1.19 1.03 1.77 2.71 1.26 3.37.96.1-.75.4-1.26.73-1.55-2.55-.29-5.24-1.28-5.24-5.68 0-1.25.45-2.28 1.18-3.08-.12-.29-.51-1.46.11-3.04 0 0 .97-.31 3.17 1.18a11 11 0 0 1 5.76 0c2.2-1.49 3.16-1.18 3.16-1.18.63 1.58.24 2.75.12 3.04.74.8 1.18 1.83 1.18 3.08 0 4.41-2.69 5.38-5.26 5.67.41.36.78 1.06.78 2.14v3.17c0 .31.21.67.8.56A11.51 11.51 0 0 0 23.5 12C23.5 5.65 18.35.5 12 .5Z"/></svg>
    </div>`;
  }
  const m = LOGO_META[key] || {
    bg: "#EEF2FF",
    fg: "#4338CA",
    text: (name || "WB").slice(0, 2).toUpperCase(),
    accent: "#4F46E5",
  };
  const fontSize = m.text.length >= 4 ? "9px" : m.text.length === 3 ? "10.5px" : "13px";
  return `<div class="platform-logo-box" title="${name}" style="background:${m.bg};border-color:${m.accent}33;">
    <svg width="38" height="38" viewBox="0 0 38 38" aria-hidden="true">
      <rect x="0" y="0" width="38" height="4" fill="${m.accent}" />
      <text x="19" y="24" text-anchor="middle" fill="${m.fg}" font-family="Inter, sans-serif" font-weight="800" font-size="${fontSize}">${m.text}</text>
    </svg>
  </div>`;
}
