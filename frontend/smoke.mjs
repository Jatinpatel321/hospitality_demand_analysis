import { chromium } from "playwright";
import assert from "node:assert/strict";
const browser = await chromium.launch({ channel: "chrome", headless: true });
try {
  const p = await browser.newPage({ viewport: { width: 1440, height: 960 } });
  p.setDefaultTimeout(60000);
  const errors = [];
  p.on("pageerror", (e) => {
    errors.push(e.message);
    console.error(e.message);
  });
  p.on("response", (r) => {
    if (r.status() >= 400) console.error(r.url(), r.status());
  });
  await p.goto("http://localhost:5173/");
  await p.locator(".recharts-surface").first().waitFor();
  await p.waitForTimeout(1800);
  console.log((await p.locator("article").innerText()).slice(0, 420));
  await p.screenshot({ path: "../screenshots/overview.png" });
  assert.match(await p.locator(".metrics").first().innerText(), /3,854,111/);
  await p.getByText("Filters", { exact: true }).click();
  await p.getByLabel("Period").selectOption("Q1");
  await p.getByText("Reset filters").waitFor();
  await p.waitForFunction(
    () =>
      !document.body.innerText.includes("3,854,111") &&
      document.querySelector(".metrics"),
  );
  await p.getByText("Reset filters").click();
  await p.getByText("Filters", { exact: true }).click();
  await p
    .getByText(/3,854,111/)
    .first()
    .waitFor();
  for (const v of [
    "abc",
    "movement",
    "inventory",
    "demand",
    "retention",
    "quality",
    "sql",
    "reports",
    "about",
  ]) {
    await p.locator('a[href="/' + v + '"]').click();
    if (v === "quality") await p.getByText("Run Validation").click();
    await p
      .locator(
        v === "reports"
          ? ".file"
          : v === "about"
            ? "pre"
            : v === "sql"
              ? ".hljs"
              : "tbody td",
      )
      .first()
      .waitFor();
    if (["retention", "inventory", "sql"].includes(v)) {
      await p.waitForTimeout(1400);
      await p.screenshot({ path: "../screenshots/" + v + ".png" });
    }
    console.log(v, "rendered");
  }
  await p.getByLabel("Data source").selectOption("live");
  await p.locator('a[href="/sql"]').click();
  await p.getByLabel("Analysis").selectOption("4");
  await p.getByText("Run Query").click();
  await p.locator("tbody td").first().waitFor();
  for (const name of ["CSV", "Excel"]) {
    const [d] = await Promise.all([
      p.waitForEvent("download"),
      p.getByText(name, { exact: true }).first().click(),
    ]);
    assert.equal(await d.failure(), null);
  }
  await p.locator('a[href="/overview"]').click();
  await p
    .getByText(/3,854,111/)
    .first()
    .waitFor();
  await p.getByTitle("Switch theme").click();
  await p.waitForTimeout(1800);
  await p.screenshot({ path: "../screenshots/live-dark.png" });
  await p.setViewportSize({ width: 390, height: 844 });
  await p.waitForTimeout(600);
  await p.screenshot({ path: "../screenshots/mobile.png" });
  assert.ok(
    await p.evaluate(() => document.documentElement.scrollWidth <= innerWidth),
  );
  assert.deepEqual(errors, []);
  console.log("Live and offline workflows passed");
} finally {
  await browser.close();
}
