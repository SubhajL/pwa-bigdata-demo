import { useMemo, useState } from "react";

import { Minus, Plus, RotateCcw } from "lucide-react";

import { Button } from "@/components/ui/button";
import type { StatusKind } from "@/components/StatusChip";

import { DeviceSymbol } from "./DeviceSymbol";
import { PipeEdge } from "./PipeEdge";
import { ProcessNode } from "./ProcessNode";
import { TWIN_CONFIG } from "./twin.config";
import { fitTopologyViewBox, zoomViewBox } from "./twinClient";
import type { TwinPipe, TwinTopology } from "./types";

export interface ProcessSchematicProps {
  readonly topology: TwinTopology;
  readonly statusOf: (assetId: string) => StatusKind;
  readonly affectedPipeIds: ReadonlySet<string>;
  readonly selected: string | null;
  readonly onSelect: (assetId: string) => void;
  /** Open the affected-customer drawer — wired onto affected pipes as a click entry point (PR-J). */
  readonly onOpenImpact?: () => void;
}

function edgeKey(pipe: TwinPipe): string {
  return JSON.stringify([pipe.pipe_id, pipe.from_node, pipe.to_node]);
}

/**
 * The vector process schematic (scored item 2.1). An inline `<svg>` with a `viewBox`; the zoom
 * controls change ONLY the viewBox (never the element's width/height), which is what makes
 * zooming resolution-independent. Everything drawn comes from the topology — no coordinate or
 * label is hardcoded in this component.
 */
export function ProcessSchematic({
  topology,
  statusOf,
  affectedPipeIds,
  selected,
  onSelect,
  onOpenImpact,
}: ProcessSchematicProps): JSX.Element {
  const fitted = useMemo(
    () => fitTopologyViewBox(topology, TWIN_CONFIG.fitPadding, TWIN_CONFIG.fitAspectRatio),
    [topology],
  );
  const [zoomScale, setZoomScale] = useState(1);
  const viewBox = useMemo(
    () => zoomViewBox(fitted, fitted, zoomScale, TWIN_CONFIG.minScale, TWIN_CONFIG.maxScale),
    [fitted, zoomScale],
  );
  const [selectedPipeKey, setSelectedPipeKey] = useState<string | null>(null);
  const [previewPipe, setPreviewPipe] = useState<TwinPipe | null>(null);
  const selectedPipe =
    topology.pipes.find((pipe) => edgeKey(pipe) === selectedPipeKey) ?? null;
  const inspectedPipe = previewPipe ?? selectedPipe;

  const zoom = (factor: number): void =>
    setZoomScale((current) =>
      Math.min(TWIN_CONFIG.maxScale, Math.max(TWIN_CONFIG.minScale, current * factor)),
    );

  return (
    <div className="relative">
      <div className="absolute right-3 top-3 z-10 flex gap-1">
        <Button variant="outline" size="icon" aria-label="ขยายเข้า" onClick={() => zoom(TWIN_CONFIG.zoomStep)}>
          <Plus className="h-4 w-4" aria-hidden="true" />
        </Button>
        <Button variant="outline" size="icon" aria-label="ขยายออก" onClick={() => zoom(1 / TWIN_CONFIG.zoomStep)}>
          <Minus className="h-4 w-4" aria-hidden="true" />
        </Button>
        <Button variant="outline" size="icon" aria-label="รีเซ็ตมุมมอง" onClick={() => setZoomScale(1)}>
          <RotateCcw className="h-4 w-4" aria-hidden="true" />
        </Button>
      </div>
      <p className="absolute left-3 top-3 z-10 rounded bg-surface-container-lowest/90 px-2 py-1 text-[11px] text-on-surface-variant">
        SIMULATED process flow · ลูกศรแสดงลำดับกระบวนการ ไม่ใช่การเชื่อมต่อไฮดรอลิกจาก GIS
      </p>
      <svg
        // `group`, not `img`: the schematic is a named GROUP of interactive device symbols,
        // not a single static graphic — `role="img"` would conflict with its focusable children.
        role="group"
        aria-label="แผนผังกระบวนการ (ข้อมูลจำลอง)"
        data-testid="twin-schematic"
        viewBox={`${viewBox.x} ${viewBox.y} ${viewBox.width} ${viewBox.height}`}
        width="100%"
        className="aspect-[2/1] h-auto rounded-card border border-outline-variant bg-surface-container"
      >
        <defs>
          <marker
            id="twin-flow-arrow"
            viewBox="0 0 10 10"
            refX="9"
            refY="5"
            markerWidth="7"
            markerHeight="7"
            orient="auto-start-reverse"
          >
            <path d="M 0 0 L 10 5 L 0 10 z" className="fill-on-surface-variant stroke-none" />
          </marker>
        </defs>
        {topology.pipes.map((pipe) => {
          const affected = affectedPipeIds.has(pipe.pipe_id);
          return (
            <PipeEdge
              key={`${pipe.pipe_id}:${pipe.from_node}:${pipe.to_node}`}
              pipe={pipe}
              affected={affected}
              onOpenImpact={affected ? onOpenImpact : undefined}
              selected={selectedPipeKey === edgeKey(pipe)}
              onInspect={setPreviewPipe}
              onSelect={(next) => setSelectedPipeKey(edgeKey(next))}
            />
          );
        })}
        {topology.nodes.map((node) => (
          <ProcessNode key={node.node} node={node} />
        ))}
        {topology.devices.map((device) => (
          <DeviceSymbol
            key={device.asset_id}
            device={device}
            status={statusOf(device.asset_id)}
            selected={selected === device.asset_id}
            onSelect={onSelect}
          />
        ))}
      </svg>
      {inspectedPipe != null && (
        <div
          data-testid="logical-pipe-details"
          className="absolute bottom-3 left-3 z-10 rounded-md border border-outline-variant bg-surface-container-lowest/95 px-3 py-2 text-dense text-on-surface shadow-sm"
        >
          <strong>{inspectedPipe.pipe_id}</strong>
          <span className="ml-2 text-on-surface-variant">
            {inspectedPipe.from_node} → {inspectedPipe.to_node} · {inspectedPipe.dma ?? "ไม่ระบุ DMA"} · SIMULATED
          </span>
        </div>
      )}
    </div>
  );
}
