import type { TwinNode } from "./types";

export interface ProcessNodeProps {
  readonly node: TwinNode;
}

/** A non-device process landmark from the SIMULATED logical topology. */
export function ProcessNode({ node }: ProcessNodeProps): JSX.Element {
  if (node.kind === "device") return <></>;

  const shape = (() => {
    if (node.kind === "intake") {
      return <path d={`M ${node.x - 25} ${node.y + 10} Q ${node.x} ${node.y - 26} ${node.x + 25} ${node.y + 10} Z`} />;
    }
    if (node.kind === "tank") {
      return <rect x={node.x - 27} y={node.y - 24} width={54} height={48} rx={8} />;
    }
    if (node.kind === "service-zone") {
      return <rect x={node.x - 42} y={node.y - 24} width={84} height={48} rx={16} />;
    }
    return <circle cx={node.x} cy={node.y} r={11} />;
  })();

  return (
    <g
      data-process-node={node.node}
      data-node-kind={node.kind}
      role="img"
      aria-label={node.label}
      className="fill-surface-container-lowest stroke-primary stroke-[3px]"
    >
      {shape}
      <text
        x={node.x}
        y={node.y + (node.kind === "service-zone" ? 44 : 43)}
        textAnchor="middle"
        className="fill-on-surface stroke-none text-[13px] font-semibold"
      >
        {node.label}
      </text>
    </g>
  );
}
