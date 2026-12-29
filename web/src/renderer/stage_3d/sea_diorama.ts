// renderer/stage_3d/sea_diorama.ts — 航海 3D 微缩海图沙盘 (严格对齐 MOONTOWN 配色、贴图与钢笔排线)
import * as THREE from "three";
import { SEA_WORLD_W, SEA_WORLD_H } from "../../data/sea_map.ts";
import { PortRegion } from "../../model/flags.ts";
import type { WorldModel } from "../../model/schema_views.ts";
import { WorldConst } from "../../model/world_helpers.ts";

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

// 3-step matte Morandi gouache toon ramp (keeps shadows warm & luminous — NEVER black!)
function buildToonRamp(): THREE.DataTexture {
  const data = new Uint8Array([
    182, 182, 182, 255,
    224, 224, 224, 255,
    255, 255, 255, 255,
  ]);
  const tex = new THREE.DataTexture(data, 3, 1, THREE.RGBAFormat);
  tex.minFilter = THREE.NearestFilter;
  tex.magFilter = THREE.NearestFilter;
  tex.needsUpdate = true;
  return tex;
}

// Fine sepia dip-pen edge lines + backface outline (exact MOONTOWN ink #463a30)
function addDipPenLines(mesh: THREE.Mesh, color = 0x463a30, outlineScale = 1.04): void {
  const outline = new THREE.Mesh(mesh.geometry, new THREE.MeshBasicMaterial({ color, side: THREE.BackSide }));
  outline.scale.setScalar(outlineScale);
  mesh.add(outline);
  const edges = new THREE.EdgesGeometry(mesh.geometry, 28);
  const line = new THREE.LineSegments(edges, new THREE.LineBasicMaterial({ color, transparent: true, opacity: 0.68 }));
  mesh.add(line);
}

function loadTiledTexture(url: string, rx: number, ry: number): THREE.Texture {
  const tex = new THREE.TextureLoader().load(url);
  tex.wrapS = THREE.RepeatWrapping;
  tex.wrapT = THREE.RepeatWrapping;
  tex.repeat.set(rx, ry);
  tex.colorSpace = THREE.SRGBColorSpace;
  tex.anisotropy = 4;
  return tex;
}

// Subtle painted sail texture using MOONTOWN cream #efe6cf + muted terracotta cross #a46a5a + sepia ink border
function buildCrossSailTexture(baseHex: string, withCross: boolean): THREE.CanvasTexture {
  const c = document.createElement("canvas"); c.width = 256; c.height = 256;
  const ctx = c.getContext("2d")!;
  ctx.fillStyle = baseHex; ctx.fillRect(0, 0, 256, 256);
  // Subtle gouache facet patches
  for (let i = 0; i < 18; i++) {
    ctx.fillStyle = i % 2 === 0 ? "rgba(255,252,242,0.22)" : "rgba(182,166,138,0.12)";
    ctx.beginPath();
    const x = (i * 53) % 256, y = (i * 89) % 256;
    ctx.moveTo(x, y); ctx.lineTo(x + 48, y + 12); ctx.lineTo(x + 22, y + 54); ctx.closePath(); ctx.fill();
  }
  ctx.strokeStyle = "rgba(70,58,48,0.24)"; ctx.lineWidth = 2;
  for (let x = 42; x < 256; x += 42) { ctx.beginPath(); ctx.moveTo(x, 0); ctx.lineTo(x, 256); ctx.stroke(); }
  ctx.strokeStyle = "#463a30"; ctx.lineWidth = 5; ctx.strokeRect(2, 2, 252, 252);
  if (withCross) {
    ctx.fillStyle = "#a46a5a"; ctx.strokeStyle = "#463a30"; ctx.lineWidth = 4;
    ctx.beginPath();
    ctx.moveTo(108, 42); ctx.lineTo(148, 42); ctx.lineTo(140, 108);
    ctx.lineTo(206, 100); ctx.lineTo(206, 148); ctx.lineTo(140, 140);
    ctx.lineTo(148, 210); ctx.lineTo(108, 210); ctx.lineTo(116, 140);
    ctx.lineTo(50, 148); ctx.lineTo(50, 100); ctx.lineTo(116, 108);
    ctx.closePath(); ctx.fill(); ctx.stroke();
  }
  const tex = new THREE.CanvasTexture(c);
  tex.colorSpace = THREE.SRGBColorSpace;
  return tex;
}

interface SharedAssets {
  toonRamp: THREE.DataTexture;
  seaMap: THREE.Texture;
  landMap: THREE.Texture;
  paperMosaic: THREE.Texture;
  heroMainSail: THREE.CanvasTexture;
  creamSail: THREE.CanvasTexture;
  npcSail: THREE.CanvasTexture;
  portTexCache: Map<number, THREE.Texture>;
}

let sharedAssets: SharedAssets | null = null;
function getAssets(): SharedAssets {
  if (sharedAssets) return sharedAssets;
  sharedAssets = {
    toonRamp: buildToonRamp(),
    seaMap: loadTiledTexture("/assets/art/battle/sea_tex.png", 9, 9),
    landMap: loadTiledTexture("/assets/art/battle/land_tex.png", 9, 9),
    paperMosaic: loadTiledTexture("/assets/art/ui/mt_mosaic_light.png", 2, 2),
    heroMainSail: buildCrossSailTexture("#f2ead6", true),
    creamSail: buildCrossSailTexture("#ece3cc", false),
    npcSail: buildCrossSailTexture("#dfd7c4", false),
    portTexCache: new Map(),
  };
  return sharedAssets;
}

function getPortLandmarkTex(id: number): THREE.Texture {
  const assets = getAssets();
  let t = assets.portTexCache.get(id);
  if (!t) {
    t = new THREE.TextureLoader().load(`/assets/art/port_landmarks/port_${String(id).padStart(3, "0")}.png`);
    t.colorSpace = THREE.SRGBColorSpace;
    t.anisotropy = 4;
    assets.portTexCache.set(id, t);
  }
  return t;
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
  const a = getAssets();
  const root = new THREE.Group();
  const hull = new THREE.Group();
  root.add(hull);

  // Use real MOONTOWN faceted paper mosaic texture tinted in approved warm Morandi oak!
  const hullMat = new THREE.MeshToonMaterial({
    color: isHero ? 0xb59168 : isEnemy ? 0x8e6b5e : 0x99836a,
    map: a.paperMosaic,
    gradientMap: a.toonRamp,
  });
  const deckMat = new THREE.MeshToonMaterial({
    color: isHero ? 0xd2b894 : 0xbca78a,
    map: a.paperMosaic,
    gradientMap: a.toonRamp,
  });
  const mastMat = new THREE.MeshToonMaterial({ color: 0x6e533b, gradientMap: a.toonRamp });

  // Tapered hull body (bow points -Z)
  const hullGeo = new THREE.BoxGeometry(0.96, 0.48, 2.15, 1, 1, 4);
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
  addDipPenLines(hullMesh, 0x463a30, 1.04);
  hull.add(hullMesh);

  // Raised quarterdeck
  const poop = new THREE.Mesh(new THREE.BoxGeometry(0.84, 0.34, 0.7), deckMat);
  poop.position.set(0, 0.56, 0.66);
  poop.castShadow = true;
  addDipPenLines(poop, 0x463a30, 1.04);
  hull.add(poop);

  // Bowsprit (-Z)
  const bowsprit = new THREE.Mesh(new THREE.CylinderGeometry(0.026, 0.048, 1.02, 6), mastMat);
  bowsprit.rotation.x = Math.PI * 0.38;
  bowsprit.position.set(0, 0.62, -1.3);
  hull.add(bowsprit);

  // 3 masts with MOONTOWN billowing cream linen sails
  const masts: [number, number, number][] = [
    [-0.6, 1.54, 0.6],
    [0.04, 2.12, 0.92],
    [0.66, 1.3, 0.5],
  ];
  for (let idx = 0; idx < masts.length; idx++) {
    const [mz, mh, sw] = masts[idx];
    const mast = new THREE.Mesh(new THREE.CylinderGeometry(0.028, 0.046, mh, 6), mastMat);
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
    const sTex = idx === 1 && isHero ? a.heroMainSail : isHero ? a.creamSail : a.npcSail;
    const sail = new THREE.Mesh(
      sGeo,
      new THREE.MeshToonMaterial({ map: sTex, gradientMap: a.toonRamp, side: THREE.DoubleSide }),
    );
    sail.position.set(0, 0.52 + mh * 0.54, mz - 0.07);
    sail.castShadow = true;
    hull.add(sail);
  }

  // Terracotta pennant flag
  const penGeo = new THREE.PlaneGeometry(0.58, 0.14, 3, 1);
  penGeo.translate(0.29, 0, 0);
  const pennant = new THREE.Mesh(
    penGeo,
    new THREE.MeshBasicMaterial({ color: isHero ? 0xa46a5a : isEnemy ? 0x7c443c : 0x607382, side: THREE.DoubleSide }),
  );
  pennant.position.set(0, 2.48, 0.04);
  hull.add(pennant);

  // Subtle warm stern lantern
  const lanternGlow = new THREE.Mesh(new THREE.SphereGeometry(0.08, 6, 6), new THREE.MeshBasicMaterial({ color: 0xf4c878 }));
  lanternGlow.position.set(0, 0.8, 1.04);
  hull.add(lanternGlow);
  let lantern: THREE.PointLight | null = null;
  if (isHero) {
    lantern = new THREE.PointLight(0xffcb7a, 0.0, 10.0, 1.4);
    lantern.position.set(0, 1.2, 1.15);
    hull.add(lantern);
  }

  // Soft parchment V-shaped wake
  const wakeGeo = new THREE.PlaneGeometry(1.5, 2.4);
  wakeGeo.rotateX(-Math.PI / 2);
  const wCanvas = document.createElement("canvas"); wCanvas.width = 64; wCanvas.height = 64;
  const wctx = wCanvas.getContext("2d")!;
  const grad = wctx.createLinearGradient(0, 0, 0, 64);
  grad.addColorStop(0, "rgba(245,238,219,0.52)");
  grad.addColorStop(1, "rgba(245,238,219,0.0)");
  wctx.strokeStyle = grad; wctx.lineWidth = 4;
  wctx.beginPath(); wctx.moveTo(32, 2); wctx.lineTo(5, 62); wctx.stroke();
  wctx.beginPath(); wctx.moveTo(32, 2); wctx.lineTo(59, 62); wctx.stroke();
  const wake = new THREE.Mesh(
    wakeGeo,
    new THREE.MeshBasicMaterial({ map: new THREE.CanvasTexture(wCanvas), transparent: true, depthWrite: false, opacity: 0.78 }),
  );
  wake.position.set(0, 0.05, 1.95);
  root.add(wake);

  root.scale.setScalar(isHero ? 1.2 : 0.96);
  return { root, hull, pennant, lantern, wake, yaw: 0, bank: 0 };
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
  seaMat: THREE.MeshToonMaterial;
  terrainGroup: THREE.Group;
  portsGroup: THREE.Group;
  npcsGroup: THREE.Group;
  heroRig: ShipRig;
  npcRigs = new Map<number, ShipRig>();
  lastPatchKey = "";
  lastAnchorX = 0;
  lastAnchorY = 0;
  heightSampler: ((dx: number, dz: number) => number) | null = null;
  camDist = 26;
  camPitch = 0.72;
  camYawOffset = 0.0;
  dragging = false;
  lastPtrX = 0;
  lastPtrY = 0;

  constructor(host: HTMLElement) {
    const a = getAssets();
    this.canvas = document.createElement("canvas");
    this.canvas.className = "uw2-sea-3d-canvas";
    this.canvas.style.cssText = "position:fixed;inset:0;width:100vw;height:100vh;z-index:1;display:block;";
    host.appendChild(this.canvas);

    this.renderer = new THREE.WebGLRenderer({ canvas: this.canvas, antialias: true, powerPreference: "high-performance" });
    this.renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, 2));
    this.renderer.shadowMap.enabled = true;
    this.renderer.shadowMap.type = THREE.PCFSoftShadowMap;
    // CRITICAL: NoToneMapping preserves exact approved MOONTOWN sunlit Morandi hex values!
    this.renderer.toneMapping = THREE.NoToneMapping;
    this.renderer.outputColorSpace = THREE.SRGBColorSpace;

    this.scene = new THREE.Scene();
    this.scene.background = new THREE.Color(0x6e8b96);
    this.scene.fog = new THREE.FogExp2(0x6e8b96, 0.011);

    this.camera = new THREE.PerspectiveCamera(34, window.innerWidth / Math.max(1, window.innerHeight), 0.5, 220);

    // Bright warm parchment skylight so shadows stay soft & sunlit (MOONTOWN red line!)
    this.hemiLight = new THREE.HemisphereLight(0xfbf4e4, 0x8ea0ab, 1.05);
    this.scene.add(this.hemiLight);

    this.sunLight = new THREE.DirectionalLight(0xfff4df, 0.92);
    this.sunLight.position.set(20, 26, 16);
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

    // Textured animated Morandi ocean using our real seamless crest-free sea_tex.png!
    this.seaGeo = new THREE.PlaneGeometry(PATCH_HALF * 3.0, PATCH_HALF * 3.0, 64, 64);
    this.seaGeo.rotateX(-Math.PI / 2);
    this.seaBasePos = Float32Array.from(this.seaGeo.attributes.position.array as Float32Array);
    this.seaMat = new THREE.MeshToonMaterial({
      color: 0xffffff,
      map: a.seaMap,
      gradientMap: a.toonRamp,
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
    // Daylight-washed Morandi hues across ALL times — even night stays dusty twilight slate-blue!
    let sky = 0x7b98a2; let seaTint = 0xffffff; let hemiSky = 0xfdf7ea; let hemiGnd = 0x9aaab2;
    let sunCol = 0xfff5e0; let sunInt = 0.88; let sunPos: [number, number, number] = [20, 26, 16];
    let fogDens = 0.010; let lanternInt = 0.0;

    if (mode === "dawn") {
      sky = 0xc5b2a4; seaTint = 0xe6d6cf; hemiSky = 0xfce7d6; sunCol = 0xffd7b5; sunInt = 0.82; sunPos = [28, 16, 12]; fogDens = 0.012; lanternInt = 0.9;
    } else if (mode === "dusk") {
      sky = 0xb4988f; seaTint = 0xd6c2bc; hemiSky = 0xf7dac6; sunCol = 0xffc49c; sunInt = 0.8; sunPos = [-28, 14, 12]; fogDens = 0.012; lanternInt = 1.4;
    } else if (mode === "night") {
      // Soft dusty twilight slate-blue — readable like an illuminated night atlas, NEVER pitch black!
      sky = 0x455c70; seaTint = 0x8ea6bc; hemiSky = 0xa9bfd4; hemiGnd = 0x52687c; sunCol = 0xcadbee; sunInt = 0.56; sunPos = [-14, 24, -12]; fogDens = 0.012; lanternInt = 2.8;
    } else if (mode === "storm" || mode === "overcast") {
      sky = 0x73848d; seaTint = 0xc2d0d6; hemiSky = 0xdde3e6; sunCol = 0xebeef0; sunInt = 0.65; fogDens = 0.016; lanternInt = 1.2;
    }
    (this.scene.background as THREE.Color).setHex(sky);
    (this.scene.fog as THREE.FogExp2).color.setHex(sky);
    (this.scene.fog as THREE.FogExp2).density = fogDens;
    this.seaMat.color.setHex(seaTint);
    this.hemiLight.color.setHex(hemiSky);
    this.hemiLight.groundColor.setHex(hemiGnd);
    this.sunLight.color.setHex(sunCol);
    this.sunLight.intensity = sunInt;
    this.sunLight.position.set(sunPos[0], sunPos[1], sunPos[2]);
    if (this.heroRig.lantern) this.heroRig.lantern.intensity = lanternInt;
  }

  rebuildTerrainPatch(frame: SeaDioramaFrame, ax: number, ay: number) {
    while (this.terrainGroup.children.length) {
      const ch = this.terrainGroup.children.pop() as THREE.Mesh;
      ch.geometry?.dispose?.();
    }
    while (this.portsGroup.children.length) this.portsGroup.children.pop();

    const a = getAssets();
    const span = PATCH_HALF * 2;
    const segs = span;
    const geo = new THREE.PlaneGeometry(span * TILE_SIZE, span * TILE_SIZE, segs, segs);
    geo.rotateX(-Math.PI / 2);

    const pos = geo.attributes.position as THREE.BufferAttribute;
    const colors = new Float32Array(pos.count * 3);
    const tmpCol = new THREE.Color();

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
      for (let r = 0; r <= segs; r++) for (let c = 0; c <= segs; c++) {
        let sum = 0, cnt = 0;
        for (let dr = -1; dr <= 1; dr++) for (let dc = -1; dc <= 1; dc++) {
          const rr = r + dr, cc = c + dc;
          if (rr >= 0 && rr <= segs && cc >= 0 && cc <= segs) { sum += hField[rr * stride + cc]; cnt++; }
        }
        next[r * stride + c] = sum / cnt;
      }
      hField = next;
    }

    const heights = new Float32Array(pos.count);
    for (let i = 0; i < pos.count; i++) {
      const x = pos.getX(i); const z = pos.getZ(i);
      const m = hField[i];
      const n = hash2(ax + Math.round(x), ay + Math.round(z));
      let y = -0.65;
      if (m > 0.05) y = -0.35 + m * 1.15 + Math.pow(m, 2.0) * (0.35 + n * 0.55);
      heights[i] = y;
      pos.setY(i, y);

      // Keep land_tex.png PURE & sunlit! Gentle bright Morandi olive/limestone tints only!
      if (m < 0.28) tmpCol.setHex(0xfcf4df);      // pale warm limestone shore
      else if (m < 0.58) tmpCol.setHex(0xeef4e2); // sunlit meadow
      else if (y > 1.05) tmpCol.setHex(0xede6d5); // warm ochre ridge
      else tmpCol.setHex(0xe6eed6);               // olive-sage lowland
      colors[i * 3] = tmpCol.r;
      colors[i * 3 + 1] = tmpCol.g;
      colors[i * 3 + 2] = tmpCol.b;
    }
    geo.setAttribute("color", new THREE.BufferAttribute(colors, 3));
    geo.computeVertexNormals();

    this.heightSampler = (dx: number, dz: number) => {
      const c = Math.max(0, Math.min(segs, Math.round(dx + PATCH_HALF)));
      const r = Math.max(0, Math.min(segs, Math.round(dz + PATCH_HALF)));
      return Math.max(0.08, heights[r * stride + c]);
    };

    const terrainMat = new THREE.MeshToonMaterial({
      map: a.landMap,
      vertexColors: true,
      gradientMap: a.toonRamp,
    });
    const terrainMesh = new THREE.Mesh(geo, terrainMat);
    terrainMesh.receiveShadow = true;
    this.terrainGroup.add(terrainMesh);

    // Mount REAL approved MOONTOWN painted port_landmarks/port_XXX.png castles upright on exact terrain height!
    const model = frame.model;
    for (let id = 0; id < WorldConst.TOTAL_PORTS; id++) {
      const p = model.port(id);
      if (!(p.region & PortRegion.DISCOVERED)) continue;
      const dx = wrapDelta(p.x - ax, SEA_WORLD_W);
      const dy = p.y - ay;
      if (Math.abs(dx) > PATCH_HALF - 2 || Math.abs(dy) > PATCH_HALF - 2) continue;
      const tex = getPortLandmarkTex(id);
      const spriteMat = new THREE.SpriteMaterial({ map: tex, transparent: true, depthWrite: false });
      const sp = new THREE.Sprite(spriteMat);
      const py = this.heightSampler ? this.heightSampler(dx, dy) : 0.4;
      sp.scale.set(4.2, 4.2, 1);
      sp.center.set(0.5, 0.14);
      sp.position.set(dx * TILE_SIZE, py + 0.05, dy * TILE_SIZE);
      this.portsGroup.add(sp);
    }
  }

  render(frame: SeaDioramaFrame) {
    this.applyAtmosphere(frame.timeMode);
    const a = getAssets();

    const ax = Math.floor(frame.heroWX);
    const ay = Math.floor(frame.heroWY);
    const pKey = `${Math.floor(ax / 4)},${Math.floor(ay / 4)}`;
    if (pKey !== this.lastPatchKey) {
      this.lastPatchKey = pKey; this.lastAnchorX = ax; this.lastAnchorY = ay;
      this.rebuildTerrainPatch(frame, ax, ay);
    }

    // Gentle scrolling UV drift + smooth faceted vertex wave swells on real sea_tex.png
    const t = frame.timeSec;
    a.seaMap.offset.x = (t * 0.01) % 1;
    a.seaMap.offset.y = (t * 0.006) % 1;
    const pos = this.seaGeo.attributes.position as THREE.BufferAttribute;
    for (let i = 0; i < pos.count; i++) {
      const bx = this.seaBasePos[i * 3]; const bz = this.seaBasePos[i * 3 + 2];
      pos.setY(i, Math.sin(bx * 0.28 + t * 1.05) * 0.12 + Math.cos(bz * 0.34 - t * 0.85) * 0.1);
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
    this.heroRig.hull.rotation.z = this.heroRig.bank + Math.sin(t * 1.65) * 0.04;
    this.heroRig.hull.rotation.x = Math.cos(t * 1.25) * 0.03;
    this.heroRig.hull.position.y = Math.sin(t * 1.4) * 0.05;
    this.heroRig.wake.visible = !frame.heroStopped;
    this.heroRig.pennant.rotation.y = Math.sin(t * 5.5) * 0.22 + (frame.windDir * 0.18 - this.heroRig.yaw * 0.3);

    // NPC ships (strictly skip land tiles!)
    const aliveIds = new Set<number>();
    for (const nf of frame.npcFleets) {
      if (frame.isLand(Math.floor(nf.wx), Math.floor(nf.wy))) continue;
      aliveIds.add(nf.id);
      let rig = this.npcRigs.get(nf.id);
      if (!rig) { rig = buildCaravel3D(false, nf.isEnemy); this.npcRigs.set(nf.id, rig); this.npcsGroup.add(rig.root); }
      const dx = wrapDelta(nf.wx - this.lastAnchorX, SEA_WORLD_W);
      const dz = nf.wy - this.lastAnchorY;
      rig.root.position.set(dx * TILE_SIZE, 0.04, dz * TILE_SIZE);
      rig.root.visible = Math.abs(dx) < PATCH_HALF && Math.abs(dz) < PATCH_HALF;
      if (nf.dir < 8) rig.root.rotation.y = dirToYaw(nf.dir);
      rig.hull.rotation.z = Math.sin(t * 1.5 + nf.id) * 0.04;
      rig.hull.position.y = Math.sin(t * 1.3 + nf.id) * 0.04;
    }
    for (const [id, rig] of this.npcRigs.entries()) {
      if (!aliveIds.has(id)) { this.npcsGroup.remove(rig.root); this.npcRigs.delete(id); }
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
