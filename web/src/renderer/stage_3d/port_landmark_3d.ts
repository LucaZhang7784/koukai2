// renderer/stage_3d/port_landmark_3d.ts — 全海域 6 大区域 + 里斯本英雄港口 Cycles OptiX GI+AO 烘焙 3D 地标
// 每座港口仅 1 次 draw call，底部草皮裙边自动径向 Alpha 羽化并剔除开放外框幽灵线
import * as THREE from "three";
import { loadGlbModel } from "./glb_loader.ts";

export interface PortLandmarkRig {
  group: THREE.Group;
  beaconLight: THREE.PointLight;
  beaconMat: THREE.MeshStandardMaterial;
  pennant: THREE.Mesh;
}

export type PortArchStyle = "euro" | "north" | "islamic" | "india" | "east_asia" | "adobe";

const INK_COLOR = 0x3a2a20;

export function resolvePortArchStyle(portId: number): PortArchStyle {
  // East Asia: Macao/Quanzhou/Nagasaki/Sakai etc. (IDs ~75-92)
  if (portId >= 75 && portId <= 92) return "east_asia";
  // India / Spice Coast / Malacca (IDs ~68-74)
  if (portId >= 68 && portId <= 74) return "india";
  // Ottoman / North Africa / Middle East / Red Sea / Persia (IDs ~24-44, 58-67)
  if ((portId >= 24 && portId <= 44) || (portId >= 58 && portId <= 67)) return "islamic";
  // Sub-Saharan Africa / New World / Tropical (IDs ~45-57, 93+)
  if ((portId >= 45 && portId <= 57) || portId >= 93) return "adobe";
  // Northern Europe / Baltic / British Isles (IDs ~10-23)
  if (portId >= 10 && portId <= 23) return "north";
  return "euro";
}

function resolvePortGlbUrl(portId: number): string {
  if (portId === 0) return "/assets/art/3d/glb/port_000_lisbon_baked.glb";
  return `/assets/art/3d/glb/port_region_${resolvePortArchStyle(portId)}.glb`;
}

export function buildPortLandmark3D(
  portId: number,
  _toonRamp: THREE.DataTexture,
  seaAngleRad: number,
  _isCapital = false,
): PortLandmarkRig {
  const glbUrl = resolvePortGlbUrl(portId);
  const glbGroup = new THREE.Group();
  glbGroup.position.set(0, -0.10, 0);

  const beaconMat = new THREE.MeshStandardMaterial({
    color: 0xf7d882,
    emissive: 0xffb84c,
    emissiveIntensity: 0.35,
    roughness: 0.35,
  });
  const beaconLight = new THREE.PointLight(0xffcb7a, 0.0, 12.0, 1.4);
  beaconLight.position.set(-0.9, 1.2, 2.8);
  glbGroup.add(beaconLight);

  const flagGeo = new THREE.PlaneGeometry(0.01, 0.01);
  const flagMat = new THREE.MeshBasicMaterial({ color: 0xb85946, side: THREE.DoubleSide });
  const pennant = new THREE.Mesh(flagGeo, flagMat);
  pennant.visible = false;
  glbGroup.add(pennant);

  const targetSize = portId === 0 ? 8.8 : 8.2;
  loadGlbModel(glbUrl, targetSize, true).then(glb => {
    if (!glb) return;
    glb.updateMatrixWorld(true);
    const box = new THREE.Box3().setFromObject(glb);

    glb.traverse(obj => {
      if (!(obj instanceof THREE.Mesh)) return;
      const srcMat = (Array.isArray(obj.material) ? obj.material[0] : obj.material) as THREE.MeshStandardMaterial;
      if (srcMat?.map) {
        srcMat.map.colorSpace = THREE.SRGBColorSpace;
        srcMat.map.anisotropy = 8;
      }

      // Compute bounds strictly in mesh-local space so feathering is invariant to world position/rotation
      obj.geometry.computeBoundingBox();
      const lbox = obj.geometry.boundingBox ?? box;
      const lCenter = new THREE.Vector3();
      const lSize = new THREE.Vector3();
      lbox.getCenter(lCenter);
      lbox.getSize(lSize);
      const lHalfX = Math.max(0.5, lSize.x * 0.5);
      const lHalfZ = Math.max(0.5, lSize.z * 0.5);

      if (srcMat?.map) {
        obj.material = new THREE.ShaderMaterial({
          name: "PortBakedFeathered",
          uniforms: {
            uMap: { value: srcMat.map },
            uCenter: { value: lCenter },
            uHalfSize: { value: new THREE.Vector2(lHalfX, lHalfZ) },
            uBaseY: { value: lbox.min.y },
            uHeight: { value: Math.max(1.0, lSize.y) },
          },
          vertexShader: /* glsl */ `
            varying vec2 vUv;
            varying vec3 vObjPos;
            void main() {
              vUv = uv;
              vObjPos = position;
              gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0);
            }
          `,
          fragmentShader: /* glsl */ `
            uniform sampler2D uMap;
            uniform vec3 uCenter;
            uniform vec2 uHalfSize;
            uniform float uBaseY;
            uniform float uHeight;
            varying vec2 vUv;
            varying vec3 vObjPos;
            void main() {
              vec4 tex = texture2D(uMap, vUv);
              vec2 rel = (vObjPos.xz - uCenter.xz) / uHalfSize;
              float ang = atan(rel.y, rel.x);
              float wobble = 0.06 * sin(ang * 5.0 + 0.4) + 0.04 * cos(ang * 3.0 - 0.5);
              float rectDist = max(abs(rel.x), abs(rel.y));
              float radDist = length(rel);
              float edgeDist = mix(radDist, rectDist, 0.35) + wobble;
              float radialAlpha = 1.0 - smoothstep(0.60, 0.90, edgeDist);
              float ny = (vObjPos.y - uBaseY) / uHeight;
              float lowMask = 1.0 - smoothstep(0.16, 0.32, ny);
              float alpha = mix(1.0, radialAlpha, lowMask);
              if (alpha < 0.02) discard;
              gl_FragColor = vec4(tex.rgb, alpha);
              #include <colorspace_fragment>
            }
          `,
          transparent: true,
          depthWrite: true,
          toneMapped: false,
        });
      } else {
        obj.material = new THREE.MeshBasicMaterial({
          name: "PortBakedUnlit",
          color: 0xffffff,
          toneMapped: false,
        });
      }
      obj.castShadow = false;
      obj.receiveShadow = false;

      // Crisp warm-sepia pen-and-ink linework, skipping feathered outer skirt edges
      const rawEdges = new THREE.EdgesGeometry(obj.geometry, 34);
      const posAttr = rawEdges.attributes.position;
      if (posAttr && posAttr.count > 0) {
        const kept: number[] = [];
        const lh = Math.max(1.0, lSize.y);
        for (let i = 0; i < posAttr.count; i += 2) {
          const mx = (posAttr.getX(i) + posAttr.getX(i + 1)) * 0.5;
          const my = (posAttr.getY(i) + posAttr.getY(i + 1)) * 0.5;
          const mz = (posAttr.getZ(i) + posAttr.getZ(i + 1)) * 0.5;
          const rx = (mx - lCenter.x) / lHalfX;
          const rz = (mz - lCenter.z) / lHalfZ;
          const ny = (my - lbox.min.y) / lh;
          if (ny < 0.30 && Math.max(Math.abs(rx), Math.abs(rz)) > 0.66) continue;
          kept.push(
            posAttr.getX(i), posAttr.getY(i), posAttr.getZ(i),
            posAttr.getX(i + 1), posAttr.getY(i + 1), posAttr.getZ(i + 1),
          );
        }
        if (kept.length > 0) {
          const filteredGeo = new THREE.BufferGeometry();
          filteredGeo.setAttribute("position", new THREE.Float32BufferAttribute(kept, 3));
          obj.add(new THREE.LineSegments(
            filteredGeo,
            new THREE.LineBasicMaterial({
              color: INK_COLOR,
              transparent: true,
              opacity: 0.54,
              depthWrite: false,
            }),
          ));
        }
        rawEdges.dispose();
      }
    });
    glbGroup.add(glb);
  });

  glbGroup.rotation.y = seaAngleRad;
  return { group: glbGroup, beaconLight, beaconMat, pennant };
}
