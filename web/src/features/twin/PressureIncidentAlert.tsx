import { useEffect, useRef } from "react";

import { AlertTriangle, CircleCheckBig } from "lucide-react";

import { SimulatedBadge } from "@/components/SimulatedBadge";
import { Button } from "@/components/ui/button";
import { Card } from "@/components/ui/card";
import { Num } from "@/components/ui/num";

export type PressureNotice =
  | {
      readonly kind: "incident";
      readonly assetId: string;
      readonly affectedCount: number | null;
      readonly loading: boolean;
      readonly error: boolean;
    }
  | { readonly kind: "recovered"; readonly assetId: string };

export interface PressureIncidentAlertProps {
  readonly notice: PressureNotice;
  readonly onOpenCustomers: () => void;
  readonly onRetryCustomers: () => void;
  readonly onAcknowledge: () => void;
}

/** Screen-owned modal notice: incident summary first, customer detail only after explicit click. */
export function PressureIncidentAlert({
  notice,
  onOpenCustomers,
  onRetryCustomers,
  onAcknowledge,
}: PressureIncidentAlertProps): JSX.Element {
  const incident = notice.kind === "incident";
  const dialogRef = useRef<HTMLDivElement>(null);
  const initialFocusRef = useRef<HTMLButtonElement>(null);
  const acknowledgeRef = useRef(onAcknowledge);
  useEffect(() => {
    acknowledgeRef.current = onAcknowledge;
  }, [onAcknowledge]);
  useEffect(() => {
    const opener = document.activeElement as HTMLElement | null;
    const onKey = (event: KeyboardEvent): void => {
      if (event.key === "Escape") {
        acknowledgeRef.current();
        return;
      }
      if (event.key !== "Tab" || dialogRef.current == null) return;
      const focusable = dialogRef.current.querySelectorAll<HTMLElement>(
        'button:not([disabled]),[href],input,select,textarea,[tabindex]:not([tabindex="-1"])',
      );
      if (focusable.length === 0) return;
      const first = focusable[0];
      const last = focusable[focusable.length - 1];
      if (event.shiftKey && document.activeElement === first) {
        event.preventDefault();
        last.focus();
      } else if (!event.shiftKey && document.activeElement === last) {
        event.preventDefault();
        first.focus();
      }
    };
    document.addEventListener("keydown", onKey);
    return () => {
      document.removeEventListener("keydown", onKey);
      opener?.focus();
    };
  }, []);
  useEffect(() => {
    initialFocusRef.current?.focus();
  }, [notice.assetId, notice.kind]);
  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-on-surface/30 p-4">
      <div ref={dialogRef} className="contents">
        <Card
          role="alertdialog"
          aria-modal="true"
          aria-labelledby="pressure-notice-title"
          className="w-full max-w-lg border-outline-variant p-5 shadow-popover"
        >
          {incident ? (
            <>
              <div
                data-testid="pressure-alert-blink"
                className="critical-blink rounded-card border-2 border-status-critical bg-surface-container p-4 text-status-critical"
              >
                <div className="flex items-center gap-2">
                  <AlertTriangle className="h-6 w-6" aria-hidden="true" />
                  <h2 id="pressure-notice-title" className="text-headline">
                    แจ้งเตือนแรงดันตก · {notice.assetId}
                  </h2>
                  <SimulatedBadge />
                </div>
                <p className="mt-2 text-dense text-on-surface">
                  ตรวจพบแรงดันต่ำกว่าช่วงปกติ ระบบได้เน้นแนวท่อและพื้นที่ผลกระทบบนแผนที่ GIS แล้ว
                </p>
              </div>
              <p className="mt-4 text-dense text-on-surface-variant" aria-live="polite">
                {notice.error ? (
                  "ไม่สามารถโหลดรายละเอียดผลกระทบ"
                ) : notice.loading || notice.affectedCount == null ? (
                  "กำลังคำนวณผู้ใช้น้ำที่ได้รับผลกระทบ…"
                ) : (
                  <>
                    ผู้ใช้น้ำที่ได้รับผลกระทบ <Num value={notice.affectedCount} /> ราย
                  </>
                )}
              </p>
              <div className="mt-4 flex flex-wrap justify-end gap-2">
                <Button ref={initialFocusRef} variant="outline" size="sm" onClick={onAcknowledge}>
                  รับทราบ
                </Button>
                {notice.error ? (
                  <Button size="sm" data-testid="affected-customers-retry" onClick={onRetryCustomers}>
                    ลองโหลดรายชื่ออีกครั้ง
                  </Button>
                ) : notice.loading || notice.affectedCount == null ? (
                  <Button size="sm" data-testid="affected-customers-loading" disabled>
                    กำลังคำนวณผลกระทบ…
                  </Button>
                ) : (
                  <Button size="sm" data-testid="low-pressure-area" onClick={onOpenCustomers}>
                    ผู้ใช้น้ำที่ได้รับผลกระทบ
                  </Button>
                )}
              </div>
            </>
          ) : (
            <>
              <div className="flex items-center gap-3 text-status-normal">
                <CircleCheckBig className="h-7 w-7" aria-hidden="true" />
                <div>
                  <h2 id="pressure-notice-title" className="text-headline">
                    กลับคืนสู่สภาวะปกติ
                  </h2>
                  <p className="text-dense text-on-surface-variant">
                    {notice.assetId} กลับเข้าสู่ช่วงแรงดันปกติแล้ว
                  </p>
                </div>
              </div>
              <div className="mt-5 flex justify-end">
                <Button ref={initialFocusRef} size="sm" onClick={onAcknowledge}>
                  OK
                </Button>
              </div>
            </>
          )}
        </Card>
      </div>
    </div>
  );
}
