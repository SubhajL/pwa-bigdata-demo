import { fireEvent, render, screen } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";

import { DEFAULT_LAYER_VISIBILITY } from "./gisLayers";
import { GisBasemapAttribution, GisLayerControls } from "./GisLayerControls";

function renderControls(overrides: Partial<React.ComponentProps<typeof GisLayerControls>> = {}) {
  const props: React.ComponentProps<typeof GisLayerControls> = {
    basemap: "street",
    onBasemapChange: vi.fn(),
    layerVisibility: DEFAULT_LAYER_VISIBILITY,
    onLayerVisibilityChange: vi.fn(),
    sourceFingerprint: "ab".repeat(32),
    basemapFallbackReason: null,
    ...overrides,
  };
  return { ...render(<GisLayerControls {...props} />), props };
}

describe("GisLayerControls", () => {
  it("switches among the four exclusive basemap choices", () => {
    const { props } = renderControls();
    expect(screen.getByRole("radio", { name: /Street/ })).toBeChecked();
    fireEvent.click(screen.getByRole("radio", { name: /Satellite/ }));
    expect(props.onBasemapChange).toHaveBeenCalledWith("satellite");
  });

  it("renders the selected provider attribution with an exact copyright label", () => {
    render(<GisBasemapAttribution basemap="street" />);
    expect(screen.getByRole("link", { name: "© OpenStreetMap contributors" })).toBeVisible();
  });

  it("toggles an individual available operational layer", () => {
    const { props } = renderControls();
    fireEvent.click(screen.getByRole("checkbox", { name: /PIPE RY network/ }));
    expect(props.onLayerVisibilityChange).toHaveBeenCalledWith("pipe-ry", false);
  });

  it("toggles every available layer in one category and excludes unavailable rows", () => {
    const { props } = renderControls();
    fireEvent.click(screen.getByRole("button", { name: /Hide all Infrastructure/ }));
    expect(props.onLayerVisibilityChange).toHaveBeenCalledWith("pipe-ry", false);
    expect(props.onLayerVisibilityChange).not.toHaveBeenCalledWith("pumps", expect.anything());
  });

  it("keeps the two derived extents and selected pipe independently controllable", () => {
    const { props } = renderControls();
    fireEvent.click(screen.getByRole("checkbox", { name: /Map Ta Phut focus extent/ }));
    fireEvent.click(screen.getByRole("checkbox", { name: /Selected pipe/ }));
    expect(props.onLayerVisibilityChange).toHaveBeenCalledWith("map-ta-phut-extent", false);
    expect(props.onLayerVisibilityChange).toHaveBeenCalledWith("selected-pipe", false);
  });

  it("shows absent authoritative layers as disabled unavailable entries", () => {
    renderControls();
    for (const label of ["Pumps", "Tanks", "Valves", "Service zones"]) {
      expect(screen.getByRole("checkbox", { name: new RegExp(label) })).toBeDisabled();
    }
    expect(screen.getAllByText(/No authoritative Rayong dataset/)).toHaveLength(4);
  });

  it("shows provenance on every operational layer row", () => {
    renderControls();
    expect(screen.getByRole("checkbox", { name: /PIPE RY network.*REAL/ })).toBeVisible();
    expect(
      screen.getByRole("checkbox", { name: /Rayong PIPE RY dataset extent.*DERIVED/ }),
    ).toBeVisible();
    expect(
      screen.getByRole("checkbox", { name: /Incident and impact overlays.*SIMULATED/ }),
    ).toBeVisible();
    expect(screen.getByRole("checkbox", { name: /Pumps.*UNAVAILABLE/ })).toBeDisabled();
  });

  it("shows PIPE RY provenance and a visible offline fallback reason", () => {
    renderControls({ basemap: "offline", basemapFallbackReason: "Street tiles unavailable" });
    expect(screen.getByText(/PIPE RY.*REAL/)).toBeVisible();
    expect(screen.getByText(/abababababab/)).toBeVisible();
    expect(screen.getByRole("status")).toHaveTextContent("Street tiles unavailable");
  });
});
