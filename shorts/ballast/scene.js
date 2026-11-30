// "Why Ships Fill Themselves With Seawater" — cartoon skit scene (three.js r160)
// Rendered frame-by-frame by render.js via headless Chromium.
import * as THREE from './node_modules/three/build/three.module.js';

const W = 1080, H = 1920;
const D = window.DATA;                 // {timings, mouth}
const SEG = D.timings.segments;
const S = SEG.map(s => s.start), E = SEG.map(s => s.end);
const END = D.timings.duration + 0.8;

const renderer = new THREE.WebGLRenderer({ antialias: true, preserveDrawingBuffer: true });
renderer.setSize(W, H); renderer.setPixelRatio(1);
renderer.shadowMap.enabled = true; renderer.shadowMap.type = THREE.PCFSoftShadowMap;
renderer.outputColorSpace = THREE.SRGBColorSpace;
renderer.toneMapping = THREE.ACESFilmicToneMapping; renderer.toneMappingExposure = 1.05;
document.body.appendChild(renderer.domElement);

const scene = new THREE.Scene();
const camera = new THREE.PerspectiveCamera(38, W / H, 0.1, 4000);
scene.fog = new THREE.Fog(0xbfe3f5, 120, 900);

// ---------------------------------------------------------------- utils
const lerp = (a, b, k) => a + (b - a) * k;
const clamp01 = x => Math.max(0, Math.min(1, x));
const ease = x => { x = clamp01(x); return x * x * (3 - 2 * x); };
const V = (x, y, z) => new THREE.Vector3(x, y, z);
const lerpV = (a, b, k) => a.clone().lerp(b, k);
const col = c => new THREE.Color(c);
function std(color, o = {}) { return new THREE.MeshStandardMaterial({ color, roughness: o.r ?? 0.6, metalness: o.m ?? 0, flatShading: o.flat ?? false, transparent: o.t ?? false, opacity: o.op ?? 1, emissive: o.em ?? 0x000000, emissiveIntensity: o.ei ?? 1, side: o.side ?? THREE.FrontSide }); }
function mesh(geo, mat, cast = true, recv = true) { const m = new THREE.Mesh(geo, mat); m.castShadow = cast; m.receiveShadow = recv; return m; }
function boxM(w, h, d, mat) { return mesh(new THREE.BoxGeometry(w, h, d), mat); }
function cylM(rt, rb, h, mat, seg = 24) { return mesh(new THREE.CylinderGeometry(rt, rb, h, seg), mat); }
function sphM(r, mat, ws = 24, hs = 16) { return mesh(new THREE.SphereGeometry(r, ws, hs), mat); }
const OUTLINE = new THREE.MeshBasicMaterial({ color: 0x111111, side: THREE.BackSide });
function outlined(m, s = 1.06) { const o = new THREE.Mesh(m.geometry, OUTLINE); o.scale.setScalar(s); m.add(o); return m; }
function canvasTex(w, h, draw) { const c = document.createElement('canvas'); c.width = w; c.height = h; draw(c.getContext('2d'), w, h); const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace; t.anisotropy = 8; return t; }

// ---------------------------------------------------------------- sky, lights
const skyU = { top: { value: col(0x3d8fd6) }, bot: { value: col(0xcfeaf7) } };
const sky = new THREE.Mesh(new THREE.SphereGeometry(2500, 32, 16), new THREE.ShaderMaterial({
  side: THREE.BackSide, depthWrite: false, fog: false, uniforms: skyU,
  vertexShader: 'varying vec3 vP; void main(){ vP = normalize(position); gl_Position = projectionMatrix*modelViewMatrix*vec4(position,1.); }',
  fragmentShader: 'uniform vec3 top; uniform vec3 bot; varying vec3 vP; void main(){ float k = smoothstep(-0.05, 0.6, vP.y); gl_FragColor = vec4(mix(bot, top, k), 1.); }'
}));
scene.add(sky);
const hemi = new THREE.HemisphereLight(0xdff3ff, 0x5a6b55, 1.1); scene.add(hemi);
const sun = new THREE.DirectionalLight(0xfff1dc, 2.6); sun.castShadow = true;
sun.shadow.mapSize.set(2048, 2048); sun.shadow.bias = -0.0004; sun.shadow.normalBias = 0.02;
Object.assign(sun.shadow.camera, { left: -40, right: 40, top: 40, bottom: -40, near: 1, far: 300 });
scene.add(sun); scene.add(sun.target);
const flash = new THREE.AmbientLight(0xdde8ff, 0); scene.add(flash);

// ---------------------------------------------------------------- ocean
const OCEAN_N = 200, OCEAN_SIZE = 900;
const oceanGeo = new THREE.PlaneGeometry(OCEAN_SIZE, OCEAN_SIZE, OCEAN_N, OCEAN_N); oceanGeo.rotateX(-Math.PI / 2);
const oceanBase = oceanGeo.attributes.position.array.slice();
const oceanMat = std(0x1d86b0, { r: 0.18, m: 0.05, flat: true });
const ocean = mesh(oceanGeo, oceanMat, false, true); scene.add(ocean);
let STORM = 0, T = 0;
function waveH(x, z, t) {
  const A = 0.16 + 1.25 * STORM, f = 1 - 0.45 * STORM;
  return A * (Math.sin(0.11 * f * x + 1.1 * t) + 0.7 * Math.sin(0.16 * f * z - 0.8 * t + 1.3) + 0.35 * Math.sin(0.31 * f * (x + 0.6 * z) + 2.0 * t));
}
function updateOcean(cx, cz) {
  const sx = Math.round(cx / 4.5) * 4.5, sz = Math.round(cz / 4.5) * 4.5;
  ocean.position.set(sx, 0, sz);
  const p = oceanGeo.attributes.position.array;
  for (let i = 0; i < p.length; i += 3) p[i + 1] = waveH(oceanBase[i] + sx, oceanBase[i + 2] + sz, T);
  oceanGeo.attributes.position.needsUpdate = true; oceanGeo.computeVertexNormals();
}
// underwater tint plane (seen from below)
const underMat = new THREE.MeshBasicMaterial({ color: 0x2a7fa8, side: THREE.BackSide, transparent: true, opacity: 0.0 });

// ---------------------------------------------------------------- face textures
const faceCache = {};
function faceTex(ch, expr, open) {
  const k = ch.name + expr + (open ? 1 : 0);
  if (faceCache[k]) return faceCache[k];
  const tex = canvasTex(1024, 512, (g, w, h) => {
    g.fillStyle = ch.skin; g.fillRect(0, 0, w, h);
    const cx = 256, cy = 236, ex = 62;
    const eye = (x, sx = 1, sy = 1, look = 0) => {
      g.fillStyle = '#fff'; g.strokeStyle = '#111'; g.lineWidth = 7;
      g.beginPath(); g.ellipse(x, cy, 40 * sx, 50 * sy, 0, 0, Math.PI * 2); g.fill(); g.stroke();
      g.fillStyle = '#111'; g.beginPath(); g.ellipse(x + look, cy + 6, 13 * Math.min(sx, 1.1), 15 * Math.min(sy, 1.1), 0, 0, Math.PI * 2); g.fill();
      g.fillStyle = '#fff'; g.beginPath(); g.arc(x + look + 5, cy, 4, 0, Math.PI * 2); g.fill();
    };
    const closed = (x, up = true) => { g.strokeStyle = '#111'; g.lineWidth = 8; g.beginPath(); g.arc(x, cy + (up ? 10 : -10), 30, up ? Math.PI * 1.1 : 0.1 * Math.PI, up ? Math.PI * 1.9 : 0.9 * Math.PI); g.stroke(); };
    const brow = (x, ang, dy = 0) => { g.save(); g.translate(x, cy - 72 + dy); g.rotate(ang); g.fillStyle = ch.hair || '#2a1a12'; g.beginPath(); g.roundRect(-34, -8, 68, 16, 8); g.fill(); g.restore(); };
    const mouthY = cy + 118;
    const lids = (x) => { g.fillStyle = ch.skin; g.fillRect(x - 46, cy - 58, 92, 50); g.strokeStyle = '#111'; g.lineWidth = 7; g.beginPath(); g.moveTo(x - 40, cy - 8); g.lineTo(x + 40, cy - 8); g.stroke(); };
    // eyes
    if (expr === 'laugh') { closed(cx - ex); closed(cx + ex); }
    else if (expr === 'shock') { eye(cx - ex, 1.15, 1.2); eye(cx + ex, 1.15, 1.2); }
    else { eye(cx - ex, 1, 1, expr === 'smug' ? 8 : 0); eye(cx + ex, 1, 1, expr === 'smug' ? 8 : 0); if (expr === 'smug' || expr === 'tired') { lids(cx - ex); lids(cx + ex); } }
    // brows
    if (expr === 'worried') { brow(cx - ex, 0.35, 4); brow(cx + ex, -0.35, 4); }
    else if (expr === 'angry') { brow(cx - ex, -0.35, 10); brow(cx + ex, 0.35, 10); }
    else if (expr === 'shock') { brow(cx - ex, -0.1, -18); brow(cx + ex, 0.1, -18); }
    else if (expr === 'smug') { brow(cx - ex, 0.0, 6); brow(cx + ex, -0.25, -4); }
    else { brow(cx - ex, 0.08); brow(cx + ex, -0.08); }
    // nose
    g.fillStyle = ch.nose || '#e9a982'; g.beginPath(); g.ellipse(cx, cy + 62, 16, 12, 0, 0, Math.PI * 2); g.fill();
    // mustache
    if (ch.mustache) { g.fillStyle = ch.hair || '#2a1a12'; g.beginPath(); g.ellipse(cx - 30, cy + 86, 36, 13, -0.15, 0, Math.PI * 2); g.ellipse(cx + 30, cy + 86, 36, 13, 0.15, 0, Math.PI * 2); g.fill(); }
    // mouth
    g.strokeStyle = '#111'; g.lineWidth = 8; g.lineCap = 'round';
    const openM = (wd, ht) => { g.fillStyle = '#5a1010'; g.beginPath(); g.ellipse(cx, mouthY, wd, ht, 0, 0, Math.PI * 2); g.fill(); g.stroke(); g.fillStyle = '#e0605a'; g.beginPath(); g.ellipse(cx, mouthY + ht * 0.45, wd * 0.6, ht * 0.4, 0, 0, Math.PI * 2); g.fill(); };
    if (open) openM(expr === 'shock' ? 26 : 30, expr === 'shock' ? 30 : 22);
    else if (expr === 'smile' || expr === 'smug') { g.beginPath(); g.arc(cx + (expr === 'smug' ? 12 : 0), mouthY - 22, 34, 0.2 * Math.PI, 0.8 * Math.PI); g.stroke(); }
    else if (expr === 'laugh') openM(44, 30);
    else if (expr === 'shock') openM(20, 26);
    else if (expr === 'worried') { g.beginPath(); g.moveTo(cx - 30, mouthY); g.quadraticCurveTo(cx - 15, mouthY - 12, cx, mouthY); g.quadraticCurveTo(cx + 15, mouthY + 12, cx + 30, mouthY); g.stroke(); }
    else { g.beginPath(); g.moveTo(cx - 22, mouthY); g.lineTo(cx + 22, mouthY); g.stroke(); }
    if (ch.glasses) { g.strokeStyle = '#222'; g.lineWidth = 9; for (const x of [cx - ex, cx + ex]) { g.beginPath(); g.arc(x, cy + 4, 56, 0, Math.PI * 2); g.stroke(); } g.beginPath(); g.moveTo(cx - 8, cy); g.lineTo(cx + 8, cy); g.stroke(); }
    if (expr === 'worried') { g.fillStyle = '#9fd8ff'; g.beginPath(); g.moveTo(cx + 150, cy - 70); g.quadraticCurveTo(cx + 175, cy - 20, cx + 150, cy - 5); g.quadraticCurveTo(cx + 125, cy - 20, cx + 150, cy - 70); g.fill(); }
    // cheeks
    g.fillStyle = 'rgba(240,120,110,0.25)'; g.beginPath(); g.arc(cx - 115, cy + 70, 26, 0, 7); g.arc(cx + 115, cy + 70, 26, 0, 7); g.fill();
  });
  faceCache[k] = tex; return tex;
}

// ---------------------------------------------------------------- characters
function makeChar(o) {
  const ch = { name: o.name, code: o.code, skin: o.skin || '#f4c9a3', hair: o.hair, nose: o.nose, mustache: o.mustache, glasses: o.glasses, expr: 'neutral', talk: false };
  const g = new THREE.Group(); ch.g = g;
  const black = std(0x151515, { r: 0.5 });
  const coat = std(o.coat, { r: 0.7 });
  // legs + shoes
  for (const s of [-1, 1]) {
    const leg = cylM(0.035, 0.035, 0.62, black, 8); leg.position.set(s * 0.12, 0.33, 0); g.add(leg);
    const shoe = sphM(0.09, black, 12, 8); shoe.scale.set(1, 0.55, 1.6); shoe.position.set(s * 0.12, 0.04, 0.06); g.add(shoe);
  }
  // torso
  const torso = outlined(mesh(new THREE.CapsuleGeometry(0.27, 0.32, 8, 16), coat), 1.07); torso.position.y = 0.92; torso.scale.set(1, 1, 0.82); g.add(torso);
  if (o.scarf) { const sc = mesh(new THREE.TorusGeometry(0.2, 0.06, 8, 20), std(o.scarf, { r: 0.8 })); sc.rotation.x = Math.PI / 2; sc.position.y = 1.2; g.add(sc); }
  // arms (pivot at shoulder)
  ch.arms = [];
  for (const s of [-1, 1]) {
    const piv = new THREE.Group(); piv.position.set(s * 0.3, 1.13, 0); g.add(piv);
    const arm = cylM(0.03, 0.03, 0.55, black, 8); arm.position.y = -0.27; piv.add(arm);
    const hand = sphM(0.075, std(ch.skin === '#f4c9a3' ? 0xf4c9a3 : ch.skin), 12, 8); hand.position.y = -0.56; piv.add(hand);
    piv.rotation.z = s * 0.25; ch.arms.push(piv); piv.userData.hand = hand;
  }
  // head
  const headMat = new THREE.MeshStandardMaterial({ map: faceTex(ch, 'neutral', false), roughness: 0.75 });
  const head = outlined(mesh(new THREE.SphereGeometry(0.46, 48, 32), headMat), 1.045);
  head.scale.set(1, 1.04, 0.95); head.position.y = 1.72; head.rotation.y = -Math.PI / 2 + Math.PI / 2; g.add(head);
  ch.head = head; ch.headMat = headMat;
  // hats
  if (o.hat === 'captain') {
    const top = cylM(0.5, 0.42, 0.2, std(0xf5f5f0, { r: 0.5 })); top.position.y = 2.18; g.add(outlined(top, 1.05));
    const band = cylM(0.43, 0.43, 0.1, std(0x111111)); band.position.y = 2.06; g.add(band);
    const visor = cylM(0.3, 0.3, 0.03, std(0x111111, { r: 0.3 }), 24); visor.scale.set(1, 1, 0.6); visor.position.set(0, 2.02, 0.33); g.add(visor);
    const badge = sphM(0.07, std(0xf2c230, { m: 0.8, r: 0.3 })); badge.scale.z = 0.4; badge.position.set(0, 2.15, 0.45); g.add(badge);
  } else if (o.hat === 'beanie') {
    const b = sphM(0.47, std(o.hatColor, { r: 0.9 }), 32, 16); b.scale.set(1, 0.62, 1); b.position.y = 2.0; g.add(outlined(b, 1.04));
    const rim = mesh(new THREE.TorusGeometry(0.44, 0.07, 10, 32), std(o.hatColor2 || o.hatColor, { r: 0.9 })); rim.rotation.x = Math.PI / 2; rim.position.y = 1.98; g.add(rim);
    const pom = sphM(0.1, std(0xffffff, { r: 1 })); pom.position.y = 2.32; g.add(pom);
  } else if (o.hat === 'cap') {
    const c = sphM(0.47, std(o.hatColor, { r: 0.7 }), 32, 16, ); c.scale.set(1, 0.5, 1); c.position.y = 2.02; g.add(outlined(c, 1.04));
    const v = cylM(0.32, 0.32, 0.03, std(o.hatColor, { r: 0.7 })); v.scale.set(1, 1, 0.55); v.position.set(0, 1.98, 0.38); g.add(v);
    const badge = boxM(0.16, 0.12, 0.02, std(0xf2c230, { m: 0.7, r: 0.3 })); badge.position.set(0, 2.1, 0.45); badge.rotation.x = -0.4; g.add(badge);
  }
  ch.setExpr = (e) => { ch.expr = e; };
  ch.update = (frame) => {
    const m = D.mouth[frame];
    const talking = m && m.sp === ch.code && m.open;
    ch.headMat.map = faceTex(ch, ch.expr, talking ? true : false); ch.headMat.needsUpdate = true;
    ch.head.rotation.z = talking ? Math.sin(frame * 0.9) * 0.04 : 0;
  };
  ch.pose = (name, k = 1, t = 0) => {   // arm poses
    const [L, R] = ch.arms;
    L.rotation.set(0, 0, -0.25); R.rotation.set(0, 0, 0.25);
    if (name === 'wave') { R.rotation.z = 2.6 + Math.sin(t * 9) * 0.35; }
    if (name === 'point') { R.rotation.set(-1.4, 0, 0.1); }
    if (name === 'thumbs') { R.rotation.set(-0.9, 0, 0.9); }
    if (name === 'hips') { L.rotation.z = -0.9; R.rotation.z = 0.9; L.rotation.x = R.rotation.x = 0.4; }
    if (name === 'hold') { L.rotation.set(-1.2, 0, -0.2); R.rotation.set(-1.2, 0, 0.2); }
    if (name === 'shrug') { L.rotation.z = -1.3; R.rotation.z = 1.3; }
    if (name === 'paint') { R.rotation.set(-1.3 + Math.sin(t * 7) * 0.25, 0, 0.3); }
    if (name === 'pull') { L.rotation.set(-1.0 + Math.sin(t * 14) * 0.3, 0, -0.1); R.rotation.set(-1.0 + Math.sin(t * 14 + 1) * 0.3, 0, 0.1); }
    if (name === 'give') { R.rotation.set(-1.3, 0, 0.0); }
    if (name === 'armsup') { L.rotation.z = -2.7 + Math.sin(t * 10) * 0.2; R.rotation.z = 2.7 - Math.sin(t * 10) * 0.2; }
  };
  scene.add(g);
  return ch;
}
const hero = makeChar({ name: 'hero', code: 'H', coat: 0x2f6db5, hat: 'beanie', hatColor: 0xe8532f, hatColor2: 0xc63f22, hair: '#5a3410', scarf: 0xf2c230 });
const boss = makeChar({ name: 'boss', code: 'B', coat: 0x55595e, hat: 'cap', hatColor: 0x1f2b44, glasses: true, hair: '#444', skin: '#e8b996' });
const rival = makeChar({ name: 'rival', code: 'R', coat: 0xb8322e, hat: 'captain', mustache: true, hair: '#1a1210', skin: '#f2c19b' });
const CHARS = [hero, boss, rival];

// props held in hands
function signMesh(text, w, h, bg, fg, font) {
  const tex = canvasTex(512, Math.round(512 * h / w), (g, cw, chh) => { g.fillStyle = bg; g.fillRect(0, 0, cw, chh); g.strokeStyle = '#222'; g.lineWidth = 14; g.strokeRect(7, 7, cw - 14, chh - 14); g.fillStyle = fg; g.font = font; g.textAlign = 'center'; g.textBaseline = 'middle'; const lines = text.split('\n'); lines.forEach((l, i) => g.fillText(l, cw / 2, chh / 2 + (i - (lines.length - 1) / 2) * chh / (lines.length + 0.4))); });
  return mesh(new THREE.BoxGeometry(w, h, 0.04), [std(0xdddddd), std(0xdddddd), std(0xdddddd), std(0xdddddd), new THREE.MeshStandardMaterial({ map: tex, roughness: 0.8 }), std(0xcccccc)]);
}
const dollarSign = signMesh('$1', 0.7, 0.45, '#f7f3e3', '#1d7a2e', '900 200px Arial'); scene.add(dollarSign);
const forSale = signMesh('FOR\nSALE', 1.4, 1.0, '#ffffff', '#d21f1f', '900 150px Arial');
const forSalePost = boxM(0.08, 1.2, 0.08, std(0x6b4423)); forSalePost.position.y = -0.9; forSale.add(forSalePost); scene.add(forSale);
const brush = new THREE.Group(); { const h = cylM(0.02, 0.02, 0.35, std(0x8b5a2b)); h.position.y = 0.17; brush.add(h); const b = boxM(0.1, 0.1, 0.04, std(0xd21f1f)); brush.add(b); } scene.add(brush);
const throttle = new THREE.Group(); { const b = boxM(0.5, 0.5, 0.4, std(0x333a44, { m: 0.5, r: 0.4 })); throttle.add(b); const l = cylM(0.03, 0.03, 0.6, std(0xaaaaaa, { m: 0.9, r: 0.2 })); l.position.set(0, 0.45, 0); l.name = 'lever'; throttle.add(l); const k = sphM(0.07, std(0xd21f1f)); k.position.y = 0.75; l.add(k); k.position.set(0, 0.3, 0); } scene.add(throttle);
const keys = new THREE.Group(); { const r = mesh(new THREE.TorusGeometry(0.08, 0.015, 8, 20), std(0xd0d0d0, { m: 1, r: 0.2 })); keys.add(r); const k = boxM(0.04, 0.18, 0.01, std(0xf2c230, { m: 1, r: 0.3 })); k.position.y = -0.15; keys.add(k); } scene.add(keys);
const bill = mesh(new THREE.PlaneGeometry(0.36, 0.16), new THREE.MeshStandardMaterial({ side: THREE.DoubleSide, map: canvasTex(360, 160, (g, w, h) => { g.fillStyle = '#cfe3c4'; g.fillRect(0, 0, w, h); g.strokeStyle = '#2f6b3a'; g.lineWidth = 8; g.strokeRect(6, 6, w - 12, h - 12); g.fillStyle = '#2f6b3a'; g.font = '900 90px Arial'; g.textAlign = 'center'; g.textBaseline = 'middle'; g.fillText('1', w / 2, h / 2 + 4); g.font = '900 40px Arial'; g.fillText('$', 40, 40); g.fillText('$', w - 40, h - 36); }) })); scene.add(bill);

// ---------------------------------------------------------------- ships
const L = 30, B = 7.2;
function hullShape() {
  const s = new THREE.Shape(); s.moveTo(-L / 2, -B / 2); s.lineTo(L / 2 - 7, -B / 2);
  s.quadraticCurveTo(L / 2 - 1, -B / 2.6, L / 2 + 0.5, 0); s.quadraticCurveTo(L / 2 - 1, B / 2.6, L / 2 - 7, B / 2); s.lineTo(-L / 2, B / 2); s.lineTo(-L / 2, -B / 2); return s;
}
function hullPart(y0, h, mat) {
  const g = new THREE.ExtrudeGeometry(hullShape(), { depth: h, bevelEnabled: true, bevelSize: 0.25, bevelThickness: 0.25, bevelSegments: 3, curveSegments: 16 });
  g.rotateX(-Math.PI / 2); g.translate(0, y0, 0); return mesh(g, mat);
}
function makeShip(o) {
  const g = new THREE.Group(); const ship = { g, name: o.name };
  const red = std(0xa52a25, { r: 0.55 }), hullMat = std(o.hull, { r: 0.45 });
  ship.mats = [red, hullMat];
  ship.lower = hullPart(0, 3.4, red); g.add(ship.lower);
  ship.upper = hullPart(3.4, 3.4, hullMat); g.add(ship.upper);
  const stripe = hullPart(3.35, 0.25, std(0xf4f1e8)); stripe.scale.set(1.004, 1, 1.01); g.add(stripe);
  const deck = mesh(new THREE.ShapeGeometry(hullShape()).rotateX(-Math.PI / 2), std(o.deck, { r: 0.8 })); deck.position.y = 7.05; deck.scale.set(0.98, 1, 0.94); g.add(deck);
  // railings
  const railMat = std(0xf4f1e8, { r: 0.5 });
  for (const s of [-1, 1]) { const r = boxM(L - 8, 0.08, 0.08, railMat); r.position.set(-1, 8.0, s * (B / 2 - 0.2)); g.add(r); for (let i = 0; i < 11; i++) { const p = boxM(0.07, 0.9, 0.07, railMat); p.position.set(-L / 2 + 4 + i * 2.2, 7.5, s * (B / 2 - 0.2)); g.add(p); } }
  // superstructure at stern
  const white = std(0xf3f1ea, { r: 0.5 }), win = std(0x1d2b3a, { r: 0.15, m: 0.3 });
  const s1 = boxM(6, 3, 6.4, white); s1.position.set(-L / 2 + 4.5, 8.5, 0); g.add(s1);
  const s2 = boxM(5, 2.6, 7.6, white); s2.position.set(-L / 2 + 4.8, 11.3, 0); g.add(s2);
  const w2 = boxM(5.05, 0.9, 7.62, win); w2.position.set(-L / 2 + 4.8, 11.7, 0); g.add(w2);
  const w1 = boxM(6.05, 0.6, 6.0, win); w1.position.set(-L / 2 + 4.5, 9.0, 0); g.add(w1);
  const roof = boxM(5.6, 0.25, 8.0, std(o.accent, { r: 0.5 })); roof.position.set(-L / 2 + 4.8, 12.7, 0); g.add(roof);
  const fun = cylM(1.0, 1.15, 3.6, std(o.funnel, { r: 0.5 })); fun.position.set(-L / 2 + 2.6, 14.4, 0); g.add(fun);
  const fs = cylM(1.02, 1.02, 0.7, std(o.accent, { r: 0.5 })); fs.position.set(-L / 2 + 2.6, 15.0, 0); g.add(fs);
  const mast = cylM(0.12, 0.15, 6, white); mast.position.set(L / 2 - 4, 10, 0); g.add(mast);
  const flagM = new THREE.Mesh(new THREE.PlaneGeometry(1.4, 0.8), std(o.accent, { side: THREE.DoubleSide })); flagM.position.set(L / 2 - 4.7, 12.6, 0); g.add(flagM); ship.flag = flagM;
  // hatch covers
  for (let i = 0; i < 3; i++) { const h = boxM(4.2, 0.4, 4.6, std(o.hatch, { r: 0.6 })); h.position.set(-3 + i * 5.2, 7.25, 0); g.add(h); }
  // propeller + rudder
  const prop = new THREE.Group(); prop.position.set(-L / 2 - 0.6, 1.4, 0);
  const brass = std(0xd9a441, { m: 0.9, r: 0.25 });
  const hub = sphM(0.35, brass); hub.scale.x = 1.4; prop.add(hub);
  for (let i = 0; i < 4; i++) { const b = boxM(0.12, 1.5, 0.55, brass); b.position.y = 0.8; const p = new THREE.Group(); p.rotation.x = i * Math.PI / 2; b.rotation.y = 0.5; p.add(b); prop.add(p); }
  g.add(prop); ship.prop = prop;
  const shaft = cylM(0.12, 0.12, 1.2, std(0x666666, { m: 0.8 })); shaft.rotation.z = Math.PI / 2; shaft.position.set(-L / 2 + 0.1, 1.4, 0); g.add(shaft);
  const rud = boxM(0.18, 2.6, 1.6, red); rud.position.set(-L / 2 - 1.6, 1.9, 0); g.add(rud);
  // ballast tanks (cutaway only)
  ship.tanks = new THREE.Group(); ship.tankWater = [];
  for (let i = 0; i < 3; i++) {
    const shell = new THREE.LineSegments(new THREE.EdgesGeometry(new THREE.BoxGeometry(7, 2.2, B - 1.4)), new THREE.LineBasicMaterial({ color: 0xffffff })); shell.position.set(-6 + i * 7.6, 1.5, 0); ship.tanks.add(shell);
    const wm = new THREE.MeshStandardMaterial({ color: 0x2ea6ff, emissive: 0x0b5fa8, emissiveIntensity: 0.6, roughness: 0.2, transparent: true, opacity: 0.9 });
    const w = mesh(new THREE.BoxGeometry(6.9, 2.1, B - 1.5), wm, false, false); w.geometry.translate(0, 1.05, 0); w.position.set(-6 + i * 7.6, 0.45, 0); ship.tanks.add(w); ship.tankWater.push(w);
  }
  const keel = boxM(L - 6, 0.25, B - 1.2, std(0x444b55, { r: 0.6 })); keel.position.set(1, 0.3, 0); ship.tanks.add(keel);
  ship.tanks.visible = false; g.add(ship.tanks);
  ship.setCutaway = (on, op = 0.4) => {
    ship.tanks.visible = on;
    for (const m of [ship.lower.material, ship.upper.material]) { m.transparent = on; m.opacity = on ? op : 1; m.depthWrite = !on; m.needsUpdate = true; }
  };
  ship.setFill = k => { for (const w of ship.tankWater) { w.scale.y = Math.max(0.001, k); w.visible = k > 0.01; } };
  // containers
  ship.containers = new THREE.Group();
  const cc = [0xd9472b, 0x2f7fc1, 0x3a9b4a, 0xe6b42e, 0x8a4fbf, 0xd9472b];
  for (let i = 0; i < 6; i++) { const c = boxM(4.6, 2.3, 2.3, std(cc[i], { r: 0.7 })); c.position.set(-3 + (i % 3) * 5.2, 8.6, i < 3 ? -1.25 : 1.25); ship.containers.add(c); }
  ship.containers.visible = false; g.add(ship.containers);
  scene.add(g);
  return ship;
}
const heroShip = makeShip({ name: 'hero', hull: 0x2b5ea8, deck: 0x6f8f5a, accent: 0xf2c230, funnel: 0x1f3e6e, hatch: 0x2f6b8f });
const rivalShip = makeShip({ name: 'rival', hull: 0xf08a24, deck: 0x8a7a5a, accent: 0xb8322e, funnel: 0x222222, hatch: 0x9a5a2a });
heroShip.setFill(1); rivalShip.setFill(0);
const DRAFT_HEAVY = 5.0, DRAFT_EMPTY = 1.4;
function floatShip(ship, x, z, draft, heading = 0, extra = {}) {
  const h = waveH(x, z, T), hx = waveH(x + 8, z, T) - waveH(x - 8, z, T), hz = waveH(x, z + 3, T) - waveH(x, z - 3, T);
  const bob = draft < 3 ? 1.6 : 0.6;   // light ships get thrown around more
  ship.g.position.set(x, -draft + h * (draft < 3 ? 1.0 : 0.7), z);
  ship.g.rotation.set((extra.roll || 0) + Math.atan2(hz, 6) * bob, heading, (extra.pitch || 0) + Math.atan2(hx, 16) * bob * 0.7, 'YXZ');
}

// ---------------------------------------------------------------- harbor set
const harbor = new THREE.Group(); scene.add(harbor);
{
  const wood = std(0x8a6a48, { r: 0.85 }), dark = std(0x5b4632, { r: 0.9 });
  const deck = boxM(90, 0.5, 9, wood); deck.position.set(0, 2.1, 4.5); harbor.add(deck);
  for (let i = 0; i < 45; i++) { const p = cylM(0.3, 0.3, 6, dark, 10); p.position.set(-44 + i * 2, -0.8, 0.2); harbor.add(p); }
  for (let i = 0; i < 60; i++) { const l = boxM(0.06, 0.02, 9, dark); l.position.set(-44 + i * 1.5, 2.36, 4.5); harbor.add(l); }
  const bol = std(0x2b2b2b, { r: 0.4, m: 0.5 });
  for (const x of [-30, -10, 10, 30]) { const b = cylM(0.25, 0.3, 0.6, bol); b.position.set(x, 2.65, 0.6); harbor.add(b); }
  const crateM = std(0xb07a3c, { r: 0.9 });
  for (const [x, z, s] of [[-6, 7, 1], [-5, 7.6, 0.8], [14, 7.2, 1.1], [24, 6.8, 0.9]]) { const c = boxM(1.2 * s, 1.2 * s, 1.2 * s, crateM); c.position.set(x, 2.35 + 0.6 * s, z); harbor.add(c); }
  // warehouses + crane in the back
  const wh = boxM(30, 12, 14, std(0xc8d2d8, { r: 0.8 })); wh.position.set(-20, 6, 22); harbor.add(wh);
  const whr = boxM(31, 1, 15, std(0x8b3b2f, { r: 0.7 })); whr.position.set(-20, 12.5, 22); harbor.add(whr);
  const wh2 = boxM(22, 9, 12, std(0xe3d6b8, { r: 0.8 })); wh2.position.set(18, 4.5, 24); harbor.add(wh2);
  const ground = boxM(200, 2, 40, std(0x9aa3a8, { r: 0.95 })); ground.position.set(0, 1.0, 30); harbor.add(ground);
  const craneM = std(0xf2c230, { r: 0.5 });
  const cl = boxM(1.2, 26, 1.2, craneM); cl.position.set(4, 15, 12); harbor.add(cl);
  const cb = boxM(30, 1.2, 1.2, craneM); cb.position.set(-2, 28, 12); harbor.add(cb);
  // pump + hose
  const pump = boxM(1.4, 1.1, 1.0, std(0xd23b2b, { r: 0.5 })); pump.position.set(-16.8, 2.9, 2.6); harbor.add(pump);
  const wheel = mesh(new THREE.TorusGeometry(0.35, 0.06, 8, 20), std(0x333333, { m: 0.6 })); wheel.position.set(-16.8, 3.0, 2.05); harbor.add(wheel); harbor.userData.wheel = wheel;
  const hoseCurve = new THREE.CatmullRomCurve3([V(-14, 2.6, 2.6), V(-13, 1.0, 0.6), V(-12.5, 0.1, -0.1), V(-12.5, 0.1, -0.1)]);
  const hose1 = mesh(new THREE.TubeGeometry(new THREE.CatmullRomCurve3([V(-17.4, 2.9, 2.6), V(-18.3, 1.4, 0.4), V(-18.8, -0.5, -0.6), V(-19.0, -2, -0.8)]), 30, 0.14, 8), std(0x222222, { r: 0.6 })); harbor.add(hose1);
  const hose2 = mesh(new THREE.TubeGeometry(new THREE.CatmullRomCurve3([V(-16.1, 3.2, 2.6), V(-14.8, 4.6, 0.8), V(-13.4, 5.4, -1.5), V(-12.6, 5.3, -3.5), V(-12.2, 5.0, -5.0)]), 40, 0.14, 8), std(0x222222, { r: 0.6 })); harbor.add(hose2);
}
// water gush particles into the ship hatch
const gush = new THREE.Group(); scene.add(gush);
const gushMat = std(0x7fd4ff, { r: 0.1, em: 0x2a8fd0, ei: 0.4 });
for (let i = 0; i < 40; i++) { const d = sphM(0.12, gushMat, 8, 6); gush.add(d); }
function updateGush(t, origin, on) {
  gush.visible = on; if (!on) return;
  gush.children.forEach((d, i) => { const ph = ((t * 1.6 + i / 40) % 1); d.position.set(origin.x + Math.sin(i * 7.1) * 0.25, origin.y - ph * 3.0, origin.z - ph * 1.2 + Math.cos(i * 3.3) * 0.2); d.scale.setScalar(1 - ph * 0.4); });
}
// tugboat
const tug = new THREE.Group(); scene.add(tug);
{ const h = mesh(new THREE.ExtrudeGeometry((() => { const s = new THREE.Shape(); s.moveTo(-3, -1.4); s.lineTo(2, -1.4); s.quadraticCurveTo(3.6, 0, 2, 1.4); s.lineTo(-3, 1.4); s.lineTo(-3, -1.4); return s; })(), { depth: 1.8, bevelEnabled: true, bevelSize: 0.2, bevelThickness: 0.2 }).rotateX(-Math.PI / 2), std(0xc8322a, { r: 0.5 })); tug.add(h);
  const c = boxM(2, 1.6, 2, std(0xf3f1ea)); c.position.set(-0.6, 2.6, 0); tug.add(c); const f = cylM(0.35, 0.4, 1.4, std(0x222222)); f.position.set(-1.8, 3.3, 0); tug.add(f);
  const tyre = mesh(new THREE.TorusGeometry(0.4, 0.15, 8, 16), std(0x111111)); tyre.position.set(3.2, 1.2, 0); tyre.rotation.y = Math.PI / 2; tug.add(tyre); }
const towRope = mesh(new THREE.CylinderGeometry(0.05, 0.05, 1, 6), std(0xd9c9a0)); scene.add(towRope);
function ropeBetween(a, b) { const m = a.clone().add(b).multiplyScalar(0.5); towRope.position.copy(m); towRope.scale.y = a.distanceTo(b); towRope.lookAt(b); towRope.rotateX(Math.PI / 2); }

// fish
const fishes = [];
for (let i = 0; i < 3; i++) {
  const f = new THREE.Group(); const bm = std(0xff8a2a, { r: 0.4 });
  const body = outlined(sphM(0.4, bm), 1.06); body.scale.set(1.5, 0.9, 0.6); f.add(body);
  const tail = mesh(new THREE.ConeGeometry(0.35, 0.5, 3), bm); tail.rotation.z = Math.PI / 2; tail.position.x = -0.75; f.add(tail);
  for (const s of [-1, 1]) { const e = sphM(0.09, std(0xffffff)); e.position.set(0.35, 0.12, s * 0.2); f.add(e); const p = sphM(0.045, std(0x111111)); p.position.set(0.41, 0.13, s * 0.25); f.add(p); }
  const fin = mesh(new THREE.ConeGeometry(0.18, 0.4, 3), bm); fin.position.set(0, -0.05, 0.3); fin.rotation.x = Math.PI / 2; f.add(fin); f.userData.fin = fin;
  scene.add(f); fishes.push(f);
}
// rubber duck
const duck = new THREE.Group(); scene.add(duck);
{ const y = std(0xffd21a, { r: 0.35 }); const b = outlined(sphM(1, y), 1.04); b.scale.set(1.3, 0.85, 1); duck.add(b); const h = outlined(sphM(0.62, y), 1.05); h.position.set(0.7, 1.0, 0); duck.add(h);
  const bk = sphM(0.3, std(0xff7a1a)); bk.scale.set(1.3, 0.5, 0.9); bk.position.set(1.3, 0.92, 0); duck.add(bk);
  for (const s of [-1, 1]) { const e = sphM(0.1, std(0x111111)); e.position.set(1.0, 1.2, s * 0.32); duck.add(e); }
  const tl = mesh(new THREE.ConeGeometry(0.35, 0.6, 12), y); tl.rotation.z = Math.PI / 2 + 0.6; tl.position.set(-1.25, 0.45, 0); duck.add(tl); }
// wobble toy
const wobble = new THREE.Group(); scene.add(wobble);
{ const b = outlined(sphM(0.6, std(0xe8532f, { r: 0.4 })), 1.04); b.position.y = 0.6; wobble.add(b);
  const h = outlined(sphM(0.38, std(0xf4c9a3, { r: 0.6 })), 1.05); h.position.y = 1.4; wobble.add(h);
  for (const s of [-1, 1]) { const e = sphM(0.06, std(0x111111)); e.position.set(s * 0.13, 1.47, 0.34); wobble.add(e); }
  const m = mesh(new THREE.TorusGeometry(0.1, 0.025, 6, 12, Math.PI), std(0x111111)); m.position.set(0, 1.33, 0.36); m.rotation.z = Math.PI; wobble.add(m);
  const weight = sphM(0.3, std(0x3a3a3a, { m: 0.6, r: 0.3 })); weight.position.y = 0.32; weight.visible = false; wobble.userData.weight = weight; wobble.add(weight); }
const table = boxM(5, 0.3, 3, std(0x8a6a48, { r: 0.8 })); scene.add(table);

// rain
const RAIN_N = 2500;
const rainGeo = new THREE.BufferGeometry(); const rainPos = new Float32Array(RAIN_N * 6); rainGeo.setAttribute('position', new THREE.BufferAttribute(rainPos, 3));
const rain = new THREE.LineSegments(rainGeo, new THREE.LineBasicMaterial({ color: 0xbfd4e6, transparent: true, opacity: 0.55 })); scene.add(rain);
const rainSeed = Array.from({ length: RAIN_N }, (_, i) => [Math.sin(i * 12.9898) * 43758.5453 % 1, Math.sin(i * 78.233) * 12345.678 % 1, Math.sin(i * 39.425) * 98765.43 % 1].map(v => Math.abs(v)));
function updateRain(on, center) {
  rain.visible = on; if (!on) return;
  for (let i = 0; i < RAIN_N; i++) {
    const [a, b, c] = rainSeed[i]; const x = center.x + (a - 0.5) * 60, z = center.z + (b - 0.5) * 60; const y = center.y + 25 - ((c * 50 + T * 38) % 50);
    rainPos.set([x, y, z, x - 0.5, y - 1.3, z], i * 6);
  }
  rainGeo.attributes.position.needsUpdate = true;
}
// wind streaks
const windGroup = new THREE.Group(); scene.add(windGroup);
for (let i = 0; i < 25; i++) { const w = mesh(new THREE.BoxGeometry(5, 0.05, 0.05), new THREE.MeshBasicMaterial({ color: 0xffffff, transparent: true, opacity: 0.6 }), false, false); windGroup.add(w); }
function updateWind(on, center) {
  windGroup.visible = on; if (!on) return;
  windGroup.children.forEach((w, i) => { const ph = ((T * 0.9 + i * 0.137) % 1); w.position.set(center.x + Math.sin(i * 5.1) * 6, center.y + Math.sin(i * 2.3) * 6, center.z + 18 - ph * 36); w.rotation.y = Math.PI / 2; w.material.opacity = Math.sin(ph * Math.PI) * 0.7; });
}

// ---------------------------------------------------------------- weather / env
function seeThrough(on) { oceanMat.transparent = on; oceanMat.opacity = on ? 0.38 : 1; oceanMat.depthWrite = !on; oceanMat.needsUpdate = true; }
function setEnv(storm, under = false) {
  STORM = storm; seeThrough(false);
  skyU.top.value.copy(col(0x3d8fd6).lerp(col(0x1b2330), storm)); skyU.bot.value.copy(col(0xcfeaf7).lerp(col(0x4b5866), storm));
  scene.fog.color.copy(col(0xbfe3f5).lerp(col(0x3e4a57), storm)); scene.fog.near = lerp(120, 40, storm); scene.fog.far = lerp(900, 260, storm);
  oceanMat.color.copy(col(0x1d86b0).lerp(col(0x1d4a5e), storm));
  sun.intensity = lerp(2.6, 1.0, storm); hemi.intensity = lerp(1.1, 1.25, storm);
  hemi.color.copy(col(0xdff3ff).lerp(col(0x9fb3c8), storm));
  renderer.toneMappingExposure = lerp(1.05, 1.3, storm);
  if (under) { scene.fog.color.set(0x2a86ad); scene.fog.near = 4; scene.fog.far = 70; skyU.top.value.set(0x4fb0d8); skyU.bot.value.set(0x2a86ad); hemi.intensity = 2.0; hemi.color.set(0xbfe9ff); renderer.toneMappingExposure = 1.3; }
}

// ---------------------------------------------------------------- shot helpers
function cam(pos, look, fov = 38) { camera.position.copy(pos); camera.lookAt(look); camera.fov = fov; camera.updateProjectionMatrix(); }
function camMove(k, p0, p1, l0, l1, fov = 38) { const e = ease(k); cam(lerpV(p0, p1, e), lerpV(l0, l1, e), fov); }
function place(ch, parent, x, y, z, ry = 0) { if (ch.g.parent !== parent) parent.add(ch.g); ch.g.position.set(x, y, z); ch.g.rotation.set(0, ry, 0); ch.g.visible = true; }
function hideAll() {
  for (const c of CHARS) c.g.visible = false;
  for (const o of [dollarSign, forSale, brush, throttle, keys, bill, tug, towRope, duck, wobble, table, gush, ...fishes]) o.visible = false;
  harbor.visible = false; heroShip.g.visible = rivalShip.g.visible = true; ocean.visible = true;
  heroShip.setCutaway(false); rivalShip.setCutaway(false); heroShip.containers.visible = false; heroShip.tanks.visible = false;
  flash.intensity = 0; rain.visible = false; windGroup.visible = false;
  for (const c of CHARS) c.pose('idle');
}
function attachTo(obj, ch, side = 1, off = V(0, -0.65, 0.15)) { const hand = ch.arms[side].userData.hand; hand.add(obj); obj.position.copy(off); obj.visible = true; }
function detach(obj) { scene.add(obj); }

const HX = -18, RX = 22, SZ = -4.3;  // moored positions (ships alongside dock edge z≈0)
const SEA = 700;                     // sea scenes happen far from harbor
function seaPos(t) { return SEA + (t - S[5]) * 4; }

// ---------------------------------------------------------------- shot list
// each: [t0, t1, fn(t, k)]
const SHOTS = [];
const shot = (t0, t1, fn) => SHOTS.push({ t0, t1, fn });
const DOCK_Y = 2.35;

// harbor shots (calm)
function harborBase(t) {
  setEnv(0); harbor.visible = true;
  floatShip(heroShip, HX, SZ - B / 2, lerp(DRAFT_EMPTY + 1.0, DRAFT_HEAVY, clamp01(t / 4)), 0);
  floatShip(rivalShip, RX, SZ - B / 2, DRAFT_EMPTY, 0);
  harbor.userData.wheel.rotation.z = -t * 8;
}
shot(0, 1.9, (t, k) => { harborBase(t); updateGush(t, V(-12.2, 5.0, -5.2), true);
  place(hero, scene, -14.8, DOCK_Y, 2.3, 0.4); hero.setExpr('smile'); hero.pose('hips');
  camMove(k, V(-10.5, 4.8, 10.5), V(-11.2, 4.6, 9.4), V(-14.4, 3.6, 0.0), V(-14.4, 3.7, 0.0), 44); });
shot(1.9, S[1], (t, k) => { harborBase(t); updateGush(t, V(-12.2, 5.0, -5.2), true);
  place(hero, scene, -14.8, DOCK_Y, 2.3, 0.9); hero.setExpr('smile'); hero.pose('idle');
  place(boss, scene, lerp(-8, -11.6, ease(k * 1.5)), DOCK_Y, 3.0, -1.2); boss.setExpr('neutral');
  camMove(k, V(-13.0, 4.6, 13.5), V(-13.1, 4.5, 12.6), V(-13.2, 3.6, 2.4), V(-13.2, 3.6, 2.4), 42); });
shot(S[1], S[2], (t, k) => { harborBase(t); updateGush(t, V(-12.2, 5.0, -5.2), true);
  place(hero, scene, -14.8, DOCK_Y, 2.3, 0.7); hero.setExpr('smile'); hero.pose('thumbs');
  place(boss, scene, -11.6, DOCK_Y, 3.0, -1.2);
  camMove(k, V(-12.6, 4.4, 6.0), V(-12.9, 4.35, 5.5), V(-14.8, 4.15, 2.3), V(-14.8, 4.15, 2.3), 30); });
shot(S[2], S[3], (t, k) => { harborBase(t);
  place(hero, scene, -14.8, DOCK_Y, 2.3, 0.7);
  place(boss, scene, -11.6, DOCK_Y, 3.0, -1.5); boss.setExpr('shock'); boss.pose('shrug');
  camMove(k, V(-15.3, 4.3, 6.4), V(-15.0, 4.25, 5.8), V(-11.6, 4.15, 3.0), V(-11.6, 4.15, 3.0), 30); });
shot(S[3], S[3] + 1.9, (t, k) => { setEnv(0); harbor.visible = true;
  floatShip(heroShip, HX, SZ - B / 2, DRAFT_HEAVY, 0);
  floatShip(rivalShip, RX, SZ - B / 2, DRAFT_EMPTY, 0, { roll: Math.sin(t * 3.2) * 0.07, pitch: Math.sin(t * 2.5) * 0.03 });
  rivalShip.g.position.y += Math.sin(t * 3.2) * 0.45;
  place(rival, rivalShip.g, 5, 7.05, -1.5, Math.PI - 0.3); rival.setExpr('laugh'); rival.pose('hips');
  camMove(k, V(RX + 9, 1.6, -52), V(RX + 7, 1.8, -48), V(RX + 1, 4.0, -7.9), V(RX + 1, 4.4, -7.9), 40); });
shot(S[3] + 1.9, S[4], (t, k) => { setEnv(0); heroShip.g.visible = rivalShip.g.visible = false;
  duck.visible = true; const x = 300, z = 0; duck.position.set(x, waveH(x, z, T) + Math.sin(t * 4) * 0.25 - 0.1, z); duck.rotation.set(Math.sin(t * 3.1) * 0.15, 0.5, Math.sin(t * 4) * 0.15);
  camMove(k, V(x + 3.6, 1.9, 9.0), V(x + 3.1, 1.8, 8.0), V(x, 0.9, 0), V(x, 0.9, 0), 34); });
shot(S[4], S[4] + 1.9, (t, k) => { harborBase(t);
  place(rival, scene, -9.6, DOCK_Y, 3.2, -1.3); rival.setExpr('smug'); rival.pose('point');
  place(hero, scene, -14.8, DOCK_Y, 2.3, 1.2); hero.setExpr('neutral');
  camMove(k, V(-12.2, 4.4, 7.2), V(-12.0, 4.3, 6.6), V(-9.6, 4.1, 3.2), V(-9.6, 4.1, 3.2), 30); });
shot(S[4] + 1.9, S[5], (t, k) => { harborBase(t);
  place(rival, scene, -10.6, DOCK_Y, 3.0, -1.0); rival.setExpr('smug'); rival.pose('give'); attachTo(dollarSign, rival, 1, V(0, -0.2, 0.25)); dollarSign.rotation.set(1.57, 0, 0);
  place(hero, scene, -14.2, DOCK_Y, 2.5, 1.1); hero.setExpr('worried');
  place(boss, scene, -12.4, DOCK_Y, 1.0, 0); boss.setExpr('shock');
  camMove(k, V(-12.3, 4.6, 14), V(-12.3, 4.5, 13), V(-12.3, 3.5, 2.6), V(-12.3, 3.6, 2.6), 38); });

// at sea, calm
shot(S[5], S[5] + 1.8, (t, k) => { setEnv(0); const x = seaPos(t);
  floatShip(heroShip, x, -14, DRAFT_HEAVY, 0); floatShip(rivalShip, x + 6, 14, DRAFT_EMPTY, 0);
  camMove(k, V(x + 70, 38, 52), V(x + 60, 34, 46), V(x + 2, 3, 0), V(x + 6, 3, 0), 34); });
shot(S[5] + 1.8, S[5] + 3.7, (t, k) => { setEnv(0); const x = seaPos(t);
  floatShip(heroShip, x, -14, DRAFT_HEAVY, 0); floatShip(rivalShip, x + 6, 14, DRAFT_EMPTY, 0);
  place(rival, rivalShip.g, 6, 7.05, -2.8, Math.PI); rival.setExpr('laugh'); rival.pose('wave', 1, t);
  const p = rivalShip.g.localToWorld(V(6, 8.5, -2.8));
  camMove(k, V(p.x + 2.5, p.y - 4.5, p.z - 8), V(p.x + 2, p.y - 4.3, p.z - 7.2), V(p.x, p.y + 0.6, p.z), V(p.x, p.y + 0.6, p.z), 40); });
shot(S[5] + 3.7, E[5] + 0.12, (t, k) => { setEnv(0); const x = seaPos(t);
  floatShip(heroShip, x, -14, DRAFT_HEAVY, 0); floatShip(rivalShip, x + 6, 14, DRAFT_EMPTY, 0);
  place(hero, heroShip.g, 4, 7.05, 2.9, 0); hero.setExpr('smile'); hero.pose('wave', 1, t);
  fishes.forEach((f, i) => { f.visible = true; const ph = ((t * 0.9 + i * 0.33) % 1); const fx = x + 2 + i * 2.2, fz = -14 + B / 2 + 1.4;
    f.position.set(fx, waveH(fx, fz, T) + Math.sin(ph * Math.PI) * 2.2 - 0.3, fz); f.rotation.set(0, -Math.PI / 2, Math.cos(ph * Math.PI) * 0.9); f.userData.fin.rotation.y = Math.sin(t * 18 + i) * 0.8; });
  const p = heroShip.g.localToWorld(V(4, 8.4, 2.9));
  camMove(k, V(p.x + 3, p.y - 3.6, p.z + 11), V(p.x + 2.6, p.y - 3.5, p.z + 10), V(p.x + 1.2, p.y - 2.2, p.z), V(p.x + 1.2, p.y - 2.0, p.z), 40); });
// storm
const stormK = t => clamp01((t - S[6]) / 0.9);
function lightning(t, at) { const d = t - at; return d > 0 && d < 0.35 ? (d < 0.08 ? 3.5 : d < 0.15 ? 0.4 : d < 0.22 ? 2.5 : 0) : 0; }
shot(S[6], E[6] + 0.12, (t, k) => { setEnv(stormK(t)); const x = seaPos(t);
  floatShip(heroShip, x, -14, DRAFT_HEAVY, 0); floatShip(rivalShip, x + 6, 14, DRAFT_EMPTY, 0);
  flash.intensity = lightning(t, S[6] + 0.45); updateRain(stormK(t) > 0.3, camera.position);
  camMove(k, V(x + 55, 16, 60), V(x + 50, 14, 55), V(x + 3, 6, 0), V(x + 3, 7, 0), 40); });
shot(S[7], S[7] + 2.2, (t, k) => { setEnv(1); const x = seaPos(t);
  const kk = ease((t - S[7]) / 1.6);
  floatShip(rivalShip, x + 6, 14, DRAFT_EMPTY, 0, { pitch: -0.22 * kk });
  rivalShip.g.position.y += 1.8 * kk; rivalShip.prop.rotation.x = t * 30;
  heroShip.g.visible = false; updateRain(true, camera.position);
  camMove(k, V(x - 30, 3, 52), V(x - 26, 3.5, 48), V(x + 2, 4, 14), V(x + 2, 5, 14), 36); });
shot(S[7] + 2.2, E[7] + 0.12, (t, k) => { setEnv(1); const x = seaPos(t);
  floatShip(rivalShip, x + 6, 14, DRAFT_EMPTY, 0, { pitch: -0.22 }); rivalShip.g.position.y += 1.8; rivalShip.prop.rotation.x = t * 40;
  heroShip.g.visible = false; updateRain(true, camera.position);
  const p = rivalShip.g.localToWorld(V(-L / 2 - 0.6, 1.4, 0));
  camMove(k, V(p.x - 6, p.y - 1.5, p.z + 13), V(p.x - 5.2, p.y - 1.3, p.z + 11.5), p.clone().add(V(1.5, -0.5, 0)), p.clone().add(V(1.5, -0.5, 0)), 38); });
shot(S[8], E[8] + 0.12, (t, k) => { setEnv(1); const x = seaPos(t);
  floatShip(rivalShip, x + 6, 14, DRAFT_EMPTY, 0, { pitch: -0.1, roll: Math.sin(t * 2) * 0.06 }); heroShip.g.visible = false;
  place(rival, rivalShip.g, -L / 2 + 4.6, 12.85, 0, Math.PI / 2); rival.setExpr('worried'); rival.pose('pull', 1, t);
  throttle.visible = true; rivalShip.g.add(throttle); throttle.position.set(-L / 2 + 5.4, 13.1, 0); throttle.rotation.set(0, 0, 0); throttle.getObjectByName('lever').rotation.z = Math.sin(t * 14) * 0.5;
  updateRain(true, camera.position);
  const look = rivalShip.g.localToWorld(V(-L / 2 + 4.8, 14.4, 0));
  const c0 = rivalShip.g.localToWorld(V(-L / 2 + 9.0, 14.7, 1.6));
  camMove(k, c0, c0.clone().add(V(-0.3, 0, 0)), look, look, 34); });
shot(S[9], E[9] + 0.12, (t, k) => { setEnv(1); const x = seaPos(t);
  const roll = Math.sin((t - S[9]) * 1.9) * 0.42;
  floatShip(rivalShip, x + 6, 14, DRAFT_EMPTY, 0, { roll }); heroShip.g.visible = false;
  updateRain(true, camera.position); updateWind(true, rivalShip.g.position.clone().add(V(0, 8, 0)));
  flash.intensity = lightning(t, S[9] + 2.4);
  camMove(k, V(x + 6 + 46, 7, 14), V(x + 6 + 40, 7.5, 14), V(x + 6, 7, 14), V(x + 6, 7.5, 14), 34); });
shot(S[10], S[10] + 2.3, (t, k) => { setEnv(0.7); harbor.visible = true; heroShip.g.visible = rivalShip.g.visible = false;
  place(boss, scene, -2, DOCK_Y, 4.0, 0.2); boss.setExpr('smug'); boss.pose('paint', 1, t);
  forSale.visible = true; forSale.position.set(-1.2, DOCK_Y + 1.9, 5.0); forSale.rotation.set(0, -0.5, 0);
  attachTo(brush, boss, 1, V(0, -0.1, 0.1)); updateRain(true, camera.position);
  camMove(k, V(4.5, 4.2, 12), V(3.8, 4.1, 11), V(-1.5, 3.6, 4.4), V(-1.5, 3.6, 4.4), 34); });
shot(S[10] + 2.3, E[10] + 0.12, (t, k) => { setEnv(0.7); harbor.visible = true; heroShip.g.visible = rivalShip.g.visible = false;
  place(boss, scene, -2, DOCK_Y, 4.0, 0.2); boss.setExpr('laugh'); boss.pose('paint', 1, t);
  forSale.visible = true; forSale.position.set(-1.2, DOCK_Y + 1.9, 5.0); forSale.rotation.set(0, -0.5, 0);
  attachTo(brush, boss, 1, V(0, -0.1, 0.1)); updateRain(true, camera.position);
  camMove(k, V(-0.6, 4.3, 8.4), V(-0.7, 4.3, 7.9), V(-1.4, 4.1, 4.8), V(-1.4, 4.2, 4.8), 34); });
// hero ship: cutaway + wobble
shot(S[11], S[11] + 3.2, (t, k) => { setEnv(1); const x = seaPos(t);
  const roll = Math.sin((t - S[11]) * 2.2) * 0.35 * Math.exp(-(t - S[11]) * 0.25);
  floatShip(heroShip, x, -14, DRAFT_HEAVY, 0, { roll }); rivalShip.g.visible = false;
  heroShip.setCutaway(true); heroShip.setFill(1); seeThrough(true); updateRain(true, camera.position);
  camMove(k, V(x + 22, 16, -14 + 44), V(x + 19, 14, -14 + 40), V(x, 0.5, -14), V(x, 0.5, -14), 40); });
shot(S[11] + 3.2, S[11] + 4.6, (t, k) => { setEnv(0); heroShip.g.visible = rivalShip.g.visible = false; ocean.visible = false;
  table.visible = true; table.position.set(500, -0.15, 500); wobble.visible = true;
  const lt = t - (S[11] + 3.2); const a = lt < 0.25 ? -lt / 0.25 * 0.9 : -0.9 * Math.exp(-(lt - 0.25) * 3.2) * Math.cos((lt - 0.25) * 9);
  wobble.position.set(500, 0, 500); wobble.rotation.set(0, 0, a);
  place(hero, scene, 501.6, 0, 500.2, -0.6); hero.setExpr(lt < 0.4 ? 'neutral' : 'smile'); hero.pose(lt < 0.3 ? 'point' : 'idle');
  camMove(k, V(500.8, 1.7, 507.6), V(500.7, 1.6, 506.6), V(500.6, 1.0, 500), V(500.6, 1.0, 500), 34);
  skyU.top.value.set(0x223a55); skyU.bot.value.set(0x2f4c6b); scene.fog.color.set(0x2f4c6b); });
shot(S[11] + 4.6, E[11] + 0.12, (t, k) => { setEnv(1); const x = seaPos(t);
  const lt = t - (S[11] + 4.6); const roll = 0.45 * Math.exp(-lt * 1.6) * Math.cos(lt * 4.2);
  floatShip(heroShip, x, -14, DRAFT_HEAVY, 0, { roll }); rivalShip.g.visible = false; updateRain(true, camera.position);
  camMove(k, V(x + 40, 5, -14), V(x + 36, 5.5, -14), V(x, 6, -14), V(x, 6, -14), 36); });
shot(S[12], E[12] + 0.12, (t, k) => { setEnv(1, true); const x = seaPos(t);
  floatShip(heroShip, x, -14, DRAFT_HEAVY, 0); rivalShip.g.visible = false; heroShip.prop.rotation.x = t * 14;
  const p = heroShip.g.localToWorld(V(-L / 2 - 0.6, 1.4, 0));
  camMove(k, V(p.x - 4, p.y - 1.4, p.z + 7), V(p.x - 3.4, p.y - 1.2, p.z + 6), p.clone().add(V(0.8, 0, 0)), p.clone().add(V(0.8, 0, 0)), 40);
  fishes.forEach((f, i) => { f.visible = true; f.position.set(p.x - 3 + i * 1.5, p.y - 2 + Math.sin(t * 2 + i), p.z + 2 + i); f.rotation.set(0, Math.PI, 0); f.userData.fin.rotation.y = Math.sin(t * 15 + i); }); });
shot(S[13], S[13] + 1.75, (t, k) => { setEnv(1); const x = seaPos(t);
  floatShip(heroShip, x, -14, DRAFT_HEAVY, 0); rivalShip.g.visible = false; updateRain(true, camera.position);
  place(hero, heroShip.g, -L / 2 + 4.8, 12.85, 2.6, 0.2); hero.setExpr('smug'); hero.pose('hips');
  const p = heroShip.g.localToWorld(V(-L / 2 + 4.8, 14.6, 2.6));
  camMove(k, V(p.x + 3.0, p.y - 0.4, p.z + 6.8), V(p.x + 2.6, p.y - 0.3, p.z + 6.0), p, p, 34); });
shot(S[13] + 1.75, E[13] + 0.12, (t, k) => { setEnv(1); const x = seaPos(t);
  floatShip(heroShip, x, -14, DRAFT_HEAVY, 0); rivalShip.g.visible = false; updateRain(true, camera.position);
  heroShip.setCutaway(true); heroShip.setFill(ease(k * 1.3)); seeThrough(true);
  camMove(k, V(x + 22, 16, -14 + 44), V(x + 19, 14, -14 + 40), V(x, 0.5, -14), V(x, 0.5, -14), 40); });
// explainer at the dock (calm): unload -> fill, load -> empty
shot(S[14], S[14] + 3.4, (t, k) => { setEnv(0); harbor.visible = true; rivalShip.g.visible = false;
  floatShip(heroShip, HX, SZ - B / 2, lerp(DRAFT_HEAVY, DRAFT_HEAVY - 0.3, k), 0);
  heroShip.setCutaway(true, 0.4); heroShip.containers.visible = true; heroShip.containers.position.y = ease((k - 0.05) * 2) * 22;
  heroShip.setFill(ease((k - 0.35) * 1.6)); seeThrough(true);
  camMove(k, V(HX + 8, 7, SZ - 46), V(HX + 6, 7, SZ - 42), V(HX, 2.5, SZ - B / 2), V(HX, 2.5, SZ - B / 2), 44); });
shot(S[14] + 3.4, E[14] + 0.12, (t, k) => { setEnv(0); harbor.visible = true; rivalShip.g.visible = false;
  floatShip(heroShip, HX, SZ - B / 2, DRAFT_HEAVY, 0);
  heroShip.setCutaway(true, 0.4); heroShip.containers.visible = true; heroShip.containers.position.y = (1 - ease(k * 1.8)) * 22;
  heroShip.setFill(1 - ease((k - 0.3) * 1.6)); updateGush(t, heroShip.g.localToWorld(V(0, 4, -B / 2 - 0.3)), k > 0.3 && k < 0.95);
  gush.children.forEach((d, i) => { const ph = ((t * 1.6 + i / 40) % 1); d.position.z -= ph * 3.5; }); seeThrough(true);
  camMove(k, V(HX + 6, 7, SZ - 42), V(HX + 4, 7, SZ - 39), V(HX, 2.5, SZ - B / 2), V(HX, 2.5, SZ - B / 2), 44); });
// finale
shot(S[15], S[15] + 2.3, (t, k) => { setEnv(0); harbor.visible = true; rivalShip.g.visible = false;
  const sx = lerp(HX - 50, HX - 6, ease(k)); floatShip(heroShip, sx, SZ - B / 2 - 0.5, DRAFT_HEAVY, 0);
  place(boss, scene, sx + 7, DOCK_Y, 0.8, Math.PI - 0.5); boss.setExpr('shock'); boss.pose('shrug');
  place(hero, heroShip.g, -L / 2 + 4.8, 12.85, 0, Math.PI / 2); hero.setExpr('smile'); hero.pose('wave', 1, t);
  cam(V(sx + 42, 7, -44), V(sx + 2, 5, -8), 40); });
shot(S[15] + 2.3, S[15] + 4.5, (t, k) => { setEnv(0); harbor.visible = true; heroShip.g.visible = false;
  const rx = lerp(RX + 50, RX + 8, ease(k)); floatShip(rivalShip, rx, SZ - B / 2 - 1, DRAFT_EMPTY, 0);
  tug.visible = true; towRope.visible = true; const tx = rx - L / 2 - 16; tug.position.set(tx, -0.6 + waveH(tx, SZ - 4, T), SZ - B / 2 - 1); tug.rotation.y = Math.PI;
  ropeBetween(V(tx + 3, 1.2, SZ - B / 2 - 1), rivalShip.g.localToWorld(V(-L / 2, 5.5, 0)));
  place(rival, rivalShip.g, -L / 2 + 3, 7.05, 0, -Math.PI / 2); rival.setExpr('tired'); rival.pose('idle');
  cam(V(rx - 21, 7, -50), V(rx - 21, 3.5, -9), 44); });
shot(S[15] + 4.5, END + 1, (t, k) => { harborBase(t + 10);
  place(rival, scene, -11.0, DOCK_Y, 3.0, -1.2); rival.setExpr('tired'); rival.pose('give'); attachTo(keys, rival, 1, V(0, -0.15, 0.15));
  place(hero, scene, -13.4, DOCK_Y, 2.8, 1.2); hero.setExpr('smile'); hero.pose('give'); attachTo(bill, hero, 1, V(0, -0.12, 0.15)); bill.rotation.set(0, 0, 0.3);
  place(boss, scene, -12.2, DOCK_Y, 0.9, 0); boss.setExpr('shock');
  camMove(k, V(-12.2, 4.3, 10.5), V(-12.2, 4.2, 9.4), V(-12.2, 3.6, 3.2), V(-12.2, 3.7, 3.2), 34); });

// ---------------------------------------------------------------- frame
window.SHOT_COUNT = SHOTS.length;
window.renderFrame = (t, frame) => {
  T = t; hideAll();
  for (const o of [dollarSign, brush, keys, bill, throttle]) detach(o);
  const s = SHOTS.find(s => t >= s.t0 && t < s.t1) || SHOTS[SHOTS.length - 1];
  const k = (t - s.t0) / (s.t1 - s.t0);
  s.fn(t, k);
  for (const c of CHARS) if (c.g.visible) c.update(frame);
  heroShip.prop.rotation.x += 0; rivalShip.flag.rotation.y = heroShip.flag.rotation.y = Math.sin(t * 6) * 0.2;
  updateOcean(camera.position.x, camera.position.z);
  sky.position.copy(camera.position);
  const tgt = new THREE.Vector3(); camera.getWorldDirection(tgt); const focus = camera.position.clone().add(tgt.multiplyScalar(20));
  sun.position.copy(focus).add(V(30, 60, 25)); sun.target.position.copy(focus); sun.target.updateMatrixWorld();
  renderer.render(scene, camera);
  return renderer.domElement.toDataURL('image/jpeg', 0.92);
};
window.READY = true;
