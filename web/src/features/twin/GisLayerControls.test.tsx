import { fireEvent, render, screen } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";

import { GisBasemapAttribution, GisLayerControls } from "./GisLayerControls";

function renderControls(overrides: Partial<React.ComponentProps<typeof GisLayerControls>> = {}) {
  const props: React.ComponentProps<typeof GisLayerControls> = {
    basemap: "street",
    onBasemapChange: vi.fn(),
    basemapFallbackReason: null,
    ...overrides,
  };
  return { ...render(<GisLayerControls {...props} />), props };
}

describe("GisLayerControls", () => {
  it("renders only the four map choices in one compact horizontal group", () => {
    const { props } = renderControls();
    expect(screen.getByRole("radiogroup", { name: "Basemap" })).toHaveAttribute(
      "data-layout",
      "horizontal",
    );
    expect(screen.getAllByRole("radio")).toHaveLength(4);
    expect(screen.queryByRole("checkbox")).toBeNull();
    expect(screen.queryByText("Infrastructure")).toBeNull();
    expect(screen.getByRole("radio", { name: /Street/ })).toBeChecked();
    fireEvent.click(screen.getByRole("radio", { name: /Satellite/ }));
    expect(props.onBasemapChange).toHaveBeenCalledWith("satellite");
  });

  it("renders the selected provider attribution with an exact copyright label", () => {
    render(<GisBasemapAttribution basemap="street" />);
    expect(screen.getByRole("link", { name: "© OpenStreetMap contributors" })).toBeVisible();
  });

  it("shows a visible offline fallback reason without expanding into layer controls", () => {
    renderControls({ basemap: "offline", basemapFallbackReason: "Street tiles unavailable" });
    expect(screen.getByRole("status")).toHaveTextContent("Street tiles unavailable");
    expect(screen.queryByRole("checkbox")).toBeNull();
  });
});
