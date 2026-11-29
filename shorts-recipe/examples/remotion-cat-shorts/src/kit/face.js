// A jaw and an upper lip for the rigged cat (the file has no facial bones), for the flehmen "stink face":
// vertices of the lower jaw are re-weighted to a new jaw bone hinged under the ear, vertices just above the mouth line
// to a lip bone; a mouth cavity, tongue and teeth sit inside so an open mouth shows a mouth, not the inside of the mesh.
import * as THREE from 'three';
import { clamp, smooth } from './kit.js';

export function addJaw(cat, { mouthDrop = 1.25, hingeBack = 5.6, lipH = 1.3, slope = 0.16 } = {}) {
  const body = cat.R.body, geo = body.geometry, P = geo.attributes.position, SI = geo.attributes.skinIndex, SW = geo.attributes.skinWeight;
  const bones = cat.R.bones, skel = cat.R.skel, hi = bones.indexOf(cat.head);
  // the back of each eyeball carries the iris too (the texture is mapped straight through, front to back): drop the back
  // half, which is inside the head and only ever shows through an open mouth
  cat.head.children.forEach((g) => { const m = g.isGroup && g.children[0];
    if (!m || !m.geometry || m.geometry.type !== 'SphereGeometry' || m.userData.trimmed) return;
    const src = m.geometry, I = src.index.array, Pe = src.attributes.position, keep = [];
    for (let t = 0; t < I.length; t += 3) if (Pe.getZ(I[t]) > -0.3 || Pe.getZ(I[t + 1]) > -0.3 || Pe.getZ(I[t + 2]) > -0.3) keep.push(I[t], I[t + 1], I[t + 2]);
    const g2 = src.clone(); g2.setIndex(keep); m.geometry = g2; m.userData.trimmed = true; });
  cat.root.updateMatrixWorld(true);
  // positions in root space (the rest pose), via the "top" group that holds the bones and meshes
  const M = cat.R.top.matrixWorld, rootInv = cat.root.matrixWorld.clone().invert(), toRoot = M.clone().premultiply(rootInv);
  const nose = new THREE.Vector3().fromArray(cat.faceInfo.nose);
  const mouthY = (x) => nose.y - mouthDrop - (nose.x - x) * slope;          // the mouth line, sloping down toward the corners
  const hinge = new THREE.Vector3(nose.x - hingeBack, mouthY(nose.x - hingeBack) + 0.2, 0);
  // new bones (children of the head), placed in joint space
  const headJ = skel.boneInverses[hi].clone().invert();                     // head joint matrix (joint space)
  const rootToJoint = toRoot.clone().invert();
  const mk = (name, pRoot) => {
    const b = new THREE.Bone(); b.name = name;
    const pJ = pRoot.clone().applyMatrix4(rootToJoint);                        // joint-space position
    const local = pJ.clone().applyMatrix4(headJ.clone().invert());             // head-local position
    b.position.copy(local); cat.head.add(b);
    const jm = headJ.clone().multiply(new THREE.Matrix4().makeTranslation(local.x, local.y, local.z));
    return { b, inv: jm.clone().invert() };
  };
  const jaw = mk('jaw', hinge), lip = mk('lip', new THREE.Vector3(nose.x - 1.0, mouthY(nose.x) + 0.6, 0));
  { const sl = [0.3, 1, 2, 3, 4, 5, 6].map((d) => ({ d, lo: 99, hi: -99 })); const q = new THREE.Vector3();
    for (let i = 0; i < P.count; i++) { let hw = 0; for (let k = 0; k < 4; k++) if (SI.getComponent(i, k) === hi) hw += SW.getComponent(i, k); if (hw < 0.25) continue; q.fromBufferAttribute(P, i).applyMatrix4(toRoot); if (Math.abs(q.z) > 0.8) continue;
      for (const s of sl) if (Math.abs(nose.x - s.d - q.x) < 0.35) { s.lo = Math.min(s.lo, q.y); s.hi = Math.max(s.hi, q.y); } }
    console.log('INFO profile', JSON.stringify(sl.map((s) => [s.d, +s.lo.toFixed(2), +s.hi.toFixed(2)]))); }
  const ji = bones.length, li = bones.length + 1;
  const v = new THREE.Vector3(); let nJ = 0, nL = 0; const cls = new Uint8Array(P.count), mz = new Float32Array(P.count);
  for (let i = 0; i < P.count; i++) {
    let hw = 0, hk = -1; for (let k = 0; k < 4; k++) if (SI.getComponent(i, k) === hi) { hw += SW.getComponent(i, k); hk = k; }
    if (hw < 0.25) continue;
    v.fromBufferAttribute(P, i).applyMatrix4(toRoot);
    const my = mouthY(v.x);
    const front = smooth(hinge.x - 0.6, hinge.x + 0.9, v.x);                      // only the muzzle, fading toward the hinge
    const wJ = front * (v.y < my ? 1 : 0) * hw;                                   // below the mouth line -> jaw (a clean split)
    cls[i] = v.x > nose.x - 2.9 && Math.abs(v.z) < 3.2 ? (v.y < my ? 1 : 2) : 0;
    mz[i] = 1;                                                                     // the head (its inside shows through an open mouth)
    const wL = smooth(nose.x - 3.6, nose.x - 1.6, v.x) * smooth(my - 0.05, my + 0.25, v.y) * (1 - smooth(my + lipH * 0.6, my + lipH, v.y)) * (1 - smooth(1.6, 2.6, Math.abs(v.z))) * hw;
    const put = (bi, w) => { if (w < 0.02) return; // move weight w from the head slot to bone bi (reuse the smallest slot)
      SW.setComponent(i, hk, SW.getComponent(i, hk) - w);
      let s = -1, sm = 9; for (let k = 0; k < 4; k++) { if (k === hk) continue; const ww = SW.getComponent(i, k); if (ww < sm) { sm = ww; s = k; } }
      if (sm > 0.001) SW.setComponent(i, hk, SW.getComponent(i, hk) + sm);   // fold the dropped influence back into the head
      SI.setComponent(i, s, bi); SW.setComponent(i, s, w); };
    if (wJ > 0.02) { put(ji, wJ); nJ++; } else if (wL > 0.02) { put(li, wL * 0.9); nL++; }
  }
  SI.needsUpdate = true; SW.needsUpdate = true;
  // cut the mouth: drop the triangles that bridge the lower jaw and the upper lip, so the jaw opens onto the mouth inside
  let cut = 0;
  if (geo.index) { const I = geo.index.array, keep = [];
    for (let t = 0; t < I.length; t += 3) { const c = [cls[I[t]], cls[I[t + 1]], cls[I[t + 2]]]; if (c.includes(1) && c.includes(2)) { cut++; continue; } keep.push(I[t], I[t + 1], I[t + 2]); }
    cat.mouthIdx = { closed: geo.index, open: new THREE.BufferAttribute(new Uint32Array(keep), 1) }; }
  const nb = [...bones, jaw.b, lip.b], ni = [...skel.boneInverses, jaw.inv, lip.inv];
  const sk2 = new THREE.Skeleton(nb, ni);
  const meshes = []; cat.root.traverse((o) => { if (o.isSkinnedMesh && o.geometry === geo) meshes.push(o); });
  meshes.forEach((m) => m.bind(sk2, m.bindMatrix));
  cat.R.bones = nb; cat.R.skel = sk2; cat.jaw = jaw.b; cat.lip = lip.b;
  // the inside of the head is drawn as the inside of a mouth (dark), so an open mouth shows a mouth, not the white fur
  // texture on the inside of the far side of the head. The model is wound inside out (its outer skin faces away from GL's
  // front), so the inside is what GL calls the front face.
  geo.setAttribute('aMZ', new THREE.BufferAttribute(mz, 1));
  { const bm = body.material, prev = bm.onBeforeCompile, key = bm.customProgramCacheKey ? bm.customProgramCacheKey() : '';
    console.log('INFO body side was', bm.side); bm.side = THREE.DoubleSide;
    bm.onBeforeCompile = (sh, r) => { if (prev) prev(sh, r);
      sh.vertexShader = sh.vertexShader.replace('#include <common>', '#include <common>\nattribute float aMZ; varying float vMZ;').replace('#include <begin_vertex>', '#include <begin_vertex>\nvMZ = aMZ;');
      sh.fragmentShader = sh.fragmentShader.replace('#include <common>', '#include <common>\nvarying float vMZ;')
        .replace('#include <map_fragment>', '#include <map_fragment>\nif (gl_FrontFacing && vMZ > 0.5) diffuseColor.rgb = vec3(0.07, 0.016, 0.02);')
        .replace('#include <opaque_fragment>', 'if (gl_FrontFacing && vMZ > 0.5) outgoingLight *= vec3(0.5, 0.26, 0.28);   // no grey sheen: a dark red mouth\n#include <opaque_fragment>'); };
    bm.customProgramCacheKey = () => key + '|mouth'; bm.needsUpdate = true; }
  // the side axis (cat's left) in head-local space, for opening the jaw
  const qh = cat.head.getWorldQuaternion(new THREE.Quaternion()).invert();
  cat.jawAxis = new THREE.Vector3(0, 0, 1).applyQuaternion(cat.root.getWorldQuaternion(new THREE.Quaternion())).applyQuaternion(qh).normalize();
  cat.jawRest = jaw.b.quaternion.clone(); cat.lipRest = lip.b.position.clone();
  // ---- inside the mouth: a dark cavity, a tongue, small teeth (in head / jaw space)
  cat.root.updateMatrixWorld(true);
  // built in root space (cm), then attached to the head / jaw so they follow every head turn and jaw drop
  const place = (mesh, pRoot, parent) => { cat.root.add(mesh); mesh.position.copy(pRoot); cat.root.updateMatrixWorld(true); parent.attach(mesh); return mesh; };
  const cav = new THREE.Mesh(new THREE.SphereGeometry(1, 32, 20), new THREE.MeshStandardMaterial({ color: 0x1a0507, roughness: 1, side: THREE.BackSide, envMapIntensity: 0.1 }));
  cav.scale.set(2.4, 0.8, 1.05); place(cav, new THREE.Vector3(nose.x - 3.2, mouthY(nose.x - 2.4) - 0.05, 0), cat.head);
  const tongue = new THREE.Mesh(new THREE.SphereGeometry(1, 32, 16), new THREE.MeshPhysicalMaterial({ color: 0xb85a64, roughness: 0.4, clearcoat: 0.3 }));
  tongue.scale.set(1.6, 0.26, 0.75); place(tongue, new THREE.Vector3(nose.x - 3.1, mouthY(nose.x - 3.0) - 0.5, 0), jaw.b);
  const toothM = new THREE.MeshPhysicalMaterial({ color: 0xf3efe2, roughness: 0.3, clearcoat: 0.6 });
  const fang = (pRoot, down, len, parent) => { const g = new THREE.ConeGeometry(0.1, len, 10); g.translate(0, -len / 2, 0); const m = new THREE.Mesh(g, toothM); if (!down) m.rotation.z = Math.PI; return place(m, pRoot, parent); };
  for (const s of [1, -1]) {
    fang(new THREE.Vector3(nose.x - 1.6, mouthY(nose.x - 1.6) + 0.35, s * 0.75), true, 0.55, cat.head);    // upper canines
    fang(new THREE.Vector3(nose.x - 1.4, mouthY(nose.x - 1.4) - 0.3, s * 0.75), false, 0.45, jaw.b);     // lower canines
    for (let k = 0; k < 3; k++) fang(new THREE.Vector3(nose.x - 0.85 - 0.05 * k, mouthY(nose.x - 0.85) + 0.12, s * (0.15 + 0.17 * k)), true, 0.14, cat.head);   // incisors
  }
  console.log('INFO jaw verts', nJ, 'lip verts', nL, 'cut tris', cut, 'indexed', !!geo.index);
  return cat;
}
// set the face: open 0..1 (jaw), curl 0..1 (upper lip lifts), squint 0..1 (eyes narrow)
export function setFace(cat, { open = 0, curl = 0, squint = 0 } = {}) {
  if (!cat.jaw) return;
  cat.jaw.quaternion.copy(cat.jawRest).multiply(new THREE.Quaternion().setFromAxisAngle(cat.jawAxis, -0.3 * open));
  const isOpen = open > 0.04 || curl > 0.08;   // (the mouth is cut open only while it is open)
  if (cat.mouthIdx) { const want = isOpen ? cat.mouthIdx.open : cat.mouthIdx.closed; if (cat.R.body.geometry.index !== want) cat.R.body.geometry.setIndex(want); }
  cat.lip.position.copy(cat.lipRest).add(new THREE.Vector3(0, 1, 0).multiplyScalar(0.06 * curl));
  cat.lip.rotation.set(0, 0, 0); cat.lip.quaternion.multiply(new THREE.Quaternion().setFromAxisAngle(cat.jawAxis, 0.25 * curl));
  cat.head.children.forEach((g) => { if (g.userData.isEye) { g.scale.y = g.userData.sy * (1 - 0.72 * squint); } });
}
export function tagEyes(cat) { cat.head.children.forEach((g) => { if (g.isGroup && g.children[0]?.geometry?.type === 'SphereGeometry' && !g.userData.isEye) { g.userData.isEye = true; g.userData.sy = g.scale.y; } }); }
