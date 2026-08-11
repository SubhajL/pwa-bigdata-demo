import { expect, test, type Page } from "@playwright/test";

import { API_BASE, WEB_BASE, apiJson, postScenario } from "../lib/api";
import { GIS_BASEMAP_HOSTS, stubBasemapTiles } from "../lib/gisBasemap";
import { paintedCanvasPixels } from "../lib/pngEvidence";

// Topic ๒ realism — the Rayong pipe-GIS view (PR-H, criteria 2.1–2.5 realism).
//
// PR-H LANDS DARK: the default stack runs with PIPE_GIS_ENABLED off. The dark-landing
// UX is proven on EVERY stack — when the live API happens to be enabled, the GIS
// endpoints are route-stubbed to 404 for that one test, so the proof never self-skips.
// The four real-geometry proofs are gated on the stack's own report
// (`/api/twin/gis/manifest`): enable locally with
//     make gis-build GIS_SOURCE='…/PIPE RY.shp' GIS_APPROVED_SOURCE_FINGERPRINT="$FP"
//     PIPE_GIS_ENABLED=1 PIPE_GIS_APPROVED_SOURCE_FINGERPRINT="$FP" \
//       PIPE_GIS_APPROVED_BUNDLE_SHA256="$BUNDLE_FP" make demo-e2e
// Activation for a judged run stays permission-gated (docs/data/pipe-ry-provenance.md).
// A 503 is deliberately NOT a skip: an enabled stack with a broken bundle must fail.
//
// SUITE-STATE CONTRACT: scenario-transitions deliberately leaves P-2 degraded, and the
// later topic2-twin/topic3 specs depend on that warm state. The recovery proof below
// therefore RESTORES pressure_drop in a `finally` and waits for the degraded
// observable before finishing — an enabled full-suite run must not end P-2 healthy.

interface GisManifestLite {
  datasets: Record<string, { feature_count: number }>;
  demo_binding: { pipe_id: number; scenario_asset_id: string; placement: string };
  energy_reference: { value_kwh_per_m3: number; year: number; scope: string };
  provenance: { geometry: string; binding: string };
}

let manifestStatus = 0;

test.beforeAll(async () => {
  const response = await fetch(`${API_BASE}/api/twin/gis/manifest`);
  manifestStatus = response.status;
});

async function openGisTab(page: Page): Promise<Set<string>> {
  const requestedBasemapHosts = await stubBasemapTiles(page);
  await page.goto("/operations");
  await page.getByRole("tab", { name: /แผนที่ GIS มาบตาพุด/ }).click();
  return requestedBasemapHosts;
}

async function stubRendererFixture(page: Page): Promise<void> {
  const manifest = {
    schema_version: "pipe-ry-gis-1",
    generated_at: "2026-08-06T00:00:00Z",
    source: {
      dataset: "SYNTHETIC E2E RENDERER FIXTURE — NOT PROVENANCE EVIDENCE",
      crs: "EPSG:32647",
      output_crs: "EPSG:4326",
      feature_count: 19,
      fingerprint_sha256: "ab".repeat(32),
      files: { "fixture.shp": { sha256: "cd".repeat(32), bytes: 1 } },
      audit: {
        branch_code: "5531021",
        global_id_unique: true,
        expected_full: 19,
        expected_focus: 19,
      },
    },
    datasets: {
      "map-ta-phut": {
        file: "fixture.geojson",
        feature_count: 19,
        bounds_wgs84: [101.18, 12.675, 101.21, 12.722],
        length_m: 1,
        sha256: "ef".repeat(32),
        bytes: 1,
      },
      full: {
        file: "fixture.geojson",
        feature_count: 19,
        bounds_wgs84: [101.18, 12.675, 101.21, 12.722],
        length_m: 1,
        sha256: "ef".repeat(32),
        bytes: 1,
      },
    },
    demo_binding: {
      scenario_asset_id: "P-2",
      pipe_id: 4926,
      rule: "synthetic renderer fixture only",
      midpoint_wgs84: [101.195, 12.685],
      placement: "SIMULATED",
      properties: { pipe_id: 4926, pipe_type: "HDPE" },
    },
    provenance: {
      geometry: "REAL",
      attributes: "REAL",
      binding: "SIMULATED",
      placement: "SIMULATED",
      distribution: "test route fixture only",
    },
    energy_reference: {
      value_kwh_per_m3: 0.54,
      unit: "kWh/m³",
      year: 2025,
      scope: "system-wide",
      operator: "East Water",
      source_url: "https://www.eastwater.com/",
      station_specific: false,
    },
  };
  const network = {
    type: "FeatureCollection",
    features: Array.from({ length: 19 }, (_, index) => ({
      type: "Feature",
      properties: { pipe_id: index === 0 ? 4926 : 5000 + index, pipe_type: "HDPE" },
      geometry: {
        type: "LineString",
        coordinates: [
          [101.181, 12.676 + index * 0.0023],
          [101.209, 12.677 + index * 0.0023],
        ],
      },
    })),
  };
  await page.route("**/api/twin/gis/manifest", (route) =>
    route.fulfill({ status: 200, contentType: "application/json", body: JSON.stringify(manifest) }),
  );
  await page.route("**/api/twin/gis/network**", (route) =>
    route.fulfill({ status: 200, contentType: "application/geo+json", body: JSON.stringify(network) }),
  );
}

test("GIS runtime touches only declared basemap providers and never the private source", async ({ page, baseURL }) => {
  // Provider requests are intercepted before navigation so CI does not drive public tile
  // infrastructure. The request event still proves production URL/host wiring.
  const allowedHosts = new Set(
    [...[baseURL ?? WEB_BASE, API_BASE].map((base) => new URL(base).host), ...GIS_BASEMAP_HOSTS],
  );
  const offenders: string[] = [];
  page.on("request", (request) => {
    const url = request.url();
    if (/onedrive|cloudstorage|shp[ %+]?pipe|pipe[ %+]?ry\.shp/i.test(url)) offenders.push(url);
    if (/^https?:\/\//.test(url) && !allowedHosts.has(new URL(url).host)) offenders.push(url);
  });
  const requestedBasemapHosts = await openGisTab(page);
  const view = page.getByTestId("gis-network-view");
  const notice = page.getByTestId("gis-availability");
  await expect(view.or(notice)).toBeVisible();
  if (await view.isVisible()) {
    // Wait for the map's first settled render: a style/glyph/tile URL regression fires
    // its request during load, so asserting before readiness would race it.
    await expect(view).toHaveAttribute("data-map-ready", "true", { timeout: 20_000 });
    await page.waitForTimeout(750);
    expect(requestedBasemapHosts.has("tile.openstreetmap.org")).toBe(true);
  }
  expect(offenders).toEqual([]);
});

test("dark landing — an explicit disabled notice, and the logical twin loses nothing", async ({ page }) => {
  // Proven on every stack: when the live API is GIS-enabled, stub the GIS endpoints to
  // the exact disabled contract (404) for this page only.
  if (manifestStatus !== 404) {
    await page.route("**/api/twin/gis/**", (route) =>
      route.fulfill({
        status: 404,
        contentType: "application/json",
        body: JSON.stringify({ detail: "PIPE_GIS_ENABLED is off (stubbed dark-landing proof)" }),
      }),
    );
  }
  await openGisTab(page);
  const notice = page.getByTestId("gis-availability");
  await expect(notice).toContainText("ยังไม่เปิดใช้งาน");
  await expect(page.getByTestId("gis-network-view")).toHaveCount(0);
  await page.getByRole("tab", { name: /แผนผังกระบวนการ/ }).click();
  await expect(page.getByTestId("twin-schematic")).toBeVisible();
});

test("renderer regression — a browser-queryable pipe is required for readiness", async ({ page }) => {
  // This synthetic route fixture proves only the MapLibre/WebGL renderer contract and
  // runs even while real-data permission is pending. It is NOT evidence that the real
  // Rayong bundle is approved or enabled; those proofs remain gated below.
  await stubRendererFixture(page);
  await openGisTab(page);
  const view = page.getByTestId("gis-network-view");
  await expect(view).toHaveAttribute("data-map-ready", "true", { timeout: 20_000 });
  await expect(view).toHaveAttribute("data-source-payload-rows", "19");
  await expect(view).toHaveAttribute("data-rendered-features", "19");
  await expect(view.locator("canvas")).toBeVisible();
  // Literal paint proof: queryRenderedFeatures can still return a transparent or
  // background-coloured line. Read the compositor's WebGL buffer and require a material
  // number of pixels to differ from the blank corner colour.
  await expect.poll(() => paintedCanvasPixels(page)).toBeGreaterThan(50);
  await expect(view).toHaveAttribute("data-basemap", "street");
  await expect(page.getByRole("radio", { name: "Street" })).toBeChecked();
  await expect(page.getByRole("link", { name: /OpenStreetMap contributors/ })).toBeVisible();
  const basemapControls = page.getByRole("radiogroup", { name: "Basemap" });
  await expect(basemapControls.getByRole("checkbox")).toHaveCount(0);
  await expect(basemapControls.getByRole("radio")).toHaveCount(4);
  await page.getByRole("radio", { name: "Satellite" }).click();
  await expect(view).toHaveAttribute("data-basemap", "satellite");
  await expect(page.getByRole("link", { name: /Source: Esri/ })).toBeVisible();
  await page.getByRole("radio", { name: "Offline" }).click();
  await expect(view).toHaveAttribute("data-basemap", "offline");
});

test.describe("real-bundle proofs (PIPE_GIS_ENABLED=1)", () => {
  test.beforeEach(() => {
    // Single line so the evidence-docs case counter never sees `test.skip(` open a line.
    if (manifestStatus === 404) test.skip(true, "PIPE_GIS_ENABLED off (dark landing) — run `PIPE_GIS_ENABLED=1 make demo-e2e` after `make gis-build`");
  });

  test("2.1 — the audited 19-feature Map Ta Phut focus renders in a Canvas map", async ({ page }) => {
    const manifest = await apiJson<GisManifestLite>("/api/twin/gis/manifest");
    expect(manifest.datasets["map-ta-phut"].feature_count).toBe(19);
    expect(manifest.provenance.geometry).toBe("REAL");
    await openGisTab(page);
    const view = page.getByTestId("gis-network-view");
    await expect(view).toBeVisible();
    // Canvas/WebGL rendering (criterion 2.1) — not SVG, not a raster <img> — and the
    // map must REACH readiness: source + layers installed and a first render settled
    // (`idle`). A blank canvas from a failed GL init cannot pass this.
    await expect(view).toHaveAttribute("data-map-ready", "true", { timeout: 20_000 });
    await expect(view.locator("canvas")).toBeVisible();
    expect(await view.locator("img").count()).toBe(0);
    // Source-loaded payload proof: the audited GeoJSON row count is published only after
    // MapLibre's source-loaded signal. It deliberately does not claim engine-level ingestion
    // or painting; the rendered-feature and framebuffer checks cover those separate layers.
    await expect(view).toHaveAttribute(
      "data-source-payload-rows",
      String(manifest.datasets["map-ta-phut"].feature_count),
      { timeout: 20_000 },
    );
    // Painting proof: MapLibre itself must return every distinct pipe from the visible
    // base layer. A loaded source plus visible canvas can still be blank; this query
    // fails that hollow success mode and post-load map errors revoke readiness.
    await expect(view).toHaveAttribute(
      "data-rendered-features",
      String(manifest.datasets["map-ta-phut"].feature_count),
      { timeout: 20_000 },
    );
    await expect.poll(() => paintedCanvasPixels(page)).toBeGreaterThan(50);
    await expect(view).toHaveAttribute(
      "data-bound-pipe",
      String(manifest.demo_binding.pipe_id),
    );
    await expect(page.getByTestId("gis-extent-legend")).toContainText("ปรับตามการซูม");
    await expect(view).toHaveAttribute("data-map-size", "expanded");
  });

  test("2.1b — focus loads first; the audited 9,273-pipe Rayong scope is lazy and cached", async ({ page }) => {
    const manifest = await apiJson<GisManifestLite>("/api/twin/gis/manifest");
    expect(manifest.datasets["map-ta-phut"].feature_count).toBe(19);
    expect(manifest.datasets.full.feature_count).toBe(9273);
    const networkRequests: string[] = [];
    page.on("request", (request) => {
      if (request.url().includes("/api/twin/gis/network")) networkRequests.push(request.url());
    });

    await openGisTab(page);
    const view = page.getByTestId("gis-network-view");
    await expect(view).toHaveAttribute("data-map-ready", "true", { timeout: 20_000 });
    expect(networkRequests).toHaveLength(1);
    expect(networkRequests[0]).toContain("scope=map-ta-phut");
    await expect(
      page.getByRole("button", { name: /Map Ta Phut focus · 19 pipes/ }),
    ).toHaveAttribute("aria-pressed", "true");
    await view.locator("canvas").evaluate((canvas) => {
      canvas.dataset.scopeIdentity = "same-webgl-context";
    });

    await page.getByRole("button", { name: /Rayong overview · 9,273 pipes/ }).click();
    await expect(view).toHaveAttribute("data-map-scope", "full", { timeout: 30_000 });
    await expect(view).toHaveAttribute("data-source-payload-rows", "9273", { timeout: 30_000 });
    await expect.poll(async () => Number(await view.getAttribute("data-rendered-features"))).toBeGreaterThan(0);
    await expect(page.getByTestId("gis-feature-status")).toContainText("9,273");
    await expect(view.locator("canvas")).toHaveAttribute(
      "data-scope-identity",
      "same-webgl-context",
    );
    expect(networkRequests).toHaveLength(2);
    expect(networkRequests[1]).toContain("scope=full");

    await page.getByRole("button", { name: /Map Ta Phut focus · 19 pipes/ }).click();
    await page.getByRole("button", { name: /Rayong overview · 9,273 pipes/ }).click();
    await expect(view).toHaveAttribute("data-map-scope", "full");
    expect(networkRequests).toHaveLength(2);
    await expect(page.getByText(/Shapefile proximity does not establish hydraulic connectivity/)).toBeVisible();
  });

  test("2.3 — GIS keeps the live SEC concise while the official reference remains API-owned", async ({ page }) => {
    const manifest = await apiJson<GisManifestLite>("/api/twin/gis/manifest");
    expect(manifest.energy_reference.value_kwh_per_m3).toBe(0.54);
    expect(manifest.energy_reference.scope).toBe("system-wide");
    await openGisTab(page);
    const live = page.getByTestId("sec-card");
    await expect(live).toBeVisible();
    await expect(live).toContainText("SIMULATED");
    await expect(page.getByTestId("energy-official-reference")).toHaveCount(0);
  });

  test("2.2/2.4 — an injected drop highlights the bound REAL pipe on the SAME page; recovery clears it", async ({ page }) => {
    await openGisTab(page);
    const view = page.getByTestId("gis-network-view");
    await expect(view).toBeVisible();
    await expect(view).toHaveAttribute("data-map-ready", "true", { timeout: 20_000 });
    const bound = await view.getAttribute("data-bound-pipe");
    expect(bound).not.toBeNull();
    const marker = page.getByTestId("gis-device-marker");
    try {
      // Mark the document: every later assertion must happen with NO reload/navigation.
      await page.evaluate(() => {
        (window as unknown as { __gisSameDocument: boolean }).__gisSameDocument = true;
      });
      await postScenario("pressure_drop");
      await expect(view).toHaveAttribute("data-highlighted-pipes", bound ?? "", {
        timeout: 40_000,
      });
      await expect(marker).toHaveAttribute("data-status", /warning|critical/);
      const alert = page.getByRole("alertdialog");
      await expect(alert).toBeVisible();
      await expect(alert.getByTestId("low-pressure-area")).toBeVisible();
      await expect(page.getByTestId("impact-customer")).toHaveCount(0);
      await postScenario("normal");
      await expect(view).toHaveAttribute("data-highlighted-pipes", "", { timeout: 60_000 });
      await expect(alert).toContainText("กลับคืนสู่สภาวะปกติ");
      await alert.getByRole("button", { name: "OK" }).click();
      const sameDocument = await page.evaluate(
        () => (window as unknown as { __gisSameDocument?: boolean }).__gisSameDocument,
      );
      expect(sameDocument).toBe(true);
    } finally {
      // Restore the suite's warm-state contract: later specs expect P-2 degraded
      // (scenario-transitions ends that way on purpose). Wait for the observable so a
      // fast suite cannot outrun the scoring pass.
      await postScenario("pressure_drop");
      await expect(marker).toHaveAttribute("data-status", /warning|critical/, {
        timeout: 60_000,
      });
    }
  });

  test("2.2b — the on-screen Simulation Director carries pressure-drop state into GIS", async ({ page }) => {
    try {
      await postScenario("normal");
      await page.goto("/operations");
      await expect(page.getByText("เชื่อมต่อแล้ว")).toBeVisible({ timeout: 15_000 });
      await page.getByRole("button", { name: "จำลองแรงดันตก" }).click();
      await expect(page.getByTestId("demo-run-id")).toHaveText(/demo-pressure_drop-/, {
        timeout: 10_000,
      });
      const alert = page.getByRole("alertdialog");
      await expect(alert).toBeVisible();
      await alert.getByRole("button", { name: "รับทราบ" }).click();
      await page.getByRole("tab", { name: /แผนที่ GIS มาบตาพุด/ }).click();
      const view = page.getByTestId("gis-network-view");
      await expect(view).toHaveAttribute("data-map-ready", "true", { timeout: 20_000 });
      const bound = await view.getAttribute("data-bound-pipe");
      expect(bound).not.toBeNull();
      await expect(view).toHaveAttribute("data-highlighted-pipes", bound ?? "!", {
        timeout: 40_000,
      });
      await expect(view).toHaveAttribute("data-impact-zone", "true", { timeout: 40_000 });
      await expect(view.locator("canvas")).toBeVisible();
    } finally {
      await postScenario("pressure_drop");
    }
  });

  test("2.5 — the marker selects the bound pipe directly on the expanded map", async ({ page }) => {
    await openGisTab(page);
    const view = page.getByTestId("gis-network-view");
    await expect(view).toBeVisible();
    await page.getByTestId("gis-device-marker").click();
    const bound = await page.getByTestId("gis-network-view").getAttribute("data-bound-pipe");
    await expect(view).toHaveAttribute("data-selected-pipe", bound ?? "!");
    await expect(page.getByTestId("gis-pipe-details")).toHaveCount(0);
  });

  test("2.5b (PR-J) — during a drop the marker selects the pipe WITHOUT opening customer detail", async ({ page }) => {
    // QCHECK round 3/4 HIGH: while its bound pipe is highlighted, the marker must stay a
    // details-only affordance — a click (and a keyboard Enter) must NOT open the drawer.
    await openGisTab(page);
    await expect(page.getByTestId("gis-network-view")).toBeVisible();
    const marker = page.getByTestId("gis-device-marker");
    try {
      await postScenario("pressure_drop"); // bound pipe becomes highlighted
      await expect(marker).toHaveAttribute("data-status", /warning|critical/, { timeout: 40_000 });
      const alert = page.getByRole("alertdialog");
      await expect(alert).toBeVisible();
      await alert.getByRole("button", { name: "รับทราบ" }).click();
      await marker.click();
      const view = page.getByTestId("gis-network-view");
      const bound = await view.getAttribute("data-bound-pipe");
      await expect(view).toHaveAttribute("data-selected-pipe", bound ?? "!");
      await expect(page.getByTestId("impact-drawer")).toHaveCount(0);
      await marker.press("Enter"); // keyboard path takes the same route
      await expect(page.getByTestId("impact-drawer")).toHaveCount(0);
    } finally {
      await postScenario("pressure_drop");
      await expect(marker).toHaveAttribute("data-status", /warning|critical/, { timeout: 60_000 });
    }
  });

  test("2.4 (PR-J) — the SIMULATED footprint is clickable inside the GIS view; provenance stays distinct", async ({ page }) => {
    // Needs MTP_CUSTOMER_IMPACT_ENABLED (the demo compose default). A GIS-enabled but
    // customer-dark stack degrades honestly rather than asserting against a dead footprint.
    const enriched = await apiJson<{ type_breakdown: unknown }>("/api/twin/impact/PIPE-P2-TANK");
    // Single line so the evidence-docs spec counter never sees `test.skip(` open a line.
    if (enriched.type_breakdown == null) test.skip(true, "MTP_CUSTOMER_IMPACT_ENABLED must be 1 for the PR-J footprint");
    await openGisTab(page);
    await expect(page.getByTestId("gis-network-view")).toBeVisible();
    const marker = page.getByTestId("gis-device-marker");
    try {
      await postScenario("pressure_drop");
      // The footprint affordance renders in the GIS view's impact column; click → the shared drawer.
      await expect(page.getByTestId("low-pressure-area")).toBeVisible({ timeout: 40_000 });
      await page.getByTestId("low-pressure-area").click();
      const drawer = page.getByTestId("impact-drawer");
      await expect(drawer.getByTestId("impact-count")).toContainText("200");
      await expect(drawer.getByText(/SIMULATED IMPACT/i)).toBeVisible();
      // The map keeps its geographic-extent explanation beside the SIMULATED impact detail.
      await expect(page.getByTestId("gis-extent-legend")).toContainText("Map Ta Phut");
      await drawer.getByTestId("customer-close").click();
      await postScenario("normal");
      await expect(page.getByTestId("low-pressure-area")).toHaveCount(0, { timeout: 60_000 });
      await expect(page.getByTestId("impact-drawer")).toHaveCount(0);
      const recovery = page.getByRole("alertdialog");
      await expect(recovery).toContainText("กลับคืนสู่สภาวะปกติ");
      await recovery.getByRole("button", { name: "OK" }).click();
    } finally {
      await postScenario("pressure_drop");
      await expect(marker).toHaveAttribute("data-status", /warning|critical/, { timeout: 60_000 });
    }
  });
});
