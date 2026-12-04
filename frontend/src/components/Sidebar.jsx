import { useMemo, useState } from "react";
import { Chip, EmptyState, SkeletonRow } from "./ui.jsx";
import { ChevronIcon, LayersIcon, SearchIcon, ShieldIcon } from "./Icons.jsx";
import { fileName, severity, shortName, status } from "../lib/display.js";

const FILTERS = [
  { key: "all", label: "All" },
  { key: "awaiting_review", label: "Awaiting" },
  { key: "merged", label: "Merged" },
  { key: "high", label: "High" },
];

/** One row in the findings list. */
function FindingRow({ f, active, onSelect, fresh }) {
  const sev = severity(f.severity);
  const st = status(f.status);
  return (
    <button
      onClick={() => onSelect(f.id)}
      aria-current={active ? "true" : undefined}
      className={`group relative w-full rounded-xl2 border px-3 py-2.5 text-left transition-all duration-200 ${
        active
          ? "border-brand-400 bg-brand-50 shadow-sm dark:border-brand-400/50 dark:bg-brand-400/10"
          : "hairline surface hover:-translate-y-px hover:shadow-md hover:shadow-black/5 dark:hover:bg-white/[0.04]"
      } ${fresh ? "animate-new-finding" : ""}`}
    >
      {/* Severity rides a left edge bar as well as the chip, so severity is
          never carried by colour in one place only. */}
      <span
        className={`absolute top-2.5 bottom-2.5 left-0 w-[3px] rounded-full ${sev.bar}`}
        aria-hidden="true"
      />
      <div className="min-w-0 pl-2">
        <div className="flex items-start justify-between gap-2">
          {/* min-w-0 lets a long CWE name wrap instead of widening the row. */}
          <span className="text-strong min-w-0 text-[13px] leading-snug font-semibold break-words">
            {shortName(f.cwe_name)}
          </span>
          <Chip className={`${sev.chip} shrink-0`} dot={sev.dot}>
            {sev.label}
          </Chip>
        </div>
        {fresh && (
          <span className="bg-brand-600 absolute -top-1.5 right-2 rounded-full px-1.5 py-px text-[9px] font-bold tracking-wider text-white uppercase shadow">
            new
          </span>
        )}
        <div className="text-muted mt-1 truncate font-mono text-[11px]">
          {fileName(f.file_path)}:{f.line_number}
        </div>
        <div className="mt-1.5 flex items-center gap-1.5">
          <Chip className={st.chip}>{st.label}</Chip>
          {f.verification === "resolved" && (
            <Chip className="bg-emerald-50 text-emerald-700 ring-emerald-200 dark:bg-emerald-500/10 dark:text-emerald-300 dark:ring-emerald-500/30">
              ✓ verified
            </Chip>
          )}
        </div>
      </div>
    </button>
  );
}

/** Collapsible root-cause group — the reviewer-fatigue mitigation. */
function RootCauseCard({ g, onSelect, selected }) {
  const [open, setOpen] = useState(false);
  const sev = severity(g.severity);
  return (
    <div className="surface hairline rounded-xl2 border">
      <button
        onClick={() => setOpen((v) => !v)}
        aria-expanded={open}
        className="flex w-full items-start gap-2 px-3 py-2.5 text-left"
      >
        <span className={`mt-1 h-1.5 w-1.5 shrink-0 rounded-full ${sev.dot}`} aria-hidden="true" />
        <span className="min-w-0 flex-1">
          <span className="text-strong block text-[12.5px] leading-snug font-semibold">
            {g.root_cause}
          </span>
          <span className="text-muted mt-0.5 block text-[11px]">
            {g.cwe_id} · {g.count} location{g.count === 1 ? "" : "s"} · {g.verified_fixes} verified
            fix{g.verified_fixes === 1 ? "" : "es"}
          </span>
        </span>
        <span className={`text-muted mt-0.5 transition-transform ${open ? "rotate-90" : ""}`}>
          <ChevronIcon size={14} />
        </span>
      </button>
      {open && (
        <ul className="hairline animate-rise border-t px-2 py-1.5">
          {g.finding_ids.map((id, i) => (
            <li key={id}>
              <button
                onClick={() => onSelect(id)}
                className={`w-full truncate rounded-lg px-2 py-1 text-left font-mono text-[11px] ${
                  selected === id
                    ? "bg-brand-100 text-brand-800 dark:bg-brand-400/15 dark:text-brand-200"
                    : "text-muted hover:bg-black/[0.04] dark:hover:bg-white/[0.06]"
                }`}
              >
                {g.locations[i]}
              </button>
            </li>
          ))}
        </ul>
      )}
    </div>
  );
}

export default function Sidebar({ findings, groups, selected, onSelect, loading, freshIds = new Set() }) {
  const [query, setQuery] = useState("");
  const [filter, setFilter] = useState("all");
  const [tab, setTab] = useState("findings");

  const visible = useMemo(() => {
    const q = query.trim().toLowerCase();
    return findings.filter((f) => {
      if (filter === "high" && f.severity !== "High") return false;
      if (filter !== "all" && filter !== "high" && f.status !== filter) return false;
      if (!q) return true;
      return `${f.cwe_name} ${f.cwe_id} ${f.file_path} ${f.severity}`.toLowerCase().includes(q);
    });
  }, [findings, query, filter]);

  return (
    <aside className="surface hairline flex min-h-0 min-w-0 flex-col border-b lg:h-full lg:overflow-hidden lg:border-r lg:border-b-0">
      {/* Tabs: per-occurrence list, or grouped by root cause. */}
      <div className="hairline flex shrink-0 gap-1 border-b px-3 pt-3">
        {[
          { key: "findings", label: `Findings (${findings.length})`, icon: <ShieldIcon size={14} /> },
          { key: "groups", label: `Root causes (${groups.length})`, icon: <LayersIcon size={14} /> },
        ].map((t) => (
          <button
            key={t.key}
            onClick={() => setTab(t.key)}
            className={`-mb-px flex items-center gap-1.5 rounded-t-lg border-b-2 px-2.5 py-2 text-xs font-medium transition-colors ${
              tab === t.key
                ? "border-brand-500 text-brand-700 dark:border-brand-300 dark:text-brand-200"
                : "text-muted border-transparent hover:text-body"
            }`}
          >
            {t.icon}
            {t.label}
          </button>
        ))}
      </div>

      {tab === "findings" && (
        <div className="hairline shrink-0 space-y-2 border-b px-3 py-2.5">
          <div className="relative">
            <span className="text-muted pointer-events-none absolute top-1/2 left-2.5 -translate-y-1/2">
              <SearchIcon size={14} />
            </span>
            <input
              value={query}
              onChange={(e) => setQuery(e.target.value)}
              placeholder="Filter by CWE, file or severity"
              aria-label="Filter findings"
              className="surface-sunken hairline-strong text-body placeholder:text-muted h-8 w-full rounded-lg border pr-2 pl-8 text-xs outline-none"
            />
          </div>
          <div className="flex flex-wrap gap-1">
            {FILTERS.map((f) => (
              <button
                key={f.key}
                onClick={() => setFilter(f.key)}
                className={`rounded-full px-2.5 py-1 text-[11px] font-medium transition-colors ${
                  filter === f.key
                    ? "bg-brand-600 text-white"
                    : "surface-sunken hairline-strong text-muted border hover:text-body"
                }`}
              >
                {f.label}
              </button>
            ))}
          </div>
        </div>
      )}

      <div className="min-h-0 flex-1 space-y-2 overflow-y-auto p-3">
        {loading && (
          <>
            <SkeletonRow />
            <SkeletonRow />
            <SkeletonRow />
          </>
        )}

        {!loading && tab === "groups" && (
          <>
            <p className="text-muted px-1 pb-1 text-[11px] leading-relaxed">
              One entry per underlying cause rather than one per occurrence, so a single design
              gap is reviewed once.
            </p>
            {groups.map((g) => (
              <RootCauseCard key={g.rule_id} g={g} onSelect={onSelect} selected={selected} />
            ))}
            {!groups.length && (
              <EmptyState icon={<LayersIcon size={20} />} title="No root causes yet">
                Trigger a scan to group findings by cause.
              </EmptyState>
            )}
          </>
        )}

        {!loading && tab === "findings" && (
          <>
            {visible.map((f) => (
              <FindingRow key={f.id} f={f} active={selected === f.id} onSelect={onSelect} fresh={freshIds.has(f.id)} />
            ))}
            {!visible.length && (
              <EmptyState
                icon={<SearchIcon size={20} />}
                title={findings.length ? "Nothing matches that filter" : "No findings yet"}
              >
                {findings.length
                  ? "Clear the search box or pick a different status."
                  : "Enter a repository path above and trigger a scan."}
              </EmptyState>
            )}
          </>
        )}
      </div>
    </aside>
  );
}
