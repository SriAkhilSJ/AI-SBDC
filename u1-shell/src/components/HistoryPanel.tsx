// HistoryPanel: sidebar list (newest first: sector + place + relative time),
// empty state CTA, unavailable degradation, non-blocking save notice.
import { useEffect, useState } from "react";
import { HistoryStore, type HistoryMeta } from "../lib/HistoryStore";

function relativeTime(iso: string): string {
  const diff = Date.now() - Date.parse(iso);
  if (Number.isNaN(diff)) return "";
  const mins = Math.floor(diff / 60000);
  if (mins < 1) return "just now";
  if (mins < 60) return `${mins}m ago`;
  const hours = Math.floor(mins / 60);
  if (hours < 24) return `${hours}h ago`;
  return `${Math.floor(hours / 24)}d ago`;
}

export function HistoryPanel({
  activeRunId,
  refreshKey,
  onOpen,
  onNewResearch,
  saveNotice,
}: {
  activeRunId: string | null;
  refreshKey: string;
  onOpen(runId: string): void;
  onNewResearch(): void;
  saveNotice: string | null;
}): React.ReactElement {
  const [items, setItems] = useState<HistoryMeta[]>([]);
  const [unavailable, setUnavailable] = useState(false);

  useEffect(() => {
    try {
      setUnavailable(HistoryStore.unavailable());
      setItems(HistoryStore.list());
    } catch {
      setUnavailable(true);
      setItems([]);
    }
  }, [refreshKey]);

  return (
    <nav className="history" data-testid="history-panel" aria-label="Report history">
      <h2>History</h2>
      {saveNotice && (
        <p className="save-notice" role="status">
          {saveNotice}
        </p>
      )}
      {unavailable ? (
        <p className="history-unavailable">History unavailable this session.</p>
      ) : items.length === 0 ? (
        <div className="history-empty" data-testid="history-empty">
          <p>Your research reports will live here.</p>
          <button type="button" onClick={onNewResearch}>
            Start your first one →
          </button>
        </div>
      ) : (
        <ul className="history-list">
          {items.map((item) => (
            <li key={item.runId}>
              <button
                type="button"
                data-testid="history-item"
                aria-current={item.runId === activeRunId ? "true" : undefined}
                onClick={() => onOpen(item.runId)}
              >
                <span className="sector">{item.sector}</span>
                <span className="place"> · {item.place}</span>
                <span className="time">{relativeTime(item.savedAt)}</span>
              </button>
            </li>
          ))}
        </ul>
      )}
    </nav>
  );
}
