import { SimulatedBadge } from "@/components/SimulatedBadge";
import { STATUS_LABEL_TH, StatusChip } from "@/components/StatusChip";
import { Card } from "@/components/ui/card";
import { Num } from "@/components/ui/num";
import { cn } from "@/lib/utils";

import type { EquipmentStatusItem } from "./types";

export interface EquipmentStatusBentoProps {
  readonly equipment: readonly EquipmentStatusItem[];
  readonly total: number;
  readonly simulated: boolean;
}

const KIND_LABEL: Readonly<Record<EquipmentStatusItem["kind"], string>> = {
  pump: "Pump",
  motor: "Motor",
  valve: "Valve",
  sensor: "Sensor",
};

/** Ten-device, API-owned status overview. Critical equipment pulses as a whole tile. */
export function EquipmentStatusBento({
  equipment,
  total,
  simulated,
}: EquipmentStatusBentoProps): JSX.Element {
  return (
    <section aria-labelledby="equipment-status-title" className="flex flex-col gap-3">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <div>
          <h2 id="equipment-status-title" className="text-title text-on-surface">
            Equipment Status Demo
          </h2>
          <p className="text-dense text-on-surface-variant">สถานะอุปกรณ์แบบเรียลไทม์</p>
        </div>
        <div className="flex items-baseline gap-2 rounded-card border border-outline-variant bg-surface-container-lowest px-3 py-2">
          <span data-testid="equipment-total" className="text-metric tabular text-on-surface">
            <Num value={total} />
          </span>
          <span className="text-dense text-on-surface-variant">อุปกรณ์ทั้งหมด</span>
          {simulated && <SimulatedBadge />}
        </div>
      </div>
      <div className="grid grid-cols-2 gap-2 sm:grid-cols-3 lg:grid-cols-5">
        {equipment.map((item, index) => (
          <EquipmentTile key={item.asset_id} item={item} featured={index === 0} />
        ))}
      </div>
    </section>
  );
}

function EquipmentTile({
  item,
  featured,
}: {
  readonly item: EquipmentStatusItem;
  readonly featured: boolean;
}): JSX.Element {
  return (
    <Card
      data-testid={`equipment-${item.asset_id}`}
      data-status={item.status}
      aria-label={`${item.asset_id} · สถานะ${STATUS_LABEL_TH[item.status]}`}
      className={cn(
        "flex min-h-24 flex-col justify-between gap-2 border-outline-variant p-3",
        featured && "sm:col-span-2 lg:col-span-1",
        item.status === "critical" &&
          "critical-blink border-status-critical bg-surface-container",
      )}
    >
      <div data-testid="equipment-bento-tile" className="contents">
        <div>
          <p className="truncate text-title text-on-surface">{item.asset_id}</p>
          <p className="text-dense text-on-surface-variant">{KIND_LABEL[item.kind]}</p>
        </div>
        <StatusChip kind={item.status} />
      </div>
    </Card>
  );
}
