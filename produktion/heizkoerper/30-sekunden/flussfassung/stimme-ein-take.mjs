import { spawnSync } from 'node:child_process';
import { constants } from 'node:fs';
import { access, copyFile, mkdir, mkdtemp, readFile, rm } from 'node:fs/promises';
import { dirname, join, resolve } from 'node:path';
import { pathToFileURL } from 'node:url';
import { parseArgs } from 'node:util';

const repo = '/Volumes/Mac-Projekte/Home/Technik';
const tts = '/Volumes/Mac-Projekte/Home/finanzneo-tts';
const reference = join(repo, 'channel/audio/reference');
const referenceAudio = join(reference, 'user_voice_reference.wav');
const referenceMetadata = join(reference, 'user_voice_reference.json');
const python = join(tts, '.venv/bin/python');
const speaker = join(tts, 'sprecher.py');
const ffmpeg = '/opt/homebrew/bin/ffmpeg';
const ffprobe = '/opt/homebrew/bin/ffprobe';
const hfCache = join(tts, 'hf');
const modelCache = join(hfCache, 'hub/models--mlx-community--Qwen3-TTS-12Hz-1.7B-Base-bf16');
const projectVoice = join(repo, 'scripts/lib/voice-synthesis.mjs');

function run(executable, args, extra = {}) {
  const result = spawnSync(executable, args, { stdio: 'inherit', ...extra });
  if (result.error) throw result.error;
  if (result.status !== 0) throw new Error(executable + ' wurde mit Status ' + result.status + ' beendet.');
  return result.stdout;
}

async function checkPrerequisites() {
  for (const file of [python, ffmpeg, ffprobe]) await access(file, constants.X_OK);
  for (const file of [speaker, referenceAudio, referenceMetadata, modelCache, projectVoice]) {
    await access(file, constants.R_OK);
  }
  const { loadVoicePolicy, buildVoiceBoostFilter } = await import(pathToFileURL(projectVoice).href);
  const filter = buildVoiceBoostFilter((await loadVoicePolicy()).voiceBoost);
  if (!filter) throw new Error('Das Kanal-Mastering fehlt in der Projektkonfiguration.');
  return filter;
}

async function main() {
  const { values } = parseArgs({
    options: {
      help: { type: 'boolean' },
      check: { type: 'boolean' },
      script: { type: 'string' },
      'from-wav': { type: 'string' },
      out: { type: 'string' },
    },
  });
  if (values.help) {
    console.log('kanalstimme.mjs --check');
    console.log('kanalstimme.mjs --script sprechertext.txt --out voiceover.wav');
    console.log('kanalstimme.mjs --from-wav rohaufnahme.wav --out voiceover.wav');
    return;
  }
  const filter = await checkPrerequisites();
  if (values.check) {
    console.log('Lokales Qwen, Stimmreferenz, Kanal-Mastering, FFmpeg und FFprobe sind verfügbar.');
    return;
  }

  const recording = values['from-wav'];
  if (Boolean(values.script) === Boolean(recording) || !values.out?.endsWith('.wav')) {
    throw new Error('Benötigt werden --script oder --from-wav und ein --out-Pfad mit der Endung .wav.');
  }
  const input = resolve(recording ?? values.script);
  const output = resolve(values.out);
  await access(input, constants.R_OK);
  try {
    await access(output);
    throw new Error('Die Zieldatei existiert bereits: ' + output);
  } catch (error) {
    if (error.code !== 'ENOENT') throw error;
  }

  await mkdir(dirname(output), { recursive: true });
  const scratch = await mkdtemp(join(dirname(output), '.kanalstimme-'));
  try {
    const raw = recording ? input : join(scratch, 'raw.wav');
    if (values.script) {
      const { text } = JSON.parse(await readFile(referenceMetadata, 'utf8'));
      if (typeof text !== 'string' || !text.trim()) throw new Error('Der Text zur Stimmreferenz fehlt.');
      run(python, [
        speaker, '--script', input, '--voice', 'stickman-user-clone',
        '--ref-audio', referenceAudio, '--ref-text', text,
        '--temperature', '0.60', '--max-words', '100', '--max-pause', '0', '--no-master', '--out', raw,
      ], {
        env: {
          ...process.env,
          HF_HOME: hfCache,
          HF_HUB_OFFLINE: '1',
          TRANSFORMERS_OFFLINE: '1',
          PYTHONDONTWRITEBYTECODE: '1',
        },
      });
    }

    const staged = join(scratch, 'master.wav');
    run(ffmpeg, [
      '-v', 'error', '-n', '-i', raw, '-map', '0:a:0', '-af', filter,
      '-ar', '48000', '-ac', '1', '-c:a', 'pcm_s16le', staged,
    ]);
    const probe = JSON.parse(run(ffprobe, [
      '-v', 'error', '-show_entries', 'format=duration:stream=codec_name,sample_rate,channels',
      '-of', 'json', staged,
    ], { stdio: ['ignore', 'pipe', 'inherit'], encoding: 'utf8' }));
    const [audio] = probe.streams;
    const duration = Number(probe.format.duration);
    if (audio?.codec_name !== 'pcm_s16le' || Number(audio.sample_rate) !== 48000 ||
        audio.channels !== 1 || !Number.isFinite(duration) || duration <= 0) {
      throw new Error('Die WAV-Ausgabe hat ein unerwartetes Format.');
    }
    await copyFile(staged, output, constants.COPYFILE_EXCL);
    console.log(output + ' – ' + duration.toFixed(3) + ' s, 48 kHz Mono');
  } finally {
    await rm(scratch, { recursive: true, force: true });
  }
}

main().catch((error) => {
  console.error(error.message);
  process.exitCode = 1;
});
