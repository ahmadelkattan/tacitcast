// Render one SVG to a PNG of an exact size with Playwright's Chromium.
// node figures/rasterize.js in.svg out.png width height
// Used by plot_preview.py; set NODE_PATH to a folder that has the playwright package.
const fs = require("fs");
const { chromium } = require("playwright");

(async () => {
  const [source, target, width, height] = process.argv.slice(2);
  const svg = fs.readFileSync(source, "utf8");
  const browser = await chromium.launch();
  const page = await browser.newPage({
    viewport: { width: Number(width), height: Number(height) },
    deviceScaleFactor: 1,
  });
  await page.setContent(`<!doctype html><html><body style="margin:0">${svg}</body></html>`);
  await page.screenshot({ path: target, clip: { x: 0, y: 0, width: Number(width), height: Number(height) } });
  await browser.close();
})();
