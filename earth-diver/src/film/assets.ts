import * as THREE from "three";
import { staticFile } from "remotion";
import have from "../stills.json";
import clips from "../clips.json";
import type { Assets } from "./film";

const load = (url: string, srgb: boolean) =>
  new Promise<THREE.Texture>((res, rej) => new THREE.TextureLoader().load(url, (t) => {
    t.colorSpace = srgb ? THREE.SRGBColorSpace : THREE.NoColorSpace;
    t.minFilter = THREE.LinearMipmapLinearFilter; t.magFilter = THREE.LinearFilter; t.anisotropy = 4;
    res(t);
  }, undefined, () => rej(new Error("could not load " + url))));

export async function loadAssets(): Promise<Assets> {
  const ids = have as string[];
  const [day, night, water, topo, ...rest] = await Promise.all([
    load(staticFile("textures/earth-blue-marble.jpg"), true), load(staticFile("textures/earth-night.jpg"), true),
    load(staticFile("textures/earth-water.png"), false), load(staticFile("textures/earth-topology.png"), false),
    ...ids.flatMap((id) => [load(staticFile(`stills/${id}.jpg`), true), load(staticFile(`stills/${id}_aux.png`), false)]),
  ]);
  const stills = new Map<string, { img: THREE.Texture; aux: THREE.Texture }>();
  ids.forEach((id, i) => {
    const aux = rest[i * 2 + 1]; aux.generateMipmaps = false; aux.minFilter = THREE.LinearFilter;
    stills.set(id, { img: rest[i * 2], aux });
  });
  return { stills, earth: { day, night, water, topo }, clips: clips as Record<string, number>, clipFrame: null };
}

/** One frame of a motion clip (and its depth). Loaded per rendered frame, so no mip chain. */
export async function loadClipFrame(id: string, k: number): Promise<{ id: string; k: number; img: THREE.Texture; aux: THREE.Texture }> {
  const n = String(k).padStart(3, "0");
  const [img, aux] = await Promise.all([load(staticFile(`clips/${id}/${n}.jpg`), true), load(staticFile(`clips/${id}/d${n}.jpg`), false)]);
  for (const t of [img, aux]) { t.generateMipmaps = false; t.minFilter = THREE.LinearFilter; t.anisotropy = 1; }
  return { id, k, img, aux };
}
