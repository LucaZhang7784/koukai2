// renderer/stage_3d/sea_diorama.ts — 航海 3D 微缩海图沙盘 (Three.js + MOONTOWN 实装贴图 & 钢笔水粉材质)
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
  heroDir: number;
  heroStopped: boolean;
  windDir: number;
  windStr: number;
  timeMode: "day" | "dawn" | "dusk" | "night" | "storm" | "overcast";
  timeSec: number;
  npcFleets: SeaDioramaNpc[];
  isLand: (wx: number, wy: number) => boolean;
}

const STORAGE_KEY = "uw2_sea_3d";
const PATCH_HALF = 28;
const TILE_SIZE = 1.0;

function wrapDelta(dx: number, w: number): number {
  let d = dx % w;
  if (d > w / 2) d -= w;
  if (d < -w / 2) d += w;
  return d;
}

function hash2(x: number, y: number): number {
  const n = Math.sin(x * 127.1 + y * 311.7) * 43758.5453123;
  return n - Math.floor(n);
}

function dirToYaw(dir: number): number {
  return -(((dir % 8) + 8) % 8) * (Math.PI / 4);
}

function addInkOutline(mesh: THREE.Mesh, color = 0x3a2c20, scale = 1.04): THREE.Mesh {
  const mat = new THREE.MeshBasicMaterial({ color, side: THREE.BackSide });
  const outline = new THREE.Mesh(mesh.geometry, mat);
  outline.scale.setScalar(scale);
  mesh.add(outline);
  return outline;
}

function loadTiledTexture(url: string, rx: number, ry: number): THREE.Texture {
  const loader = new THREE.TextureLoader();
  const tex = loader.load(url);
  tex.wrapS = THREE.RepeatWrapping;
  tex.wrapT = THREE.RepeatWrapping;
  tex.repeat.set(rx, ry);
  tex.colorSpace = THREE.SRGBColorSpace;
  tex.anisotropy = 4;
  return tex;
}

// Hand-painted MOONTOWN weathered oak wood planks texture + bump
function buildWoodTexture(baseHex: string, seamHex: string): { map: THREE.CanvasTexture; bump: THREE.CanvasTexture } {
  const size = 256;
  const c = document.createElement("canvas"); c.width = size; c.height = size;
  const b = document.createElement("canvas"); b.width = size; b.height = size;
  const ctx = c.getContext("2d")!; const bctx = b.getContext("2d")!;
  ctx.fillStyle = baseHex; ctx.fillRect(0, 0, size, size);
  bctx.fillStyle = "#888"; bctx.fillRect(0, 0, size, size);

  // Horizontal planks with fine sepia dip-pen seams & grain hatching
  const rows = 8;
  const rh = size / rows;
  for (let r = 0; r < rows; r++) {
    const y = r * rh;
    // Subtle Morandi plank tonal shift
    ctx.fillStyle = r % 2 === 0 ? "rgba(255,245,220,0.08)" : "rgba(40,26,14,0.08)";
    ctx.fillRect(0, y, size, rh);
    // Fine grain lines
    ctx.strokeStyle = "rgba(58,40,24,0.18)";
    ctx.lineWidth = 1;
    for (let g = 0; g < 6; g++) {
      const gy = y + 4 + ((r * 17 + g * 29) % (rh - 8));
      ctx.beginPath(); ctx.moveTo(0, gy); ctx.bezierCurveTo(85, gy + 2, 170, gy - 2, size, gy); ctx.stroke();
    }
    // Plank joint seam
    ctx.strokeStyle = seamHex; ctx.lineWidth = 2;
    ctx.beginPath(); ctx.moveTo(0, y); ctx.lineTo(size, y); ctx.stroke();
    bctx.strokeStyle = "#222"; bctx.lineWidth = 3;
    bctx.beginPath(); bctx.moveTo(0, y); bctx.lineTo(size, y); bctx.stroke();
    // Staggered vertical butt joints & tiny iron nails
    const jx = ((r * 97 + 40) % (size - 40)) + 20;
    ctx.beginPath(); ctx.moveTo(jx, y); ctx.lineTo(jx, y + rh); ctx.stroke();
    ctx.fillStyle = "#3b2c20";
    ctx.fillRect(jx - 6, y + 6, 3, 3); ctx.fillRect(jx + 3, y + rh - 9, 3, 3);
  }
  const map = new THREE.CanvasTexture(c);
  map.wrapS = map.wrapT = THREE.RepeatWrapping; map.colorSpace = THREE.SRGBColorSpace;
  const bump = new THREE.CanvasTexture(b);
  bump.wrapS = bump.wrapT = THREE.RepeatWrapping;
  return { map, bump };
}

// Hand-painted MOONTOWN limestone ashlar masonry with subtle windows
function buildStoneTexture(withWindows = true): { map: THREE.CanvasTexture; bump: THREE.CanvasTexture } {
  const size = 256;
  const c = document.createElement("canvas"); c.width = size; c.height = size;
  const b = document.createElement("canvas"); b.width = size; b.height = size;
  const ctx = c.getContext("2d")!; const bctx = b.getContext("2d")!;
  ctx.fillStyle = "#e6dcc5"; ctx.fillRect(0, 0, size, size);
  bctx.fillStyle = "#999"; bctx.fillRect(0, 0, size, size);

  const rows = 10; const rh = size / rows;
  for (let r = 0; r < rows; r++) {
    const y = r * rh;
    const cols = 4; const cw = size / cols;
    const off = (r % 2) * (cw * 0.5);
    for (let col = -1; col <= cols; col++) {
      const x = col * cw + off;
      const shade = ((r * 31 + col * 17) % 9) / 9;
      ctx.fillStyle = shade > 0.5 ? `rgba(176,158,128,${(shade - 0.5) * 0.25})` : `rgba(255,250,236,${(0.5 - shade) * 0.22})`;
      ctx.fillRect(x, y, cw, rh);
      ctx.strokeStyle = "rgba(88,72,54,0.42)"; ctx.lineWidth = 1.4;
      ctx.strokeRect(x, y, cw, rh);
      bctx.strokeStyle = "#333"; bctx.lineWidth = 2.2;
      bctx.strokeRect(x, y, cw, rh);
    }
  }
  if (withWindows) {
    for (const [wx, wy] of [[44, 70], [160, 70], [44, 158], [160, 158]]) {
      ctx.fillStyle = "#f2c87a"; // warm window core (lights up at night!)
      ctx.strokeStyle = "#4a3828"; ctx.lineWidth = 3;
      ctx.beginPath(); ctx.roundRect(wx, wy, 36, 48, [18, 18, 2, 2]); ctx.fill(); ctx.stroke();
      ctx.beginPath(); ctx.moveTo(wx + 18, wy); ctx.lineTo(wx + 18, wy + 48); ctx.stroke();
      ctx.beginPath(); ctx.moveTo(wx, wy + 24); ctx.lineTo(wx + 36, wy + 24); ctx.stroke();
    }
  }
  const map = new THREE.CanvasTexture(c);
  map.wrapS = map.wrapT = THREE.RepeatWrapping; map.colorSpace = THREE.SRGBColorSpace;
  const bump = new THREE.CanvasTexture(b);
  bump.wrapS = bump.wrapT = THREE.RepeatWrapping;
  return { map, bump };
}

// Hand-painted MOONTOWN terracotta barrel roof tiles
function buildRoofTexture(): { map: THREE.CanvasTexture; bump: THREE.CanvasTexture } {
  const size = 256;
  const c = document.createElement("canvas"); c.width = size; c.height = size;
  const b = document.createElement("canvas"); b.width = size; b.height = size;
  const ctx = c.getContext("2d")!; const bctx = b.getContext("2d")!;
  ctx.fillStyle = "#ad6d55"; ctx.fillRect(0, 0, size, size);
  bctx.fillStyle = "#777"; bctx.fillRect(0, 0, size, size);
  const rows = 10; const cols = 10;
  const rh = size / rows; const cw = size / cols;
  for (let r = 0; r < rows; r++) {
    for (let col = 0; col < cols; col++) {
      const x = col * cw; const y = r * rh;
      const v = ((r * 19 + col * 37) % 11) / 11;
      ctx.fillStyle = v > 0.6 ? "#bc7c62" : v < 0.3 ? "#955943" : "#ad6d55";
      ctx.beginPath(); ctx.roundRect(x + 1, y + 1, cw - 2, rh - 1, [2, 2, 8, 8]); ctx.fill();
      ctx.strokeStyle = "#4d3023"; ctx.lineWidth = 1.4; ctx.stroke();
      bctx.fillStyle = "#bbb";
      bctx.beginPath(); bctx.roundRect(x + 2, y + 1, cw - 4, rh - 3, [2, 2, 8, 8]); bctx.fill();
    }
  }
  const map = new THREE.CanvasTexture(c);
  map.wrapS = map.wrapT = THREE.RepeatWrapping; map.colorSpace = THREE.SRGBColorSpace;
  const bump = new THREE.CanvasTexture(b);
  bump.wrapS = bump.wrapT = THREE.RepeatWrapping;
  return { map, bump };
}

// Hand-painted woven sailcloth linen texture (+ optional Order-of-Christ terracotta cross)
function buildSailTexture(baseHex: string, withCross: boolean): THREE.CanvasTexture {
  const c = document.createElement("canvas"); c.width = 256; c.height = 256;
  const ctx = c.getContext("2d")!;
  ctx.fillStyle = baseHex; ctx.fillRect(0, 0, 256, 256);
  // Subtle vertical sail panel seams & stitching
  ctx.strokeStyle = "rgba(88,68,48,0.28)"; ctx.lineWidth = 2;
  for (let x = 32; x < 256; x += 32) {
    ctx.beginPath(); ctx.moveTo(x, 0); ctx.lineTo(x, 256); ctx.stroke();
  }
  ctx.strokeStyle = "rgba(70,58,48,0.52)"; ctx.lineWidth = 5;
  ctx.strokeRect(2, 2, 252, 252);
  if (withCross) {
    ctx.fillStyle = "#a46a5a"; ctx.strokeStyle = "#463a30"; ctx.lineWidth = 4;
    ctx.beginPath();
    ctx.moveTo(108, 44); ctx.lineTo(148, 44); ctx.lineTo(140, 108);
    ctx.lineTo(204, 100); ctx.lineTo(204, 148); ctx.lineTo(140, 140);
    ctx.lineTo(148, 208); ctx.lineTo(108, 208); ctx.lineTo(116, 140);
    ctx.lineTo(52, 148); ctx.lineTo(52, 100); ctx.lineTo(116, 108);
    ctx.closePath(); ctx.fill(); ctx.stroke();
  }
  const tex = new THREE.CanvasTexture(c);
  tex.colorSpace = THREE.SRGBColorSpace;
  return tex;
}

interface SharedMaterials {
  seaMap: THREE.Texture;
  landMap: THREE.Texture;
  coastMap: THREE.Texture;
  heroWood: { map: THREE.CanvasTexture; bump: THREE.CanvasTexture };
  npcWood: { map: THREE.CanvasTexture; bump: THREE.CanvasTexture };
  heroMainSail: THREE.CanvasTexture;
  creamSail: THREE.CanvasTexture;
  npcSail: THREE.CanvasTexture;
  stoneWall: { map: THREE.CanvasTexture; bump: THREE.CanvasTexture };
  stonePlain: { map: THREE.CanvasTexture; bump: THREE.CanvasTexture };
  roofTile: { map: THREE.CanvasTexture; bump: THREE.CanvasTexture };
}

let sharedMats: SharedMaterials | null = null;
function getSharedMaterials(): SharedMaterials {
  if (sharedMats) return sharedMats;
  sharedMats = {
    seaMap: loadTiledTexture("/assets/art/battle/sea_tex.png", 9, 9),
    landMap: loadTiledTexture("/assets/art/battle/land_tex.png", 10, 10),
    coastMap: loadTiledTexture("/assets/art/battle/coast_tex.png", 10, 10),
    heroWood: buildWoodTexture("#8b6342", "#3a2718"),
    npcWood: buildWoodTexture("#6b594b", "#32261e"),
    heroMainSail: buildSailTexture("#f0e7d1", true),
    creamSail: buildSailTexture("#ebe2cc", false),
    npcSail: buildSailTexture("#d4cbb8", false),
    stoneWall: buildStoneTexture(true),
    stonePlain: buildStoneTexture(false),
    roofTile: buildRoofTexture(),
  };
  return sharedMats;
}

interface ShipRig {
  root: THREE.Group;
  hull: THREE.Group;
  pennant: THREE.Mesh;
  lantern: THREE.PointLight | null;
  wake: THREE.Mesh;
  yaw: number;
  bank: number;
}

function buildCaravel3D(isHero: boolean, isEnemy = false): ShipRig {
  const mats = getSharedMaterials();
  const root = new THREE.Group();
  const hull = new THREE.Group();
  root.add(hull);

  const wood = isHero ? mats.heroWood : mats.npcWood;
  const hullMat = new THREE.MeshStandardMaterial({
    map: wood.map, bumpMap: wood.bump, bumpScale: 0.04,
    roughness: 0.9, metalness: 0.0, color: isEnemy ? 0xc2a89f : 0xffffff,
  });
  const deckMat = new THREE.MeshStandardMaterial({
    map: wood.map, roughness: 0.92, metalness: 0.0, color: 0xcab08d,
  });
  const mastMat = new THREE.MeshStandardMaterial({ color: 0x563c27, roughness: 0.95 });

  // Sculpted tapered hull body (bow points -Z)
  const hullGeo = new THREE.BoxGeometry(0.96, 0.5, 2.15, 1, 1, 4);
  const pos = hullGeo.attributes.position;
  for (let i = 0; i < pos.count; i++) {
    const x = pos.getX(i); const y = pos.getY(i); const z = pos.getZ(i);
    if (z < -0.75) pos.setX(i, x * 0.22);
    else if (z < -0.25) pos.setX(i, x * 0.78);
    if (z > 0.75 && y < 0) pos.setX(i, x * 0.74);
    if (y < 0) pos.setX(i, pos.getX(i) * 0.62);
  }
  hullGeo.computeVertexNormals();
  const hullMesh = new THREE.Mesh(hullGeo, hullMat);
  hullMesh.position.y = 0.22;
  hullMesh.castShadow = true; hullMesh.receiveShadow = true;
  addInkOutline(hullMesh, 0x38281c, 1.045);
  hull.add(hullMesh);

  // Raised quarterdeck + forecastle
  const poop = new THREE.Mesh(new THREE.BoxGeometry(0.84, 0.36, 0.72), deckMat);
  poop.position.set(0, 0.56, 0.66);
  poop.castShadow = true;
  addInkOutline(poop, 0x38281c, 1.045);
  hull.add(poop);

  // Bowsprit (-Z)
  const bowsprit = new THREE.Mesh(new THREE.CylinderGeometry(0.025, 0.05, 1.05, 6), mastMat);
  bowsprit.rotation.x = Math.PI * 0.38;
  bowsprit.position.set(0, 0.64, -1.32);
  hull.add(bowsprit);

  // 3 masts with textured linen sails + fine sepia stays
  const masts: [number, number, number][] = [
    [-0.62, 1.56, 0.6],
    [0.04, 2.15, 0.92],
    [0.68, 1.32, 0.5],
  ];
  for (let idx = 0; idx < masts.length; idx++) {
    const [mz, mh, sw] = masts[idx];
    const mast = new THREE.Mesh(new THREE.CylinderGeometry(0.028, 0.048, mh, 6), mastMat);
    mast.position.set(0, 0.38 + mh / 2, mz);
    mast.castShadow = true;
    hull.add(mast);

    const sh = mh * 0.58;
    const sGeo = new THREE.PlaneGeometry(sw, sh, 5, 5);
    const sp = sGeo.attributes.position;
    for (let i = 0; i < sp.count; i++) {
      const sx = sp.getX(i) / (sw * 0.5);
      const sy = sp.getY(i) / (sh * 0.5);
      sp.setZ(i, -(1 - sx * sx * 0.4) * (1 - sy * sy * 0.65) * 0.25);
    }
    sGeo.computeVertexNormals();
    const sTex = idx === 1 && isHero ? mats.heroMainSail : isHero ? mats.creamSail : mats.npcSail;
    const sail = new THREE.Mesh(
      sGeo,
      new THREE.MeshStandardMaterial({ map: sTex, roughness: 0.96, metalness: 0.0, side: THREE.DoubleSide }),
    );
    sail.position.set(0, 0.52 + mh * 0.54, mz - 0.07);
    sail.castShadow = true;
    hull.add(sail);
  }

  // Pennant flag
  const penGeo = new THREE.PlaneGeometry(0.58, 0.14, 3, 1);
  penGeo.translate(0.29, 0, 0);
  const pennant = new THREE.Mesh(
    penGeo,
    new THREE.MeshBasicMaterial({ color: isHero ? 0xa46a5a : isEnemy ? 0x7c443c : 0x607382, side: THREE.DoubleSide }),
  );
  pennant.position.set(0, 2.52, 0.04);
  hull.add(pennant);

  // Warm stern lantern
  const lanternGlow = new THREE.Mesh(new THREE.SphereGeometry(0.08, 6, 6), new THREE.MeshBasicMaterial({ color: 0xffd07a }));
  lanternGlow.position.set(0, 0.82, 1.04);
  hull.add(lanternGlow);
  let lantern: THREE.PointLight | null = null;
  if (isHero) {
    lantern = new THREE.PointLight(0xffbe66, 0.0, 10.0, 1.5);
    lantern.position.set(0, 1.2, 1.15);
    hull.add(lantern);
  }

  // Soft V-shaped wake
  const wakeGeo = new THREE.PlaneGeometry(1.5, 2.4);
  wakeGeo.rotateX(-Math.PI / 2);
  const wCanvas = document.createElement("canvas"); wCanvas.width = 64; wCanvas.height = 64;
  const wctx = wCanvas.getContext("2d")!;
  const grad = wctx.createLinearGradient(0, 0, 0, 64);
  grad.addColorStop(0, "rgba(235,227,208,0.48)");
  grad.addColorStop(1, "rgba(235,227,208,0.0)");
  wctx.strokeStyle = grad; wctx.lineWidth = 4;
  wctx.beginPath(); wctx.moveTo(32, 2); wctx.lineTo(5, 62); wctx.stroke();
  wctx.beginPath(); wctx.moveTo(32, 2); wctx.lineTo(59, 62); wctx.stroke();
  const wake = new THREE.Mesh(
    wakeGeo,
    new THREE.MeshBasicMaterial({ map: new THREE.CanvasTexture(wCanvas), transparent: true, depthWrite: false, opacity: 0.78 }),
  );
  wake.position.set(0, 0.05, 1.95);
  root.add(wake);

  root.scale.setScalar(isHero ? 1.22 : 0.96);
  return { root, hull, pennant, lantern, wake, yaw: 0, bank: 0 };
}

function buildPortBeacon3D(isMajor: boolean): THREE.Group {
  const mats = getSharedMaterials();
  const g = new THREE.Group();
  const wallMat = new THREE.MeshStandardMaterial({
    map: mats.stoneWall.map, bumpMap: mats.stoneWall.bump, bumpScale: 0.04, roughness: 0.92,
  });
  const towerMat = new THREE.MeshStandardMaterial({
    map: mats.stonePlain.map, bumpMap: mats.stonePlain.bump, bumpScale: 0.05, roughness: 0.92,
  });
  const roofMat = new THREE.MeshStandardMaterial({
    map: mats.roofTile.map, bumpMap: mats.roofTile.bump, bumpScale: 0.06, roughness: 0.88,
  });

  const th = isMajor ? 2.3 : 1.55;
  const tower = new THREE.Mesh(new THREE.CylinderGeometry(0.32, 0.46, th, 8), towerMat);
  tower.position.y = th / 2; tower.castShadow = true;
  addInkOutline(tower, 0x3b2d22, 1.05);
  g.add(tower);

  const roof = new THREE.Mesh(new THREE.ConeGeometry(0.48, 0.68, 8), roofMat);
  roof.position.y = th + 0.34; roof.castShadow = true;
  addInkOutline(roof, 0x3b2d22, 1.05);
  g.add(roof);

  const lamp = new THREE.Mesh(new THREE.SphereGeometry(0.14, 6, 6), new THREE.MeshBasicMaterial({ color: 0xffd07a }));
  lamp.position.y = th - 0.08;
  g.add(lamp);

  const houses: [number, number, number][] = isMajor
    ? [[-0.9, 0.34, 0.45], [0.88, 0.36, 0.38], [-0.46, 0.3, -0.82], [0.74, 0.28, -0.7]]
    : [[-0.75, 0.3, 0.38], [0.72, 0.3, -0.46]];
  for (const [hx, hy, hz] of houses) {
    const body = new THREE.Mesh(new THREE.BoxGeometry(0.6, hy * 2, 0.52), wallMat);
    body.position.set(hx, hy, hz); body.castShadow = true;
    addInkOutline(body, 0x3b2d22, 1.05);
    g.add(body);
    const hr = new THREE.Mesh(new THREE.ConeGeometry(0.46, 0.38, 4), roofMat);
    hr.rotation.y = Math.PI / 4;
    hr.position.set(hx, hy * 2 + 0.18, hz); hr.castShadow = true;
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
  camPitch = 0.72;
  camYawOffset = 0.0;
  dragging = false;
  lastPtrX = 0;
  lastPtrY = 0;

  constructor(host: HTMLElement) {
    const mats = getSharedMaterials();
    this.canvas = document.createElement("canvas");
    this.canvas.className = "uw2-sea-3d-canvas";
    this.canvas.style.cssText = "position:fixed;inset:0;width:100vw;height:100vh;z-index:1;display:block;";
    host.appendChild(this.canvas);

    this.renderer = new THREE.WebGLRenderer({ canvas: this.canvas, antialias: true, powerPreference: "high-performance" });
    this.renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, 2));
    this.renderer.shadowMap.enabled = true;
    this.renderer.shadowMap.type = THREE.PCFSoftShadowMap;
    this.renderer.toneMapping = THREE.ACESFilmicToneMapping;
    this.renderer.toneMappingExposure = 1.05;

    this.scene = new THREE.Scene();
    this.scene.background = new THREE.Color(0x627c88);
    this.scene.fog = new THREE.FogExp2(0x627c88, 0.012);

    this.camera = new THREE.PerspectiveCamera(34, window.innerWidth / Math.max(1, window.innerHeight), 0.5, 220);

    this.hemiLight = new THREE.HemisphereLight(0xf6eedb, 0x3b4d5a, 0.96);
    this.scene.add(this.hemiLight);

    this.sunLight = new THREE.DirectionalLight(0xfff0d2, 1.48);
    this.sunLight.position.set(22, 24, 14);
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

    // Textured animated ocean using our real seamless crest-free MOONTOWN sea_tex.png!
    this.seaGeo = new THREE.PlaneGeometry(PATCH_HALF * 3.0, PATCH_HALF * 3.0, 64, 64);
    this.seaGeo.rotateX(-Math.PI / 2);
    this.seaBasePos = Float32Array.from(this.seaGeo.attributes.position.array as Float32Array);
    this.seaMat = new THREE.MeshStandardMaterial({
      map: mats.seaMap,
      roughness: 0.72,
      metalness: 0.08,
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

    this.canvas.addEventListener("contextmenu", e => e.preventDefault());
    this.canvas.addEventListener("pointerdown", e => {
      if (e.button === 2 || e.shiftKey) {
        this.dragging = true; this.lastPtrX = e.clientX; this.lastPtrY = e.clientY;
        this.canvas.setPointerCapture?.(e.pointerId);
      }
    });
    this.canvas.addEventListener("pointermove", e => {
      if (!this.dragging) return;
      const dx = e.clientX - this.lastPtrX; const dy = e.clientY - this.lastPtrY;
      this.lastPtrX = e.clientX; this.lastPtrY = e.clientY;
      this.camYawOffset -= dx * 0.006;
      this.camPitch = Math.max(0.36, Math.min(1.18, this.camPitch + dy * 0.005));
    });
    this.canvas.addEventListener("pointerup", () => { this.dragging = false; });
    this.canvas.addEventListener("wheel", e => {
      this.camDist = Math.max(14, Math.min(44, this.camDist + e.deltaY * 0.015));
    }, { passive: true });

    this.resize();
  }

  resize() {
    const w = window.innerWidth; const h = Math.max(1, window.innerHeight);
    this.renderer.setSize(w, h, false);
    this.camera.aspect = w / h;
    this.camera.updateProjectionMatrix();
  }

  applyAtmosphere(mode: SeaDioramaFrame["timeMode"]) {
    let sky = 0x627c88; let seaTint = 0xdbe8ee; let hemiSky = 0xf5ecd9; let sunCol = 0xfff0d2; let sunInt = 1.48;
    let sunPos: [number, number, number] = [22, 24, 14]; let fogDens = 0.012; let lanternInt = 0.0;
    if (mode === "dawn") {
      sky = 0xa79589; seaTint = 0xccb8b0; hemiSky = 0xf5d6bd; sunCol = 0xffc899; sunInt = 1.15; sunPos = [28, 14, 10]; fogDens = 0.014; lanternInt = 1.5;
    } else if (mode === "dusk") {
      sky = 0x8d7570; seaTint = 0xbda7a2; hemiSky = 0xebbda0; sunCol = 0xffab78; sunInt = 1.1; sunPos = [-28, 12, 12]; fogDens = 0.014; lanternInt = 2.4;
    } else if (mode === "night") {
      sky = 0x263544; seaTint = 0x5c7288; hemiSky = 0x7f99b3; sunCol = 0xa8c2dd; sunInt = 0.65; sunPos = [-14, 24, -12]; fogDens = 0.015; lanternInt = 4.6;
    } else if (mode === "storm" || mode === "overcast") {
      sky = 0x52616a; seaTint = 0x8f9fa6; hemiSky = 0xc9d0d4; sunCol = 0xdce0e2; sunInt = 0.85; fogDens = 0.018; lanternInt = 2.0;
    }
    (this.scene.background as THREE.Color).setHex(sky);
    (this.scene.fog as THREE.FogExp2).color.setHex(sky);
    (this.scene.fog as THREE.FogExp2).density = fogDens;
    this.seaMat.color.setHex(seaTint);
    this.hemiLight.color.setHex(hemiSky);
    this.sunLight.color.setHex(sunCol);
    this.sunLight.intensity = sunInt;
    this.sunLight.position.set(sunPos[0], sunPos[1], sunPos[2]);
    if (this.heroRig.lantern) this.heroRig.lantern.intensity = lanternInt;
  }

  // Smooth continuous UV-mapped low-poly terrain mesh textured with real MOONTOWN land_tex.png!
  rebuildTerrainPatch(frame: SeaDioramaFrame, ax: number, ay: number) {
    while (this.terrainGroup.children.length) {
      const ch = this.terrainGroup.children.pop() as THREE.Mesh;
      ch.geometry?.dispose?.();
    }
    while (this.portsGroup.children.length) this.portsGroup.children.pop();

    const mats = getSharedMaterials();
    const span = PATCH_HALF * 2;
    const segs = span;
    const geo = new THREE.PlaneGeometry(span * TILE_SIZE, span * TILE_SIZE, segs, segs);
    geo.rotateX(-Math.PI / 2);

    const pos = geo.attributes.position as THREE.BufferAttribute;
    const colors = new Float32Array(pos.count * 3);
    const tmpCol = new THREE.Color();

    // Sample land mask on grid + 2-pass smooth box blur for organic coastline slopes!
    const raw = new Float32Array(pos.count);
    for (let i = 0; i < pos.count; i++) {
      const dx = Math.round(pos.getX(i) / TILE_SIZE);
      const dz = Math.round(pos.getZ(i) / TILE_SIZE);
      const wy = ay + dz;
      const wx = ((ax + dx) % SEA_WORLD_W + SEA_WORLD_W) % SEA_WORLD_W;
      raw[i] = wy >= 0 && wy < SEA_WORLD_H && frame.isLand(wx, wy) ? 1.0 : 0.0;
    }
    const stride = segs + 1;
    let hField = raw;
    for (let pass = 0; pass < 2; pass++) {
      const next = new Float32Array(pos.count);
      for (let r = 0; r <= segs; r++) {
        for (let c = 0; c <= segs; c++) {
          let sum = 0, cnt = 0;
          for (let dr = -1; dr <= 1; dr++) for (let dc = -1; dc <= 1; dc++) {
            const rr = r + dr, cc = c + dc;
            if (rr >= 0 && rr <= segs && cc >= 0 && cc <= segs) { sum += hField[rr * stride + cc]; cnt++; }
          }
          next[r * stride + c] = sum / cnt;
        }
      }
      hField = next;
    }

    for (let i = 0; i < pos.count; i++) {
      const x = pos.getX(i); const z = pos.getZ(i);
      const m = hField[i];
      const n = hash2(ax + Math.round(x), ay + Math.round(z));
      let y = -0.75;
      if (m > 0.06) {
        y = -0.42 + m * 1.45 + Math.pow(m, 2.0) * (0.45 + n * 0.72);
      }
      pos.setY(i, y);

      // Tint real land_tex.png smoothly: warm sand beach -> Morandi olive -> ochre hills
      if (m < 0.28) tmpCol.setHex(0xdfd0ad);
      else if (m < 0.58) tmpCol.setHex(0xc8cfb3);
      else if (y > 1.35) tmpCol.setHex(0xbca98e);
      else tmpCol.setHex(0xb5be9f);
      colors[i * 3] = tmpCol.r;
      colors[i * 3 + 1] = tmpCol.g;
      colors[i * 3 + 2] = tmpCol.b;
    }
    geo.setAttribute("color", new THREE.BufferAttribute(colors, 3));
    geo.computeVertexNormals();

    const terrainMat = new THREE.MeshStandardMaterial({
      map: mats.landMap,
      vertexColors: true,
      roughness: 0.94,
      metalness: 0.0,
      flatShading: true,
    });
    const terrainMesh = new THREE.Mesh(geo, terrainMat);
    terrainMesh.castShadow = true;
    terrainMesh.receiveShadow = true;
    this.terrainGroup.add(terrainMesh);

    // Discovered port beacon clusters placed cleanly on terrain height
    const model = frame.model;
    for (let id = 0; id < WorldConst.TOTAL_PORTS; id++) {
      const p = model.port(id);
      if (!(p.region & PortRegion.DISCOVERED)) continue;
      const dx = wrapDelta(p.x - ax, SEA_WORLD_W);
      const dy = p.y - ay;
      if (Math.abs(dx) > PATCH_HALF - 2 || Math.abs(dy) > PATCH_HALF - 2) continue;
      const eco = model.portEconomy(id);
      const major = Math.max(eco.commerce, eco.industry) >= 500;
      const beacon = buildPortBeacon3D(major);
      beacon.position.set(dx * TILE_SIZE, 0.52, dy * TILE_SIZE);
      this.portsGroup.add(beacon);
    }
  }

  render(frame: SeaDioramaFrame) {
    this.applyAtmosphere(frame.timeMode);
    const mats = getSharedMaterials();

    const ax = Math.floor(frame.heroWX);
    const ay = Math.floor(frame.heroWY);
    const pKey = `${Math.floor(ax / 4)},${Math.floor(ay / 4)}`;
    if (pKey !== this.lastPatchKey) {
      this.lastPatchKey = pKey; this.lastAnchorX = ax; this.lastAnchorY = ay;
      this.rebuildTerrainPatch(frame, ax, ay);
    }

    // Gentle scrolling UV drift + vertex wave swells on real sea_tex.png
    const t = frame.timeSec;
    mats.seaMap.offset.x = (t * 0.012) % 1;
    mats.seaMap.offset.y = (t * 0.008) % 1;
    const pos = this.seaGeo.attributes.position as THREE.BufferAttribute;
    for (let i = 0; i < pos.count; i++) {
      const bx = this.seaBasePos[i * 3]; const bz = this.seaBasePos[i * 3 + 2];
      pos.setY(i, Math.sin(bx * 0.3 + t * 1.15) * 0.16 + Math.cos(bz * 0.35 - t * 0.92) * 0.13 + Math.sin((bx + bz) * 0.19 + t * 0.65) * 0.1);
    }
    pos.needsUpdate = true;
    this.seaGeo.computeVertexNormals();

    // Hero ship
    const hdx = wrapDelta(frame.heroWX - this.lastAnchorX, SEA_WORLD_W);
    const hdz = frame.heroWY - this.lastAnchorY;
    this.heroRig.root.position.set(hdx * TILE_SIZE, 0.04, hdz * TILE_SIZE);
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

    // NPC ships (strictly skip any parked on land tiles!)
    const aliveIds = new Set<number>();
    for (const nf of frame.npcFleets) {
      if (frame.isLand(Math.floor(nf.wx), Math.floor(nf.wy))) continue;
      aliveIds.add(nf.id);
      let rig = this.npcRigs.get(nf.id);
      if (!rig) {
        rig = buildCaravel3D(false, nf.isEnemy);
        this.npcRigs.set(nf.id, rig);
        this.npcsGroup.add(rig.root);
      }
      const dx = wrapDelta(nf.wx - this.lastAnchorX, SEA_WORLD_W);
      const dz = nf.wy - this.lastAnchorY;
      rig.root.position.set(dx * TILE_SIZE, 0.04, dz * TILE_SIZE);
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

    const tx = hdx * TILE_SIZE; const tz = hdz * TILE_SIZE;
    this.camera.position.set(
      tx + Math.sin(this.camYawOffset) * Math.cos(this.camPitch) * this.camDist,
      Math.sin(this.camPitch) * this.camDist,
      tz + Math.cos(this.camYawOffset) * Math.cos(this.camPitch) * this.camDist,
    );
    this.camera.lookAt(tx, 0.4, tz);
    this.renderer.render(this.scene, this.camera);
  }

  setVisible(v: boolean) { this.canvas.style.display = v ? "block" : "none"; }
  dispose() { this.renderer.dispose(); this.canvas.remove(); }
}

let singleton: SeaDioramaEngine | null = null;
let toggleBtn: HTMLButtonElement | null = null;

export function isSea3dEnabled(): boolean {
  try { const v = localStorage.getItem(STORAGE_KEY); return v === null ? true : v === "1"; } catch { return true; }
}

export function setSea3dEnabled(on: boolean): void {
  try { localStorage.setItem(STORAGE_KEY, on ? "1" : "0"); } catch {}
  if (toggleBtn) { toggleBtn.textContent = on ? "3D" : "2.5D"; toggleBtn.classList.toggle("is-3d-on", on); }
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
  toggleBtn.addEventListener("click", e => { e.stopPropagation(); setSea3dEnabled(!isSea3dEnabled()); });
  host.appendChild(toggleBtn);
  return toggleBtn;
}

export function renderSeaDiorama3D(frame: SeaDioramaFrame): boolean {
  const btn = ensureToggleButton();
  if (btn) btn.style.display = "inline-flex";
  if (!isSea3dEnabled()) { singleton?.setVisible(false); return false; }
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
