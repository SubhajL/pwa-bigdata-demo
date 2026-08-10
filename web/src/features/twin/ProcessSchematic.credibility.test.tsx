import { cleanup, fireEvent, render, screen } from "@testing-library/react";
import { afterEach, describe, expect, it, vi } from "vitest";

import { ProcessSchematic } from "./ProcessSchematic";
import type { TwinTopology } from "./types";

afterEach(cleanup);

const TOPOLOGY = {
  nodes: [
    { node: "intake", x: 80, y: 200, kind: "intake", label: "จุดรับน้ำ · Intake" },
    { node: "P-2", x: 500, y: 200, kind: "device", label: "P-2" },
    { node: "tank", x: 660, y: 200, kind: "tank", label: "ถังพักน้ำ · Tank" },
    { node: "V-9", x: 760, y: 200, kind: "device", label: "V-9" },
    { node: "n1", x: 860, y: 100, kind: "service-zone", label: "เขตจ่ายน้ำ · Service zone 1" },
    { node: "n2", x: 940, y: 300, kind: "service-zone", label: "เขตจ่ายน้ำ · Service zone 2" },
  ],
  pipes: [
    { pipe_id: "PIPE-INTAKE", from_node: "intake", to_node: "P-2", dma: "DMA-03", x1: 80, y1: 200, x2: 500, y2: 200 },
    { pipe_id: "PIPE-P2-TANK", from_node: "P-2", to_node: "tank", dma: "DMA-03", x1: 500, y1: 200, x2: 660, y2: 200 },
  ],
  devices: [
    { asset_id: "P-2", kind: "pump", node: "P-2", x: 500, y: 200, dma: "DMA-03", status: "normal", simulated: true },
    { asset_id: "V-9", kind: "valve", node: "V-9", x: 760, y: 200, dma: "DMA-03", status: "normal", simulated: true },
  ],
  simulated: true,
} as TwinTopology;

function renderSchematic(topology: TwinTopology = TOPOLOGY) {
  return render(
    <ProcessSchematic
      topology={topology}
      statusOf={() => "normal"}
      affectedPipeIds={new Set()}
      selected="P-2"
      onSelect={vi.fn()}
    />,
  );
}

describe("logical schematic credibility", () => {
  it("renders labelled intake, tank, service zones, pump, and valve", () => {
    renderSchematic();

    expect(screen.getByText(/Intake/)).toBeInTheDocument();
    expect(screen.getByText(/Tank/)).toBeInTheDocument();
    expect(screen.getByText(/Service zone 1/)).toBeInTheDocument();
    expect(screen.getByText(/Service zone 2/)).toBeInTheDocument();
    expect(screen.getByText(/Pump · P-2/)).toBeInTheDocument();
    expect(screen.getByText(/Valve · V-9/)).toBeInTheDocument();
  });

  it("shows simulated direction arrows and an animated flow cue", () => {
    const { container } = renderSchematic();

    expect(container.querySelector("marker#twin-flow-arrow")).not.toBeNull();
    expect(container.querySelectorAll('[data-flow-cue="simulated"]')).toHaveLength(2);
    expect(screen.getByText(/SIMULATED process flow/)).toBeInTheDocument();
  });

  it("exposes pipe details on hover, focus, and selection", () => {
    renderSchematic();
    const pipe = screen.getByRole("button", { name: /PIPE-P2-TANK/ });

    fireEvent.mouseEnter(pipe);
    expect(screen.getByTestId("logical-pipe-details")).toHaveTextContent(
      "PIPE-P2-TANK",
    );
    expect(screen.getByTestId("logical-pipe-details")).toHaveTextContent("DMA-03");
    fireEvent.mouseLeave(pipe);
    fireEvent.focus(pipe);
    expect(screen.getByTestId("logical-pipe-details")).toHaveTextContent("P-2 → tank");
    fireEvent.click(pipe);
    fireEvent.blur(pipe);
    expect(screen.getByTestId("logical-pipe-details")).toHaveTextContent("PIPE-P2-TANK");
  });

  it("selects one full edge identity when pipe ids are duplicated", () => {
    renderSchematic({
      nodes: [
        { node: "src", x: 100, y: 200, kind: "junction", label: "src" },
        { node: "dupA", x: 500, y: 100, kind: "junction", label: "dupA" },
        { node: "dupB", x: 500, y: 300, kind: "junction", label: "dupB" },
      ],
      pipes: [
        { pipe_id: "DUP", from_node: "src", to_node: "dupA", dma: "DMA-A", x1: 100, y1: 200, x2: 500, y2: 100 },
        { pipe_id: "DUP", from_node: "src", to_node: "dupB", dma: "DMA-B", x1: 100, y1: 200, x2: 500, y2: 300 },
      ],
      devices: [],
      simulated: true,
    });
    const edges = screen.getAllByRole("button", { name: /ท่อ DUP/ });

    fireEvent.click(edges[1]);
    fireEvent.blur(edges[1]);

    expect(edges.filter((edge) => edge.getAttribute("aria-pressed") === "true")).toHaveLength(1);
    expect(screen.getByTestId("logical-pipe-details")).toHaveTextContent("src → dupB");
    expect(screen.getByTestId("logical-pipe-details")).toHaveTextContent("DMA-B");
  });

  it("refits a same-mount topology refresh while preserving normalized zoom", () => {
    const { rerender } = renderSchematic();
    const first = screen.getByTestId("twin-schematic").getAttribute("viewBox");
    fireEvent.click(screen.getByRole("button", { name: "ขยายเข้า" }));
    const zoomedFirst = screen.getByTestId("twin-schematic").getAttribute("viewBox");

    const moved = {
      ...TOPOLOGY,
      nodes: TOPOLOGY.nodes.map((node) => ({ ...node, x: node.x + 2_000 })),
      pipes: TOPOLOGY.pipes.map((pipe) => ({
        ...pipe,
        x1: pipe.x1 + 2_000,
        x2: pipe.x2 + 2_000,
      })),
      devices: TOPOLOGY.devices.map((device) => ({ ...device, x: device.x + 2_000 })),
    };
    rerender(
      <ProcessSchematic
        topology={moved}
        statusOf={() => "normal"}
        affectedPipeIds={new Set()}
        selected="P-2"
        onSelect={vi.fn()}
      />,
    );
    const second = screen.getByTestId("twin-schematic").getAttribute("viewBox");

    expect(zoomedFirst).not.toBe(first);
    expect(second).not.toBe(first);
    expect(Number(second?.split(" ")[0])).toBeCloseTo(
      Number(zoomedFirst?.split(" ")[0]) + 2_000,
    );
    expect(Number(second?.split(" ")[2])).toBeCloseTo(
      Number(zoomedFirst?.split(" ")[2]),
    );
  });

  it("fits conservative symbol and label extents for seeded landmarks", () => {
    renderSchematic();
    const [x, , width] = screen
      .getByTestId("twin-schematic")
      .getAttribute("viewBox")!
      .split(" ")
      .map(Number);

    expect(x).toBeLessThanOrEqual(-30);
    expect(x + width).toBeGreaterThanOrEqual(1_050);
  });
});
