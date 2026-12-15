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
  const origin = process.env.KYRA_URL || "http://localhost:5173";
  const design = process.env.KYRA_DESIGN;
  if (design) assert.ok(["flat", "cassette", "craft"].includes(design));
  const search = design ? "?design=" + design : "";
  await page.goto(origin + search);
  const capture = async (name) => {
    await page.evaluate(() => document.fonts.ready);
    const path = design
      ? "../docs/designs/" + design + "-" + name + ".png"
      : "../docs/" + name + ".png";
    await page.screenshot({ path, fullPage: true });
  };
  assert.match(await page.title(), /Kyra/);
  await page.getByText(/API online/).waitFor();
  await page
    .locator('select option[value]:not([value=""])')
    .first()
    .waitFor({ state: "attached" });
  await capture("workspace");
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
  if (process.env.KYRA_URL)
    assert.equal(res.url(), new URL("/api/verify", origin).href);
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
  await page.reload();
  await page.getByLabel("Filter model").selectOption(row.model);
  await page.getByLabel("Filter decision").selectOption(row.decision);
  await page.locator("tbody tr").first().getByText(row.decision).waitFor();
  await page.getByLabel("Filter decision").selectOption("");
  await page.getByLabel("Filter model").selectOption("");
  await page.getByText(/Page 1 of/).waitFor();
  const next = page.getByRole("button", { name: "Next" });
  if (await next.isEnabled()) {
    await next.click();
    await page.getByText(/Page 2 of/).waitFor();
  }
  const download = page.waitForEvent("download");
  await page.getByText("Export all to Excel").click();
  assert.equal(await (await download).failure(), null);
  await page.getByRole("link", { name: "Benchmark" }).click();
  await page.reload();
  await page.locator(".recharts-surface").first().waitFor();
  await page.locator(".recharts-bar-rectangle path").nth(3).waitFor();
  await page.locator(".recharts-scatter-symbol path").nth(1).waitFor();
  await capture("benchmark");
  await page.setViewportSize({ width: 375, height: 812 });
  for (const label of ["Benchmark", "History", "Verification"]) {
    await page.getByRole("link", { name: label, exact: true }).click();
    await page.waitForTimeout(500);
    assert.equal(new URL(page.url()).search, search);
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
