/**
 * Types mirroring the twin API (PR-7a/7b) exactly — field-for-field with `api/app/models.py`.
 * Every value here is SIMULATED except real branch/geography labels; the API carries a
 * `simulated` flag rather than the UI assuming it.
 */
import type { StatusKind } from "@/components/StatusChip";

/** The twin's status vocabulary is the API's `TwinStatus`, which equals PR-6's `StatusKind`. */
export type TwinStatus = StatusKind;

export type Signal =
  | "pressure_bar"
  | "flow_m3h"
  | "power_kw"
  | "vibration"
  | "bearing_temp_c";

export type DeviceKind = "pump" | "motor" | "valve" | "sensor";
export type ProcessNodeKind = "intake" | "tank" | "service-zone" | "device" | "junction";

export interface TwinNode {
  readonly node: string;
  readonly x: number;
  readonly y: number;
  readonly kind: ProcessNodeKind;
  readonly label: string;
}

export interface TwinPipe {
  readonly pipe_id: string;
  readonly from_node: string;
  readonly to_node: string;
  readonly dma: string | null;
  readonly x1: number;
  readonly y1: number;
  readonly x2: number;
  readonly y2: number;
}

export interface TwinDeviceView {
  readonly asset_id: string;
  readonly kind: DeviceKind;
  readonly node: string;
  readonly x: number;
  readonly y: number;
  readonly dma: string | null;
  readonly status: TwinStatus;
  readonly simulated: boolean;
}

export interface TwinTopology {
  readonly nodes: readonly TwinNode[];
  readonly pipes: readonly TwinPipe[];
  readonly devices: readonly TwinDeviceView[];
  readonly simulated: boolean;
}

export interface EquipmentStatusItem {
  readonly asset_id: string;
  readonly kind: "pump" | "motor" | "valve" | "sensor";
  readonly status: TwinStatus;
  readonly simulated: boolean;
}

export interface EquipmentStatusResponse {
  readonly total: number;
  readonly equipment: readonly EquipmentStatusItem[];
  readonly simulated: boolean;
}

export interface SignalBand {
  readonly low: number;
  readonly high: number;
}

export interface BandsResponse {
  /** NESTED: `bands[signal].low` — not `bands.low`. */
  readonly bands: Readonly<Record<string, SignalBand>>;
  readonly simulated: boolean;
}

export interface SecResponse {
  readonly asset_id: string;
  readonly sec_kwh_per_m3: number | null;
  readonly power_kw: number | null;
  readonly flow_m3h: number | null;
  readonly power_observed_at: string | null;
  readonly flow_observed_at: string | null;
  readonly skew_s: number | null;
  readonly simulated: boolean;
  readonly detail: string | null;
}

/** Distinct affected accounts per PWA top-level customer type. The three sum to `count`. */
export interface TypeBreakdown {
  readonly type_1: number;
  readonly type_2: number;
  readonly type_3: number;
}

export interface AffectedCustomer {
  readonly customer_id: string;
  readonly node: string;
  readonly area: string;
  readonly branch: string;
  // Enriched (PR-I) — non-null only when MTP_CUSTOMER_IMPACT_ENABLED; null/absent otherwise.
  readonly type_code?: number | null;
  readonly subtype_code?: number | null;
  readonly account_no?: string | null;
  readonly meter_no?: string | null;
  readonly latest_usage_m3?: number | null;
}

export interface ImpactResponse {
  readonly pipe_id: string;
  readonly affected_pipe_ids: readonly string[];
  readonly customers: readonly AffectedCustomer[];
  readonly count: number;
  readonly simulated: boolean;
  // Enriched (PR-I) — null when the Map Ta Phut customer feature is off.
  readonly zone?: string | null;
  readonly type_breakdown?: TypeBreakdown | null;
}

/** One closed monthly meter period. Integer m³ so `usage = reading − previous` is exact. */
export interface DemoMeterReading {
  readonly period: string;
  readonly previous_reading_m3: number;
  readonly reading_m3: number;
  readonly usage_m3: number;
}

/** One SIMULATED Map Ta Phut account + its 12-month history (`GET /api/twin/customers/{id}`). */
export interface DemoCustomerDetail {
  readonly customer_id: string;
  readonly account_no: string;
  readonly meter_no: string;
  readonly type_code: number;
  readonly subtype_code: number;
  readonly meter_size: string;
  readonly pressure_zone_id: string;
  readonly address_label: string;
  readonly area: string;
  readonly branch: string;
  readonly profile_version: string;
  readonly readings: readonly DemoMeterReading[];
  readonly simulated: boolean;
}

export interface ImpactZoneFeature {
  readonly type: "Feature";
  readonly properties: Readonly<Record<string, unknown>>;
  readonly geometry: Readonly<Record<string, unknown>>;
}

/** The SIMULATED low-pressure footprint (`GET /api/twin/gis/impact-zones`) — never real GIS. */
export interface ImpactZoneCollection {
  readonly type: "FeatureCollection";
  readonly scenario_id: string;
  readonly zone_id: string;
  readonly provenance: "SIMULATED_LOW_PRESSURE_FOOTPRINT";
  readonly features: readonly ImpactZoneFeature[];
  readonly simulated: boolean;
}

/** A live frame on `WS /ws/twin`. `kind` is a data frame ("status"|"health") or a control
 *  frame ("disabled"|"busy") the server sends before closing. */
export interface TwinEventFrame {
  readonly event_version?: number;
  readonly kind: "status" | "health" | "disabled" | "busy";
  readonly asset_id?: string;
  readonly status?: TwinStatus;
  readonly signal?: Signal | null;
  readonly value?: number | null;
  readonly observed_at?: string | null;
  readonly published_at?: string | null;
  readonly health_score?: number | null;
  readonly pttf_hours?: number | null;
  readonly model_version?: string | null;
  readonly detail?: string;
}

/** One entry per (kind|signal), retained RAW so drop-state can be re-derived once bands load. */
export interface SignalState {
  readonly status: TwinStatus;
  readonly value: number | null;
  readonly observed_at: string | null;
  /** Client-local incident-episode sequence; not part of the WebSocket contract. */
  readonly episodeRevision?: number;
}

/** The live state accumulated for one device from its frames + the topology baseline. */
export interface DeviceLiveState {
  /** Latest per-signal status frame, keyed by signal. */
  readonly perSignal: Readonly<Record<string, SignalState>>;
  /** Latest health frame (seeded from topology.status on load). */
  readonly health: SignalState | null;
}

export type ConnectionState = "connecting" | "open" | "reconnecting" | "closed" | "disabled";

// ── Rayong pipe-GIS bundle (PR-H) — field-for-field with the api GIS models ──────────

export interface GisFileDigest {
  readonly sha256: string;
  readonly bytes: number;
}

export interface GisSource {
  readonly dataset: string;
  readonly crs: "EPSG:32647";
  readonly output_crs: "EPSG:4326";
  readonly feature_count: number;
  readonly fingerprint_sha256: string;
  readonly files: Readonly<Record<string, GisFileDigest>>;
}

export interface GisDatasetSummary {
  readonly file: string;
  readonly feature_count: number;
  /** [west, south, east, north] in WGS84 degrees. */
  readonly bounds_wgs84: readonly number[];
  readonly length_m: number;
  readonly sha256: string;
  readonly bytes: number;
}

/** A property value the builder's allowlist can emit. */
export type GisPropertyValue = string | number | null;

export interface GisDemoBinding {
  readonly scenario_asset_id: string;
  readonly pipe_id: number;
  readonly rule: string;
  readonly midpoint_wgs84: readonly number[];
  /** The attachment is a demo decision, not surveyed truth — always SIMULATED. */
  readonly placement: "SIMULATED";
  readonly properties: Readonly<Record<string, GisPropertyValue>>;
}

export interface GisProvenance {
  readonly geometry: "REAL";
  readonly attributes: "REAL";
  readonly binding: "SIMULATED";
  readonly placement: "SIMULATED";
  readonly distribution: string;
}

/** East Water's official 2025 water-grid figure — system-wide CONTEXT only. */
export interface EnergyReference {
  readonly value_kwh_per_m3: number;
  readonly unit: string;
  readonly year: number;
  readonly scope: "system-wide";
  readonly operator: string;
  readonly source_url: string;
  readonly station_specific: false;
}

export interface GisManifest {
  readonly schema_version: "pipe-ry-gis-1";
  readonly generated_at: string;
  readonly source: GisSource;
  readonly datasets: Readonly<Record<string, GisDatasetSummary>>;
  readonly demo_binding: GisDemoBinding;
  readonly provenance: GisProvenance;
  readonly energy_reference: EnergyReference;
}

export interface GisLineFeature {
  readonly type: "Feature";
  readonly properties: Readonly<Record<string, GisPropertyValue>>;
  readonly geometry: {
    readonly type: "LineString" | "MultiLineString";
    readonly coordinates: unknown;
  };
}

export interface GisNetwork {
  readonly type: "FeatureCollection";
  readonly features: readonly GisLineFeature[];
}

export type GisScope = "map-ta-phut" | "full";

/** MapLibre camera state retained independently for each GIS scope. */
export interface GisCamera {
  readonly center: readonly [number, number];
  readonly zoom: number;
  readonly bearing: number;
  readonly pitch: number;
}

/** The GIS view's lifecycle: dark landing distinguishes disabled from broken. */
export type GisAvailability = "idle" | "loading" | "ready" | "disabled" | "unavailable";

export type TwinView = "logical" | "gis";
