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
        } else if (typeof ev.t === 'number' && Number.isFinite(dur) && dur > 0 && (ev.t < 0 || ev.t > dur + 1e-6)) {
          errors.push(`${tag}: animation_events[${eIdx}] Zeitstempel t=${ev.t}s liegt außerhalb [0..${dur}s]`);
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
        } else if (Number.isFinite(dur) && dur > 0 && se.t > dur + 1e-6 && typeof se.absolute_t !== 'number') {
          errors.push(`${tag}: sound_events[${sIdx}] Zeitstempel t=${se.t}s liegt außerhalb der Szenendauer ${dur}s`);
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

function tokenizeOrdered(text) {
  const norm = normalizeText(text);
  return norm ? norm.split(' ').filter(Boolean) : [];
}

/**
 * Berechnet die reihenfolgetreue Token-Levenshtein-Distanz + konkrete Abweichungen
 * (fehlende, zusätzliche/wiederholte, ersetzte oder vertauschte Wörter).
 */
function alignOrderedTokens(expectedTokens, actualTokens) {
  const n = expectedTokens.length;
  const m = actualTokens.length;
  const dp = Array.from({ length: n + 1 }, () => new Uint32Array(m + 1));
  for (let i = 0; i <= n; i++) dp[i][0] = i;
  for (let j = 0; j <= m; j++) dp[0][j] = j;

  for (let i = 1; i <= n; i++) {
    for (let j = 1; j <= m; j++) {
      const cost = expectedTokens[i - 1] === actualTokens[j - 1] ? 0 : 1;
      const del = dp[i - 1][j] + 1;
      const ins = dp[i][j - 1] + 1;
      const sub = dp[i - 1][j - 1] + cost;
      dp[i][j] = Math.min(del, ins, sub);
    }
  }

  const missing = [];
  const extra = [];
  const substituted = [];
  let i = n;
  let j = m;
  while (i > 0 || j > 0) {
    if (i > 0 && j > 0 && expectedTokens[i - 1] === actualTokens[j - 1] && dp[i][j] === dp[i - 1][j - 1]) {
      i--;
      j--;
    } else if (i > 0 && j > 0 && dp[i][j] === dp[i - 1][j - 1] + 1) {
      substituted.push({ index: i - 1, expected: expectedTokens[i - 1], actual: actualTokens[j - 1] });
      i--;
      j--;
    } else if (i > 0 && dp[i][j] === dp[i - 1][j] + 1) {
      missing.push({ index: i - 1, word: expectedTokens[i - 1] });
      i--;
    } else {
      extra.push({ index: j - 1, word: actualTokens[j - 1] });
      j--;
    }
  }
  missing.reverse();
  extra.reverse();
  substituted.reverse();

  let firstDiffIndex = -1;
  const minLen = Math.min(n, m);
  for (let k = 0; k < minLen; k++) {
    if (expectedTokens[k] !== actualTokens[k]) {
      firstDiffIndex = k;
      break;
    }
  }
  if (firstDiffIndex === -1 && n !== m) firstDiffIndex = minLen;

  return {
    editDistance: dp[n][m],
    missing,
    extra,
    substituted,
    firstDiffIndex,
  };
}

/**
 * Vergleicht die zusammengefügte Szenen-Narration reihenfolgetreu mit script-fliesstext.txt.
 * Erkennt fehlende, vertauschte, geänderte und wiederholte/zusätzliche Wörter zuverlässig.
 */
export function compareNarrationWithScript(sb, scriptText) {
  const fromScenes = tokenizeOrdered((sb?.scenes ?? []).map((s) => s.narration).join(' '));
  const fromScript = tokenizeOrdered(scriptText);
  if (fromScript.length === 0) {
    return {
      match: false,
      ratio: 0,
      editDistance: fromScenes.length,
      missing: [],
      extra: fromScenes.map((word, index) => ({ index, word })),
      substituted: [],
      firstDiffIndex: 0,
      message: 'script-fliesstext.txt ist leer',
    };
  }
  if (fromScenes.length === 0) {
    return {
      match: false,
      ratio: 0,
      editDistance: fromScript.length,
      missing: fromScript.map((word, index) => ({ index, word })),
      extra: [],
      substituted: [],
      firstDiffIndex: 0,
      message: 'Storyboard enthält keinen Sprechertext (narration)',
    };
  }

  const diff = alignOrderedTokens(fromScript, fromScenes);
  const maxLen = Math.max(fromScript.length, fromScenes.length, 1);
  const ratio = Number(Math.max(0, 1 - diff.editDistance / maxLen).toFixed(3));
  const exactMatch = diff.editDistance === 0;

  if (exactMatch) {
    return {
      match: true,
      ratio: 1,
      editDistance: 0,
      missing: [],
      extra: [],
      substituted: [],
      firstDiffIndex: -1,
      message: `Sprechertext stimmt reihenfolgetreu 1:1 mit Storyboard überein (${fromScript.length} Wörter)`,
    };
  }

  const details = [];
  if (diff.missing.length) details.push(`fehlend: ${diff.missing.slice(0, 5).map((x) => `"${x.word}"`).join(', ')}`);
  if (diff.extra.length) details.push(`zusätzlich/wiederholt: ${diff.extra.slice(0, 5).map((x) => `"${x.word}"`).join(', ')}`);
  if (diff.substituted.length) {
    details.push(
      `abweichend/vertauscht: ${diff.substituted
        .slice(0, 5)
        .map((x) => `"${x.expected}"→"${x.actual}"`)
        .join(', ')}`,
    );
  }
  return {
    match: false,
    ratio,
    editDistance: diff.editDistance,
    missing: diff.missing,
    extra: diff.extra,
    substituted: diff.substituted,
    firstDiffIndex: diff.firstDiffIndex,
    message: `Reihenfolgetreuer Textabgleich fehlgeschlagen (Edit-Distanz ${diff.editDistance}, ab Wort #${diff.firstDiffIndex + 1}; ${details.join('; ')})`,
  };
}

/**
 * Prüft die zeitliche Synchronität zwischen storyboard.json, compose_config.json (Exportdauer,
 * Marker, SFX) und optional cues.json.
 */
export function validateTimelineSync(sb, composeCfg, cues = null, { maxDeltaSec = 0.5 } = {}) {
  const errors = [];
  const scenes = sb?.scenes ?? [];
  const sbDuration = Number(scenes.reduce((acc, sc) => acc + Number(sc?.duration || 0), 0).toFixed(3));

  const fps = Number(composeCfg?.fps || 30);
  const totalFrames = Number(composeCfg?.total_frames || 0);
  const frameDuration = fps > 0 && totalFrames > 0 ? Number((totalFrames / fps).toFixed(3)) : null;
  const explicitComposeDur = typeof composeCfg?.duration === 'number' ? Number(composeCfg.duration) : null;
  const exportDuration = frameDuration ?? explicitComposeDur;

  if (frameDuration !== null && explicitComposeDur !== null) {
    const internalDiff = Math.abs(frameDuration - explicitComposeDur);
    if (internalDiff > 0.15) {
      errors.push(
        `compose_config.json inkonsistent: total_frames/fps (${frameDuration.toFixed(2)}s) weicht von duration (${explicitComposeDur.toFixed(2)}s) um ${internalDiff.toFixed(2)}s ab`,
      );
    }
  }

  if (exportDuration !== null && sbDuration > 0) {
    const delta = Math.abs(sbDuration - exportDuration);
    if (delta > maxDeltaSec) {
      errors.push(
        `Storyboard-Dauer (${sbDuration.toFixed(2)}s) weicht von compose_config.json Exportdauer (${exportDuration.toFixed(2)}s) um ${delta.toFixed(2)}s ab (max. ±${maxDeltaSec}s erlaubt)`,
      );
    }
  }

  if (cues && typeof cues === 'object') {
    if (typeof cues.duration === 'number' && exportDuration !== null) {
      const cueDiff = Math.abs(cues.duration - exportDuration);
      if (cueDiff > maxDeltaSec) {
        errors.push(
          `cues.json duration (${cues.duration.toFixed(2)}s) weicht von Exportdauer (${exportDuration.toFixed(2)}s) um ${cueDiff.toFixed(2)}s ab`,
        );
      }
    }
    if (Array.isArray(cues.cues) && scenes.length > 0) {
      let cursor = 0;
      const expectedStarts = new Map();
      for (const sc of scenes) {
        expectedStarts.set(sc.scene_id, Number(cursor.toFixed(3)));
        cursor += Number(sc.duration || 0);
      }
      for (const c of cues.cues) {
        if (!c?.id || !expectedStarts.has(c.id)) {
          errors.push(`cues.json referenziert unbekannte Szene "${c?.id}"`);
          continue;
        }
        const expT = expectedStarts.get(c.id);
        const diff = Math.abs(Number(c.t) - expT);
        if (diff > maxDeltaSec) {
          errors.push(`cues.json Szene "${c.id}" startet bei ${Number(c.t).toFixed(2)}s statt Storyboard-Start ${expT.toFixed(2)}s (Δ=${diff.toFixed(2)}s)`);
        }
      }
    }
  }

  if (exportDuration !== null) {
    for (const [idx, m] of (composeCfg?.markers ?? []).entries()) {
      const ms = Number(m.start ?? 0);
      const me = Number(m.end ?? 0);
      if (me <= ms) {
        errors.push(`Marker[${idx}] "${m.label}" hat ungültiges Zeitfenster [${ms}..${me}]`);
      }
      if (me > exportDuration + 0.1) {
        errors.push(`Marker[${idx}] "${m.label}" endet bei ${me.toFixed(2)}s nach Exportdauer ${exportDuration.toFixed(2)}s`);
      }
    }
    for (const [idx, s] of (composeCfg?.sfx ?? []).entries()) {
      const st = typeof s.ms === 'number' ? s.ms / 1000 : Number(s.t ?? 0);
      if (st < 0 || st > exportDuration + 0.1) {
        errors.push(`SFX[${idx}] Zeitstempel ${st.toFixed(2)}s liegt außerhalb [0..${exportDuration.toFixed(2)}s]`);
      }
    }
    // Auch absolute SFX aus storyboard.json gegen Exportdauer prüfen
    let cursor = 0;
    for (const sc of scenes) {
      for (const [sIdx, se] of (sc.sound_events ?? []).entries()) {
        if (!se?.sfx) continue;
        const absT = typeof se.absolute_t === 'number' ? se.absolute_t : cursor + Number(se.t || 0);
        if (absT > exportDuration + 0.1) {
          errors.push(`Storyboard SFX ${sc.scene_id}[${sIdx}] (${se.sfx}) bei ${absT.toFixed(2)}s liegt nach Exportdauer ${exportDuration.toFixed(2)}s`);
        }
      }
      cursor += Number(sc.duration || 0);
    }
  }

  return {
    valid: errors.length === 0,
    storyboardDuration: sbDuration,
    exportDuration,
    errors,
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
