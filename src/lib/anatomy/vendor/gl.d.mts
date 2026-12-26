import type { Projection } from "./iso-kit";

export const GLSL_ISO: string;
export const GLSL_TURN: string;
export function glslPose(name: string, prefix?: string): string;
export function glCamera(projection: Projection): {
  origin: [number, number];
  k: number;
  cam: [number, number, number, number];
};
export function smooth(a: number, b: number, x: number): number;
export function burst(age: number, rise: number, fall: number): number;
export function settle(
  state: { x: number; v: number },
  target: number,
  dt: number,
  seconds: number,
  calm?: boolean,
): boolean;
