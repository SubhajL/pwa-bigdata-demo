import { cleanup, render, screen, waitFor } from "@testing-library/react";
import { afterEach, beforeEach, expect, it, vi } from "vitest";

import { OperationsTwinScreen } from "./OperationsTwinScreen";

class FakeSocket {
  close(): void {}
}

beforeEach(() => {
  vi.stubGlobal("WebSocket", FakeSocket as unknown as typeof WebSocket);
  vi.stubGlobal("fetch", (input: RequestInfo | URL): Promise<Response> => {
    const url = String(input);
    const json = (body: unknown): Promise<Response> =>
      Promise.resolve(
        new Response(JSON.stringify(body), {
          status: 200,
          headers: { "content-type": "application/json" },
        }),
      );
    if (url.includes("/api/twin/topology")) {
      return json({
        nodes: [
          { node: "intake", x: 80, y: 200, kind: "intake", label: "จุดรับน้ำ · Intake" },
          { node: "P-2", x: 500, y: 200, kind: "device", label: "P-2" },
          { node: "tank", x: 660, y: 200, kind: "tank", label: "ถังพักน้ำ · Tank" },
        ],
        pipes: [
          { pipe_id: "PIPE-P2-TANK", from_node: "P-2", to_node: "tank", dma: "DMA-03", x1: 500, y1: 200, x2: 660, y2: 200 },
        ],
        devices: [
          { asset_id: "P-2", kind: "pump", node: "P-2", x: 500, y: 200, dma: "DMA-03", status: "normal", simulated: true },
        ],
        simulated: true,
      });
    }
    if (url.includes("/api/twin/bands")) {
      return json({ bands: { pressure_bar: { low: 2, high: 6 } }, simulated: true });
    }
    if (url.includes("/api/twin/sec/P-2")) {
      return json({
        asset_id: "P-2",
        sec_kwh_per_m3: 0.253,
        power_kw: 30,
        flow_m3h: 118.6,
        power_observed_at: null,
        flow_observed_at: null,
        skew_s: 5,
        simulated: true,
        detail: null,
      });
    }
    return json({ enabled: false, active_run_id: null, simulated: true });
  });
});

afterEach(() => {
  cleanup();
  vi.unstubAllGlobals();
});

it("selects the centred P-2 incident target when topology first loads", async () => {
  render(<OperationsTwinScreen />);

  await screen.findByTestId("twin-schematic");
  const p2 = document.querySelector('[data-asset="P-2"]');
  await waitFor(() => expect(p2).toHaveAttribute("aria-pressed", "true"));
  expect(await screen.findByText(/อัตราการใช้พลังงานจำเพาะ · P-2/)).toBeInTheDocument();
});
