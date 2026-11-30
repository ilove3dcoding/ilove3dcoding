// Builds assets/icons/*.svg and the "Tech stack" table in README.md from stack.json.
//
// Icon sources (see stack.json):
//   skill:<Name>  -> skill-icons repo (MIT, https://github.com/tandpfun/skill-icons)
//   si:<export>   -> simple-icons glyph on a skill-icons-style tile
//   text:<LABEL>  -> outlined text on the same tile (no official logo exists)
//
// Usage:
//   git clone --depth 1 https://github.com/tandpfun/skill-icons /tmp/skill-icons
//   npm i --no-save simple-icons opentype.js
//   node scripts/build-stack.mjs /tmp/skill-icons
import fs from "node:fs";
import path from "node:path";
import { createRequire } from "node:module";
import { fileURLToPath } from "node:url";

const require = createRequire(process.env.NODE_DEPS || import.meta.url);
const simpleIcons = require("simple-icons");
const opentype = require("opentype.js");

const ROOT = path.join(path.dirname(fileURLToPath(import.meta.url)), "..");
const SKILL_ICONS = process.argv[2] || "/tmp/skill-icons";
const ICONS_DIR = path.join(ROOT, "assets/icons");
const README = path.join(ROOT, "README.md");
const STACK = JSON.parse(fs.readFileSync(path.join(ROOT, "scripts/stack.json"), "utf8"));
const TEXT_FONT = process.env.TEXT_FONT || "/usr/share/fonts/truetype/google-fonts/Poppins-Bold.ttf";

const TILE_BG = "#242938"; // skill-icons dark tile
const TEXT_COLOR = "#ff3cb4"; // accent from the profile palette
const ICON_SIZE = 40;

// ---- icon renderers ------------------------------------------------------
const tile = (inner) =>
  `<svg width="256" height="256" viewBox="0 0 256 256" fill="none" xmlns="http://www.w3.org/2000/svg">` +
  `<rect width="256" height="256" rx="60" fill="${TILE_BG}"/>${inner}</svg>`;

/** Brand colour, lifted when it would be invisible on the dark tile. */
function readableColor(hex) {
  const [r, g, b] = [0, 2, 4].map((i) => parseInt(hex.slice(i, i + 2), 16));
  const luminance = (0.2126 * r + 0.7152 * g + 0.0722 * b) / 255;
  return luminance < 0.3 ? "#ffffff" : `#${hex}`;
}

function fromSkillIcons(name) {
  const dark = path.join(SKILL_ICONS, "icons", `${name}-Dark.svg`);
  const plain = path.join(SKILL_ICONS, "icons", `${name}.svg`);
  return fs.readFileSync(fs.existsSync(dark) ? dark : plain, "utf8");
}

function fromSimpleIcons(exportName) {
  const icon = simpleIcons[exportName];
  if (!icon) throw new Error(`simple-icons has no ${exportName}`);
  // 24x24 glyph -> 136px centred on the 256 tile
  return tile(`<g transform="translate(60 60) scale(5.6667)">` +
    `<path fill="${readableColor(icon.hex)}" d="${icon.path}"/></g>`);
}

const font = opentype.parse(fs.readFileSync(TEXT_FONT).buffer);
function fromText(label) {
  const size = { 3: 104, 4: 82 }[label.length] ?? 66;
  const glyphs = font.getPath(label, 0, 0, size);
  const box = glyphs.getBoundingBox();
  const dx = 128 - (box.x1 + box.x2) / 2;
  const dy = 128 - (box.y1 + box.y2) / 2;
  return tile(`<path fill="${TEXT_COLOR}" d="${font.getPath(label, dx, dy, size).toPathData(1)}"/>`);
}

const RENDERERS = { skill: fromSkillIcons, si: fromSimpleIcons, text: fromText };

// ---- build ---------------------------------------------------------------
fs.mkdirSync(ICONS_DIR, { recursive: true });
const escapeAttr = (s) => s.replace(/&/g, "&amp;").replace(/"/g, "&quot;");

const rows = STACK.map(({ group, items }) => {
  const icons = items.map(([id, title, source]) => {
    const [kind, arg] = source.split(":");
    fs.writeFileSync(path.join(ICONS_DIR, `${id}.svg`), RENDERERS[kind](arg));
    const t = escapeAttr(title);
    return `<img src="./assets/icons/${id}.svg" width="${ICON_SIZE}" height="${ICON_SIZE}" alt="${t}" title="${t}"/>`;
  });
  return `<tr><td><b>${group}</b></td><td>${icons.join(" ")}</td></tr>`;
});

const table = `<table>\n${rows.join("\n")}\n</table>\n\n<sub>Hover an icon to see its name.</sub>`;
const START = "<!-- STACK:START -->";
const END = "<!-- STACK:END -->";
const readme = fs.readFileSync(README, "utf8");
if (!readme.includes(START)) throw new Error(`README.md has no ${START} marker`);
fs.writeFileSync(README, readme.replace(new RegExp(`${START}[\\s\\S]*?${END}`), `${START}\n${table}\n${END}`));
console.log(`icons: ${STACK.flatMap((g) => g.items).length}, README stack table updated`);
