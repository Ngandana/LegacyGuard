import { BranchIcon, BugIcon, CheckIcon, ScanIcon, ShieldIcon, SparkIcon, UserCheckIcon, XIcon } from "./Icons.jsx";
import { Button } from "./ui.jsx";

/**
 * Live view of a scan moving through the pipeline from the design (Section 3.2.2):
 * detect -> triage & patch -> stage & verify -> human review. Driven by polling
 * GET /scans/{id}; the stage and counts come from the orchestrator itself.
 */
const STAGES = [
  { key: "detect", label: "Static analysis", hint: "pattern rules + Semgrep", icon: BugIcon },
  { key: "triage", label: "Agent triage", hint: "explain + propose a patch", icon: SparkIcon },
  { key: "verify", label: "Stage & verify", hint: "isolated branch, re-scan, build", icon: BranchIcon },
  { key: "review", label: "Human review", hint: "the only route to main", icon: UserCheckIcon },
];

function stageIndex(scan) {
  if (!scan) return -1;
  if (scan.stage === "complete" || scan.status === "complete") return 4;
  if (scan.stage === "triaging") return 1;
  return 0;
}

export default function ScanProgress({ scan, onDismiss }) {
  if (!scan) return null;
  const failed = scan.status === "failed" || scan.status === "interrupted";
  const done = scan.status === "complete";
  const at = stageIndex(scan);
  const pct = done ? 100 : scan.total ? Math.max(4, Math.round((scan.done / scan.total) * 100)) : 4;

  return (
    <section
      className={`surface animate-rise relative overflow-hidden rounded-xl2 border shadow-sm ${
        failed ? "border-rose-300 dark:border-rose-500/40" : done ? "glow-ok" : "glow-brand"
      }`}
      aria-live="polite"
    >
      <div className="flex flex-wrap items-center gap-3 px-4 pt-3.5">
        <span
          className={`flex h-8 w-8 items-center justify-center rounded-lg ${
            failed
              ? "bg-rose-500/10 text-rose-600 dark:text-rose-300"
              : done
                ? "bg-emerald-500/10 text-emerald-600 dark:text-emerald-300"
                : "bg-brand-500/10 text-brand-600 dark:text-brand-200"
          }`}
        >
          {failed ? <XIcon size={16} /> : done ? <CheckIcon size={16} /> : <ScanIcon size={16} className="animate-scan" />}
        </span>
        <div className="min-w-0 flex-1">
          <p className="text-strong text-sm font-semibold">
            {failed
              ? `Scan ${scan.scan_id} ${scan.status}`
              : done
                ? `Scan ${scan.scan_id} complete · ${scan.findings} finding${scan.findings === 1 ? "" : "s"} ready for review`
                : `Scanning ${scan.repo ?? "repository"}…`}
          </p>
          <p className="text-muted truncate font-mono text-[11.5px]">
            {failed
              ? scan.error || "See the activity feed for details."
              : done
                ? "Every proposed fix is staged on its own branch. Nothing has touched the base branch."
                : scan.current
                  ? `${scan.done + 1}/${scan.total} · ${scan.current}`
                  : "Running static analysis over the source tree"}
          </p>
        </div>
        {(done || failed) && (
          <Button variant="ghost" size="sm" onClick={onDismiss} aria-label="Dismiss scan summary">
            <XIcon size={14} />
          </Button>
        )}
      </div>

      <ol className="grid grid-cols-2 gap-2 px-4 pt-3.5 pb-3 md:grid-cols-4">
        {STAGES.map((s, i) => {
          const state = failed && i === Math.max(at, 0) ? "failed" : i < at ? "done" : i === at ? "active" : "todo";
          const Icon = s.icon;
          return (
            <li
              key={s.key}
              className={`stage-pill flex items-center gap-2.5 rounded-lg border px-2.5 py-2 transition-all duration-500 ${
                state === "active"
                  ? "border-brand-300 bg-brand-50 dark:border-brand-400/40 dark:bg-brand-400/10"
                  : state === "done"
                    ? "border-emerald-200 bg-emerald-50/70 dark:border-emerald-500/30 dark:bg-emerald-500/10"
                    : state === "failed"
                      ? "border-rose-200 bg-rose-50 dark:border-rose-500/30 dark:bg-rose-500/10"
                      : "hairline surface-sunken opacity-70"
              }`}
            >
              <span
                className={`relative flex h-7 w-7 shrink-0 items-center justify-center rounded-full ${
                  state === "active"
                    ? "bg-brand-600 text-white"
                    : state === "done"
                      ? "bg-emerald-500 text-white"
                      : state === "failed"
                        ? "bg-rose-500 text-white"
                        : "surface text-muted border hairline"
                }`}
              >
                {state === "active" && <span className="bg-brand-500 absolute inset-0 animate-ping rounded-full opacity-30" />}
                {state === "done" ? <CheckIcon size={14} /> : <Icon size={14} />}
              </span>
              <span className="min-w-0">
                <span className="text-strong block truncate text-[12.5px] font-semibold">{s.label}</span>
                <span className="text-muted block truncate text-[10.5px]">{s.hint}</span>
              </span>
            </li>
          );
        })}
      </ol>

      {/* Progress rail. Indeterminate shimmer while detecting, then real counts. */}
      <div className="surface-sunken relative h-1.5 w-full overflow-hidden">
        <div
          className={`h-full transition-[width] duration-700 ease-out ${
            failed ? "bg-rose-500" : done ? "bg-emerald-500" : "progress-fill"
          }`}
          style={{ width: `${pct}%` }}
        />
      </div>
      {!done && !failed && (
        <p className="text-muted flex items-center gap-1.5 px-4 py-2 text-[11px]">
          <ShieldIcon size={12} />
          Findings appear in the list as each one clears triage. You can start reviewing now.
        </p>
      )}
    </section>
  );
}
