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
  /** seconds into the shot at which the subject blinks (needs look.eyeA / eyeB) */
  blinks?: number[];
  /** breathing speed, rad/s (look.breath sets the depth) */
  breathRate?: number;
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
  dust: P({ count: 320, vel: [0.01, 0.025, 0], size: 1.4, alpha: 0.55, color: [1, 0.78, 0.45], twinkle: 0.6, wander: 0.2, zNear: 1.2, zFar: 8 }),
  ash: P({ count: 260, vel: [0.05, -0.18, 0], size: 1.6, alpha: 0.45, color: [0.75, 0.6, 0.5], twinkle: 0.2, wander: 0.3, zNear: 1.5, zFar: 8 }),
  shards: P({ count: 160, vel: [0, 0.35, 0], size: 2.2, alpha: 0.8, color: [1, 0.85, 0.55], twinkle: 0.9, wander: 0.6, zNear: 1.2, zFar: 7 }),
  stardust: P({ count: 220, vel: [0.01, 0.01, 0], size: 1.2, alpha: 0.5, color: [0.85, 0.9, 1], twinkle: 1, wander: 0.15, zNear: 2, zFar: 10 }),
};

const GOLD: [number, number, number] = [1.0, 0.72, 0.36];
/** seconds into the crack shot at which the shell bursts: on "open" (crack1.end - 0.3), the shot starts at crack1.start - 0.3 */
const BURST = 1.78;
const MOON: [number, number, number] = [0.7, 0.85, 1.0];

/**
 * The shot list, as a director would mark it up. UV positions (rayPos, glowPos) are in frame space:
 * (0,0) bottom-left, (1,1) top-right, and are placed against the selected keyframes.
 */
export const DIRECTION: Record<string, Dir> = {
  // Before anything: an egg in the dark. Fade up from black; the slowest push in the film.
  hook: { a: { z: -0.1, zoom: 1.08 }, b: { z: 0.9, y: 0.02, zoom: 1.08 }, ease: "lin", hand: 0.1,
    look: { focus: 0.7, aperture: 0.004, glowPos: [0.48, 0.39], glowR: 0.08, glowColor: GOLD }, air: AIR.dust,
    live: (u, lt) => ({ glow: 0.1 + 0.05 * Math.sin(lt * 2.2) }),
    post: (p, u, lt, dur) => { p.fade = Math.max(1 - Math.min(1, Math.max(0, (lt - 0.2) / 2)), Math.min(1, Math.max(0, (lt - dur + 0.3) / 0.3)) * 0.9); p.vignette = 0.75; } },
  // Here's how China tells it. Drift past the egg through the mist.
  egg_void: { a: { x: -0.12, z: 0.1, roll: -0.03, zoom: 1.12 }, b: { x: 0.12, z: 0.6, roll: 0.02, zoom: 1.12 }, ease: "lin", hand: 0.15,
    look: { focus: 0.7, aperture: 0.004, skyDrift: 1 }, air: AIR.dust },
  // A giant asleep inside. Very slow push; the light inside breathes.
  egg_inside: { a: { z: 0, zoom: 1.08 }, b: { z: 0.6, zoom: 1.08 }, ease: "out", hand: 0.1,
    look: { focus: 0.7, aperture: 0.003 }, air: AIR.dust,
    live: (u, lt) => ({ exposure: 0.95 + 0.06 * Math.sin(lt * 1.6) }) },
  // Eighteen thousand years. Locked off, dust settling on him.
  sleep_face: { a: { z: 0.2, zoom: 1.06 }, b: { z: 0.5, zoom: 1.06 }, ease: "lin", hand: 0.05,
    look: { focus: 0.8, aperture: 0.004 }, air: AIR.dust },
  // His name was Pangu. The eye opens; push in hard.
  eye_open: { a: { z: 0, zoom: 1.06 }, b: { z: 0.8, zoom: 1.06 }, ease: "in", hand: 0.1,
    look: { focus: 0.8, aperture: 0.003 }, air: AIR.dust },
  // He cracks it open. Hairlines while he speaks, then on "open" the light bursts and the frame shakes.
  crack: { a: { z: 0.15, zoom: 1.12 }, b: { z: 0.7, zoom: 1.12 }, ease: "in", hand: 0.3,
    look: { focus: 0.7, aperture: 0.003, glowPos: [0.53, 0.41], glowR: 0.16, glowColor: GOLD, rayPos: [0.53, 0.42], rayColor: GOLD }, air: AIR.shards,
    live: (u, lt) => { const b = Math.max(0, lt - BURST); const k = Math.min(1, b / 0.25);
      return { glow: 0.05 + 0.04 * Math.min(1, lt / BURST) + 0.3 * k * Math.exp(-b * 1.2), ray: 0.9 * k, exposure: 0.92 + 0.3 * k * Math.exp(-b * 1.5) + (b > 0 ? 0.05 * Math.sin(lt * 23) * Math.exp(-b * 2) : 0) }; },
    post: (p, u, lt) => { const b = lt - BURST; p.flash = b > 0 ? 0.55 * Math.exp(-b * 4) : 0; } },
  // The light rises: tilt up with it.
  sky_rise: { a: { y: -0.1, tilt: -0.05, zoom: 1.12 }, b: { y: 0.15, tilt: 0.06, zoom: 1.12 }, ease: "io",
    look: { ray: 0.6, rayPos: [0.5, 1.05], rayColor: GOLD, skyDrift: 1 }, air: AIR.motes },
  // The heavy sinks: crane down with it.
  earth_sink: { a: { y: 0.15, z: 0, zoom: 1.12 }, b: { y: -0.15, z: 0.5, zoom: 1.12 }, ease: "io", hand: 0.3,
    look: { focus: 0.6, aperture: 0.003 }, air: AIR.ash },
  // He holds them apart. Low angle, pushing up toward him.
  push: { a: { y: -0.1, z: 0, tilt: -0.02, zoom: 1.12 }, b: { y: 0.05, z: 0.6, tilt: 0.03, zoom: 1.12 }, ease: "out", hand: 0.25,
    look: { ray: 0.7, rayPos: [0.5, 1.0], rayColor: GOLD, skyDrift: 1 }, air: AIR.ash },
  // And pushed. The hands, straining; the camera strains with them.
  push_hands: { a: { z: 0.3, zoom: 1.1 }, b: { z: 0.6, y: 0.04, zoom: 1.1 }, ease: "lin", hand: 0.6,
    look: { focus: 0.75, aperture: 0.003, ray: 0.5, rayPos: [0.5, 1.0], rayColor: GOLD }, air: AIR.ash },
  // Ten feet a day. Crane up the length of him.
  grow: { a: { y: -0.2, z: 0.2, tilt: -0.03, zoom: 1.16 }, b: { y: 0.2, z: 0.0, tilt: 0.04, zoom: 1.16 }, ease: "io",
    look: { skyDrift: 1 }, air: AIR.mist },
  // Eighteen thousand more. Close and still; he is old now.
  aged: { a: { z: 0.1, zoom: 1.06 }, b: { z: 0.45, zoom: 1.06 }, ease: "lin", hand: 0.3,
    look: { focus: 0.8, aperture: 0.004 }, air: AIR.ash },
  // He lies down. Aerial, sinking slowly toward him.
  lay_down: { a: { z: -0.1, y: 0.06, zoom: 1.12 }, b: { z: 0.4, y: -0.04, zoom: 1.12 }, ease: "out",
    look: { skyDrift: 1 }, air: AIR.mist },
  // And he died. Locked off.
  die: { a: { z: 0.2, zoom: 1.06 }, b: { z: 0.35, zoom: 1.06 }, ease: "lin", hand: 0.05,
    look: { focus: 0.8, aperture: 0.004 }, air: AIR.mist,
    post: (p, u) => { p.saturation = 1 - 0.3 * u; p.fade = Math.max(0, (u - 0.75) / 0.25) * 0.7; } },
  // The held silence. The land is his body; nothing moves but mist.
  silence: { a: { z: 0.1, zoom: 1.08 }, b: { z: 0.3, zoom: 1.08 }, ease: "lin", hand: 0.05,
    look: { skyDrift: 0.5 }, air: AIR.mist,
    post: (p, u, lt) => { p.saturation = 0.8; p.vignette = 0.8; p.fade = Math.max(0, 1 - lt / 0.6) * 0.9; } },
  wind: { a: { x: -0.12, z: 0.2, zoom: 1.12 }, b: { x: 0.14, z: 0.4, zoom: 1.12 }, ease: "lin", hand: 0.3,
    look: { skyDrift: 1 }, air: AIR.pollen },
  thunder: { a: { z: 0, zoom: 1.1 }, b: { z: 0.5, zoom: 1.1 }, ease: "out", hand: 0.4,
    look: { skyDrift: 1 }, air: AIR.rain,
    live: (u, lt) => ({ exposure: 1 + 0.35 * Math.max(0, Math.sin(lt * 9) * Math.sin(lt * 3.1) - 0.4) }) },
  // His eyes, the sun and the moon: the keyframe has the moon; the setting sun is laid in at the left horizon.
  sun_moon: { a: { x: -0.1, z: 0.1, zoom: 1.1 }, b: { x: 0.1, z: 0.4, zoom: 1.1 }, ease: "lin",
    look: { skyDrift: 1, glowPos: [0.06, 0.805], glowR: 0.08, glow: 0.32, glowColor: [1.0, 0.55, 0.22], ray: 0.3, rayPos: [0.06, 0.805], rayColor: [1.0, 0.6, 0.3] }, air: AIR.mist },
  // His hair, the stars. Tilt up into them.
  stars: { a: { y: -0.12, tilt: -0.03, zoom: 1.12 }, b: { y: 0.12, tilt: 0.05, zoom: 1.12 }, ease: "io",
    look: { skyDrift: 1 }, air: AIR.stardust },
  duck: { a: { z: 0.1, x: -0.06, zoom: 1.1 }, b: { z: 0.6, x: 0.05, zoom: 1.1 }, ease: "out", hand: 0.2,
    look: { water: 1, sparkle: 0.3, focus: 0.75, aperture: 0.005 }, air: AIR.mist },
  yolk: { a: { z: 0.1, zoom: 1.08 }, b: { z: 0.7, zoom: 1.08 }, ease: "out",
    look: { water: 1, sparkle: 0.5, focus: 0.75, aperture: 0.004 }, air: AIR.motes },
  gold_egg: { a: { z: 0, y: 0.04, zoom: 1.08 }, b: { z: 0.6, y: -0.02, zoom: 1.08 }, ease: "out",
    look: { water: 1, sparkle: 0.6, focus: 0.75, aperture: 0.004 }, air: AIR.stardust },
  split: { a: { z: 0.1, zoom: 1.1 }, b: { z: 0.7, zoom: 1.1 }, ease: "out",
    look: { focus: 0.7, aperture: 0.003, glowPos: [0.5, 0.43], glowR: 0.12, glowColor: GOLD, rayPos: [0.5, 0.43], rayColor: GOLD }, air: AIR.shards,
    live: (u, lt) => ({ glow: 0.08 + 0.1 * u, ray: 0.3 + 0.3 * u }) },
  // So tonight, when you look up. Settle in beside her; the sky takes over.
  look_up: { a: { z: 0, y: 0.06, zoom: 1.1 }, b: { z: 0.5, y: 0.12, tilt: 0.04, zoom: 1.1 }, ease: "io",
    look: { skyDrift: 1, focus: 0.5, aperture: 0.003 }, air: AIR.stardust },
};
