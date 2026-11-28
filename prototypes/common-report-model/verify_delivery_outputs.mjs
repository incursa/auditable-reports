#!/usr/bin/env node

import { readFile } from "node:fs/promises";
import { resolve } from "node:path";
import { pathToFileURL } from "node:url";
import puppeteer from "puppeteer-core";

function argument(name) {
  const index = process.argv.indexOf(name);
  if (index < 0 || !process.argv[index + 1]) throw new Error(`Missing ${name}`);
  return process.argv[index + 1];
}

const browserPath = resolve(argument("--browser"));
const responsivePath = resolve(argument("--responsive"));
const pagedPath = resolve(argument("--paged"));
const artifactPath = resolve(argument("--artifact"));
const artifact = JSON.parse(await readFile(artifactPath, "utf8"));
const expectedIds = Object.values(artifact.snapshot.datasets)
  .flat()
  .map((row) => row.project_id)
  .filter(Boolean);

const browser = await puppeteer.launch({ executablePath: browserPath, headless: true });
try {
  const page = await browser.newPage();
  await page.setRequestInterception(true);
  page.on("request", (request) => {
    if (/^https?:/i.test(request.url())) request.abort("blockedbyclient");
    else request.continue();
  });

  const responsive = {};
  for (const width of [390, 1280]) {
    await page.setViewport({ width, height: 900 });
    await page.goto(pathToFileURL(responsivePath).href, { waitUntil: "load" });
    responsive[width] = await page.evaluate(() => ({
      viewportWidth: window.innerWidth,
      documentClientWidth: document.documentElement.clientWidth,
      documentScrollWidth: document.documentElement.scrollWidth,
      tableCount: document.querySelectorAll("table").length,
      scrollableTableCount: [...document.querySelectorAll(".table-wrap")]
        .filter((node) => node.scrollWidth > node.clientWidth).length,
    }));
    responsive[width].withinViewport =
      responsive[width].documentScrollWidth <= responsive[width].documentClientWidth + 1;
    if (width !== 390 && !responsive[width].withinViewport) {
      throw new Error(`Responsive document overflows at ${width}px.`);
    }
  }

  await page.setViewport({ width: 1280, height: 900 });
  await page.goto(pathToFileURL(pagedPath).href, { waitUntil: "load" });
  const paged = await page.evaluate((projectIds) => {
    const text = document.body.innerText;
    return {
      pageCount: document.querySelectorAll(".pagedjs_page").length,
      runningTitleCount: document.querySelectorAll(".auditable-running-title").length,
      projectIdsPresent: projectIds.filter((id) => text.includes(id)).length,
      repeatedHeaderRows: [...document.querySelectorAll("thead tr")]
        .filter((row) => row.innerText.toUpperCase().includes("PROJECT") &&
          row.innerText.toUpperCase().includes("FORECAST")).length,
    };
  }, expectedIds);
  if (paged.pageCount < 2) throw new Error("Paginated proof did not produce multiple pages.");
  if (paged.projectIdsPresent !== expectedIds.length) {
    throw new Error(`Paginated proof contains ${paged.projectIdsPresent}/${expectedIds.length} project rows.`);
  }
  if (paged.repeatedHeaderRows < 8) {
    throw new Error(`Expected at least 8 repeated table headers, found ${paged.repeatedHeaderRows}.`);
  }

  console.log(JSON.stringify({
    state: "verified",
    responsive,
    paged,
    expectedProjectRows: expectedIds.length,
  }, null, 2));
} finally {
  await browser.close();
}
