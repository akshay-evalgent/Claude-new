// EP02: "GTA 6 in Minecraft". Original parody: the in-world game is GRAND BLOCK AUTO 6.
// Set: sunset beach city (animatic/engine/sets/city.js). Shot-relative seconds inside each shot.

export const meta = {
  title: 'GTA 6 in Minecraft',
  set: 'city',
  fps: 30, width: 1920, height: 1080,
  accent: '#ff5a7a',
  watermark: 'YOUR LOGO',
  sky: {
    top: '#3b2a7a', bottom: '#ff9a5c', fog: '#f6a77a', sunCol: '#ffc48a', sun: 2.0, hemi: 1.15, hemiCol: '#ffd9c4',
    sunDir: [-0.35, 0.1, 1], sunColor: '#fff0b0', sunSize: 1.7, lightDir: [-8, 12, 20], fogNear: 80, fogFar: 300,
  },
};

const PI = Math.PI;
const SW = 0.16;                      // sidewalk height
const SEAT = { driver: [0.45, 1.07, -0.1], passenger: [-0.45, 1.07, -0.1], backL: [0.45, 1.07, -1.2], backR: [-0.45, 1.07, -1.2] };
const HEAD = { ava: 1.5, rex: 1.15, duchess: 1.05, pico: 1.45, lou: 1.0, greg: 1.55 };
const LAG_Y = 0; // ground

export default function build(E, { CAM }) {
  // camera that looks a character in the face, from a known spot
  const fc = (who, p, yaw, o = {}) => {
    const d = o.dist ?? 2.3, side = o.side ?? 0.3, h = (o.h ?? HEAD[who]);
    const s = Math.sin(yaw), c = Math.cos(yaw);
    return CAM.still([p[0] + s * d + c * side, p[1] + h + (o.up ?? 0.15), p[2] + c * d - s * side], [p[0] + s * 0.25, p[1] + h - 0.08, p[2] + c * 0.25], o.fov ?? 34);
  };
  const sitIn = (s, who, car, seat, at, pose) => { s.attach(who, car, 'root', SEAT[seat], at, [0, 0, 0]); s.pose(who, pose ?? (who === 'lou' ? 'up' : who === 'pico' ? 'stand' : 'sit'), at, 0.01); };
  const chew = (who, t, dur) => { for (let k = 0; k < dur / 0.22; k++) E.later(t + k * 0.22, () => E.actor(who).talk.push({ t0: t + k * 0.22, t1: t + k * 0.22 + 0.16 })); };
  const BUCKET = ['bucket', 'handleL', 'handleR', 'handleT'];

  // ---------- t = 0: props ----------
  E.place('parkedCar', [-40, 0, 1.6], PI / 2, 0);
  E.state('greg', 'hide', ['coat', 'mask', 'flopL', 'flopR'], 0);
  E.place('policeCar', [44, 0, -1.6], -PI / 2, 0);
  E.place('getawayCar', [13, 0, 1.6], -PI / 2, 0);
  E.place('lasers', [14, 0, -4.6], 0, 0);
  E.place('bankDoor', [14, 0, -5.55], 0, 0);
  E.place('melonStand', [-10, SW, 4.0], 0, 0);
  E.place('heistTable', [24, SW, 4.2], 0, 0);
  for (const p of ['goldCookie', 'policeCap', 'mic', 'controller']) { E.place(p, [0, -10, 0], 0, 0); }
  E.vis('controller', false, 0);

  // ======================= COLD OPEN: the 2 MPH chase =======================
  const coldStart = E.t;
  E.shot('C01', 3.4, CAM.track('getawayCar', [1.5, 2.4, 9.5], [-1.5, 1.2, 0], 44), 'Cold open. Sunset road: a pink convertible crawls along; a police dog jogs behind; four wanted stars; 2 MPH.', (s) => {
    s.music('gta', 0);
    sitIn(s, 'lou', 'getawayCar', 'driver', 0); sitIn(s, 'duchess', 'getawayCar', 'passenger', 0); sitIn(s, 'greg', 'getawayCar', 'backL', 0);
    s.attach('goldCookie', 'duchess', 'jawP', [0, -0.05, 0.2], 0);
    s.move('getawayCar', [9.6, 0, 1.6], 0, 6.8, { ease: 'lin', face: false });
    s.place('rex', [18, 0, 1.0], -PI / 2, 0); s.pose('rex', 'stand', 0, 0.01); s.move('rex', [14.6, 0, 1.0], 0, 6.8, { ease: 'lin' });
    s.attach('policeCap', 'rex', 'neck', [0, 0.5, 0.15], 0);
    s.place('pico', [11.5, 3.2, 3.0], -PI / 2, 0); s.pose('pico', 'fly', 0, 0.01); s.move('pico', [8.2, 3.2, 3.0], 0, 6.8, { ease: 'lin', face: false });
    s.attach('mic', 'pico', 'body', [0.15, 0.45, 0.4], 0);
    s.place('ava', [60, 0, -40], 0, 0);
    s.stars(4, 0); s.speedo('2 MPH', 0);
    s.news('High-speed chase in progress', 0.2);
    s.say('pico', 'BREAKING NEWS! A *high-speed* chase!', 0.3);
    s.sfx('siren', 0, 0.35);
  });
  E.shot('C02', 3.4, CAM.track('getawayCar', [-3.1, 2.05, 0.5], [0.1, 1.85, 0.45], 26), 'Lou at the wheel, from his bucket. Deadly serious. Very slow.', (s) => {
    s.expr('lou', 'angry', 0.1);
    s.say('lou', '...I\'m going... as *fast*... as I can.', 0.25);
  });

  // ======================= SETUP =======================
  const ROW = { rex: [-6.2, 0, -0.6], duchess: [-4.6, 0, -0.6], lou: [1.4, 0, -0.6], pico: [3.0, 0, -0.6], greg: [4.8, 0, -0.6] };
  const AVA = [-2, SW, -4.3];
  E.shot('S03', 4.0, CAM.still([-2, 1.2, 4.6], [-2, 4.9, -7.5], 55), 'Hard cut: the city plaza. Ava stands under a billboard (GTA 6 OUT NOW). The pets face her.', (s) => {
    s.stars(0, 0); s.speedo(null, 0); s.news(null, 0);
    s.place('getawayCar', [20, 0, 1.6], -PI / 2, 0);
    for (const p of ['lou', 'duchess', 'greg', 'goldCookie', 'policeCap', 'mic']) s.attach(p, null, null, null, 0);
    for (const p of ['goldCookie', 'policeCap', 'mic']) s.place(p, [0, -10, 0], 0, 0);
    for (const [p, pos] of Object.entries(ROW)) { s.place(p, pos, PI, 0); s.pose(p, p === 'lou' ? 'up' : p === 'pico' || p === 'greg' ? 'stand' : 'sit', 0, 0.01); s.expr(p, 'neutral', 0, true); }
    s.place('ava', AVA, 0, 0); s.pose('ava', 'point', 0.1); s.expr('ava', 'happy', 0, true);
    s.say('ava', 'GTA 6 is *finally* out!', 0.35);
  });
  E.shot('S04', 1.8, CAM.still([-2, 2.7, -6.2], [-0.7, 0.75, -0.6], 64), 'The pets cheer.', (s) => {
    s.pose('ava', 'stand', 0);
    ['rex', 'duchess', 'lou', 'pico', 'greg'].forEach((p, i) => { s.expr(p, 'happy', 0.05 + i * 0.05, true); s.hop(p, 0.1 + i * 0.08, 0.45); });
    s.sfx('cheer', 0.05, 0.6); s.sfx('bark', 0.15, 0.5); s.sfx('squawk', 0.3, 0.4);
  });
  E.shot('S05', 2.6, fc('duchess', ROW.duchess, PI), 'Duchess, deadpan: no console.', (s) => {
    for (const p of ['rex', 'lou', 'pico', 'greg']) s.expr(p, 'neutral', 0, true);
    s.expr('duchess', 'blank', 0.1, true);
    s.say('duchess', 'We don\'t have a *console.*', 0.2);
  });
  E.shot('S06', 2.6, fc('rex', ROW.rex, PI), 'Rex, hopeful: four emeralds.', (s) => {
    s.expr('rex', 'hopeful', 0.1);
    s.say('rex', 'We have... four *emeralds.*', 0.2);
  });
  E.shot('S07', 2.8, fc('ava', AVA, 0, { dist: 2.1 }), 'Ava, smug.', (s) => {
    s.expr('ava', 'smug', 0.1);
    s.say('ava', 'So... I built my *own.*', 0.25);
  });
  E.shot('S08', 4.4, CAM.dolly([-26, 5, 12], [-6, 5.5, -8], [6, 7.5, 14], [12, 6, -8], 50, 50), 'Title: GRAND BLOCK AUTO 6, over a sweep of the sunset city.', (s) => {
    s.logo(true, 0.15); s.sfx('fanfare', 0.15, 0.7); s.sfx('whoosh', 0.0, 0.6);
    s.say('ava', 'GTA 6... in *Minecraft!*', 1.5, { offscreen: true });
    s.logo(false, 3.7);
  });
  E.shot('S09a', 1.8, CAM.still([-14, 2.0, 2.5], [-18, 1.6, 30], 55), 'Tour: the beach.', (s) => { s.say('ava', 'A *beach!*', 0.2, { offscreen: true }); });
  E.shot('S09b', 1.8, CAM.still([16, 1.8, 4.2], [14, 5.5, -8], 52), 'Tour: the bank.', (s) => { s.say('ava', 'A *bank!*', 0.2, { offscreen: true }); });
  E.shot('S09c', 3.2, CAM.dolly([-9.1, 1.5, 6.4], [-10, 1.25, 4.0], [-9.5, 1.4, 5.5], [-10, 1.25, 4.0], 30, 30), 'Tour: a melon in extreme close-up. "The most realistic graphics ever."', (s) => {
    s.say('ava', 'And... the most *realistic* graphics ever.', 0.2, { offscreen: true });
  });

  // role intros: each pet gets a role tag and one line
  const ROW2 = { rex: [-5, 0, -0.6], duchess: [-3, 0, -0.6], pico: [-1, 0, -0.6], lou: [1, 0, -0.6], greg: [3.2, 0, -0.6] };
  E.shot('S10a', 2.6, fc('rex', ROW2.rex, 0), 'Rex puts on a police cap. Tag: OFFICER REX.', (s) => {
    for (const [p, pos] of Object.entries(ROW2)) { s.place(p, pos, 0, 0); s.pose(p, p === 'lou' ? 'up' : p === 'pico' || p === 'greg' ? 'stand' : 'sit', 0, 0.01); s.expr(p, 'neutral', 0, true); }
    s.place('ava', [60, 0, -40], 0, 0);
    s.attach('policeCap', 'rex', 'neck', [0, 0.5, 0.15], 0.3); s.sfx('pop', 0.3, 0.6);
    s.state('rex', 'label', 'OFFICER REX', 0); s.tag('rex', true, 0.35);
    s.expr('rex', 'happy', 0.4, true); s.state('rex', 'wag', true, 0.4);
    s.say('rex', 'Officer Rex, *reporting!*', 0.6);
    s.tag('rex', false, 2.6);
  });
  E.shot('S10b', 1.8, fc('duchess', ROW2.duchess, 0), 'Tag: THE BOSS.', (s) => {
    s.state('duchess', 'label', 'THE BOSS', 0); s.tag('duchess', true, 0.1); s.expr('duchess', 'smug', 0.1);
    s.say('duchess', 'The *Boss.*', 0.3);
    s.tag('duchess', false, 1.8);
  });
  E.shot('S10c', 2.0, fc('pico', ROW2.pico, 0), 'Pico with a news mic. Tag: NEWS 6.', (s) => {
    s.attach('mic', 'pico', 'body', [0.15, 0.45, 0.4], 0.1); s.sfx('pop', 0.1, 0.5);
    s.state('pico', 'label', 'NEWS 6', 0); s.tag('pico', true, 0.15); s.pose('pico', 'squawk', 0.15);
    s.say('pico', 'Channel 6 *News!* Channel 6!', 0.3);
    s.pose('pico', 'stand', 1.9); s.tag('pico', false, 2.0);
  });
  E.shot('S10d', 2.6, fc('lou', ROW2.lou, 0, { up: 0.3 }), 'Tag: GETAWAY DRIVER. (He is in a bucket.)', (s) => {
    s.state('lou', 'label', 'GETAWAY DRIVER', 0); s.tag('lou', true, 0.1); s.expr('lou', 'smug', 0.1, true);
    s.say('lou', '...getaway... *driver.*', 0.3);
    s.tag('lou', false, 2.6);
  });
  E.shot('S10e', 1.8, fc('greg', ROW2.greg, 0), 'Tag: ???', (s) => {
    s.state('greg', 'label', '???', 0); s.tag('greg', true, 0.1); s.expr('greg', 'blank', 0.1, true);
    s.say('greg', 'Baaa.', 0.35);
    s.tag('greg', false, 1.8);
  });

  // ======================= BEAT 1: FREE ROAM =======================
  const GREG_SPOT = [-4, 0, -0.9];
  const carCam = CAM.still([-7.6, 1.7, -3.0], [-4, 1.0, 0.6], 44);
  E.shot('S11', 3.0, carCam, 'Greg next to a parked car. Prompt: PRESS [E] TO ENTER VEHICLE.', (s) => {
    s.music('gta', 0);
    for (const p of ['rex', 'duchess', 'pico', 'lou']) s.place(p, [60, 0, 40], 0, 0);
    s.place('parkedCar', [-4, 0, 1.6], PI / 2, 0);
    s.place('greg', GREG_SPOT, 0, 0); s.pose('greg', 'stand', 0, 0.01); s.expr('greg', 'neutral', 0, true);
    s.prompt('PRESS [E] TO ENTER VEHICLE', 0.3); s.sfx('blip', 0.3, 0.6);
    s.pose('greg', 'ram', 1.4, 0.3); s.sfx('sniff', 1.5, 0.5);
  });
  E.shot('S12', 2.4, carCam, 'Greg eats the car. One wanted star.', (s) => {
    s.prompt(null, 0.25);
    s.vis('parkedCar', false, 0.3); s.burst('car', [-4, 0.8, 1.6], 0.3, { n: 40, w: 3.5, h: 1.2 }); s.sfx('munch', 0.3, 1.0);
    chew('greg', s.t0 + 0.3, 1.6);
    s.pose('greg', 'stand', 0.6); s.expr('greg', 'happy', 0.6, true);
    s.stars(1, 0.9); s.sfx('star', 0.9, 0.8);
  });
  E.shot('S13', 1.6, carCam, 'The car respawns. Poof.', (s) => {
    s.vis('parkedCar', true, 0.35); s.burst('puff', [-4, 0.8, 1.6], 0.35, { n: 20, w: 3.5, h: 1.2 }); s.sfx('poof', 0.35, 0.8);
    s.expr('greg', 'shocked', 0.6, true);
  });
  E.shot('S14', 1.4, carCam, 'He eats it again.', (s) => {
    s.pose('greg', 'ram', 0.05, 0.08);
    s.vis('parkedCar', false, 0.2); s.burst('car', [-4, 0.8, 1.6], 0.2, { n: 40, w: 3.5, h: 1.2 }); s.sfx('munch', 0.2, 1.0);
    chew('greg', s.t0 + 0.2, 1.0);
    s.pose('greg', 'stand', 0.5); s.expr('greg', 'happy', 0.5, true);
  });
  E.shot('S15', 1.6, carCam, 'Respawn again. Greg looks at the camera and burps.', (s) => {
    s.vis('parkedCar', true, 0.2); s.burst('puff', [-4, 0.8, 1.6], 0.2, { n: 20, w: 3.5, h: 1.2 }); s.sfx('poof', 0.2, 0.8);
    s.turn('greg', -0.9, 0.5, 0.2); s.expr('greg', 'smug', 0.6, true); s.sfx('burp', 0.8, 0.9);
  });
  E.shot('S16', 3.2, fc('greg', GREG_SPOT, -0.9), 'Ava (O.S.) tells Greg off.', (s) => {
    s.say('ava', 'Greg! You don\'t *EAT* the car!', 0.1, { offscreen: true });
    s.expr('greg', 'blank', 1.6, true);
    s.say('greg', 'Baaa.', 2.0);
  });
  const REX1 = [-8.5, 0, -0.7];
  E.shot('S17', 4.0, fc('rex', REX1, PI / 2, { dist: 2.4 }), 'Rex, in his cap, comes to make an arrest.', (s) => {
    s.place('rex', REX1, PI / 2, 0); s.pose('rex', 'stand', 0, 0.01); s.expr('rex', 'angry', 0, true);
    s.turn('greg', -PI / 2, 0, 0.01);
    s.say('rex', 'I\'m the *POLICE* now!', 0.15); s.sfx('bark', 0.05, 0.6);
    s.say('rex', 'Greg, you\'re under *arrest!*', 1.7);
  });
  E.shot('S18', 2.4, CAM.still([-6, 1.6, 5.2], [-7.6, 0.8, -0.6], 46), 'Greg rams Rex. Two stars.', (s) => {
    s.pose('greg', 'ram', 0.05, 0.1); s.expr('greg', 'angry', 0.05, true);
    s.move('greg', [-7.5, 0, -0.75], 0.25, 0.45, { ease: 'in' });
    s.sfx('bonk', 0.7, 1.0); s.shake(0.7, 0.3, 0.15);
    s.move('rex', [-12, 0, -0.3], 0.72, 0.55, { arc: 1.4, face: false, ease: 'out' });
    s.pose('rex', 'flat', 1.0, 0.1); s.expr('rex', 'blank', 1.0, true); s.sfx('thud', 1.25, 0.7); s.burst('puff', [-12, 0.2, -0.3], 1.25, { n: 8 });
    s.pose('greg', 'stand', 1.2); s.expr('greg', 'smug', 1.2, true);
    s.stars(2, 0.8); s.sfx('star', 0.8, 0.8);
  });
  const PICO1 = [-6, 2.2, 2.2];
  E.shot('S19', 3.0, fc('pico', PICO1, 0, { h: 0.9, dist: 3.6, side: 0.5 }), 'Pico reports live with a mic.', (s) => {
    s.place('pico', PICO1, 0, 0); s.pose('pico', 'fly', 0, 0.01); s.expr('pico', 'shocked', 0, true);
    s.news('Goat eats car (twice)', 0.1); s.sfx('squawk', 0.1, 0.5);
    s.say('pico', 'BREAKING NEWS! *Goat* eats car!', 0.35);
    s.news(null, 3.0);
  });

  // ======================= BEAT 2: THE HEIST =======================
  const TABLE = [24, SW, 4.2];
  E.shot('S20', 4.0, CAM.still([14, 1.8, 7.8], [14, 5.8, -6], 52), 'The Cookie Bank. Mission banner: THE GOLDEN COOKIE.', (s) => {
    s.music('heist', 0);
    s.stars(0, 0);
    s.mission({ title: 'THE GOLDEN COOKIE', sub: 'MISSION' }, 0.3); s.sfx('mission', 0.3, 0.8);
    s.mission(null, 3.3);
  });
  E.shot('S21', 4.0, CAM.still([24, 1.75, 0.3], [24, 1.2, 4.7], 44), 'Duchess on the planning table with a blueprint; the crew around her.', (s) => {
    s.place('duchess', [24, SW + 0.91, 4.25], PI, 0); s.pose('duchess', 'sit', 0, 0.01); s.expr('duchess', 'smug', 0, true);
    s.place('greg', [22.3, SW, 5.1], Math.atan2(24 - 22.3, 4.2 - 5.1), 0); s.pose('greg', 'stand', 0, 0.01); s.expr('greg', 'neutral', 0, true);
    s.place('lou', [25.8, SW, 5.0], Math.atan2(24 - 25.8, 4.2 - 5.0), 0); s.pose('lou', 'up', 0, 0.01); s.expr('lou', 'neutral', 0, true);
    s.place('rex', [60, 0, 40], 0, 0); s.place('pico', [60, 0, 40], 0, 0);
    s.place('ava', [26.6, SW, 2.6], Math.atan2(24 - 26.6, 4.2 - 2.6), 0); s.pose('ava', 'stand', 0, 0.01); s.expr('ava', 'neutral', 0, true);
    s.say('duchess', 'The Cookie Bank. Inside: the *Golden* *Cookie.*', 0.25);
  });
  E.shot('S22', 2.4, fc('duchess', [24, SW + 0.91, 4.25], PI, { side: -0.4 }), 'Greg is the muscle.', (s) => {
    s.pose('duchess', 'swipe', 0.15, 0.15); s.look('duchess', [0.5, 0], 0.15, 0.2);
    s.say('duchess', 'Greg, you\'re the *muscle.*', 0.25);
    s.pose('duchess', 'sit', 2.2);
  });
  E.shot('S23', 1.6, CAM.still([20.6, 1.95, 6.9], [22.4, 1.45, 5.0], 40), 'Greg flexes.', (s) => {
    s.hop('greg', 0.1, 0.4); s.expr('greg', 'angry', 0.1, true);
    s.say('greg', 'Baaa.', 0.3);
  });
  E.shot('S24', 2.8, fc('duchess', [24, SW + 0.91, 4.25], PI, { side: 0.4 }), 'Lou is the getaway driver.', (s) => {
    s.look('duchess', [-0.5, 0], 0.1, 0.2);
    s.say('duchess', 'Lou... you\'re the getaway *driver.*', 0.2);
    s.expr('lou', 'happy', 1.6, true);
  });
  E.shot('S25', 1.9, fc('ava', [26.6, SW, 2.6], Math.atan2(24 - 26.6, 4.2 - 2.6), { dist: 2.0 }), 'Ava objects.', (s) => {
    s.pose('ava', 'point', 0.1);
    s.say('ava', 'Lou is the *slowest*—', 0.15);
  });
  E.shot('S26', 1.9, fc('duchess', [24, SW + 0.91, 4.25], PI, { dist: 1.9 }), 'Trust the plan.', (s) => {
    s.look('duchess', [0, 0], 0, 0.15); s.expr('duchess', 'smug', 0, true);
    s.say('duchess', '*Trust* the plan.', 0.2);
    s.pose('ava', 'stand', 0);
  });
  E.shot('S27', 4.6, CAM.still([19.6, 2.0, 0.6], [14, 0.9, -4.2], 50), 'Laser grid. Duchess slinks through it like a pro… and finds the door locked.', (s) => {
    s.place('greg', [60, 0, 40], 0, 0); s.place('lou', [60, 0, 40], 0, 0); s.place('ava', [60, 0, 40], 0, 0);
    s.place('duchess', [15.4, 0, -1.6], PI + 0.3, 0); s.pose('duchess', 'stand', 0, 0.01); s.expr('duchess', 'smug', 0, true);
    s.sfx('laser', 0.0, 0.5);
    s.move('duchess', [14.6, 0, -3.2], 0.2, 0.5);
    s.hop('duchess', 0.75, 0.9, 0.5); s.spin('duchess', 0.75, 0.5, 1); s.move('duchess', [13.4, 0, -3.8], 0.75, 0.5, { face: false });
    s.hop('duchess', 1.45, 0.6, 0.4); s.move('duchess', [14.6, 0, -4.4], 1.45, 0.4, { face: false });
    s.hop('duchess', 2.0, 0.8, 0.45); s.spin('duchess', 2.0, 0.45, -1); s.move('duchess', [14.0, 0, -5.1], 2.0, 0.45, { face: false });
    s.sfx('whoosh', 0.75, 0.4); s.sfx('whoosh', 2.0, 0.4);
    s.turn('duchess', PI, 2.5, 0.2);
    s.sfx('bonk', 2.9, 0.5);
    s.turn('duchess', 0.3, 3.3, 0.2); s.expr('duchess', 'blank', 3.3, true);
    s.say('duchess', '...it\'s *locked.*', 3.4);
  });
  E.shot('S28', 2.8, CAM.still([18, 1.5, 1.2], [14, 1.6, -5], 46), 'Greg rams through the lasers and the vault door. Alarm. Four stars.', (s) => {
    s.place('duchess', [16.2, 0, -4.2], -PI / 2 + 0.4, 0);
    s.place('greg', [14, 0, 2.0], PI, 0); s.pose('greg', 'ram', 0, 0.01); s.expr('greg', 'angry', 0, true);
    s.move('greg', [14, 0, -5.2], 0.1, 0.5, { ease: 'in' });
    s.vis('lasers', false, 0.38); s.burst('gold', [14, 1.0, -4.0], 0.38, { n: 14 }); s.sfx('laser', 0.38, 0.8);
    s.vis('bankDoor', false, 0.58); s.burst('glass', [14, 2.0, -5.5], 0.58, { n: 40, w: 3, h: 3.5 }); s.sfx('crash', 0.58, 1.0); s.shake(0.58, 0.45, 0.25);
    s.sfx('alarm', 0.7, 0.6);
    s.stars(4, 0.85); s.sfx('star', 0.85, 0.7);
    s.expr('duchess', 'shocked', 0.6, true);
  });
  E.shot('S29', 2.6, CAM.still([14.7, 1.2, 1.3], [14, 0.8, -3.6], 40), 'Duchess sprints out with the Golden Cookie.', (s) => {
    s.place('greg', [60, 0, 40], 0, 0);
    s.place('duchess', [14, 0, -6.2], 0, 0); s.pose('duchess', 'stand', 0, 0.01);
    s.attach('goldCookie', 'duchess', 'jawP', [0, -0.05, 0.2], 0);
    s.move('duchess', [14, 0, -1.2], 0.1, 0.9, { ease: 'out' });
    s.burst('gold', [14, 1.0, -2.0], 0.6, { n: 16 }); s.sfx('sparkle', 0.6, 0.7);
    s.expr('duchess', 'happy', 0.2, true);
    s.say('duchess', 'GO, GO, *GO!*', 1.0);
  });

  // ======================= MIDPOINT: THE GETAWAY =======================
  const CAR0 = [20, 0, 1.6];
  const slowStart = E.t + 1.8;
  E.shot('S30', 3.0, CAM.track('getawayCar', [0.6, 1.7, 4.6], [0, 1.1, 0], 40), 'Everyone piles into the pink convertible. Lou buckles up.', (s) => {
    s.music('heist', 0);
    s.place('getawayCar', CAR0, -PI / 2, 0);
    sitIn(s, 'lou', 'getawayCar', 'driver', 0); sitIn(s, 'duchess', 'getawayCar', 'passenger', 0); sitIn(s, 'greg', 'getawayCar', 'backL', 0);
    s.expr('lou', 'angry', 0, true); s.expr('greg', 'happy', 0, true);
    s.say('lou', '...buckle... *up.*', 0.2);
    s.sfx('engine', 1.6, 0.6);
    s.speedo('2 MPH', 1.8);
  });
  // the slow move is scheduled once Greg takes the wheel (see S39)
  E.shot('S31', 3.8, CAM.track('rex', [1.2, 1.5, 3.8], [-0.8, 0.9, 0], 40), 'Rex chases on foot. Equally slowly.', (s) => {
    s.place('rex', [CAR0[0] + 5.5 - 0.5 * (E.t - slowStart), 0, 1.0], -PI / 2, 0); s.pose('rex', 'stand', 0, 0.01); s.expr('rex', 'angry', 0, true);
    s.say('rex', 'Stop... in the name... of the *law!*', 0.25);
  });
  E.shot('S32', 3.4, CAM.track('pico', [-1.2, 0.6, 3.0], [0.4, -0.5, 0], 42), 'Pico reports live: nothing is happening.', (s) => {
    s.place('pico', [CAR0[0] - 0.5 * (E.t - slowStart) + 1, 3.0, 3.2], -PI / 2, 0); s.pose('pico', 'fly', 0, 0.01); s.expr('pico', 'neutral', 0, true);
    s.news('Live: slow-speed chase', 0.05);
    s.say('pico', 'Live from the scene... *nothing* is happening.', 0.3);
  });
  E.shot('S33', 5.0, CAM.track('getawayCar', [-3.8, 2.2, 1.4], [0, 1.15, 0], 44), 'Lou turns on the radio. A lullaby. Everyone falls asleep.', (s) => {
    s.news(null, 0);
    s.say('lou', '...radio?', 0.2);
    s.sfx('radio', 0.9, 0.7); s.music('lullaby', 1.0);
    s.expr('duchess', 'sleep', 2.0, true); s.state('duchess', 'zzz', true, 2.1);
    s.expr('greg', 'sleep', 2.6, true); s.state('greg', 'zzz', true, 2.7);
    s.expr('lou', 'sleep', 3.4, true); s.state('lou', 'zzz', true, 3.5);
  });
  E.shot('S34', 3.6, CAM.still([9.4, 2.4, 6.3], [12.6, 1.2, 1.4], 50), 'Everything starts to lag: 3 FPS.', (s) => {
    s.fps(3, 0.0); s.sfx('glitch', 0.0, 0.7);
    s.say('ava', 'Oh no. It\'s *lagging.*', 0.6, { offscreen: true });
  });
  const AVA2 = [12, SW, -4.4];
  E.shot('S35', 4.2, fc('ava', AVA2, 0, { dist: 2.0 }), 'Ava with a controller: the real one runs at 30 FPS, hers at three.', (s) => {
    s.place('ava', AVA2, 0, 0); s.pose('ava', 'holdCard', 0, 0.01); s.expr('ava', 'blank', 0, true);
    s.vis('controller', true, 0); s.attach('controller', 'ava', 'handA', [0, -0.08, 0.12], 0, [1.1, 0, 0]);
    s.say('ava', 'The real one runs at thirty FPS. Mine runs at *three.*', 0.25);
  });
  E.shot('S36', 2.4, fc('pico', [6, 2.4, 3.0], 0, { h: 1.25, dist: 3.4, side: 0.4 }), 'Pico: THREE FPS!', (s) => {
    s.place('pico', [6, 2.4, 3.0], 0, 0); s.pose('pico', 'squawk', 0, 0.01); s.expr('pico', 'shocked', 0, true);
    s.sfx('squawk', 0.0, 0.5);
    s.say('pico', 'THREE FPS! *THREE FPS!*', 0.2);
    s.fps(null, 2.2); s.sfx('pop', 2.2, 0.6);
  });

  // ======================= BEATS 3–4: GREG DRIVES =======================
  E.shot('S37', 2.6, CAM.track('getawayCar', [-3.6, 2.0, -1.2], [0, 1.2, 0.2], 40), 'Duchess wakes up. Greg. Take the wheel.', (s) => {
    s.vis('controller', false, 0); s.attach('controller', null, null, null, 0); s.place('controller', [0, -10, 0], 0, 0);
    for (const p of ['duchess', 'greg', 'lou']) { s.state(p, 'zzz', false, 0); }
    s.expr('duchess', 'angry', 0.1); s.expr('greg', 'neutral', 0.1, true); s.expr('lou', 'neutral', 0.1, true);
    s.music('stop', 0);
    s.say('duchess', 'Greg. Take the *wheel.*', 0.3);
  });
  E.shot('S38', 1.8, CAM.track('getawayCar', [-3.6, 2.0, 1.4], [0, 1.2, 0.2], 40), 'Seat swap. Greg grins. Engine revs.', (s) => {
    sitIn(s, 'greg', 'getawayCar', 'driver', 0.2); sitIn(s, 'lou', 'getawayCar', 'backL', 0.2); s.sfx('pop', 0.2, 0.5);
    s.expr('greg', 'smug', 0.3, true); s.expr('lou', 'shocked', 0.6, true); s.expr('duchess', 'shocked', 0.8, true);
    s.sfx('rev', 0.6, 1.0);
  });
  // schedule the slow crawl that has been happening since S30
  const tFast = E.t;
  E.move('getawayCar', [CAR0[0] - 0.5 * (tFast - slowStart), 0, 1.6], slowStart, tFast - slowStart, { ease: 'lin', face: false });
  const xFast = CAR0[0] - 0.5 * (tFast - slowStart);
  E.shot('S39', 3.2, CAM.still([-4, 1.4, 9.4], [-8, 1.0, 2.6], 52), 'The car rockets off and smashes through a melon stand. 99 MPH.', (s) => {
    s.music('chase', 0);
    s.speedlines(true, 0.05); s.speedo('99 MPH', 0.05); s.sfx('whoosh', 0.1, 0.8);
    s.place('getawayCar', [xFast, 0, 1.6], -PI / 2, 0);
    s.move('getawayCar', [-9.6, 0, 3.0], 0.1, 0.75, { ease: 'in', face: false });
    s.vis('melonStand', false, 0.85); s.burst('melon', [-10, 1.0, 4.0], 0.85, { n: 50, w: 2.5, h: 1.5, spread: 1.3 }); s.sfx('crash', 0.85, 1.0); s.shake(0.85, 0.4, 0.22);
    s.move('getawayCar', [-24, 0, 1.6], 0.85, 1.2, { ease: 'lin', face: false });
    s.expr('greg', 'happy', 0.3, true);
  });
  const REXX = 10.5;
  E.shot('S40', 2.8, fc('rex', [REXX, 0, -0.4], -PI / 2, { dist: 2.6, side: 0.6 }), 'Rex wakes, leaps into a police car: NOW it\'s a chase!', (s) => {
    s.place('rex', [REXX, 0, -0.4], -PI / 2, 0); s.pose('rex', 'stand', 0, 0.01); s.expr('rex', 'angry', 0, true);
    s.place('policeCar', [REXX - 1.0, 0, -1.9], -PI / 2, 0);
    s.say('rex', 'NOW it\'s a *chase!*', 0.15); s.sfx('bark_double', 1.2, 0.6);
    s.hop('rex', 1.3, 0.8, 0.4);
    sitIn(s, 'rex', 'policeCar', 'driver', 1.7, 'sit');
    s.state('policeCar', 'siren', true, 1.8); s.sfx('siren', 1.8, 0.7);
    s.move('policeCar', [REXX - 6, 0, -1.9], 1.9, 0.9, { ease: 'in', face: false });
  });
  E.shot('S41', 3.4, CAM.still([-5, 2.2, 9.8], [-12, 1.4, 1.8], 50), 'The police car hits melon chunks and flips. FIVE stars.', (s) => {
    s.place('policeCar', [0, 0, 1.0], -PI / 2, 0);
    s.move('policeCar', [-9.2, 0, 2.6], 0.0, 0.55, { ease: 'lin', face: false });
    s.move('policeCar', [-16, 1.75, 2.2], 0.55, 0.85, { arc: 2.6, face: false, ease: 'out' });
    s.tilt('policeCar', [0, PI], 0.55, 0.85, 'out');
    s.sfx('bonk', 0.55, 0.8); s.burst('melon', [-9.6, 0.5, 2.8], 0.55, { n: 24 }); s.sfx('crash', 1.42, 0.9); s.shake(1.42, 0.4, 0.2);
    s.stars(5, 1.0); s.sfx('star', 1.0, 0.9);
    s.expr('rex', 'shocked', 0.6, true);
  });
  E.shot('S42', 2.2, fc('pico', [-12, 3.0, 2.5], 0, { h: 0.9, dist: 3.4, side: 0.5 }), 'Pico: that\'s FIVE stars!', (s) => {
    s.place('pico', [-12, 3.0, 2.5], 0, 0); s.pose('pico', 'fly', 0, 0.01); s.expr('pico', 'shocked', 0, true);
    s.news('Five stars!!!', 0.05);
    s.say('pico', 'That\'s... *FIVE* stars!', 0.2);
    s.news(null, 2.2);
  });
  E.shot('S43', 2.4, CAM.still([-28.2, 3.2, 33.5], [-30, 1.0, 12], 46), 'The car swings onto the pier and races up the ramp.', (s) => {
    s.place('getawayCar', [-26, 0, 1.6], -PI / 2, 0);
    s.move('getawayCar', [-30, 0.15, 6.5], 0.0, 0.5, { face: false });
    s.turn('getawayCar', 0, 0.0, 0.4);
    s.move('getawayCar', [-30, 0.15, 25.6], 0.5, 1.3, { ease: 'lin', face: false });
    s.move('getawayCar', [-30, 1.75, 30], 1.8, 0.35, { ease: 'lin', face: false });
    s.tilt('getawayCar', [-0.38, 0], 1.8, 0.15);
    s.move('getawayCar', [-30, 2.6, 31.8], 2.15, 0.25, { ease: 'lin', face: false });
    s.sfx('rev', 0.4, 0.8);
  });
  E.shot('S44', 5.2, CAM.dolly([-20.5, 0.9, 38.5], [-30, 3.4, 36], [-21.5, 1.0, 40], [-30, 2.6, 39], 50, 50), 'Slow motion over the sunset. "Greg… can you swim?"', (s) => {
    s.speedlines(false, 0); s.music('stop', 0); s.sfx('whoosh', 0.1, 0.5);
    s.speedo(null, 0);
    s.move('getawayCar', [-30, -0.3, 45], 0, 5.1, { arc: 3.2, ease: 'lin', face: false });
    s.tilt('getawayCar', [0.35, 0.08], 0, 5.1);
    s.expr('duchess', 'blank', 0.2, true);
    s.say('duchess', 'Greg... can you *swim?*', 0.7);
    s.expr('greg', 'blank', 2.4, true);
    s.say('greg', 'Baaa?', 2.7);
  });
  E.shot('S45', 2.2, CAM.still([-24, 1.6, 52], [-30, 0, 45], 46), 'Splash.', (s) => {
    s.burst('water', [-30, -0.2, 45], 0.0, { n: 60, w: 3.5, h: 0.5, spread: 1.2 }); s.sfx('splash', 0.0, 1.0); s.shake(0.0, 0.4, 0.2);
    s.move('getawayCar', [-30, -2.2, 45.5], 0.05, 1.5, { face: false });
  });

  // ======================= PAYOFF: OCEAN =======================
  const WY = -0.35;
  const OC = { duchess: [-31.6, WY - 0.25, 44.2], greg: [-28.4, WY - 0.55, 45.6], rex: [-29.6, WY - 0.35, 42.4] };
  E.shot('S46', 3.8, CAM.still([-25.2, 1.3, 50.5], [-30, -0.2, 45.2], 48), 'Everyone bobbing in the ocean; the car sinks. Lou, out of his bucket, is suddenly FAST.', (s) => {
    s.music('payoff', 0.2);
    for (const p of ['duchess', 'greg', 'lou']) s.attach(p, null, null, null, 0);
    s.place('duchess', OC.duchess, 0.6, 0); s.pose('duchess', 'swim', 0, 0.01); s.expr('duchess', 'blank', 0, true);
    s.place('greg', OC.greg, -0.4, 0); s.pose('greg', 'swim', 0, 0.01); s.expr('greg', 'neutral', 0, true);
    s.place('rex', [60, 0, 40], 0, 0); s.attach('rex', null, null, null, 0);
    s.state('lou', 'hide', BUCKET, 0); s.pose('lou', 'up', 0, 0.01); s.expr('lou', 'happy', 0, true);
    // Lou zooms in circles
    const c = [-30, WY - 0.95, 46.6];
    for (let i = 0; i <= 24; i++) { const a = i * 0.65; const pos = [c[0] + Math.cos(a) * 1.6, c[1], c[2] + Math.sin(a) * 1.0]; if (i === 0) s.place('lou', pos, 0, 0); else s.move('lou', pos, (i - 1) * 0.15, 0.15, { ease: 'lin' }); }
    s.place('getawayCar', [-30, -1.2, 45.5], 0, 0); s.move('getawayCar', [-30, -3.5, 45.5], 0, 3.5, { face: false });
    for (let i = 0; i < 4; i++) s.burst('bubbles', [-30 + (i % 2) * 0.6, -0.4, 45.5], 0.3 + i * 0.8, { n: 10, w: 1.5 });
    s.sfx('bubbles', 0.3, 0.6);
    s.say('lou', '...finally... I\'m *FAST!*', 0.6, { rate: 0.18 });
  });
  E.shot('S47', 3.0, fc('rex', OC.rex, PI, { h: 0.85, dist: 2.2, up: 0.2 }), 'Rex paddles up, cap on: you\'re all under arrest.', (s) => {
    s.place('rex', OC.rex, PI, 0); s.pose('rex', 'swim', 0, 0.01); s.expr('rex', 'angry', 0, true);
    s.place('lou', [-30.4, WY - 0.95, 46.4], 0, 0);
    s.say('rex', 'You\'re all... under... *arrest!*', 0.2);
  });
  E.shot('S48', 2.8, fc('duchess', OC.duchess, 0.6 + PI * 0, { h: 0.75, dist: 2.0, up: 0.25 }), 'Duchess holds up the cookie: share?', (s) => {
    s.expr('duchess', 'smug', 0.1);
    s.say('duchess', 'Unless... we *share?*', 0.2);
  });
  E.shot('S49', 1.8, fc('rex', OC.rex, PI, { h: 0.85, dist: 2.0, up: 0.2 }), 'Rex: deal.', (s) => {
    s.expr('rex', 'happy', 0.1); s.state('rex', 'wag', true, 0.1);
    s.say('rex', '...*deal.*', 0.25);
  });
  E.shot('S50', 4.4, CAM.still([-25.2, 1.3, 50.5], [-30, -0.2, 45.2], 48), 'MISSION PASSED?… Greg eats the cookie. MISSION FAILED.', (s) => {
    s.mission({ title: 'MISSION PASSED?', sub: 'MISSION', color: '#7dff7a' }, 0.1); s.sfx('mission', 0.1, 0.7);
    s.move('greg', [-31.2, WY - 0.55, 44.6], 1.0, 0.35, { ease: 'in' });
    s.attach('goldCookie', null, null, null, 1.35); s.vis('goldCookie', false, 1.4); s.burst('gold', [-31.4, 0.2, 44.4], 1.4, { n: 18 }); s.sfx('munch', 1.35, 1.0);
    chew('greg', s.t0 + 1.4, 1.2);
    s.expr('greg', 'happy', 1.5, true);
    s.mission({ title: 'MISSION FAILED', sub: 'MISSION', color: '#ff4a4a' }, 1.9); s.sfx('fail', 1.9, 0.9);
    for (const p of ['duchess', 'rex', 'lou']) s.expr(p, 'blank', 2.0, true);
    s.mission(null, 3.8);
  });

  // ======================= BUTTON: THE PIER =======================
  const PY = 0.15;
  const PIER = { ava: [-30, PY, 21], rex: [-31.3, PY, 18.6], duchess: [-30.1, PY, 18.3], greg: [-28.7, PY, 18.6], lou: [-30.6, PY, 17.2], pico: [-29.0, 1.6, 17.6] };
  E.shot('S51', 3.0, CAM.still([-25, 1.9, 21.5], [-30, 1.0, 19.2], 44), 'On the pier, soaking wet. "So… how was GTA 6?"', (s) => {
    s.music('end', 0); s.stars(0, 0);
    for (const p of ['rex', 'duchess', 'greg', 'lou', 'pico', 'ava']) s.attach(p, null, null, null, 0);
    s.state('lou', 'hide', [], 0);
    for (const [p, pos] of Object.entries(PIER)) {
      if (p === 'ava') continue;
      s.place(p, pos, 0, 0); s.pose(p, p === 'lou' ? 'up' : p === 'pico' ? 'fly' : p === 'greg' ? 'stand' : 'sit', 0, 0.01); s.expr(p, 'neutral', 0, true);
    }
    s.place('ava', PIER.ava, PI, 0); s.pose('ava', 'holdCard', 0, 0.01); s.expr('ava', 'happy', 0, true);
    s.vis('controller', true, 0); s.attach('controller', 'ava', 'handA', [0, -0.08, 0.12], 0, [1.1, 0, 0]);
    s.burst('water', [-30.2, 0.4, 18.4], 0.1, { n: 12, w: 2.5, spread: 0.2, life: 0.8 });
    s.say('ava', 'So... how was *GTA 6?*', 0.3);
  });
  E.shot('S52', 1.8, fc('duchess', PIER.duchess, 0, { dist: 2.0 }), 'Duchess: five stars.', (s) => {
    s.expr('duchess', 'smug', 0.05, true);
    s.say('duchess', '*Five* stars.', 0.2);
  });
  E.shot('S53', 1.8, fc('rex', PIER.rex, 0, { dist: 2.0 }), 'Rex: five stars!', (s) => {
    s.expr('rex', 'happy', 0.05, true); s.state('rex', 'wag', true, 0.05);
    s.say('rex', 'Five *stars!*', 0.2); s.sfx('bark', 1.0, 0.5);
  });
  E.shot('S54', 2.8, CAM.still([-26.2, 1.6, 22.8], [-29.6, 1.1, 20], 42), 'Greg eats Ava\'s controller. One star.', (s) => {
    s.place('greg', [-29.2, PY, 20.0], -0.3 + PI, 0); s.pose('greg', 'ram', 0.3, 0.15);
    s.attach('controller', null, null, null, 0.6); s.vis('controller', false, 0.65); s.burst('crumbs', [-29.6, 1.0, 20.6], 0.65, { n: 14 }); s.sfx('munch', 0.6, 1.0);
    chew('greg', s.t0 + 0.65, 1.4);
    s.pose('greg', 'stand', 0.9); s.expr('greg', 'happy', 0.9, true);
    s.pose('ava', 'stand', 0.7); s.expr('ava', 'blank', 0.8, true);
    s.stars(1, 1.3); s.sfx('star', 1.3, 0.8);
  });
  E.shot('S55', 6.2, CAM.dolly([-23, 1.8, 24], [-32, 1.0, 40], [-22, 5.5, 26], [-34, 2.5, 60], 48, 52), 'End card: NEXT EPISODE: GTA 7 IN MINECRAFT (COMING 2039). Fade.', (s) => {
    s.stars(0, 0.2);
    s.card('NEXT EPISODE:\nGTA 7 IN MINECRAFT\n(COMING 2039)', 0.3); s.sfx('fanfare', 0.3, 0.5);
    s.card(null, 5.4);
    s.fade(1, 5.5, 0.6);
  });
}
