import { chromium } from "playwright";
import { execFileSync } from "node:child_process";
import assert from "node:assert/strict";
const tiles = JSON.parse(
  execFileSync(
    process.env.PYTHON || "python",
    [
      "-c",
      "from experiments.prepare_dataset import tiles;import json,base64,itertools;print(json.dumps([base64.b64encode(x).decode() for x in itertools.islice(tiles(),2)]))",
    ],
    { cwd: "..", encoding: "utf8", maxBuffer: 4_000_000 },
  ),
);
const browser = await chromium.launch({ channel: "chrome" });
try {
  const page = await browser.newPage({
    viewport: { width: 1440, height: 950 },
  });
  page.on("pageerror", (e) => console.error(e.message));
  await page.goto("http://localhost:5173");
  await page.getByText(/API online/).waitFor();
  await page
    .locator('select option[value="fp32"]')
    .waitFor({ state: "attached" });
  await page.screenshot({ path: "../docs/workspace.png", fullPage: true });
  for (const [i, label] of ["Reference photo", "Comparison photo"].entries()) {
    await page.getByLabel(label).setInputFiles({
      name: "synthetic.png",
      mimeType: "image/png",
      buffer: Buffer.from(tiles[i], "base64"),
    });
  }
  const response = page.waitForResponse((r) => r.url().endsWith("/verify"));
  await page.getByRole("button", { name: "Verify identity" }).click();
  const res = await response;
  assert.equal(res.status(), 200);
  const row = await res.json();
  await page.getByText(row.decision, { exact: true }).waitFor();
  await page
    .getByText(row.similarity_score.toFixed(4), { exact: true })
    .waitFor();
  console.log(row.model, row.decision, row.similarity_score);
  await page.getByRole("link", { name: "History" }).click();
  await page.locator("tbody tr").first().waitFor();
  assert.ok(
    (await page.locator("tbody tr").first().innerText()).includes(
      row.similarity_score.toFixed(4),
    ),
  );
  await page.getByLabel("Filter model").selectOption("int8");
  await page.getByLabel("Filter decision").selectOption("REJECTED");
  await page.locator("tbody tr").first().getByText("REJECTED").waitFor();
  await page.getByRole("button", { name: "Next" }).click();
  await page.getByText(/Page 2 of/).waitFor();
  const download = page.waitForEvent("download");
  await page.getByText("Export all to Excel").click();
  assert.equal(await (await download).failure(), null);
  await page.getByRole("link", { name: "Benchmark" }).click();
  await page.locator(".recharts-surface").first().waitFor();
  await page.locator(".recharts-bar-rectangle path").nth(3).waitFor();
  await page.locator(".recharts-scatter-symbol path").nth(1).waitFor();
  await page.screenshot({ path: "../docs/benchmark.png", fullPage: true });
  await page.setViewportSize({ width: 375, height: 812 });
  for (const label of ["Benchmark", "History", "Verification"]) {
    await page.getByRole("link", { name: label, exact: true }).click();
    await page.waitForTimeout(500);
    assert.ok(
      await page.evaluate(
        () => document.documentElement.scrollWidth <= innerWidth,
      ),
      label,
    );
  }
  console.log("Browser smoke passed");
} finally {
  await browser.close();
}
