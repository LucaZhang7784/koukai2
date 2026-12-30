// renderer/stage_3d/sea_diorama.ts — 航海 3D 微缩海图沙盘 (严格对齐 MOONTOWN 配色、贴图与钢笔排线)
import * as THREE from "three";
import { SEA_WORLD_W, SEA_WORLD_H } from "../../data/sea_map.ts";
import { PortRegion } from "../../model/flags.ts";
import type { WorldModel } from "../../model/schema_views.ts";
import { WorldConst } from "../../model/world_helpers.ts";
import { buildDetailedCaravel3D, type CaravelRig } from "./caravel_3d.ts";
import {
  buildFeatheredDiorama3D,
  buildPortLandmark3D,
  resolveVillageGlb,
  WORLD_WONDERS_3D,
  type PortLandmarkRig,
} from "./port_landmark_3d.ts";

export interface SeaDioramaNpc {
  id: number;
  wx: number;
  wy: number;
  dir: number;
  isEnemy: boolean;
  shipType?: number;
}

export interface SeaDioramaFrame {
  model: WorldModel;
  heroWX: number;
  heroWY: number;
  heroDir: number;
  heroStopped: boolean;
  heroShipType?: number;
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

// 3-step airy sunlit Morandi gouache toon ramp (luminous pastel shadows, NEVER murky!)
function buildToonRamp(): THREE.DataTexture {
  const data = new Uint8Array([
    214, 210, 204, 255,
    238, 236, 230, 255,
    255, 255, 255, 255,
  ]);
  const tex = new THREE.DataTexture(data, 3, 1, THREE.RGBAFormat);
  tex.minFilter = THREE.NearestFilter;
  tex.magFilter = THREE.NearestFilter;
  tex.needsUpdate = true;
  return tex;
}

// Ship builders moved to ./caravel_3d.ts for clean modularity.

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

function buildSoftCloudShadowTexture(): THREE.CanvasTexture {
  const c = document.createElement("canvas");
  c.width = 128; c.height = 128;
  const ctx = c.getContext("2d")!;
  const grad = ctx.createRadialGradient(64, 64, 4, 64, 64, 62);
  grad.addColorStop(0.0, "rgba(44, 68, 82, 0.22)");
  grad.addColorStop(0.55, "rgba(48, 72, 86, 0.10)");
  grad.addColorStop(1.0, "rgba(48, 72, 86, 0.0)");
  ctx.fillStyle = grad;
  ctx.fillRect(0, 0, 128, 128);
  const tex = new THREE.CanvasTexture(c);
  tex.colorSpace = THREE.SRGBColorSpace;
  return tex;
}

interface SharedAssets {
  toonRamp: THREE.DataTexture;
  seaMap: THREE.Texture;
  landMap: THREE.Texture;
  paperMosaic: THREE.Texture;
  currentBrushMap: THREE.Texture;
  cloudShadowMap: THREE.CanvasTexture;
  heroMainSail: THREE.CanvasTexture;
  creamSail: THREE.CanvasTexture;
  npcSail: THREE.CanvasTexture;
}

let sharedAssets: SharedAssets | null = null;
function getAssets(): SharedAssets {
  if (sharedAssets) return sharedAssets;
  const currentBrushMap = new THREE.TextureLoader().load("/assets/art/3d/sea_current_brush.png");
  currentBrushMap.colorSpace = THREE.SRGBColorSpace;
  currentBrushMap.anisotropy = 4;
  sharedAssets = {
    toonRamp: buildToonRamp(),
    seaMap: loadTiledTexture("/assets/art/3d/sea_3d_tex.png", 13, 13),
    landMap: loadTiledTexture("/assets/art/3d/mt_meadow_real.png", 6, 6),
    paperMosaic: loadTiledTexture("/assets/art/ui/mt_mosaic_light.png", 2, 2),
    currentBrushMap,
    cloudShadowMap: buildSoftCloudShadowTexture(),
    heroMainSail: buildCrossSailTexture("#f2ead6", true),
    creamSail: buildCrossSailTexture("#ece3cc", false),
    npcSail: buildCrossSailTexture("#dfd7c4", false),
  };
  return sharedAssets;
}

// Detailed ship rig builder lives in ./caravel_3d.ts.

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
  detailGroup: THREE.Group;
  portRigs: PortLandmarkRig[] = [];
  foamOverlayMat: THREE.MeshBasicMaterial;
  cloudPuffs: { mesh: THREE.Mesh; baseX: number; baseZ: number; speed: number }[] = [];
  cloudShadows: { mesh: THREE.Mesh; baseX: number; baseZ: number; speed: number }[] = [];
  seagulls: { group: THREE.Group; lw: THREE.Mesh; rw: THREE.Mesh; cx: number; cz: number; r: number; spd: number; phase: number; y: number }[] = [];
  windStreaks: { mesh: THREE.Mesh; ox: number; oz: number; spd: number }[] = [];
  heroRig: CaravelRig;
  npcRigs = new Map<number, CaravelRig>();
  lastPatchKey = "";
  lastAnchorX = 0;
  lastAnchorY = 0;
  heightSampler: ((dx: number, dz: number) => number) | null = null;
  camDist = 26;
  camPitch = 0.72;
  camYawOffset = 0.0;
  targetDist = 26;
  targetPitch = 0.72;
  targetYawOffset = 0.0;
  dragging = false;
  dragMoved = false;
  lastPtrX = 0;
  lastPtrY = 0;
  camKeys = new Set<string>();
  onKeyDown: (e: KeyboardEvent) => void;
  onKeyUp: (e: KeyboardEvent) => void;
  onWindowBlur: () => void;

  constructor(host: HTMLElement) {
    const a = getAssets();
    this.canvas = document.createElement("canvas");
    this.canvas.className = "uw2-sea-3d-canvas";
    this.canvas.style.cssText = "position:fixed;inset:0;width:100vw;height:100vh;z-index:1;display:block;cursor:grab;";
    host.appendChild(this.canvas);

    this.renderer = new THREE.WebGLRenderer({ canvas: this.canvas, antialias: true, powerPreference: "high-performance" });
    this.renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, 2));
    this.renderer.shadowMap.enabled = true;
    this.renderer.shadowMap.type = THREE.PCFSoftShadowMap;
    // CRITICAL: NoToneMapping preserves exact approved MOONTOWN sunlit Morandi hex values!
    this.renderer.toneMapping = THREE.NoToneMapping;
    this.renderer.outputColorSpace = THREE.SRGBColorSpace;

    const maxAniso = Math.min(8, this.renderer.capabilities.getMaxAnisotropy() || 4);
    a.seaMap.anisotropy = maxAniso;
    a.landMap.anisotropy = maxAniso;

    this.scene = new THREE.Scene();
    this.scene.background = new THREE.Color(0x6e93a6);
    this.scene.fog = new THREE.FogExp2(0x6e93a6, 0.0085);

    this.camera = new THREE.PerspectiveCamera(34, window.innerWidth / Math.max(1, window.innerHeight), 0.5, 240);

    // Airy high-key sunlit Morandi daylight matching MOONTOWN storybook paintings
    this.hemiLight = new THREE.HemisphereLight(0xfffdf5, 0xb8c8c4, 1.08);
    this.scene.add(this.hemiLight);

    this.sunLight = new THREE.DirectionalLight(0xfff9ea, 0.95);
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

    // Finer 180x180 ocean mesh with generous horizon skirt using 1024x1024 sea_3d_tex.png!
    this.seaGeo = new THREE.PlaneGeometry(PATCH_HALF * 5.2, PATCH_HALF * 5.2, 180, 180);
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
    this.detailGroup = new THREE.Group();
    this.scene.add(this.terrainGroup, this.portsGroup, this.npcsGroup, this.detailGroup);

    // Coastal animated surf-foam overlay material (rebuilt per terrain patch)
    this.foamOverlayMat = new THREE.MeshBasicMaterial({
      color: 0xf4efe2,
      transparent: true,
      opacity: 0.42,
      depthWrite: false,
      side: THREE.DoubleSide,
    });

    // Subtle high-altitude translucent parchment clouds + soft feathered watercolor ocean cloud shadows
    const cloudMat = new THREE.MeshBasicMaterial({ color: 0xf7f1e3, transparent: true, opacity: 0.14, depthWrite: false });
    const shadowMat = new THREE.MeshBasicMaterial({ map: a.cloudShadowMap, transparent: true, opacity: 0.90, depthWrite: false });
    const shadowGeo = new THREE.PlaneGeometry(2.2, 2.2);
    shadowGeo.rotateX(-Math.PI / 2);
    for (let i = 0; i < 10; i++) {
      const grp = new THREE.Mesh(new THREE.IcosahedronGeometry(1, 0), cloudMat);
      const sx = 3.2 + (i % 3) * 1.4;
      const sz = 2.0 + (i % 2) * 1.1;
      grp.scale.set(sx, 0.35, sz);
      const bx = (i - 4.5) * 8.6;
      const bz = ((i * 17) % 44) - 22;
      grp.position.set(bx, 11.8 + (i % 3) * 1.2, bz);
      this.detailGroup.add(grp);
      const spd = 0.28 + (i % 3) * 0.11;
      this.cloudPuffs.push({ mesh: grp, baseX: bx, baseZ: bz, speed: spd });

      const sh = new THREE.Mesh(shadowGeo, shadowMat);
      sh.scale.set(sx * 1.15, 1, sz * 1.15);
      sh.position.set(bx + 2.2, 0.08, bz + 1.8);
      this.detailGroup.add(sh);
      this.cloudShadows.push({ mesh: sh, baseX: bx + 2.2, baseZ: bz + 1.8, speed: spd });
    }

    // Animated flock of 10 circling seagulls (delicate tapered triangular wings)
    const gullMat = new THREE.MeshBasicMaterial({ color: 0xf7f2e6, side: THREE.DoubleSide, transparent: true, opacity: 0.90 });
    const wingGeo = new THREE.BufferGeometry();
    wingGeo.setAttribute("position", new THREE.Float32BufferAttribute([
      0.0, 0.0, -0.035,
      0.24, 0.0, 0.04,
      0.0, 0.0, 0.035,
    ], 3));
    for (let i = 0; i < 10; i++) {
      const g = new THREE.Group();
      const lw = new THREE.Mesh(wingGeo, gullMat);
      const rw = new THREE.Mesh(wingGeo, gullMat);
      lw.scale.x = -1;
      g.add(lw, rw);
      this.detailGroup.add(g);
      this.seagulls.push({ group: g, lw, rw, cx: 0, cz: 0, r: 2.8 + (i % 3) * 1.2, spd: 0.44 + (i % 3) * 0.14, phase: i * 0.95, y: 3.9 + (i % 3) * 0.75 });
    }

    // Hand-painted watercolor/dry-brush sea-current ribbons (replaces flat vector bars!)
    const streakGeo = new THREE.PlaneGeometry(1.15, 3.6);
    streakGeo.rotateX(-Math.PI / 2);
    for (let i = 0; i < 20; i++) {
      const mat = new THREE.MeshBasicMaterial({
        map: a.currentBrushMap,
        transparent: true,
        opacity: 0.52,
        depthWrite: false,
      });
      const s = new THREE.Mesh(streakGeo, mat);
      const ox = (hash2(i, 11) - 0.5) * 44;
      const oz = (hash2(i, 23) - 0.5) * 44;
      const sc = 0.78 + (i % 4) * 0.18;
      s.scale.set(sc, 1, sc);
      s.position.set(ox, 0.12, oz);
      this.detailGroup.add(s);
      this.windStreaks.push({ mesh: s, ox, oz, spd: 2.2 + (i % 4) * 0.7 });
    }

    this.heroRig = buildDetailedCaravel3D(a, true);
    this.scene.add(this.heroRig.root);

    this.canvas.addEventListener("contextmenu", e => e.preventDefault());
    this.canvas.addEventListener("pointerdown", e => {
      if (e.button === 0 || e.button === 1 || e.button === 2) {
        this.dragging = true;
        this.dragMoved = false;
        this.lastPtrX = e.clientX;
        this.lastPtrY = e.clientY;
        this.canvas.style.cursor = "grabbing";
        this.canvas.setPointerCapture?.(e.pointerId);
      }
    });
    this.canvas.addEventListener("pointermove", e => {
      if (!this.dragging) return;
      const dx = e.clientX - this.lastPtrX;
      const dy = e.clientY - this.lastPtrY;
      this.lastPtrX = e.clientX;
      this.lastPtrY = e.clientY;
      if (Math.abs(dx) + Math.abs(dy) > 1) this.dragMoved = true;
      this.targetYawOffset -= dx * 0.0065;
      // Drag up raises camera pitch, drag down lowers it toward the horizon
      this.targetPitch = Math.max(0.24, Math.min(1.38, this.targetPitch + dy * 0.0055));
    });
    const endDrag = () => {
      this.dragging = false;
      this.canvas.style.cursor = "grab";
    };
    this.canvas.addEventListener("pointerup", endDrag);
    this.canvas.addEventListener("pointercancel", endDrag);
    this.canvas.addEventListener("wheel", e => {
      e.preventDefault();
      this.targetDist = Math.max(10, Math.min(52, this.targetDist + e.deltaY * 0.018));
    }, { passive: false });

    const isEditableTarget = (t: EventTarget | null) => {
      if (!(t instanceof HTMLElement)) return false;
      const tag = t.tagName;
      return tag === "INPUT" || tag === "TEXTAREA" || tag === "SELECT" || t.isContentEditable;
    };
    this.onKeyDown = (e: KeyboardEvent) => {
      if (this.canvas.style.display === "none" || isEditableTarget(e.target)) return;
      const k = e.key.toLowerCase();
      if (k === "0" || e.key === "Home") {
        this.targetDist = 26;
        this.targetPitch = 0.72;
        this.targetYawOffset = 0.0;
        return;
      }
      if (["q", "e", "r", "f", "+", "=", "-", "pageup", "pagedown"].includes(k)) {
        this.camKeys.add(k);
        if (k === "pageup" || k === "pagedown") e.preventDefault();
      }
    };
    this.onKeyUp = (e: KeyboardEvent) => {
      this.camKeys.delete(e.key.toLowerCase());
    };
    this.onWindowBlur = () => {
      this.camKeys.clear();
      this.dragging = false;
    };
    window.addEventListener("keydown", this.onKeyDown);
    window.addEventListener("keyup", this.onKeyUp);
    window.addEventListener("blur", this.onWindowBlur);

    this.resize();
  }

  resize() {
    const w = window.innerWidth; const h = Math.max(1, window.innerHeight);
    this.renderer.setSize(w, h, false);
    this.camera.aspect = w / h;
    this.camera.updateProjectionMatrix();
  }

  applyAtmosphere(mode: SeaDioramaFrame["timeMode"]) {
    // High-key powdery sunlit cream-cerulean sky & bright luminous ocean matching MOONTOWN screenshots!
    let sky = 0xcbe0e6; let seaTint = 0xb8e0ee; let hemiSky = 0xfffdf5; let hemiGnd = 0xb8c8c4;
    let sunCol = 0xfff9ea; let sunInt = 0.95; let sunPos: [number, number, number] = [20, 26, 16];
    let fogDens = 0.0085; let lanternInt = 0.0;

    if (mode === "dawn") {
      sky = 0xe2d4cc; seaTint = 0xb6dbe8; hemiSky = 0xfff6ec; sunCol = 0xffead6; sunInt = 0.92; sunPos = [28, 16, 12]; fogDens = 0.010; lanternInt = 0.7;
    } else if (mode === "dusk") {
      sky = 0xd6c2b8; seaTint = 0xa8cedc; hemiSky = 0xffe8d8; sunCol = 0xffd7b4; sunInt = 0.90; sunPos = [-28, 14, 12]; fogDens = 0.010; lanternInt = 1.2;
    } else if (mode === "night") {
      sky = 0x5c7a92; seaTint = 0x8eb6cf; hemiSky = 0xbcd0e2; hemiGnd = 0x627a8e; sunCol = 0xd6e4f2; sunInt = 0.66; sunPos = [-14, 24, -12]; fogDens = 0.011; lanternInt = 2.8;
    } else if (mode === "storm" || mode === "overcast") {
      sky = 0x9fb3bc; seaTint = 0xa8c8d8; hemiSky = 0xf0f4f6; sunCol = 0xf6f8f9; sunInt = 0.78; fogDens = 0.013; lanternInt = 1.0;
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
    // Illuminate port harbor beacons softly during dawn / dusk / night / storm
    for (const pr of this.portRigs) {
      pr.beaconLight.intensity = lanternInt * 0.85;
      pr.beaconMat.emissiveIntensity = lanternInt > 0.1 ? 1.45 : 0.25;
    }
  }

  rebuildTerrainPatch(frame: SeaDioramaFrame, ax: number, ay: number) {
    while (this.terrainGroup.children.length) {
      const ch = this.terrainGroup.children.pop() as THREE.Mesh;
      ch.geometry?.dispose?.();
    }
    while (this.portsGroup.children.length) this.portsGroup.children.pop();
    this.portRigs = [];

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

      // Smooth sandy-foam shore transition baked into terrain vertex colors (NO stair-stepped quads!)
      const wx_f = ax + x;
      const wy_f = ay + z;
      const macro = Math.sin(wx_f * 0.14 + wy_f * 0.09) * 0.5 + Math.cos(wx_f * 0.07 - wy_f * 0.16) * 0.5;
      if (m < 0.16) tmpCol.setHex(0xf2efe4);          // delicate soft wet-foam sand rim
      else if (m < 0.30) tmpCol.setHex(0xfcf4df);     // pale warm limestone shore
      else if (m < 0.58) tmpCol.setHex(0xeef4e2);     // sunlit meadow
      else if (y > 1.05) tmpCol.setHex(0xede6d5);     // warm ochre ridge
      else tmpCol.setHex(0xe6eed6);                   // olive-sage lowland
      const macroShift = 1.0 + macro * 0.065;
      colors[i * 3] = Math.min(1.0, tmpCol.r * macroShift);
      colors[i * 3 + 1] = Math.min(1.0, tmpCol.g * (1.0 + macro * 0.045));
      colors[i * 3 + 2] = Math.min(1.0, tmpCol.b * (1.0 - macro * 0.035));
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

    // Smooth coastal sand/foam shoreline transition baked into vertex colors (NO blocky stair-step quads!)
    const model = frame.model;
    let gullIdx = 0;
    for (let id = 0; id < WorldConst.TOTAL_PORTS; id++) {
      const p = model.port(id);
      if (!(p.region & PortRegion.DISCOVERED)) continue;
      const dx = wrapDelta(p.x - ax, SEA_WORLD_W);
      const dy = p.y - ay;
      if (Math.abs(dx) > PATCH_HALF - 2 || Math.abs(dy) > PATCH_HALF - 2) continue;

      // Sample 4 cardinal neighbors to orient harbor pier toward open water
      let sx = 0, sz = 0;
      const dirs: [number, number][] = [[1, 0], [-1, 0], [0, 1], [0, -1]];
      for (const [ox, oy] of dirs) {
        const nwx = ((p.x + ox * 2) % SEA_WORLD_W + SEA_WORLD_W) % SEA_WORLD_W;
        const nwy = p.y + oy * 2;
        if (nwy >= 0 && nwy < SEA_WORLD_H && !frame.isLand(nwx, nwy)) {
          sx += ox;
          sz += oy;
        }
      }
      const lenS = Math.hypot(sx, sz) || 1;
      const ndx = sx / lenS;
      const ndz = sz / lenS;
      const seaAngle = (sx === 0 && sz === 0) ? Math.PI : Math.atan2(sx, sz);
      const isCap = (id === 0 || id === 1 || id === 2 || id === 28 || id === 80);
      const rig = buildPortLandmark3D(id, a.toonRamp, seaAngle, isCap);
      // Set castle slightly inland from the water's edge so docked hero ship clears the quay cleanly!
      const inlandShift = id === 0 ? 2.45 : 1.15;
      const px = dx - ndx * inlandShift;
      const pz = dy - ndz * inlandShift;
      const py = this.heightSampler ? this.heightSampler(px, pz) : 0.45;
      rig.group.position.set(px * TILE_SIZE, Math.max(0.22, py * 0.88), pz * TILE_SIZE);
      this.portsGroup.add(rig.group);
      this.portRigs.push(rig);

      // Anchor nearby circling seagulls over discovered coastal ports
      if (gullIdx < this.seagulls.length) {
        this.seagulls[gullIdx].cx = px * TILE_SIZE;
        this.seagulls[gullIdx].cz = pz * TILE_SIZE;
        gullIdx++;
      }
    }

    // Spawn famous 3D World Wonder landmarks on the sailing map (Pyramids, Stonehenge, Moai, etc.)
    for (const w of WORLD_WONDERS_3D) {
      const dx = wrapDelta(w.wx - ax, SEA_WORLD_W);
      const dy = w.wy - ay;
      if (Math.abs(dx) > PATCH_HALF - 2 || Math.abs(dy) > PATCH_HALF - 2) continue;
      const py = this.heightSampler ? this.heightSampler(dx, dy) : 0.45;
      const meshGroup = buildFeatheredDiorama3D(w.glb, w.size, 0);
      meshGroup.position.set(dx * TILE_SIZE, Math.max(0.24, py * 0.90), dy * TILE_SIZE);
      this.portsGroup.add(meshGroup);
    }

    // Spawn regional 3D Village dioramas at discovery/village sites (skipping overlap with ports/wonders)
    const discs = (model as unknown as { raw?: { tables?: { discoveries?: Array<{ x: number; y: number }> } } }).raw?.tables?.discoveries ?? [];
    for (const d of discs) {
      const dx = wrapDelta(d.x - ax, SEA_WORLD_W);
      const dy = d.y - ay;
      if (Math.abs(dx) > PATCH_HALF - 3 || Math.abs(dy) > PATCH_HALF - 3) continue;
      const overlapsWonder = WORLD_WONDERS_3D.some(w => Math.hypot(wrapDelta(d.x - w.wx, SEA_WORLD_W), d.y - w.wy) < 5);
      if (overlapsWonder) continue;
      const vGlb = resolveVillageGlb(d.x, d.y);
      const py = this.heightSampler ? this.heightSampler(dx, dy) : 0.42;
      const vGroup = buildFeatheredDiorama3D(vGlb, 6.2, ((d.x * 13 + d.y * 7) % 360) * (Math.PI / 180));
      vGroup.position.set(dx * TILE_SIZE, Math.max(0.20, py * 0.88), dy * TILE_SIZE);
      this.portsGroup.add(vGroup);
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
    for (let pi = 0; pi < this.heroRig.pennants.length; pi++) {
      this.heroRig.pennants[pi].rotation.y = Math.sin(t * 5.2 + pi * 0.9) * 0.22 + (frame.windDir * 0.18 - this.heroRig.yaw * 0.3);
    }

    // NPC ships (strictly skip land tiles!)
    const aliveIds = new Set<number>();
    for (const nf of frame.npcFleets) {
      if (frame.isLand(Math.floor(nf.wx), Math.floor(nf.wy))) continue;
      aliveIds.add(nf.id);
      let rig = this.npcRigs.get(nf.id);
      if (!rig) { rig = buildDetailedCaravel3D(a, false, nf.isEnemy, nf.shipType ?? 0); this.npcRigs.set(nf.id, rig); this.npcsGroup.add(rig.root); }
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

    // Animate subtle coastal surf shimmer, drifting clouds, circling seagulls, wind streaks & port pennants
    this.foamOverlayMat.opacity = 0.28 + Math.sin(t * 1.9) * 0.12;
    for (const pr of this.portRigs) {
      pr.pennant.rotation.y = Math.sin(t * 4.2) * 0.24 + frame.windDir * 0.22;
    }
    for (const cp of this.cloudPuffs) {
      cp.mesh.position.x = cp.baseX + Math.sin(t * 0.08 * cp.speed) * 6.5;
      cp.mesh.position.z = cp.baseZ + ((t * cp.speed) % 44) - 22;
    }
    for (const cs of this.cloudShadows) {
      cs.mesh.position.x = cs.baseX + Math.sin(t * 0.08 * cs.speed) * 6.5;
      cs.mesh.position.z = cs.baseZ + ((t * cs.speed) % 44) - 22;
    }
    for (let gi = 0; gi < this.seagulls.length; gi++) {
      const g = this.seagulls[gi];
      const ang = t * g.spd + g.phase;
      g.group.position.set(g.cx + Math.cos(ang) * g.r, g.y + Math.sin(t * 1.4 + g.phase) * 0.18, g.cz + Math.sin(ang) * g.r);
      g.group.rotation.y = -ang;
      const flap = Math.sin(t * 6.2 + g.phase) * 0.45;
      g.lw.rotation.z = flap;
      g.rw.rotation.z = -flap;
    }
    const windAng = dirToYaw(frame.windDir);
    const wvx = Math.sin(windAng);
    const wvz = Math.cos(windAng);
    for (let wi = 0; wi < this.windStreaks.length; wi++) {
      const ws = this.windStreaks[wi];
      const cycle = ((t * ws.spd * (0.45 + frame.windStr * 0.12) + wi * 3.1) % 44) / 44;
      const shift = cycle * 44 - 22;
      const sway = Math.sin(t * 1.15 + wi * 1.7) * 0.35;
      ws.mesh.position.set(ws.ox + wvx * shift - wvz * sway, 0.12, ws.oz + wvz * shift + wvx * sway);
      ws.mesh.rotation.y = windAng;
      ws.mesh.scale.z = (0.78 + (wi % 4) * 0.18) * (0.85 + frame.windStr * 0.08);
      const fade = Math.sin(cycle * Math.PI);
      (ws.mesh.material as THREE.MeshBasicMaterial).opacity = 0.62 * fade * fade;
    }

    // Smooth keyboard camera controls (R/F or PageUp/PageDown raise/lower, Q/E orbit, +/- zoom, 0/Home reset)
    if (this.camKeys.has("q")) this.targetYawOffset += 0.028;
    if (this.camKeys.has("e")) this.targetYawOffset -= 0.028;
    if (this.camKeys.has("r") || this.camKeys.has("pageup")) this.targetPitch = Math.min(1.38, this.targetPitch + 0.018);
    if (this.camKeys.has("f") || this.camKeys.has("pagedown")) this.targetPitch = Math.max(0.24, this.targetPitch - 0.018);
    if (this.camKeys.has("+") || this.camKeys.has("=")) this.targetDist = Math.max(10, this.targetDist - 0.45);
    if (this.camKeys.has("-")) this.targetDist = Math.min(52, this.targetDist + 0.45);

    this.camDist += (this.targetDist - this.camDist) * 0.16;
    this.camPitch += (this.targetPitch - this.camPitch) * 0.16;
    this.camYawOffset += (this.targetYawOffset - this.camYawOffset) * 0.16;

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
  dispose() {
    window.removeEventListener("keydown", this.onKeyDown);
    window.removeEventListener("keyup", this.onKeyUp);
    window.removeEventListener("blur", this.onWindowBlur);
    this.renderer.dispose();
    this.canvas.remove();
  }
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
  toggleBtn.title = "切换 3D / 2.5D（拖动鼠标旋转与升降视角，滚轮缩放，R/F 或 PgUp/PgDn 升降，Q/E 旋转，0 重置）";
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
