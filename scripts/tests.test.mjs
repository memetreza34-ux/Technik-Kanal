import test from 'node:test';
import assert from 'node:assert/strict';
import fs from 'node:fs';
import { mkdir, mkdtemp, readFile, rm, stat, writeFile } from 'node:fs/promises';
import os from 'node:os';
import path from 'node:path';
import {validateVideo} from './check-video.mjs';
import {validateProductionDir} from './check-production.mjs';
import {
  DEFAULT_PRESET,
  VOICE_PRESETS,
  buildVoiceBoostFilter,
  formatAtempoFilter,
  loadVoicePolicy,
  normalizeGermanScriptForTts,
  parseProfileTempo,
  resolveRepoPath,
  splitScriptIntoParagraphs,
  synthesizeProjectVoiceover
} from './lib/voice-synthesis.mjs';

test('Projektvorlage kann nicht ohne echte Inhalte freigegeben werden',()=>{
 const x=validateVideo('videos/_vorlage');assert.ok(x.errors.length>0);assert.ok(x.errors.some(s=>s.includes('ready')));
});
test('Alle neuen Projekte beginnen im 16:9-Format',()=>{
 const x=JSON.parse(fs.readFileSync('videos/_vorlage/video.json','utf8'));
 assert.equal(x.format,'youtube-16x9');assert.ok(x.chapters.length>=3);
});
test('Technik-Kanal VOICE_PRESETS enthält ausschließlich stickman-user-clone (0.95x Tempo)',()=>{
 assert.deepEqual(Object.keys(VOICE_PRESETS),['stickman-user-clone']);
 assert.equal(DEFAULT_PRESET,'stickman-user-clone');
 const klon=VOICE_PRESETS['stickman-user-clone'];
 assert.equal(klon.provider,'qwen-mlx');
 assert.equal(klon.tempo,0.95);
 assert.equal(klon.rate,'-5%');
 assert.equal(klon.maxPauseSeconds,0.30);
 assert.equal(klon.preStretchMaxPauseSeconds,0.285);
 assert.equal(klon.maxWordsPerChunk,32);
 assert.equal(klon.temperature,0.7);
});
test('config/voice-policy.json und Master-Referenzdateien existieren und sind kalibriert',async()=>{
 const policy=await loadVoicePolicy();
 assert.equal(policy.defaultProfile,'stickman-user-clone');
 assert.deepEqual(Object.keys(policy.profiles),['stickman-user-clone']);
 const profile=policy.profiles['stickman-user-clone'];
 assert.equal(profile.tempo,0.95);
 assert.equal(profile.maxPauseSeconds,0.30);
 assert.equal(profile.preStretchMaxPauseSeconds,0.285);
 assert.equal(profile.maxWordsPerChunk,32);
 const wavStat=await stat(resolveRepoPath(profile.refAudio));
 assert.ok(wavStat.size>800_000);
 const refMeta=JSON.parse(await readFile(resolveRepoPath(profile.refMetadata),'utf8'));
 assert.equal(refMeta.voiceId,'stickman-user-clone');
 assert.equal(refMeta.synthesisConfig.tempo,0.95);
 assert.equal(refMeta.synthesisConfig.maxPauseSeconds,0.30);
});
test('Voice-Normalisierung, 32-Wort-Chunking und script-fliesstext.txt Dry-Run funktionieren',async()=>{
 const policy=await loadVoicePolicy();
 const filter=buildVoiceBoostFilter(policy.voiceBoost);
 assert.ok(!filter.includes('[object Object]'));
 assert.equal(formatAtempoFilter(parseProfileTempo({tempo:0.95})),'atempo=0.95');
 const norm=normalizeGermanScriptForTts('Bei 20 °C und 100 km/h fließen z. B. 50% mehr Strom.');
 assert.ok(norm.includes('20 Grad Celsius'));
 assert.ok(norm.includes('100 Kilometer pro Stunde'));
 assert.ok(norm.includes('zum Beispiel'));
 assert.ok(norm.includes('50 Prozent'));
 const longText=Array.from({length:15},(_,i)=>`Satz ${i+1} erklärt die Physik hinter Spannung und Stromfluss.`).join(' ');
 const chunks=splitScriptIntoParagraphs(longText);
 assert.ok(chunks.length>=4);
 for(const c of chunks){assert.ok(c.text.split(/\s+/).filter(Boolean).length<=32);}
 const tmpDir=await mkdtemp(path.join(os.tmpdir(),'technik-main-voice-test-'));
 try{
  await assert.rejects(synthesizeProjectVoiceover(tmpDir,{dryRun:true}),/Voice-Script fehlt/);
  await mkdir(path.join(tmpDir,'audio'),{recursive:true});
  await writeFile(path.join(tmpDir,'script-fliesstext.txt'),'Warum dreht sich ein Elektromotor?\n\nDas Magnetfeld erzeugt eine Lorentzkraft.','utf8');
  const res=await synthesizeProjectVoiceover(tmpDir,{dryRun:true});
  assert.equal(res.dryRun,true);
  assert.equal(res.config.preset,'stickman-user-clone');
  assert.equal(res.config.tempo,0.95);
  assert.ok(res.outputWav.endsWith(path.join('audio','voiceover.wav')));
 }finally{
  await rm(tmpDir,{recursive:true,force:true});
 }
});

test('Short-Untertitel: Skriptwörter bekommen Whisper-Zeiten, Lücken werden interpoliert',async()=>{
 const {alignScriptToTimestamps}=await import('./lib/align-words.mjs');
 const timed=[{text:'Dein',startMs:0,endMs:200},{text:'Handy',startMs:250,endMs:500},{text:'ladet',startMs:550,endMs:800},{text:'ohne',startMs:850,endMs:1000},{text:'Kabel',startMs:1050,endMs:1400}];
 const {words,matchRatio}=alignScriptToTimestamps(['Dein','Handy','lädt','ohne','Kabel.'],timed);
 assert.equal(words.length,5);
 assert.equal(words[0].text,'Dein');assert.equal(words[4].text,' Kabel.');
 assert.equal(words[1].startMs,250);
 assert.ok(words[2].startMs>=500&&words[2].endMs<=850,'Lücke liegt zwischen den Nachbarn');
 assert.equal(matchRatio,0.8);
 assert.ok(words.every((w,i)=>i===0||w.startMs>=words[i-1].startMs),'Zeiten steigen monoton');
});

test('3D-Asset-Manifest: nur Poly-Haven-IDs, Download-Skript und Ignorieren vorhanden',()=>{
 const m=JSON.parse(fs.readFileSync('assets/3d-manifest.json','utf8'));
 assert.ok(Object.keys(m.models).length>=10);assert.ok(Object.keys(m.hdris).length>=1);
 for(const id of [...Object.keys(m.models),...Object.keys(m.hdris)]) assert.match(id,/^[A-Za-z0-9_]+$/);
 assert.match(fs.readFileSync('.gitignore','utf8'),/public\/3d\//);
 const pkg=JSON.parse(fs.readFileSync('package.json','utf8'));assert.ok(pkg.scripts['assets:fetch']);
});
test('Technik-Welt: jeder Short-Szene-Anker existiert im Haus',()=>{
 const haus=fs.readFileSync('src/world/TechnikHaus.tsx','utf8');
 for(const f of fs.readdirSync('src/short/scenes').filter(n=>n.endsWith('.tsx'))){
  const src=fs.readFileSync(path.join('src/short/scenes',f),'utf8');
  for(const used of src.matchAll(/HAUS_ANCHORS\.(\w+)/g)) assert.match(haus,new RegExp('\\b'+used[1]+':'),f);
 }
});
test('Bildfolge-Langvideos werden sauber validiert und ungültige Startzeiten abgefangen',async()=>{
 const gps=validateVideo('videos/2026-11-29_wie-funktioniert-gps',{requireAudio:false,requireMedia:false});
 assert.equal(gps.mode,'bildfolge');
 assert.deepEqual(gps.errors,[]);
 const tmpDir=await mkdtemp(path.join(os.tmpdir(),'technik-bildfolge-test-'));
 try{
  await writeFile(path.join(tmpDir,'script-fliesstext.txt'),'Test','utf8');
  await writeFile(path.join(tmpDir,'quellen.md'),'Quelle','utf8');
  await writeFile(path.join(tmpDir,'video.json'),JSON.stringify({end:10,scenes:[{start:5,image:'a.png'},{start:2,image:'b.png'}]}),'utf8');
  const bad=validateVideo(tmpDir,{requireAudio:false,requireMedia:false});
  assert.ok(bad.errors.some(e=>e.includes('streng steigen')));
 }finally{
  await rm(tmpDir,{recursive:true,force:true});
 }
});
test('ShortVideo nutzt ausschließlich lokale SFX aus public/sfx/',()=>{
 const src=fs.readFileSync('src/short/ShortVideo.tsx','utf8');
 assert.equal(/https?:\/\/remotion\.media/.test(src),false);
 if(fs.existsSync('public/sfx')){
  for(const m of src.matchAll(/staticFile\(['"](sfx\/[^'"]+)['"]\)/g)){
   assert.ok(fs.existsSync(path.join('public',m[1])),'Fehlende SFX-Datei: '+m[1]);
  }
 }
});

test('Wisonaut Produktion-Validator erzwingt Akzentfarbe, Titel-Cut, Tracker-Sync und reale Welten',async()=>{
 const good=validateProductionDir(path.resolve('produktion/kuehlschrank'));
 assert.equal(good.skipped,false);
 assert.deepEqual(good.errors,[]);

 const tmpDir=await mkdtemp(path.join(os.tmpdir(),'technik-prod-test-'));
 try{
  await writeFile(path.join(tmpDir,'cues.json'),'{}','utf8');
  await writeFile(path.join(tmpDir,'script-fliesstext.txt'),'Test','utf8');
  await writeFile(path.join(tmpDir,'caption.txt'),'Test','utf8');
  await writeFile(path.join(tmpDir,'scene_demo.py'),'kit.add_black_stage()\ntracker.add("part_a", obj, (0,0,0))\n','utf8');
  await writeFile(path.join(tmpDir,'compose_config.json'),JSON.stringify({
   accent_color:'cyan',
   cover:{title:'Demo',end:4.0,accent_color:'gold'},
   headings:[{start:5,end:8,text:'Falsch'}],
   markers:[{start:5,end:10,label:'Teil',sub:'Info',ay:0.9,track:'missing_track',color:'red'}],
   sfx:[]
  }),'utf8');
  const bad=validateProductionDir(tmpDir);
  assert.ok(bad.errors.some(e=>e.includes('cover.end')));
  assert.ok(bad.errors.some(e=>e.includes('cover.accent_color')));
  assert.ok(bad.errors.some(e=>e.includes('headings')));
  assert.ok(bad.errors.some(e=>e.includes('missing_track')));
  assert.ok(bad.errors.some(e=>e.includes('Ruhezone')));
  assert.ok(bad.errors.some(e=>e.includes('Dauer-Schwarz')));
 }finally{
  await rm(tmpDir,{recursive:true,force:true});
 }
});

test('Wisonaut Pure-Code 3D-Pro-Stack (8 Blender-Module + CC0-Fetcher) vorhanden und vollständig',()=>{
 const checks=[
  ['blender-lib/keyframes.py',['enable_cinema_motion_blur','bind_camera_cut','animate_mechanical_snap','shape_bezier_segment','add_micro_handheld']],
  ['blender-lib/pro_materials.py',['make_cast_steel_mat','make_brushed_steel_mat','make_anodized_metal_mat','make_machined_brass_mat','enable_cinema_compositor']],
  ['blender-lib/cad_parts.py',['add_hex_bolt','add_clevis_pin_joint','add_serrated_wedge','add_belleville_spring_pack','add_machined_t_rail','add_safety_housing']],
  ['blender-lib/vfx_fx.py',['add_morph_lathe','key_morph','make_xray_hologram_mat','add_glow_ring','add_ballistic_sparks']],
  ['blender-lib/characters.py',['add_stylized_human','add_shopping_bag','animate_walk_cycle']],
  ['blender-lib/volumetrics.py',['add_scene_fog_box','add_em_field_volume','add_reflective_floor','setup_underwater_world','add_bubble_stream']],
  ['blender-lib/kinetic_subs.py',['draw_question_hook','draw_floating_pill_subtitle','draw_micro_disclaimer']],
  ['blender-lib/geonodes_mograph.py',['create_proximity_tile_material','add_geonodes_proximity_tiles','import_cc0_model']],
 ];
 for(const [file,fns] of checks){
  assert.ok(fs.existsSync(file),'Fehlendes Pro-Modul: '+file);
  const src=fs.readFileSync(file,'utf8');
  for(const fn of fns) assert.match(src,new RegExp(`def ${fn}\\b`),`${file}: ${fn} fehlt`);
 }
 assert.ok(fs.existsSync('scripts/fetch-cc0-model.mjs'),'CC0-Model-Fetcher fehlt');
});

test('Visuelles Regiesystem (storyboard.mjs), reihenfolgetreuer Textabgleich, Timeline-Sync und Frame-Lücken-QA funktionieren',async()=>{
 const {validateStoryboard,compareNarrationWithScript,validateTimelineSync,buildComposeSfxFromStoryboard}=await import('./lib/storyboard.mjs');
 const {checkMissingFrames}=await import('./qa-render.mjs');
 const validSb={
  title:'Leitungsschutzschalter',
  format:'short-9x16',
  scenes:[
   {
    scene_id:'s01_hook',
    duration:8.5,
    narration:'Warum springt die Sicherung blitzschnell heraus?',
    learning_objective:'Sichtbarer Auslösevorgang',
    visual_subject:'LS-Schalter im Verteiler',
    mechanism_or_process:'Kipphebel schnappt nach unten',
    camera_plan:'Totale auf Kipphebel',
    animation_events:[{t:2.1,action:'toggle_snap_off'}],
    labels:[{text:'Kipphebel',track:'toggle'}],
    sound_events:[{t:2.1,sfx:'click-mech.wav',volume:0.35,event:'trip_click'}],
    transition:'cutaway_open',
    quality_checks:['Kipphebel-Bewegung ohne Ton erkennbar'],
   },
  ],
 };
 const ok=validateStoryboard(validSb);
 assert.equal(ok.valid,true,ok.errors.join('; '));
 assert.equal(ok.totalDuration,8.5);
 const sfx=buildComposeSfxFromStoryboard(validSb);
 assert.equal(sfx.length,1);
 assert.equal(sfx[0].t,2.1);

 // Reihenfolgetreuer Textabgleich: exakter Treffer + Zeichensetzung/Großkleinschreibung OK
 assert.equal(compareNarrationWithScript(validSb,'Warum springt die Sicherung blitzschnell heraus?').match,true);
 assert.equal(compareNarrationWithScript(validSb,'warum springt die sicherung blitzschnell heraus!').match,true);

 // Fehlendes Wort muss zuverlässig fehlschlagen (auch bei >92 % Wortmenge!)
 const longSb={
  ...validSb,
  scenes:[{
   ...validSb.scenes[0],
   narration:'Eins zwei drei vier fünf sechs sieben acht neun zehn elf zwölf dreizehn vierzehn fünfzehn sechzehn siebzehn achtzehn neunzehn zwanzig.',
  }],
 };
 const missingRes=compareNarrationWithScript(
  longSb,
  'Eins zwei drei vier fünf sechs sieben acht neun zehn elf zwölf dreizehn vierzehn fünfzehn sechzehn siebzehn achtzehn neunzehn zwanzig einundzwanzig.',
 );
 assert.equal(missingRes.match,false,'Fehlendes Wort darf nicht durch 92%-Schwelle rutschen');
 assert.ok(missingRes.missing.some(x=>x.word==='einundzwanzig'));

 // Vertauschte Wörter (gleiche Wortmenge!) müssen zuverlässig fehlschlagen
 const swappedRes=compareNarrationWithScript(validSb,'Warum die springt Sicherung blitzschnell heraus?');
 assert.equal(swappedRes.match,false,'Vertauschte Wörter müssen erkannt werden');
 assert.ok(swappedRes.editDistance>=2);

 // Wiederholtes / doppeltes Wort (gleiche Wortmenge!) muss zuverlässig fehlschlagen
 const repeatedSb={
  ...validSb,
  scenes:[{
   ...validSb.scenes[0],
   narration:'Warum springt die die Sicherung blitzschnell heraus?',
  }],
 };
 const repeatedRes=compareNarrationWithScript(repeatedSb,'Warum springt die Sicherung blitzschnell heraus?');
 assert.equal(repeatedRes.match,false,'Wiederholtes Wort muss erkannt werden');
 assert.ok(repeatedRes.extra.some(x=>x.word==='die'));

 // Timeline-Sync: synchrones Setup besteht, Abweichung (z. B. 58,5s Storyboard vs. 52,93s compose_config) scheitert zuverlässig
 const syncedSync=validateTimelineSync(
  validSb,
  {fps:30,total_frames:255,duration:8.5,markers:[{label:'Kipphebel',start:1.0,end:7.5}],sfx:[]},
  {duration:8.5,cues:[{id:'s01_hook',t:0.0}]},
 );
 assert.equal(syncedSync.valid,true,syncedSync.errors.join('; '));

 const driftedSb={
  ...validSb,
  scenes:[
   {...validSb.scenes[0],scene_id:'s01',duration:30.0},
   {...validSb.scenes[0],scene_id:'s02',duration:28.5},
  ],
 };
 const driftedSync=validateTimelineSync(
  driftedSb,
  {fps:30,total_frames:1588,duration:52.93,markers:[{label:'Test',start:1.0,end:55.0}],sfx:[]},
  {duration:52.93,cues:[{id:'s01',t:0.0},{id:'s02',t:25.0}]},
 );
 assert.equal(driftedSync.valid,false,'58.5s Storyboard vs. 52.93s Exportdauer muss fehlschlagen');
 assert.ok(driftedSync.errors.some(e=>e.includes('58.50s')&&e.includes('52.93s')));
 assert.ok(driftedSync.errors.some(e=>e.includes('cues.json')));
 assert.ok(driftedSync.errors.some(e=>e.includes('Marker[0]')));

 const bad=validateStoryboard({title:'',format:'invalid',scenes:[{scene_id:'x'}]});
 assert.equal(bad.valid,false);
 assert.ok(bad.errors.some(e=>e.includes('Pflichtfeld')));

 const tmpFrames=await mkdtemp(path.join(os.tmpdir(),'wisonaut-frames-'));
 try{
  fs.writeFileSync(path.join(tmpFrames,'frame_0001.jpg'),'a');
  fs.writeFileSync(path.join(tmpFrames,'frame_0003.jpg'),'b');
  const fGap=checkMissingFrames(tmpFrames);
  assert.equal(fGap.ok,false);
  assert.deepEqual(fGap.missing,[2]);
  fs.writeFileSync(path.join(tmpFrames,'frame_0002.jpg'),'c');
  assert.equal(checkMissingFrames(tmpFrames).ok,true);
 }finally{
  await rm(tmpFrames,{recursive:true,force:true});
 }
});
