// renderer/stage_3d/sea_diorama.ts — 航海 3D 微缩海图沙盘 (Three.js + MOONTOWN 低多边形钢笔水粉风)
import * as THREE from "three";
import { SEA_WORLD_W, SEA_WORLD_H } from "../../data/sea_map.ts";
import { PortRegion } from "../../model/flags.ts";
import { WorldConst } from "../../model/world_helpers.ts";
import type { WorldModel } from "../../model/schema_views.ts";

export interface SeaDioramaNpc {
  id: number;
  wx: number;
  wy: number;
  dir: number;
  isEnemy: boolean;
}

export interface SeaDioramaFrame {
  model: WorldModel;
  heroWX: number;
  heroWY: number;
  heroDir: number; // 0..7 clockwise from N, or 8 stopped
  heroStopped: boolean;
  windDir: number; // 0..7
  windStr: number;
  timeMode: "day" | "dawn" | "dusk" | "night" | "storm" | "overcast";
  timeSec: number;
  npcFleets: SeaDioramaNpc[];
  isLand: (wx: number, wy: number) => boolean;
}

const STORAGE_KEY = "uw2_sea_3d";
const PATCH_HALF = 28; // 56x56 tiles around camera center
const TILE_SIZE = 1.0;

// Wrap-safe shortest signed delta on cylindrical world X
function wrapDelta(dx: number, w: number): number {
  let d = dx % w;
  if (d > w / 2) d -= w;
  if (d < -w / 2) d += w;
  return d;
}

// Deterministic hash for subtle low-poly height/color variation
function hash2(x: number, y: number): number {
  const n = Math.sin(x * 127.1 + y * 311.7) * 43758.5453123;
  return n - Math.floor(n);
}

// Direction index (0=N, 1=NE, 2=E, 3=SE, 4=S, 5=SW, 6=W, 7=NW) -> Three.js Y rotation
function dirToYaw(dir: number): number {
  const d = ((dir % 8) + 8) % 8;
  // Ship bow points along -Z in local coords; rotating clockwise from N (-Z) = negative Y rot
  return -d * (Math.PI / 4);
}

function addInkOutline(mesh: THREE.Mesh, color = 0x3b2d22, scale = 1.045): THREE.Mesh {
  const mat = new THREE.MeshBasicMaterial({ color, side: THREE.BackSide });
  const outline = new THREE.Mesh(mesh.geometry, mat);
  outline.scale.setScalar(scale);
  mesh.add(outline);
  return outline;
}

function buildCrossTexture(): THREE.CanvasTexture {
  const c = document.createElement("canvas");
  c.width = 128;
  c.height = 128;
  const ctx = c.getContext("2d")!;
  ctx.fillStyle = "#efe6cf";
  ctx.fillRect(0, 0, 128, 128);
  // Subtle woven linen grain
  ctx.fillStyle = "rgba(110,92,68,0.06)";
  for (let i = 0; i < 128; i += 4) ctx.fillRect(0, i, 128, 1);
  // Muted Morandi terracotta Order-of-Christ cross
  ctx.fillStyle = "#a46a5a";
  ctx.strokeStyle = "#463a30";
  ctx.lineWidth = 2.5;
  ctx.beginPath();
  ctx.moveTo(54, 22); ctx.lineTo(74, 22); ctx.lineTo(70, 54);
  ctx.lineTo(102, 50); ctx.lineTo(102, 74); ctx.lineTo(70, 70);
  ctx.lineTo(74, 106); ctx.lineTo(54, 106); ctx.lineTo(58, 70);
  ctx.lineTo(26, 74); ctx.lineTo(26, 50); ctx.lineTo(58, 54);
  ctx.closePath();
  ctx.fill();
  ctx.stroke();
  const tex = new THREE.CanvasTexture(c);
  tex.colorSpace = THREE.SRGBColorSpace;
  return tex;
}

interface ShipRig {
  root: THREE.Group;
  hull: THREE.Group;
  sails: THREE.Mesh[];
  pennant: THREE.Mesh;
  lantern: THREE.PointLight | null;
  lanternGlow: THREE.Mesh;
  wake: THREE.Mesh;
  yaw: number;
  prevYaw: number;
  bank: number;
}

let sharedCrossTex: THREE.CanvasTexture | null = null;

function buildCaravel3D(isHero: boolean, isEnemy = false): ShipRig {
  const root = new THREE.Group();
  const hull = new THREE.Group();
  root.add(hull);

  const woodDark = isHero ? 0x6b4b32 : isEnemy ? 0x4c4038 : 0x685748;
  const woodDeck = isHero ? 0xa37e58 : isEnemy ? 0x766457 : 0x8e7964;
  const sailColor = isHero ? 0xefe6cf : isEnemy ? 0xcabfb0 : 0xe0d8c7;
  const flagColor = isHero ? 0xa46a5a : isEnemy ? 0x7c443c : 0x607382;

  const hullMat = new THREE.MeshStandardMaterial({ color: woodDark, roughness: 0.92, metalness: 0.0, flatShading: true });
  const deckMat = new THREE.MeshStandardMaterial({ color: woodDeck, roughness: 0.9, metalness: 0.0, flatShading: true });
  const mastMat = new THREE.MeshStandardMaterial({ color: 0x5c402a, roughness: 0.95, metalness: 0.0, flatShading: true });

  // Sculpted hull body (tapered bow pointing -Z)
  const hullGeo = new THREE.BoxGeometry(0.92, 0.48, 2.05, 1, 1, 3);
  const pos = hullGeo.attributes.position;
  for (let i = 0; i < pos.count; i++) {
    const x = pos.getX(i);
    const y = pos.getY(i);
    const z = pos.getZ(i);
    // Taper bow (-Z) and slightly narrow stern (+Z)
    if (z < -0.5) pos.setX(i, x * 0.28);
    else if (z < 0.0) pos.setX(i, x * 0.92);
    if (z > 0.7 && y < 0) pos.setX(i, x * 0.78);
    // Taper keel downward
    if (y < 0) pos.setX(i, pos.getX(i) * 0.65);
  }
  hullGeo.computeVertexNormals();
  const hullMesh = new THREE.Mesh(hullGeo, hullMat);
  hullMesh.position.y = 0.22;
  hullMesh.castShadow = true;
  hullMesh.receiveShadow = true;
  addInkOutline(hullMesh, 0x3b2d22, 1.05);
  hull.add(hullMesh);

  // Raised quarterdeck (stern +Z)
  const poop = new THREE.Mesh(new THREE.BoxGeometry(0.82, 0.34, 0.68), deckMat);
  poop.position.set(0, 0.56, 0.62);
  poop.castShadow = true;
  addInkOutline(poop, 0x3b2d22, 1.05);
  hull.add(poop);

  // Bowsprit (-Z)
  const bowsprit = new THREE.Mesh(new THREE.CylinderGeometry(0.03, 0.055, 0.95, 5), mastMat);
  bowsprit.rotation.x = Math.PI * 0.38;
  bowsprit.position.set(0, 0.62, -1.25);
  hull.add(bowsprit);

  // 3 masts (fore, main, mizzen)
  const masts: [number, number, number][] = [
    [-0.58, 1.48, 0.56], // fore
    [0.05, 2.02, 0.86],  // main
    [0.64, 1.24, 0.48],  // mizzen
  ];
  const sails: THREE.Mesh[] = [];
  if (isHero && !sharedCrossTex) sharedCrossTex = buildCrossTexture();

  for (let idx = 0; idx < masts.length; idx++) {
    const [mz, mh, sw] = masts[idx];
    const mast = new THREE.Mesh(new THREE.CylinderGeometry(0.032, 0.05, mh, 6), mastMat);
    mast.position.set(0, 0.38 + mh / 2, mz);
    mast.castShadow = true;
    hull.add(mast);

    // Billowing curved square/lateen sail
    const sh = mh * 0.58;
    const sGeo = new THREE.PlaneGeometry(sw, sh, 4, 4);
    const sp = sGeo.attributes.position;
    for (let i = 0; i < sp.count; i++) {
      const sx = sp.getX(i) / (sw * 0.5);
      const sy = sp.getY(i) / (sh * 0.5);
      // Billow forward (-Z)
      const bulge = (1 - sx * sx * 0.4) * (1 - sy * sy * 0.65) * 0.24;
      sp.setZ(i, -bulge);
    }
    sGeo.computeVertexNormals();
    const sailMat = new THREE.MeshStandardMaterial({
      color: idx === 1 && isHero ? 0xffffff : sailColor,
      map: idx === 1 && isHero ? sharedCrossTex : null,
      roughness: 0.96,
      metalness: 0.0,
      side: THREE.DoubleSide,
      flatShading: true,
    });
    const sail = new THREE.Mesh(sGeo, sailMat);
    sail.position.set(0, 0.52 + mh * 0.54, mz - 0.06);
    sail.castShadow = true;
    hull.add(sail);
    sails.push(sail);
  }

  // Pennant flag on mainmast
  const penGeo = new THREE.PlaneGeometry(0.56, 0.14, 3, 1);
  penGeo.translate(0.28, 0, 0);
  const pennant = new THREE.Mesh(
    penGeo,
    new THREE.MeshBasicMaterial({ color: flagColor, side: THREE.DoubleSide }),
  );
  pennant.position.set(0, 2.38, 0.05);
  hull.add(pennant);

  // Warm stern lantern
  const lanternGlow = new THREE.Mesh(
    new THREE.SphereGeometry(0.08, 6, 6),
    new THREE.MeshBasicMaterial({ color: 0xf4c878 }),
  );
  lanternGlow.position.set(0, 0.78, 1.0);
  hull.add(lanternGlow);
  let lantern: THREE.PointLight | null = null;
  if (isHero) {
    lantern = new THREE.PointLight(0xffbe66, 0.0, 9.0, 1.6);
    lantern.position.set(0, 1.15, 1.1);
    hull.add(lantern);
  }

  // Soft subtle V-shaped wake plane behind stern
  const wakeGeo = new THREE.PlaneGeometry(1.5, 2.2);
  wakeGeo.rotateX(-Math.PI / 2);
  const wCanvas = document.createElement("canvas");
  wCanvas.width = 64; wCanvas.height = 64;
  const wctx = wCanvas.getContext("2d")!;
  const grad = wctx.createLinearGradient(0, 0, 0, 64);
  grad.addColorStop(0, "rgba(235, 227, 208, 0.42)");
  grad.addColorStop(1, "rgba(235, 227, 208, 0.0)");
  wctx.strokeStyle = grad;
  wctx.lineWidth = 4;
  wctx.beginPath(); wctx.moveTo(32, 2); wctx.lineTo(6, 62); wctx.stroke();
  wctx.beginPath(); wctx.moveTo(32, 2); wctx.lineTo(58, 62); wctx.stroke();
  const wakeTex = new THREE.CanvasTexture(wCanvas);
  const wake = new THREE.Mesh(
    wakeGeo,
    new THREE.MeshBasicMaterial({ map: wakeTex, transparent: true, depthWrite: false, opacity: 0.75 }),
  );
  wake.position.set(0, 0.04, 1.85);
  root.add(wake);

  root.scale.setScalar(isHero ? 1.18 : 0.96);
  return { root, hull, sails, pennant, lantern, lanternGlow, wake, yaw: 0, prevYaw: 0, bank: 0 };
}

function buildPortBeacon3D(isMajor: boolean): THREE.Group {
  const g = new THREE.Group();
  const stoneMat = new THREE.MeshStandardMaterial({ color: 0xe6dcc5, roughness: 0.94, flatShading: true });
  const roofMat = new THREE.MeshStandardMaterial({ color: 0xae6e57, roughness: 0.9, flatShading: true });

  // Main tower / lighthouse
  const th = isMajor ? 2.2 : 1.5;
  const tower = new THREE.Mesh(new THREE.CylinderGeometry(0.32, 0.44, th, 6), stoneMat);
  tower.position.y = th / 2;
  tower.castShadow = true;
  addInkOutline(tower, 0x3b2d22, 1.06);
  g.add(tower);

  const roof = new THREE.Mesh(new THREE.ConeGeometry(0.46, 0.65, 6), roofMat);
  roof.position.y = th + 0.32;
  roof.castShadow = true;
  addInkOutline(roof, 0x3b2d22, 1.06);
  g.add(roof);

  // Warm beacon glow
  const lamp = new THREE.Mesh(
    new THREE.SphereGeometry(0.14, 6, 6),
    new THREE.MeshBasicMaterial({ color: 0xffd07a }),
  );
  lamp.position.y = th - 0.1;
  g.add(lamp);

  // Cluster of tiny coastal houses
  const housePositions: [number, number, number][] = isMajor
    ? [[-0.85, 0.3, 0.4], [0.82, 0.32, 0.35], [-0.45, 0.28, -0.78], [0.7, 0.26, -0.65]]
    : [[-0.72, 0.28, 0.35], [0.68, 0.28, -0.45]];
  for (const [hx, hy, hz] of housePositions) {
    const body = new THREE.Mesh(new THREE.BoxGeometry(0.56, hy * 2, 0.48), stoneMat);
    body.position.set(hx, hy, hz);
    body.castShadow = true;
    addInkOutline(body, 0x3b2d22, 1.06);
    g.add(body);
    const hr = new THREE.Mesh(new THREE.ConeGeometry(0.42, 0.36, 4), roofMat);
    hr.rotation.y = Math.PI / 4;
    hr.position.set(hx, hy * 2 + 0.17, hz);
    hr.castShadow = true;
    g.add(hr);
  }
  return g;
}

class SeaDioramaEngine {
  canvas: HTMLCanvasElement;
  renderer: THREE.WebGLRenderer;
  scene: THREE.Scene;
  camera: THREE.PerspectiveCamera;
  hemiLight: THREE.HemisphereLight;
  sunLight: THREE.DirectionalLight;
  seaGeo: THREE.PlaneGeometry;
  seaBasePos: Float32Array;
  seaMat: THREE.MeshStandardMaterial;
  terrainGroup: THREE.Group;
  portsGroup: THREE.Group;
  npcsGroup: THREE.Group;
  heroRig: ShipRig;
  npcRigs = new Map<number, ShipRig>();
  lastPatchKey = "";
  lastAnchorX = 0;
  lastAnchorY = 0;
  camDist = 26;
  camPitch = 0.72; // radians above horizon
  camYawOffset = 0.0;
  dragging = false;
  lastPtrX = 0;
  lastPtrY = 0;

  constructor(host: HTMLElement) {
    this.canvas = document.createElement("canvas");
    this.canvas.className = "uw2-sea-3d-canvas";
    this.canvas.style.cssText = "position:fixed;inset:0;width:100vw;height:100vh;z-index:1;display:block;";
    host.appendChild(this.canvas);

    this.renderer = new THREE.WebGLRenderer({ canvas: this.canvas, antialias: true, powerPreference: "high-performance" });
    this.renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, 2));
    this.renderer.shadowMap.enabled = true;
    this.renderer.shadowMap.type = THREE.PCFSoftShadowMap;
    this.renderer.toneMapping = THREE.ACESFilmicToneMapping;
    this.renderer.toneMappingExposure = 1.02;

    this.scene = new THREE.Scene();
    this.scene.background = new THREE.Color(0x526e7e);
    this.scene.fog = new THREE.FogExp2(0x526e7e, 0.0155);

    this.camera = new THREE.PerspectiveCamera(34, window.innerWidth / Math.max(1, window.innerHeight), 0.5, 220);

    this.hemiLight = new THREE.HemisphereLight(0xf3ead6, 0x3b4d5a, 0.92);
    this.scene.add(this.hemiLight);

    this.sunLight = new THREE.DirectionalLight(0xfff0d4, 1.35);
    this.sunLight.position.set(18, 28, 16);
    this.sunLight.castShadow = true;
    this.sunLight.shadow.mapSize.set(1024, 1024);
    this.sunLight.shadow.camera.near = 2;
    this.sunLight.shadow.camera.far = 90;
    const d = 28;
    this.sunLight.shadow.camera.left = -d;
    this.sunLight.shadow.camera.right = d;
    this.sunLight.shadow.camera.top = d;
    this.sunLight.shadow.camera.bottom = -d;
    this.sunLight.shadow.bias = -0.0005;
    this.scene.add(this.sunLight);
    this.scene.add(this.sunLight.target);

    // Animated low-poly Morandi slate-blue ocean plane
    this.seaGeo = new THREE.PlaneGeometry(PATCH_HALF * 3.0, PATCH_HALF * 3.0, 56, 56);
    this.seaGeo.rotateX(-Math.PI / 2);
    this.seaBasePos = Float32Array.from(this.seaGeo.attributes.position.array as Float32Array);
    this.seaMat = new THREE.MeshStandardMaterial({
      color: 0x456372,
      roughness: 0.84,
      metalness: 0.04,
      flatShading: true,
    });
    const seaMesh = new THREE.Mesh(this.seaGeo, this.seaMat);
    seaMesh.receiveShadow = true;
    this.scene.add(seaMesh);

    this.terrainGroup = new THREE.Group();
    this.portsGroup = new THREE.Group();
    this.npcsGroup = new THREE.Group();
    this.scene.add(this.terrainGroup, this.portsGroup, this.npcsGroup);

    this.heroRig = buildCaravel3D(true);
    this.scene.add(this.heroRig.root);

    // Subtle right-drag / wheel camera orbit & zoom (never blocks left-click sailing!)
    this.canvas.addEventListener("contextmenu", e => e.preventDefault());
    this.canvas.addEventListener("pointerdown", e => {
      if (e.button === 2 || e.shiftKey) {
        this.dragging = true;
        this.lastPtrX = e.clientX;
        this.lastPtrY = e.clientY;
        this.canvas.setPointerCapture?.(e.pointerId);
      }
    });
    this.canvas.addEventListener("pointermove", e => {
      if (!this.dragging) return;
      const dx = e.clientX - this.lastPtrX;
      const dy = e.clientY - this.lastPtrY;
      this.lastPtrX = e.clientX;
      this.lastPtrY = e.clientY;
      this.camYawOffset -= dx * 0.006;
      this.camPitch = Math.max(0.38, Math.min(1.18, this.camPitch + dy * 0.005));
    });
    this.canvas.addEventListener("pointerup", () => { this.dragging = false; });
    this.canvas.addEventListener("wheel", e => {
      this.camDist = Math.max(14, Math.min(44, this.camDist + e.deltaY * 0.015));
    }, { passive: true });

    this.resize();
  }

  resize() {
    const w = window.innerWidth;
    const h = Math.max(1, window.innerHeight);
    this.renderer.setSize(w, h, false);
    this.camera.aspect = w / h;
    this.camera.updateProjectionMatrix();
  }

  applyAtmosphere(mode: SeaDioramaFrame["timeMode"]) {
    let sky = 0x627c88;
    let seaCol = 0x456372;
    let hemiSky = 0xf2e8d4;
    let hemiGnd = 0x3b4d5a;
    let sunCol = 0xfff0d4;
    let sunInt = 1.32;
    let sunPos: [number, number, number] = [18, 28, 16];
    let fogDens = 0.013;
    let lanternInt = 0.0;

    if (mode === "dawn") {
      sky = 0xa79589; seaCol = 0x4e6472; hemiSky = 0xf5d6bd; sunCol = 0xffc899; sunInt = 1.1; sunPos = [28, 14, 10]; fogDens = 0.015; lanternInt = 1.4;
    } else if (mode === "dusk") {
      sky = 0x8d7570; seaCol = 0x455868; hemiSky = 0xebbda0; sunCol = 0xffab78; sunInt = 1.05; sunPos = [-28, 12, 12]; fogDens = 0.015; lanternInt = 2.2;
    } else if (mode === "night") {
      sky = 0x263544; seaCol = 0x243647; hemiSky = 0x7f99b3; hemiGnd = 0x16202b; sunCol = 0xa8c2dd; sunInt = 0.62; sunPos = [-14, 24, -12]; fogDens = 0.016; lanternInt = 4.2;
    } else if (mode === "storm" || mode === "overcast") {
      sky = 0x52616a; seaCol = 0x3a4d57; hemiSky = 0xc9d0d4; sunCol = 0xdce0e2; sunInt = 0.78; fogDens = 0.02; lanternInt = 1.8;
    }

    (this.scene.background as THREE.Color).setHex(sky);
    (this.scene.fog as THREE.FogExp2).color.setHex(sky);
    (this.scene.fog as THREE.FogExp2).density = fogDens;
    this.seaMat.color.setHex(seaCol);
    this.hemiLight.color.setHex(hemiSky);
    this.hemiLight.groundColor.setHex(hemiGnd);
    this.sunLight.color.setHex(sunCol);
    this.sunLight.intensity = sunInt;
    this.sunLight.position.set(sunPos[0], sunPos[1], sunPos[2]);
    if (this.heroRig.lantern) this.heroRig.lantern.intensity = lanternInt;
  }

  rebuildTerrainPatch(frame: SeaDioramaFrame, ax: number, ay: number) {
    // Clear old terrain & port beacons
    while (this.terrainGroup.children.length) {
      const ch = this.terrainGroup.children.pop() as THREE.Mesh;
      ch.geometry?.dispose?.();
    }
    while (this.portsGroup.children.length) {
      this.portsGroup.children.pop();
    }

    const landBoxes: { x: number; z: number; h: number; col: number }[] = [];
    const shoreBoxes: { x: number; z: number }[] = [];

    for (let dy = -PATCH_HALF; dy <= PATCH_HALF; dy++) {
      const wy = ay + dy;
      if (wy < 0 || wy >= SEA_WORLD_H) continue;
      for (let dx = -PATCH_HALF; dx <= PATCH_HALF; dx++) {
        const wx = ((ax + dx) % SEA_WORLD_W + SEA_WORLD_W) % SEA_WORLD_W;
        if (!frame.isLand(wx, wy)) continue;
        // Check if adjacent to ocean (coastal bevel)
        const nLand =
          (frame.isLand(wx - 1, wy) ? 1 : 0) +
          (frame.isLand(wx + 1, wy) ? 1 : 0) +
          (frame.isLand(wx, wy - 1) ? 1 : 0) +
          (frame.isLand(wx, wy + 1) ? 1 : 0);
        const hNoise = hash2(wx, wy);
        if (nLand < 4) {
          landBoxes.push({ x: dx * TILE_SIZE, z: dy * TILE_SIZE, h: 0.42 + hNoise * 0.24, col: 0xc2b28f });
          shoreBoxes.push({ x: dx * TILE_SIZE, z: dy * TILE_SIZE });
        } else {
          // Inland low-poly rolling Morandi hills
          const col = hNoise > 0.72 ? 0x8b816e : hNoise > 0.35 ? 0x6f815d : 0x7b8d66;
          landBoxes.push({ x: dx * TILE_SIZE, z: dy * TILE_SIZE, h: 0.78 + hNoise * 0.85, col });
        }
      }
    }

    if (landBoxes.length > 0) {
      const boxGeo = new THREE.BoxGeometry(TILE_SIZE * 1.03, 1.0, TILE_SIZE * 1.03);
      const boxMat = new THREE.MeshStandardMaterial({ roughness: 0.94, metalness: 0.0, flatShading: true });
      const inst = new THREE.InstancedMesh(boxGeo, boxMat, landBoxes.length);
      inst.castShadow = true;
      inst.receiveShadow = true;
      const dummy = new THREE.Object3D();
      const tmpCol = new THREE.Color();
      for (let i = 0; i < landBoxes.length; i++) {
        const b = landBoxes[i];
        dummy.position.set(b.x, b.h * 0.5 - 0.12, b.z);
        dummy.scale.set(1, b.h, 1);
        dummy.updateMatrix();
        inst.setMatrixAt(i, dummy.matrix);
        tmpCol.setHex(b.col);
        inst.setColorAt(i, tmpCol);
      }
      inst.instanceMatrix.needsUpdate = true;
      if (inst.instanceColor) inst.instanceColor.needsUpdate = true;
      this.terrainGroup.add(inst);
    }

    // Shallow turquoise-sand coastal shelf lip
    if (shoreBoxes.length > 0) {
      const shelfGeo = new THREE.BoxGeometry(TILE_SIZE * 1.48, 0.08, TILE_SIZE * 1.48);
      const shelfMat = new THREE.MeshBasicMaterial({ color: 0x6a8d96, transparent: true, opacity: 0.45 });
      const shelf = new THREE.InstancedMesh(shelfGeo, shelfMat, shoreBoxes.length);
      const dummy = new THREE.Object3D();
      for (let i = 0; i < shoreBoxes.length; i++) {
        dummy.position.set(shoreBoxes[i].x, -0.02, shoreBoxes[i].z);
        dummy.updateMatrix();
        shelf.setMatrixAt(i, dummy.matrix);
      }
      shelf.instanceMatrix.needsUpdate = true;
      this.terrainGroup.add(shelf);
    }

    // Discovered ports within visible patch
    const m = frame.model;
    for (let id = 0; id < WorldConst.TOTAL_PORTS; id++) {
      const p = m.port(id);
      if (!(p.region & PortRegion.DISCOVERED)) continue;
      const dx = wrapDelta(p.x - ax, SEA_WORLD_W);
      const dy = p.y - ay;
      if (Math.abs(dx) > PATCH_HALF - 2 || Math.abs(dy) > PATCH_HALF - 2) continue;
      const eco = m.portEconomy(id);
      const major = Math.max(eco.commerce, eco.industry) >= 500;
      const beacon = buildPortBeacon3D(major);
      beacon.position.set(dx * TILE_SIZE, 0.55, dy * TILE_SIZE);
      this.portsGroup.add(beacon);
    }
  }

  render(frame: SeaDioramaFrame) {
    this.applyAtmosphere(frame.timeMode);

    // Rebuild static terrain patch when anchor moves >= 4 tiles
    const ax = Math.floor(frame.heroWX);
    const ay = Math.floor(frame.heroWY);
    const pKey = `${Math.floor(ax / 4)},${Math.floor(ay / 4)}`;
    if (pKey !== this.lastPatchKey) {
      this.lastPatchKey = pKey;
      this.lastAnchorX = ax;
      this.lastAnchorY = ay;
      this.rebuildTerrainPatch(frame, ax, ay);
    }

    // Vertex-displaced low-poly ocean swells (Morandi slate-blue, NO static foam!)
    const pos = this.seaGeo.attributes.position as THREE.BufferAttribute;
    const t = frame.timeSec;
    for (let i = 0; i < pos.count; i++) {
      const bx = this.seaBasePos[i * 3];
      const bz = this.seaBasePos[i * 3 + 2];
      const w =
        Math.sin(bx * 0.28 + t * 1.15) * 0.14 +
        Math.cos(bz * 0.34 - t * 0.92) * 0.12 +
        Math.sin((bx + bz) * 0.19 + t * 0.65) * 0.09;
      pos.setY(i, w);
    }
    pos.needsUpdate = true;
    this.seaGeo.computeVertexNormals();

    // Position hero ship relative to current patch anchor
    const hdx = wrapDelta(frame.heroWX - this.lastAnchorX, SEA_WORLD_W);
    const hdz = frame.heroWY - this.lastAnchorY;
    this.heroRig.root.position.set(hdx * TILE_SIZE, 0.02, hdz * TILE_SIZE);

    // Smooth yaw turn & banking
    if (frame.heroDir < 8) {
      const targetYaw = dirToYaw(frame.heroDir);
      let diff = targetYaw - this.heroRig.yaw;
      while (diff > Math.PI) diff -= Math.PI * 2;
      while (diff < -Math.PI) diff += Math.PI * 2;
      this.heroRig.yaw += diff * 0.14;
      const targetBank = Math.max(-0.22, Math.min(0.22, diff * 0.65));
      this.heroRig.bank += (targetBank - this.heroRig.bank) * 0.12;
    } else {
      this.heroRig.bank *= 0.92;
    }
    this.heroRig.root.rotation.y = this.heroRig.yaw;
    this.heroRig.hull.rotation.z = this.heroRig.bank + Math.sin(t * 1.65) * 0.045;
    this.heroRig.hull.rotation.x = Math.cos(t * 1.25) * 0.032;
    this.heroRig.hull.position.y = Math.sin(t * 1.4) * 0.06;
    this.heroRig.wake.visible = !frame.heroStopped;
    this.heroRig.pennant.rotation.y = Math.sin(t * 5.5) * 0.22 + (frame.windDir * 0.18 - this.heroRig.yaw * 0.3);

    // Sync NPC fleets
    const aliveIds = new Set<number>();
    for (const nf of frame.npcFleets) {
      aliveIds.add(nf.id);
      let rig = this.npcRigs.get(nf.id);
      if (!rig) {
        rig = buildCaravel3D(false, nf.isEnemy);
        this.npcRigs.set(nf.id, rig);
        this.npcsGroup.add(rig.root);
      }
      const dx = wrapDelta(nf.wx - this.lastAnchorX, SEA_WORLD_W);
      const dz = nf.wy - this.lastAnchorY;
      rig.root.position.set(dx * TILE_SIZE, 0.02, dz * TILE_SIZE);
      rig.root.visible = Math.abs(dx) < PATCH_HALF && Math.abs(dz) < PATCH_HALF;
      if (nf.dir < 8) rig.root.rotation.y = dirToYaw(nf.dir);
      rig.hull.rotation.z = Math.sin(t * 1.5 + nf.id) * 0.045;
      rig.hull.position.y = Math.sin(t * 1.3 + nf.id) * 0.05;
    }
    for (const [id, rig] of this.npcRigs.entries()) {
      if (!aliveIds.has(id)) {
        this.npcsGroup.remove(rig.root);
        this.npcRigs.delete(id);
      }
    }

    // Orbit tilt-shift camera around hero ship
    const tx = hdx * TILE_SIZE;
    const tz = hdz * TILE_SIZE;
    const cx = tx + Math.sin(this.camYawOffset) * Math.cos(this.camPitch) * this.camDist;
    const cy = Math.sin(this.camPitch) * this.camDist;
    const cz = tz + Math.cos(this.camYawOffset) * Math.cos(this.camPitch) * this.camDist;
    this.camera.position.set(cx, cy, cz);
    this.camera.lookAt(tx, 0.4, tz);

    this.renderer.render(this.scene, this.camera);
  }

  setVisible(v: boolean) {
    this.canvas.style.display = v ? "block" : "none";
  }

  dispose() {
    this.renderer.dispose();
    this.canvas.remove();
  }
}

let singleton: SeaDioramaEngine | null = null;
let toggleBtn: HTMLButtonElement | null = null;

export function isSea3dEnabled(): boolean {
  try {
    const v = localStorage.getItem(STORAGE_KEY);
    return v === null ? true : v === "1";
  } catch {
    return true;
  }
}

export function setSea3dEnabled(on: boolean): void {
  try { localStorage.setItem(STORAGE_KEY, on ? "1" : "0"); } catch {}
  if (toggleBtn) {
    toggleBtn.textContent = on ? "3D" : "2.5D";
    toggleBtn.classList.toggle("is-3d-on", on);
  }
  if (!on && singleton) singleton.setVisible(false);
}

function ensureToggleButton(): HTMLButtonElement | null {
  const host = document.getElementById("uw2-stage") || document.body;
  if (toggleBtn && toggleBtn.parentElement === host) return toggleBtn;
  toggleBtn = document.createElement("button");
  toggleBtn.type = "button";
  toggleBtn.className = "uw2-sea-3d-toggle";
  const on = isSea3dEnabled();
  toggleBtn.textContent = on ? "3D" : "2.5D";
  toggleBtn.title = "切换 3D 沙盘 / 2.5D 渲染（右键拖动旋转视角，滚轮缩放）";
  toggleBtn.classList.toggle("is-3d-on", on);
  toggleBtn.addEventListener("click", e => {
    e.stopPropagation();
    setSea3dEnabled(!isSea3dEnabled());
  });
  host.appendChild(toggleBtn);
  return toggleBtn;
}

export function renderSeaDiorama3D(frame: SeaDioramaFrame): boolean {
  const btn = ensureToggleButton();
  if (btn) btn.style.display = "inline-flex";
  if (!isSea3dEnabled()) {
    singleton?.setVisible(false);
    return false;
  }
  const host = document.getElementById("uw2-stage") || document.body;
  if (!singleton) {
    singleton = new SeaDioramaEngine(host);
    window.addEventListener("resize", () => singleton?.resize());
  }
  singleton.setVisible(true);
  singleton.render(frame);
  return true;
}

export function hideSeaDiorama3D(): void {
  singleton?.setVisible(false);
  if (toggleBtn) toggleBtn.style.display = "none";
}
