import { expect, test, type Locator, type Page } from "@playwright/test";
import { mkdirSync, writeFileSync } from "node:fs";
import { dirname, resolve } from "node:path";

import { apiJson, postScenario } from "../lib/api";
import {
  buildGisAcceptanceArchive,
  percentile95,
  type GisAcceptanceChecks,
  type GisAcceptanceCounts,
  type GisAcceptanceInput,
} from "../lib/gisAcceptance";
import { stubBasemapTiles } from "../lib/gisBasemap";
import { paintedCanvasPixels } from "../lib/pngEvidence";

interface Manifest {
  readonly source: { readonly fingerprint_sha256: string };
  readonly datasets: {
    readonly "map-ta-phut": { readonly feature_count: number };
    readonly full: { readonly feature_count: number };
  };
  readonly demo_binding: { readonly pipe_id: number; readonly scenario_asset_id: string };
}
interface Camera {
  readonly center: readonly [number, number];
  readonly zoom: number;
  readonly bearing: number;
  readonly pitch: number;
}
interface Measurements {
  longTasks: number[];
  inputToNextPaint: number[];
  longTaskSupported: boolean;
}

const UNPROVEN = 9_999_999;
const VIEWPORTS = ["1280x720", "1920x1080"] as const;
const FALSE_CHECKS: GisAcceptanceChecks = {
  wheel_zoom: false,
  drag_pan: false,
  zoom_limits: false,
  reset_fit: false,
  twenty_cycles: false,
  resize_1280x720: false,
  resize_1920x1080: false,
  incident_camera_stable: false,
  canvas_identity_stable: false,
  no_console_or_webgl_errors: false,
  complete_incident_journey: false,
};
const EMPTY_COUNTS: GisAcceptanceCounts = {
  focus_expected: 0,
  focus_payload_rows: 0,
  focus_rendered: 0,
  full_expected: 0,
  full_payload_rows: 0,
  full_rendered: 0,
};

test("Topic 2 GIS interaction and performance acceptance", async ({ page }) => {
  const requestedBasemapHosts = await stubBasemapTiles(page);
  const sha = requiredEnv("GIS_ACCEPTANCE_SHA");
  const approvedBundle = requiredEnv("GIS_APPROVED_BUNDLE_SHA256");
  const archivePath = resolve(requiredEnv("GIS_ACCEPTANCE_OUT"));
  const manifest = await apiJson<Manifest>("/api/twin/gis/manifest");
  const runtimeErrors: string[] = [];
  const checks: Record<keyof GisAcceptanceChecks, boolean> = { ...FALSE_CHECKS };
  const counts: Record<keyof GisAcceptanceCounts, number> = { ...EMPTY_COUNTS };
  let cycleCount = 0;
  let warmFirstUsefulRenderMs = UNPROVEN;
  let measurements: Measurements = { longTasks: [], inputToNextPaint: [], longTaskSupported: false };
  let journeyError: unknown = null;

  page.on("console", (message) => {
    if (message.type() === "error" || /webgl|maplibre|pipe-gis/i.test(message.text())) {
      runtimeErrors.push(`console.${message.type()}: ${message.text()}`);
    }
  });
  page.on("pageerror", (error) => runtimeErrors.push(`pageerror: ${error.message}`));

  try {
    expect(manifest.datasets["map-ta-phut"].feature_count).toBe(19);
    expect(manifest.datasets.full.feature_count).toBe(9273);
    expect(manifest.demo_binding.scenario_asset_id).toBe("P-2");
    await postScenario("normal");
    await page.goto("/operations");
    const usefulRenderStart = Date.now();
    await page.getByRole("tab", { name: /แผนที่ GIS มาบตาพุด/ }).click();
    const view = page.getByTestId("gis-network-view");
    const canvas = view.locator("canvas");
    await expect(view).toHaveAttribute("data-map-ready", "true", { timeout: 30_000 });
    await expect(view).toHaveAttribute("data-basemap", "street");
    await expect(page.getByRole("link", { name: /OpenStreetMap contributors/ })).toBeVisible();
    await expect.poll(() => requestedBasemapHosts.has("tile.openstreetmap.org")).toBe(true);
    await expect(view).toHaveAttribute("data-map-scope", "map-ta-phut");
    await expect(view).toHaveAttribute("data-source-payload-rows", "19");
    await expect(view).toHaveAttribute("data-rendered-features", "19");
    await expect(view).toHaveAttribute("data-highlighted-pipes", "");
    await expect(view).toHaveAttribute("data-impact-zone", "false");
    await expect(page.getByTestId("impact-drawer")).toHaveCount(0);
    await expect(canvas).toBeVisible();
    await expect.poll(() => paintedCanvasPixels(page)).toBeGreaterThan(50);
    warmFirstUsefulRenderMs = Date.now() - usefulRenderStart;
    counts.focus_expected = manifest.datasets["map-ta-phut"].feature_count;
    counts.focus_payload_rows = await numberAttribute(view, "data-source-payload-rows");
    counts.focus_rendered = await numberAttribute(view, "data-rendered-features");

    await installMeasurements(page);
    await canvas.evaluate((element) => {
      element.dataset.acceptanceCanvasIdentity = "original-webgl-canvas";
      element.addEventListener("webglcontextlost", () => console.error("GIS acceptance: WebGL context lost"));
      element.addEventListener("webglcontextcreationerror", () => console.error("GIS acceptance: WebGL context creation failed"));
    });

    const fittedFocus = await readCamera(view);
    await wheel(canvas, page, -480);
    await expect.poll(async () => (await readCamera(view)).zoom).not.toBeCloseTo(fittedFocus.zoom, 3);
    checks.wheel_zoom = true;
    const beforePan = await readCamera(view);
    await drag(canvas, page, 70, 38);
    await expect.poll(async () => centerDistance(await readCamera(view), beforePan)).toBeGreaterThan(0.00001);
    checks.drag_pan = true;
    await page.getByRole("button", { name: /Fit Map Ta Phut focus/i }).click();
    await expect.poll(async () => cameraDistance(await readCamera(view), fittedFocus)).toBeLessThan(0.001);
    await page.waitForTimeout(500);
    checks.reset_fit = true;

    for (let index = 0; index < 20; index += 1) {
      const cycleStart = await readCamera(view);
      await wheel(canvas, page, index % 2 === 0 ? -480 : 480);
      await expect
        .poll(async () => Math.abs((await readCamera(view)).zoom - cycleStart.zoom))
        .toBeGreaterThan(0.001);
      const afterWheel = await readCamera(view);
      await drag(canvas, page, index % 2 === 0 ? 30 : -30, index % 3 === 0 ? 20 : -20);
      await expect
        .poll(async () => centerDistance(await readCamera(view), afterWheel))
        .toBeGreaterThan(0.000001);
      cycleCount += 1;
    }
    checks.twenty_cycles = cycleCount === 20;
    await expect.poll(() => paintedCanvasPixels(page)).toBeGreaterThan(50);
    await saturateZoom(canvas, page, -1_200, 8);
    const maximumZoom = (await readCamera(view)).zoom;
    await saturateZoom(canvas, page, 1_200, 12);
    const minimumZoom = (await readCamera(view)).zoom;
    expect(maximumZoom).toBeLessThanOrEqual(17.001);
    expect(minimumZoom).toBeGreaterThanOrEqual(-0.001);
    checks.zoom_limits = true;
    await page.getByRole("button", { name: /Fit Map Ta Phut focus/i }).click();
    await expect.poll(async () => cameraDistance(await readCamera(view), fittedFocus)).toBeLessThan(0.001);
    const focusCamera = await readCamera(view);

    await page.getByRole("button", { name: /Rayong overview · 9,273 pipes/ }).click();
    await expect(view).toHaveAttribute("data-map-scope", "full", { timeout: 30_000 });
    await expect(view).toHaveAttribute("data-source-payload-rows", "9273", { timeout: 30_000 });
    await expect.poll(async () => numberAttribute(view, "data-rendered-features")).toBeGreaterThan(0);
    await expect.poll(() => paintedCanvasPixels(page)).toBeGreaterThan(50);
    counts.full_expected = manifest.datasets.full.feature_count;
    counts.full_payload_rows = await numberAttribute(view, "data-source-payload-rows");
    counts.full_rendered = await numberAttribute(view, "data-rendered-features");
    await wheel(canvas, page, -320);
    await drag(canvas, page, -55, 30);
    const overviewCamera = await readCamera(view);
    await page.getByRole("button", { name: /Map Ta Phut focus · 19 pipes/ }).click();
    await expect(view).toHaveAttribute("data-source-payload-rows", "19");
    await expect.poll(async () => cameraDistance(await readCamera(view), focusCamera)).toBeLessThan(0.001);
    await page.getByRole("button", { name: /Rayong overview · 9,273 pipes/ }).click();
    await expect.poll(async () => cameraDistance(await readCamera(view), overviewCamera)).toBeLessThan(0.001);
    await page.getByRole("button", { name: /Map Ta Phut focus · 19 pipes/ }).click();
    await expect(view).toHaveAttribute("data-map-scope", "map-ta-phut");
    await expect.poll(async () => cameraDistance(await readCamera(view), focusCamera)).toBeLessThan(0.001);

    await proveViewport(page, view, { width: 1280, height: 720 });
    checks.resize_1280x720 = true;
    await proveViewport(page, view, { width: 1920, height: 1080 });
    checks.resize_1920x1080 = true;

    await page.getByTestId("gis-device-marker").click();
    await expect(view).toHaveAttribute("data-selected-pipe", String(manifest.demo_binding.pipe_id));
    await expect(page.getByTestId("gis-pipe-details")).toHaveCount(0);
    await wheel(canvas, page, -280);
    await drag(canvas, page, 62, -36);
    const incidentCamera = await readCamera(view);
    await postScenario("pressure_drop");
    await expect(view).toHaveAttribute("data-highlighted-pipes", String(manifest.demo_binding.pipe_id), { timeout: 40_000 });
    await expect(view).toHaveAttribute("data-impact-zone", "true", { timeout: 40_000 });
    await expect(page.getByTestId("low-pressure-area")).toBeVisible();
    await expect.poll(async () => cameraDistance(await readCamera(view), incidentCamera)).toBeLessThan(0.001);
    await expect(canvas).toHaveAttribute("data-acceptance-canvas-identity", "original-webgl-canvas");
    await page.getByTestId("low-pressure-area").click();
    await expect(page.getByTestId("impact-drawer").getByTestId("impact-count")).toContainText("200");
    await postScenario("normal");
    await expect(view).toHaveAttribute("data-highlighted-pipes", "", { timeout: 60_000 });
    await expect(view).toHaveAttribute("data-impact-zone", "false", { timeout: 60_000 });
    await expect(page.getByTestId("low-pressure-area")).toHaveCount(0);
    await expect(page.getByTestId("impact-drawer")).toHaveCount(0);
    const recovery = page.getByRole("alertdialog");
    await expect(recovery).toContainText("กลับคืนสู่สภาวะปกติ");
    await recovery.getByRole("button", { name: "OK" }).click();
    await expect.poll(async () => cameraDistance(await readCamera(view), incidentCamera)).toBeLessThan(0.001);
    await expect(canvas).toHaveAttribute("data-acceptance-canvas-identity", "original-webgl-canvas");
    await expect.poll(() => paintedCanvasPixels(page)).toBeGreaterThan(50);
    checks.incident_camera_stable = true;
    checks.canvas_identity_stable = true;
    checks.complete_incident_journey = true;
  } catch (error: unknown) {
    journeyError = error;
  } finally {
    try {
      await postScenario("normal");
    } catch (error: unknown) {
      runtimeErrors.push(`normal recovery failed: ${errorMessage(error)}`);
    }
    try {
      measurements = await readMeasurements(page);
      if (!measurements.longTaskSupported) runtimeErrors.push("Long Task API unsupported");
    } catch (error: unknown) {
      runtimeErrors.push(`performance collection failed: ${errorMessage(error)}`);
    }
    checks.no_console_or_webgl_errors = runtimeErrors.length === 0;
    const environment = await browserEnvironment(page).catch(() => ({
      user_agent: "unavailable", platform: "unavailable", hardware_concurrency: 0,
      device_memory_gb: null, viewport_targets: [...VIEWPORTS],
    }));
    const input: GisAcceptanceInput = {
      sha,
      captured_at_utc: new Date().toISOString(),
      source_fingerprint_sha256: manifest.source.fingerprint_sha256,
      approved_bundle_sha256: approvedBundle,
      metrics: {
        warm_first_useful_render_ms: warmFirstUsefulRenderMs,
        max_interaction_long_task_ms: Math.max(0, ...measurements.longTasks),
        p95_input_to_next_paint_ms: percentile95(measurements.inputToNextPaint),
      },
      counts,
      checks,
      cycle_count: cycleCount,
      samples: { interaction_long_task_ms: measurements.longTasks, input_to_next_paint_ms: measurements.inputToNextPaint },
      runtime_errors: runtimeErrors,
      environment,
    };
    const archive = buildGisAcceptanceArchive(input);
    mkdirSync(dirname(archivePath), { recursive: true });
    writeFileSync(archivePath, `${JSON.stringify(archive, null, 2)}\n`, { flag: "wx" });
    if (journeyError == null && archive.result !== "passed") {
      journeyError = new Error(`GIS acceptance failed: ${archive.breaches.join("; ")}`);
    }
  }
  if (journeyError != null) throw journeyError;
});

function requiredEnv(name: string): string {
  const value = process.env[name]?.trim();
  if (!value) throw new Error(`${name} is required`);
  return value;
}
async function numberAttribute(locator: Locator, name: string): Promise<number> {
  const value = Number(await locator.getAttribute(name));
  if (!Number.isFinite(value)) throw new Error(`${name} is not numeric`);
  return value;
}
async function readCamera(view: Locator): Promise<Camera> {
  const center = (await view.getAttribute("data-camera-center"))?.split(",").map(Number) ?? [];
  const rest = [
    Number(await view.getAttribute("data-camera-zoom")),
    Number(await view.getAttribute("data-camera-bearing")),
    Number(await view.getAttribute("data-camera-pitch")),
  ];
  if (center.length !== 2 || ![...center, ...rest].every(Number.isFinite)) throw new Error("camera evidence is unavailable");
  return { center: [center[0], center[1]], zoom: rest[0], bearing: rest[1], pitch: rest[2] };
}
function centerDistance(left: Camera, right: Camera): number {
  return Math.hypot(left.center[0] - right.center[0], left.center[1] - right.center[1]);
}
function cameraDistance(left: Camera, right: Camera): number {
  return Math.max(centerDistance(left, right), Math.abs(left.zoom - right.zoom), Math.abs(left.bearing - right.bearing), Math.abs(left.pitch - right.pitch));
}
async function wheel(canvas: Locator, page: Page, deltaY: number): Promise<void> {
  const view = page.getByTestId("gis-network-view");
  const revision = await numberAttribute(view, "data-camera-revision");
  await canvas.hover();
  await page.mouse.wheel(0, deltaY);
  await expect
    .poll(async () => numberAttribute(view, "data-camera-revision"))
    .toBeGreaterThan(revision);
}
async function drag(canvas: Locator, page: Page, dx: number, dy: number): Promise<void> {
  const view = page.getByTestId("gis-network-view");
  const revision = await numberAttribute(view, "data-camera-revision");
  const box = await canvas.boundingBox();
  if (box == null) throw new Error("GIS canvas has no bounding box");
  const x = box.x + box.width / 2;
  const y = box.y + box.height / 2;
  await page.mouse.move(x, y);
  await page.mouse.down();
  await page.mouse.move(x + dx, y + dy, { steps: 3 });
  await page.mouse.up();
  await expect
    .poll(async () => numberAttribute(view, "data-camera-revision"))
    .toBeGreaterThan(revision);
}
async function saturateZoom(
  canvas: Locator,
  page: Page,
  deltaY: number,
  pulses: number,
): Promise<void> {
  await canvas.hover();
  for (let index = 0; index < pulses; index += 1) {
    await page.mouse.wheel(0, deltaY);
    await page.waitForTimeout(100);
  }
  await page.waitForTimeout(700);
}
async function proveViewport(page: Page, view: Locator, viewport: { width: number; height: number }): Promise<void> {
  await page.setViewportSize(viewport);
  await expect(view).toHaveAttribute("data-map-ready", "true");
  await expect(view.locator("canvas")).toBeVisible();
  await expect.poll(() => paintedCanvasPixels(page)).toBeGreaterThan(50);
}
async function installMeasurements(page: Page): Promise<void> {
  await page.evaluate(() => {
    const state: Measurements = { longTasks: [], inputToNextPaint: [], longTaskSupported: PerformanceObserver.supportedEntryTypes.includes("longtask") };
    (window as typeof window & { __gisAcceptanceMeasurements?: Measurements }).__gisAcceptanceMeasurements = state;
    if (state.longTaskSupported) {
      new PerformanceObserver((list) => {
        for (const entry of list.getEntries()) state.longTasks.push(entry.duration);
      }).observe({ type: "longtask" });
    }
    const sampleNextPaint = (): void => {
      const started = performance.now();
      requestAnimationFrame(() => {
        setTimeout(() => state.inputToNextPaint.push(performance.now() - started), 0);
      });
    };
    document.addEventListener("wheel", sampleNextPaint, { capture: true, passive: true });
    document.addEventListener("pointermove", sampleNextPaint, { capture: true, passive: true });
  });
}
async function readMeasurements(page: Page): Promise<Measurements> {
  await page.waitForTimeout(100);
  return page.evaluate(() => {
    const state = (window as typeof window & { __gisAcceptanceMeasurements?: Measurements }).__gisAcceptanceMeasurements;
    if (state == null) throw new Error("browser measurements were not installed");
    return { longTasks: [...state.longTasks], inputToNextPaint: [...state.inputToNextPaint], longTaskSupported: state.longTaskSupported };
  });
}
async function browserEnvironment(page: Page): Promise<GisAcceptanceInput["environment"]> {
  return page.evaluate((viewportTargets) => {
    const extended = navigator as Navigator & { deviceMemory?: number };
    return {
      user_agent: navigator.userAgent,
      platform: navigator.platform,
      hardware_concurrency: navigator.hardwareConcurrency,
      device_memory_gb: extended.deviceMemory ?? null,
      viewport_targets: viewportTargets,
    };
  }, [...VIEWPORTS]);
}
function errorMessage(error: unknown): string {
  return error instanceof Error ? error.message : String(error);
}
