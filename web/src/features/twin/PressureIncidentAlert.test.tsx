import { useState } from "react";

import { fireEvent, render, screen } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";

import { PressureIncidentAlert } from "./PressureIncidentAlert";

describe("PressureIncidentAlert", () => {
  it("auto-presents a blinking critical alert and keeps customer detail click-only", () => {
    const openCustomers = vi.fn();
    render(
      <PressureIncidentAlert
        notice={{
          kind: "incident",
          assetId: "P-2",
          affectedCount: 200,
          loading: false,
          error: false,
        }}
        onOpenCustomers={openCustomers}
        onRetryCustomers={vi.fn()}
        onAcknowledge={vi.fn()}
      />,
    );
    expect(screen.getByRole("alertdialog")).toBeVisible();
    expect(screen.getByTestId("pressure-alert-blink")).toHaveClass("critical-blink");
    expect(screen.queryByTestId("impact-drawer")).toBeNull();
    fireEvent.click(screen.getByRole("button", { name: "ผู้ใช้น้ำที่ได้รับผลกระทบ" }));
    expect(openCustomers).toHaveBeenCalledOnce();
  });

  it("shows confirmed recovery until the operator presses OK", () => {
    const acknowledge = vi.fn();
    render(
      <PressureIncidentAlert
        notice={{ kind: "recovered", assetId: "P-2" }}
        onOpenCustomers={vi.fn()}
        onRetryCustomers={vi.fn()}
        onAcknowledge={acknowledge}
      />,
    );
    expect(screen.getByText("กลับคืนสู่สภาวะปกติ")).toBeVisible();
    expect(screen.queryByTestId("pressure-alert-blink")).toBeNull();
    fireEvent.click(screen.getByRole("button", { name: "OK" }));
    expect(acknowledge).toHaveBeenCalledOnce();
  });

  it("moves focus into the modal, traps Tab, closes on Escape, and restores the opener", () => {
    function Harness(): JSX.Element {
      const [open, setOpen] = useState(false);
      return (
        <>
          <button data-testid="notice-trigger" onClick={() => setOpen(true)}>
            open
          </button>
          {open && (
            <PressureIncidentAlert
              notice={{
                kind: "incident",
                assetId: "P-2",
                affectedCount: 200,
                loading: false,
                error: false,
              }}
              onOpenCustomers={vi.fn()}
              onRetryCustomers={vi.fn()}
              onAcknowledge={() => setOpen(false)}
            />
          )}
        </>
      );
    }
    render(<Harness />);
    const trigger = screen.getByTestId("notice-trigger");
    trigger.focus();
    fireEvent.click(trigger);
    const dialog = screen.getByRole("alertdialog");
    expect(dialog.contains(document.activeElement)).toBe(true);
    const buttons = dialog.querySelectorAll<HTMLElement>('button:not([disabled])');
    const first = buttons[0];
    const last = buttons[buttons.length - 1];
    last.focus();
    fireEvent.keyDown(dialog, { key: "Tab" });
    expect(document.activeElement).toBe(first);
    first.focus();
    fireEvent.keyDown(dialog, { key: "Tab", shiftKey: true });
    expect(document.activeElement).toBe(last);
    fireEvent.keyDown(dialog, { key: "Escape" });
    expect(screen.queryByRole("alertdialog")).toBeNull();
    expect(document.activeElement).toBe(trigger);
  });

  it("moves focus to OK when an open incident changes into recovery", () => {
    const props = {
      onOpenCustomers: vi.fn(),
      onRetryCustomers: vi.fn(),
      onAcknowledge: vi.fn(),
    };
    const { rerender } = render(
      <PressureIncidentAlert
        notice={{
          kind: "incident",
          assetId: "P-2",
          affectedCount: 200,
          loading: false,
          error: false,
        }}
        {...props}
      />,
    );
    expect(document.activeElement).toBe(screen.getByRole("button", { name: "รับทราบ" }));
    rerender(
      <PressureIncidentAlert notice={{ kind: "recovered", assetId: "P-2" }} {...props} />,
    );
    expect(document.activeElement).toBe(screen.getByRole("button", { name: "OK" }));
  });
});
