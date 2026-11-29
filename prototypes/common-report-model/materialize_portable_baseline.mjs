#!/usr/bin/env node

// Proof-only adapter: rebinds a canonical artifact to the portable reader
// runtime already committed in an Auditable Reports baseline HTML fixture.
// It does not implement report layout or rendering.

import { gzipSync } from "node:zlib";
import { readFile, rm, writeFile } from "node:fs/promises";
import { resolve } from "node:path";
import { pathToFileURL } from "node:url";
import puppeteer from "puppeteer-core";

function argument(name) {
  const index = process.argv.indexOf(name);
  if (index < 0 || !process.argv[index + 1]) throw new Error(`Missing ${name}`);
  return process.argv[index + 1];
}

const baselinePath = resolve(argument("--baseline"));
const artifactPath = resolve(argument("--artifact"));
const outputPath = resolve(argument("--output"));
const browserPath = resolve(argument("--browser"));
const expandTables = process.argv.includes("--expand-tables");
const artifactText = await readFile(artifactPath, "utf8");
const artifact = JSON.parse(artifactText);
const payload = gzipSync(Buffer.from(artifactText, "utf8"), { level: 9, mtime: 0 }).toString("base64");
let html = await readFile(baselinePath, "utf8");

html = html.replace(
  /(<template id="data-analytics-portable-artifact-payload-source"[^>]*>\s*)[\s\S]*?(\s*<\/template>)/,
  `$1${payload}$2`
);
html = html.replace(/<title>[\s\S]*?<\/title>/, `<title>${escapeHtml(artifact.manifest.title)}</title>`);
const temporaryPath = `${outputPath}.runtime-input.html`;
await writeFile(temporaryPath, html, "utf8");

const browser = await puppeteer.launch({ executablePath: browserPath, headless: true });
try {
  const page = await browser.newPage();
  await page.setViewport({ width: 1280, height: 900 });
  await page.setRequestInterception(true);
  page.on("request", (request) => {
    if (/^https?:/i.test(request.url())) request.abort("blockedbyclient");
    else request.continue();
  });
  await page.goto(pathToFileURL(temporaryPath).href, { waitUntil: "load" });
  await page.waitForFunction(
    () => document.documentElement.dataset.dataAnalyticsPortableReader === "ready",
    { timeout: 60_000 }
  );
  await page.evaluate(({ title, charts, tables, sources, datasets, expandTables }) => {
    const formatValue = (value, format) => {
      if (value === null || value === undefined) return "";
      const numeric = Number(value);
      if (format === "percent" && Number.isFinite(numeric)) {
        return `${Math.round(numeric * 100)}%`;
      }
      if (format === "currency" && Number.isFinite(numeric)) {
        const absolute = Math.abs(numeric);
        const divisor = absolute >= 1_000_000 ? 1_000_000 : absolute >= 1_000 ? 1_000 : 1;
        const suffix = divisor === 1_000_000 ? "M" : divisor === 1_000 ? "K" : "";
        const scaled = numeric / divisor;
        return `$${scaled.toLocaleString("en-US", { maximumFractionDigits: 2 })}${suffix}`;
      }
      return String(value);
    };
    const fallback = document.getElementById("data-analytics-portable-fallback");
    const reader = document.getElementById("data-analytics-portable-reader");
    if (!fallback || !reader) throw new Error("Portable baseline containers were not found.");
    const rendered = reader.querySelector("main") ?? reader.firstElementChild;
    if (!(rendered instanceof HTMLElement)) throw new Error("Portable reader did not materialize a report root.");
    // The existing print adapter intentionally recognizes the committed
    // fallback contract with the id as the first main attribute.
    const replacement = document.createElement("main");
    replacement.id = "data-analytics-portable-fallback";
    for (const { name, value } of rendered.attributes) {
      if (name !== "id") replacement.setAttribute(name, value);
    }
    replacement.innerHTML = rendered.innerHTML;
    replacement.classList.add("portable-fallback");
    replacement.classList.remove("portable-enhanced-hidden");
    replacement.setAttribute("data-portable-fallback", "true");
    const titleHeader = replacement.querySelector("h1")?.closest("header, .analytics-top-bar");
    if (titleHeader) titleHeader.classList.add("portable-page-header");
    for (const chart of charts) {
      const target = replacement.querySelector(`[data-artifact-id="${CSS.escape(chart.id)}"]`);
      if (target) target.setAttribute("data-chart-id", chart.id);
    }
    for (const tableDefinition of tables) {
      const target = replacement.querySelector(
        `[data-artifact-id="${CSS.escape(tableDefinition.id)}"] table`,
      );
      if (!target) continue;
      target.removeAttribute("style");
      target.querySelector("colgroup")?.remove();
      [...target.querySelectorAll("thead th")].forEach((cell, index) => {
        cell.removeAttribute("style");
        cell.textContent = tableDefinition.columns?.[index]?.label ?? "";
      });
      if (expandTables) {
        const rows = datasets[tableDefinition.dataset] ?? [];
        if (target.querySelector("tbody") && rows.length) {
          const rowChunks = [];
          for (let index = 0; index < rows.length; index += 6) {
            rowChunks.push(rows.slice(index, index + 6));
          }
          const tableFragments = [target];
          for (let index = 1; index < rowChunks.length; index += 1) {
            const fragment = target.cloneNode(true);
            target.parentNode.insertBefore(fragment, tableFragments[index - 1].nextSibling);
            tableFragments.push(fragment);
          }
          const fragmentWrappers = [];
          tableFragments.forEach((fragment, fragmentIndex) => {
            const wrapper = document.createElement("div");
            wrapper.className = "proof-table-fragment";
            wrapper.style.breakInside = "avoid-page";
            wrapper.style.pageBreakInside = "avoid";
            wrapper.setAttribute("data-proof-table-fragment", String(fragmentIndex + 1));
            fragment.before(wrapper);
            wrapper.append(fragment);
            fragmentWrappers.push(wrapper);
            const body = fragment.querySelector("tbody");
            body.replaceChildren();
            for (const row of rowChunks[fragmentIndex]) {
            const tableRow = document.createElement("tr");
            for (const column of tableDefinition.columns ?? []) {
              const cell = document.createElement("td");
              const value = row[column.field];
              cell.textContent = formatValue(value, column.format);
              if (column.format === "currency" || column.format === "percent") {
                cell.className = "table-cell-number";
              }
              tableRow.append(cell);
            }
            body.append(tableRow);
          }
          });
          const block = target.closest("[data-artifact-block-id]");
          if (block) {
            const panelHeader = block.querySelector(".panel-header")?.cloneNode(true);
            fragmentWrappers.forEach((wrapper, fragmentIndex) => {
              const fragmentBlock = document.createElement("div");
              fragmentBlock.className = "portable-block proof-table-block";
              fragmentBlock.style.breakInside = "avoid-page";
              fragmentBlock.style.pageBreakInside = "avoid";
              fragmentBlock.setAttribute("data-artifact-block-id", tableDefinition.id);
              if (fragmentIndex === 0 && panelHeader) {
                fragmentBlock.append(panelHeader.cloneNode(true));
              }
              fragmentBlock.append(wrapper);
              block.before(fragmentBlock);
            });
            block.remove();
          }
        }
        const panel = target.closest("[data-artifact-id]");
        panel?.querySelectorAll('[class*="pagination"], [aria-label*="pagination" i]').forEach(
          (node) => node.remove(),
        );
      }
    }
    if (sources.length && !replacement.querySelector(".portable-sources")) {
      const section = document.createElement("section");
      section.className = "portable-sources";
      section.setAttribute("aria-labelledby", "portable-sources-heading");
      const heading = document.createElement("h2");
      heading.id = "portable-sources-heading";
      heading.textContent = "Sources";
      section.append(heading);
      const list = document.createElement("ol");
      for (const source of sources) {
        const item = document.createElement("li");
        const label = document.createElement("strong");
        label.textContent = source.label ?? source.id;
        const meta = document.createElement("span");
        meta.className = "portable-source-meta";
        meta.textContent = [source.path, source.cutoff].filter(Boolean).join(" - ");
        item.append(label, meta);
        if (source.description) {
          const description = document.createElement("p");
          description.textContent = source.description;
          item.append(description);
        }
        list.append(item);
      }
      section.append(list);
      replacement.append(section);
    }
    fallback.replaceWith(replacement);
    reader.remove();
    document.querySelectorAll("script,template").forEach((node) => node.remove());
    const fallbackStyle = document.querySelector(
      'style[data-data-analytics-portable-fallback="true"]',
    );
    if (fallbackStyle) {
      fallbackStyle.textContent += `
@media print {
  .table-scroll-shell,.table-wrap,.table-scroll-content{overflow:visible!important;max-width:100%!important;width:100%!important}
  .data-table{min-width:0!important;width:100%!important;table-layout:fixed!important;font-size:7.2pt!important}
  .proof-table-fragment{break-inside:avoid-page!important}
  .data-table thead{display:table-header-group!important}
  .data-table tr{break-inside:avoid-page}
  .data-table th,.data-table td{padding:2.5pt 3pt!important;overflow-wrap:anywhere!important}
}`;
    }
    document.title = title;
    document.documentElement.dataset.dataAnalyticsPortableReader = "materialized-baseline";
  }, {
    title: artifact.manifest.title,
    charts: artifact.manifest.charts ?? [],
    tables: artifact.manifest.tables ?? [],
    sources: Array.isArray(artifact.sources) ? artifact.sources : [artifact.sources].filter(Boolean),
    datasets: artifact.snapshot?.datasets ?? {},
    expandTables,
  });
  const output = await page.content();
  await writeFile(outputPath, output, "utf8");
} finally {
  await browser.close();
  await rm(temporaryPath, { force: true });
}

console.log(JSON.stringify({
  state: "materialized-baseline",
  sourceRevisionBoundary: "committed project-health portable runtime",
  output: outputPath
}));

function escapeHtml(value) {
  return String(value)
    .replaceAll("&", "&amp;")
    .replaceAll("<", "&lt;")
    .replaceAll(">", "&gt;")
    .replaceAll('"', "&quot;");
}

