/**
 * IsoCanvas.tsx – Kartenlose, deterministische React/Remotion-Zeichenkomponenten für Wisonaut.
 *
 * Abgeleitet von wheresryan22/anatomy/kit/react/draw.tsx
 * (MIT License, Copyright (c) 2026 Ryan; siehe THIRD_PARTY_LICENSES/ANATOMY-MIT.txt).
 * Bewusst OHNE Plate-Webseitenkarten, Bedienelemente, Messanzeigen oder IntersectionObserver.
 */
import * as React from "react";
import { pathOf, type Flat, type LineTone, type SolidPaths, type Tone } from "./vendor/iso-kit";
import "./iso-video.css";

const tenth = (value: number) => Math.round(value * 10) / 10;

export interface IsoCanvasProps {
  width: number;
  height: number;
  theme?: "dark" | "light";
  transparent?: boolean;
  className?: string;
  style?: React.CSSProperties;
  children: React.ReactNode;
}

export function IsoCanvas({
  width,
  height,
  theme = "dark",
  transparent = true,
  className,
  style,
  children,
}: IsoCanvasProps) {
  return (
    <div
      className={className ? `iso-video ${className}` : "iso-video"}
      data-theme={theme === "light" ? "light" : undefined}
      style={{
        position: "relative",
        width: "100%",
        height: "100%",
        background: transparent ? "transparent" : "var(--anatomy-paper)",
        ...style,
      }}
    >
      <svg className="iso-svg" viewBox={`0 0 ${width} ${height}`} focusable="false">
        {children}
      </svg>
    </div>
  );
}

export interface SolidProps {
  paths: SolidPaths;
  tone?: Tone;
  crease?: Tone | "none";
  halo?: boolean;
  lit?: boolean;
  flat?: boolean;
  className?: string;
  inner?: React.ReactNode;
  children?: React.ReactNode;
}

export function Solid({
  paths,
  tone = "hi",
  crease = "faint",
  halo = false,
  lit = false,
  flat = false,
  className,
  inner,
  children,
}: SolidProps) {
  return (
    <g
      className={className ? `iso-solid ${className}` : "iso-solid"}
      data-lit={lit ? "" : undefined}
      data-seamless={paths.seamless ? "" : undefined}
    >
      {halo ? <path className="iso-halo" d={paths.fill} /> : null}
      <path className="iso-fill" d={paths.fill} />
      {flat
        ? null
        : paths.shades.map((d, shade) =>
            d ? <path key={shade} className="iso-shade" data-shade={shade} d={d} /> : null,
          )}
      {flat ? null : <path className="iso-top" d={paths.top} />}
      {crease === "none" || !paths.crease ? null : (
        <path className="iso-line iso-crease" data-tone={crease} d={paths.crease} />
      )}
      {crease === "none" || !paths.bevel ? null : (
        <path className="iso-line iso-bevel" data-tone={crease} d={paths.bevel} />
      )}
      {inner}
      <path className="iso-line iso-edge" data-tone={tone} d={paths.outline} />
      {children}
    </g>
  );
}

export interface LineProps {
  d: string;
  tone?: LineTone;
  dotted?: boolean;
  dashed?: boolean;
  flowOffset?: number;
  className?: string;
  free?: boolean | "start" | "end";
}

export function Line({ d, tone = "lo", dotted = false, dashed = false, flowOffset, className, free }: LineProps) {
  if (!d) return null;
  const isFlow = flowOffset !== undefined;
  return (
    <path
      className={className ? `iso-line ${className}` : "iso-line"}
      data-tone={tone}
      data-dotted={dotted ? "" : undefined}
      data-dashed={dashed ? "" : undefined}
      data-flow={isFlow ? "" : undefined}
      data-free={free === true ? "" : free || undefined}
      strokeDashoffset={isFlow ? tenth(flowOffset) : undefined}
      d={d}
    />
  );
}

export interface WireProps {
  from: Flat;
  to: Flat;
  via?: Flat[];
  tone?: LineTone;
  dotted?: boolean;
  dashed?: boolean;
  flowOffset?: number;
  ends?: "both" | "from" | "to" | "none";
  size?: number;
}

export function Wire({
  from,
  to,
  via = [],
  tone = "lo",
  dotted = false,
  dashed = false,
  flowOffset,
  ends = "both",
  size = 1.2,
}: WireProps) {
  return (
    <g className="iso-wire" data-tone={tone}>
      <Line d={pathOf([from, ...via, to])} tone={tone} dotted={dotted} dashed={dashed} flowOffset={flowOffset} />
      {ends === "both" || ends === "from" ? (
        <circle className="iso-wire-end" cx={tenth(from[0])} cy={tenth(from[1])} r={size} />
      ) : null}
      {ends === "both" || ends === "to" ? (
        <circle className="iso-wire-end" cx={tenth(to[0])} cy={tenth(to[1])} r={size} />
      ) : null}
    </g>
  );
}

export function Dots({
  points,
  size = 0.5,
  tone = "mid",
}: {
  points: Array<Flat | [number, number, number]>;
  size?: number;
  tone?: Tone;
}) {
  return (
    <g className="iso-dots" data-tone={tone}>
      {points.map(([x, y, alpha], index) => (
        <circle
          key={index}
          cx={tenth(x)}
          cy={tenth(y)}
          r={size}
          fillOpacity={alpha !== undefined && alpha < 1 ? Math.max(0, alpha) : undefined}
        />
      ))}
    </g>
  );
}

export function FaceText({
  transform,
  children,
  size = 3,
  tone = "mid",
  anchor = "start",
}: {
  transform: string;
  children: React.ReactNode;
  size?: number;
  tone?: Tone;
  anchor?: "start" | "middle" | "end";
}) {
  return (
    <text className="iso-face-text" data-tone={tone} transform={transform} fontSize={size} textAnchor={anchor}>
      {children}
    </text>
  );
}
