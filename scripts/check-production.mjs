import fs from 'node:fs';
import path from 'node:path';
import { compareNarrationWithScript, validateStoryboard, validateTimelineSync } from './lib/storyboard.mjs';

const LEGACY_ARCHIVE = new Set([
  'anc-kopfhoerer',
  'einparkhilfe',
  'handy-tastatur',
  'mikrowelle',
  'nfc-bezahlen',
  'rauchmelder',
  'rauchmelder-5s-cycles',
  'sicherheitsgurt',
]);

/**
 * Validiert ein Blender-/Compositing-Produktionsverzeichnis unter `produktion/`.
 * Archivierte Alt-Ordner vor Paket-03 stehen in `LEGACY_ARCHIVE`; alle Clips ab Paket-03
 * sowie jeder neue Ordner mit `compose_config.json` oder `scene_*.py` werden über
 * `npm run check` streng geprüft.
 */
export function validateProductionDir(dir, repoRoot = process.cwd()) {
  const errors = [];
  const baseName = path.basename(dir);
  if (LEGACY_ARCHIVE.has(baseName)) return { skipped: true, errors };

  const cfgPath = path.join(dir, 'compose_config.json');
  const hasScenePy = fs.readdirSync(dir).some((f) => f.startsWith('scene_') && f.endsWith('.py'));
  if (!fs.existsSync(cfgPath) && !hasScenePy) return { skipped: true, errors };
  if (!fs.existsSync(cfgPath)) {
    errors.push('Pflichtdatei fehlt: compose_config.json');
    return { skipped: false, errors };
  }

  const required = ['cues.json', 'script-fliesstext.txt', 'caption.txt'];
  for (const name of required) {
    if (!fs.existsSync(path.join(dir, name))) {
      errors.push(`Pflichtdatei fehlt: ${name}`);
    }
  }

  const pyFiles = fs.readdirSync(dir).filter((f) => f.startsWith('scene_') && f.endsWith('.py'));
  if (pyFiles.length === 0) {
    errors.push('Keine scene_*.py vorhanden');
  }
  const pySrc = pyFiles.map((f) => fs.readFileSync(path.join(dir, f), 'utf8')).join('\n');

  const cfg = JSON.parse(fs.readFileSync(cfgPath, 'utf8'));
  const accent = cfg.accent_color;
  if (!accent) errors.push('accent_color fehlt in compose_config.json');

  if (!cfg.cover || typeof cfg.cover.end !== 'number' || cfg.cover.end > 2.8) {
    errors.push(`cover.end muss <= 2.8s sein (gefunden: ${cfg.cover?.end})`);
  }
  if (cfg.cover?.accent_color && cfg.cover.accent_color !== accent) {
    errors.push(`cover.accent_color (${cfg.cover.accent_color}) weicht von accent_color (${accent}) ab`);
  }
  if (!Array.isArray(cfg.headings) || cfg.headings.length > 0) {
    errors.push('Zwischen-Überschriften (headings) im Video sind verboten; headings muss [] sein');
  }

  for (const [idx, m] of (cfg.markers ?? []).entries()) {
    if (m.color && m.color !== accent) {
      errors.push(`Marker[${idx}] "${m.label}" hat Farbe "${m.color}" statt "${accent}"`);
    }
    const ay = Number(m.ay ?? 0.24);
    if (ay < 0.10 || ay > 0.75) {
      errors.push(`Marker[${idx}] "${m.label}" ay=${ay} verletzt Ruhezone [0.10..0.75]`);
    }
    if (m.track && pyFiles.length > 0) {
      const re = new RegExp(`tracker\\.add\\(\\s*["']${m.track}["']`);
      if (!re.test(pySrc)) {
        errors.push(`Marker[${idx}] "${m.label}" referenziert track "${m.track}", aber tracker.add("${m.track}", ...) fehlt in scene_*.py`);
      }
    }
  }

  for (const [idx, s] of (cfg.sfx ?? []).entries()) {
    const p = String(s.path ?? '');
    if (p.includes('/public/sfx/')) {
      const rel = p.slice(p.indexOf('public/sfx/'));
      if (!fs.existsSync(path.join(repoRoot, rel))) {
        errors.push(`SFX[${idx}] fehlt im Repo: ${rel}`);
      }
    }
  }

  if (pyFiles.length > 0 && /add_black_stage\s*\(/.test(pySrc) && !/worlds\./.test(pySrc)) {
    errors.push('Reine Dauer-Schwarz-Schablone ohne reale worlds.*-Umgebung ist nicht erlaubt');
  }

  // Phase 5: Optionale Storyboard-, Quellen- und Asset-/Lizenzprüfung
  const sbPath = path.join(dir, 'storyboard.json');
  if (fs.existsSync(sbPath)) {
    try {
      const sb = JSON.parse(fs.readFileSync(sbPath, 'utf8'));
      const sbRes = validateStoryboard(sb, { repoRoot });
      for (const e of sbRes.errors) errors.push(`Storyboard: ${e}`);
      const scriptPath = path.join(dir, 'script-fliesstext.txt');
      if (fs.existsSync(scriptPath)) {
        const cmp = compareNarrationWithScript(sb, fs.readFileSync(scriptPath, 'utf8'));
        if (!cmp.match) errors.push(`Storyboard-Textabgleich: ${cmp.message}`);
      }
      const cuesPath = path.join(dir, 'cues.json');
      const cuesObj = fs.existsSync(cuesPath) ? JSON.parse(fs.readFileSync(cuesPath, 'utf8')) : null;
      const syncRes = validateTimelineSync(sb, cfg, cuesObj);
      for (const e of syncRes.errors) errors.push(`Timeline-Sync: ${e}`);
      if (!fs.existsSync(path.join(dir, 'quellen.md'))) {
        errors.push('Pflichtdatei fehlt bei Storyboard-Produktion: quellen.md');
      }
    } catch (err) {
      errors.push(`storyboard.json ungültig: ${err.message}`);
    }
  }

  const assetsPath = path.join(dir, 'assets.json');
  if (fs.existsSync(assetsPath)) {
    try {
      const assets = JSON.parse(fs.readFileSync(assetsPath, 'utf8'));
      for (const [idx, item] of (Array.isArray(assets) ? assets : assets.assets ?? []).entries()) {
        if (!item?.license || !String(item.license).trim()) {
          errors.push(`assets.json[${idx}] fehlt Lizenzangabe (z. B. CC0 / eigenbau)`);
        }
      }
    } catch (err) {
      errors.push(`assets.json ungültig: ${err.message}`);
    }
  }

  return { skipped: false, errors };
}

if (import.meta.url === `file://${process.argv[1]}`) {
  const prodRoot = path.resolve('produktion');
  let checked = 0;
  for (const entry of fs.existsSync(prodRoot) ? fs.readdirSync(prodRoot) : []) {
    const full = path.join(prodRoot, entry);
    if (!fs.statSync(full).isDirectory()) continue;
    const res = validateProductionDir(full);
    if (res.skipped) continue;
    checked++;
    if (res.errors.length > 0) {
      console.error(`✗ ${entry}:`, res.errors.join('; '));
      process.exitCode = 1;
    }
  }
  if (!process.exitCode) {
    console.log(`✓ Produktion: ${checked} Wisonaut-Shorts geprüft.`);
  }
}
