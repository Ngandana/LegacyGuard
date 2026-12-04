import { Card, CardHeader, Chip, Spinner } from "./ui.jsx";
import { LinkIcon } from "./Icons.jsx";
import { actionLabel, clockTime, relativeTime } from "../lib/display.js";

/**
 * Append-only audit trail for one finding, drawn as a timeline. Every entry is
 * a link in the SHA-256 chain, so the footer states that it cannot be edited.
 */
export default function AuditTrail({ entries, loading, chain }) {
  return (
    <Card>
      <CardHeader
        icon={<LinkIcon size={16} />}
        title="Audit trail"
        hint="append-only, hash-chained"
        right={
          chain && (
            <Chip
              className={
                chain.valid
                  ? "bg-emerald-50 text-emerald-700 ring-emerald-200 dark:bg-emerald-500/10 dark:text-emerald-300 dark:ring-emerald-500/30"
                  : "bg-rose-50 text-rose-700 ring-rose-200 dark:bg-rose-500/10 dark:text-rose-300 dark:ring-rose-500/30"
              }
              dot={chain.valid ? "bg-emerald-500" : "bg-rose-500"}
            >
              {chain.valid ? `Chain verified · ${chain.entries}` : `Broken at #${chain.broken_at}`}
            </Chip>
          )
        }
      />

      {loading ? (
        <div className="text-muted flex items-center gap-2 px-4 py-6 text-sm">
          <Spinner size={15} /> Loading the trail…
        </div>
      ) : !entries?.length ? (
        <p className="text-muted px-4 py-6 text-sm">No entries recorded for this finding.</p>
      ) : (
        <ol className="px-4 py-3">
          {entries.map((e, i) => (
            <li key={e.log_id} className="flex gap-3">
              {/* Spine: a dot per entry, joined by a line except after the last. */}
              <div className="flex flex-col items-center pt-1.5">
                <span className="bg-brand-400 dark:bg-brand-300 h-2 w-2 shrink-0 rounded-full" />
                {i < entries.length - 1 && (
                  <span className="hairline-strong w-px flex-1 border-l" aria-hidden="true" />
                )}
              </div>
              <div className={`min-w-0 flex-1 ${i < entries.length - 1 ? "pb-3.5" : ""}`}>
                <div className="flex flex-wrap items-baseline gap-x-2">
                  <span className="text-strong text-[13px] font-semibold">
                    {actionLabel(e.action)}
                  </span>
                  <span
                    className="text-muted font-mono text-[11px] tabular-nums"
                    title={relativeTime(e.timestamp)}
                  >
                    {clockTime(e.timestamp)}
                  </span>
                  <span className="text-muted text-[11px]">· {e.actor}</span>
                </div>
                <p className="text-body mt-0.5 text-[13px] leading-relaxed break-words">
                  {e.detail}
                </p>
              </div>
            </li>
          ))}
        </ol>
      )}

      <footer className="hairline surface-sunken text-muted rounded-b-xl2 border-t px-4 py-2 text-[11px] italic">
        Each entry stores the hash of the one before it. Editing or deleting any entry breaks the
        chain, which <code className="font-mono not-italic">GET /audit/verify</code> detects.
      </footer>
    </Card>
  );
}
