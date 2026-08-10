import type { Page } from "@playwright/test";

export const GIS_BASEMAP_HOSTS = new Set([
  "tile.openstreetmap.org",
  "server.arcgisonline.com",
  "a.tile.opentopomap.org",
]);

const TILE_PNG = Buffer.from(
  "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mNk+A8AAQUBAScY42YAAAAASUVORK5CYII=",
  "base64",
);

/** Keep headless acceptance off provider infrastructure while proving production URL wiring. */
export async function stubBasemapTiles(page: Page): Promise<Set<string>> {
  const requestedHosts = new Set<string>();
  await page.route(
    /https:\/\/(tile\.openstreetmap\.org|server\.arcgisonline\.com|a\.tile\.opentopomap\.org)\/.*/,
    async (route) => {
      requestedHosts.add(new URL(route.request().url()).host);
      await route.fulfill({ status: 200, contentType: "image/png", body: TILE_PNG });
    },
  );
  return requestedHosts;
}
