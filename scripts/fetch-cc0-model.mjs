#!/usr/bin/env node
/**
 * Wisonaut CC0 3D Asset Fetcher (0 Credits — Poly Haven Live API)
 *
 * Warum? Alle 36 analysierten Top-3D-Explainer-Tutorials (Fern, Neo, Zack D.,
 * Max Opacity, CG Geek, MK Graphics) modellieren komplexe Requisiten, Technik-
 * Geräte, Fahrzeuge und Figuren NIE aus primitiven Boxen/Zylindern in Python,
 * sondern importieren echte CC0/Sketchfab/CAD/Mixamo-Assets in Blender und
 * nutzen Code/Blender für Kamera, Licht, Cutaways & Geometry-Nodes-MoGraph.
 *
 * Nutzung:
 *   node scripts/fetch-cc0-model.mjs --search camera
 *   node scripts/fetch-cc0-model.mjs --download vintage_video_camera --res 2k
 */

import fs from "node:fs";
import path from "node:path";

const API_BASE = "https://api.polyhaven.com";
const USER_AGENT = "Wisonaut-Technik-Studio/2.0 (CC0 Asset Fetcher)";
const DEFAULT_OUT_ROOT = "/Volumes/T7/Technik-Ausgaben/cc0-models";

function parseArgs(argv) {
  const args = { search: null, download: null, res: "2k", limit: 20, out: DEFAULT_OUT_ROOT };
  for (let i = 2; i < argv.length; i++) {
    const token = argv[i];
    if (token === "--search" && argv[i + 1]) args.search = argv[++i];
    else if (token === "--download" && argv[i + 1]) args.download = argv[++i];
    else if (token === "--res" && argv[i + 1]) args.res = argv[++i];
    else if (token === "--limit" && argv[i + 1]) args.limit = Number(argv[++i]) || 20;
    else if (token === "--out" && argv[i + 1]) args.out = argv[++i];
  }
  return args;
}

async function fetchJson(url) {
  const res = await fetch(url, { headers: { "User-Agent": USER_AGENT } });
  if (!res.ok) throw new Error(`HTTP ${res.status} für ${url}`);
  return res.json();
}

async function downloadFile(url, targetPath) {
  fs.mkdirSync(path.dirname(targetPath), { recursive: true });
  if (fs.existsSync(targetPath) && fs.statSync(targetPath).size > 0) {
    return { skipped: true, bytes: fs.statSync(targetPath).size };
  }
  const res = await fetch(url, { headers: { "User-Agent": USER_AGENT } });
  if (!res.ok) throw new Error(`Download fehlgeschlagen (${res.status}): ${url}`);
  const buf = Buffer.from(await res.arrayBuffer());
  fs.writeFileSync(targetPath, buf);
  return { skipped: false, bytes: buf.length };
}

async function searchModels(query, limit) {
  const assets = await fetchJson(`${API_BASE}/assets?t=models`);
  const q = (query || "").toLowerCase().trim();
  const matches = Object.entries(assets)
    .map(([id, meta]) => ({
      id,
      name: meta.name || id,
      categories: meta.categories || [],
      tags: meta.tags || [],
      download_count: meta.download_count || 0,
    }))
    .filter((item) => {
      if (!q) return true;
      const hay = `${item.id} ${item.name} ${item.categories.join(" ")} ${item.tags.join(" ")}`.toLowerCase();
      return q.split(/\s+/).every((word) => hay.includes(word));
    })
    .sort((a, b) => b.download_count - a.download_count)
    .slice(0, limit);

  console.log(`Gefundene Poly Haven CC0-Modelle (${matches.length}):`);
  for (const m of matches) {
    console.log(`  - ${m.id.padEnd(32)} | ${m.name} [${m.categories.join(", ")}] (${m.download_count} DL)`);
  }
  return matches;
}

async function downloadModel(id, res, outRoot) {
  const files = await fetchJson(`${API_BASE}/files/${encodeURIComponent(id)}`);
  const gltfBlock = files.gltf;
  if (!gltfBlock) {
    throw new Error(`Asset "${id}" bietet kein GLTF-Format an (verfügbar: ${Object.keys(files).join(", ")}).`);
  }
  const chosenRes = gltfBlock[res] ? res : Object.keys(gltfBlock)[0];
  const entry = gltfBlock[chosenRes]?.gltf;
  if (!entry || !entry.url) {
    throw new Error(`Kein GLTF-Eintrag für "${id}" in Auflösung ${chosenRes}.`);
  }

  const destDir = path.join(outRoot, id);
  fs.mkdirSync(destDir, { recursive: true });

  const mainFilename = path.basename(new URL(entry.url).pathname);
  const mainPath = path.join(destDir, mainFilename);
  console.log(`Lade CC0-Modell "${id}" (${chosenRes}) → ${destDir}`);
  const mainStat = await downloadFile(entry.url, mainPath);
  let totalBytes = mainStat.bytes;
  let fileCount = 1;

  const includes = entry.include || {};
  for (const [relPath, incMeta] of Object.entries(includes)) {
    if (!incMeta || !incMeta.url) continue;
    const incPath = path.join(destDir, relPath);
    const stat = await downloadFile(incMeta.url, incPath);
    totalBytes += stat.bytes;
    fileCount += 1;
  }

  const manifestPath = path.join(destDir, "cc0-manifest.json");
  fs.writeFileSync(
    manifestPath,
    JSON.stringify(
      {
        source: "Poly Haven",
        license: "CC0 1.0 Public Domain",
        id,
        resolution: chosenRes,
        gltfPath: mainPath,
        files: fileCount,
        totalBytes,
        downloadedAt: new Date().toISOString(),
      },
      null,
      2,
    ),
  );

  console.log(
    `✓ Fertig: ${mainPath} (${fileCount} Dateien, ${(totalBytes / (1024 * 1024)).toFixed(2)} MB, Lizenz: CC0)`,
  );
  return mainPath;
}

async function main() {
  const args = parseArgs(process.argv);
  if (args.download) {
    await downloadModel(args.download, args.res, args.out);
    return;
  }
  await searchModels(args.search || "", args.limit);
}

main().catch((err) => {
  console.error(`Fehler: ${err.message}`);
  process.exit(1);
});
