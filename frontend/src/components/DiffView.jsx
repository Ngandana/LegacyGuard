import { useMemo, useState } from "react";
import { Button, Card, CardHeader, Chip } from "./ui.jsx";
import { AlertIcon, CheckIcon, CopyIcon, FileIcon } from "./Icons.jsx";
import { diffStats, parseDiff } from "../lib/display.js";

const LINE_STYLE = {
  add: "bg-emerald-50 text-emerald-900 dark:bg-emerald-500/10 dark:text-emerald-100",
  del: "bg-rose-50 text-rose-900 dark:bg-rose-500/10 dark:text-rose-100",
  hunk: "text-brand-600 dark:text-brand-300 surface-sunken font-medium",
  meta: "text-muted",
  context: "text-body",
};

const GUTTER = { add: "+", del: "−", hunk: "", meta: "", context: "" };

/** Unified-diff viewer with a copy button and an add/remove count. */
export default function DiffView({ diff, branch }) {
  const [copied, setCopied] = useState(false);
  const lines = useMemo(() => parseDiff(diff), [diff]);
  const { added, removed } = useMemo(() => diffStats(lines), [lines]);

  const copy = async () => {
    try {
      await navigator.clipboard.writeText(diff);
      setCopied(true);
      setTimeout(() => setCopied(false), 1600);
    } catch {
      setCopied(false);
    }
  };

  if (!diff) {
    return (
      <Card>
        <CardHeader icon={<AlertIcon size={16} />} title="Proposed fix" />
        <div className="flex items-start gap-3 px-4 py-4">
          <span className="mt-0.5 text-amber-600 dark:text-amber-400">
            <AlertIcon size={18} />
          </span>
          <div>
            <p className="text-strong text-sm font-medium">
              No automated fix was produced — this needs human attention.
            </p>
            <p className="text-muted mt-1 text-[13px] leading-relaxed">
              The rule that raised this finding is marked as not auto-patchable: the change spans
              application design rather than a single line, so the agent reports and explains it
              instead of editing code.
            </p>
          </div>
        </div>
      </Card>
    );
  }

  return (
    <Card className="overflow-hidden">
      <CardHeader
        icon={<FileIcon size={16} />}
        title="Proposed fix"
        hint={branch ? `staged on ${branch}` : undefined}
        right={
          <>
            <Chip className="bg-emerald-50 text-emerald-700 ring-emerald-200 dark:bg-emerald-500/10 dark:text-emerald-300 dark:ring-emerald-500/30">
              +{added}
            </Chip>
            <Chip className="bg-rose-50 text-rose-700 ring-rose-200 dark:bg-rose-500/10 dark:text-rose-300 dark:ring-rose-500/30">
              −{removed}
            </Chip>
            <Button variant="ghost" size="sm" onClick={copy} title="Copy the diff">
              {copied ? <CheckIcon size={14} /> : <CopyIcon size={14} />}
              {copied ? "Copied" : "Copy"}
            </Button>
          </>
        }
      />
      {/* One scroller for the whole block. `w-max min-w-full` lets each row's
          background run the full scrolled width instead of stopping short. */}
      <div className="max-h-96 overflow-auto">
        <pre className="w-max min-w-full font-mono text-[12px] leading-[1.55]">
          {lines.map((l) => (
            <div key={l.key} className={`flex w-full ${LINE_STYLE[l.type]}`}>
              <span
                className="text-muted hairline sticky left-0 w-7 shrink-0 border-r text-center select-none"
                aria-hidden="true"
              >
                {GUTTER[l.type]}
              </span>
              <code className="px-3 whitespace-pre">{l.raw || " "}</code>
            </div>
          ))}
        </pre>
      </div>
    </Card>
  );
}
