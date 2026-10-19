// Renders every docs/diagrams/*.mmd to an .svg next to it (beautiful-mermaid, our colours).
//   npm run diagrams          write the SVGs
//   npm run diagrams:check    fail if an SVG is missing or out of date (CI)
import { readdirSync, readFileSync, writeFileSync, existsSync } from "node:fs";
import { join } from "node:path";
import { renderMermaidSVG, THEMES } from "beautiful-mermaid";

const dir = join(import.meta.dirname, "..", "..", "docs", "diagrams");
const check = process.argv.includes("--check");
const stale = [];

for (const file of readdirSync(dir).filter((f) => f.endsWith(".mmd")).sort()) {
  const svg = renderMermaidSVG(readFileSync(join(dir, file), "utf8"), THEMES["zinc-light"])
    .replace(/@import url\([^)]*\);\s*/g, ""); // no web font: the image must render offline
  const out = join(dir, file.replace(/\.mmd$/, ".svg"));
  if (check) {
    if (!existsSync(out) || readFileSync(out, "utf8") !== svg) stale.push(file);
  } else {
    writeFileSync(out, svg);
  }
}

if (stale.length) {
  console.error(`Out of date: ${stale.join(", ")}. Run: cd frontend && npm run diagrams`);
  process.exit(1);
}
