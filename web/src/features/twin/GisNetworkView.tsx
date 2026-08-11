import { useEffect, useRef, useState } from "react";
import { createPortal } from "react-dom";

import * as maplibregl from "maplibre-gl";
import "maplibre-gl/dist/maplibre-gl.css";

import type { StatusKind } from "@/components/StatusChip";

import { GIS_CONFIG } from "./gis.config";
import { highlightFilter, impactZoneGeoJson, resolveCssColor, scopeBounds } from "./gisAdapter";
import { GisDeviceMarker } from "./GisDeviceMarker";
import { GisBasemapAttribution, GisLayerControls } from "./GisLayerControls";
import {
  BASEMAP_CATALOG,
  DEFAULT_LAYER_VISIBILITY,
  basemapLayerId,
  basemapSourceId,
  createBasemapStyle,
  scopeExtentGeoJson,
  type BasemapCatalogEntry,
  type BasemapId,
  type LayerVisibility,
  type OperationalLayerId,
} from "./gisLayers";
import type {
  GisCamera,
  GisManifest,
  GisNetwork,
  GisScope,
  ImpactZoneCollection,
} from "./types";

export interface GisNetworkViewProps {
  readonly manifest: GisManifest;
  readonly network: GisNetwork;
  readonly scope?: GisScope;
  readonly initialCamera?: GisCamera | null;
  readonly onCameraChange?: (scope: GisScope, camera: GisCamera) => void;
  readonly markerStatus: StatusKind;
  readonly highlightedPipeIds: readonly number[];
  readonly selectedPipeId?: number | null;
  /** Select a pipe for its REAL attribute details (a NON-highlighted line click, or the device
   *  marker — the marker ALWAYS shows details, never the drawer, so its PR-H behaviour is intact
   *  during an incident). */
  readonly onSelectPipe: (pipeId: number | null) => void;
  /** The SIMULATED low-pressure footprint to draw, or null (PR-J). Created empty at load and fed
   *  in via `setData`, so a footprint arriving after mount always has a source to update. */
  readonly impactZone?: ImpactZoneCollection | null;
  /** Open the affected-customer drawer (PR-J, source step 4). Fired by a click on the footprint
   *  fill OR on a HIGHLIGHTED pipe line — the two on-map entry points to the incident. */
  readonly onOpenImpact?: () => void;
}

/**
 * The Canvas/WebGL GIS view (PR-H, criterion 2.1): real Rayong pipe geometry rendered
 * by MapLibre from the verified bundle, fitted to the Map Ta Phut focus.
 *
 * Context comes from an explicitly attributed selectable raster basemap; offline mode
 * keeps the verified PIPE RY bundle and manifest-derived extents usable without claiming
 * a packaged contextual tile set. One Map instance per mount; scenario, catalog, and
 * selection changes mutate layer state in place so the camera and WebGL context survive.
 */
export function GisNetworkView({
  manifest,
  network,
  scope = "map-ta-phut",
  initialCamera = null,
  onCameraChange,
  markerStatus,
  highlightedPipeIds,
  selectedPipeId = null,
  onSelectPipe,
  impactZone = null,
  onOpenImpact,
}: GisNetworkViewProps): JSX.Element {
  const containerRef = useRef<HTMLDivElement | null>(null);
  // The marker element is deliberately NOT part of this component's JSX tree: maplibre
  // re-parents it into its canvas container, and React must never use it as a
  // positional sibling (inserting the failed-state overlay next to a moved node throws
  // NotFoundError — caught by the re-parenting mock). A portal renders INTO it instead.
  const [markerEl] = useState(() => document.createElement("div"));
  const mapRef = useRef<maplibregl.Map | null>(null);
  const [loaded, setLoaded] = useState(false);
  // True only after the audited number of distinct base-layer pipes is returned by
  // MapLibre's rendered-feature query. `load` and source parsing alone are insufficient:
  // both can succeed while style/paint/WebGL failures leave a blank canvas.
  const [ready, setReady] = useState(false);
  // Core PIPE RY/style/WebGL errors fail closed. A declared external basemap source is optional:
  // its error switches visibly to offline while retaining the verified operational geometry.
  const [mapFailed, setMapFailed] = useState(false);
  const [basemap, setBasemap] = useState<BasemapId>("street");
  const [basemapFallbackReason, setBasemapFallbackReason] = useState<string | null>(null);
  const [layerVisibility] = useState<LayerVisibility>(
    DEFAULT_LAYER_VISIBILITY,
  );
  // Source-loaded PAYLOAD proof: once MapLibre reports the source loaded, publish the exact number
  // of GeoJSON rows handed to that source. This is deliberately not called an ingestion count:
  // `querySourceFeatures` is NOT a total-count API and, at
  // Rayong scale it returns only features represented in currently loaded vector tiles and can
  // duplicate cross-tile lines. Visible painting remains a separate rendered-feature query.
  const [sourcePayloadRowCount, setSourcePayloadRowCount] = useState<number | null>(null);
  const [renderedFeatureCount, setRenderedFeatureCount] = useState<number | null>(null);
  const [cameraEvidence, setCameraEvidence] = useState<GisCamera | null>(initialCamera);
  const [cameraRevision, setCameraRevision] = useState(0);
  // Callbacks/props the mount-once effect reads live via refs, so a parent re-render
  // never tears down the map. The ref is written in an effect (not during render —
  // react-hooks/refs), which is early enough: map events cannot fire before effects.
  const selectRef = useRef(onSelectPipe);
  useEffect(() => {
    selectRef.current = onSelectPipe;
  }, [onSelectPipe]);
  const openImpactRef = useRef(onOpenImpact);
  useEffect(() => {
    openImpactRef.current = onOpenImpact;
  }, [onOpenImpact]);
  // The live highlighted set, read by the once-registered line-click handler so a HIGHLIGHTED pipe
  // opens the drawer while any other pipe shows details — without re-registering the listener.
  const highlightedRef = useRef(highlightedPipeIds);
  useEffect(() => {
    highlightedRef.current = highlightedPipeIds;
  }, [highlightedPipeIds]);
  const cameraChangeRef = useRef(onCameraChange);
  useEffect(() => {
    cameraChangeRef.current = onCameraChange;
  }, [onCameraChange]);
  const initialRef = useRef({ manifest, network, scope, initialCamera });
  const basemapRef = useRef<BasemapId>("street");
  const layerVisibilityRef = useRef<LayerVisibility>(DEFAULT_LAYER_VISIBILITY);
  const activeScopeRef = useRef(scope);
  const activeNetworkRef = useRef(network);
  const expectedCountRef = useRef(manifest.datasets[scope]?.feature_count ?? 0);
  // A scope swap can emit a render for the old GeoJSON immediately after setData. Do not let
  // that stale frame certify the new scope; wait for MapLibre's source-loaded signal first.
  const sourceLoadedForScopeRef = useRef(false);
  const cameraByScopeRef = useRef<Partial<Record<GisScope, GisCamera>>>(
    initialCamera == null ? {} : { [scope]: initialCamera },
  );

  useEffect(() => {
    const container = containerRef.current;
    if (container == null) return undefined;
    const initial = initialRef.current;
    const map = new maplibregl.Map({
      container,
      style: createBasemapStyle(
        initial.manifest,
        basemapRef.current,
        resolveCssColor(GIS_CONFIG.colorTokens.background),
      ),
      maxZoom: GIS_CONFIG.maxZoom,
      attributionControl: false,
    });
    mapRef.current = map;
    let failed = false;
    let cameraApplied = false;
    const failMap = (event: unknown): void => {
      // Never swallow this silently: a style/GPU error is invisible on a blank map,
      // and the one line names the culprit (it cost a debugging session to find an
      // unlogged oklch-rejection here).
      const detail = (event as { error?: Error }).error;
      console.warn(`pipe-GIS map error: ${detail?.message ?? "unknown"}`);
      failed = true;
      setReady(false);
      setMapFailed(true);
    };
    map.on("error", (event: unknown) => {
      const failedBasemap = basemapFromError(event);
      if (failedBasemap != null) {
        const detail = (event as { error?: Error }).error?.message ?? "unknown error";
        if (failedBasemap.id === basemapRef.current) {
          console.warn(`GIS basemap unavailable: ${failedBasemap.label} — ${detail}`);
          basemapRef.current = "offline";
          setBasemap("offline");
          setBasemapFallbackReason(`${failedBasemap.label} tiles unavailable; showing offline context.`);
        }
        return;
      }
      failMap(event);
    });
    map.on("load", () => {
      if (failed) return;
      const refreshMapEvidence = (): void => {
        if (
          failed ||
          !sourceLoadedForScopeRef.current ||
          map.getLayer(GIS_CONFIG.lineLayerId) == null
        ) return;
        try {
          const parsedCount = activeNetworkRef.current.features.length;
          const renderedCount = distinctGisFeatures(
            map.queryRenderedFeatures({ layers: [GIS_CONFIG.lineLayerId] }),
          );
          setRenderedFeatureCount(renderedCount);
          if (parsedCount === expectedCountRef.current && renderedCount > 0) setReady(true);
        } catch (error) {
          failMap({ error: error instanceof Error ? error : new Error(String(error)) });
        }
      };
      // Register data/render observers BEFORE addSource: in-memory GeoJSON can dispatch
      // its first sourcedata/render events during the same turn, and a late listener
      // leaves both diagnostic counts permanently empty on a fast browser.
      map.on("sourcedata", (event: maplibregl.MapSourceDataEvent) => {
        if (event.sourceId !== GIS_CONFIG.sourceId || !event.isSourceLoaded) return;
        sourceLoadedForScopeRef.current = true;
        setSourcePayloadRowCount(activeNetworkRef.current.features.length);
      });
      map.on("render", refreshMapEvidence);
      map.on("idle", refreshMapEvidence);
      addExtentLayers(map, initial.manifest, layerVisibilityRef.current);
      addPipeLayers(map, initial.network, layerVisibilityRef.current);
      addImpactLayers(map, layerVisibilityRef.current);
      map.on("click", GIS_CONFIG.zoneFillLayerId, () => {
        openImpactRef.current?.();
      });
      applyScopeCamera(map, initial.manifest, initial.scope, initial.initialCamera);
      cameraApplied = true;
      const appliedCamera = readCameraSafely(map);
      if (appliedCamera != null) {
        cameraByScopeRef.current[initial.scope] = appliedCamera;
        setCameraEvidence(appliedCamera);
        cameraChangeRef.current?.(initial.scope, appliedCamera);
      }
      map.on("moveend", () => {
        const movedCamera = readCameraSafely(map);
        if (movedCamera != null) {
          cameraByScopeRef.current[activeScopeRef.current] = movedCamera;
          setCameraEvidence(movedCamera);
          setCameraRevision((current) => current + 1);
          cameraChangeRef.current?.(activeScopeRef.current, movedCamera);
        }
      });
      map.on("click", GIS_CONFIG.lineLayerId, (event: maplibregl.MapLayerMouseEvent) => {
        const raw: unknown = event.features?.[0]?.properties?.pipe_id;
        const pipeId = typeof raw === "number" ? raw : null;
        // A click on a HIGHLIGHTED pipe (downstream of the active drop) opens the impact drawer
        // (source step 4); any other pipe shows its REAL attributes. The device marker is a
        // separate affordance and ALWAYS shows details (its onClick calls selectRef directly).
        if (pipeId != null && highlightedRef.current.includes(pipeId)) {
          openImpactRef.current?.();
        } else {
          selectRef.current(pipeId);
        }
      });
      setLoaded(true);
    });
    // The marker element is REACT-RENDERED below; maplibre re-parents it into its
    // canvas container and drives the transform. Placement is the manifest's demo
    // binding — a SIMULATED decision, which the marker itself says.
    const [lon, lat] = initial.manifest.demo_binding.midpoint_wgs84;
    const marker = new maplibregl.Marker({ element: markerEl, anchor: "bottom" })
      .setLngLat([lon, lat])
      .addTo(map);
    // The marker is a DETAILS-only affordance: a NATIVE click listener on its portal host does the
    // details selection AND stopPropagation, so the click can never bubble to maplibre's
    // canvas-container listener (which would hit-test the click point against the zone-fill /
    // highlighted-line layers and wrongly open the drawer — QCHECK round 4 HIGH). A React onClick
    // would run at the delegated root only AFTER maplibre already handled the bubbled event, so
    // native handling here is load-bearing, not a style choice.
    const onMarkerClick = (event: Event): void => {
      event.stopPropagation();
      selectRef.current(initial.manifest.demo_binding.pipe_id);
    };
    markerEl.addEventListener("click", onMarkerClick);
    // A theme change re-resolves light-dark() tokens — via the header toggle (stamps
    // `data-theme` on <html>) OR the OS flipping while the app follows it, which
    // mutates NO attribute; both paths must repaint the canvas from the same tokens.
    const observer = new MutationObserver(() => repaintFromTokens(mapRef.current));
    observer.observe(document.documentElement, {
      attributes: true,
      attributeFilter: ["data-theme"],
    });
    const osScheme =
      typeof window.matchMedia === "function"
        ? window.matchMedia("(prefers-color-scheme: dark)")
        : null;
    const onOsFlip = (): void => repaintFromTokens(mapRef.current);
    osScheme?.addEventListener("change", onOsFlip);
    return () => {
      if (cameraApplied) {
        reportCamera(map, activeScopeRef.current, cameraChangeRef.current);
      }
      observer.disconnect();
      osScheme?.removeEventListener("change", onOsFlip);
      markerEl.removeEventListener("click", onMarkerClick);
      // A half-initialized map (failed GPU init) throws from remove(); that TypeError
      // inside an effect cleanup would hit the router's error boundary and take the
      // WORKING logical twin down with it. The failure is already surfaced as the
      // explicit unavailable state, so a cleanup throw carries no extra information.
      try {
        marker.remove();
      } catch {
        /* half-initialized marker — nothing left to release */
      }
      try {
        map.remove();
      } catch {
        /* half-initialized map — nothing left to release */
      }
      mapRef.current = null;
    };
    // `markerEl` is a stable useState value (created once), so the mount-once map is not
    // torn down by re-renders; listing it satisfies exhaustive-deps without changing that.
  }, [markerEl]);

  useEffect(() => {
    basemapRef.current = basemap;
    const map = mapRef.current;
    if (map == null || !loaded) return;
    for (const id of ["street", "satellite", "terrain"] as const) {
      map.setLayoutProperty(
        basemapLayerId(id),
        "visibility",
        basemap === id ? "visible" : "none",
      );
    }
  }, [basemap, loaded]);

  useEffect(() => {
    layerVisibilityRef.current = layerVisibility;
    const map = mapRef.current;
    if (map == null || !loaded) return;
    for (const [layerId, visible] of Object.entries(layerVisibility)) {
      setOperationalLayerVisibility(map, layerId as OperationalLayerId, visible);
    }
  }, [layerVisibility, loaded]);

  // Scope transitions keep the same Map/WebGL context. The old camera is captured before the
  // base source changes, then the new scope restores its own camera (or uses its audited fit on
  // first visit). Live incident/status props never enter this effect, so they cannot move it.
  useEffect(() => {
    const map = mapRef.current;
    if (map == null || !loaded) return;
    if (activeScopeRef.current === scope && activeNetworkRef.current === network) return;

    const departingCamera = readCameraSafely(map);
    if (departingCamera != null) {
      cameraByScopeRef.current[activeScopeRef.current] = departingCamera;
      cameraChangeRef.current?.(activeScopeRef.current, departingCamera);
    }
    activeScopeRef.current = scope;
    activeNetworkRef.current = network;
    expectedCountRef.current = manifest.datasets[scope]?.feature_count ?? 0;
    sourceLoadedForScopeRef.current = false;
    setReady(false);
    setSourcePayloadRowCount(null);
    setRenderedFeatureCount(null);
    const source = map.getSource(GIS_CONFIG.sourceId) as maplibregl.GeoJSONSource | undefined;
    source?.setData(network as Parameters<maplibregl.GeoJSONSource["setData"]>[0]);
    applyScopeCamera(map, manifest, scope, cameraByScopeRef.current[scope] ?? initialCamera);
    const appliedCamera = readCameraSafely(map);
    if (appliedCamera != null) {
      cameraByScopeRef.current[scope] = appliedCamera;
      setCameraEvidence(appliedCamera);
      cameraChangeRef.current?.(scope, appliedCamera);
    }
  }, [initialCamera, loaded, manifest, network, scope]);

  useEffect(() => {
    const map = mapRef.current;
    if (map == null || !loaded) return;
    map.setFilter(
      GIS_CONFIG.highlightLayerId,
      highlightFilter(highlightedPipeIds) as maplibregl.FilterSpecification,
    );
  }, [highlightedPipeIds, loaded]);

  useEffect(() => {
    const map = mapRef.current;
    if (map == null || !loaded) return;
    map.setFilter(
      GIS_CONFIG.selectedLayerId,
      highlightFilter(selectedPipeId == null ? [] : [selectedPipeId]) as maplibregl.FilterSpecification,
    );
  }, [loaded, selectedPipeId]);

  // Feed the footprint into its pre-created source in place (never a remount). A null zone sets
  // an empty collection, so recovery clears the drawn footprint (PR-J R22).
  useEffect(() => {
    const map = mapRef.current;
    if (map == null || !loaded) return;
    const source = map.getSource(GIS_CONFIG.zoneSourceId) as maplibregl.GeoJSONSource | undefined;
    source?.setData(
      impactZoneGeoJson(impactZone) as Parameters<maplibregl.GeoJSONSource["setData"]>[0],
    );
  }, [impactZone, loaded]);

  return (
    <div
      data-testid="gis-network-view"
      data-map-size="expanded"
      data-bound-pipe={manifest.demo_binding.pipe_id}
      data-highlighted-pipes={highlightedPipeIds.join(",")}
      data-selected-pipe={selectedPipeId ?? ""}
      data-basemap={basemap}
      data-visible-layers={Object.entries(layerVisibility)
        .filter(([, visible]) => visible)
        .map(([id]) => id)
        .join(",")}
      data-map-ready={ready}
      data-map-scope={scope}
      data-camera-center={cameraEvidence?.center.join(",") ?? ""}
      data-camera-zoom={cameraEvidence?.zoom ?? ""}
      data-camera-bearing={cameraEvidence?.bearing ?? ""}
      data-camera-pitch={cameraEvidence?.pitch ?? ""}
      data-camera-revision={cameraRevision}
      data-impact-zone={impactZone != null}
      data-source-payload-rows={sourcePayloadRowCount ?? ""}
      data-rendered-features={renderedFeatureCount ?? ""}
      className="relative h-[640px] w-full overflow-hidden rounded-lg border border-outline-variant xl:h-[720px]"
    >
      <div
        ref={containerRef}
        className="h-full w-full"
        role="application"
        aria-label="แผนที่ GIS ท่อประปามาบตาพุด (ข้อมูลเส้นท่อจริง)"
      />
      {mapFailed && (
        <div
          data-testid="gis-map-failed"
          className="absolute inset-0 flex items-center justify-center bg-surface-container-lowest p-4"
        >
          <p className="max-w-md text-center text-dense text-on-surface-variant">
            ไม่สามารถแสดงผลแผนที่ GIS ได้ — ระบบจะไม่รับรองผืนผ้าใบว่างเป็นแผนที่
            ที่พร้อมใช้งาน · ใช้แผนผังกระบวนการแทน
          </p>
        </div>
      )}
      {!mapFailed &&
        createPortal(
          // No React onClick: the details click is handled by the native listener on markerEl
          // (see the mount effect) so it can stopPropagation before maplibre's canvas listener.
          <div hidden={!layerVisibility["simulated-device"]}>
            <GisDeviceMarker
              assetId={manifest.demo_binding.scenario_asset_id}
              status={markerStatus}
            />
          </div>,
          markerEl,
        )}
      <div
        data-testid="gis-layer-controls-scroll"
        className="absolute left-2 top-2 z-10 max-w-[calc(100%-7rem)] shadow-popover"
      >
        <GisLayerControls
          basemap={basemap}
          onBasemapChange={(next) => {
            basemapRef.current = next;
            setBasemap(next);
            setBasemapFallbackReason(null);
          }}
          basemapFallbackReason={basemapFallbackReason}
        />
      </div>
      <div className="absolute bottom-2 right-2 z-10 max-w-[calc(100%-12rem)] rounded bg-surface-container-lowest/90 px-2 py-1 shadow-sm">
        <GisBasemapAttribution basemap={basemap} />
      </div>
      <button
        type="button"
        aria-label={`Fit ${scope === "full" ? "Rayong overview" : "Map Ta Phut focus"}`}
        onClick={() => {
          const map = mapRef.current;
          if (map != null) applyScopeCamera(map, manifest, scope, null);
        }}
        className="absolute right-2 top-2 rounded-md border border-outline-variant bg-surface-container-lowest/90 px-2 py-1 text-dense text-on-surface shadow-sm hover:border-primary"
      >
        Fit / Reset
      </button>
      <p
        data-testid="gis-extent-legend"
        className="absolute bottom-9 left-2 max-w-[min(32rem,calc(100%-1rem))] rounded-md bg-surface-container-lowest/90 px-2 py-1 text-[11px] text-on-surface-variant shadow-sm"
      >
        กรอบประสีน้ำเงิน = ขอบเขตชุดข้อมูล Map Ta Phut · เป็นขอบเขตทางภูมิศาสตร์และปรับตามการซูม
      </p>
      <p
        data-testid="gis-feature-status"
        className="absolute bottom-2 left-2 rounded-md bg-surface-container-lowest/90 px-2 py-1 text-[11px] text-on-surface shadow-sm"
      >
        Expected {manifest.datasets[scope]?.feature_count.toLocaleString("en-US") ?? "0"} ·
        source-loaded payload rows {sourcePayloadRowCount?.toLocaleString("en-US") ?? "—"} · rendered{" "}
        {renderedFeatureCount?.toLocaleString("en-US") ?? "—"}
      </p>
    </div>
  );
}

function addExtentLayers(
  map: maplibregl.Map,
  manifest: GisManifest,
  visibility: LayerVisibility,
): void {
  map.addSource(GIS_CONFIG.extentSourceId, {
    type: "geojson",
    data: scopeExtentGeoJson(manifest),
  });
  const color = resolveCssColor(GIS_CONFIG.colorTokens.extent);
  for (const entry of [
    {
      id: GIS_CONFIG.rayongExtentLayerId,
      scope: "full",
      catalogId: "rayong-extent",
      dash: GIS_CONFIG.rayongExtentDash,
    },
    {
      id: GIS_CONFIG.focusExtentLayerId,
      scope: "map-ta-phut",
      catalogId: "map-ta-phut-extent",
      dash: GIS_CONFIG.focusExtentDash,
    },
  ] as const) {
    map.addLayer({
      id: entry.id,
      type: "line",
      source: GIS_CONFIG.extentSourceId,
      filter: ["==", ["get", "scope"], entry.scope],
      layout: visibilityLayout(visibility[entry.catalogId]),
      paint: {
        ...(color == null ? {} : { "line-color": color }),
        "line-width": GIS_CONFIG.extentWidth,
        "line-dasharray": [...entry.dash],
      },
    });
  }
}

function addPipeLayers(
  map: maplibregl.Map,
  network: GisNetwork,
  visibility: LayerVisibility,
): void {
  map.addSource(GIS_CONFIG.sourceId, { type: "geojson", data: network });
  const layers = [
    lineLayer(GIS_CONFIG.pipeCasingLayerId, GIS_CONFIG.colorTokens.casing, GIS_CONFIG.casingWidth),
    lineLayer(GIS_CONFIG.lineLayerId, GIS_CONFIG.colorTokens.line, GIS_CONFIG.lineWidth),
    lineLayer(
      GIS_CONFIG.selectedLayerId,
      GIS_CONFIG.colorTokens.selected,
      GIS_CONFIG.selectedWidth,
      [],
      GIS_CONFIG.selectedDash,
    ),
    lineLayer(
      GIS_CONFIG.highlightLayerId,
      GIS_CONFIG.colorTokens.highlight,
      GIS_CONFIG.highlightWidth,
      [],
    ),
  ];
  for (const layer of layers) {
    const selected = layer.id === GIS_CONFIG.selectedLayerId;
    const incident = layer.id === GIS_CONFIG.highlightLayerId;
    const visible = selected
      ? visibility["selected-pipe"]
      : incident
        ? visibility["incident-impact"]
        : visibility["pipe-ry"];
    map.addLayer({ ...layer, layout: visibilityLayout(visible) });
  }
}

function lineLayer(
  id: string,
  colorToken: string,
  width: number,
  filter?: readonly number[],
  dash?: readonly number[],
): maplibregl.LineLayerSpecification {
  const color = resolveCssColor(colorToken);
  return {
    id,
    type: "line",
    source: GIS_CONFIG.sourceId,
    ...(filter == null
      ? {}
      : { filter: highlightFilter(filter) as maplibregl.FilterSpecification }),
    paint: {
      ...(color == null ? {} : { "line-color": color }),
      "line-width": width,
      ...(dash == null ? {} : { "line-dasharray": [...dash] }),
    },
  };
}

function addImpactLayers(map: maplibregl.Map, visibility: LayerVisibility): void {
  map.addSource(GIS_CONFIG.zoneSourceId, { type: "geojson", data: impactZoneGeoJson(null) });
  const color = resolveCssColor(GIS_CONFIG.colorTokens.zone);
  const layout = visibilityLayout(visibility["incident-impact"]);
  map.addLayer({
    id: GIS_CONFIG.zoneFillLayerId,
    type: "fill",
    source: GIS_CONFIG.zoneSourceId,
    layout,
    paint: {
      ...(color == null ? {} : { "fill-color": color }),
      "fill-opacity": GIS_CONFIG.zoneFillOpacity,
    },
  });
  map.addLayer({
    id: GIS_CONFIG.zoneLineLayerId,
    type: "line",
    source: GIS_CONFIG.zoneSourceId,
    layout,
    paint: {
      ...(color == null ? {} : { "line-color": color }),
      "line-width": GIS_CONFIG.zoneLineWidth,
      "line-dasharray": [...GIS_CONFIG.zoneDash],
    },
  });
}

function visibilityLayout(visible: boolean): { readonly visibility: "visible" | "none" } {
  return { visibility: visible ? "visible" : "none" };
}

const OPERATIONAL_LAYER_TARGETS: Record<OperationalLayerId, readonly string[]> = {
  "pipe-ry": [GIS_CONFIG.pipeCasingLayerId, GIS_CONFIG.lineLayerId],
  "rayong-extent": [GIS_CONFIG.rayongExtentLayerId],
  "map-ta-phut-extent": [GIS_CONFIG.focusExtentLayerId],
  "selected-pipe": [GIS_CONFIG.selectedLayerId],
  "incident-impact": [
    GIS_CONFIG.highlightLayerId,
    GIS_CONFIG.zoneFillLayerId,
    GIS_CONFIG.zoneLineLayerId,
  ],
  "simulated-device": [],
  pumps: [],
  tanks: [],
  valves: [],
  "service-zones": [],
};

function setOperationalLayerVisibility(
  map: maplibregl.Map,
  catalogId: OperationalLayerId,
  visible: boolean,
): void {
  for (const layerId of OPERATIONAL_LAYER_TARGETS[catalogId]) {
    if (map.getLayer(layerId) != null) {
      map.setLayoutProperty(layerId, "visibility", visible ? "visible" : "none");
    }
  }
}

function basemapFromError(event: unknown): BasemapCatalogEntry | null {
  const sourceId = (event as { sourceId?: unknown }).sourceId;
  if (typeof sourceId !== "string") return null;
  return (
    BASEMAP_CATALOG.find(
      (entry) => entry.id !== "offline" && basemapSourceId(entry.id) === sourceId,
    ) ?? null
  );
}

function readCamera(map: maplibregl.Map): GisCamera {
  const center = map.getCenter();
  return {
    center: [center.lng, center.lat],
    zoom: map.getZoom(),
    bearing: map.getBearing(),
    pitch: map.getPitch(),
  };
}

function readCameraSafely(map: maplibregl.Map): GisCamera | null {
  try {
    return readCamera(map);
  } catch {
    return null;
  }
}

/** A failed/half-created WebGL map can throw camera reads during cleanup; failure is already UI-visible. */
function reportCamera(
  map: maplibregl.Map,
  scope: GisScope,
  report: ((scope: GisScope, camera: GisCamera) => void) | undefined,
): void {
  if (report == null) return;
  const camera = readCameraSafely(map);
  if (camera != null) report(scope, camera);
}

function applyScopeCamera(
  map: maplibregl.Map,
  manifest: GisManifest,
  scope: GisScope,
  camera: GisCamera | null,
): void {
  if (camera != null) {
    map.jumpTo({
      center: [camera.center[0], camera.center[1]],
      zoom: camera.zoom,
      bearing: camera.bearing,
      pitch: camera.pitch,
    });
    return;
  }
  const bounds = scopeBounds(manifest, scope);
  if (bounds == null) return;
  map.fitBounds(
    [
      [bounds[0][0], bounds[0][1]],
      [bounds[1][0], bounds[1][1]],
    ],
    // Deterministic and immediate: animated low-zoom traversal can starve in-memory source
    // readiness under software WebGL and introduces a visible camera jump.
    { padding: GIS_CONFIG.fitPadding, animate: false },
  );
}

function distinctGisFeatures(
  features: readonly {
    readonly properties: { readonly global_id?: unknown; readonly pipe_id?: unknown } | null;
  }[],
): number {
  const ids = new Set<string>();
  for (const feature of features) {
    const globalId: unknown = feature.properties?.global_id;
    if (typeof globalId === "string" && globalId !== "") {
      ids.add(`global:${globalId}`);
      continue;
    }
    const pipeId: unknown = feature.properties?.pipe_id;
    if (typeof pipeId === "number") ids.add(`pipe:${pipeId}`);
  }
  return ids.size;
}

/** Re-resolve the paint tokens (used after a theme flip). Layers added on `load` may
 *  not exist yet if the theme flips first — repaint only what is present. */
function repaintFromTokens(map: maplibregl.Map | null): void {
  if (map == null) return;
  const background = resolveCssColor(GIS_CONFIG.colorTokens.background);
  if (background != null && map.getLayer("background") != null) {
    map.setPaintProperty("background", "background-color", background);
  }
  const line = resolveCssColor(GIS_CONFIG.colorTokens.line);
  if (line != null && map.getLayer(GIS_CONFIG.lineLayerId) != null) {
    map.setPaintProperty(GIS_CONFIG.lineLayerId, "line-color", line);
  }
  const casing = resolveCssColor(GIS_CONFIG.colorTokens.casing);
  if (casing != null && map.getLayer(GIS_CONFIG.pipeCasingLayerId) != null) {
    map.setPaintProperty(GIS_CONFIG.pipeCasingLayerId, "line-color", casing);
  }
  const extent = resolveCssColor(GIS_CONFIG.colorTokens.extent);
  if (extent != null) {
    for (const layerId of [GIS_CONFIG.rayongExtentLayerId, GIS_CONFIG.focusExtentLayerId]) {
      if (map.getLayer(layerId) != null) map.setPaintProperty(layerId, "line-color", extent);
    }
  }
  const selected = resolveCssColor(GIS_CONFIG.colorTokens.selected);
  if (selected != null && map.getLayer(GIS_CONFIG.selectedLayerId) != null) {
    map.setPaintProperty(GIS_CONFIG.selectedLayerId, "line-color", selected);
  }
  const highlight = resolveCssColor(GIS_CONFIG.colorTokens.highlight);
  if (highlight != null && map.getLayer(GIS_CONFIG.highlightLayerId) != null) {
    map.setPaintProperty(GIS_CONFIG.highlightLayerId, "line-color", highlight);
  }
  const zone = resolveCssColor(GIS_CONFIG.colorTokens.zone);
  if (zone != null) {
    if (map.getLayer(GIS_CONFIG.zoneFillLayerId) != null) {
      map.setPaintProperty(GIS_CONFIG.zoneFillLayerId, "fill-color", zone);
    }
    if (map.getLayer(GIS_CONFIG.zoneLineLayerId) != null) {
      map.setPaintProperty(GIS_CONFIG.zoneLineLayerId, "line-color", zone);
    }
  }
}
