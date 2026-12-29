// renderer/stage_3d/glb_loader.ts — Cached GLB/GLTF loader for high-craft PBR 3D assets
import * as THREE from "three";
import { GLTFLoader } from "three/examples/jsm/loaders/GLTFLoader.js";

const loader = new GLTFLoader();
const cache = new Map<string, Promise<THREE.Group | null>>();

/** Load a .glb asset once and return a fresh normalized clone scaled to targetExtent along maxAxis. */
export function loadGlbModel(
  url: string,
  targetExtent: number,
  alignBottomY = true,
): Promise<THREE.Group | null> {
  let p = cache.get(url);
  if (!p) {
    p = new Promise<THREE.Group | null>(resolve => {
      loader.load(
        url,
        gltf => {
          const root = gltf.scene;
          const box = new THREE.Box3().setFromObject(root);
          const size = new THREE.Vector3();
          const center = new THREE.Vector3();
          box.getSize(size);
          box.getCenter(center);
          const maxDim = Math.max(size.x, size.y, size.z, 1e-4);
          const s = targetExtent / maxDim;
          root.scale.setScalar(s);
          root.position.set(
            -center.x * s,
            alignBottomY ? -box.min.y * s : -center.y * s,
            -center.z * s,
          );
          root.traverse(obj => {
            if (obj instanceof THREE.Mesh) {
              obj.castShadow = true;
              obj.receiveShadow = true;
              const mats = Array.isArray(obj.material) ? obj.material : [obj.material];
              for (const mat of mats) {
                if (mat instanceof THREE.MeshStandardMaterial) {
                  mat.envMapIntensity = 0.85;
                  if (mat.map) mat.map.anisotropy = 4;
                }
              }
            }
          });
          const wrapper = new THREE.Group();
          wrapper.add(root);
          resolve(wrapper);
        },
        undefined,
        () => resolve(null),
      );
    });
    cache.set(url, p);
  }
  return p.then(g => (g ? g.clone(true) : null));
}
