/** Small presentational primitives reused across the console. */

export function Chip({ className = "", children, dot }) {
  return (
    <span
      className={`inline-flex items-center gap-1.5 rounded-full px-2 py-0.5 text-[11px] font-medium ring-1 ring-inset whitespace-nowrap ${className}`}
    >
      {dot && <i className={`h-1.5 w-1.5 shrink-0 rounded-full ${dot}`} />}
      {children}
    </span>
  );
}

export function Button({ variant = "default", size = "md", className = "", children, ...rest }) {
  const variants = {
    default:
      "surface border text-body hover:bg-black/[0.03] dark:hover:bg-white/[0.06] hairline-strong",
    primary:
      "bg-gradient-to-b from-brand-500 to-brand-700 text-white border border-brand-700/40 shadow-md shadow-brand-600/25 enabled:hover:brightness-110 enabled:active:translate-y-px",
    approve:
      "bg-gradient-to-b from-emerald-500 to-emerald-700 text-white border border-emerald-700/40 shadow-md shadow-emerald-600/25 enabled:hover:brightness-110 enabled:active:translate-y-px",
    changes:
      "border border-amber-300 bg-amber-50 text-amber-800 hover:bg-amber-100 dark:border-amber-500/40 dark:bg-amber-500/10 dark:text-amber-200 dark:hover:bg-amber-500/20",
    reject:
      "border border-rose-300 bg-rose-50 text-rose-700 hover:bg-rose-100 dark:border-rose-500/40 dark:bg-rose-500/10 dark:text-rose-200 dark:hover:bg-rose-500/20",
    ghost: "border border-transparent text-muted hover:bg-black/[0.04] dark:hover:bg-white/[0.07]",
    subtle:
      "surface-sunken border hairline text-body hover:bg-black/[0.03] dark:hover:bg-white/[0.06]",
  };
  const sizes = {
    sm: "h-7 px-2.5 text-xs gap-1.5",
    md: "h-9 px-3.5 text-sm gap-2",
    lg: "h-11 px-4 text-sm gap-2",
  };
  return (
    <button
      className={`inline-flex items-center justify-center rounded-lg font-medium transition-all duration-150
        disabled:cursor-not-allowed disabled:opacity-45 ${variants[variant]} ${sizes[size]} ${className}`}
      {...rest}
    >
      {children}
    </button>
  );
}

export function Card({ className = "", children, ...rest }) {
  return (
    <section className={`surface card-shadow rounded-xl2 border ${className}`} {...rest}>
      {children}
    </section>
  );
}

export function CardHeader({ icon, title, hint, right }) {
  return (
    <header className="flex items-center gap-2.5 border-b px-4 py-3 hairline">
      {icon && <span className="text-brand-500 dark:text-brand-300">{icon}</span>}
      <h3 className="text-strong text-sm font-semibold">{title}</h3>
      {hint && <span className="text-muted truncate text-xs">{hint}</span>}
      {right && <div className="ml-auto flex items-center gap-2">{right}</div>}
    </header>
  );
}

/** Live pill for an inline status such as the audit-chain integrity check. */
export function StatusDot({ tone = "neutral", pulse = false }) {
  const tones = {
    ok: "bg-emerald-500 text-emerald-500",
    warn: "bg-amber-500 text-amber-500",
    bad: "bg-rose-500 text-rose-500",
    neutral: "bg-slate-400 text-slate-400",
  };
  return (
    <i
      className={`h-2 w-2 shrink-0 rounded-full ${tones[tone]} ${pulse ? "animate-pulse-ring" : ""}`}
    />
  );
}

export function Kbd({ children }) {
  return (
    <kbd className="surface-sunken hairline-strong text-muted rounded border px-1.5 py-0.5 font-mono text-[10px] leading-4">
      {children}
    </kbd>
  );
}

export function EmptyState({ icon, title, children }) {
  return (
    <div className="flex flex-col items-center justify-center gap-3 px-6 py-16 text-center">
      {icon && (
        <span className="surface-sunken hairline text-muted flex h-12 w-12 items-center justify-center rounded-full border">
          {icon}
        </span>
      )}
      <p className="text-strong text-sm font-semibold">{title}</p>
      {children && <p className="text-muted max-w-sm text-sm">{children}</p>}
    </div>
  );
}

export function Spinner({ size = 16, className = "" }) {
  return (
    <svg
      width={size}
      height={size}
      viewBox="0 0 24 24"
      className={`animate-spin ${className}`}
      aria-hidden="true"
    >
      <circle cx="12" cy="12" r="9" stroke="currentColor" strokeWidth="2.5" opacity="0.2" fill="none" />
      <path
        d="M21 12a9 9 0 00-9-9"
        stroke="currentColor"
        strokeWidth="2.5"
        strokeLinecap="round"
        fill="none"
      />
    </svg>
  );
}

export function SkeletonRow() {
  return (
    <div className="surface hairline rounded-xl2 space-y-2 border p-3">
      <div className="skeleton h-3 w-2/3 rounded" />
      <div className="skeleton h-2.5 w-1/2 rounded" />
      <div className="skeleton h-2.5 w-1/3 rounded" />
    </div>
  );
}
