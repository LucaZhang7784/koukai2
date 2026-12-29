// renderer/stage_3d/caravel_3d.ts — 16世纪卡拉维尔帆船 3D 精细建模 (MOONTOWN 细钢笔 + 莫兰迪水粉)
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

const INK_COLOR = 0x463a30;

function addDipPenLines(mesh: THREE.Mesh, color = INK_COLOR, outlineScale = 1.035, edgeAngle = 30): void {
  const outline = new THREE.Mesh(mesh.geometry, new THREE.MeshBasicMaterial({ color, side: THREE.BackSide }));
  outline.scale.setScalar(outlineScale);
  mesh.add(outline);
  const edges = new THREE.EdgesGeometry(mesh.geometry, edgeAngle);
  const line = new THREE.LineSegments(
    edges,
    new THREE.LineBasicMaterial({ color, transparent: true, opacity: 0.62 }),
  );
  mesh.add(line);
}

// Smooth lofted 16th-century hull cross-section stations along Z (-1.28 bow -> +1.18 stern)
function buildLoftedHullGeo(): THREE.BufferGeometry {
  // Each station: [z, halfWidthBottom, halfWidthMid, halfWidthTop, yBottom, yMid, yTop]
  const stations: [number, number, number, number, number, number, number][] = [
    [-1.28, 0.01, 0.04, 0.06, 0.08, 0.36, 0.62], // bow tip
    [-0.95, 0.08, 0.24, 0.32, -0.06, 0.28, 0.56],
    [-0.55, 0.22, 0.44, 0.50, -0.14, 0.24, 0.52],
    [-0.08, 0.28, 0.52, 0.55, -0.16, 0.22, 0.50], // midship beam
    [ 0.42, 0.26, 0.48, 0.50, -0.14, 0.26, 0.56],
    [ 0.82, 0.20, 0.40, 0.42, -0.08, 0.34, 0.66],
    [ 1.14, 0.14, 0.30, 0.32,  0.00, 0.42, 0.72], // stern transom
  ];

  // Ring profile per station (counter-clockwise around ship section)
  const ptsPerRing = 7;
  const positions: number[] = [];
  const uvs: number[] = [];
  const indices: number[] = [];

  for (let s = 0; s < stations.length; s++) {
    const [z, wb, wm, wt, yb, ym, yt] = stations[s];
    const v = s / (stations.length - 1);
    const ring: [number, number][] = [
      [-wt, yt],
      [-wm, ym],
      [-wb, yb],
      [0, yb - 0.04],
      [wb, yb],
      [wm, ym],
      [wt, yt],
    ];
    for (let r = 0; r < ptsPerRing; r++) {
      positions.push(ring[r][0], ring[r][1], z);
      uvs.push(r / (ptsPerRing - 1), v * 2.0);
    }
  }

  for (let s = 0; s < stations.length - 1; s++) {
    const a0 = s * ptsPerRing;
    const b0 = (s + 1) * ptsPerRing;
    for (let r = 0; r < ptsPerRing - 1; r++) {
      indices.push(a0 + r, b0 + r, b0 + r + 1);
      indices.push(a0 + r, b0 + r + 1, a0 + r + 1);
    }
    // Cap deck top strip between left gunwale and right gunwale
    indices.push(a0 + 0, a0 + ptsPerRing - 1, b0 + ptsPerRing - 1);
    indices.push(a0 + 0, b0 + ptsPerRing - 1, b0 + 0);
  }
  // Stern transom cap
  const sn = (stations.length - 1) * ptsPerRing;
  for (let r = 1; r < ptsPerRing - 1; r++) {
    indices.push(sn + 0, sn + r, sn + r + 1);
  }

  const geo = new THREE.BufferGeometry();
  geo.setAttribute("position", new THREE.Float32BufferAttribute(positions, 3));
  geo.setAttribute("uv", new THREE.Float32BufferAttribute(uvs, 2));
  geo.setIndex(indices);
  geo.computeVertexNormals();
  return geo;
}

// Billowing curved square/rectangular sail geometry
function buildSquareSailGeo(w: number, h: number, bulge = 0.24): THREE.BufferGeometry {
  const geo = new THREE.PlaneGeometry(w, h, 5, 5);
  const pos = geo.attributes.position;
  for (let i = 0; i < pos.count; i++) {
    const sx = pos.getX(i) / (w * 0.5);
    const sy = pos.getY(i) / (h * 0.5);
    const z = -(1 - sx * sx * 0.35) * (1 - sy * sy * 0.65) * bulge;
    pos.setZ(i, z);
  }
  geo.computeVertexNormals();
  return geo;
}

// Triangular lateen sail geometry for the mizzen mast
function buildLateenSailGeo(len: number, drop: number): THREE.BufferGeometry {
  const geo = new THREE.BufferGeometry();
  const verts = new Float32Array([
    0.0,  0.48 * drop, -0.35 * len, // forward tack
    0.0,  0.02 * drop,  0.55 * len, // aft peak
    0.16, -0.45 * drop, 0.08 * len, // billowed belly clew
    0.0,  -0.42 * drop, -0.22 * len,
  ]);
  const uvs = new Float32Array([0, 1, 1, 0.7, 0.65, 0, 0.1, 0.05]);
  geo.setAttribute("position", new THREE.BufferAttribute(verts, 3));
  geo.setAttribute("uv", new THREE.BufferAttribute(uvs, 2));
  geo.setIndex([0, 1, 2, 0, 2, 3]);
  geo.computeVertexNormals();
  return geo;
}

// Swallow-tail pennant flag geometry
function buildPennantGeo(len = 0.64, h = 0.15): THREE.BufferGeometry {
  const geo = new THREE.BufferGeometry();
  const verts = new Float32Array([
    0, -h * 0.5, 0,
    len, -h * 0.32, 0,
    len * 0.74, 0, 0,
    len, h * 0.32, 0,
    0, h * 0.5, 0,
  ]);
  geo.setAttribute("position", new THREE.BufferAttribute(verts, 3));
  geo.setIndex([0, 1, 2, 0, 2, 4, 4, 2, 3]);
  geo.computeVertexNormals();
  return geo;
}

export function buildDetailedCaravel3D(a: CaravelAssets, isHero: boolean, isEnemy = false): CaravelRig {
  const root = new THREE.Group();
  const hull = new THREE.Group();
  root.add(hull);

  // Approved Morandi gouache materials tinted on real mt_mosaic_light.png
  const hullMat = new THREE.MeshToonMaterial({
    color: isHero ? 0xb18c65 : isEnemy ? 0x8d6c60 : 0x9c866d,
    map: a.paperMosaic,
    gradientMap: a.toonRamp,
    side: THREE.DoubleSide,
  });
  const trimMat = new THREE.MeshToonMaterial({
    color: isHero ? 0x7c5a3c : isEnemy ? 0x5c443b : 0x6f5b49,
    map: a.paperMosaic,
    gradientMap: a.toonRamp,
  });
  const deckMat = new THREE.MeshToonMaterial({
    color: isHero ? 0xd3bc98 : 0xbca98e,
    map: a.paperMosaic,
    gradientMap: a.toonRamp,
  });
  const wetMat = new THREE.MeshBasicMaterial({ color: 0x3b484d, transparent: true, opacity: 0.42 });
  const mastMat = new THREE.MeshToonMaterial({ color: 0x674b34, gradientMap: a.toonRamp });
  const inkLineMat = new THREE.LineBasicMaterial({ color: INK_COLOR, transparent: true, opacity: 0.52 });
  const windowMat = new THREE.MeshBasicMaterial({ color: 0xf0c97e });
  const portMat = new THREE.MeshBasicMaterial({ color: 0x2f251e });
  const flagColor = isHero ? 0xa46a5a : isEnemy ? 0x7d453d : 0x607382;

  // 1. Lofted graceful curved hull
  const hullMesh = new THREE.Mesh(buildLoftedHullGeo(), hullMat);
  hullMesh.castShadow = true;
  hullMesh.receiveShadow = true;
  addDipPenLines(hullMesh, INK_COLOR, 1.028, 32);
  hull.add(hullMesh);

  // Smooth wet-timber waterline skirt (no opaque white foam!)
  const wlGeo = new THREE.BoxGeometry(0.98, 0.14, 1.92);
  const wlMesh = new THREE.Mesh(wlGeo, wetMat);
  wlMesh.position.set(0, 0.02, 0.02);
  hull.add(wlMesh);

  // 2. Stepped Forecastle (bow)
  const foreCastle = new THREE.Mesh(new THREE.BoxGeometry(0.68, 0.24, 0.54), deckMat);
  foreCastle.position.set(0, 0.59, -0.68);
  foreCastle.castShadow = true;
  addDipPenLines(foreCastle, INK_COLOR, 1.03, 35);
  hull.add(foreCastle);

  // 3. Raised Quarterdeck & Poop Cabin (stern)
  const quarterDeck = new THREE.Mesh(new THREE.BoxGeometry(0.84, 0.28, 0.82), deckMat);
  quarterDeck.position.set(0, 0.61, 0.62);
  quarterDeck.castShadow = true;
  addDipPenLines(quarterDeck, INK_COLOR, 1.03, 35);
  hull.add(quarterDeck);

  const poopDeck = new THREE.Mesh(new THREE.BoxGeometry(0.68, 0.24, 0.44), trimMat);
  poopDeck.position.set(0, 0.85, 0.84);
  poopDeck.castShadow = true;
  addDipPenLines(poopDeck, INK_COLOR, 1.035, 35);
  hull.add(poopDeck);

  // Stern cabin warm windows (aft gallery)
  for (const wx of [-0.18, 0, 0.18]) {
    const win = new THREE.Mesh(new THREE.PlaneGeometry(0.11, 0.14), windowMat);
    win.position.set(wx, 0.68, 1.045);
    hull.add(win);
  }

  // Carved wooden rudder
  const rudder = new THREE.Mesh(new THREE.BoxGeometry(0.06, 0.48, 0.24), trimMat);
  rudder.position.set(0, 0.12, 1.24);
  addDipPenLines(rudder, INK_COLOR, 1.06, 35);
  hull.add(rudder);

  // Gunwales / Bulwark side rails & tiny dark cannon ports
  for (const side of [-1, 1]) {
    const rail = new THREE.Mesh(new THREE.BoxGeometry(0.06, 0.12, 1.35), trimMat);
    rail.position.set(side * 0.49, 0.54, -0.02);
    hull.add(rail);
    for (const cz of [-0.34, -0.02, 0.30]) {
      const port = new THREE.Mesh(new THREE.BoxGeometry(0.03, 0.08, 0.09), portMat);
      port.position.set(side * 0.525, 0.39, cz);
      hull.add(port);
    }
  }

  // 4. Bowsprit + spritsail yard
  const bowsprit = new THREE.Mesh(new THREE.CylinderGeometry(0.024, 0.05, 1.18, 6), mastMat);
  bowsprit.rotation.x = Math.PI * 0.37;
  bowsprit.position.set(0, 0.72, -1.42);
  hull.add(bowsprit);

  const spritYard = new THREE.Mesh(new THREE.CylinderGeometry(0.014, 0.014, 0.48, 5), mastMat);
  spritYard.rotation.z = Math.PI / 2;
  spritYard.position.set(0, 0.78, -1.62);
  hull.add(spritYard);

  // 5. Three masts + crow's nests + wooden yards + billowing sails
  const sails: THREE.Mesh[] = [];
  const pennants: THREE.Mesh[] = [];

  const mainSailMat = new THREE.MeshToonMaterial({ map: isHero ? a.heroMainSail : a.npcSail, gradientMap: a.toonRamp, side: THREE.DoubleSide });
  const creamSailMat = new THREE.MeshToonMaterial({ map: isHero ? a.creamSail : a.npcSail, gradientMap: a.toonRamp, side: THREE.DoubleSide });
  const flagMat = new THREE.MeshBasicMaterial({ color: flagColor, side: THREE.DoubleSide });

  const makeYard = (y: number, z: number, len: number) => {
    const yard = new THREE.Mesh(new THREE.CylinderGeometry(0.016, 0.02, len, 5), mastMat);
    yard.rotation.z = Math.PI / 2;
    yard.position.set(0, y, z);
    hull.add(yard);
  };

  // Foremast
  const foreMast = new THREE.Mesh(new THREE.CylinderGeometry(0.026, 0.044, 1.88, 6), mastMat);
  foreMast.position.set(0, 1.38, -0.58); foreMast.castShadow = true; hull.add(foreMast);
  makeYard(1.56, -0.64, 0.76);
  const foreSail = new THREE.Mesh(buildSquareSailGeo(0.68, 0.74, 0.22), creamSailMat);
  foreSail.position.set(0, 1.2, -0.68); foreSail.castShadow = true; hull.add(foreSail); sails.push(foreSail);
  makeYard(2.04, -0.64, 0.52);
  const foreTop = new THREE.Mesh(buildSquareSailGeo(0.46, 0.44, 0.14), creamSailMat);
  foreTop.position.set(0, 1.83, -0.66); foreTop.castShadow = true; hull.add(foreTop); sails.push(foreTop);
  const forePen = new THREE.Mesh(buildPennantGeo(0.42, 0.11), flagMat);
  forePen.position.set(0, 2.34, -0.58); hull.add(forePen); pennants.push(forePen);

  // Mainmast + wooden crow's nest (fighting top)
  const mainMast = new THREE.Mesh(new THREE.CylinderGeometry(0.032, 0.056, 2.48, 6), mastMat);
  mainMast.position.set(0, 1.66, 0.02); mainMast.castShadow = true; hull.add(mainMast);
  const nest = new THREE.Mesh(new THREE.CylinderGeometry(0.16, 0.12, 0.14, 7), trimMat);
  nest.position.set(0, 2.02, 0.02);
  addDipPenLines(nest, INK_COLOR, 1.05, 35);
  hull.add(nest);

  makeYard(1.78, -0.06, 1.08);
  const mainSail = new THREE.Mesh(buildSquareSailGeo(0.98, 0.98, 0.29), mainSailMat);
  mainSail.position.set(0, 1.32, -0.10); mainSail.castShadow = true; hull.add(mainSail); sails.push(mainSail);
  makeYard(2.42, -0.05, 0.68);
  const mainTop = new THREE.Mesh(buildSquareSailGeo(0.60, 0.50, 0.16), creamSailMat);
  mainTop.position.set(0, 2.18, -0.07); mainTop.castShadow = true; hull.add(mainTop); sails.push(mainTop);
  const mainPen = new THREE.Mesh(buildPennantGeo(0.68, 0.16), flagMat);
  mainPen.position.set(0, 2.92, 0.02); hull.add(mainPen); pennants.push(mainPen);

  // Mizzenmast + lateen sail
  const mizMast = new THREE.Mesh(new THREE.CylinderGeometry(0.022, 0.038, 1.48, 6), mastMat);
  mizMast.position.set(0, 1.42, 0.72); mizMast.castShadow = true; hull.add(mizMast);
  const mizYard = new THREE.Mesh(new THREE.CylinderGeometry(0.015, 0.018, 1.05, 5), mastMat);
  mizYard.rotation.x = Math.PI * 0.34;
  mizYard.position.set(0.03, 1.78, 0.78); hull.add(mizYard);
  const mizSail = new THREE.Mesh(buildLateenSailGeo(0.92, 0.76), creamSailMat);
  mizSail.position.set(0.04, 1.62, 0.78); mizSail.castShadow = true; hull.add(mizSail); sails.push(mizSail);
  const mizPen = new THREE.Mesh(buildPennantGeo(0.36, 0.10), flagMat);
  mizPen.position.set(0, 2.18, 0.72); hull.add(mizPen); pennants.push(mizPen);

  // 6. Fine sepia dip-pen rigging (shrouds + stays)
  const rigVerts: number[] = [];
  const pushLine = (a: [number, number, number], b: [number, number, number]) => { rigVerts.push(...a, ...b); };
  // Forestays & backstays
  pushLine([0, 2.30, -0.58], [0, 0.88, -1.78]);
  pushLine([0, 2.86, 0.02],  [0, 2.30, -0.58]);
  pushLine([0, 2.86, 0.02],  [0, 2.12, 0.72]);
  pushLine([0, 2.12, 0.72],  [0, 0.96, 1.08]);
  // Side shrouds for fore & main masts
  for (const side of [-1, 1]) {
    for (const dz of [-0.14, 0.0, 0.14]) {
      pushLine([0, 2.00, 0.02], [side * 0.50, 0.55, 0.04 + dz]);
      pushLine([0, 1.74, -0.58], [side * 0.44, 0.55, -0.56 + dz * 0.8]);
    }
  }
  const rigGeo = new THREE.BufferGeometry();
  rigGeo.setAttribute("position", new THREE.Float32BufferAttribute(rigVerts, 3));
  hull.add(new THREE.LineSegments(rigGeo, inkLineMat));

  // 7. Twin ornate stern lanterns
  for (const lx of [-0.22, 0.22]) {
    const post = new THREE.Mesh(new THREE.CylinderGeometry(0.015, 0.018, 0.22, 5), mastMat);
    post.position.set(lx, 1.06, 1.04); hull.add(post);
    const glow = new THREE.Mesh(new THREE.SphereGeometry(0.068, 6, 6), new THREE.MeshBasicMaterial({ color: 0xf4c878 }));
    glow.position.set(lx, 1.18, 1.04); hull.add(glow);
  }
  let lantern: THREE.PointLight | null = null;
  if (isHero) {
    lantern = new THREE.PointLight(0xffcb7a, 0.0, 11.0, 1.4);
    lantern.position.set(0, 1.32, 1.18);
    hull.add(lantern);
  }

  // 8. Soft parchment V-shaped wake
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
  wake.position.set(0, 0.05, 2.08);
  root.add(wake);

  root.scale.setScalar(isHero ? 1.24 : 0.96);
  return { root, hull, pennants, sails, lantern, wake, yaw: 0, bank: 0 };
}
