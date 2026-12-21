#!/usr/bin/env node
/**
 * Erweiterte Qualitätsprüfung für gerenderte Wisonaut-Videos & Frame-Sequenzen (Phase 5).
 *
 * Nutzung:
 *   node scripts/qa-render.mjs --mp4 <video.mp4> [--frames <frames_dir>] [--storyboard <storyboard.json>] [--format 9x16|16x9]
 */
import fs from 'node:fs';
import path from 'node:path';
import { execFileSync, spawnSync } from 'node:child_process';

function parseArgs(argv) {
  const args = {};
  for (let i = 0; i < argv.length; i++) {
    if (argv[i].startsWith('--')) {
      const k = argv[i].slice(2);
      const v = argv[i + 1] && !argv[i + 1].startsWith('--') ? argv[++i] : 'true';
      args[k] = v;
    }
  }
  return args;
}

export function checkMissingFrames(framesDir) {
  if (!fs.existsSync(framesDir)) {
    return { ok: false, count: 0, missing: [], error: `Frame-Ordner fehlt: ${framesDir}` };
  }
  const files = fs
    .readdirSync(framesDir)
    .map((f) => {
      const m = /^frame_(\d+)\.(jpg|png)$/i.exec(f);
      return m ? Number(m[1]) : null;
    })
    .filter((n) => n !== null)
    .sort((a, b) => a - b);

  if (files.length === 0) {
    return { ok: false, count: 0, missing: [], error: 'Keine frame_NNNN.jpg/png gefunden' };
  }
  const maxF = files[files.length - 1];
  const set = new Set(files);
  const missing = [];
  for (let i = 1; i <= maxF; i++) {
    if (!set.has(i)) missing.push(i);
  }
  return { ok: missing.length === 0, count: files.length, expected: maxF, missing };
}

export function measureAudioLoudness(mediaPath) {
  const res = spawnSync(
    'ffmpeg',
    ['-hide_banner', '-nostats', '-i', mediaPath, '-af', 'ebur128=peak=true', '-f', 'null', '-'],
    { encoding: 'utf8' },
  );
  const stderr = String(res.stderr || '');
  const iMatch = stderr.match(/I:\s*(-?\d+(?:\.\d+)?)\s*LUFS/g);
  const pMatch = stderr.match(/Peak:\s*(-?\d+(?:\.\d+)?)\s*dBFS/g);
  const lufs = iMatch ? Number(iMatch[iMatch.length - 1].match(/-?\d+(?:\.\d+)?/)[0]) : null;
  const truePeak = pMatch ? Number(pMatch[pMatch.length - 1].match(/-?\d+(?:\.\d+)?/)[0]) : null;
  return { lufs, truePeak };
}

if (import.meta.url === `file://${process.argv[1]}`) {
  const args = parseArgs(process.argv.slice(2));
  const errors = [];
  const warnings = [];

  if (args.frames) {
    const fRes = checkMissingFrames(args.frames);
    if (!fRes.ok) {
      errors.push(fRes.error || `Fehlende Render-Frames (${fRes.missing.length}): ${fRes.missing.slice(0, 10).join(', ')}`);
    } else {
      console.log(`✓ Render-Frames vollständig: ${fRes.count}/${fRes.expected} Frames`);
    }
  }

  if (args.mp4) {
    if (!fs.existsSync(args.mp4)) {
      errors.push(`MP4 fehlt: ${args.mp4}`);
    } else {
      const info = JSON.parse(
        execFileSync('ffprobe', ['-v', 'error', '-show_streams', '-show_format', '-of', 'json', args.mp4], {
          encoding: 'utf8',
        }),
      );
      const v = info.streams?.find((s) => s.codec_type === 'video');
      const a = info.streams?.find((s) => s.codec_type === 'audio');
      const dur = Number(info.format?.duration ?? 0);
      if (!v) errors.push('Videostream fehlt');
      if (!a) errors.push('Audiostream fehlt');
      if (v) {
        const expectedFmt = args.format || (v.width > v.height ? '16x9' : '9x16');
        const [ew, eh] = expectedFmt === '16x9' ? [1920, 1080] : [1080, 1920];
        if (v.width !== ew || v.height !== eh) {
          errors.push(`Auflösung ${v.width}x${v.height} weicht von ${ew}x${eh} ab`);
        }
        const [num, den] = String(v.avg_frame_rate || '0/1').split('/').map(Number);
        const fps = den ? num / den : 0;
        if (Math.abs(fps - 30) > 0.1) {
          errors.push(`Bildrate ${fps.toFixed(2)} FPS weicht von 30 FPS ab`);
        }
      }
      if (a) {
        const audio = measureAudioLoudness(args.mp4);
        console.log(`✓ Audio-Messung: I=${audio.lufs} LUFS | True Peak=${audio.truePeak} dBFS`);
        if (audio.truePeak !== null && audio.truePeak > -0.5) {
          errors.push(`True Peak zu hoch (${audio.truePeak} dBFS > -0.5 dBFS) – Clipping-Gefahr`);
        }
        if (audio.lufs !== null && (audio.lufs < -20 || audio.lufs > -12)) {
          warnings.push(`Lautheit ${audio.lufs} LUFS liegt außerhalb Zielkorridor [-20..-12 LUFS]`);
        }
      }
      if (args.storyboard && fs.existsSync(args.storyboard)) {
        const sb = JSON.parse(fs.readFileSync(args.storyboard, 'utf8'));
        const sbDur = (sb.scenes ?? []).reduce((acc, s) => acc + Number(s.duration || 0), 0);
        if (Math.abs(dur - sbDur) > 2.5) {
          warnings.push(`Video-Dauer (${dur.toFixed(1)}s) weicht von Storyboard-Plan (${sbDur.toFixed(1)}s) ab`);
        }
      }
      console.log(`✓ MP4 geprüft: ${path.basename(args.mp4)} (${v?.width}x${v?.height}, ${dur.toFixed(2)}s)`);
    }
  }

  if (warnings.length) {
    console.log('\n⚠️ Hinweise:');
    for (const w of warnings) console.log(`  - ${w}`);
  }
  if (errors.length) {
    console.error('\n✗ QA-Fehler:');
    for (const e of errors) console.error(`  - ${e}`);
    process.exitCode = 1;
  }

  console.log('\n📋 Manuell zu prüfen (nicht durch automatische Code-Tests ersetzbar):');
  console.log('  [ ] Fachliche Korrektheit der sichtbaren Mechanik & Bauteil-Reihenfolge');
  console.log('  [ ] Blickführung ohne Ton verständlich (Startbild, Ursache -> Wirkung, Aha-Ende)');
  console.log('  [ ] Deutsche Aussprache, Fachbegriffe, Betonung & Satzpausen angehört');
  console.log('  [ ] Untertitel & Bauteil-Labels auf Handygröße lesbar und synchron zum Wort');
}
