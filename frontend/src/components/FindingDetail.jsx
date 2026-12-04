import { Button, Card, CardHeader, Chip, EmptyState, Kbd, Spinner } from "./ui.jsx";
import {
  AlertIcon,
  CheckIcon,
  ClockIcon,
  GitMergeIcon,
  LinkIcon,
  ShieldIcon,
  XIcon,
} from "./Icons.jsx";
import DiffView from "./DiffView.jsx";
import AuditTrail from "./AuditTrail.jsx";
import { dirName, fileName, severity, status } from "../lib/display.js";

/** Pass/fail banner for the staging gate (re-scan + differential build). */
function VerificationPanel({ latest, attempts }) {
  const resolved = latest?.verification === "resolved";
  return (
    <Card>
      <CardHeader icon={<ShieldIcon size={16} />} title="Verification gate" />
      <div className="flex items-start gap-3 px-4 py-3.5">
        <span
          className={`mt-0.5 shrink-0 ${resolved ? "text-emerald-600 dark:text-emerald-400" : "text-rose-600 dark:text-rose-400"}`}
        >
          {resolved ? <CheckIcon size={18} /> : <XIcon size={18} />}
        </span>
        <div className="min-w-0">
          <p className="text-strong text-sm font-semibold">
            {resolved ? "Re-scan passed on the staged branch" : `Not verified (${latest?.verification ?? "unknown"})`}
          </p>
          <p className="text-muted mt-1 text-[13px] leading-relaxed">
            {resolved
              ? "The finding is no longer present after the patch, and the project's build and tests still pass. Only a verified fix can be approved."
              : "The patch did not clear the gate, so the approve action stays disabled. The finding needs a human fix."}
          </p>
          <div className="mt-2 flex flex-wrap gap-1.5">
            <Chip className="surface-sunken hairline-strong text-muted ring-transparent">
              {attempts.length} attempt{attempts.length === 1 ? "" : "s"}
            </Chip>
            {latest?.branch && (
              <Chip className="surface-sunken hairline-strong text-muted ring-transparent">
                <span className="font-mono">{latest.branch}</span>
              </Chip>
            )}
          </div>
        </div>
      </div>
    </Card>
  );
}

export default function FindingDetail({
  detail,
  loading,
  role,
  onDecide,
  deciding,
  feedback,
  setFeedback,
  audit,
  auditLoading,
  showAudit,
  onToggleAudit,
  chain,
}) {
  if (loading && !detail) {
    return (
      <div className="text-muted flex items-center gap-2 px-6 py-16 text-sm">
        <Spinner size={16} /> Loading the finding…
      </div>
    );
  }

  if (!detail) {
    return (
      <EmptyState icon={<ShieldIcon size={22} />} title="Select a finding to review">
        Pick one from the list on the left, or move through them with <Kbd>j</Kbd> and{" "}
        <Kbd>k</Kbd>. Each finding shows why it matters, the staged patch, and the verification
        result before you decide.
      </EmptyState>
    );
  }

  const latest = detail.latest;
  const sev = severity(detail.severity);
  const st = status(detail.status);
  const canDecide = role === "reviewer" && detail.status === "awaiting_review";
  const canApprove = canDecide && latest?.verification === "resolved";

  return (
    <div className="animate-rise space-y-3.5">
      {/* ---- heading ---- */}
      <div>
        <div className="flex flex-wrap items-center gap-1.5">
          <Chip className={sev.chip} dot={sev.dot}>
            {detail.cwe_id} · {sev.label}
          </Chip>
          <Chip className={st.chip}>{st.label}</Chip>
          {latest && latest.popia_flag !== "none" && (
            <Chip className="bg-amber-50 text-amber-800 ring-amber-200 dark:bg-amber-500/10 dark:text-amber-300 dark:ring-amber-500/30">
              POPIA exposure: {latest.popia_flag}
            </Chip>
          )}
        </div>
        <h1 className="text-strong mt-2 text-xl leading-tight font-semibold tracking-tight">
          {detail.cwe_name}
        </h1>
        <p className="text-muted mt-1 font-mono text-[12.5px] break-all">
          {dirName(detail.file_path) && (
            <span className="opacity-70">{dirName(detail.file_path)}/</span>
          )}
          <span className="text-body font-medium">{fileName(detail.file_path)}</span>:
          {detail.line_number}
        </p>
      </div>

      {/* ---- offending code ---- */}
      {detail.snippet && (
        <Card className="overflow-hidden">
          <CardHeader icon={<AlertIcon size={16} />} title="Code as it stands" />
          <pre className="surface-sunken max-h-48 overflow-auto px-4 py-3 font-mono text-[12px] leading-[1.55] whitespace-pre">
            {detail.snippet}
          </pre>
        </Card>
      )}

      {/* ---- agent explanation ---- */}
      {latest?.explanation && (
        <Card>
          <CardHeader icon={<ClockIcon size={16} />} title="Why this matters" />
          <p className="text-body px-4 py-3.5 text-[13.5px] leading-relaxed">
            {latest.explanation}
          </p>
        </Card>
      )}

      {latest ? (
        <>
          <DiffView diff={latest.patch_diff} branch={latest.branch} />
          <VerificationPanel latest={latest} attempts={detail.attempts} />
        </>
      ) : (
        <Card>
          <p className="text-muted px-4 py-4 text-sm">No fix attempts recorded for this finding.</p>
        </Card>
      )}

      {/* ---- decision ---- */}
      {canDecide && (
        <Card>
          <CardHeader
            icon={<GitMergeIcon size={16} />}
            title="Your decision"
            hint="the only route to main"
          />
          <div className="space-y-3 px-4 py-3.5">
            <label className="block">
              <span className="text-muted mb-1 block text-xs font-medium">
                Feedback (sent with “Request changes”)
              </span>
              <textarea
                value={feedback}
                onChange={(e) => setFeedback(e.target.value)}
                rows={2}
                placeholder="What should the agent do differently?"
                className="surface-sunken hairline-strong text-body placeholder:text-muted w-full resize-y rounded-lg border px-3 py-2 text-[13px] outline-none"
              />
            </label>
            <div className="flex flex-wrap gap-2">
              <Button
                variant="approve"
                size="lg"
                className="flex-1"
                disabled={!canApprove || deciding}
                onClick={() => onDecide("approve")}
                title={
                  canApprove
                    ? "Merge the staged fix into the base branch"
                    : "Only a fix that passed verification can be approved"
                }
              >
                {deciding ? <Spinner size={15} /> : <CheckIcon size={15} />}
                Approve &amp; merge
              </Button>
              <Button
                variant="changes"
                size="lg"
                className="flex-1"
                disabled={deciding}
                onClick={() => onDecide("request_changes")}
              >
                Request changes
              </Button>
              <Button
                variant="reject"
                size="lg"
                className="flex-1"
                disabled={deciding}
                onClick={() => onDecide("reject")}
              >
                <XIcon size={15} />
                Reject
              </Button>
            </div>
            {!canApprove && (
              <p className="text-muted text-[11px]">
                Approval stays disabled until the staged fix passes the verification gate.
              </p>
            )}
          </div>
        </Card>
      )}

      {role === "developer" && detail.status === "awaiting_review" && (
        <p className="surface hairline text-muted rounded-xl2 border px-4 py-3 text-[13px]">
          You are acting as the <b className="text-body">developer</b>: you can trigger scans and
          read the audit trail, but only a reviewer can decide. Switch role in the top bar.
        </p>
      )}

      {detail.status === "merged" && (
        <p className="flex items-center gap-2 rounded-xl2 border border-emerald-300 bg-emerald-50 px-4 py-3 text-[13px] font-medium text-emerald-800 dark:border-emerald-500/40 dark:bg-emerald-500/10 dark:text-emerald-200">
          <GitMergeIcon size={16} />
          Fix merged into the base branch.
        </p>
      )}

      {/* ---- audit trail ---- */}
      <div>
        <Button variant="subtle" size="sm" onClick={onToggleAudit}>
          <LinkIcon size={14} />
          {showAudit ? "Hide audit trail" : "View audit trail for this finding"}
          <Kbd>t</Kbd>
        </Button>
      </div>
      {showAudit && <AuditTrail entries={audit} loading={auditLoading} chain={chain} />}
    </div>
  );
}
