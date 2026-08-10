import { expect, test } from "@playwright/test";

import {
  DEFAULT_GIS_ACCEPTANCE_BUDGETS,
  buildGisAcceptanceArchive,
  evaluateGisAcceptance,
  type GisAcceptanceInput,
} from "../lib/gisAcceptance";

const SHA = "c67bd54ec3cdf2426e2b3a1f6c01b8e88c788772";
const DIGEST = "a".repeat(64);
const GOOD: GisAcceptanceInput = {
  sha: SHA,
  captured_at_utc: "20260810T000000Z",
  source_fingerprint_sha256: DIGEST,
  approved_bundle_sha256: "b".repeat(64),
  metrics: {
    warm_first_useful_render_ms: 1_200,
    max_interaction_long_task_ms: 80,
    p95_input_to_next_paint_ms: 40,
  },
  counts: {
    focus_expected: 19,
    focus_payload_rows: 19,
    focus_rendered: 19,
    full_expected: 9273,
    full_payload_rows: 9273,
    full_rendered: 300,
  },
  checks: {
    wheel_zoom: true,
    drag_pan: true,
    zoom_limits: true,
    reset_fit: true,
    twenty_cycles: true,
    resize_1280x720: true,
    resize_1920x1080: true,
    incident_camera_stable: true,
    canvas_identity_stable: true,
    no_console_or_webgl_errors: true,
    complete_incident_journey: true,
  },
  cycle_count: 20,
  samples: {
    interaction_long_task_ms: [20, 80],
    input_to_next_paint_ms: [20, 40],
  },
  runtime_errors: [],
  environment: {
    user_agent: "Chromium test",
    platform: "test-platform",
    hardware_concurrency: 8,
    device_memory_gb: 16,
    viewport_targets: ["1280x720", "1920x1080"],
  },
};

test("GIS acceptance evaluator passes only the agreed budgets and audited counts", () => {
  const result = evaluateGisAcceptance(GOOD, DEFAULT_GIS_ACCEPTANCE_BUDGETS);
  expect(result.passed).toBe(true);
  expect(result.breaches).toEqual([]);
});

test("each performance budget fails closed with a named breach", () => {
  expect(
    evaluateGisAcceptance(
      { ...GOOD, metrics: { ...GOOD.metrics, warm_first_useful_render_ms: 2_001 } },
      DEFAULT_GIS_ACCEPTANCE_BUDGETS,
    ).breaches.join(" "),
  ).toContain("warm_first_useful_render_ms");
  expect(
    evaluateGisAcceptance(
      { ...GOOD, metrics: { ...GOOD.metrics, max_interaction_long_task_ms: 101 } },
      DEFAULT_GIS_ACCEPTANCE_BUDGETS,
    ).breaches.join(" "),
  ).toContain("max_interaction_long_task_ms");
  expect(
    evaluateGisAcceptance(
      { ...GOOD, metrics: { ...GOOD.metrics, p95_input_to_next_paint_ms: 51 } },
      DEFAULT_GIS_ACCEPTANCE_BUDGETS,
    ).breaches.join(" "),
  ).toContain("p95_input_to_next_paint_ms");
});

test("missing interactions, wrong counts, or zero full rendering cannot pass", () => {
  const missing = evaluateGisAcceptance(
    { ...GOOD, checks: { ...GOOD.checks, twenty_cycles: false } },
    DEFAULT_GIS_ACCEPTANCE_BUDGETS,
  );
  expect(missing.breaches.join(" ")).toContain("twenty_cycles");

  const badCounts = evaluateGisAcceptance(
    { ...GOOD, counts: { ...GOOD.counts, full_payload_rows: 9272, full_rendered: 0 } },
    DEFAULT_GIS_ACCEPTANCE_BUDGETS,
  );
  expect(badCounts.breaches.join(" ")).toContain("full_payload_rows");
  expect(badCounts.breaches.join(" ")).toContain("full_rendered");
});

test("missing presentation-laptop identity or target viewports cannot pass", () => {
  const missingMachine = evaluateGisAcceptance(
    {
      ...GOOD,
      environment: { ...GOOD.environment, user_agent: "", hardware_concurrency: 0 },
    },
    DEFAULT_GIS_ACCEPTANCE_BUDGETS,
  );
  expect(missingMachine.breaches.join(" ")).toContain("environment");

  const missingViewport = evaluateGisAcceptance(
    { ...GOOD, environment: { ...GOOD.environment, viewport_targets: ["1280x720"] } },
    DEFAULT_GIS_ACCEPTANCE_BUDGETS,
  );
  expect(missingViewport.breaches.join(" ")).toContain("viewport_targets");
});

test("archive survives a breach but refuses hollow SHA/digest provenance", () => {
  const failed = buildGisAcceptanceArchive({
    ...GOOD,
    metrics: { ...GOOD.metrics, p95_input_to_next_paint_ms: 51 },
  });
  expect(failed.schema).toBe("demo-gis-acceptance/v1");
  expect(failed.result).toBe("failed");
  expect(failed.breaches.join(" ")).toContain("p95_input_to_next_paint_ms");

  expect(() => buildGisAcceptanceArchive({ ...GOOD, sha: "deadbeef" })).toThrow(/sha/);
  expect(() =>
    buildGisAcceptanceArchive({ ...GOOD, approved_bundle_sha256: "cafe" }),
  ).toThrow(/approved_bundle_sha256/);
});
