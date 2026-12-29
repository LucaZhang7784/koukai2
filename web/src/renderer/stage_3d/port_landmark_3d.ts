// renderer/stage_3d/port_landmark_3d.ts — 优先加载本地 Hunyuan3D-2 高精 sculpted .glb 港口地标 + 深基座防穿模
import * as THREE from "three";
import { loadGlbModel } from "./glb_loader.ts";

export interface PortLandmarkRig {
  group: THREE.Group;
  beaconLight: THREE.PointLight;
  beaconMat: THREE.MeshStandardMaterial;
  pennant: THREE.Mesh;
}

export type PortArchStyle = "euro" | "islamic" | "east_asia" | "adobe";

const INK_COLOR = 0x4b3628;

let texStone: THREE.Texture | null = null;
let texRoof: THREE.Texture | null = null;
let texWood: THREE.Texture | null = null;

function ensureTextures() {
  if (!texStone) {
    const loader = new THREE.TextureLoader();
    texStone = loader.load("/assets/art/3d/port_stone_tex.png");
    texStone.wrapS = texStone.wrapT = THREE.RepeatWrapping;
    texStone.repeat.set(1.5, 1.5);
    texStone.colorSpace = THREE.SRGBColorSpace;
    texStone.anisotropy = 4;

    texRoof = loader.load("/assets/art/3d/port_roof_tex.png");
    texRoof.wrapS = texRoof.wrapT = THREE.RepeatWrapping;
    texRoof.repeat.set(2, 2);
    texRoof.colorSpace = THREE.SRGBColorSpace;
    texRoof.anisotropy = 4;

    texWood = loader.load("/assets/art/3d/ship_oak.png");
    texWood.wrapS = texWood.wrapT = THREE.RepeatWrapping;
    texWood.colorSpace = THREE.SRGBColorSpace;
  }
  return { texStone: texStone!, texRoof: texRoof!, texWood: texWood! };
}

function addInkEdges(mesh: THREE.Mesh, threshold = 48, opacity = 0.36): void {
  const edges = new THREE.EdgesGeometry(mesh.geometry, threshold);
  mesh.add(new THREE.LineSegments(edges, new THREE.LineBasicMaterial({ color: INK_COLOR, transparent: true, opacity })));
}

function makeToonBox(
  w: number, h: number, d: number,
  mat: THREE.Material,
  x: number, y: number, z: number,
  ink = true,
): THREE.Mesh {
  const m = new THREE.Mesh(new THREE.BoxGeometry(w, h, d), mat);
  m.position.set(x, y, z);
  m.castShadow = true;
  m.receiveShadow = true;
  if (ink) addInkEdges(m);
  return m;
}

export function resolvePortArchStyle(portId: number): PortArchStyle {
  // Approximate regional silhouette variety matching Uncharted Waters II ports
  // East Asia: Macao/Quanzhou/Nagasaki/Sakai etc. (IDs ~76-92)
  if (portId >= 75 && portId <= 92) return "east_asia";
  // Ottoman / North Africa / Middle East / Red Sea / Persia (IDs ~25-44, 58-70)
  if ((portId >= 24 && portId <= 44) || (portId >= 58 && portId <= 69)) return "islamic";
  // Sub-Saharan Africa / New World / Tropical (IDs ~45-57, 93+)
  if ((portId >= 45 && portId <= 57) || portId >= 93) return "adobe";
  return "euro";
}

export function buildPortLandmark3D(
  portId: number,
  toonRamp: THREE.DataTexture,
  seaAngleRad: number,
  isCapital = false,
): PortLandmarkRig {
  const { texStone, texRoof, texWood } = ensureTextures();
  const style = resolvePortArchStyle(portId);
  const group = new THREE.Group();
  // Rotate so the +Z harbor pier side faces the open ocean!
  group.rotation.y = seaAngleRad;

  const stoneTint = style === "islamic" ? 0xf2dfc0 : style === "adobe" ? 0xecd2ae : 0xffffff;
  const roofTint = style === "east_asia" ? 0x6f8b88 : style === "islamic" ? 0xd9c298 : 0xffffff;

  const stoneMat = new THREE.MeshToonMaterial({ color: stoneTint, map: texStone, gradientMap: toonRamp });
  const roofMat = new THREE.MeshToonMaterial({ color: roofTint, map: texRoof, gradientMap: toonRamp });
  const woodMat = new THREE.MeshToonMaterial({ color: 0xc29560, map: texWood, gradientMap: toonRamp });
  const windowMat = new THREE.MeshBasicMaterial({ color: 0x4d3b2c });
  const goldMat = new THREE.MeshToonMaterial({ color: 0xe6be68, gradientMap: toonRamp });
  const flagMat = new THREE.MeshToonMaterial({
    color: style === "east_asia" ? 0xba5b4c : style === "islamic" ? 0x5c8478 : 0xb85946,
    gradientMap: toonRamp,
    side: THREE.DoubleSide,
  });

  // For Lisbon (portId === 0): Route A Cycles-baked GI+AO 3D diorama (1 draw call, unlit MeshBasicMaterial!)
  if (portId === 0) {
    const glbGroup = new THREE.Group();
    glbGroup.position.set(0, -0.10, 0);

    const beaconMat = new THREE.MeshStandardMaterial({ color: 0xf7d882, emissive: 0xffb84c, emissiveIntensity: 0.35, roughness: 0.35 });
    const beaconLight = new THREE.PointLight(0xffcb7a, 0.0, 12.0, 1.4);
    beaconLight.position.set(-0.9, 1.2, 2.8);
    glbGroup.add(beaconLight);

    const flagGeo = new THREE.PlaneGeometry(0.01, 0.01);
    const pennant = new THREE.Mesh(flagGeo, flagMat);
    pennant.visible = false;
    glbGroup.add(pennant);

    loadGlbModel("/assets/art/3d/glb/port_000_lisbon_baked.glb", 8.8, true).then(glb => {
      if (!glb) return;
      glb.updateMatrixWorld(true);
      const box = new THREE.Box3().setFromObject(glb);

      glb.traverse(obj => {
        if (obj instanceof THREE.Mesh) {
          const srcMat = (Array.isArray(obj.material) ? obj.material[0] : obj.material) as THREE.MeshStandardMaterial;
          if (srcMat?.map) {
            srcMat.map.colorSpace = THREE.SRGBColorSpace;
            srcMat.map.anisotropy = 8;
          }
          // Compute bounding box strictly in mesh-local space so feathering is invariant to port world position/rotation!
          obj.geometry.computeBoundingBox();
          const lbox = obj.geometry.boundingBox ?? box;
          const lCenter = new THREE.Vector3();
          const lSize = new THREE.Vector3();
          lbox.getCenter(lCenter);
          lbox.getSize(lSize);
          const lHalfX = Math.max(0.5, lSize.x * 0.5);
          const lHalfZ = Math.max(0.5, lSize.z * 0.5);

          // Preserve exact Blender Cycles GI + AO lighting AND radially feather ONLY the low outer grass apron
          // so the rectangular terrain skirt dissolves seamlessly into the coastline with ZERO visible seam!
          if (srcMat?.map) {
            obj.material = new THREE.ShaderMaterial({
              name: "LisbonBakedFeathered",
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
                  // Soft elliptical + organic edge distance in [-1, 1] normalized patch space
                  float rectDist = max(abs(rel.x), abs(rel.y));
                  float radDist = length(rel);
                  float edgeDist = mix(radDist, rectDist, 0.35) + wobble;
                  float radialAlpha = 1.0 - smoothstep(0.60, 0.90, edgeDist);
                  // Only fade the low ground skirt so Belém Tower, houses, pier & trees stay 100% solid!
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
            obj.material = new THREE.MeshBasicMaterial({ name: "LisbonBakedUnlit", color: 0xffffff, toneMapped: false });
          }
          obj.castShadow = false;
          obj.receiveShadow = false;
          // Crisp, unmistakable MOONTOWN warm-sepia pen-and-ink linework!
          // 34deg draws architectural creases, eaves & tile-course lips cleanly, and filters out the feathered skirt edge!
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
              // Skip open outer terrain skirt edges that were alpha-feathered away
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
                  color: 0x3a2a20,
                  transparent: true,
                  opacity: 0.56,
                  depthWrite: false,
                }),
              ));
            }
            rawEdges.dispose();
          }
        }
      });
      glbGroup.add(glb);
    });

    glbGroup.rotation.y = seaAngleRad;
    return { group: glbGroup, beaconLight, beaconMat, pennant };
  }

  // 1. Deep beveled foundation bastion plinth (extends to y = -1.45 -> ZERO slope clipping!)
  const plinth = new THREE.Mesh(new THREE.CylinderGeometry(1.52, 1.88, 1.85, 8), stoneMat);
  plinth.position.set(0, -0.58, 0);
  plinth.rotation.y = Math.PI / 8;
  plinth.castShadow = true;
  plinth.receiveShadow = true;
  addInkEdges(plinth, 42, 0.34);
  group.add(plinth);

  let pennantTopY = 2.8;

  if (style === "euro") {
    // Belém-inspired fortified keep + lower bastion courtyard + 4 corner bartizan turrets
    const courtyard = makeToonBox(1.9, 0.72, 1.85, stoneMat, 0, 0.68, 0.12);
    group.add(courtyard);
    // Merlons around courtyard parapet
    for (let i = -2; i <= 2; i++) {
      group.add(makeToonBox(0.22, 0.18, 0.16, stoneMat, i * 0.36, 1.12, 0.96, false));
      group.add(makeToonBox(0.22, 0.18, 0.16, stoneMat, i * 0.36, 1.12, -0.72, false));
    }
    // Tall main keep tower at back of plinth
    const keepH = isCapital ? 2.0 : 1.65;
    const keep = makeToonBox(1.16, keepH, 1.12, stoneMat, 0, 0.90 + keepH * 0.5, -0.32);
    group.add(keep);
    // Keep flared overhanging machicolation cornice + parapet
    const capY = 0.90 + keepH;
    group.add(makeToonBox(1.42, 0.22, 1.38, stoneMat, 0, capY + 0.08, -0.32));
    for (let i = -2; i <= 2; i++) {
      group.add(makeToonBox(0.18, 0.16, 0.14, stoneMat, i * 0.26, capY + 0.26, 0.30, false));
      group.add(makeToonBox(0.18, 0.16, 0.14, stoneMat, i * 0.26, capY + 0.26, -0.94, false));
    }
    // Overhanging terracotta hip roof on main keep
    const mainRoof = new THREE.Mesh(new THREE.ConeGeometry(1.04, 0.68, 4), roofMat);
    mainRoof.position.set(0, capY + 0.56, -0.32);
    mainRoof.rotation.y = Math.PI / 4;
    mainRoof.castShadow = true;
    addInkEdges(mainRoof, 38, 0.38);
    group.add(mainRoof);

    // 4 Corner bartizan turrets with conical terracotta roofs
    const tPos: [number, number, number][] = [
      [-0.92, 1.02, 0.92], [0.92, 1.02, 0.92],
      [-0.68, capY - 0.08, -0.94], [0.68, capY - 0.08, -0.94],
    ];
    for (const [tx, ty, tz] of tPos) {
      const tur = new THREE.Mesh(new THREE.CylinderGeometry(0.20, 0.17, 0.54, 8), stoneMat);
      tur.position.set(tx, ty, tz);
      tur.castShadow = true;
      addInkEdges(tur, 48, 0.32);
      group.add(tur);
      const tRoof = new THREE.Mesh(new THREE.ConeGeometry(0.26, 0.34, 8), roofMat);
      tRoof.position.set(tx, ty + 0.44, tz);
      tRoof.castShadow = true;
      addInkEdges(tRoof, 48, 0.32);
      group.add(tRoof);
    }
    // Arched windows & loggia on front + side facades for crisp 360deg detail
    group.add(makeToonBox(0.62, 0.24, 0.24, stoneMat, 0, 1.54, 0.30, true));
    group.add(makeToonBox(0.68, 0.08, 0.32, roofMat, 0, 1.70, 0.32, false));
    for (const wx of [-0.26, 0.26]) {
      group.add(makeToonBox(0.14, 0.28, 0.06, windowMat, wx, capY - 0.46, 0.25, false));
      group.add(makeToonBox(0.14, 0.28, 0.06, windowMat, wx, capY - 0.46, -0.89, false));
    }
    for (const wz of [-0.12, -0.52]) {
      group.add(makeToonBox(0.06, 0.28, 0.14, windowMat, 0.59, capY - 0.46, wz, false));
      group.add(makeToonBox(0.06, 0.28, 0.14, windowMat, -0.59, capY - 0.46, wz, false));
    }
    pennantTopY = capY + 1.06;
  } else if (style === "islamic") {
    // Sandstone fortress + central dome + slender minaret
    group.add(makeToonBox(2.0, 0.85, 1.85, stoneMat, 0, 0.74, 0.05));
    const hall = makeToonBox(1.22, 1.05, 1.15, stoneMat, -0.1, 1.48, -0.18);
    group.add(hall);
    const dome = new THREE.Mesh(new THREE.SphereGeometry(0.56, 12, 8, 0, Math.PI * 2, 0, Math.PI * 0.62), roofMat);
    dome.position.set(-0.1, 2.02, -0.18);
    dome.castShadow = true;
    addInkEdges(dome, 48, 0.26);
    group.add(dome);
    const finial = new THREE.Mesh(new THREE.CylinderGeometry(0.02, 0.05, 0.32, 6), goldMat);
    finial.position.set(-0.1, 2.66, -0.18);
    group.add(finial);
    // Minaret tower
    const min = new THREE.Mesh(new THREE.CylinderGeometry(0.20, 0.24, 2.35, 8), stoneMat);
    min.position.set(0.76, 1.52, -0.58);
    min.castShadow = true;
    addInkEdges(min, 48, 0.32);
    group.add(min);
    const minCap = new THREE.Mesh(new THREE.ConeGeometry(0.26, 0.50, 8), roofMat);
    minCap.position.set(0.76, 2.92, -0.58);
    group.add(minCap);
    pennantTopY = 3.2;
  } else if (style === "east_asia") {
    // Layered upturned-eave pagoda / castle keep on stone base
    group.add(makeToonBox(1.85, 0.75, 1.75, stoneMat, 0, 0.72, 0));
    const tiers = isCapital ? 3 : 2;
    let y = 1.08;
    for (let i = 0; i < tiers; i++) {
      const s = 1.0 - i * 0.24;
      group.add(makeToonBox(1.25 * s, 0.58, 1.15 * s, woodMat, 0, y + 0.28, -0.1));
      const eave = new THREE.Mesh(new THREE.ConeGeometry(1.12 * s, 0.42, 4), roofMat);
      eave.position.set(0, y + 0.68, -0.1);
      eave.rotation.y = Math.PI / 4;
      eave.castShadow = true;
      addInkEdges(eave, 40, 0.36);
      group.add(eave);
      y += 0.66;
    }
    pennantTopY = y + 0.68;
  } else {
    // Sun-baked adobe terrace keep & watchtower
    group.add(makeToonBox(1.92, 0.80, 1.72, stoneMat, 0, 0.72, 0));
    group.add(makeToonBox(1.08, 1.18, 1.04, stoneMat, -0.25, 1.52, -0.22));
    group.add(makeToonBox(0.95, 0.14, 0.92, woodMat, 0.55, 1.24, 0.35));
    const turret = new THREE.Mesh(new THREE.CylinderGeometry(0.32, 0.36, 1.52, 8), stoneMat);
    turret.position.set(0.65, 1.38, -0.45);
    turret.castShadow = true;
    addInkEdges(turret, 48, 0.32);
    group.add(turret);
    const tCap = new THREE.Mesh(new THREE.ConeGeometry(0.42, 0.42, 8), roofMat);
    tCap.position.set(0.65, 2.32, -0.45);
    group.add(tCap);
    pennantTopY = 2.68;
  }

  // 2. Waving keep flagstaff & pennant
  const pole = new THREE.Mesh(new THREE.CylinderGeometry(0.025, 0.032, 0.85, 5), woodMat);
  pole.position.set(0, pennantTopY + 0.18, -0.32);
  group.add(pole);
  const pennantGeo = new THREE.PlaneGeometry(0.58, 0.22, 4, 1);
  pennantGeo.translate(0.29, 0, 0);
  const pennant = new THREE.Mesh(pennantGeo, flagMat);
  pennant.position.set(0, pennantTopY + 0.48, -0.32);
  group.add(pennant);

  // 3. Compact timber harbor landing quay snug against the bastion (ZERO ship collision!)
  const pier = makeToonBox(0.58, 0.22, 0.85, woodMat, 0, 0.34, 1.38, true);
  group.add(pier);
  for (const px of [-0.22, 0.22]) {
    const post = new THREE.Mesh(new THREE.CylinderGeometry(0.05, 0.06, 0.9, 6), woodMat);
    post.position.set(px, -0.06, 1.72);
    group.add(post);
  }
  const lanternPost = new THREE.Mesh(new THREE.CylinderGeometry(0.036, 0.044, 0.68, 6), woodMat);
  lanternPost.position.set(0, 0.76, 1.72);
  group.add(lanternPost);
  const beaconMat = new THREE.MeshStandardMaterial({
    color: 0xf7d882,
    emissive: 0xffb84c,
    emissiveIntensity: 0.25,
    roughness: 0.35,
  });
  const beacon = new THREE.Mesh(new THREE.BoxGeometry(0.14, 0.18, 0.14), beaconMat);
  beacon.position.set(0, 1.14, 1.72);
  addInkEdges(beacon, 45, 0.42);
  group.add(beacon);

  const beaconLight = new THREE.PointLight(0xffcb7a, 0.0, 10.0, 1.4);
  beaconLight.position.set(0, 1.28, 1.72);
  group.add(beaconLight);

  group.scale.setScalar(isCapital ? 1.12 : 0.96);
  return { group, beaconLight, beaconMat, pennant };
}
