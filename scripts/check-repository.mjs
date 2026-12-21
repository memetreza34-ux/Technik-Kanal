import assert from 'node:assert/strict';
import fs from 'node:fs';
import path from 'node:path';
import {validateVideo} from './check-video.mjs';
import {validateProductionDir} from './check-production.mjs';

for (const old of ['channels/elektrotechnik/reels', 'channels/elektrotechnik/src', 'core', 'reels']) {
  assert.equal(fs.existsSync(path.resolve(old)), false, 'Veralteter Produktionspfad: ' + old);
}
const pkg = JSON.parse(fs.readFileSync('package.json', 'utf8'));
assert.ok(pkg.scripts['youtube:render']);
assert.ok(pkg.scripts['short:render']);

const types = fs.readFileSync('src/types.ts', 'utf8');
assert.match(types, /WIDTH=1920/);
assert.match(types, /HEIGHT=1080/);
const shortTypes = fs.readFileSync('src/short/types.ts', 'utf8');
assert.match(shortTypes, /SHORT_WIDTH = 1080/);
assert.match(shortTypes, /SHORT_HEIGHT = 1920/);

const shortVideoSrc = fs.readFileSync('src/short/ShortVideo.tsx', 'utf8');
assert.equal(/https?:\/\/remotion\.media/.test(shortVideoSrc), false, 'Externe remotion.media SFX-URL in ShortVideo.tsx nicht erlaubt');

for (const d of fs.existsSync('shorts') ? fs.readdirSync('shorts') : []) {
  const dir = path.join('shorts', d);
  if (!fs.statSync(dir).isDirectory()) continue;
  const spec = JSON.parse(fs.readFileSync(path.join(dir, 'short.json'), 'utf8'));
  const lines = fs.readFileSync(path.join(dir, 'script-fliesstext.txt'), 'utf8').trim().split('\n');
  assert.equal(spec.format, 'short-9x16', dir);
  assert.ok(spec.scene, dir + ': scene fehlt');
  assert.deepEqual(spec.scenes.map((s) => s.text), lines, dir + ': short.json und script-fliesstext.txt weichen ab');
  for (const sc of spec.scenes) {
    if (!sc.overlay) continue;
    assert.ok(['title', 'meter', 'bars', 'chip', 'end', 'facts', 'checklist'].includes(sc.overlay.type), dir + ': unbekannte Overlay-Art ' + sc.overlay.type);
    for (const r of sc.overlay.rows ?? []) assert.ok(Number.isFinite(r.value), dir + ': Wert fehlt bei ' + r.label);
  }
  if (spec.race) {
    const ids = new Set(spec.scenes.map((s) => s.id));
    for (const k of spec.race.keys) assert.ok(ids.has(k.scene), dir + ': Rennen verweist auf unbekannte Szene ' + k.scene);
    for (const id of [spec.race.dockAfter, spec.race.until]) assert.ok(ids.has(id), dir + ': Rennen verweist auf unbekannte Szene ' + id);
    for (const l of spec.race.lanes) assert.ok(l.finish > 0, dir + ': Zielzeit fehlt bei ' + l.label);
  }
  if (spec.scenes.some((s) => s.overlay?.rows)) assert.ok(fs.existsSync(path.join(dir, 'quellen.md')), dir + ': Zahlen ohne quellen.md');
}

for (const d of fs.existsSync('videos') ? fs.readdirSync('videos') : []) {
  if (d === '_vorlage') continue;
  const dir = path.join('videos', d);
  if (!fs.statSync(dir).isDirectory()) continue;
  const res = validateVideo(dir, {requireAudio: false, requireMedia: false});
  assert.deepEqual(res.errors, [], dir + ': ' + res.errors.join('; '));
}

for (const d of fs.existsSync('produktion') ? fs.readdirSync('produktion') : []) {
  const dir = path.join('produktion', d);
  if (!fs.statSync(dir).isDirectory()) continue;
  const res = validateProductionDir(dir);
  if (!res.skipped) {
    assert.deepEqual(res.errors, [], dir + ': ' + res.errors.join('; '));
  }
}

const kitSrc = fs.readFileSync('blender-lib/kit.py', 'utf8');
assert.match(kitSrc, /def add_synced_tube\b/);
assert.match(kitSrc, /RENDER_PRESETS\b/);
assert.match(kitSrc, /def add_live_cutaway\b/);
assert.match(kitSrc, /def render_cycles_cover\b/);

const worldsSrc = fs.readFileSync('blender-lib/worlds.py', 'utf8');
assert.match(worldsSrc, /WORLD_HDRIS\b/);
assert.match(worldsSrc, /def recommended_hdri\b/);

const composeSrc = fs.readFileSync('blender-lib/compose.py', 'utf8');
assert.match(composeSrc, /--check-frames/);
assert.match(composeSrc, /ambient/);
assert.match(composeSrc, /validate_compose_config/);

assert.ok(fs.existsSync('public/sfx/ambient-bed-soft.wav'), 'public/sfx/ambient-bed-soft.wav fehlt');
assert.ok(fs.existsSync('blender-lib/manim_overlay_template.py'), 'blender-lib/manim_overlay_template.py fehlt');

const kfSrc = fs.readFileSync('blender-lib/keyframes.py', 'utf8');
assert.match(kfSrc, /def enable_cinema_motion_blur\b/);
assert.match(kfSrc, /def bind_camera_cut\b/);
assert.match(kfSrc, /def animate_mechanical_snap\b/);

const pmSrc = fs.readFileSync('blender-lib/pro_materials.py', 'utf8');
assert.match(pmSrc, /def make_cast_steel_mat\b/);
assert.match(pmSrc, /def make_brushed_steel_mat\b/);
assert.match(pmSrc, /def enable_cinema_compositor\b/);

const cadSrc = fs.readFileSync('blender-lib/cad_parts.py', 'utf8');
assert.match(cadSrc, /def add_hex_bolt\b/);
assert.match(cadSrc, /def add_serrated_wedge\b/);
assert.match(cadSrc, /def add_belleville_spring_pack\b/);

const vfxSrc = fs.readFileSync('blender-lib/vfx_fx.py', 'utf8');
assert.match(vfxSrc, /def add_morph_lathe\b/);
assert.match(vfxSrc, /def key_morph\b/);
assert.match(vfxSrc, /def make_xray_hologram_mat\b/);
assert.match(vfxSrc, /def add_ballistic_sparks\b/);

const charSrc = fs.readFileSync('blender-lib/characters.py', 'utf8');
assert.match(charSrc, /def add_stylized_human\b/);
assert.match(charSrc, /def animate_walk_cycle\b/);

const volSrc = fs.readFileSync('blender-lib/volumetrics.py', 'utf8');
assert.match(volSrc, /def add_scene_fog_box\b/);
assert.match(volSrc, /def add_em_field_volume\b/);
assert.match(volSrc, /def add_reflective_floor\b/);

const kinSrc = fs.readFileSync('blender-lib/kinetic_subs.py', 'utf8');
assert.match(kinSrc, /def draw_question_hook\b/);
assert.match(kinSrc, /def draw_floating_pill_subtitle\b/);

const geoSrc = fs.readFileSync('blender-lib/geonodes_mograph.py', 'utf8');
assert.match(geoSrc, /def add_geonodes_proximity_tiles\b/);
assert.match(geoSrc, /def import_cc0_model\b/);

assert.ok(fs.existsSync('scripts/fetch-cc0-model.mjs'), 'scripts/fetch-cc0-model.mjs fehlt');

console.log('✓ Repository: YouTube 16:9 + Shorts 9:16 + Wisonaut 3D-Pro-Stack (8 Blender-Module + CC0-Fetcher) geprüft.');
