// Look-dev: show one cat scan from a chosen angle (used to plan camera moves before building shots).
import { Canvas, useThree } from '@react-three/fiber';
import { Environment } from '@react-three/drei';
import { AbsoluteFill, delayRender, continueRender, getInputProps } from 'remotion';
import { useEffect, useState } from 'react';
import * as THREE from 'three';
import { loadScan, loadHDR, asset, V, loadGLB, makeRealCat, poseCat } from './kit/kit.js';
import { addJaw, setFace, tagEyes } from './kit/face.js';

export const RULES = {
  scan_table: (r, g, b, h, s, l) => l > 0.62 && s < 0.2,
  scan_orange: (r, g, b, h, s, l) => (s > 0.35 && (h < 0.03 || h > 0.9) && l < 0.6) || (h > 0.85 && l > 0.6),
  scan_other: (r, g, b, h, s, l) => h > 0.5 && h < 0.72 && s > 0.12,
  scan_cushion: (r, g, b, h, s, l) => (h > 0.5 && h < 0.7 && s > 0.15) || (l > 0.62 && s < 0.35 && h > 0.05 && h < 0.17),
  scan_bed: (r, g, b, h, s, l) => l > 0.55 && s < 0.25,
  scan_comfy: () => false,
  scan_table2: (r, g, b, h, s, l) => (l > 0.5 && s < 0.22) || (l > 0.62 && s < 0.3),
};
export const SCALE = { scan_table: 100, scan_other: 70, scan_bed: 100, scan_comfy: 14.4, scan_cushion: 50, scan_orange: 14 };
function Shot({ sc, az, el, dist, done, tgt }) {
  const { camera, gl, scene } = useThree();
  useEffect(() => {
    const b = new THREE.Box3().setFromObject(sc), c = tgt || b.getCenter(new THREE.Vector3()), r = b.getBoundingSphere(new THREE.Sphere()).radius;
    const d = dist || r / Math.sin(THREE.MathUtils.degToRad(16)), a = THREE.MathUtils.degToRad(az), e = THREE.MathUtils.degToRad(el);
    camera.position.set(c.x + d * Math.cos(e) * Math.sin(a), c.y + d * Math.sin(e), c.z + d * Math.cos(e) * Math.cos(a)); camera.lookAt(c); camera.near = 1; camera.far = 5000; camera.fov = 40; camera.updateProjectionMatrix();
    requestAnimationFrame(() => { gl.render(scene, camera); console.log('BOX', JSON.stringify({ min: b.min.toArray().map(x => +x.toFixed(1)), max: b.max.toArray().map(x => +x.toFixed(1)) })); done(); });
  }, []);
  return null;
}
export const Look = () => {
  const { name = 'scan_other', az = 35, el = 30, keep = 1, dist = 0, rule = null, tol = null, tx = null, ty = 0, tz = 0, model = null, msc = 0, rig = 0, open = 0, curl = 0, squint = 0, lookUp = 0, sit = 0, sh = -9, sp = 0.55, hx = 6 } = getInputProps();
  const [st, setSt] = useState(null); const [h] = useState(() => delayRender('look'));
  useEffect(() => { (async () => {
    const env = await loadHDR('kiara_interior_4k.hdr');
    if (+rig) { const cat = await makeRealCat({ fur: true }); poseCat(cat, {}); addJaw(cat); tagEyes(cat); if (+sit) { const P0 = {}; poseCat(cat, {}); const L = cat.legs; const feet = L.map((l, i) => { const f = cat.root.localToWorld(l.foot.clone()); if (l.kind === 'B') f.x += +hx; return f; }); poseCat(cat, { height: +sh, pitch: +sp, feet, look: new THREE.Vector3(80, 40, 0), lookK: 0.6, tail: { up: -0.3, curl: 0.6 } }); } else poseCat(cat, +lookUp ? { look: new THREE.Vector3(60, 60, 0), lookK: 1 } : {}); setFace(cat, { open: +open, curl: +curl, squint: +squint }); cat.root.updateMatrixWorld(true); console.log('INFO face', JSON.stringify(cat.faceInfo)); const hp = new THREE.Vector3(); cat.head.getWorldPosition(hp); console.log('INFO headbone', hp.toArray().map(x => +x.toFixed(1))); setSt({ env, sc: cat.root }); return; }
    if (model) { const g = await loadGLB(model); const PZ = getInputProps().pose; if (PZ) { const D = Math.PI / 180; g.scene.traverse((o) => { const r = PZ[o.name]; if (o.isBone && r) { o.rotation.x += r[0] * D; o.rotation.y += r[1] * D; o.rotation.z += r[2] * D; } }); g.scene.updateMatrixWorld(true); } const b = new THREE.Box3().setFromObject(g.scene); const k = +msc || 60 / b.getSize(new THREE.Vector3()).length(); g.scene.scale.setScalar(k); const b2 = new THREE.Box3().setFromObject(g.scene); const c = b2.getCenter(new THREE.Vector3()); g.scene.position.set(-c.x, -b2.min.y, -c.z); let nt = 0; g.scene.traverse(o => { if (o.isMesh) nt += (o.geometry.index ? o.geometry.index.count : o.geometry.attributes.position.count) / 3; }); console.log('INFO tris', nt, 'size', JSON.stringify(b.getSize(new THREE.Vector3()).toArray().map(x => +x.toFixed(3))), 'scaled box', JSON.stringify([b2.min.toArray().map(x=>+x.toFixed(1)), b2.max.toArray().map(x=>+x.toFixed(1))])); setSt({ env, sc: g.scene }); return; }
    const sc = await loadScan(asset(`cats/${name}.glb`), { scale: SCALE[name] ?? 100, drop: +keep ? RULES[rule || name] : null, keep: +keep ? 'largest' : 'all', planeTol: tol !== null ? +tol : name === 'scan_table' ? 1.3 : 0 });
    setSt({ env, sc });
  })(); }, []);
  return (<AbsoluteFill style={{ background: '#333' }}>
    {st && <Canvas frameloop="never" dpr={1} gl={{ preserveDrawingBuffer: true }} style={{ width: 1080, height: 1080 }}>
      <Environment map={st.env} background backgroundIntensity={0.5} />
      <directionalLight position={[100, 200, 120]} intensity={2} />
      <primitive object={st.sc} />
      <gridHelper args={[200, 40]} />
      {+msc > 0 && <><gridHelper args={[20, 20, 0xff0000, 0xffff00]} rotation-x={Math.PI / 2} position={[0, 0, 0]} /><gridHelper args={[20, 20, 0xff0000, 0x00ffff]} position={[0, 0.02, 0]} /></>}
      <axesHelper args={[60]} />
      <Shot sc={st.sc} az={+az} el={+el} dist={+dist} tgt={tx !== null ? new THREE.Vector3(+tx, +ty, +tz) : null} done={() => continueRender(h)} />
      {tx !== null && <mesh position={[+tx, +ty, +tz]}><sphereGeometry args={[0.6]} /><meshBasicMaterial color='red' /></mesh>}
    </Canvas>}
  </AbsoluteFill>);
};
