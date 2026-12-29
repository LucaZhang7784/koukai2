// renderer/stage_3d/caravel_3d.ts — 优先加载本地 Hunyuan3D-2 高精 sculpted .glb 船模 + MOONTOWN 配色烘焙
import * as THREE from "three";
import { loadGlbModel } from "./glb_loader.ts";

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

const INK_COLOR = 0x4b3628; // Delicate warm sepia pen ink matching MOONTOWN approved 2D ship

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

function buildWaterlineFoamTexture(): THREE.CanvasTexture {
  const w = 128;
  const h = 256;
  const c = document.createElement("canvas");
  c.width = w;
  c.height = h;
  const ctx = c.getContext("2d")!;
  ctx.clearRect(0, 0, w, h);

  // Organic hull-shaped foamy meniscus hugging the submerged hull (matches approved 2D ship!)
  ctx.save();
  ctx.translate(w / 2, h / 2);
  for (let pass = 0; pass < 3; pass++) {
    const rx = 28 + pass * 7;
    const ry = 88 + pass * 6;
    ctx.beginPath();
    for (let i = 0; i <= 64; i++) {
      const a = (i / 64) * Math.PI * 2;
      // Pointier bow at -Y (top of canvas), flatter transom stern at +Y (bottom)
      const bowTaper = Math.sin(a) < 0 ? 1.0 - Math.abs(Math.sin(a)) * 0.48 : 0.88 + (1.0 - Math.sin(a)) * 0.12;
      const wobble = Math.sin(a * 9 + pass * 2.1) * 2.2 + Math.cos(a * 15 - pass) * 1.4;
      const px = Math.cos(a) * rx * bowTaper + wobble * Math.cos(a);
      const py = Math.sin(a) * ry + wobble * 0.6;
      if (i === 0) ctx.moveTo(px, py);
      else ctx.lineTo(px, py);
    }
    ctx.closePath();
    ctx.strokeStyle = pass === 0
      ? "rgba(248, 244, 232, 0.72)"
      : pass === 1
        ? "rgba(232, 238, 236, 0.42)"
        : "rgba(215, 228, 232, 0.18)";
    ctx.lineWidth = pass === 0 ? 6 : pass === 1 ? 8 : 10;
    ctx.stroke();
  }
  ctx.restore();

  const tex = new THREE.CanvasTexture(c);
  tex.colorSpace = THREE.SRGBColorSpace;
  return tex;
}

let cachedFoamTex: THREE.CanvasTexture | null = null;
function getWaterlineFoamTex(): THREE.CanvasTexture {
  if (!cachedFoamTex) cachedFoamTex = buildWaterlineFoamTexture();
  return cachedFoamTex;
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

  const tint = isHero ? 0xffffff : isEnemy ? 0xdec8be : 0xf0ece2;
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
    m.castShadow = true;
    m.receiveShadow = true;
    const edges = new THREE.EdgesGeometry(woodGeo, 52);
    m.add(new THREE.LineSegments(edges, new THREE.LineBasicMaterial({ color: INK_COLOR, transparent: true, opacity: 0.38 })));
    inner.add(m);
  }

  const sailGeo = buildBucketGeometry(data.buckets.sail);
  if (sailGeo) {
    const mat = new THREE.MeshToonMaterial({
      color: tint,
      map: texSailLinen,
      vertexColors: false,
      gradientMap: toonRamp,
      side: THREE.DoubleSide,
    });
    const m = new THREE.Mesh(sailGeo, mat);
    m.castShadow = true;
    m.receiveShadow = true;
    const edges = new THREE.EdgesGeometry(sailGeo, 52);
    m.add(new THREE.LineSegments(edges, new THREE.LineBasicMaterial({ color: INK_COLOR, transparent: true, opacity: 0.28 })));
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
    m.castShadow = true;
    m.receiveShadow = true;
    const edges = new THREE.EdgesGeometry(crossGeo, 52);
    m.add(new THREE.LineSegments(edges, new THREE.LineBasicMaterial({ color: INK_COLOR, transparent: true, opacity: 0.34 })));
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
    const edges = new THREE.EdgesGeometry(flatGeo, 52);
    m.add(new THREE.LineSegments(edges, new THREE.LineBasicMaterial({ color: INK_COLOR, transparent: true, opacity: 0.36 })));
    inner.add(m);
  }
}

/** Maps ALL 25 real Uncharted Waters II shipTypes (0..24) to authentic 3D hull GLBs. */
export function resolveShipGlbUrl(shipType: number, isHero: boolean, isEnemy: boolean): string {
  // Real East Asian Junk (17 中国式帆船)
  if (shipType === 17) return "/assets/art/3d/glb/ship_junk_blender.glb";
  // Real Japanese heavy armored warship (23 安宅船) / fast galley (24 关船)
  if (shipType === 23) return "/assets/art/3d/glb/ship_atakebune_blender.glb";
  if (shipType === 24) return "/assets/art/3d/glb/ship_sekibune_blender.glb";
  // Real Mediterranean Oared War Galley (20 威尼斯炮舰)
  if (shipType === 20) return "/assets/art/3d/glb/ship_galley_blender.glb";
  // Real Ironclad / Steam warship (16 大型轮船, 22 铁甲船)
  if (shipType === 16 || shipType === 22) return "/assets/art/3d/glb/ship_ironclad_blender.glb";
  // Small Lateen / Single-mast coastal boats (0, 1, 2, 4, 13, 18)
  if (shipType === 0 || shipType === 1 || shipType === 2 || shipType === 4 || shipType === 13 || shipType === 18) {
    return "/assets/art/3d/glb/ship_lateen_blender.glb";
  }
  // Heavy Warships / Galleons (9, 10, 14, 15)
  if (shipType === 9 || shipType === 10 || shipType === 14 || shipType === 15 || isEnemy) {
    return "/assets/art/3d/glb/ship_galleon_blender.glb";
  }
  // Large Merchant Carracks / Nao (3, 8, 11, 19)
  if (shipType === 3 || shipType === 8 || shipType === 11 || shipType === 19) {
    return "/assets/art/3d/glb/ship_carrack_blender.glb";
  }
  // Medium Caravels / Mixed clippers (5, 6, 7, 12, 21) & hero Portuguese default
  if (isHero) return "/assets/art/3d/glb/ship_caravel_blender.glb";
  return "/assets/art/3d/glb/ship_carrack_blender.glb";
}

export function buildDetailedCaravel3D(a: CaravelAssets, isHero: boolean, isEnemy = false, shipType = 5): CaravelRig {
  const root = new THREE.Group();
  const hull = new THREE.Group();
  root.add(hull);

  // Load the high-detail locally-generated Hunyuan3D-2 + MOONTOWN-baked .glb ship (28k faces)!
  const fallback = () => {
    const url = isHero ? "/assets/art/3d/ship_caravel.json" : "/assets/art/3d/ship_carrack.json";
    fetchShipJson(url)
      .then(data => mountExportedShip(hull, data, a.toonRamp, isHero, isEnemy))
      .catch(err => console.warn("[caravel_3d] load failed:", err));
  };

  const shipGlbUrl = resolveShipGlbUrl(shipType, isHero, isEnemy);
  const targetLen = (shipType === 15 || shipType === 16 || shipType === 22)
    ? 3.15
    : (shipType === 0 || shipType === 1 || shipType === 2 || shipType === 4 || shipType === 18)
      ? 2.25
      : isHero ? 2.85 : 2.55;

  loadGlbModel(shipGlbUrl, targetLen, true)
    .then(glb => {
      if (!glb) { fallback(); return; }
      // Align Blender caravel bow (+X) toward -Z (matches dirToYaw)
      glb.rotation.y = Math.PI / 2;
      glb.traverse(obj => {
        if (obj instanceof THREE.Mesh) {
          const srcMat = (Array.isArray(obj.material) ? obj.material[0] : obj.material) as THREE.MeshStandardMaterial;
          if (srcMat?.map) {
            srcMat.map.colorSpace = THREE.SRGBColorSpace;
            srcMat.map.anisotropy = 4;
          }
          // Match exact MOONTOWN matte Morandi gouache + warm sepia pen-and-ink style (same hand as Lisbon village!)
          const isSail = Boolean(srcMat?.name?.includes("Sail"));
          const isGlow = Boolean(srcMat?.name?.includes("LanternGlow"));
          if (isGlow) {
            obj.material = new THREE.MeshBasicMaterial({
              name: "LanternGlowMatte",
              color: 0xe6cfa0,
            });
          } else {
            const baseCol = srcMat?.color ? srcMat.color.clone() : new THREE.Color(0xffffff);
            // Soft dusty Morandi parchment-ivory sails & warm matte weathered oak (no glossy yellow blowout!)
            baseCol.multiplyScalar(isSail ? 0.90 : 0.86);
            if (!isSail) baseCol.lerp(new THREE.Color(0x9b8064), 0.14);
            else baseCol.lerp(new THREE.Color(0xe6dcc8), 0.12);
            obj.material = new THREE.MeshToonMaterial({
              name: srcMat?.name || "",
              color: baseCol,
              map: srcMat?.map || null,
              normalMap: srcMat?.normalMap || null,
              normalScale: new THREE.Vector2(0.18, 0.18),
              gradientMap: a.toonRamp,
              side: THREE.DoubleSide,
            });
          }
          // Crisp warm-sepia fountain-pen ink linework matching Belém Tower & village!
          const edges = new THREE.EdgesGeometry(obj.geometry, 34);
          if (edges.attributes.position && edges.attributes.position.count > 0 && edges.attributes.position.count < 4000) {
            obj.add(new THREE.LineSegments(edges, new THREE.LineBasicMaterial({ color: 0x3a2a20, transparent: true, opacity: 0.50, depthWrite: false })));
          }
        }
      });
      hull.add(glb);
    })
    .catch(() => fallback());

  // Crisp soft white foamy waterline meniscus hugging the submerged hull
  const foamGeo = new THREE.PlaneGeometry(1.35, 2.55);
  foamGeo.rotateX(-Math.PI / 2);
  const foamMesh = new THREE.Mesh(
    foamGeo,
    new THREE.MeshBasicMaterial({
      map: getWaterlineFoamTex(),
      transparent: true,
      depthWrite: false,
      opacity: 0.88,
    }),
  );
  foamMesh.position.set(0, 0.04, 0.04);
  root.add(foamMesh);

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
  const wCanvas = document.createElement("canvas");
  wCanvas.width = 64;
  wCanvas.height = 64;
  const wctx = wCanvas.getContext("2d")!;
  const grad = wctx.createLinearGradient(0, 0, 0, 64);
  grad.addColorStop(0, "rgba(245,238,219,0.50)");
  grad.addColorStop(1, "rgba(245,238,219,0.0)");
  wctx.strokeStyle = grad;
  wctx.lineWidth = 4;
  wctx.beginPath();
  wctx.moveTo(32, 2);
  wctx.lineTo(4, 62);
  wctx.stroke();
  wctx.beginPath();
  wctx.moveTo(32, 2);
  wctx.lineTo(60, 62);
  wctx.stroke();
  const wake = new THREE.Mesh(
    wakeGeo,
    new THREE.MeshBasicMaterial({ map: new THREE.CanvasTexture(wCanvas), transparent: true, depthWrite: false, opacity: 0.72 }),
  );
  wake.position.set(0, 0.035, 1.85);
  root.add(wake);

  root.scale.setScalar(isHero ? 1.25 : 0.92);
  return { root, hull, pennants: [], sails: [], lantern, wake, yaw: 0, bank: 0 };
}
