import type { StyleSpecification } from "maplibre-gl";

import type { GisManifest, GisScope } from "./types";

export type BasemapId = "street" | "satellite" | "terrain" | "offline";
export type OperationalLayerId =
  | "pipe-ry"
  | "rayong-extent"
  | "map-ta-phut-extent"
  | "selected-pipe"
  | "incident-impact"
  | "simulated-device"
  | "pumps"
  | "tanks"
  | "valves"
  | "service-zones";
export type OperationalLayerCategory = "Infrastructure" | "Context" | "Scenario";

export interface BasemapAttribution {
  readonly label: string;
  readonly href: string;
}

export interface BasemapCatalogEntry {
  readonly id: BasemapId;
  readonly label: string;
  readonly tiles?: readonly string[];
  readonly maxZoom?: number;
  readonly attributions: readonly BasemapAttribution[];
}

export interface OperationalLayerCatalogEntry {
  readonly id: OperationalLayerId;
  readonly label: string;
  readonly category: OperationalLayerCategory;
  readonly provenance: "REAL" | "DERIVED" | "SIMULATED" | "UNAVAILABLE";
  readonly available: boolean;
  readonly unavailableReason?: string;
}

export type LayerVisibility = Readonly<Record<OperationalLayerId, boolean>>;

export interface ScopeExtentFeature {
  readonly type: "Feature";
  readonly properties: {
    readonly layer_id: string;
    readonly scope: GisScope;
    readonly provenance: "DERIVED_DATASET_EXTENT";
  };
  readonly geometry: {
    readonly type: "Polygon";
    readonly coordinates: readonly [readonly [number, number], ...readonly [number, number][]][];
  };
}

export interface ScopeExtentCollection {
  readonly type: "FeatureCollection";
  readonly features: readonly ScopeExtentFeature[];
}

export const BASEMAP_CATALOG: readonly BasemapCatalogEntry[] = [
  {
    id: "street",
    label: "Street",
    tiles: ["https://tile.openstreetmap.org/{z}/{x}/{y}.png"],
    maxZoom: 19,
    attributions: [
      { label: "© OpenStreetMap contributors", href: "https://www.openstreetmap.org/copyright" },
    ],
  },
  {
    id: "satellite",
    label: "Satellite",
    tiles: [
      "https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/tile/{z}/{y}/{x}",
    ],
    maxZoom: 19,
    attributions: [
      {
        label: "Source: Esri, Vantor, Earthstar Geographics, and the GIS User Community",
        href: "https://www.arcgis.com/home/item.html?id=10df2279f9684e4a9f6a7f08febac2a9",
      },
    ],
  },
  {
    id: "terrain",
    label: "Terrain",
    tiles: ["https://a.tile.opentopomap.org/{z}/{x}/{y}.png"],
    maxZoom: 17,
    attributions: [
      { label: "© OpenStreetMap contributors, SRTM", href: "https://www.openstreetmap.org/copyright" },
      { label: "Map rendering: © OpenTopoMap (CC-BY-SA)", href: "https://opentopomap.org/about" },
    ],
  },
  { id: "offline", label: "Offline", attributions: [] },
];

const NO_AUTHORITATIVE_DATA = "No authoritative Rayong dataset is available for this layer.";
const UNAVAILABLE_INFRASTRUCTURE_IDS = ["pumps", "tanks", "valves", "service-zones"] as const;

export const OPERATIONAL_LAYER_CATALOG: readonly OperationalLayerCatalogEntry[] = [
  {
    id: "pipe-ry",
    label: "PIPE RY network",
    category: "Infrastructure",
    provenance: "REAL",
    available: true,
  },
  {
    id: "rayong-extent",
    label: "Rayong PIPE RY dataset extent",
    category: "Context",
    provenance: "DERIVED",
    available: true,
  },
  {
    id: "map-ta-phut-extent",
    label: "Map Ta Phut focus extent",
    category: "Context",
    provenance: "DERIVED",
    available: true,
  },
  {
    id: "selected-pipe",
    label: "Selected pipe",
    category: "Scenario",
    provenance: "REAL",
    available: true,
  },
  {
    id: "incident-impact",
    label: "Incident and impact overlays",
    category: "Scenario",
    provenance: "SIMULATED",
    available: true,
  },
  {
    id: "simulated-device",
    label: "P-2 simulated placement",
    category: "Scenario",
    provenance: "SIMULATED",
    available: true,
  },
  ...UNAVAILABLE_INFRASTRUCTURE_IDS.map((id) => unavailableLayer(id)),
];

export const DEFAULT_LAYER_VISIBILITY: LayerVisibility = {
  "pipe-ry": true,
  "rayong-extent": true,
  "map-ta-phut-extent": true,
  "selected-pipe": true,
  "incident-impact": true,
  "simulated-device": true,
  pumps: false,
  tanks: false,
  valves: false,
  "service-zones": false,
};

export function basemapSourceId(id: Exclude<BasemapId, "offline">): string {
  return `basemap-${id}`;
}

export function basemapLayerId(id: Exclude<BasemapId, "offline">): string {
  return `${basemapSourceId(id)}-layer`;
}

/** Declares every provider once; hidden raster layers do not request tiles until selected. */
export function createBasemapStyle(
  manifest: GisManifest,
  selected: BasemapId,
  background: string | null,
): StyleSpecification {
  const online = BASEMAP_CATALOG.filter(isOnlineBasemap);
  const bounds = validBounds(manifest.datasets.full?.bounds_wgs84);
  const sources = Object.fromEntries(
    online.map((entry) => [
      basemapSourceId(entry.id),
      {
        type: "raster" as const,
        tiles: [...entry.tiles],
        tileSize: 256,
        maxzoom: entry.maxZoom,
        ...(bounds == null ? {} : { bounds }),
        attribution: entry.attributions.map(({ label }) => label).join(" · "),
      },
    ]),
  );
  return {
    version: 8,
    name: "pipe-ry-contextual",
    sources,
    layers: [
      {
        id: "background",
        type: "background",
        paint: background == null ? {} : { "background-color": background },
      },
      ...online.map((entry) => ({
        id: basemapLayerId(entry.id),
        type: "raster" as const,
        source: basemapSourceId(entry.id),
        layout: { visibility: selected === entry.id ? "visible" as const : "none" as const },
      })),
    ],
  };
}

/** Derives dataset bounds only; these polygons are not administrative boundaries. */
export function scopeExtentGeoJson(manifest: GisManifest): ScopeExtentCollection {
  const features = (["full", "map-ta-phut"] as const).flatMap((scope) => {
    const bounds = manifest.datasets[scope]?.bounds_wgs84;
    const coordinates = extentCoordinates(bounds);
    return coordinates == null ? [] : [extentFeature(scope, coordinates)];
  });
  return { type: "FeatureCollection", features };
}

function unavailableLayer(id: "pumps" | "tanks" | "valves" | "service-zones"): OperationalLayerCatalogEntry {
  return {
    id,
    label: id === "service-zones" ? "Service zones" : capitalize(id),
    category: "Infrastructure",
    provenance: "UNAVAILABLE",
    available: false,
    unavailableReason: NO_AUTHORITATIVE_DATA,
  };
}

function isOnlineBasemap(
  entry: BasemapCatalogEntry,
): entry is BasemapCatalogEntry & {
  readonly id: Exclude<BasemapId, "offline">;
  readonly tiles: readonly string[];
} {
  return entry.id !== "offline" && entry.tiles != null;
}

function capitalize(value: string): string {
  return `${value.slice(0, 1).toUpperCase()}${value.slice(1)}`;
}

function extentCoordinates(
  bounds: readonly number[] | undefined,
): ScopeExtentFeature["geometry"]["coordinates"][0] | null {
  const valid = validBounds(bounds);
  if (valid == null) return null;
  const [west, south, east, north] = valid;
  return [
    [west, south],
    [east, south],
    [east, north],
    [west, north],
    [west, south],
  ];
}

function validBounds(bounds: readonly number[] | undefined): [number, number, number, number] | null {
  if (bounds == null || bounds.length !== 4 || !bounds.every(Number.isFinite)) return null;
  const [west, south, east, north] = bounds;
  if (west == null || south == null || east == null || north == null) return null;
  if (west >= east || south >= north) return null;
  if (!isWgs84Coordinate(west, south) || !isWgs84Coordinate(east, north)) return null;
  return [west, south, east, north];
}

function extentFeature(
  scope: GisScope,
  coordinates: ScopeExtentFeature["geometry"]["coordinates"][0],
): ScopeExtentFeature {
  return {
    type: "Feature",
    properties: {
      layer_id: scope === "full" ? "rayong-extent" : "map-ta-phut-extent",
      scope,
      provenance: "DERIVED_DATASET_EXTENT",
    },
    geometry: { type: "Polygon", coordinates: [coordinates] },
  };
}

function isWgs84Coordinate(longitude: number, latitude: number): boolean {
  return longitude >= -180 && longitude <= 180 && latitude >= -90 && latitude <= 90;
}
