import { describe, expect, it } from "vitest";

import type { GisManifest } from "./types";
import {
  BASEMAP_CATALOG,
  createBasemapStyle,
  DEFAULT_LAYER_VISIBILITY,
  OPERATIONAL_LAYER_CATALOG,
  scopeExtentGeoJson,
} from "./gisLayers";

const manifest = {
  datasets: {
    "map-ta-phut": { bounds_wgs84: [101.18, 12.67, 101.21, 12.72] },
    full: { bounds_wgs84: [100.98, 12.53, 101.76, 13.15] },
  },
} as unknown as GisManifest;

describe("GIS layer catalog", () => {
  it("lists street, satellite, terrain, and offline basemaps with complete attribution", () => {
    expect(BASEMAP_CATALOG.map(({ id }) => id)).toEqual([
      "street",
      "satellite",
      "terrain",
      "offline",
    ]);
    for (const basemap of BASEMAP_CATALOG) {
      if (basemap.id === "offline") {
        expect(basemap.tiles).toBeUndefined();
        expect(basemap.attributions).toEqual([]);
      } else {
        expect(basemap.tiles?.[0]).toMatch(/^https:\/\//);
        expect(basemap.attributions.length).toBeGreaterThan(0);
        expect(basemap.attributions.every(({ label, href }) => label !== "" && href.startsWith("https://"))).toBe(true);
      }
    }
    expect(BASEMAP_CATALOG.find(({ id }) => id === "street")?.attributions[0]?.label).toBe(
      "© OpenStreetMap contributors",
    );
    expect(
      BASEMAP_CATALOG.find(({ id }) => id === "terrain")?.attributions.map(({ label }) => label),
    ).toEqual([
      "© OpenStreetMap contributors, SRTM",
      "Map rendering: © OpenTopoMap (CC-BY-SA)",
    ]);
  });

  it("marks pumps, tanks, valves, and service zones unavailable without authoritative data", () => {
    const unavailable = OPERATIONAL_LAYER_CATALOG.filter((layer) => !layer.available);
    expect(unavailable.map(({ id }) => id)).toEqual(["pumps", "tanks", "valves", "service-zones"]);
    expect(unavailable.every(({ unavailableReason }) => unavailableReason?.includes("authoritative Rayong dataset"))).toBe(true);
  });

  it("catalogs real, derived, selection, and simulated overlays independently", () => {
    expect(
      OPERATIONAL_LAYER_CATALOG.filter(({ available }) => available).map(({ id }) => id),
    ).toEqual([
      "pipe-ry",
      "rayong-extent",
      "map-ta-phut-extent",
      "selected-pipe",
      "incident-impact",
      "simulated-device",
    ]);
  });

  it("builds bounded raster sources with only the selected basemap visible", () => {
    const style = createBasemapStyle(manifest, "street", "rgb(1, 2, 3)");
    expect(Object.keys(style.sources)).toEqual([
      "basemap-street",
      "basemap-satellite",
      "basemap-terrain",
    ]);
    expect(style.sources["basemap-street"]).toEqual(
      expect.objectContaining({
        type: "raster",
        bounds: [100.98, 12.53, 101.76, 13.15],
        attribution: expect.stringContaining("OpenStreetMap"),
      }),
    );
    const rasterLayers = style.layers.filter(({ type }) => type === "raster");
    expect(rasterLayers.map(({ id }) => id)).toEqual([
      "basemap-street-layer",
      "basemap-satellite-layer",
      "basemap-terrain-layer",
    ]);
    expect(rasterLayers.map(({ layout }) => layout?.visibility)).toEqual([
      "visible",
      "none",
      "none",
    ]);
  });

  it("derives context polygons only from verified manifest bounds", () => {
    const result = scopeExtentGeoJson(manifest);
    expect(result.features.map(({ properties }) => properties)).toEqual([
      { layer_id: "rayong-extent", scope: "full", provenance: "DERIVED_DATASET_EXTENT" },
      {
        layer_id: "map-ta-phut-extent",
        scope: "map-ta-phut",
        provenance: "DERIVED_DATASET_EXTENT",
      },
    ]);
    expect(result.features[0]?.geometry.coordinates[0]?.[0]).toEqual([100.98, 12.53]);
    expect(result.features[0]?.geometry.coordinates[0]?.at(-1)).toEqual([100.98, 12.53]);
  });

  it("omits an invalid extent instead of inventing context", () => {
    const invalid = {
      ...manifest,
      datasets: {
        ...manifest.datasets,
        full: { ...manifest.datasets.full, bounds_wgs84: [101, 13, 100, 12] },
      },
    };
    expect(scopeExtentGeoJson(invalid).features.map(({ properties }) => properties.layer_id)).toEqual([
      "map-ta-phut-extent",
    ]);
  });

  it("defaults every real, derived, and simulated overlay visible", () => {
    const availableIds = OPERATIONAL_LAYER_CATALOG.filter(({ available }) => available).map(({ id }) => id);
    expect(availableIds.every((id) => DEFAULT_LAYER_VISIBILITY[id])).toBe(true);
  });
});
