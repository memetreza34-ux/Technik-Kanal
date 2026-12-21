import fs from 'node:fs';
import path from 'node:path';

export const REQUIRED_SCENE_FIELDS = [
  'scene_id',
  'duration',
  'narration',
  'learning_objective',
  'visual_subject',
  'mechanism_or_process',
  'camera_plan',
  'animation_events',
  'labels',
  'sound_events',
  'transition',
  'quality_checks',
];

export const VALID_FORMATS = new Set(['short-9x16', 'youtube-16x9']);

function normalizeText(text) {
  return String(text ?? '')
    .toLowerCase()
    .replace(/[^\p{L}\p{N}]+/gu, ' ')
    .trim();
}

/**
 * Validiert ein Wisonaut-Storyboard-Objekt (kompatibel zu 9:16-Shorts und 16:9-Langvideos).
 */
export function validateStoryboard(sb, { repoRoot = process.cwd() } = {}) {
  const errors = [];
  const warnings = [];

  if (!sb || typeof sb !== 'object') {
    return { valid: false, errors: ['Storyboard ist kein gültiges JSON-Objekt'], warnings };
  }
  if (!sb.title || typeof sb.title !== 'string') {
    errors.push('Storyboard: Feld "title" fehlt oder ist leer');
  }
  if (!VALID_FORMATS.has(sb.format)) {
    errors.push(`Storyboard: "format" muss "short-9x16" oder "youtube-16x9" sein (gefunden: ${sb.format})`);
  }
  if (!Array.isArray(sb.scenes) || sb.scenes.length === 0) {
    errors.push('Storyboard: "scenes" muss ein nicht-leeres Array sein');
    return { valid: false, errors, warnings };
  }

  const seenIds = new Set();
  let totalDuration = 0;

  for (const [idx, sc] of sb.scenes.entries()) {
    const tag = `Szene[${idx}]${sc?.scene_id ? ` (${sc.scene_id})` : ''}`;
    for (const field of REQUIRED_SCENE_FIELDS) {
      if (!(field in sc) || sc[field] === null || sc[field] === undefined) {
        errors.push(`${tag}: Pflichtfeld "${field}" fehlt`);
      }
    }

    if (typeof sc.scene_id === 'string' && sc.scene_id.trim()) {
      if (seenIds.has(sc.scene_id)) {
        errors.push(`${tag}: doppelte scene_id "${sc.scene_id}"`);
      }
      seenIds.add(sc.scene_id);
    } else {
      errors.push(`${tag}: scene_id muss ein nicht-leerer String sein`);
    }

    const dur = Number(sc.duration);
    if (!Number.isFinite(dur) || dur <= 0) {
      errors.push(`${tag}: duration muss > 0 sein (gefunden: ${sc.duration})`);
    } else {
      totalDuration += dur;
    }

    for (const strField of ['narration', 'learning_objective', 'visual_subject', 'mechanism_or_process', 'transition']) {
      if (typeof sc[strField] !== 'string' || !sc[strField].trim()) {
        errors.push(`${tag}: "${strField}" darf nicht leer sein`);
      }
    }

    if (!sc.camera_plan || (typeof sc.camera_plan !== 'string' && typeof sc.camera_plan !== 'object')) {
      errors.push(`${tag}: "camera_plan" muss String oder Objekt sein`);
    }

    if (!Array.isArray(sc.animation_events) || sc.animation_events.length === 0) {
      errors.push(`${tag}: "animation_events" muss mindestens 1 fachliches Ereignis enthalten`);
    } else {
      for (const [eIdx, ev] of sc.animation_events.entries()) {
        if (!ev || typeof ev !== 'object' || !ev.action) {
          errors.push(`${tag}: animation_events[${eIdx}] benötigt mindestens "action"`);
        }
      }
    }

    if (!Array.isArray(sc.labels)) {
      errors.push(`${tag}: "labels" muss ein Array sein`);
    }

    if (!Array.isArray(sc.sound_events)) {
      errors.push(`${tag}: "sound_events" muss ein Array sein`);
    } else {
      for (const [sIdx, se] of sc.sound_events.entries()) {
        if (!se || typeof se !== 'object') {
          errors.push(`${tag}: sound_events[${sIdx}] muss ein Objekt sein`);
          continue;
        }
        if (typeof se.t !== 'number' || se.t < 0) {
          errors.push(`${tag}: sound_events[${sIdx}] benötigt numerischen Zeitstempel "t" >= 0`);
        }
        if (se.sfx) {
          const sfxRel = se.sfx.startsWith('public/sfx/') ? se.sfx : path.join('public/sfx', se.sfx);
          if (!fs.existsSync(path.join(repoRoot, sfxRel))) {
            errors.push(`${tag}: sound_events[${sIdx}] SFX nicht gefunden: ${sfxRel}`);
          }
        }
      }
    }

    if (!Array.isArray(sc.quality_checks) || sc.quality_checks.length === 0) {
      errors.push(`${tag}: "quality_checks" muss mindestens 1 Prüfkriterium enthalten`);
    }
  }

  return {
    valid: errors.length === 0,
    totalDuration: Number(totalDuration.toFixed(2)),
    sceneCount: sb.scenes.length,
    errors,
    warnings,
  };
}

/**
 * Vergleicht die zusammengefügte Szenen-Narration mit script-fliesstext.txt.
 */
export function compareNarrationWithScript(sb, scriptText) {
  const fromScenes = normalizeText((sb?.scenes ?? []).map((s) => s.narration).join(' '));
  const fromScript = normalizeText(scriptText);
  if (!fromScript) {
    return { match: false, ratio: 0, message: 'script-fliesstext.txt ist leer' };
  }
  if (fromScenes === fromScript) {
    return { match: true, ratio: 1, message: 'Sprechertext stimmt 1:1 mit Storyboard-Szenen überein' };
  }
  const a = new Set(fromScenes.split(' ').filter(Boolean));
  const b = new Set(fromScript.split(' ').filter(Boolean));
  let common = 0;
  for (const w of a) if (b.has(w)) common++;
  const ratio = common / Math.max(a.size, b.size, 1);
  return {
    match: ratio >= 0.92,
    ratio: Number(ratio.toFixed(3)),
    message:
      ratio >= 0.92
        ? `Sprechertext weitgehend synchron (Wort-Überdeckung ${(ratio * 100).toFixed(1)} %)`
        : `Sprechertext weicht zu stark vom Storyboard ab (nur ${(ratio * 100).toFixed(1)} % Wort-Überdeckung)`,
  };
}

/**
 * Konvertiert zeitgesteuerte sound_events aus storyboard.json in das compose_config.json `sfx`-Format.
 * Unterstützt sowohl relative Zeiten innerhalb einer Szene (`t_mode: "scene"` oder Standard)
 * als auch absolute Zeitstempel (`absolute_t`).
 */
export function buildComposeSfxFromStoryboard(sb, { repoRoot = process.cwd() } = {}) {
  const out = [];
  let cursor = 0;
  for (const sc of sb?.scenes ?? []) {
    const dur = Number(sc.duration) || 0;
    for (const se of sc.sound_events ?? []) {
      if (!se?.sfx) continue;
      const absT = typeof se.absolute_t === 'number' ? se.absolute_t : cursor + Number(se.t || 0);
      const sfxRel = se.sfx.startsWith('public/sfx/') ? se.sfx : path.join('public/sfx', se.sfx);
      out.push({
        t: Number(absT.toFixed(3)),
        path: path.join(repoRoot, sfxRel),
        volume: typeof se.volume === 'number' ? se.volume : 0.25,
        event: se.event || sc.scene_id,
      });
    }
    cursor += dur;
  }
  return out.sort((a, b) => a.t - b.t);
}
