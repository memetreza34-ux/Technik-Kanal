/**
 * IsoWebGLLayer.tsx – Deterministische isometrische WebGL-Shader-Ebene für Remotion.
 *
 * Nutzt den exakten GLSL_ISO-Kameravertrag aus wheresryan22/anatomy/kit/gl.mjs
 * (MIT License, Copyright (c) 2026 Ryan; siehe THIRD_PARTY_LICENSES/ANATOMY-MIT.txt),
 * jedoch synchronisiert auf timeSeconds (= frame / fps) und mit preserveDrawingBuffer: true
 * für verlässliche Frame-Aufnahmen in Headless-Chromium / Remotion.
 */
import * as React from "react";
import type { Projection } from "./vendor/iso-kit";
import { GLSL_ISO, glCamera } from "./vendor/gl.mjs";

const VERTEX_SRC = "attribute vec2 p;void main(){gl_Position=vec4(p,0.,1.);}";

export interface IsoWebGLLayerProps {
  width: number;
  height: number;
  view: [number, number];
  projection: Projection;
  fragment: string;
  timeSeconds: number;
  uniforms?: Record<string, number | number[]>;
  blendMode?: React.CSSProperties["mixBlendMode"];
  style?: React.CSSProperties;
}

export function IsoWebGLLayer({
  width,
  height,
  view,
  projection,
  fragment,
  timeSeconds,
  uniforms = {},
  blendMode = "normal",
  style,
}: IsoWebGLLayerProps) {
  const canvasRef = React.useRef<HTMLCanvasElement | null>(null);
  const stateRef = React.useRef<{
    gl: WebGLRenderingContext;
    program: WebGLProgram;
    locs: Record<string, WebGLUniformLocation | null>;
  } | null>(null);

  React.useLayoutEffect(() => {
    const canvas = canvasRef.current;
    if (!canvas) return;
    const gl = canvas.getContext("webgl", {
      premultipliedAlpha: true,
      alpha: true,
      antialias: false,
      preserveDrawingBuffer: true,
    });
    if (!gl) return;

    const compile = (type: number, source: string) => {
      const sh = gl.createShader(type);
      if (!sh) return null;
      gl.shaderSource(sh, source);
      gl.compileShader(sh);
      if (!gl.getShaderParameter(sh, gl.COMPILE_STATUS)) {
        console.error("IsoWebGLLayer shader error:", gl.getShaderInfoLog(sh));
        return null;
      }
      return sh;
    };

    const vs = compile(gl.VERTEX_SHADER, VERTEX_SRC);
    const fs = compile(gl.FRAGMENT_SHADER, GLSL_ISO + fragment);
    if (!vs || !fs) return;
    const program = gl.createProgram();
    if (!program) return;
    gl.attachShader(program, vs);
    gl.attachShader(program, fs);
    gl.linkProgram(program);
    if (!gl.getProgramParameter(program, gl.LINK_STATUS)) {
      console.error("IsoWebGLLayer link error:", gl.getProgramInfoLog(program));
      return;
    }

    gl.useProgram(program);
    const buf = gl.createBuffer();
    gl.bindBuffer(gl.ARRAY_BUFFER, buf);
    gl.bufferData(gl.ARRAY_BUFFER, new Float32Array([-1, -1, 3, -1, -1, 3]), gl.STATIC_DRAW);
    const pos = gl.getAttribLocation(program, "p");
    gl.enableVertexAttribArray(pos);
    gl.vertexAttribPointer(pos, 2, gl.FLOAT, false, 0, 0);

    stateRef.current = { gl, program, locs: {} };
    return () => {
      stateRef.current = null;
      gl.deleteProgram(program);
      gl.deleteShader(vs);
      gl.deleteShader(fs);
      gl.deleteBuffer(buf);
    };
  }, [fragment]);

  React.useLayoutEffect(() => {
    const st = stateRef.current;
    const canvas = canvasRef.current;
    if (!st || !canvas) return;
    const { gl, program, locs } = st;
    gl.useProgram(program);
    gl.viewport(0, 0, canvas.width, canvas.height);

    const setU = (name: string, value: number | number[]) => {
      if (!(name in locs)) locs[name] = gl.getUniformLocation(program, name);
      const loc = locs[name];
      if (!loc) return;
      if (typeof value === "number") gl.uniform1f(loc, value);
      else if (value.length === 2) gl.uniform2f(loc, value[0], value[1]);
      else if (value.length === 3) gl.uniform3f(loc, value[0], value[1], value[2]);
      else if (value.length === 4) gl.uniform4f(loc, value[0], value[1], value[2], value[3]);
    };

    const cam = glCamera(projection);
    setU("uCanvas", [canvas.width, canvas.height]);
    setU("uView", view);
    setU("uOrigin", cam.origin);
    setU("uK", cam.k);
    setU("uCam", cam.cam);
    setU("uTime", timeSeconds);
    for (const [k, v] of Object.entries(uniforms)) setU(k, v);

    gl.drawArrays(gl.TRIANGLES, 0, 3);
  }, [width, height, view, projection, timeSeconds, uniforms]);

  return (
    <canvas
      ref={canvasRef}
      width={width}
      height={height}
      style={{
        position: "absolute",
        inset: 0,
        width: "100%",
        height: "100%",
        pointerEvents: "none",
        mixBlendMode: blendMode,
        ...style,
      }}
    />
  );
}
