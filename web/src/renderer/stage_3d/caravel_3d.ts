// renderer/stage_3d/caravel_3d.ts — 直接加载并渲染 tools/model_3d_ship_moontown.py 导出的已验收 3D 船模与实装贴图
import * as THREE from "three";

export interface CaravelAssets {
  toonRamp: THREE.DataTexture;
  paperMosaic: THREE.Texture;
  heroMainSail: THREE.CanvasTexture;
  creamSail: THREE.CanvasTexture;
  npcSail: THREE.CanvasTexture;
}

export interface CaravelRig {
  root: THREE.Group;
  hull: THREE.Group;
  pennants: THREE.Mesh[];
  sails: THREE.Mesh[];
  lantern: THREE.PointLight | null;
  wake: THREE.Mesh;
  yaw: number;
  bank: number;
}

interface ExportedBucket {
  pos: number[];
  col: number[];
  uv: number[];
}

interface ExportedShipJson {
  scale: number;
  buckets: {
    wood: ExportedBucket;
    sail: ExportedBucket;
    sail_cross: ExportedBucket;
    flat: ExportedBucket;
  };
}

const INK_COLOR = 0x443429; // Exact INK from tools/model_3d_ship_moontown.py

let texOak: THREE.Texture | null = null;
let texSailLinen: THREE.Texture | null = null;
let texSailCross: THREE.Texture | null = null;
const meshJsonCache = new Map<string, Promise<ExportedShipJson>>();

function getExportedTextures() {
  if (!texOak) {
    const loader = new THREE.TextureLoader();
    texOak = loader.load("/assets/art/3d/ship_oak.png");
    texOak.wrapS = texOak.wrapT = THREE.RepeatWrapping;
    texOak.colorSpace = THREE.SRGBColorSpace;
    texOak.anisotropy = 4;

    texSailLinen = loader.load("/assets/art/3d/ship_sail_linen.png");
    texSailLinen.wrapS = texSailLinen.wrapT = THREE.RepeatWrapping;
    texSailLinen.colorSpace = THREE.SRGBColorSpace;

    texSailCross = loader.load("/assets/art/3d/ship_sail_cross.png");
    texSailCross.colorSpace = THREE.SRGBColorSpace;
  }
  return { texOak: texOak!, texSailLinen: texSailLinen!, texSailCross: texSailCross! };
}

function fetchShipJson(url: string): Promise<ExportedShipJson> {
  let p = meshJsonCache.get(url);
  if (!p) {
    p = fetch(url).then(r => {
      if (!r.ok) throw new Error(`Failed to load ${url}: HTTP ${r.status}`);
      return r.json();
    });
    meshJsonCache.set(url, p);
  }
  return p;
}

function buildBucketGeometry(b: ExportedBucket): THREE.BufferGeometry | null {
  if (!b.pos.length) return null;
  const geo = new THREE.BufferGeometry();
  geo.setAttribute("position", new THREE.Float32BufferAttribute(b.pos, 3));
  geo.setAttribute("color", new THREE.Float32BufferAttribute(b.col, 3));
  geo.setAttribute("uv", new THREE.Float32BufferAttribute(b.uv, 2));
  geo.computeVertexNormals();
  return geo;
}

function mountExportedShip(
  target: THREE.Group,
  data: ExportedShipJson,
  toonRamp: THREE.DataTexture,
  isHero: boolean,
  isEnemy: boolean,
): void {
  const { texOak, texSailLinen, texSailCross } = getExportedTextures();
  const inner = new THREE.Group();
  // Exported model has bow along +X -> rotate +90deg around Y so bow faces -Z (matches dirToYaw)
  inner.rotation.y = Math.PI / 2;
  target.add(inner);

  const tint = isHero ? 0xffffff : isEnemy ? 0xd9c2ba : 0xebe6dc;
  const woodGeo = buildBucketGeometry(data.buckets.wood);
  if (woodGeo) {
    const mat = new THREE.MeshToonMaterial({
      color: tint,
      map: texOak,
      vertexColors: true,
      gradientMap: toonRamp,
      side: THREE.DoubleSide,
    });
    const m = new THREE.Mesh(woodGeo, mat);
    m.castShadow = true; m.receiveShadow = true;
    const edges = new THREE.EdgesGeometry(woodGeo, 26);
    m.add(new THREE.LineSegments(edges, new THREE.LineBasicMaterial({ color: INK_COLOR, transparent: true, opacity: 0.58 })));
    inner.add(m);
  }

  const sailGeo = buildBucketGeometry(data.buckets.sail);
  if (sailGeo) {
    const mat = new THREE.MeshToonMaterial({
      color: tint,
      map: texSailLinen,
      vertexColors: true,
      gradientMap: toonRamp,
      side: THREE.DoubleSide,
    });
    const m = new THREE.Mesh(sailGeo, mat);
    m.castShadow = true; m.receiveShadow = true;
    const edges = new THREE.EdgesGeometry(sailGeo, 35);
    m.add(new THREE.LineSegments(edges, new THREE.LineBasicMaterial({ color: INK_COLOR, transparent: true, opacity: 0.48 })));
    inner.add(m);
  }

  const crossGeo = buildBucketGeometry(data.buckets.sail_cross);
  if (crossGeo) {
    const mat = new THREE.MeshToonMaterial({
      color: 0xffffff,
      map: isHero ? texSailCross : texSailLinen,
      gradientMap: toonRamp,
      side: THREE.DoubleSide,
    });
    const m = new THREE.Mesh(crossGeo, mat);
    m.castShadow = true; m.receiveShadow = true;
    const edges = new THREE.EdgesGeometry(crossGeo, 35);
    m.add(new THREE.LineSegments(edges, new THREE.LineBasicMaterial({ color: INK_COLOR, transparent: true, opacity: 0.55 })));
    inner.add(m);
  }

  const flatGeo = buildBucketGeometry(data.buckets.flat);
  if (flatGeo) {
    const mat = new THREE.MeshToonMaterial({
      color: tint,
      vertexColors: true,
      gradientMap: toonRamp,
      side: THREE.DoubleSide,
    });
    const m = new THREE.Mesh(flatGeo, mat);
    m.castShadow = true;
    const edges = new THREE.EdgesGeometry(flatGeo, 30);
    m.add(new THREE.LineSegments(edges, new THREE.LineBasicMaterial({ color: INK_COLOR, transparent: true, opacity: 0.5 })));
    inner.add(m);
  }
}

export function buildDetailedCaravel3D(a: CaravelAssets, isHero: boolean, isEnemy = false): CaravelRig {
  const root = new THREE.Group();
  const hull = new THREE.Group();
  root.add(hull);

  // Load the EXACT approved MOONTOWN 3D ship geometry & textures exported from tools/model_3d_ship_moontown.py
  const url = isHero ? "/assets/art/3d/ship_caravel.json" : "/assets/art/3d/ship_carrack.json";
  fetchShipJson(url)
    .then(data => mountExportedShip(hull, data, a.toonRamp, isHero, isEnemy))
    .catch(err => console.warn("[caravel_3d] load failed:", err));

  // Subtle warm stern lantern light (matches model_3d_ship_moontown.py LANTERN_GOLD)
  let lantern: THREE.PointLight | null = null;
  if (isHero) {
    lantern = new THREE.PointLight(0xffcb7a, 0.0, 11.0, 1.4);
    lantern.position.set(0, 1.25, 1.15);
    hull.add(lantern);
  }

  // Soft parchment V-shaped wake
  const wakeGeo = new THREE.PlaneGeometry(1.6, 2.6);
  wakeGeo.rotateX(-Math.PI / 2);
  const wCanvas = document.createElement("canvas"); wCanvas.width = 64; wCanvas.height = 64;
  const wctx = wCanvas.getContext("2d")!;
  const grad = wctx.createLinearGradient(0, 0, 0, 64);
  grad.addColorStop(0, "rgba(245,238,219,0.52)");
  grad.addColorStop(1, "rgba(245,238,219,0.0)");
  wctx.strokeStyle = grad; wctx.lineWidth = 4;
  wctx.beginPath(); wctx.moveTo(32, 2); wctx.lineTo(4, 62); wctx.stroke();
  wctx.beginPath(); wctx.moveTo(32, 2); wctx.lineTo(60, 62); wctx.stroke();
  const wake = new THREE.Mesh(
    wakeGeo,
    new THREE.MeshBasicMaterial({ map: new THREE.CanvasTexture(wCanvas), transparent: true, depthWrite: false, opacity: 0.78 }),
  );
  wake.position.set(0, 0.05, 1.85);
  root.add(wake);

  root.scale.setScalar(isHero ? 1.25 : 0.92);
  return { root, hull, pennants: [], sails: [], lantern, wake, yaw: 0, bank: 0 };
}
