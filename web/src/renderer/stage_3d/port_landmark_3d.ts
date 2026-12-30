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

const ICONIC_PORT_GLBS: Readonly<Record<number, string>> = {
  0: "port_000_lisbon_baked.glb",       // 里斯本: 贝伦塔
  1: "port_001_seville.glb",            // 塞维尔: 吉拉尔达钟楼
  2: "port_002_istanbul.glb",           // 伊斯坦堡: 圣索菲亚大教堂 (四座宣礼塔)
  9: "port_009_pisa.glb",               // 比萨: 比萨斜塔
  13: "port_013_venice.glb",            // 威尼斯: 圣马可钟楼与总督府
  16: "port_016_athens.glb",            // 雅典: 帕特农神庙
  18: "port_018_alexandria.glb",        // 亚力山卓: 亚历山大灯塔
  29: "port_029_london.glb",            // 伦敦: 伦敦塔白塔
  33: "port_033_amsterdam.glb",         // 阿母斯特丹: 荷兰风车
  75: "port_075_cairo.glb",             // 开罗: 吉萨金字塔
  94: "port_094_quanzhou.glb",          // 泉州: 开元寺双塔
  95: "port_095_macao.glb",             // 澳门: 大三巴牌坊
  99: "port_099_nagasaki.glb",          // 长崎: 天守阁
};

export function resolvePortArchStyle(portId: number): PortArchStyle {
  // Real port IDs verified directly from web/assets/data/world.json!
  // East Asia: 94泉州, 95澳门, 96河内, 97长安, 98界, 99长崎
  if (portId >= 94 && portId <= 99) return "east_asia";
  // India & Spice Islands: 81迪普..93邦加
  if (portId >= 81 && portId <= 93) return "india";
  // Ottoman / North Africa / Levant / Red Sea / Persian Gulf
  if (
    portId === 2 || portId === 4 || portId === 5 ||
    (portId >= 18 && portId <= 22) ||
    portId === 26 ||
    (portId >= 68 && portId <= 80)
  ) return "islamic";
  // Northern Europe / Baltic / British Isles: 29伦敦..41卑尔根
  if (portId >= 29 && portId <= 41) return "north";
  // New World / Sub-Saharan Africa / Atlantic Islands: 42加拉卡斯..67马林迪
  if (portId >= 42 && portId <= 67) return "adobe";
  // Mediterranean & Iberia (0..17, 23..25, 27..28)
  return "euro";
}

function resolvePortGlbUrl(portId: number): string {
  const iconic = ICONIC_PORT_GLBS[portId];
  if (iconic) return `/assets/art/3d/glb/${iconic}`;
  if (portId >= 0 && portId < 130) {
    return `/assets/art/3d/glb/port_${String(portId).padStart(3, "0")}.glb`;
  }
  return `/assets/art/3d/glb/port_region_${resolvePortArchStyle(portId)}.glb`;
}

export interface WorldWonderDef {
  id: string;
  glb: string;
  wx: number;
  wy: number;
  size: number;
}

/** Real UW2 sailing-map coordinates (2160 x 1080, Greenwich x=179, Equator y=640). */
export const WORLD_WONDERS_3D: readonly WorldWonderDef[] = [
  { id: "pyramids", glb: "landmark_pyramids.glb", wx: 368, wy: 432, size: 11.5 },       // Giza Pyramids & Sphinx (Egypt)
  { id: "abu_simbel", glb: "landmark_abu_simbel.glb", wx: 382, wy: 536, size: 9.8 },    // Abu Simbel (Upper Nile / Red Sea)
  { id: "stonehenge", glb: "landmark_stonehenge.glb", wx: 168, wy: 270, size: 9.0 },    // Stonehenge (SW England)
  { id: "taj_mahal", glb: "landmark_taj_mahal.glb", wx: 646, wy: 468, size: 10.6 },     // Taj Mahal (India)
  { id: "angkor", glb: "landmark_angkor.glb", wx: 814, wy: 562, size: 10.2 },           // Angkor Wat (SE Asia)
  { id: "chichen_itza", glb: "landmark_chichen_itza.glb", wx: 1812, wy: 498, size: 9.8 }, // Chichén Itzá (Yucatan)
  { id: "moai", glb: "landmark_moai.glb", wx: 1682, wy: 842, size: 9.5 },               // Easter Island Moai (S. Pacific)
];

export function resolveVillageGlb(wx: number, wy: number): string {
  // Approximate regional village style from world coordinates (2160 x 1080)
  if (wx >= 740 && wx <= 1060 && wy >= 240 && wy <= 560) return "village_east_asia.glb";
  if (wx >= 560 && wx < 740 && wy >= 420 && wy <= 640) return "village_india.glb";
  if (wx >= 140 && wx <= 420 && wy < 310) return "village_north.glb";
  if ((wx >= 280 && wx <= 560 && wy >= 380 && wy <= 620) || (wx >= 155 && wx <= 310 && wy >= 390 && wy <= 480)) {
    return "village_islamic.glb";
  }
  if (wy >= 560 && wy <= 920 && (wx < 560 || wx > 1600)) return "village_tropical.glb";
  return "village_med.glb";
}

function attachFeatheredBakedGlb(glbGroup: THREE.Group, glbUrl: string, targetSize: number): void {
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
}

export function buildFeatheredDiorama3D(glbName: string, targetSize: number, rotY = 0): THREE.Group {
  const g = new THREE.Group();
  g.position.set(0, -0.08, 0);
  g.rotation.y = rotY;
  attachFeatheredBakedGlb(g, `/assets/art/3d/glb/${glbName}`, targetSize);
  return g;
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
  attachFeatheredBakedGlb(glbGroup, glbUrl, targetSize);
  glbGroup.rotation.y = seaAngleRad;
  return { group: glbGroup, beaconLight, beaconMat, pennant };
}
