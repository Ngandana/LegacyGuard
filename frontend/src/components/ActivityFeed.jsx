import { useEffect, useState } from "react";
import { Card, CardHeader, SkeletonRow } from "./ui.jsx";
import { ActivityIcon, BranchIcon, BugIcon, GitMergeIcon, ScanIcon, SparkIcon, UserCheckIcon } from "./Icons.jsx";
import { actionLabel, actionMeta, relativeTime } from "../lib/display.js";

const KIND_ICON = {
  scan: ScanIcon,
  finding: BugIcon,
  agent: SparkIcon,
  fix: BranchIcon,
  merge: GitMergeIcon,
  human: UserCheckIcon,
};

const TONE = {
  ok: "bg-emerald-500/12 text-emerald-600 ring-emerald-500/25 dark:text-emerald-300",
  warn: "bg-amber-500/12 text-amber-600 ring-amber-500/25 dark:text-amber-300",
  bad: "bg-rose-500/12 text-rose-600 ring-rose-500/25 dark:text-rose-300",
  brand: "bg-brand-500/12 text-brand-600 ring-brand-500/25 dark:text-brand-200",
  neutral: "bg-slate-500/10 text-slate-600 ring-slate-500/20 dark:text-slate-300",
};

/** Re-render every 20s so "just now" ages without a refetch. */
function useTick(ms = 20000) {
  const [, setN] = useState(0);
  useEffect(() => {
    const t = setInterval(() => setN((n) => n + 1), ms);
    return () => clearInterval(t);
  }, [ms]);
}

/**
 * Live, newest-first stream of the hash-chained audit log across all findings.
 * Every line is a real audit entry, so the feed doubles as evidence that the
 * pipeline did what the console claims.
 */
export default function ActivityFeed({ entries, loading, live, freshIds, onSelect, className = "" }) {
  useTick();
  return (
    <Card className={`flex min-h-0 flex-col overflow-hidden ${className}`}>
      <CardHeader
        icon={<ActivityIcon size={16} />}
        title="Live activity"
        right={
          <span
            className={`inline-flex items-center gap-1.5 rounded-full px-2 py-0.5 text-[10px] font-bold tracking-wider uppercase ${
              live
                ? "bg-emerald-500/10 text-emerald-600 dark:text-emerald-300"
                : "bg-slate-500/10 text-slate-500"
            }`}
          >
            <span className="relative flex h-1.5 w-1.5">
              {live && <span className="absolute inline-flex h-full w-full animate-ping rounded-full bg-emerald-400 opacity-75" />}
              <span className={`relative inline-flex h-1.5 w-1.5 rounded-full ${live ? "bg-emerald-500" : "bg-slate-400"}`} />
            </span>
            {live ? "Live" : "Paused"}
          </span>
        }
      />
      <div className="min-h-0 flex-1 overflow-y-auto">
        {loading && !entries.length ? (
          <div className="space-y-2 p-3">
            <SkeletonRow />
            <SkeletonRow />
          </div>
        ) : !entries.length ? (
          <p className="text-muted px-4 py-8 text-center text-[13px]">
            Nothing yet. Trigger a scan and each step of the pipeline streams in here.
          </p>
        ) : (
          <ol className="relative px-3 py-2">
            {entries.map((e) => {
              const meta = actionMeta(e.action);
              const tone = e.action === "fix_attempt" && /: resolved\b/.test(e.detail) ? "ok" : meta.tone;
              const Icon = KIND_ICON[meta.kind] ?? ActivityIcon;
              const clickable = e.finding_id != null;
              return (
                <li key={e.log_id} className={freshIds.has(e.log_id) ? "animate-feed-in" : ""}>
                  <button
                    type="button"
                    disabled={!clickable}
                    onClick={() => clickable && onSelect(e.finding_id)}
                    className="group flex w-full gap-2.5 rounded-lg px-1.5 py-1.5 text-left transition-colors enabled:hover:bg-black/[0.03] disabled:cursor-default dark:enabled:hover:bg-white/[0.04]"
                  >
                    <span
                      className={`mt-0.5 flex h-6 w-6 shrink-0 items-center justify-center rounded-md ring-1 ring-inset ${TONE[tone]}`}
                    >
                      <Icon size={13} />
                    </span>
                    <span className="min-w-0 flex-1">
                      <span className="flex items-baseline justify-between gap-2">
                        <span className="text-strong truncate text-[12.5px] font-semibold">
                          {actionLabel(e.action)}
                          {clickable && <span className="text-muted ml-1 font-normal">#{e.finding_id}</span>}
                        </span>
                        <span className="text-muted shrink-0 text-[10.5px] tabular-nums">
                          {relativeTime(e.timestamp)}
                        </span>
                      </span>
                      <span className="text-muted block truncate text-[11.5px]" title={e.detail}>
                        {e.actor} · {e.detail}
                      </span>
                    </span>
                  </button>
                </li>
              );
            })}
          </ol>
        )}
      </div>
    </Card>
  );
}
