import timeline from "./timeline.json";
import shotData from "./shots.json";

export type Cue = { id: string; text: string; start: number; end: number };
export const CUES = timeline.cues as Cue[];
export const DURATION = timeline.duration;
export const FPS = timeline.fps;
const byId = new Map(CUES.map((c) => [c.id, c]));
/** start / end time (s) of a narration line */
export const cs = (id: string) => byId.get(id)!.start;
export const ce = (id: string) => byId.get(id)!.end;

/** "musk3.end+0.35" → seconds. The picture is cut to the narration, never the other way round. */
export function resolveAt(expr: string): number {
  const m = /^(\w+)\.(start|end)([+-][\d.]+)?$/.exec(expr);
  if (!m) return Number(expr);
  const c = byId.get(m[1])!;
  return (m[2] === "start" ? c.start : c.end) + Number(m[3] ?? 0);
}

export type ShotDef = { id: string; kind: "still" | "three"; title: string; image?: string; start: number; end: number; index: number };
const snap = (t: number) => Math.round(t * FPS) / FPS;
export const SHOTS: ShotDef[] = (shotData.shots as any[]).map((s, i, all) => ({
  ...s, index: i,
  start: snap(resolveAt(s.at)),
  end: i + 1 < all.length ? snap(resolveAt(all[i + 1].at)) : DURATION,
}));
export const shot = (id: string) => SHOTS.find((s) => s.id === id)!;
