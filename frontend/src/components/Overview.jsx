import { useEffect, useRef, useState } from "react";
import { Card } from "./ui.jsx";
import { BugIcon, CheckIcon, GitMergeIcon, UserCheckIcon } from "./Icons.jsx";

/**
 * Headline figures for the remediation pipeline, plus one segmented bar for
 * the status split. Numbers count up when they change so a live scan reads as
 * movement rather than a silent swap.
 */

const STATUS_PARTS = [
  { key: "awaiting_review", label: "Awaiting review", color: "var(--chart-awaiting)" },
  { key: "merged", label: "Merged", color: "var(--chart-merged)" },
  { key: "changes_requested", label: "Changes requested", color: "var(--chart-changes)" },
  { key: "rejected", label: "Rejected", color: "var(--chart-rejected)" },
];

/** Ease a number toward its target over ~600ms. */
function useCountUp(target, ms = 600) {
  const [value, setValue] = useState(target);
  const shown = useRef(target);
  useEffect(() => {
    const start = performance.now();
    const a = shown.current;
    if (a === target) return;
    let raf;
    const step = (now) => {
      const t = Math.min(1, (now - start) / ms);
      const eased = 1 - Math.pow(1 - t, 3);
      shown.current = Math.round(a + (target - a) * eased);
      setValue(shown.current);
      if (t < 1) raf = requestAnimationFrame(step);
    };
    raf = requestAnimationFrame(step);
    // Frames stall in hidden or throttled tabs; never leave a stale figure on screen.
    const settle = setTimeout(() => {
      shown.current = target;
      setValue(target);
    }, ms + 150);
    return () => {
      cancelAnimationFrame(raf);
      clearTimeout(settle);
    };
  }, [target, ms]);
  return value;
}

const ACCENTS = {
  brand: "from-brand-500/15 text-brand-600 dark:text-brand-200",
  amber: "from-amber-500/15 text-amber-600 dark:text-amber-300",
  emerald: "from-emerald-500/15 text-emerald-600 dark:text-emerald-300",
  violet: "from-violet-500/15 text-violet-600 dark:text-violet-300",
};

function StatTile({ label, value, support, icon, accent = "brand", children }) {
  const shown = useCountUp(value);
  return (
    <Card className="tile group relative overflow-hidden px-4 py-3.5">
      {/* Soft corner wash in the tile's accent: identity without a heavy fill. */}
      <div
        className={`pointer-events-none absolute -top-10 -right-10 h-32 w-32 rounded-full bg-gradient-to-br to-transparent blur-xl ${ACCENTS[accent]}`}
        aria-hidden="true"
      />
      <div className="relative flex items-start justify-between gap-3">
        <div className="min-w-0">
          <dt className="text-muted text-xs font-medium">{label}</dt>
          <dd className="text-strong mt-1.5 text-3xl leading-none font-semibold tracking-tight tabular-nums">
            {shown}
          </dd>
        </div>
        {children ?? (
          <span
            className={`surface-sunken flex h-9 w-9 shrink-0 items-center justify-center rounded-lg border hairline ${ACCENTS[accent].split(" ").slice(1).join(" ")}`}
          >
            {icon}
          </span>
        )}
      </div>
      {support && <p className="text-muted relative mt-2 text-[11px]">{support}</p>}
    </Card>
  );
}

/** Small ring gauge for the verified share. */
function Ring({ pct }) {
  const r = 15;
  const c = 2 * Math.PI * r;
  return (
    <svg width="40" height="40" viewBox="0 0 40 40" className="shrink-0 -rotate-90" aria-hidden="true">
      <circle cx="20" cy="20" r={r} fill="none" strokeWidth="4" style={{ stroke: "var(--surface-sunken)" }} />
      <circle
        cx="20"
        cy="20"
        r={r}
        fill="none"
        strokeWidth="4"
        strokeLinecap="round"
        strokeDasharray={c}
        strokeDashoffset={c * (1 - pct / 100)}
        className="stroke-emerald-500 transition-[stroke-dashoffset] duration-700 ease-out"
      />
    </svg>
  );
}

export default function Overview({ findings, groups }) {
  const total = findings.length;
  const by = (pred) => findings.filter(pred).length;

  const verified = by((f) => f.verification === "resolved");
  const awaiting = by((f) => f.status === "awaiting_review");
  const merged = by((f) => f.status === "merged");
  const high = by((f) => f.severity === "High");
  const verifiedPct = total ? Math.round((verified / total) * 100) : 0;

  const counts = STATUS_PARTS.map((p) => ({ ...p, count: by((f) => f.status === p.key) }));
  const accounted = counts.reduce((n, p) => n + p.count, 0);
  if (total > accounted) {
    counts.push({ key: "open", label: "In triage", color: "var(--surface-border-strong)", count: total - accounted });
  }
  const present = counts.filter((p) => p.count > 0);

  return (
    <div className="grid gap-3 sm:grid-cols-2 2xl:grid-cols-4">
      <StatTile
        label="Findings detected"
        value={total}
        icon={<BugIcon size={17} />}
        accent="brand"
        support={`${high} high severity · ${groups.length} root cause${groups.length === 1 ? "" : "s"}`}
      />
      <StatTile
        label="Awaiting human review"
        value={awaiting}
        icon={<UserCheckIcon size={17} />}
        accent="amber"
        support="Nothing reaches main without a decision"
      />
      <StatTile
        label="Fixes verified by re-scan"
        value={verified}
        accent="emerald"
        support={total ? `${verifiedPct}% of findings passed the gate` : "Run a scan to populate"}
      >
        <div className="relative flex items-center justify-center">
          <Ring pct={verifiedPct} />
          <span className="absolute text-emerald-600 dark:text-emerald-300">
            <CheckIcon size={14} />
          </span>
        </div>
      </StatTile>
      <StatTile
        label="Merged to main"
        value={merged}
        icon={<GitMergeIcon size={17} />}
        accent="violet"
        support="Reviewer-approved only"
      />

      <Card className="px-4 py-3 sm:col-span-2 2xl:col-span-4">
        <div className="flex items-baseline justify-between gap-3">
          <h3 className="text-strong text-sm font-semibold">Remediation status</h3>
          <span className="text-muted text-xs">
            {total} finding{total === 1 ? "" : "s"} in the pipeline
          </span>
        </div>

        {total === 0 ? (
          <div
            className="mt-3 h-2 w-full rounded-full"
            style={{ background: "var(--surface-sunken)" }}
            role="img"
            aria-label="No findings yet"
          />
        ) : (
          <>
            <div
              className="mt-3 flex h-2 w-full gap-[2px] overflow-hidden rounded-full"
              role="img"
              aria-label={present.map((p) => `${p.label}: ${p.count}`).join(", ")}
            >
              {present.map((p) => (
                <span
                  key={p.key}
                  className="h-full rounded-full transition-[width] duration-700 ease-out"
                  style={{ width: `${(p.count / total) * 100}%`, background: p.color }}
                  title={`${p.label}: ${p.count}`}
                />
              ))}
            </div>
            <ul className="mt-2.5 flex flex-wrap gap-x-4 gap-y-1">
              {present.map((p) => (
                <li key={p.key} className="flex items-center gap-1.5 text-[11px]">
                  <i className="h-2 w-2 shrink-0 rounded-full" style={{ background: p.color }} />
                  <span className="text-body">{p.label}</span>
                  <span className="text-muted font-medium">{p.count}</span>
                </li>
              ))}
            </ul>
          </>
        )}
      </Card>
    </div>
  );
}
