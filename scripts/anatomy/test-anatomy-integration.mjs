/**
 * test-anatomy-integration.mjs – Verifiziert alle aus wheresryan22/anatomy (MIT) übernommenen Module
 * im Wisonaut-Repository (Positiv- und Negativtests).
 */
import assert from "node:assert/strict";
import * as K from "../../src/lib/anatomy/vendor/iso-kit.mjs";
import * as G from "../../src/lib/anatomy/vendor/lathe.mjs";
import * as T from "../../src/lib/anatomy/vendor/tube.mjs";
import * as A from "../../src/lib/anatomy/vendor/audit.mjs";
import * as GL from "../../src/lib/anatomy/vendor/gl.mjs";
import * as TB from "../../src/lib/anatomy/vendor/turn-build.mjs";
import { LINE_ENDS } from "./line-ends.mjs";

// 1. Isometrische Projektion + Detail-Geometrie (iso-kit, lathe, tube)
const P = K.fitProjection(
  [[-60, -60, 0], [60, 60, 80]],
  1080,
  1920,
  { pad: 120, azimuth: 45, elevation: 30 },
);
const baseSlab = K.slabOf({ x: -40, y: -40, w: 80, d: 80, r: 6 }, 0, 10, P, 8, 1.0);
assert.ok(baseSlab.fill.length > 20, "slabOf.fill fehlt");
assert.equal(baseSlab.shades.length, 4, "4-Ton-Shading erwartet");
assert.ok(baseSlab.outline.length > 20, "slabOf.outline fehlt");

const knurlPath = K.knurl(0, 0, 14, 10, 26, 18, P);
assert.ok(knurlPath.length > 10, "knurl-Pfad fehlt");

const F = G.frameAlong([0, 0, 10], [0, 0, 1]);
const turned = G.lathe([[0, 12], [12, 16, 1], [28, 10, 1], [34, 10]], F, P);
assert.ok(turned.outline.length > 20, "lathe.outline fehlt");

const route = [[20, 0, 10], [20, 0, 34], [38, 0, 34], [38, 0, 10]];
const pieces = T.tubePieces(route, 2.5, P, { maxLength: 18 });
assert.ok(pieces.length >= 2, "tubePieces muss Rohr in tiefensortierbare Segmente teilen");
assert.ok(T.tubeSvg(pieces[0]).includes("tb-body"), "tubeSvg muss tb-body enthalten");

// 2. Automatische 3D-Geometrieprüfung (audit.mjs): Positiv- UND Negativtest!
const baseShape = A.slab({ x: -40, y: -40, w: 80, d: 80, r: 6 }, 0, 10, { name: "base", ground: true });
const cleanPipe = A.tube([[10, 0, 14], [10, 0, 40], [30, 0, 40], [30, 0, 14]], 2.0, { name: "cleanPipe" });
const cleanIssues = A.clearances([cleanPipe], [baseShape]);
assert.equal(cleanIssues.length, 0, `Sauberes Rohr darf keine Kollision melden, fand: ${JSON.stringify(cleanIssues)}`);

// Negativtest: Rohr durchbohrt bewusst einen massiven Block!
const blocker = A.box([16, -8, 22], [24, 8, 48], { name: "blocker" });
const badIssues = A.clearances([cleanPipe], [baseShape, blocker]);
assert.ok(badIssues.some((i) => i.kind === "through"), "Audit muss bewusste Durchdringung (kind='through') erkennen!");

// Depth-order / Recorder Test
const R = A.recorder(P);
R.put({ name: "base", shapes: [baseShape], at: [0, 0, 5], svg: K.solidSvg(baseSlab) });
R.put({ name: "pipe", shapes: [cleanPipe], at: [20, 0, 40], svg: T.tubeSvg(pieces[0]) });
const settled = A.settle(R, P);
assert.ok(settled && typeof settled === "object", "A.settle muss Ergebnis liefern");

// 3. 3D Turning & GJK Separation (turn-build.mjs)
const boxA = [[0,0,0],[10,0,0],[10,10,0],[0,10,0],[0,0,10],[10,0,10],[10,10,10],[0,10,10]];
const boxB = [[20,0,0],[30,0,0],[30,10,0],[20,10,0],[20,0,10],[30,0,10],[30,10,10],[20,10,10]];
const boxOverlap = [[5,0,0],[15,0,0],[15,10,0],[5,10,0],[5,0,10],[15,0,10],[15,10,10],[5,10,10]];
const sepFar = TB.separate(boxA, boxB);
assert.ok(sepFar && sepFar.margin > 0, `Getrennte konvexe Körper brauchen positiven Abstand, bekam: ${JSON.stringify(sepFar)}`);
const sepHit = TB.separate(boxA, boxOverlap);
assert.ok(sepHit && sepHit.margin < 0, `Überlappende konvexe Körper brauchen negativen Margin (Durchdringung), bekam: ${JSON.stringify(sepHit)}`);

// 4. WebGL ISO-Kamera & GLSL-Vertrag (gl.mjs)
const cam = GL.glCamera(P);
assert.ok(Number.isFinite(cam.k) && cam.k > 0, "glCamera.k muss positiv endlich sein");
assert.equal(cam.cam.length, 4, "glCamera.cam muss vec4 sein");
assert.ok(GL.GLSL_ISO.includes("vec3 onFloor") && GL.GLSL_ISO.includes("vec3 rayOf"), "GLSL_ISO Kernfunktionen fehlen");
assert.ok(GL.burst(0.2, 0.1, 0.5) > 0 && GL.burst(-0.1, 0.1, 0.5) === 0, "gl.burst Envelope fehlerhaft");

// 5. Line-End Visual Error Detector (line-ends.mjs)
assert.ok(typeof LINE_ENDS === "string" && LINE_ENDS.includes("lineEnds"), "LINE_ENDS Prüf-Script fehlt");

console.log("✅ Alle 5 Anatomy-Integrationsprüfungen bestanden (Iso/Lathe/Tube, Audit +/- Kollision, GJK/3D, WebGL-Kamera, Line-Ends).");
