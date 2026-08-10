import { fireEvent, render, screen } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";

import { GisScopeSwitcher } from "./GisScopeSwitcher";
import type { GisManifest } from "./types";

const MANIFEST = {
  datasets: {
    "map-ta-phut": { feature_count: 19 },
    full: { feature_count: 9273 },
  },
} as unknown as GisManifest;

describe("GisScopeSwitcher", () => {
  it("names both audited scopes and their manifest feature counts", () => {
    render(
      <GisScopeSwitcher
        manifest={MANIFEST}
        scope="map-ta-phut"
        loadingScope={null}
        onChange={() => undefined}
      />,
    );

    expect(screen.getByRole("button", { name: /Map Ta Phut focus · 19 pipes/ })).toHaveAttribute(
      "aria-pressed",
      "true",
    );
    expect(screen.getByRole("button", { name: /Rayong overview · 9,273 pipes/ })).toHaveAttribute(
      "aria-pressed",
      "false",
    );
  });

  it("requests a different scope once and exposes its loading state", () => {
    const onChange = vi.fn();
    render(
      <GisScopeSwitcher
        manifest={MANIFEST}
        scope="map-ta-phut"
        loadingScope="full"
        onChange={onChange}
      />,
    );

    const overview = screen.getByRole("button", { name: /Rayong overview · 9,273 pipes/ });
    expect(overview).toHaveAttribute("aria-busy", "true");
    fireEvent.click(overview);
    expect(onChange).not.toHaveBeenCalled();
  });
});
