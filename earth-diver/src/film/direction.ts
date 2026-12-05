import { Move, Look, ParticleLook, noParticles } from "./stillstage";
import { Post } from "./engine";

/** How one photoreal keyframe is shot: the camera move, where focus sits, what the light and air are doing. */
export type Dir = {
  a: Partial<Move>; b: Partial<Move>;
  /** hand-held energy, 0..1 */
  hand?: number;
  look?: Partial<Look>;
  /** per-frame overrides: u = 0..1 through the shot, lt = seconds into it */
  live?: (u: number, lt: number, dur: number) => Partial<Look>;
  air?: Partial<ParticleLook>;
  post?: (p: Post, u: number, lt: number, dur: number) => void;
  /** ease on the move: "out" settles, "in" accelerates, "io" both, "lin" constant */
  ease?: "out" | "in" | "io" | "lin";
};

const P = (o: Partial<ParticleLook>): ParticleLook => ({ ...noParticles(), ...o });
export const AIR = {
  mist: P({ count: 160, vel: [0.12, 0.01, 0], size: 9, alpha: 0.05, color: [0.6, 0.75, 0.9], wander: 0.5, zNear: 2.5, zFar: 9 }),
  motes: P({ count: 260, vel: [0.03, 0.05, 0], size: 1.5, alpha: 0.5, color: [1, 0.9, 0.7], twinkle: 0.8, wander: 0.25, zNear: 1.5, zFar: 8 }),
  spray: P({ count: 240, vel: [0.25, -0.5, 0], size: 1.3, alpha: 0.35, color: [0.8, 0.9, 1], twinkle: 0.6, wander: 0.15, zNear: 1.5, zFar: 7 }),
  snow: P({ count: 420, vel: [0.02, 0.1, 0], size: 1.8, alpha: 0.38, color: [0.6, 0.85, 0.95], twinkle: 0.3, wander: 0.2, zNear: 1.2, zFar: 9 }),
  bubbles: P({ count: 90, vel: [0, 0.9, 0], size: 3.2, alpha: 0.5, color: [0.7, 0.9, 1], ring: 1, wander: 0.12, zNear: 1.5, zFar: 6 }),
  embers: P({ count: 200, vel: [0.08, 0.5, 0], size: 1.6, alpha: 0.8, color: [1, 0.45, 0.12], twinkle: 0.7, wander: 0.3, zNear: 1.5, zFar: 8 }),
  pollen: P({ count: 300, vel: [0.06, 0.08, 0], size: 1.7, alpha: 0.6, color: [1, 0.85, 0.5], twinkle: 0.7, wander: 0.35, zNear: 1.5, zFar: 9 }),
  rain: P({ count: 300, vel: [0.1, -3.2, 0], size: 1.2, alpha: 0.3, color: [0.7, 0.9, 0.8], wander: 0.02, zNear: 1.5, zFar: 7 }),
  feathers: P({ count: 60, vel: [0.3, -0.25, 0], size: 4.5, alpha: 0.35, color: [0.9, 0.93, 1], wander: 0.5, zNear: 1.5, zFar: 6 }),
};

const GOLD: [number, number, number] = [1.0, 0.72, 0.36];
const MOON: [number, number, number] = [0.7, 0.85, 1.0];

/**
 * The shot list, as a director would mark it up. UV positions (rayPos, glowPos) are in frame space:
 * (0,0) bottom-left, (1,1) top-right, and are placed against the selected keyframes.
 */
export const DIRECTION: Record<string, Dir> = {
  // The sky tears open. Slow push toward the light; the shafts breathe.
  sky_hole: { a: { z: 0, y: -0.05, zoom: 1.06 }, b: { z: 0.9, y: 0.08, tilt: 0.02, zoom: 1.06 }, ease: "out",
    look: { water: 1, sparkle: 0.7, ray: 0.9, rayPos: [0.5, 0.62], rayColor: GOLD, skyDrift: 1 }, air: AIR.mist,
    live: (u) => ({ ray: 0.35 + 0.9 * u, glow: 0.25 * u, glowPos: [0.5, 0.62], glowR: 0.16, glowColor: GOLD, exposure: 0.8 + 0.3 * u }) },
  // She falls. Camera drops with her and rolls: weightless.
  sky_fall: { a: { y: 0.22, z: 0.2, roll: -0.05, zoom: 1.14 }, b: { y: -0.16, z: 0.7, roll: 0.04, zoom: 1.14 }, ease: "lin", hand: 0.5,
    look: { ray: 0.8, rayPos: [0.5, 0.62], rayColor: GOLD, focus: 0.75, aperture: 0.004, skyDrift: 1 }, air: AIR.motes },
  // Top shot: nothing below her but water. A slow corkscrew sells the height.
  sky_ocean: { a: { z: -0.2, roll: -0.16, zoom: 1.28 }, b: { z: 0.9, roll: 0.14, zoom: 1.28 }, ease: "in", hand: 0.3,
    look: { water: 1, sparkle: 0.5, near: 5, far: 14 }, air: AIR.spray },
  // Caught. Track with the birds; wings and feathers pass the lens.
  birds_catch: { a: { x: -0.22, y: -0.05, z: 0.1, zoom: 1.16 }, b: { x: 0.2, y: 0.06, z: 0.4, zoom: 1.16 }, ease: "lin", hand: 0.6,
    look: { focus: 0.7, aperture: 0.003, skyDrift: 0.6 }, air: AIR.feathers },
  // The turtle. Crane up to reveal the scale.
  turtle_set: { a: { y: -0.22, z: 0.5, tilt: 0.03, zoom: 1.12 }, b: { y: 0.16, z: -0.1, tilt: -0.03, zoom: 1.12 }, ease: "out",
    look: { water: 1, sparkle: 0.7, bob: 0.6 }, air: AIR.mist },
  // She needs land. Push past her shoulder to the empty horizon; focus follows from her to the water.
  needs_land: { a: { x: -0.08, z: 0, zoom: 1.1 }, b: { x: 0.08, z: 0.8, zoom: 1.1 }, ease: "out",
    look: { water: 1, sparkle: 0.6, aperture: 0.004 }, air: AIR.mist,
    live: (u) => ({ focus: 0.85 - 0.6 * u }) },
  animals: { a: { x: -0.18, z: 0.2, zoom: 1.12 }, b: { x: 0.18, z: 0.5, zoom: 1.12 }, ease: "lin", hand: 0.35,
    look: { water: 1, sparkle: 0.5, bob: 1, focus: 0.7, aperture: 0.003 }, air: AIR.mist },
  // Down. Camera plunges with the otter.
  otter_dive: { a: { y: 0.3, z: 0, tilt: -0.05, zoom: 1.18 }, b: { y: -0.25, z: 0.8, tilt: 0.05, zoom: 1.18 }, ease: "in", hand: 0.5,
    look: { wobble: 1, ray: 0.8, rayPos: [0.5, 1.15], rayColor: MOON }, air: AIR.bubbles,
    post: (p, u) => { p.exposure = 1.1 - 0.35 * u; } },
  otter_empty: { a: { z: 0.5, y: 0.06, zoom: 1.1 }, b: { z: 0.1, y: -0.05, zoom: 1.1 }, ease: "out", hand: 0.5,
    look: { water: 1, sparkle: 0.4, bob: 1.2, focus: 0.8, aperture: 0.004 }, air: AIR.spray },
  beaver_dive: { a: { y: 0.2, z: 0.3, roll: 0.05, zoom: 1.18 }, b: { y: -0.3, z: 0.9, roll: -0.03, zoom: 1.18 }, ease: "in", hand: 0.5,
    look: { wobble: 1, ray: 0.9, rayPos: [0.5, 1.1], rayColor: MOON }, air: AIR.bubbles,
    post: (p, u) => { p.exposure = 1.1 - 0.4 * u; } },
  beaver_empty: { a: { z: 0.3, x: 0.06, zoom: 1.1 }, b: { z: 0.0, x: -0.04, zoom: 1.1 }, ease: "out", hand: 0.3,
    look: { water: 1, sparkle: 0.4, bob: 1.2, focus: 0.8, aperture: 0.004 }, air: AIR.mist },
  // The strongest fail. Rack focus from the defeated backs in the foreground to the small one behind them.
  all_fail: { a: { x: 0.12, z: 0, zoom: 1.1 }, b: { x: -0.06, z: 0.9, zoom: 1.1 }, ease: "io",
    look: { water: 1, sparkle: 0.4, bob: 0.8, aperture: 0.007 }, air: AIR.mist,
    live: (u) => ({ focus: 0.95 - 0.45 * Math.min(1, Math.max(0, (u - 0.15) / 0.45)) }) },
  // The muskrat goes. Slow push into his eyes.
  muskrat_goes: { a: { z: 0, zoom: 1.08 }, b: { z: 0.75, y: 0.03, zoom: 1.08 }, ease: "out", hand: 0.25,
    look: { water: 1, sparkle: 0.5, bob: 0.7, focus: 0.75, aperture: 0.005 }, air: AIR.mist },
  // Into the dark. The camera follows, then stops and lets him go; the light gives out.
  muskrat_deep: { a: { z: 0, roll: -0.05, zoom: 1.16 }, b: { z: 1.2, roll: 0.05, zoom: 1.16 }, ease: "out",
    look: { wobble: 1, ray: 0.7, rayPos: [0.5, 1.2], rayColor: MOON }, air: AIR.snow,
    live: (u) => ({ exposure: 1.05 - 0.75 * u * u, ray: 0.7 * (1 - u) }),
    post: (p, u) => { p.vignette = 0.6 + 0.6 * u; } },
  // Gone so long. Locked off. Nothing moves but the water going still.
  gone_long: { a: { z: 0.25, zoom: 1.08 }, b: { z: 0.4, zoom: 1.08 }, ease: "lin",
    look: { sparkle: 0.3 }, air: AIR.mist,
    live: (u) => ({ water: 1 - 0.8 * u, exposure: 1 - 0.3 * u * u }),
    post: (p, u) => { p.saturation = 1 - 0.35 * u; p.fade = Math.max(0, (u - 0.8) / 0.2) * 0.85; } },
  // He floats back up. Very slow drift down toward him; one shaft of light finds him.
  floats_up: { a: { z: -0.3, y: 0.1, roll: 0.03, zoom: 1.12 }, b: { z: 0.45, y: 0, roll: -0.02, zoom: 1.12 }, ease: "out",
    look: { water: 0.6, sparkle: 0.4, bob: 0.9, focus: 0.7, aperture: 0.004 }, air: AIR.mist,
    live: (u) => ({ exposure: 0.45 + 0.6 * Math.min(1, u * 2.2) }),
    post: (p, u, lt) => { p.fade = Math.max(0, 1 - lt / 0.9); p.saturation = 0.7 + 0.3 * u; } },
  // A pinch of mud. Macro push-in; the gold comes up from nothing.
  paw_mud: { a: { z: 0, x: -0.05, zoom: 1.08 }, b: { z: 0.95, x: 0.03, zoom: 1.08 }, ease: "out",
    look: { focus: 0.8, aperture: 0.006, glowPos: [0.5, 0.5], glowR: 0.13, glowColor: GOLD }, air: AIR.motes,
    live: (u, lt) => ({ glow: 0.55 * Math.min(1, Math.max(0, (u - 0.3) / 0.4)) * (1 + 0.12 * Math.sin(lt * 5)), exposure: 0.8 + 0.3 * u, ray: 0.5 * u, rayPos: [0.5, 0.5], rayColor: GOLD }) },
  spread: { a: { z: 0.2, x: 0.08, zoom: 1.1 }, b: { z: 0.7, x: -0.06, zoom: 1.1 }, ease: "out", hand: 0.3,
    look: { focus: 0.75, aperture: 0.004, glowPos: [0.5, 0.45], glowR: 0.16, glowColor: GOLD }, air: AIR.motes,
    live: (u, lt) => ({ glow: 0.3 + 0.3 * u + 0.05 * Math.sin(lt * 6) }) },
  // It grows. Low glide over new ground; night gives way.
  grows_1: { a: { z: 0, y: -0.06, x: -0.15, zoom: 1.14 }, b: { z: 0.9, y: 0.05, x: 0.15, zoom: 1.14 }, ease: "lin",
    look: { focus: 0.6, aperture: 0.005, ray: 0.6, rayPos: [0.85, 0.95], rayColor: GOLD }, air: AIR.pollen,
    live: (u) => ({ exposure: 0.75 + 0.35 * u }) },
  // And grows. Spiral up and away.
  grows_2: { a: { z: 0.9, roll: -0.1, y: -0.1, zoom: 1.24 }, b: { z: -0.2, roll: 0.06, y: 0.1, zoom: 1.24 }, ease: "lin",
    look: { water: 0.8, sparkle: 0.6, ray: 0.7, rayPos: [0.5, 0.8], rayColor: GOLD, skyDrift: 1 }, air: AIR.pollen },
  // The ground you're standing on. Glide forward, then settle onto the grass at our feet.
  ground: { a: { z: 0, y: 0.14, tilt: 0.03, zoom: 1.12 }, b: { z: 1.1, y: -0.12, tilt: -0.035, zoom: 1.12 }, ease: "io",
    look: { ray: 0.8, rayPos: [0.5, 0.72], rayColor: GOLD, skyDrift: 1, aperture: 0.003 }, air: AIR.pollen,
    live: (u) => ({ focus: 0.2 + 0.7 * u, exposure: 0.95 + 0.12 * u }),
    post: (p) => { p.bloom = 0.75; } },
  // Three tellings, three worlds. Each is a quick push with its own air.
  alt_duck: { a: { z: 0.1, x: -0.06, zoom: 1.1 }, b: { z: 0.6, x: 0.05, zoom: 1.1 }, ease: "out", hand: 0.3,
    look: { water: 1, sparkle: 0.3, bob: 1, focus: 0.75, aperture: 0.005 }, air: AIR.mist },
  alt_leech: { a: { z: 0.1, y: -0.05, zoom: 1.1 }, b: { z: 0.7, y: 0.04, zoom: 1.1 }, ease: "out",
    look: { water: 0.8, focus: 0.75, aperture: 0.006, ray: 0.5, rayPos: [0.6, 1.1], rayColor: [0.7, 1.0, 0.5] }, air: AIR.rain },
  alt_devil: { a: { z: 0, y: -0.06, zoom: 1.1 }, b: { z: 0.85, y: 0.04, zoom: 1.1 }, ease: "out", hand: 0.4,
    look: { water: 0.8, focus: 0.75, aperture: 0.003 }, air: AIR.embers,
    live: (u, lt) => ({ exposure: 1 + 0.08 * Math.sin(lt * 17) * Math.sin(lt * 5.3) }) },
  // The ending never changes. Gentle push; warm light through fur.
  end_muskrat: { a: { z: 0, x: 0.06, zoom: 1.08 }, b: { z: 0.6, x: -0.03, zoom: 1.08 }, ease: "out",
    look: { water: 0.8, sparkle: 0.6, focus: 0.75, aperture: 0.005, ray: 0.5, rayPos: [0.5, 0.75], rayColor: GOLD }, air: AIR.pollen },
};
