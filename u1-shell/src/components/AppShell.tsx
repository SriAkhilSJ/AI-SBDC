// AppShell: two-column layout (history sidebar + main), phone drawer with
// focus management (first item focused on open, Esc closes, focus returns to ☰).
import { useEffect, useRef, useState } from "react";
import { HistoryPanel } from "./HistoryPanel";

export function AppShell({
  activeRunId,
  refreshKey,
  saveNotice,
  onOpen,
  onNewResearch,
  children,
}: {
  activeRunId: string | null;
  refreshKey?: string;
  saveNotice: string | null;
  onOpen(runId: string): void;
  onNewResearch(): void;
  children: React.ReactNode;
}): React.ReactElement {
  const [drawerOpen, setDrawerOpen] = useState(false);
  const toggleRef = useRef<HTMLButtonElement>(null);
  const drawerRef = useRef<HTMLElement>(null);

  useEffect(() => {
    if (!drawerOpen) return;
    const first = drawerRef.current?.querySelector<HTMLElement>(
      "[data-testid='history-item'], [data-testid='history-empty'] button",
    );
    first?.focus();
    const onKey = (e: KeyboardEvent) => {
      if (e.key === "Escape") {
        setDrawerOpen(false);
        toggleRef.current?.focus();
      }
    };
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, [drawerOpen]);

  const panel = (
    <HistoryPanel
      activeRunId={activeRunId}
      refreshKey={refreshKey ?? ""}
      onOpen={(id) => {
        onOpen(id);
        setDrawerOpen(false);
      }}
      onNewResearch={() => {
        onNewResearch();
        setDrawerOpen(false);
      }}
      saveNotice={saveNotice}
    />
  );

  return (
    <div className="shell" data-testid="app-shell">
      <button
        type="button"
        className="drawer-toggle"
        data-testid="drawer-toggle"
        aria-expanded={drawerOpen}
        aria-label="Open report history"
        ref={toggleRef}
        onClick={() => setDrawerOpen((v) => !v)}
      >
        ☰
      </button>

      <aside className="sidebar sidebar-desktop">{panel}</aside>

      {drawerOpen && (
        <>
          <div
            className="drawer-overlay"
            onClick={() => {
              setDrawerOpen(false);
              toggleRef.current?.focus();
            }}
          />
          <aside
            className="sidebar sidebar-drawer"
            data-testid="history-drawer"
            ref={drawerRef as React.RefObject<HTMLElement>}
          >
            {panel}
          </aside>
        </>
      )}

      <main className="main">{children}</main>
    </div>
  );
}
