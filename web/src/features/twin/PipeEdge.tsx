import type { TwinPipe } from "./types";

export interface PipeEdgeProps {
  readonly pipe: TwinPipe;
  readonly affected: boolean;
  /** When the pipe is affected, activating the corridor also opens the impact drawer (PR-J,
   *  source step 4). Every segment remains independently inspectable. */
  readonly onOpenImpact?: () => void;
  readonly selected?: boolean;
  readonly onInspect?: (pipe: TwinPipe | null) => void;
  readonly onSelect?: (pipe: TwinPipe) => void;
}

/**
 * One pipe segment on the schematic. When `affected` (downstream of a pressure drop) it is
 * highlighted by BOTH a heavier dashed stroke AND a critical colour — never colour alone
 * (CLAUDE.md) — and marked `data-affected` so a test can prove the highlight without reading a
 * colour. When `onOpenImpact` is supplied it becomes a keyboard-operable control (with a widened
 * transparent hit line) that opens the affected-customer drawer. Every pipe is independently
 * inspectable by hover, focus, or activation. Geometry comes from the topology.
 */
export function PipeEdge({
  pipe,
  affected,
  onOpenImpact,
  selected = false,
  onInspect,
  onSelect,
}: PipeEdgeProps): JSX.Element {
  const clickable = affected && onOpenImpact != null;
  const visible = (
    <line
      // For an affected but non-clickable pipe, expose the state to assistive tech on the line
      // itself; when clickable, the wrapping <g role="button"> owns the accessible name.
      data-pipe={pipe.pipe_id}
      data-affected={affected ? "true" : "false"}
      x1={pipe.x1}
      y1={pipe.y1}
      x2={pipe.x2}
      y2={pipe.y2}
      className={
        affected
          ? "stroke-status-critical stroke-[7px] [stroke-dasharray:10_6]"
          : "stroke-on-surface-variant stroke-[3px]"
      }
      strokeLinecap="round"
      markerEnd="url(#twin-flow-arrow)"
    />
  );

  return (
    <g
      role="button"
      tabIndex={0}
      aria-pressed={selected}
      data-testid={affected ? "affected-pipe" : undefined}
      aria-label={`ท่อ ${pipe.pipe_id} · ${pipe.from_node} ไป ${pipe.to_node} · การไหลจำลอง${affected ? " · แรงดันตก · ดูผู้ใช้น้ำที่ได้รับผลกระทบ" : ""}`}
      className="cursor-pointer focus-visible:outline-none focus-visible:[outline:2px_solid_var(--color-ring)]"
      onMouseEnter={() => onInspect?.(pipe)}
      onMouseLeave={() => onInspect?.(null)}
      onFocus={() => onInspect?.(pipe)}
      onBlur={() => onInspect?.(null)}
      onClick={() => {
        onSelect?.(pipe);
        if (clickable) onOpenImpact?.();
      }}
      onKeyDown={(e) => {
        if (e.key === "Enter" || e.key === " ") {
          e.preventDefault();
          onSelect?.(pipe);
          if (clickable) onOpenImpact?.();
        }
      }}
    >
      {/* A widened transparent hit line — a 6px dashed stroke is a poor click/tap target. */}
      <line
        x1={pipe.x1}
        y1={pipe.y1}
        x2={pipe.x2}
        y2={pipe.y2}
        stroke="transparent"
        strokeWidth={16}
        strokeLinecap="round"
      />
      {visible}
      <line
        data-flow-cue="simulated"
        aria-hidden="true"
        x1={pipe.x1}
        y1={pipe.y1}
        x2={pipe.x2}
        y2={pipe.y2}
        className="twin-flow-cue pointer-events-none stroke-primary stroke-2"
        strokeLinecap="round"
      />
    </g>
  );
}
