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

const FIRE: [number, number, number] = [1.0, 0.55, 0.22];
const SUN: [number, number, number] = [1.0, 0.78, 0.5];
const COLD: [number, number, number] = [0.75, 0.85, 1.0];
/** a flame's unsteady light: two incommensurate wobbles and a little noise */
const flicker = (lt: number, k = 1) => 1 + k * (0.05 * Math.sin(lt * 9.1) + 0.035 * Math.sin(lt * 23.7 + 1.3) + 0.02 * Math.sin(lt * 41.9 + 0.4));
const fadeIn = (lt: number, d: number) => Math.max(0, 1 - lt / d);

/**
 * The shot list, as a director would mark it up. UV positions (rayPos, glowPos) are in frame space:
 * (0,0) bottom-left, (1,1) top-right, placed against the Google Flow frames.
 * Rain and lightning are set per shot in src/shots.json, so the mix can hear them too.
 */
export const DIRECTION: Record<string, Dir> = {
  // Nearly four thousand years ago… Up out of black; a low light rakes across the wedges.
  tablet: { a: { z: 0.0, x: -0.04, zoom: 1.08 }, b: { z: 0.55, x: 0.03, zoom: 1.08 }, ease: "lin", hand: 0.06,
    look: { focus: 0.75, aperture: 0.004, glowR: 0.22, glowColor: [1.0, 0.7, 0.42] }, air: AIR.dust,
    live: (u) => ({ glow: 0.08, glowPos: [-0.1 + 0.5 * u, 0.62] }),
    post: (p, u, lt) => { p.fade = fadeIn(lt - 0.15, 1.4); p.vignette = 0.7; } },
  // The whole world drowned. One man built a boat. The sea heaves under a slow push toward the boat.
  hook_sea: { a: { z: 0.0, roll: -0.025, zoom: 1.1 }, b: { z: 0.75, y: -0.03, roll: 0.02, zoom: 1.1 }, ease: "io", hand: 0.4,
    look: { water: 1, focus: 0.5, skyDrift: 1, bob: 0.6 }, air: AIR.spray },
  // the globe is in film.ts
  // Here's the oldest version, from Mesopotamia. Dusk over Shuruppak: a slow descent toward the river.
  city: { a: { y: 0.1, tilt: -0.04, z: 0.0, zoom: 1.1 }, b: { y: -0.06, tilt: 0.0, z: 0.45, zoom: 1.1 }, ease: "out", hand: 0.08,
    look: { water: 0.5, skyDrift: 1, focus: 0.45 }, air: AIR.motes },
  // The gods were tired of us. Tilt up from the burning city into the storm, where they sit.
  gods: { a: { y: -0.16, tilt: -0.06, zoom: 1.12 }, b: { y: 0.12, tilt: 0.05, zoom: 1.12 }, ease: "io", hand: 0.12,
    look: { skyDrift: 1, glowPos: [0.5, 0.12], glowR: 0.18, glowColor: FIRE, focus: 0.5 }, air: AIR.embers,
    live: (u, lt) => ({ glow: 0.14 * flicker(lt, 2) }) },
  // Too many. Too loud. Into the crowd, hand-held.
  crowd: { a: { z: 0.0, x: 0.04, zoom: 1.1 }, b: { z: 0.5, x: -0.04, zoom: 1.1 }, ease: "lin", hand: 0.45,
    look: { focus: 0.7, aperture: 0.004 }, air: AIR.dust },
  // So they agreed to drown everyone. Back to the gods, pushing in on their faces.
  gods2: { a: { y: 0.1, z: 0.1, tilt: 0.03, zoom: 1.25 }, b: { y: 0.18, z: 0.7, tilt: 0.05, zoom: 1.25 }, ease: "in", hand: 0.12,
    look: { skyDrift: 1, glowPos: [0.5, 0.12], glowR: 0.18, glowColor: FIRE, focus: 0.3 }, air: AIR.embers,
    live: (u, lt) => ({ glow: 0.12 * flicker(lt, 2), exposure: 1 - 0.1 * u }) },
  // One god whispered a warning through the reed wall. The lamp gutters; we drift toward the sleeper.
  reed_house: { a: { z: 0.05, x: 0.05, zoom: 1.1 }, b: { z: 0.5, x: -0.03, zoom: 1.1 }, ease: "lin", hand: 0.08,
    look: { focus: 0.6, aperture: 0.004, glowPos: [0.47, 0.36], glowR: 0.07, glowColor: FIRE }, air: AIR.dust,
    live: (u, lt) => ({ glow: 0.22 * flicker(lt, 2.5), exposure: flicker(lt, 0.6) }) },
  // Utnapishtim. Push in on his open eyes.
  utna_face: { a: { z: 0.1, zoom: 1.06 }, b: { z: 0.6, y: 0.02, zoom: 1.06 }, ease: "in", hand: 0.06,
    look: { focus: 0.8, aperture: 0.003 }, air: AIR.dust,
    live: (u, lt) => ({ exposure: flicker(lt, 0.5) }) },
  // Tear down your house. Build a boat. Hand-held, in the dawn mist.
  tear_down: { a: { z: 0.1, x: -0.04, zoom: 1.1 }, b: { z: 0.5, x: 0.04, zoom: 1.1 }, ease: "out", hand: 0.4,
    look: { focus: 0.65, aperture: 0.004, water: 0.4 }, air: AIR.mist },
  // Leave everything. Save life. The frame of the ark at dusk, rising past the scaffolding.
  build: { a: { y: -0.1, tilt: -0.03, z: 0.1, zoom: 1.1 }, b: { y: 0.08, tilt: 0.03, z: 0.4, zoom: 1.1 }, ease: "io", hand: 0.12,
    look: { focus: 0.5, skyDrift: 1, glowPos: [0.5, 0.25], glowR: 0.3, glowColor: FIRE }, air: AIR.embers,
    live: (u, lt) => ({ glow: 0.08 * flicker(lt, 2), exposure: flicker(lt, 0.4) }) },
  // It wasn't shaped like a ship. It was a cube. A slow, low push; lightning on "seven decks high".
  cube: { a: { z: 0.0, tilt: -0.02, zoom: 1.08 }, b: { z: 0.6, tilt: 0.02, zoom: 1.08 }, ease: "lin", hand: 0.08,
    look: { focus: 0.5, skyDrift: 1 }, air: AIR.dust },
  // His family, and the animals of the field. Track along the ramp as the rain begins.
  animals: { a: { x: -0.1, z: 0.15, zoom: 1.12 }, b: { x: 0.1, z: 0.35, zoom: 1.12 }, ease: "lin", hand: 0.2,
    look: { focus: 0.6, aperture: 0.003, skyDrift: 1 }, air: AIR.rain },
  // The door. He looks up at the sky; the torch beside him gutters.
  door: { a: { z: 0.1, zoom: 1.08 }, b: { z: 0.55, y: 0.03, zoom: 1.08 }, ease: "in", hand: 0.15,
    look: { focus: 0.75, aperture: 0.004, glowPos: [0.72, 0.62], glowR: 0.1, glowColor: FIRE }, air: AIR.rain,
    live: (u, lt) => ({ glow: 0.12 * flicker(lt, 3) }) },
  // Then the storm came. From the rooftop as it rolls in.
  storm_wall: { a: { z: 0.0, zoom: 1.1 }, b: { z: 0.55, y: 0.02, zoom: 1.1 }, ease: "in", hand: 0.4,
    look: { focus: 0.4, skyDrift: 1 }, air: AIR.ash },
  // Even the gods were afraid. They cowered like dogs. The lightning shakes the frame.
  gods_afraid: { a: { z: 0.1, zoom: 1.12 }, b: { z: 0.5, y: -0.03, zoom: 1.12 }, ease: "out", hand: 0.5,
    look: { focus: 0.5, skyDrift: 1, tint: COLD }, air: AIR.ash },
  // Six days. The ark climbs a wave and rolls.
  waves: { a: { z: 0.0, y: -0.05, roll: 0.05, zoom: 1.14 }, b: { z: 0.5, y: 0.06, roll: -0.04, zoom: 1.14 }, ease: "io", hand: 0.7,
    look: { water: 1.2, focus: 0.5, skyDrift: 1, bob: 1 }, air: AIR.spray },
  // and seven nights. Inside, by the swinging lamp.
  inside: { a: { z: 0.1, roll: -0.03, zoom: 1.1 }, b: { z: 0.4, roll: 0.03, zoom: 1.1 }, ease: "io", hand: 0.45,
    look: { focus: 0.65, aperture: 0.004, glowR: 0.09, glowColor: FIRE }, air: AIR.dust,
    live: (u, lt) => ({ glow: 0.2 * flicker(lt, 2), glowPos: [0.62 + 0.04 * Math.sin(lt * 2.4), 0.8], exposure: 0.95 + 0.08 * Math.sin(lt * 2.4) }) },
  // On the seventh day, the sea went still. Nothing moves but a little mist. The held silence lives here.
  calm: { a: { z: 0.0, zoom: 1.06 }, b: { z: 0.3, zoom: 1.06 }, ease: "lin", hand: 0.03,
    look: { water: 0.25, focus: 0.5, skyDrift: 0.4 }, air: AIR.mist,
    post: (p, u, lt) => { p.exposure = 1 + 0.25 * fadeIn(lt, 0.5); } },
  // And all of humanity had turned to clay. Underwater; light comes down through the surface.
  clay: { a: { y: 0.04, z: 0.0, zoom: 1.1 }, b: { y: -0.04, z: 0.4, zoom: 1.1 }, ease: "lin", hand: 0.1,
    look: { wobble: 0.35, focus: 0.55, ray: 0.45, rayPos: [0.62, 1.05], rayColor: [0.85, 0.9, 0.8] }, air: AIR.motes },
  // He opened a window, and wept. The sun falls on his face.
  window: { a: { z: 0.05, zoom: 1.06 }, b: { z: 0.5, x: 0.02, zoom: 1.06 }, ease: "out", hand: 0.06,
    look: { focus: 0.75, aperture: 0.004, ray: 0.35, rayPos: [0.02, 0.72], rayColor: SUN, glowPos: [0.05, 0.7], glowR: 0.15, glowColor: SUN }, air: AIR.dust,
    live: (u) => ({ glow: 0.12 + 0.1 * Math.min(1, u * 2) }) },
  // He sent out a dove. It came back. Follow it out over the water.
  dove: { a: { x: -0.06, z: 0.1, zoom: 1.08 }, b: { x: 0.08, z: 0.45, zoom: 1.08 }, ease: "out", hand: 0.12,
    look: { focus: 0.6, aperture: 0.003, water: 0.5, exposure: 0.9 }, air: AIR.feathers },
  // Then a raven. It never returned. Push past it toward the peak.
  raven: { a: { z: 0.0, zoom: 1.08 }, b: { z: 0.7, y: 0.03, zoom: 1.08 }, ease: "lin", hand: 0.1,
    look: { focus: 0.7, aperture: 0.004, water: 0.6 }, air: AIR.mist },
  // It had found land. The ark at rest; morning light from the right.
  mountain: { a: { y: 0.08, z: 0.0, zoom: 1.1 }, b: { y: -0.02, z: 0.4, zoom: 1.1 }, ease: "out", hand: 0.06,
    look: { focus: 0.6, skyDrift: 1, ray: 0.35, rayPos: [0.9, 0.8], rayColor: SUN }, air: AIR.mist },
  // In the Bible, it's Noah, and the dove brings back an olive leaf.
  olive: { a: { x: 0.05, z: 0.1, zoom: 1.08 }, b: { x: -0.04, z: 0.45, zoom: 1.08 }, ease: "io", hand: 0.1,
    look: { focus: 0.8, aperture: 0.004, skyDrift: 1, exposure: 0.82 }, air: AIR.feathers },
  // In India, a fish warns a man named Manu, and tows his boat to safety.
  manu_fish: { a: { z: 0.0, y: -0.03, zoom: 1.1 }, b: { z: 0.55, y: 0.03, zoom: 1.1 }, ease: "lin", hand: 0.3,
    look: { water: 1, focus: 0.6, skyDrift: 1, bob: 0.5 }, air: AIR.spray },
  // And the goddess Ishtar swore, by the jewels at her throat… The candle breathes on the lapis.
  ishtar: { a: { z: 0.05, zoom: 1.06 }, b: { z: 0.55, y: -0.02, zoom: 1.06 }, ease: "lin", hand: 0.05,
    look: { focus: 0.7, aperture: 0.004, glowPos: [0.12, 0.88], glowR: 0.08, glowColor: FIRE }, air: AIR.dust,
    live: (u, lt) => ({ glow: 0.2 * flicker(lt, 2), exposure: flicker(lt, 0.4) }) },
  // Neither did we. Back to the clay, pulling away.
  tablet_end: { a: { z: 0.5, x: 0.02, zoom: 1.08 }, b: { z: 0.05, x: -0.02, zoom: 1.08 }, ease: "out", hand: 0.05,
    look: { focus: 0.75, aperture: 0.004, glow: 0.07, glowPos: [0.4, 0.62], glowR: 0.25, glowColor: [1.0, 0.7, 0.42] }, air: AIR.dust },
  // The end card, over the tablet sunk in shadow.
  end_card: { a: { z: 0.05, zoom: 1.08 }, b: { z: -0.1, zoom: 1.08 }, ease: "lin", hand: 0.04,
    look: { exposure: 0.2, focus: 0.9, aperture: 0.008 }, air: AIR.dust,
    post: (p, u, lt, dur) => { p.vignette = 0.85; p.blur = 1; p.fade = Math.min(1, Math.max(0, (lt - dur + 0.5) / 0.4)); } },
};
