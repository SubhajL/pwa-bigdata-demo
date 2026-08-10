import type { Page } from "@playwright/test";
import { inflateSync } from "node:zlib";

/** Count pixels materially different from the screenshot's blank top-left reference pixel. */
export async function paintedCanvasPixels(page: Page): Promise<number> {
  const png = await page.getByTestId("gis-network-view").locator("canvas").screenshot();
  return countPngPixelsDifferentFromCorner(png);
}

function countPngPixelsDifferentFromCorner(png: Buffer): number {
  let offset = 8;
  let width = 0;
  let height = 0;
  let bytesPerPixel = 0;
  const compressed: Buffer[] = [];
  while (offset < png.length) {
    const length = png.readUInt32BE(offset);
    const type = png.toString("ascii", offset + 4, offset + 8);
    const body = png.subarray(offset + 8, offset + 8 + length);
    if (type === "IHDR") {
      width = body.readUInt32BE(0);
      height = body.readUInt32BE(4);
      if (body[8] !== 8 || (body[9] !== 6 && body[9] !== 2)) return 0;
      bytesPerPixel = body[9] === 6 ? 4 : 3;
    } else if (type === "IDAT") compressed.push(body);
    offset += length + 12;
  }
  const encoded = inflateSync(Buffer.concat(compressed));
  const stride = width * bytesPerPixel;
  const pixels = Buffer.alloc(stride * height);
  let input = 0;
  for (let row = 0; row < height; row += 1) {
    const filter = encoded[input];
    input += 1;
    const rowStart = row * stride;
    for (let column = 0; column < stride; column += 1) {
      const raw = encoded[input + column];
      const left = column >= bytesPerPixel ? pixels[rowStart + column - bytesPerPixel] : 0;
      const above = row > 0 ? pixels[rowStart + column - stride] : 0;
      const upperLeft =
        row > 0 && column >= bytesPerPixel
          ? pixels[rowStart + column - stride - bytesPerPixel]
          : 0;
      const predictor =
        filter === 0 ? 0
        : filter === 1 ? left
        : filter === 2 ? above
        : filter === 3 ? Math.floor((left + above) / 2)
        : filter === 4 ? paeth(left, above, upperLeft)
        : Number.NaN;
      if (!Number.isFinite(predictor)) return 0;
      pixels[rowStart + column] = (raw + predictor) & 0xff;
    }
    input += stride;
  }
  const reference = pixels.subarray(0, bytesPerPixel);
  let different = 0;
  for (let pixel = 0; pixel < pixels.length; pixel += bytesPerPixel) {
    let distance = 0;
    for (let channel = 0; channel < bytesPerPixel; channel += 1) {
      distance += Math.abs(pixels[pixel + channel] - reference[channel]);
    }
    if (distance > 8) different += 1;
  }
  return different;
}

function paeth(left: number, above: number, upperLeft: number): number {
  const estimate = left + above - upperLeft;
  const leftDistance = Math.abs(estimate - left);
  const aboveDistance = Math.abs(estimate - above);
  const upperLeftDistance = Math.abs(estimate - upperLeft);
  if (leftDistance <= aboveDistance && leftDistance <= upperLeftDistance) return left;
  return aboveDistance <= upperLeftDistance ? above : upperLeft;
}
