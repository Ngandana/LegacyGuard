import { useCallback, useEffect, useMemo, useRef, useState } from "react";
import { api } from "./api.js";
import TopBar, { ShortcutsDialog } from "./components/TopBar.jsx";
import Overview from "./components/Overview.jsx";
import Sidebar from "./components/Sidebar.jsx";
import FindingDetail from "./components/FindingDetail.jsx";
import Toasts from "./components/Toasts.jsx";
import ScanProgress from "./components/ScanProgress.jsx";
import ActivityFeed from "./components/ActivityFeed.jsx";

/* ---------------------------------------------------------------- theme ---- */

function useTheme() {
  const [theme, setTheme] = useState(() => {
    try {
      const saved = localStorage.getItem("lg-theme");
      if (saved === "light" || saved === "dark") return saved;
    } catch {
      /* private mode or blocked storage — fall through to the OS preference */
    }
    return window.matchMedia?.("(prefers-color-scheme: dark)").matches ? "dark" : "light";
  });

  useEffect(() => {
    document.documentElement.classList.toggle("dark", theme === "dark");
    try {
      localStorage.setItem("lg-theme", theme);
    } catch {
      /* not fatal: the theme simply will not persist */
    }
  }, [theme]);

  // Stable identity: the keyboard effect depends on this, and a fresh function
  // each render would tear down and re-add the window listener every time.
  const toggle = useCallback(() => setTheme((t) => (t === "dark" ? "light" : "dark")), []);
  return [theme, toggle];
}

/* --------------------------------------------------------------- toasts ---- */

function useToasts() {
  const [toasts, setToasts] = useState([]);
  const dismiss = useCallback((id) => setToasts((ts) => ts.filter((t) => t.id !== id)), []);
  const push = useCallback(
    (message, tone = "info") => {
      const id = Date.now() + Math.random();
      setToasts((ts) => [...ts, { id, message, tone }]);
      setTimeout(() => dismiss(id), tone === "error" ? 8000 : 5000);
    },
    [dismiss],
  );
  return { toasts, push, dismiss };
}

/* ------------------------------------------------------------------ app ---- */

export default function App() {
  const [theme, toggleTheme] = useTheme();
  const { toasts, push, dismiss } = useToasts();

  const [role, setRole] = useState("reviewer");
  const [repo, setRepo] = useState("");

  const [findings, setFindings] = useState([]);
  const [groups, setGroups] = useState([]);
  const [listLoading, setListLoading] = useState(true);

  // The selected finding lives in the URL (?finding=3) so a reviewer can send a
  // colleague a link straight to it, and a refresh keeps the place.
  const [selected, setSelected] = useState(() => {
    const id = Number(new URLSearchParams(window.location.search).get("finding"));
    return Number.isInteger(id) && id > 0 ? id : null;
  });
  const [detail, setDetail] = useState(null);
  const [detailLoading, setDetailLoading] = useState(false);
  const [deciding, setDeciding] = useState(false);
  const [feedback, setFeedback] = useState("");

  const [showAudit, setShowAudit] = useState(false);
  const [audit, setAudit] = useState(null);
  const [auditLoading, setAuditLoading] = useState(false);

  const [online, setOnline] = useState(true);
  const [chain, setChain] = useState(null);
  const [shortcutsOpen, setShortcutsOpen] = useState(false);

  // Live state: the scan being followed, the audit feed, and what just arrived.
  const [scan, setScan] = useState(null);
  const [feed, setFeed] = useState([]);
  const [feedLoading, setFeedLoading] = useState(true);
  const [freshLogs, setFreshLogs] = useState(() => new Set());
  const [freshFindings, setFreshFindings] = useState(() => new Set());
  const [visible, setVisible] = useState(() => !document.hidden);
  const lastLog = useRef(0);
  const knownFindings = useRef(null);

  const repoInput = useRef(null);

  /* ---- data loading ---- */

  const refresh = useCallback(async () => {
    try {
      const [list, grouped] = await Promise.all([api.findings(), api.groups()]);
      // Flag findings that were not there last time, so new arrivals glow briefly.
      if (knownFindings.current) {
        const added = list.filter((f) => !knownFindings.current.has(f.id)).map((f) => f.id);
        if (added.length) {
          setFreshFindings(new Set(added));
          setTimeout(() => setFreshFindings(new Set()), 4000);
        }
      }
      knownFindings.current = new Set(list.map((f) => f.id));
      setFindings(list);
      setGroups(grouped);
      setOnline(true);
    } catch (e) {
      setOnline(e.status !== 0);
      push(e.message, "error");
    } finally {
      setListLoading(false);
    }
  }, [push]);

  const refreshChain = useCallback(() => {
    api.verifyChain().then(setChain).catch(() => setChain(null));
  }, []);

  useEffect(() => {
    refresh();
    refreshChain();
    // Pick a running scan back up after a page refresh.
    api
      .scans(1)
      .then(([latest]) => latest?.status === "running" && setScan(latest))
      .catch(() => {});
  }, [refresh, refreshChain]);

  useEffect(() => {
    const onVis = () => setVisible(!document.hidden);
    document.addEventListener("visibilitychange", onVis);
    return () => document.removeEventListener("visibilitychange", onVis);
  }, []);

  /* ---- live polling ---- */

  const scanning = scan?.status === "running";

  const pollActivity = useCallback(async () => {
    try {
      const rows = await api.activity(lastLog.current, 40);
      setOnline(true);
      if (!rows.length) return;
      const first = lastLog.current === 0;
      lastLog.current = rows[0].log_id;
      setFeed((prev) => [...rows, ...prev].slice(0, 80));
      if (!first) {
        setFreshLogs(new Set(rows.map((r) => r.log_id)));
        // Something happened (here or in another tab): bring the list and chain up to date.
        refresh();
        refreshChain();
      }
    } catch (e) {
      if (e.status === 0) setOnline(false);
    } finally {
      setFeedLoading(false);
    }
  }, [refresh, refreshChain]);

  const pollScan = useCallback(async () => {
    if (!scan || scan.status !== "running") return;
    try {
      const s = await api.scanStatus(scan.scan_id);
      setScan(s);
      if (s.status === "complete") {
        push(`Scan ${s.scan_id} complete: ${s.findings} finding${s.findings === 1 ? "" : "s"} staged for review.`, "success");
        refresh();
        refreshChain();
      } else if (s.status !== "running") {
        push(`Scan ${s.scan_id} ${s.status}${s.error ? `: ${s.error}` : ""}`, "error");
      }
    } catch (e) {
      if (e.status === 0) setOnline(false);
    }
  }, [scan, push, refresh, refreshChain]);

  // Fast while a scan runs, relaxed when idle, stopped when the tab is hidden.
  // The tick lives in a ref so the timer restarts only when the cadence changes.
  const tick = useRef(null);
  tick.current = () => {
    pollActivity();
    pollScan();
  };
  useEffect(() => {
    if (!visible) return;
    tick.current();
    const t = setInterval(() => tick.current(), scanning ? 1000 : 4000);
    return () => clearInterval(t);
  }, [visible, scanning]);

  useEffect(() => {
    const url = new URL(window.location.href);
    if (selected) url.searchParams.set("finding", selected);
    else url.searchParams.delete("finding");
    window.history.replaceState(null, "", url);
  }, [selected]);

  // Load the selected finding's detail; drop the response if the selection moved on.
  useEffect(() => {
    if (!selected) {
      setDetail(null);
      return;
    }
    let live = true;
    setDetailLoading(true);
    setShowAudit(false);
    setAudit(null);
    setFeedback("");
    api
      .finding(selected)
      .then((d) => live && setDetail(d))
      .catch((e) => live && push(e.message, "error"))
      .finally(() => live && setDetailLoading(false));
    return () => {
      live = false;
    };
  }, [selected, push]);

  /* ---- actions ---- */

  const runScan = useCallback(async () => {
    try {
      const r = await api.scan(repo.trim());
      setScan({ scan_id: r.scan_id, status: "running", stage: "detecting", done: 0, total: 0, findings: 0 });
      push(`Scan ${r.scan_id} started. Follow it live below.`, "info");
    } catch (e) {
      push(e.message, "error");
    }
  }, [repo, push]);

  const decide = useCallback(
    async (decision) => {
      if (!selected) return;
      setDeciding(true);
      try {
        const updated = await api.decide(selected, decision, feedback);
        setDetail(updated);
        setFeedback("");
        push(
          decision === "approve"
            ? `Fix merged into the base branch (${updated.file_path}).`
            : `Decision recorded: ${decision.replace("_", " ")}.`,
          decision === "approve" ? "success" : "info",
        );
        await refresh();
        refreshChain();
        if (showAudit) {
          api.audit(selected).then(setAudit).catch(() => {});
        }
      } catch (e) {
        push(e.message, "error");
      } finally {
        setDeciding(false);
      }
    },
    [selected, feedback, push, refresh, refreshChain, showAudit],
  );

  const toggleAudit = useCallback(() => {
    if (showAudit) {
      setShowAudit(false);
      return;
    }
    setShowAudit(true);
    if (!audit) {
      setAuditLoading(true);
      api
        .audit(selected)
        .then(setAudit)
        .catch((e) => push(e.message, "error"))
        .finally(() => setAuditLoading(false));
    }
  }, [showAudit, audit, selected, push]);

  /* ---- keyboard shortcuts ---- */

  const ids = useMemo(() => findings.map((f) => f.id), [findings]);

  useEffect(() => {
    const onKey = (e) => {
      if (e.metaKey || e.ctrlKey || e.altKey) return;
      const tag = e.target.tagName;
      const typing = tag === "INPUT" || tag === "TEXTAREA" || tag === "SELECT";

      if (e.key === "Escape") {
        if (shortcutsOpen) setShortcutsOpen(false);
        else if (typing) e.target.blur();
        else setSelected(null);
        return;
      }
      if (typing) return;

      const move = (step) => {
        if (!ids.length) return;
        e.preventDefault();
        const at = ids.indexOf(selected);
        const next = at === -1 ? 0 : Math.min(Math.max(at + step, 0), ids.length - 1);
        setSelected(ids[next]);
      };

      switch (e.key) {
        case "j":
        case "ArrowDown":
          return move(1);
        case "k":
        case "ArrowUp":
          return move(-1);
        case "/":
          e.preventDefault();
          return repoInput.current?.focus();
        case "d":
          return toggleTheme();
        case "?":
          return setShortcutsOpen(true);
        case "t":
          if (selected) toggleAudit();
          return;
        case "a":
          if (detail?.status === "awaiting_review" && role === "reviewer" && detail.latest?.verification === "resolved")
            decide("approve");
          return;
        case "c":
          if (detail?.status === "awaiting_review" && role === "reviewer") decide("request_changes");
          return;
        case "x":
          if (detail?.status === "awaiting_review" && role === "reviewer") decide("reject");
          return;
        default:
          return;
      }
    };
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, [ids, selected, detail, role, decide, toggleAudit, toggleTheme, shortcutsOpen]);

  /* ---- render ---- */

  return (
    // On large screens the shell is a fixed-height app frame with two
    // independently scrolling panes; below that it is an ordinary flowing page.
    <div className="flex min-h-screen flex-col overflow-x-hidden lg:h-screen lg:min-h-0 lg:overflow-hidden">
      <TopBar
        repo={repo}
        setRepo={setRepo}
        onScan={runScan}
        scanning={scanning}
        role={role}
        setRole={setRole}
        theme={theme}
        toggleTheme={toggleTheme}
        online={online}
        chain={chain}
        onShowShortcuts={() => setShortcutsOpen(true)}
        inputRef={repoInput}
      />

      {/* minmax(0,1fr): without it the track takes the min-content width of the
          widest diff line and the whole page overflows sideways. */}
      <div className="grid min-h-0 min-w-0 flex-1 lg:grid-cols-[23rem_minmax(0,1fr)] lg:overflow-hidden xl:grid-cols-[22rem_minmax(0,1fr)_21rem]">
        <Sidebar
          findings={findings}
          groups={groups}
          selected={selected}
          onSelect={setSelected}
          loading={listLoading}
          freshIds={freshFindings}
        />

        <main className="min-w-0 space-y-4 p-4 lg:overflow-y-auto lg:p-6">
          <ScanProgress scan={scan} onDismiss={() => setScan(null)} />
          <Overview findings={findings} groups={groups} />
          <FindingDetail
            detail={detail}
            loading={detailLoading}
            role={role}
            onDecide={decide}
            deciding={deciding}
            feedback={feedback}
            setFeedback={setFeedback}
            audit={audit}
            auditLoading={auditLoading}
            showAudit={showAudit}
            onToggleAudit={toggleAudit}
            chain={chain}
          />
          {/* Below xl the feed sits under the detail; at xl it gets its own column. */}
          <ActivityFeed
            className="max-h-96 xl:hidden"
            entries={feed}
            loading={feedLoading}
            live={online && visible}
            freshIds={freshLogs}
            onSelect={setSelected}
          />
        </main>

        <aside className="hidden min-h-0 p-4 pl-0 xl:flex xl:flex-col">
          <ActivityFeed
            className="flex-1"
            entries={feed}
            loading={feedLoading}
            live={online && visible}
            freshIds={freshLogs}
            onSelect={setSelected}
          />
        </aside>
      </div>

      <Toasts toasts={toasts} dismiss={dismiss} />
      <ShortcutsDialog open={shortcutsOpen} onClose={() => setShortcutsOpen(false)} />
    </div>
  );
}
