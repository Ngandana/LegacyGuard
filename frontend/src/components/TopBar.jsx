import { Button, Chip, Kbd, Spinner, StatusDot } from "./ui.jsx";
import { KeyboardIcon, MoonIcon, ScanIcon, ShieldIcon, SunIcon } from "./Icons.jsx";

/**
 * Application bar: identity, the scan trigger (developer action), the acting
 * role, live backend + audit-chain health, and the theme toggle.
 */
export default function TopBar({
  repo,
  setRepo,
  onScan,
  scanning,
  role,
  setRole,
  theme,
  toggleTheme,
  online,
  chain,
  onShowShortcuts,
  inputRef,
}) {
  const chainTone = chain == null ? "neutral" : chain.valid ? "ok" : "bad";
  const chainText =
    chain == null
      ? "Audit chain: checking"
      : chain.valid
        ? `Audit chain intact · ${chain.entries} entries`
        : `Audit chain BROKEN at #${chain.broken_at}`;

  return (
    <header className="glass hairline sticky top-0 z-30 shrink-0 border-b">
      <div className="flex flex-wrap items-center gap-3 px-4 py-2.5 lg:flex-nowrap lg:px-6">
        <div className="flex items-center gap-2.5">
          <span className="logo-mark flex h-9 w-9 items-center justify-center rounded-xl text-white">
            <ShieldIcon size={19} />
          </span>
          <div className="leading-tight">
            <div className="text-strong text-[15px] font-semibold tracking-tight">
              Legacy<span className="text-gradient">Guard</span>
            </div>
            <div className="text-muted hidden text-[11px] sm:block">Agentic remediation console</div>
          </div>
        </div>

        {/* Scan trigger. Always acts as the developer, per the actor model. */}
        <form
          className="order-last flex w-full min-w-0 items-center gap-2 lg:order-none lg:w-auto lg:flex-1"
          onSubmit={(e) => {
            e.preventDefault();
            if (repo.trim() && !scanning) onScan();
          }}
        >
          <div className="relative min-w-0 flex-1 lg:max-w-xl">
            <span className="text-muted pointer-events-none absolute top-1/2 left-3 -translate-y-1/2">
              <ScanIcon size={15} />
            </span>
            <input
              ref={inputRef}
              value={repo}
              onChange={(e) => setRepo(e.target.value)}
              placeholder="Path to the target git repository"
              spellCheck={false}
              aria-label="Target repository path"
              className="surface-sunken hairline-strong text-body placeholder:text-muted h-9 w-full rounded-lg border pr-3 pl-9 font-mono text-[13px] outline-none"
            />
          </div>
          <Button
            type="submit"
            variant="primary"
            className="shrink-0"
            disabled={!repo.trim() || scanning}
          >
            {scanning ? <Spinner size={15} /> : <ScanIcon size={15} />}
            {scanning ? "Scanning…" : "Trigger scan"}
          </Button>
        </form>

        <div className="ml-auto flex items-center gap-2 lg:ml-0">
          <div className="hidden items-center gap-2 xl:flex">
            <Chip className="surface-sunken hairline-strong ring-transparent">
              <StatusDot tone={online ? "ok" : "bad"} pulse={online} />
              <span className="text-muted">{online ? "Live · API online" : "API offline"}</span>
            </Chip>
            <Chip
              className="surface-sunken hairline-strong ring-transparent"
              title="SHA-256 hash-chained audit log"
            >
              <StatusDot tone={chainTone} pulse={chainTone === "bad"} />
              <span className="text-muted">{chainText}</span>
            </Chip>
          </div>

          {/* Acting role drives which controls are enabled, matching Figure 6. */}
          <label className="flex items-center gap-2">
            <span className="text-muted sr-only text-xs">Acting as</span>
            <select
              value={role}
              onChange={(e) => setRole(e.target.value)}
              aria-label="Acting as"
              className="surface-sunken hairline-strong text-body h-9 rounded-lg border px-2.5 text-[13px] font-medium outline-none"
            >
              <option value="reviewer">👤 Reviewer</option>
              <option value="developer">💻 Developer</option>
            </select>
          </label>

          <Button variant="ghost" size="sm" onClick={onShowShortcuts} title="Keyboard shortcuts (?)">
            <KeyboardIcon size={16} />
          </Button>
          <Button
            variant="ghost"
            size="sm"
            onClick={toggleTheme}
            title={theme === "dark" ? "Switch to light theme" : "Switch to dark theme"}
            aria-label="Toggle colour theme"
          >
            {theme === "dark" ? <SunIcon size={16} /> : <MoonIcon size={16} />}
          </Button>
        </div>
      </div>
      {/* Indeterminate beam along the bar's bottom edge while a scan runs. */}
      {scanning && <div className="scan-beam" aria-hidden="true" />}
    </header>
  );
}

export function ShortcutsDialog({ open, onClose }) {
  if (!open) return null;
  const rows = [
    ["j / ↓", "Next finding"],
    ["k / ↑", "Previous finding"],
    ["a", "Approve & merge (reviewer, verified only)"],
    ["c", "Request changes"],
    ["x", "Reject"],
    ["t", "Toggle the audit trail"],
    ["/", "Focus the repository path"],
    ["d", "Toggle dark mode"],
    ["Esc", "Close this dialog / clear selection"],
  ];
  return (
    <div
      className="fixed inset-0 z-50 flex items-center justify-center bg-black/40 p-4 backdrop-blur-sm"
      onClick={onClose}
      role="presentation"
    >
      <div
        className="surface animate-rise w-full max-w-md rounded-xl2 border shadow-2xl"
        onClick={(e) => e.stopPropagation()}
        role="dialog"
        aria-modal="true"
        aria-label="Keyboard shortcuts"
      >
        <header className="flex items-center gap-2 border-b px-4 py-3 hairline">
          <KeyboardIcon size={16} />
          <h3 className="text-strong text-sm font-semibold">Keyboard shortcuts</h3>
          <Button variant="ghost" size="sm" className="ml-auto" onClick={onClose}>
            Esc
          </Button>
        </header>
        <dl className="divide-y hairline">
          {rows.map(([key, what]) => (
            <div key={key} className="flex items-center justify-between gap-4 px-4 py-2">
              <dt className="text-body text-sm">{what}</dt>
              <dd>
                <Kbd>{key}</Kbd>
              </dd>
            </div>
          ))}
        </dl>
      </div>
    </div>
  );
}
