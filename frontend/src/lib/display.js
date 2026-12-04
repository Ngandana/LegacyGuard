/** Presentation helpers shared across components. */

export const SEVERITY = {
  High: {
    label: "High",
    dot: "bg-rose-500",
    text: "text-rose-700 dark:text-rose-300",
    chip: "bg-rose-50 text-rose-700 ring-rose-200 dark:bg-rose-500/10 dark:text-rose-300 dark:ring-rose-500/30",
    bar: "bg-rose-500",
  },
  Medium: {
    label: "Medium",
    dot: "bg-amber-500",
    text: "text-amber-700 dark:text-amber-300",
    chip: "bg-amber-50 text-amber-800 ring-amber-200 dark:bg-amber-500/10 dark:text-amber-300 dark:ring-amber-500/30",
    bar: "bg-amber-500",
  },
  Low: {
    label: "Low",
    dot: "bg-sky-500",
    text: "text-sky-700 dark:text-sky-300",
    chip: "bg-sky-50 text-sky-700 ring-sky-200 dark:bg-sky-500/10 dark:text-sky-300 dark:ring-sky-500/30",
    bar: "bg-sky-500",
  },
};

export const severity = (name) => SEVERITY[name] ?? SEVERITY.Low;

export const STATUS = {
  awaiting_review: {
    label: "Awaiting review",
    chip: "bg-brand-50 text-brand-700 ring-brand-200 dark:bg-brand-400/10 dark:text-brand-200 dark:ring-brand-400/30",
  },
  merged: {
    label: "Merged",
    chip: "bg-emerald-50 text-emerald-700 ring-emerald-200 dark:bg-emerald-500/10 dark:text-emerald-300 dark:ring-emerald-500/30",
  },
  rejected: {
    label: "Rejected",
    chip: "bg-rose-50 text-rose-700 ring-rose-200 dark:bg-rose-500/10 dark:text-rose-300 dark:ring-rose-500/30",
  },
  changes_requested: {
    label: "Changes requested",
    chip: "bg-amber-50 text-amber-800 ring-amber-200 dark:bg-amber-500/10 dark:text-amber-300 dark:ring-amber-500/30",
  },
  open: {
    label: "Open",
    chip: "bg-slate-100 text-slate-600 ring-slate-200 dark:bg-white/5 dark:text-slate-300 dark:ring-white/10",
  },
};

export const status = (key) =>
  STATUS[key] ?? { label: String(key ?? "unknown").replace(/_/g, " "), chip: STATUS.open.chip };

/** "CWE-798 Use of Hard-coded Credentials (CWE-798)" -> short display title. */
export const shortName = (cweName = "") => cweName.split(" (")[0];

/** "targets/app/src/Config.java" -> "Config.java" */
export const fileName = (path = "") => path.split(/[\\/]/).pop();

export const dirName = (path = "") => {
  const parts = path.split(/[\\/]/);
  parts.pop();
  return parts.join("/");
};

/** ISO timestamp -> "14:32:08" */
export const clockTime = (iso = "") => {
  const d = new Date(iso);
  return Number.isNaN(d.getTime()) ? iso.slice(11, 19) : d.toTimeString().slice(0, 8);
};

/** ISO timestamp -> "3 min ago" */
export function relativeTime(iso) {
  const then = new Date(iso).getTime();
  if (Number.isNaN(then)) return "";
  const secs = Math.round((Date.now() - then) / 1000);
  if (secs < 45) return "just now";
  const plural = (n, word) => `${n} ${word}${n === 1 ? "" : "s"} ago`;
  if (secs < 3600) return plural(Math.round(secs / 60), "min");
  if (secs < 86400) return plural(Math.round(secs / 3600), "hour");
  return plural(Math.round(secs / 86400), "day");
}

/** Audit action keys -> sentence case without the underscores. */
export const actionLabel = (action = "") =>
  action.replace(/_/g, " ").replace(/^./, (c) => c.toUpperCase());

/**
 * Split a unified diff into typed lines so the viewer can colour them without
 * pulling in a diff library.
 */
export function parseDiff(text) {
  if (!text) return [];
  return text.replace(/\r\n/g, "\n").split("\n").map((raw, i) => {
    let type = "context";
    if (/^(diff |index |--- |\+\+\+ |new file|deleted file|similarity|rename )/.test(raw)) type = "meta";
    else if (raw.startsWith("@@")) type = "hunk";
    else if (raw.startsWith("+")) type = "add";
    else if (raw.startsWith("-")) type = "del";
    return { key: i, raw, type };
  });
}

export const diffStats = (lines) => ({
  added: lines.filter((l) => l.type === "add").length,
  removed: lines.filter((l) => l.type === "del").length,
});

/**
 * Audit action -> how the live feed draws it. `tone` picks the dot colour and
 * `kind` the icon, so a reviewer can scan the feed without reading every line.
 */
export function actionMeta(action = "") {
  if (action.startsWith("scan_fail") || action === "scan_interrupted") return { tone: "bad", kind: "scan" };
  if (action.startsWith("scan")) return { tone: "brand", kind: "scan" };
  if (action === "finding_recorded") return { tone: "warn", kind: "finding" };
  if (action === "explanation_generated") return { tone: "brand", kind: "agent" };
  if (action === "fix_attempt") return { tone: "neutral", kind: "fix" };
  if (action === "merged") return { tone: "ok", kind: "merge" };
  if (action === "escalated" || action === "triage_failed") return { tone: "warn", kind: "human" };
  if (action === "reviewed") return { tone: "ok", kind: "human" };
  return { tone: "neutral", kind: "fix" };
}
