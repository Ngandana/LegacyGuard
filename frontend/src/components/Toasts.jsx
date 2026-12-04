import { AlertIcon, CheckIcon, XIcon } from "./Icons.jsx";

const TONES = {
  success: {
    ring: "ring-emerald-200 dark:ring-emerald-500/30",
    accent: "text-emerald-600 dark:text-emerald-400",
    icon: <CheckIcon size={16} />,
  },
  error: {
    ring: "ring-rose-200 dark:ring-rose-500/30",
    accent: "text-rose-600 dark:text-rose-400",
    icon: <AlertIcon size={16} />,
  },
  info: {
    ring: "ring-brand-200 dark:ring-brand-400/30",
    accent: "text-brand-600 dark:text-brand-300",
    icon: <AlertIcon size={16} />,
  },
};

/** Transient notifications, stacked bottom-right. */
export default function Toasts({ toasts, dismiss }) {
  if (!toasts.length) return null;
  return (
    <div
      className="pointer-events-none fixed right-4 bottom-4 z-40 flex w-[min(24rem,calc(100vw-2rem))] flex-col gap-2"
      role="status"
      aria-live="polite"
    >
      {toasts.map((t) => {
        const tone = TONES[t.tone] ?? TONES.info;
        return (
          <div
            key={t.id}
            className={`surface animate-slide-in pointer-events-auto flex items-start gap-2.5 rounded-xl2 border px-3.5 py-3 shadow-lg ring-1 ${tone.ring}`}
          >
            <span className={`mt-0.5 shrink-0 ${tone.accent}`}>{tone.icon}</span>
            <p className="text-body flex-1 text-[13px] leading-relaxed break-words">{t.message}</p>
            <button
              onClick={() => dismiss(t.id)}
              aria-label="Dismiss"
              className="text-muted hover:text-body -mt-0.5 -mr-1 shrink-0 rounded p-1"
            >
              <XIcon size={14} />
            </button>
          </div>
        );
      })}
    </div>
  );
}
