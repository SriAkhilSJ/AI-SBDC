// Global polite live region: place set, section headings, "Research complete",
// "Report saved to your device" — never per-chunk (accessibility checklist).
export function LiveRegion({ message }: { message: string }): React.ReactElement {
  return (
    <div className="sr-only" role="status" aria-live="polite" data-testid="live-region">
      {message}
    </div>
  );
}
