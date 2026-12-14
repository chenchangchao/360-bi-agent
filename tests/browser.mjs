import assert from "node:assert/strict";
import { mkdir } from "node:fs/promises";
import { chromium } from "playwright";

const url = "http://127.0.0.1:3610";
for (const port of [3611, 3612]) {
  for (const route of ["health", "ready"]) {
    const response = await fetch(`http://127.0.0.1:${port}/${route}`);
    assert.equal(response.status, 200);
    assert.equal((await response.json()).ok, true);
  }
}
const browser = await chromium.launch({ channel: "chrome", headless: true });
try {
  await mkdir("output/playwright", { recursive: true });
  const page = await browser.newPage({ viewport: { width: 1440, height: 1030 } });
  page.setDefaultTimeout(10000);
  const errors = [];
  page.on("pageerror", (e) => errors.push(e.name));
  const click = (name) => page.getByRole("button", { name, exact: true }).click();
  const response = page.waitForResponse((r) => r.url() === url + "/api/overview");
  await page.goto(url);
  const result = await (await response).json();
  const count = result.series.reduce((n, r) => n + r.orders, 0);
  assert.equal(count, 10120);
  await page.locator(".plot canvas").waitFor();
  await page.locator(".coverageDial canvas").waitFor();
  assert.equal(await page.locator(".tile strong").first().innerText(), count.toLocaleString("en-US"));
  assert.match(await page.locator(".coverageDial strong").innerText(), /97\.33/);
  const canvas = page.locator(".plot canvas");
  const pixels = () => canvas.evaluate((el) => el.toDataURL());
  const original = await pixels();
  await page.screenshot({ path: "output/playwright/overview.png", fullPage: true });
  await click("金额");
  await page.getByRole("img", { name: "订单金额" }).waitFor();
  assert.ok((await pixels()) !== original, "Chart did not change");
  await click("补数后");
  assert.match(await page.locator(".coverageDial strong").innerText(), /100/);
  await click("库存补货");
  await page.locator("select").selectOption("2");
  await page.getByText("2026-10-19").waitFor();
  await click("工单成本");
  await page.getByText(/1,976/).waitFor();
  await click("运营总览");
  await click("Language");
  await click("Theme");
  await page.setViewportSize({ width: 390, height: 844 });
  await page.getByText("Platform orders").waitFor();
  assert.equal(await page.locator("html").getAttribute("data-theme"), "dark");
  await page.waitForFunction(
    () => document.querySelector(".plot canvas").getBoundingClientRect().width < innerWidth,
  );
  const width = await page.evaluate(() => document.documentElement.scrollWidth);
  await page.evaluate(() =>
    Promise.all(document.getAnimations().map((animation) => animation.finished)),
  );
  await page.screenshot({ path: "output/playwright/mobile.png", fullPage: true });
  assert.ok(width <= 390, "Mobile width: " + width);
  assert.equal((await page.request.get(url + "/api/runs")).status(), 401);
  await click("Admin");
  await page.getByLabel("Admin password").evaluate((input, secret) => {
    input.value = secret;
  }, process.env.BI_ADMIN_PASSWORD);
  await click("Sign in");
  await page.getByText("Import history").waitFor();
  assert.ok((await page.locator("dialog tbody tr").count()) > 0);
  await click("Sign out");
  await page.locator("dialog").waitFor({ state: "detached" });
  assert.equal((await page.request.get(url + "/api/runs")).status(), 401);
  assert.deepEqual(errors, []);
  console.log(
    "OK: live health, DB readiness, REST, overview, chart switch, plans, costs, dark/mobile, admin gate",
  );
} finally {
  await browser.close();
}
