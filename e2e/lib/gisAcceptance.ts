export interface GisAcceptanceMetrics {
  readonly warm_first_useful_render_ms: number;
  readonly max_interaction_long_task_ms: number;
  readonly p95_input_to_next_paint_ms: number;
}

export type GisAcceptanceBudgets = GisAcceptanceMetrics;

export const DEFAULT_GIS_ACCEPTANCE_BUDGETS: GisAcceptanceBudgets = {
  warm_first_useful_render_ms: 2_000,
  max_interaction_long_task_ms: 100,
  p95_input_to_next_paint_ms: 50,
};

export interface GisAcceptanceCounts {
  readonly focus_expected: number;
  readonly focus_payload_rows: number;
  readonly focus_rendered: number;
  readonly full_expected: number;
  readonly full_payload_rows: number;
  readonly full_rendered: number;
}

export interface GisAcceptanceChecks {
  readonly wheel_zoom: boolean;
  readonly drag_pan: boolean;
  readonly zoom_limits: boolean;
  readonly reset_fit: boolean;
  readonly twenty_cycles: boolean;
  readonly resize_1280x720: boolean;
  readonly resize_1920x1080: boolean;
  readonly incident_camera_stable: boolean;
  readonly canvas_identity_stable: boolean;
  readonly no_console_or_webgl_errors: boolean;
  readonly complete_incident_journey: boolean;
}

export interface GisAcceptanceInput {
  readonly sha: string;
  readonly captured_at_utc: string;
  readonly source_fingerprint_sha256: string;
  readonly approved_bundle_sha256: string;
  readonly metrics: GisAcceptanceMetrics;
  readonly counts: GisAcceptanceCounts;
  readonly checks: GisAcceptanceChecks;
  readonly cycle_count: number;
  readonly samples: {
    readonly interaction_long_task_ms: readonly number[];
    readonly input_to_next_paint_ms: readonly number[];
  };
  readonly runtime_errors: readonly string[];
  readonly environment: {
    readonly user_agent: string;
    readonly platform: string;
    readonly hardware_concurrency: number;
    readonly device_memory_gb: number | null;
    readonly viewport_targets: readonly string[];
  };
}

export interface GisAcceptanceEvaluation {
  readonly passed: boolean;
  readonly breaches: readonly string[];
}

const METRIC_KEYS: readonly (keyof GisAcceptanceMetrics)[] = [
  "warm_first_useful_render_ms",
  "max_interaction_long_task_ms",
  "p95_input_to_next_paint_ms",
];

type ReportedOperatingSystem = "linux" | "macos" | "windows";

function reportedOperatingSystem(value: string): ReportedOperatingSystem | null {
  const normalized = value.toLowerCase();
  if (normalized.includes("windows") || normalized.includes("win32")) return "windows";
  if (
    normalized.includes("macintosh") ||
    normalized.includes("macintel") ||
    normalized.includes("mac os")
  ) {
    return "macos";
  }
  if (normalized.includes("linux") || normalized.includes("x11")) return "linux";
  return null;
}

export function evaluateGisAcceptance(
  input: GisAcceptanceInput,
  budgets: GisAcceptanceBudgets,
): GisAcceptanceEvaluation {
  const breaches: string[] = [];
  for (const key of METRIC_KEYS) {
    const value = input.metrics[key];
    const budget = budgets[key];
    if (!Number.isFinite(value) || value < 0) breaches.push(`${key} invalid (${value})`);
    else if (value > budget) breaches.push(`${key} ${value} > ${budget}`);
  }
  for (const [name, passed] of Object.entries(input.checks)) {
    if (!passed) breaches.push(`${name} was not proven`);
  }
  if (input.cycle_count !== 20) breaches.push(`cycle_count ${input.cycle_count} != 20`);
  if (input.samples.input_to_next_paint_ms.length === 0) {
    breaches.push("input_to_next_paint_ms samples missing");
  }
  if (input.runtime_errors.length > 0) {
    breaches.push(`runtime_errors recorded (${input.runtime_errors.length})`);
  }
  if (
    input.environment.user_agent.trim() === "" ||
    input.environment.platform.trim() === "" ||
    !Number.isInteger(input.environment.hardware_concurrency) ||
    input.environment.hardware_concurrency <= 0
  ) {
    breaches.push("environment presentation-laptop identity is incomplete");
  }
  const userAgentOs = reportedOperatingSystem(input.environment.user_agent);
  const platformOs = reportedOperatingSystem(input.environment.platform);
  if (userAgentOs === null || platformOs === null) {
    breaches.push("browser or presentation-platform operating system is unrecognized");
  } else if (userAgentOs !== platformOs) {
    breaches.push(
      `browser user agent ${userAgentOs} contradicts presentation platform ${platformOs}`,
    );
  }
  const targetViewports = new Set(input.environment.viewport_targets);
  if (!targetViewports.has("1280x720") || !targetViewports.has("1920x1080")) {
    breaches.push("environment viewport_targets are incomplete");
  }
  const measuredLongTask = Math.max(0, ...input.samples.interaction_long_task_ms);
  if (measuredLongTask !== input.metrics.max_interaction_long_task_ms) {
    breaches.push("max_interaction_long_task_ms does not match raw samples");
  }
  const measuredP95 = percentile95(input.samples.input_to_next_paint_ms);
  if (measuredP95 !== input.metrics.p95_input_to_next_paint_ms) {
    breaches.push("p95_input_to_next_paint_ms does not match raw samples");
  }
  const expectedCounts: ReadonlyArray<readonly [keyof GisAcceptanceCounts, number]> = [
    ["focus_expected", 19],
    ["focus_payload_rows", 19],
    ["focus_rendered", 19],
    ["full_expected", 9273],
    ["full_payload_rows", 9273],
  ];
  for (const [key, expected] of expectedCounts) {
    if (input.counts[key] !== expected) {
      breaches.push(`${key} ${input.counts[key]} != ${expected}`);
    }
  }
  if (!Number.isFinite(input.counts.full_rendered) || input.counts.full_rendered <= 0) {
    breaches.push(`full_rendered must be > 0 (got ${input.counts.full_rendered})`);
  }
  return { passed: breaches.length === 0, breaches };
}

export function percentile95(samples: readonly number[]): number {
  if (samples.length === 0) return Number.NaN;
  const sorted = [...samples].sort((left, right) => left - right);
  return sorted[Math.max(0, Math.ceil(sorted.length * 0.95) - 1)];
}

export interface GisAcceptanceArchive extends GisAcceptanceInput {
  readonly schema: "demo-gis-acceptance/v1";
  readonly budgets: GisAcceptanceBudgets;
  readonly breaches: readonly string[];
  readonly result: "passed" | "failed";
}

const COMMIT_SHA = /^[0-9a-f]{40}$|^[0-9a-f]{64}$/;
const SHA256 = /^[0-9a-f]{64}$/;

export function buildGisAcceptanceArchive(input: GisAcceptanceInput): GisAcceptanceArchive {
  if (!COMMIT_SHA.test(input.sha)) throw new Error(`sha is not a commit id: ${input.sha}`);
  if (!SHA256.test(input.source_fingerprint_sha256)) {
    throw new Error("source_fingerprint_sha256 must be 64-hex");
  }
  if (!SHA256.test(input.approved_bundle_sha256)) {
    throw new Error("approved_bundle_sha256 must be 64-hex");
  }
  const evaluation = evaluateGisAcceptance(input, DEFAULT_GIS_ACCEPTANCE_BUDGETS);
  return {
    schema: "demo-gis-acceptance/v1",
    ...input,
    budgets: DEFAULT_GIS_ACCEPTANCE_BUDGETS,
    breaches: evaluation.breaches,
    result: evaluation.passed ? "passed" : "failed",
  };
}
