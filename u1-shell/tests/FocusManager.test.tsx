import { describe, expect, it } from "vitest";
import { fireEvent, render, screen } from "@testing-library/react";
import { AppShell } from "../src/components/AppShell";
import { ErrorBlock } from "../src/components/Blocks";
import { StreamView } from "../src/components/StreamView";

describe("FocusManager (accessibility checklist)", () => {
  it("drawer: opens, focuses first item, Esc closes, focus returns to toggle", () => {
    render(
      <AppShell activeRunId={null} saveNotice={null} onOpen={() => {}} onNewResearch={() => {}}>
        <p>main content</p>
      </AppShell>,
    );
    const toggle = screen.getByTestId("drawer-toggle");
    toggle.focus();
    fireEvent.click(toggle);
    const drawer = screen.getByTestId("history-drawer");
    expect(drawer).toBeInTheDocument();
    // empty-state CTA is the first focusable in the drawer
    expect(document.activeElement).toBe(
      drawer.querySelector("[data-testid='history-empty'] button"),
    );

    fireEvent.keyDown(window, { key: "Escape" });
    expect(screen.queryByTestId("history-drawer")).toBeNull();
    expect(document.activeElement).toBe(toggle);
  });

  it("error block moves focus to the Retry control (role=alert)", () => {
    render(<ErrorBlock code="interrupted" onRetry={() => {}} />);
    const block = screen.getByTestId("error-block");
    expect(block).toHaveAttribute("role", "alert");
    expect(document.activeElement).toBe(screen.getByTestId("retry-button"));
  });

  it("degradation block uses the degradation testid", () => {
    render(<ErrorBlock code="unavailable" onRetry={() => {}} />);
    expect(screen.getByTestId("degradation-block")).toHaveAttribute("role", "alert");
  });

  it("stream view focuses the recap line on mount", () => {
    render(<StreamView recap="my idea" progress={[]} sections={[]} drafts={[]} />);
    expect(document.activeElement).toHaveTextContent("my idea");
    expect(screen.getByTestId("stream-region")).toHaveAttribute("aria-live", "polite");
    expect(screen.getByTestId("stream-region")).toHaveAttribute("aria-label", "Research results");
  });
});
