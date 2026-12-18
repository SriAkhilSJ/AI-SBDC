// S14/S17 shell: banner header, theme toggle, skip link, minimal history
// sidebar, mobile drawer with focus trap/Escape/focus return, accessible
// per-run Delete and failed-planning Try again actions.
import { useEffect, useRef } from "react";
import type { RefObject } from "react";
import type { HistoryEntry } from "./HistoryIndex";
import type { ConversationStatus } from "./ResearchDeskReducer";
import { trapTabKey } from "./focus";
import { themeToggleLabel, type Theme } from "./theme";

export function StatusPill({
  label,
  tone,
  testId,
}: {
  label: string;
  tone: "neutral" | "active" | "success" | "warn" | "danger";
  testId?: string;
}): React.ReactElement {
  const icon =
    tone === "success" ? "✓" : tone === "danger" ? "✕" : tone === "warn" ? "!" : tone === "active" ? "◌" : "•";
  return (
    <span className={`v2-status-pill v2-status-${tone}`} data-testid={testId} data-status={label}>
      <span aria-hidden="true">{icon}</span> {label}
    </span>
  );
}

function statusTone(status: HistoryEntry["status"]): "neutral" | "active" | "success" | "warn" | "danger" {
  if (status === "Completed") return "success";
  if (status === "Completed with limitations" || status === "Stopped with limitations") return "warn";
  if (status === "Failed" || status === "Rejected") return "danger";
  if (status === "Planning" || status === "Awaiting approval" || status === "In progress") return "active";
  return "neutral";
}

function HistoryList({
  history,
  historyUnavailable,
  activeCapability,
  onNewResearch,
  onOpenRun,
  onDeleteRun,
  onRetryRun,
}: {
  history: HistoryEntry[];
  historyUnavailable: boolean;
  activeCapability: string | null;
  onNewResearch(): void;
  onOpenRun(entry: HistoryEntry): void;
  onDeleteRun(entry: HistoryEntry, trigger: HTMLElement): void;
  onRetryRun(entry: HistoryEntry): void;
}): React.ReactElement {
  return (
    <>
      <div className="v2-brand-block">
        <div className="v2-brand">AI-SBDC</div>
        <div className="v2-brand-sub">Research Desk</div>
      </div>
      <button
        type="button"
        className="v2-button v2-button-primary v2-new-research"
        data-testid="new-research"
        onClick={onNewResearch}
      >
        + New research
      </button>
      <h2 className="v2-history-heading">HISTORY</h2>
      {historyUnavailable ? (
        <p className="v2-history-unavailable" role="status">
          History unavailable this session.
        </p>
      ) : history.length === 0 ? (
        <div className="v2-history-empty" data-testid="history-empty">
          <p>No research yet. Start with an idea above.</p>
        </div>
      ) : (
        <ul className="v2-history-list" aria-label="Research history">
          {history.map((entry) => {
            const current = entry.capability === activeCapability;
            return (
              <li key={entry.capability} className="v2-history-row" data-testid="history-item-row">
                <button
                  type="button"
                  className="v2-history-open"
                  data-testid="history-item"
                  aria-current={current ? "true" : undefined}
                  aria-label={`Open research run: ${entry.label} — ${entry.status}`}
                  onClick={() => onOpenRun(entry)}
                >
                  <span className="v2-history-label">{entry.label}</span>
                  <StatusPill label={entry.status} tone={statusTone(entry.status)} testId="history-status" />
                </button>
                <div className="v2-history-actions">
                  {entry.retryAllowed && (
                    <button
                      type="button"
                      className="v2-link-button"
                      data-testid="history-retry"
                      aria-label={`Try again for failed planning run: ${entry.label}`}
                      onClick={() => onRetryRun(entry)}
                    >
                      Try again
                    </button>
                  )}
                  <button
                    type="button"
                    className="v2-link-button v2-danger-link"
                    data-testid="history-delete"
                    aria-label={`Delete research run: ${entry.label}`}
                    onClick={(e) => onDeleteRun(entry, e.currentTarget)}
                  >
                    <span aria-hidden="true">🗑 </span>
                    Delete
                  </button>
                </div>
              </li>
            );
          })}
        </ul>
      )}
    </>
  );
}

export function V2Shell({
  theme,
  onToggleTheme,
  history,
  historyUnavailable,
  activeCapability,
  conversationStatus,
  drawerOpen,
  onDrawerChange,
  onNewResearch,
  onOpenRun,
  onDeleteRun,
  onRetryRun,
  onSkipToComposer,
  children,
}: {
  theme: Theme;
  onToggleTheme(): void;
  history: HistoryEntry[];
  historyUnavailable: boolean;
  activeCapability: string | null;
  conversationStatus: ConversationStatus | null;
  drawerOpen: boolean;
  onDrawerChange(open: boolean): void;
  onNewResearch(): void;
  onOpenRun(entry: HistoryEntry): void;
  onDeleteRun(entry: HistoryEntry, trigger: HTMLElement): void;
  onRetryRun(entry: HistoryEntry): void;
  onSkipToComposer(): void;
  children: React.ReactNode;
}): React.ReactElement {
  const menuRef = useRef<HTMLButtonElement>(null);
  const drawerRef = useRef<HTMLElement>(null);
  const drawerCloseRef = useRef<HTMLButtonElement>(null);

  useEffect(() => {
    if (!drawerOpen) return;
    const first =
      drawerRef.current?.querySelector<HTMLElement>("[data-testid='history-item'], [data-testid='new-research']") ??
      drawerCloseRef.current;
    first?.focus();
    const onKey = (e: KeyboardEvent): void => {
      if (e.key === "Escape") {
        e.preventDefault();
        onDrawerChange(false);
        menuRef.current?.focus();
        return;
      }
      trapTabKey(e, drawerRef.current);
    };
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, [drawerOpen, onDrawerChange]);

  const closeDrawer = (): void => {
    onDrawerChange(false);
    menuRef.current?.focus();
  };

  return (
    <div className="v2-shell" data-testid="research-desk-shell" data-theme={theme}>
      <a
        href="#v2-composer"
        className="v2-skip-link"
        data-testid="skip-link"
        onClick={(e) => {
          e.preventDefault();
          onSkipToComposer();
        }}
      >
        Skip to composer
      </a>
      <header className="v2-header" role="banner" data-testid="global-header">
        <button
          type="button"
          className="v2-icon-button v2-menu-button"
          data-testid="menu-button"
          aria-label="Menu"
          aria-expanded={drawerOpen}
          aria-controls="v2-history-drawer"
          ref={menuRef}
          onClick={() => onDrawerChange(!drawerOpen)}
        >
          <span aria-hidden="true">☰</span> Menu
        </button>
        <span className="v2-header-brand" aria-hidden="true">
          AI-SBDC
        </span>
        {conversationStatus && (
          <span className="v2-header-status" data-testid="conversation-status">
            <StatusPill
              label={conversationStatus}
              tone={
                conversationStatus === "Completed"
                  ? "success"
                  : conversationStatus === "Failed" || conversationStatus === "Rejected"
                    ? "danger"
                    : conversationStatus === "Completed with limitations" ||
                        conversationStatus === "Stopped with limitations"
                      ? "warn"
                      : "active"
              }
              testId="conversation-status-pill"
            />
          </span>
        )}
        <button
          type="button"
          className="v2-theme-toggle"
          data-testid="theme-toggle"
          aria-label={themeToggleLabel(theme)}
          onClick={onToggleTheme}
        >
          <span aria-hidden="true">{theme === "dark" ? "☀" : "☾"}</span>{" "}
          <span className="v2-theme-label">{themeToggleLabel(theme)}</span>
        </button>
      </header>

      <div className="v2-body">
        <aside className="v2-sidebar v2-sidebar-desktop" aria-label="Research history sidebar" data-testid="sidebar">
          <HistoryList
            history={history}
            historyUnavailable={historyUnavailable}
            activeCapability={activeCapability}
            onNewResearch={onNewResearch}
            onOpenRun={onOpenRun}
            onDeleteRun={onDeleteRun}
            onRetryRun={onRetryRun}
          />
        </aside>

        {drawerOpen && (
          <>
            <div className="v2-drawer-overlay" data-testid="drawer-overlay" onClick={closeDrawer} />
            <aside
              id="v2-history-drawer"
              className="v2-sidebar v2-drawer"
              aria-label="Research history sidebar"
              data-testid="history-drawer"
              ref={drawerRef as RefObject<HTMLElement>}
            >
              <div className="v2-drawer-head">
                <button
                  type="button"
                  className="v2-icon-button"
                  data-testid="drawer-close"
                  aria-label="Close history menu"
                  ref={drawerCloseRef}
                  onClick={closeDrawer}
                >
                  ×
                </button>
              </div>
              <HistoryList
                history={history}
                historyUnavailable={historyUnavailable}
                activeCapability={activeCapability}
                onNewResearch={() => {
                  onDrawerChange(false);
                  onNewResearch();
                }}
                onOpenRun={(entry) => {
                  onDrawerChange(false);
                  onOpenRun(entry);
                }}
                onDeleteRun={onDeleteRun}
                onRetryRun={(entry) => {
                  onDrawerChange(false);
                  onRetryRun(entry);
                }}
              />
            </aside>
          </>
        )}

        <main className="v2-main" aria-label="AI-SBDC conversation" data-testid="conversation-main">
          {children}
        </main>
      </div>
    </div>
  );
}
