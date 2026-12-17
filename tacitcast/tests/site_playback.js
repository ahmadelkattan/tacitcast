/* Optional offline browser checks. Run with Node and Playwright installed. */
const assert = require("node:assert/strict");
const path = require("node:path");
const { pathToFileURL } = require("node:url");
const { chromium, webkit } = require("playwright");

const site = pathToFileURL(path.resolve(__dirname, "../site/index.html")).href;

async function playback(browser, motion) {
  const page = await browser.newPage({ viewport: { width: 390, height: 844 }, reducedMotion: motion });
  const errors = [];
  page.on("pageerror", (e) => errors.push(e.message));
  const epoch = new Date("2026-01-01T12:00:00Z");
  await page.clock.install({ time: epoch });
  await page.clock.pauseAt(new Date(epoch.getTime() + 10000));
  await page.goto(site);
  const click = (id) => page.evaluate((s) => document.querySelector(s).click(), id);
  const state = () => page.evaluate(() => ({
    beat: history.state?.beat,
    phase: document.querySelector("#demo").dataset.phase,
    button: document.querySelector("#play").getAttribute("aria-label"),
    shown: document.querySelectorAll("#scene [data-t].on").length,
    time: document.querySelector("#when").textContent,
    token: document.querySelector(".token").getAttribute("cx"),
  }));

  await page.clock.runFor(30000);
  assert.equal(await page.locator("#intro").isVisible(), true);
  assert.equal((await state()).shown, 0);
  // A virtual clock lets the actual timeouts and animation frames run in order.
  const repeats = await page.evaluate(() => {
    window.phases = [];
    new MutationObserver((changes) => {
      for (const change of changes) window.phases.push([change.oldValue, performance.now()]);
    }).observe(document.querySelector("#demo"), {
      attributes: true, attributeOldValue: true, attributeFilter: ["data-phase"],
    });
    return window.TACITCAST.examples.flatMap((ex) => ex.beats.map((b) => b.same));
  });
  await click("#start");
  await page.clock.runFor(30 * 60 * 1000);
  const phases = await page.evaluate(() => window.phases);
  const end = await state();
  assert.equal(end.beat, repeats.length - 1);
  assert.equal(end.button, "Replay");
  assert.equal(end.phase, "hold");
  assert.equal(phases.length, repeats.length * 3);
  const holds = [];
  for (let i = 0; i < repeats.length; i++) {
    const [begin, settled, read, next] = phases.slice(3 * i, 3 * i + 4);
    assert.deepEqual([begin[0], settled[0], read[0]], [i ? "hold" : null, "loop", "company"]);
    assert.ok(settled[1] - begin[1] >= (repeats[i] ? 120 : 320));
    assert.equal(read[1] === settled[1], repeats[i]);
    if (next) {
      const ms = next[1] - read[1];
      if (repeats[i]) assert.equal(ms, 1300);
      else assert.ok(ms >= 4000);
      holds.push(ms);
    }
  }
  assert.ok(new Set(holds).size > 2);
  console.log(motion, repeats.length, "steps,", repeats.filter(Boolean).length, "repeats, holds (ms)", holds.join(" "));

  // Jump from Replay to the step before the correction. Freeze the ring, the
  // first reply and the completed step, including the remaining reading time.
  await click("#play");
  await click('.ex[data-example="1"]');
  await click('[data-step="weigh"]');
  await click("#play");
  for (const phase of ["loop", "company", "hold"]) {
    for (let tick = 0; tick < 400; tick++) {
      const current = await state();
      if (current.beat === 13 && current.phase === phase) break;
      await page.clock.runFor(100);
    }
    if (phase === "company") await page.clock.runFor(3850); // 5,500 ms of drawn time at PACE 0.7
    await click("#play");
    const paused = await state();
    assert.equal(paused.beat, 13);
    assert.equal(paused.phase, phase);
    assert.equal(paused.button, "Play");
    if (phase === "company") {
      assert.match(paused.time, /11:15$/);
      assert.equal(await page.locator(".superseded").count(), 0);
    }
    if (phase === "hold") {
      assert.match(paused.time, /14:10$/);
      assert.equal(await page.locator(".superseded").count(), 1);
    }
    await page.clock.runFor(60000);
    assert.deepEqual(await state(), paused);
    await click("#play");
  }
  await page.clock.runFor(60000);
  assert.ok((await state()).beat > 13);
  await click("#prev");
  const jumped = await state();
  await page.clock.runFor(60000);
  assert.deepEqual(await state(), jumped);
  assert.deepEqual(errors, []);
  await page.close();
  return holds;
}

async function navigation(browser) {
  const page = await browser.newPage({ viewport: { width: 375, height: 596 }, isMobile: true, hasTouch: true });
  await page.goto(site);
  await page.tap("#manual");
  await page.focus("#play");
  await page.keyboard.press("ArrowRight");
  assert.equal(await page.evaluate(() => history.state.beat), 1);
  await page.keyboard.press("ArrowLeft");
  assert.equal(await page.evaluate(() => history.state.beat), 0);
  await page.tap('.ex[data-example="1"]');
  await page.tap('[data-step="ask"]');
  for (const back of [true, false]) {
    await page.tap("nav a");
    await page.waitForURL(/findings\.html\?run=13/);
    await page.setViewportSize({ width: 375, height: back ? 540 : 596 });
    if (back) await page.goBack();
    else await page.tap('a[href*="index.html?run="]');
    await page.waitForSelector(".superseded");
    assert.equal(await page.locator(".scene.scrollable").count(), 0);
    assert.equal(await page.locator("#play").getAttribute("aria-label"), "Play");
    assert.equal(await page.evaluate(() => history.state.beat), 13);
    assert.ok(await page.evaluate(() => document.querySelector(".controls").getBoundingClientRect().bottom <= innerHeight));
    await page.tap("#next");
    assert.equal(await page.evaluate(() => history.state.beat), 14);
    await page.tap("#prev");
  }
  await page.close();
}

(async () => {
  for (const engine of [chromium, webkit]) {
    const browser = await engine.launch();
    try {
      console.log(engine.name());
      const standard = await playback(browser, "no-preference");
      assert.deepEqual(await playback(browser, "reduce"), standard);
      await navigation(browser);
      console.log("Back and Findings links restored the paused correction.");
    } finally {
      await browser.close();
    }
  }
})().catch((e) => {
  console.error(e);
  process.exitCode = 1;
});
