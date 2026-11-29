// Set: sunset beach city ("Block City") for EP02. Road along X, buildings north (-Z), beach and ocean south (+Z).
import * as THREE from 'three';
import { canvas, noisy, rng, texFromCanvas, hashStr } from '../textures.js';

export const CITY = {
  roadZ: 0, roadHalf: 3.2, walkTo: 5.0, sandTo: 12.5, waterY: -0.35,
  bank: { x: 14, z: -9.5, door: [14, 0, -5.55] },
  billboard: [-2, 0, -8.5],
  pier: { x: -30, z0: 5, z1: 30, w: 4.4 },
  ramp: { z0: 26, z1: 30, h: 1.6 },
  stand: [-10, 0, 4.0],
  table: [24, 0, 4.2],
  roof: { x: 32, z: -12, h: 9 },
};

const tcache = new Map();
function T(key, w, h, draw, rep) {
  const k = key + (rep ? rep.join('x') : '');
  if (!tcache.has(k)) tcache.set(k, texFromCanvas(canvas(w, h, draw), rep));
  return tcache.get(k);
}
const lam = (opts) => new THREE.MeshLambertMaterial(opts);
const tex = {
  asphalt: (rep) => T('asphalt', 16, 16, (g) => { const R = rng(21); noisy(g, 0, 0, 16, 16, '#4a4a52', 0.1, R); for (let i = 0; i < 10; i++) { g.fillStyle = '#5c5c66'; g.fillRect((R() * 16) | 0, (R() * 16) | 0, 1, 1); } }, rep),
  sand: (rep) => T('sand', 16, 16, (g) => { const R = rng(22); noisy(g, 0, 0, 16, 16, '#e9d29a', 0.07, R); for (let i = 0; i < 12; i++) { g.fillStyle = '#d8bd80'; g.fillRect((R() * 16) | 0, (R() * 16) | 0, 1, 1); } }, rep),
  walk: (rep) => T('walk', 16, 16, (g) => { noisy(g, 0, 0, 16, 16, '#c9c4bc', 0.05, rng(23)); g.fillStyle = '#a8a39b'; g.fillRect(0, 0, 16, 1); g.fillRect(0, 0, 1, 16); }, rep),
  planks: (rep) => T('pierplanks', 16, 16, (g) => { noisy(g, 0, 0, 16, 16, '#9a7148', 0.08, rng(24)); g.fillStyle = '#6e4d2e'; for (let y = 3; y < 16; y += 4) g.fillRect(0, y, 16, 1); }, rep),
  water: (rep) => T('water', 16, 16, (g) => { const R = rng(25); noisy(g, 0, 0, 16, 16, '#2f7fd0', 0.08, R); for (let i = 0; i < 14; i++) { g.fillStyle = 'rgba(255,255,255,0.35)'; g.fillRect((R() * 14) | 0, (R() * 16) | 0, 2 + ((R() * 2) | 0), 1); } }, rep),
  facade: (col, rep) => T('facade' + col, 16, 16, (g) => {
    noisy(g, 0, 0, 16, 16, col, 0.05, rng(hashStr(col)));
    for (let y = 2; y < 16; y += 7) for (let x = 2; x < 16; x += 7) { g.fillStyle = '#2b3a55'; g.fillRect(x, y, 5, 4); g.fillStyle = '#8fb9e8'; g.fillRect(x + 1, y + 1, 3, 2); g.fillStyle = '#ffd38a'; if ((x + y) % 3 === 0) g.fillRect(x + 1, y + 1, 3, 2); }
  }, rep),
  leaves: (rep) => T('palm', 16, 16, (g) => { noisy(g, 0, 0, 16, 16, '#3c9a3a', 0.15, rng(26)); g.fillStyle = '#2b7a2b'; for (let x = 0; x < 16; x += 2) g.fillRect(x, 7, 1, 2); }, rep),
  trunk: (rep) => T('palmtrunk', 16, 16, (g) => { noisy(g, 0, 0, 16, 16, '#9c7a4e', 0.1, rng(27)); g.fillStyle = '#7a5a34'; for (let y = 0; y < 16; y += 4) g.fillRect(0, y, 16, 1); }, rep),
};

function box(w, h, d, mat) {
  const m = new THREE.Mesh(new THREE.BoxGeometry(w, h, d), mat);
  m.castShadow = true; m.receiveShadow = true;
  return m;
}
function put(o, x, y, z) { o.position.set(x, y, z); return o; }
function textTex(lines, w, h, o = {}) {
  return texFromCanvas(canvas(w, h, (g) => {
    g.fillStyle = o.bg ?? '#ffffff'; g.fillRect(0, 0, w, h);
    if (o.border) { g.fillStyle = o.border; g.fillRect(0, 0, w, 3); g.fillRect(0, h - 3, w, 3); g.fillRect(0, 0, 3, h); g.fillRect(w - 3, 0, 3, h); }
    g.textAlign = 'center'; g.textBaseline = 'middle';
    lines.forEach(([txt, size, col, y]) => { g.font = `${size}px "Press Start 2P"`; g.fillStyle = col; g.fillText(txt, w / 2, y); });
  }));
}

// ---------------------------------------------------------------- vehicles
// Faces +Z. Driver seat on the car's left (+X). Seats: driver [0.45,0.55,-0.1], passenger [-0.45,0.55,-0.1], back [±0.45,0.55,-1.2]
export function makeCar(kind) {
  const g = new THREE.Group();
  const C = { getaway: ['#ff5fa8', '#ffffff'], police: ['#f4f4f4', '#1b1f2a'], parked: ['#2fb5a8', '#e8e8e8'] }[kind];
  const body = lam({ color: C[0] }), trim = lam({ color: C[1] }), black = lam({ color: '#1a1a1a' }), seat = lam({ color: kind === 'getaway' ? '#f7f2e6' : '#3a3a3a' });
  g.add(put(box(2.0, 0.55, 4.2, body), 0, 0.62, 0));
  g.add(put(box(2.04, 0.14, 4.24, trim), 0, 0.42, 0));
  g.add(put(box(1.9, 0.25, 1.3, body), 0, 0.98, 1.4));            // hood
  g.add(put(box(1.9, 0.25, 0.9, body), 0, 0.98, -1.75));           // trunk
  [[0.62, 0.86, 2.11, '#fff7c2'], [-0.62, 0.86, 2.11, '#fff7c2'], [0.66, 0.86, -2.11, '#ff3b3b'], [-0.66, 0.86, -2.11, '#ff3b3b']].forEach(([x, y, z, c]) => g.add(put(box(0.36, 0.16, 0.04, lam({ color: c, emissive: c, emissiveIntensity: 0.6 })), x, y, z)));
  const wheels = [];
  for (const [x, z] of [[0.98, 1.35], [-0.98, 1.35], [0.98, -1.35], [-0.98, -1.35]]) {
    const w = new THREE.Group(); put(w, x, 0.36, z);
    w.add(box(0.32, 0.72, 0.72, black));
    w.add(box(0.34, 0.3, 0.3, lam({ color: '#bdbdbd' })));
    g.add(w); wheels.push(w);
  }
  if (kind === 'getaway') {
    g.add(put(box(1.9, 0.5, 0.08, lam({ color: '#9fd6ff', transparent: true, opacity: 0.45 })), 0, 1.3, 0.72));
    g.add(put(box(1.94, 0.06, 0.12, trim), 0, 1.56, 0.72));
    [[0.45, -0.1], [-0.45, -0.1], [0.45, -1.2], [-0.45, -1.2]].forEach(([x, z]) => { g.add(put(box(0.7, 0.18, 0.7, seat), x, 0.98, z)); g.add(put(box(0.7, 0.6, 0.16, seat), x, 1.25, z - 0.36)); });
    g.add(put(box(0.06, 0.06, 0.5, lam({ color: '#ffffff' })), 0.98, 0.92, 0)); // side stripe accent
  } else {
    // closed cabin with dark glass
    const glass = lam({ color: '#1f2b3a' });
    g.add(put(box(1.84, 0.62, 2.1, kind === 'police' ? trim : body), 0, 1.22, -0.25));
    g.add(put(box(1.86, 0.4, 1.7, glass), 0, 1.25, -0.25));
    g.add(put(box(1.7, 0.08, 2.1, kind === 'police' ? lam({ color: '#f4f4f4' }) : body), 0, 1.57, -0.25));
    [[0.45, -0.1], [-0.45, -0.1]].forEach(([x, z]) => g.add(put(box(0.7, 0.18, 0.7, seat), x, 0.98, z)));
  }
  const lights = [];
  if (kind === 'police') {
    const red = lam({ color: '#ff2b2b', emissive: '#ff2b2b', emissiveIntensity: 0.2 });
    const blue = lam({ color: '#2b6bff', emissive: '#2b6bff', emissiveIntensity: 0.2 });
    g.add(put(box(0.55, 0.2, 0.4, red), 0.32, 1.71, -0.25)); g.add(put(box(0.55, 0.2, 0.4, blue), -0.32, 1.71, -0.25));
    lights.push(red, blue);
    const door = textTex([['K-9', 14, '#1b1f2a', 14], ['UNIT', 10, '#1b1f2a', 30]], 48, 40, { bg: '#f4f4f4' });
    [1.011, -1.011].forEach((x) => { const p = new THREE.Mesh(new THREE.PlaneGeometry(1.0, 0.5), lam({ map: door })); p.position.set(x, 0.66, 0.1); p.rotation.y = x > 0 ? Math.PI / 2 : -Math.PI / 2; g.add(p); });
  }
  g.add(put(box(0.05, 0.3, 0.3, black), 0.45, 1.2, 0.35)); // steering wheel
  g.userData.wheels = wheels;
  g.userData.lights = lights;
  g.userData.update = (t, st, speed, dist) => {
    wheels.forEach((w) => (w.rotation.x = dist / 0.36));
    const siren = st('siren', false);
    lights.forEach((m, i) => { m.emissiveIntensity = siren ? (Math.sin(t * 14 + i * Math.PI) > 0 ? 2.2 : 0.05) : 0.2; });
  };
  return g;
}

function palm(scene, x, z, h, R) {
  const g = new THREE.Group();
  let px = 0, pz = 0;
  const lean = (R() - 0.5) * 0.25;
  for (let i = 0; i < h; i++) { const seg = box(0.55, 1.0, 0.55, lam({ map: tex.trunk() })); px += lean; seg.position.set(px, i + 0.5, pz); g.add(seg); }
  const top = new THREE.Vector3(px, h, pz);
  const lm = lam({ map: tex.leaves() });
  for (let k = 0; k < 6; k++) {
    const a = (k / 6) * Math.PI * 2 + R();
    const leaf = new THREE.Group();
    const p1 = box(2.4, 0.14, 0.8, lm); p1.position.set(1.2, 0, 0); leaf.add(p1);
    const p2 = box(1.4, 0.14, 0.7, lm); p2.position.set(2.8, -0.45, 0); p2.rotation.z = -0.5; leaf.add(p2);
    leaf.position.copy(top); leaf.rotation.y = a; leaf.rotation.z = -0.2;
    g.add(leaf);
  }
  g.add(put(box(0.5, 0.5, 0.5, lam({ color: '#6b4a22' })), px + 0.3, h - 0.3, 0.2));
  g.position.set(x, 0, z); scene.add(g);
}

export function buildCity(scene, W, { R }) {
  const C = CITY;
  // ground: sand everywhere, then road / sidewalks / plaza on top
  const sand = new THREE.Mesh(new THREE.PlaneGeometry(400, 400), lam({ map: tex.sand([200, 200]) }));
  sand.rotation.x = -Math.PI / 2; sand.position.set(0, -0.01, -188 + C.sandTo); sand.receiveShadow = true; scene.add(sand);
  const road = box(240, 0.06, C.roadHalf * 2, lam({ map: tex.asphalt([120, 3]) })); road.position.set(0, 0.0, C.roadZ); road.castShadow = false; scene.add(road);
  for (let x = -118; x < 120; x += 4) scene.add(put(box(2, 0.02, 0.18, lam({ color: '#f2d43a' })), x, 0.04, 0));
  [[-1, -C.roadHalf - 0.9], [1, C.roadHalf + 0.9]].forEach(([s, z]) => { const w = box(240, 0.16, 1.8, lam({ map: tex.walk([120, 1]) })); w.position.set(0, 0.08, z); w.castShadow = false; scene.add(w); });
  const plaza = box(240, 0.05, 30, lam({ map: tex.walk([60, 8]) })); plaza.position.set(0, 0.01, -20); plaza.castShadow = false; scene.add(plaza);

  // ocean
  const water = new THREE.Mesh(new THREE.PlaneGeometry(600, 300), lam({ map: tex.water([200, 100]), transparent: true, opacity: 0.93, emissive: '#1a4f8a', emissiveIntensity: 0.25 }));
  water.rotation.x = -Math.PI / 2; water.position.set(0, C.waterY, C.sandTo + 150); scene.add(water);
  W.water = water;
  // sand edge drop to water
  const lip = box(400, 0.6, 0.5, lam({ map: tex.sand([200, 1]) })); lip.position.set(0, -0.3, C.sandTo); scene.add(lip);

  // buildings north of the road
  const pastel = ['#f7a8c4', '#9ad7e8', '#f9d48b', '#b9a8f2', '#a8e6b8', '#f7c19a', '#e8e8e8'];
  let x = -70;
  while (x < 70) {
    const w = 6 + ((R() * 5) | 0), h = 7 + ((R() * 14) | 0), d = 8 + ((R() * 4) | 0);
    const bx = x + w / 2;
    if (Math.abs(bx - C.bank.x) < 7) { x = C.bank.x + 6; continue; }
    if (Math.abs(bx - C.billboard[0]) < 5) { x += 9; continue; }
    const col = pastel[(R() * pastel.length) | 0];
    const b = box(w, h, d, lam({ map: tex.facade(col, [w / 2, h / 2]) }));
    b.position.set(bx, h / 2, -6.5 - d / 2); scene.add(b);
    scene.add(put(box(w + 0.3, 0.3, d + 0.3, lam({ color: '#ffffff' })), bx, h + 0.15, -6.5 - d / 2));
    x += w + 0.6;
  }
  // rooftop where Ava presents (flat, with a parapet)
  const rf = C.roof;
  // Cookie Bank: columns, sign, breakable door
  const bk = C.bank;
  scene.add(put(box(11, 9, 8, lam({ map: tex.facade('#f2ead8', [5, 4]) })), bk.x, 4.5, bk.z));
  scene.add(put(box(12, 1.2, 9, lam({ color: '#e0d2b0' })), bk.x, 9.6, bk.z));
  for (const dx of [-4.5, -2.6, 2.6, 4.5]) scene.add(put(box(0.8, 6.5, 0.8, lam({ color: '#fffaf0' })), bk.x + dx, 3.25, bk.z + 4.2));
  scene.add(put(box(11.5, 0.8, 1.2, lam({ color: '#fffaf0' })), bk.x, 6.9, bk.z + 4.3));
  const signT = textTex([['COOKIE BANK', 12, '#7a4a12', 16]], 160, 32, { bg: '#ffe9a8', border: '#c99a2e' });
  scene.add(put(new THREE.Mesh(new THREE.PlaneGeometry(7, 1.4), lam({ map: signT })), bk.x, 7.9, bk.z + 4.31));
  const door = new THREE.Group();
  door.add(put(box(3.2, 4.2, 0.3, lam({ color: '#7d858f' })), 0, 2.1, 0));
  door.add(put(box(1.2, 1.2, 0.34, lam({ color: '#c9a227' })), 0, 2.3, 0));
  scene.add(door); W.props.bankDoor = door;
  scene.add(put(box(3.4, 4.4, 0.2, lam({ color: '#1a1a1a' })), bk.door[0], 2.2, bk.door[2] - 0.2));

  // billboard
  const bb = C.billboard;
  const bbT = texFromCanvas(canvas(192, 96, (g) => {
    const gr = g.createLinearGradient(0, 0, 0, 96); gr.addColorStop(0, '#ff7a3d'); gr.addColorStop(1, '#a23cff'); g.fillStyle = gr; g.fillRect(0, 0, 192, 96);
    g.fillStyle = '#ffffff'; g.textAlign = 'center'; g.font = '30px "Press Start 2P"'; g.fillText('GTA 6', 96, 46);
    g.font = '14px "Press Start 2P"'; g.fillStyle = '#ffe14a'; g.fillText('OUT NOW!', 96, 76);
  }));
  scene.add(put(box(0.5, 9, 0.5, lam({ color: '#555555' })), bb[0] - 3, 4.5, bb[2]));
  scene.add(put(box(0.5, 9, 0.5, lam({ color: '#555555' })), bb[0] + 3, 4.5, bb[2]));
  const board = box(10, 5, 0.4, [0, 0, 0, 0, 0, 0].map((_, i) => (i === 4 ? lam({ map: bbT, emissive: '#ffffff', emissiveMap: bbT, emissiveIntensity: 0.35 }) : lam({ color: '#333333' }))));
  board.position.set(bb[0], 9.5, bb[2]); scene.add(board);

  // palms along the beach + sidewalk
  for (let px = -60; px <= 60; px += 7) { if (Math.abs(px - C.pier.x) < 4) continue; palm(scene, px + (R() - 0.5) * 2, 7.5 + R() * 3, 5 + ((R() * 3) | 0), R); }
  for (let px = -55; px <= 55; px += 14) { if (Math.abs(px - C.bank.x) < 8 || Math.abs(px - bb[0]) < 6) continue; palm(scene, px, -5.2, 6, R); }

  // pier + ramp
  const P = C.pier;
  const deck = box(P.w, 0.3, P.z1 - P.z0, lam({ map: tex.planks([2, (P.z1 - P.z0) / 2]) })); deck.position.set(P.x, 0.0, (P.z0 + P.z1) / 2); scene.add(deck);
  for (let z = P.z0 + 8; z <= P.z1; z += 4) for (const dx of [-P.w / 2, P.w / 2]) scene.add(put(box(0.35, 2.5, 0.35, lam({ color: '#6e4d2e' })), P.x + dx, -1.2, z));
  for (const dx of [-P.w / 2, P.w / 2]) scene.add(put(box(0.15, 0.6, P.z1 - P.z0 - 6, lam({ color: '#8a6a3e' })), P.x + dx, 0.45, (P.z0 + P.z1) / 2 + 1.5));
  const rp = C.ramp, rlen = Math.hypot(rp.z1 - rp.z0, rp.h);
  const ramp = box(P.w - 0.6, 0.25, rlen, lam({ map: tex.planks([2, 2]) }));
  ramp.position.set(P.x, rp.h / 2 + 0.1, (rp.z0 + rp.z1) / 2); ramp.rotation.x = -Math.atan2(rp.h, rp.z1 - rp.z0); scene.add(ramp);
  scene.add(put(box(P.w - 0.6, rp.h, 0.3, lam({ color: '#6e4d2e' })), P.x, rp.h / 2, rp.z1 - 0.15));

  // melon stand (breakable)
  const stand = new THREE.Group();
  stand.add(put(box(2.6, 0.9, 1.2, lam({ color: '#9a7148' })), 0, 0.45, 0));
  stand.add(put(box(2.8, 0.12, 1.6, lam({ color: '#e8473f' })), 0, 2.1, 0));
  [[-1.25, 0], [1.25, 0]].forEach(([dx]) => stand.add(put(box(0.12, 1.2, 0.12, lam({ color: '#6e4d2e' })), dx, 1.5, 0)));
  for (let i = 0; i < 5; i++) stand.add(put(box(0.45, 0.45, 0.45, lam({ map: T('melon', 8, 8, (g) => { noisy(g, 0, 0, 8, 8, '#4c9a2a', 0.1, rng(31)); g.fillStyle = '#2f6b18'; g.fillRect(0, 0, 1, 8); g.fillRect(3, 0, 1, 8); g.fillRect(6, 0, 1, 8); }) })), -0.9 + i * 0.45, 1.12, 0));
  scene.add(stand); W.props.melonStand = stand;

  // heist table + blueprint
  const tb = new THREE.Group();
  tb.add(put(box(2.2, 0.12, 1.3, lam({ color: '#8a6a3e' })), 0, 0.85, 0));
  [[-0.95, -0.5], [0.95, -0.5], [-0.95, 0.5], [0.95, 0.5]].forEach(([x2, z2]) => tb.add(put(box(0.12, 0.85, 0.12, lam({ color: '#6e4d2e' })), x2, 0.42, z2)));
  const bp = texFromCanvas(canvas(64, 40, (g) => {
    g.fillStyle = '#2a5db0'; g.fillRect(0, 0, 64, 40); g.strokeStyle = '#cfe3ff'; g.lineWidth = 1;
    for (let i = 4; i < 64; i += 6) { g.beginPath(); g.moveTo(i, 0); g.lineTo(i, 40); g.globalAlpha = 0.25; g.stroke(); g.globalAlpha = 1; }
    g.strokeRect(8, 8, 26, 18); g.strokeRect(40, 12, 16, 16);
    g.fillStyle = '#ffd34a'; g.beginPath(); g.arc(48, 20, 4, 0, Math.PI * 2); g.fill();
    g.strokeStyle = '#ff5a7a'; g.lineWidth = 2; g.beginPath(); g.moveTo(14, 32); g.lineTo(30, 30); g.lineTo(44, 22); g.stroke();
    g.fillStyle = '#ffffff'; g.font = '5px "Press Start 2P"'; g.fillText('BANK', 10, 20);
  }));
  const paper = new THREE.Mesh(new THREE.BoxGeometry(1.6, 0.02, 1.0), [0, 0, 0, 0, 0, 0].map((_, i) => (i === 2 ? lam({ map: bp }) : lam({ color: '#2a5db0' }))));
  paper.position.set(0, 0.92, 0); tb.add(paper);
  scene.add(tb); W.props.heistTable = tb;

  // laser grid in front of the bank door (Duchess slinks through it)
  const lasers = new THREE.Group();
  const lm = lam({ color: '#ff2b2b', emissive: '#ff2b2b', emissiveIntensity: 1.6, transparent: true, opacity: 0.85 });
  [[0.35, 0.25], [0.9, -0.3], [1.5, 0.35], [2.1, -0.2], [0.6, 0.0], [1.2, 0.1]].forEach(([y, rz], i) => {
    const b = new THREE.Mesh(new THREE.BoxGeometry(5.2, 0.05, 0.05), lm); b.position.set(0, y, (i % 3) * 0.6); b.rotation.z = rz; lasers.add(b);
  });
  for (const dx of [-2.8, 2.8]) lasers.add(put(box(0.3, 2.6, 0.3, lam({ color: '#3a3a3a' })), dx, 1.3, 0.6));
  scene.add(lasers); W.props.lasers = lasers;

  // cars
  for (const k of ['getaway', 'police', 'parked']) { const c = makeCar(k); scene.add(c); W.props[k + 'Car'] = c; }

  // small props
  const gold = new THREE.Group();
  const gc = box(0.45, 0.1, 0.45, lam({ map: T('goldcookie', 8, 8, (g) => { noisy(g, 0, 0, 8, 8, '#f4c430', 0.12, rng(33)); g.fillStyle = '#b8860b'; [[2, 2], [5, 3], [3, 5], [6, 6]].forEach(([a, b]) => g.fillRect(a, b, 1, 1)); }), emissive: '#ffcf33', emissiveIntensity: 0.6 }));
  gold.add(gc); scene.add(gold); W.props.goldCookie = gold;
  const cap = new THREE.Group();
  cap.add(put(box(0.62, 0.22, 0.62, lam({ color: '#1f3a8a' })), 0, 0.11, 0));
  cap.add(put(box(0.62, 0.05, 0.3, lam({ color: '#111a3a' })), 0, 0.02, 0.42));
  cap.add(put(box(0.16, 0.14, 0.04, lam({ color: '#f4c430', emissive: '#f4c430', emissiveIntensity: 0.3 })), 0, 0.14, 0.32));
  scene.add(cap); W.props.policeCap = cap;
  const pad = new THREE.Group();
  pad.add(box(0.5, 0.12, 0.28, lam({ color: '#2a2a2e' })));
  pad.add(put(box(0.08, 0.04, 0.08, lam({ color: '#ff5a7a' })), 0.15, 0.08, 0)); pad.add(put(box(0.12, 0.04, 0.04, lam({ color: '#aaaaaa' })), -0.15, 0.08, 0));
  scene.add(pad); W.props.controller = pad;
  const mic = new THREE.Group();
  mic.add(put(box(0.06, 0.3, 0.06, lam({ color: '#222222' })), 0, -0.1, 0));
  mic.add(put(box(0.14, 0.14, 0.14, lam({ color: '#9a9a9a' })), 0, 0.08, 0));
  mic.add(put(box(0.16, 0.08, 0.02, lam({ color: '#e8473f' })), 0, -0.05, 0.05));
  scene.add(mic); W.props.mic = mic;

  // per-frame: animate water
  W.update = (t) => { const m = W.water.material.map; m.offset.set((t * 0.02) % 1, (t * 0.035) % 1); };
  return W;
}
