// renderer/world/sea.ts — 海上宽屏渲染与舰队平滑插值
import { FleetFlag, GameConst, SeaFlag2, Weather, PortRegion, DiscoveryFlag, ShipFlag } from "../../model/flags.ts";
import { WorldConst, fleetByRef, fleetShipSlot, getSeaEnv } from "../../model/world_helpers.ts";
import { ISO_ENABLED, ISO_Y_SCALE, logicalToIso, isoToLogical } from "../../platform/iso.ts";
import { VIEW_W, VIEW_H } from "../../platform/view.ts";
import type { Screen } from "../screen.ts";
import type { FleetView, WorldModel } from "../../model/schema_views.ts";
import type { SeaScene } from "../../scenes/sea.ts";
import { getSharedStageRenderer } from "../stage_gl.ts";
import { renderSeaDiorama3D, type SeaDioramaNpc } from "../stage_3d/sea_diorama.ts";
import type { StageSprite } from "../stage_gl/types.ts";
import { seaChunkWmRefBox, seaChunkCache, seaChunkTmpBox, seaVisBiasSceneBox, seaVisClampBias, seaChunkDiscSigBox, seaBufKeyBox, seaBufCacheBox, lastSeaReadyBox, seaWaitStartMsBox, drawFloatingHud, getWideStageCtx, wideStageCanvasBox } from "./stage.ts";
import { wrapMod, clamp, wrapSignedDelta, nowMs, TILE, resolveGlTex, portModeFromTime, calcFadeFactor, evictUploadedGlImages, drawSheetTileDirect, applyAtmosphereTint } from "./tiles.ts";
import { SEA_WORLD_W, SEA_WORLD_H, SEA_BUF_SIZE, SeaTile, SEA_CELL, SEA_CELL_COLS, SEA_PAGE_COLS, SEA_BUF_W, SEA_BUF_MAX_COL, SEA_BUF_MAX_ROW } from "../../data/sea_map.ts";

const curDriftBox = { x: 0, y: 0, vx: 0, vy: 0, lastMs: 0 };
const landmarkImages = new Map<number, HTMLImageElement | null>();
const missingLandmarks = new Set<number>();
const residenceAtlases = new Map<number, HTMLImageElement | null>();
const missingResidenceAtlases = new Set<number>();
// Regional style IDs follow the port order in port_layouts.json.
const PORT_STYLES = [0,0,2,0,2,2,0,0,0,0,0,0,0,0,0,0,0,0,2,2,2,2,2,0,0,2,0,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,3,3,3,3,3,3,3,3,3,3,3,3,3,3,3,3,3,3,3,3,3,3,3,3,3,3,3,3,3,3,2,2,2,2,2,2,2,2,2,6,6,6,3,6,3,3,3,3,3,3,6,3,4,4,4,4,5,5,3];
// Crops from port_layouts.json: residence, inn, item shop, tavern, market.
const MINOR_BUILDING_RECTS: ReadonlyArray<ReadonlyArray<readonly [number, number, number, number]>> = [[[688,1368,672,480], [8,784,768,576], [1368,1368,672,480], [2336,784,768,576], [784,784,768,576]], [[688,1368,672,480], [8,784,768,576], [1368,1368,672,480], [2336,784,768,576], [784,784,768,576]], [[688,1368,672,480], [8,784,768,576], [1368,1368,672,480], [2336,784,768,576], [784,784,768,576]], [[2920,688,672,480], [2528,8,768,576], [8,1272,672,480], [784,688,768,576], [3304,8,768,576]], [[2920,688,672,480], [2528,8,768,576], [8,1272,672,480], [784,688,768,576], [3304,8,768,576]], [[1464,592,672,480], [1656,8,768,576], [2144,592,672,480], [8,592,768,576], [2432,8,768,576]], [[2920,688,672,480], [2528,8,768,576], [8,1272,672,480], [784,688,768,576], [3304,8,768,576]]];

function loadedPortTiles(seaScene: SeaScene): Set<number> {
  const covered = new Set<number>();
  for (let id = 0; id < WorldConst.TOTAL_PORTS; id++) {
    const img = landmarkImages.get(id);
    if (!img?.complete || img.naturalWidth === 0) continue;
    const port = seaScene.st.model.port(id);
    if (!(port.region & PortRegion.DISCOVERED)) continue;
    for (let dy = 0; dy < 2; dy++) {
      for (let dx = 0; dx < 2; dx++) covered.add((port.y + dy) * SEA_WORLD_W + wrapMod(port.x + dx, SEA_WORLD_W));
    }
  }
  return covered;
}

function hideLegacyPortTile(tile: number, wx: number, wy: number, covered: Set<number>): number {
  return tile >= SeaTile.PORT_MIN && tile < SeaTile.SITE_MIN && covered.has(wy * SEA_WORLD_W + wrapMod(wx, SEA_WORLD_W))
    ? SeaTile.PLAIN_TEMPERATE
    : tile;
}

function drawPortLandmarks(ctx: CanvasRenderingContext2D, seaScene: SeaScene, baseWX: number, baseWY: number, offX: number, offY: number, vw: number, vh: number): void {
  const ports = seaScene.st.model;
  for (let id = 0; id < WorldConst.TOTAL_PORTS; id++) {
    const port = ports.port(id);
    if (!(port.region & PortRegion.DISCOVERED)) continue;
    const px = wrapSignedDelta(port.x - baseWX, SEA_WORLD_W) * TILE - offX + TILE;
    const py = (port.y - baseWY) * TILE - offY + TILE;
    const anchor = ISO_ENABLED ? logicalToIso(px, py, vw, vh) : { x: px, y: py };
    if (anchor.x < -110 || anchor.x > vw + 110 || anchor.y < -110 || anchor.y > vh + 110) continue;
    if (!landmarkImages.has(id) && !missingLandmarks.has(id)) {
      const img = new Image();
      landmarkImages.set(id, null);
      img.onload = () => landmarkImages.set(id, img);
      img.onerror = () => { landmarkImages.delete(id); missingLandmarks.add(id); };
      img.src = `${seaScene.c.art?.baseUrl}/port_landmarks/port_${String(id).padStart(3, "0")}.png`;
    }
    const img = landmarkImages.get(id);
    if (!img?.complete || img.naturalWidth === 0) continue;
    const style = PORT_STYLES[id] ?? 0;
    if (!residenceAtlases.has(style) && !missingResidenceAtlases.has(style)) {
      const atlas = new Image();
      residenceAtlases.set(style, null);
      atlas.onload = () => residenceAtlases.set(style, atlas);
      atlas.onerror = () => { residenceAtlases.delete(style); missingResidenceAtlases.add(style); };
      atlas.src = `${seaScene.c.art?.baseUrl}/buildings/bld_style_${style}.png`;
    }
    const atlas = residenceAtlases.get(style);
    let seed = Math.imul(id + 1, 0x9e3779b1);
    const random = () => { seed ^= seed << 13; seed ^= seed >>> 17; seed ^= seed << 5; return (seed >>> 0) / 4294967296; };
    const centerX = anchor.x + (random() - 0.5) * 10;
    const centerY = anchor.y + (random() - 0.5) * 6 + 8;
    const objects: { x: number; y: number; w: number; h: number; main: boolean; sprite: number; flip: boolean }[] = [
      { x: centerX, y: centerY, w: 76, h: 76, main: true, sprite: 0, flip: false },
    ];
    // Keep the ground contact within land tiles, including at diagonal coasts.
    const onLand = (x: number, y: number, width: number): boolean => {
      for (const ox of [-width * 0.28, 0, width * 0.28]) {
        const logical = ISO_ENABLED ? isoToLogical(x + ox, y, vw, vh) : { x: x + ox, y };
        const wx = baseWX + (logical.x + offX) / TILE - 1;
        const wy = baseWY + (logical.y + offY) / TILE - 1;
        if (!isGlobalSeaTileLand(seaScene, Math.floor(wx), Math.floor(wy))) return false;
      }
      return true;
    };
    const economy = ports.portEconomy(id);
    const major = Math.max(economy.commerce, economy.industry) >= 500;
    const count = (major ? 9 : 5) + Math.floor(random() * (major ? 4 : 3));
    const spriteOffset = Math.floor(random() * MINOR_BUILDING_RECTS[style].length);
    const angleOffset = random() * Math.PI * 2;
    for (let i = 0; i < 100 && objects.length - 1 < count; i++) {
      const angle = angleOffset + i * 2.399963229728653 + (random() - 0.5) * 0.4;
      const radius = 38 + Math.sqrt(random()) * 52;
      const width = 36 + Math.floor(random() * 23);
      const sprite = (spriteOffset + objects.length - 1) % MINOR_BUILDING_RECTS[style].length;
      const [, , sw, sh] = MINOR_BUILDING_RECTS[style][sprite];
      const height = width * (sh / sw);
      const x = centerX + Math.cos(angle) * radius;
      const y = centerY + Math.sin(angle) * radius;
      if (!onLand(x, y, width)) continue;
      if (objects.some(other => Math.abs(x - other.x) < (width + other.w) * 0.35 && Math.abs(y - other.y) < (height + other.h) * 0.3)) continue;
      objects.push({ x, y, w: width, h: height, main: false, sprite, flip: random() < 0.5 });
    }
    objects.sort((a, b) => a.y - b.y);
    ctx.imageSmoothingEnabled = true;
    ctx.imageSmoothingQuality = "high";
    for (const object of objects) {
      if (object.main) ctx.drawImage(img, object.x - object.w / 2, object.y - object.h, object.w, object.h);
      else if (atlas?.complete && atlas.naturalWidth > 0) {
        const [sx, sy, sw, sh] = MINOR_BUILDING_RECTS[style][object.sprite];
        ctx.save();
        if (object.flip) {
          ctx.translate(object.x * 2, 0);
          ctx.scale(-1, 1);
        }
        ctx.drawImage(atlas, sx, sy, sw, sh, object.x - object.w / 2, object.y - object.h, object.w, object.h);
        ctx.restore();
      }
    }
  }
}

function evalSmoothOceanDrift(m: WorldModel, tNow: number, paused: boolean): [number, number] {
  const { curDir, curStr } = getSeaEnv(m);
  const mag = curStr > 0 && curDir < 8 ? Math.min(1, curStr / 5) : 0;
  const ang = ((curDir & 7) * Math.PI) / 4;
  const tvx = Math.sin(ang) * mag;
  const tvy = -Math.cos(ang) * mag;
  const dt = curDriftBox.lastMs > 0 ? Math.min(0.1, Math.max(0, (tNow - curDriftBox.lastMs) * 0.001)) : 0;
  curDriftBox.lastMs = tNow;
  if (!paused && dt > 0) {
    const a = Math.min(1, dt * 1.6);
    curDriftBox.vx += (tvx - curDriftBox.vx) * a;
    curDriftBox.vy += (tvy - curDriftBox.vy) * a;
    curDriftBox.x = (curDriftBox.x + curDriftBox.vx * dt * 42) % 69120;
    curDriftBox.y = (curDriftBox.y + curDriftBox.vy * dt * 42) % 69120;
  }
  return [curDriftBox.x, curDriftBox.y];
}

const seaDiscSigCache = { st: null as unknown, key: "", sig: -1, frame: 0 };

function calcSeaDiscoverySig(m: WorldModel): number {
  let sig = 0;
  for (let p = 0; p < WorldConst.TOTAL_PORTS; p++) {
    if (m.port(p).region & PortRegion.DISCOVERED) sig++;
  }
  for (let d = 0; d < WorldConst.TOTAL_DISCOVERIES; d++) {
    if (m.discovery(d).flags & DiscoveryFlag.SEEN_AT_SEA) sig += 256;
  }
  return sig;
}

function getGlobalSeaTile(seaScene: SeaScene, wx: number, wy: number): number {
  if (wy < 0 || wy >= SEA_WORLD_H) return 0;
  const gwx = ((wx % SEA_WORLD_W) + SEA_WORLD_W) % SEA_WORLD_W;
  const wcol = Math.floor(gwx / SEA_CELL);
  const wrow = Math.floor(wy / SEA_CELL);
  const wm = seaScene.wm;
  if (!wm?.decode) return 0;
  if (seaChunkWmRefBox.v !== wm) {
    seaChunkCache.clear();
    seaChunkWmRefBox.v = wm;
  }
  const key = wrow * SEA_CELL_COLS + wcol;
  let chunk = seaChunkCache.get(key);
  if (!chunk) {
    seaChunkTmpBox.v ??= new Uint8Array(SEA_BUF_SIZE);
    const itIdx = Math.floor(wcol / SEA_PAGE_COLS);
    const lc = wcol % SEA_PAGE_COLS;
    let c = lc - 1, ox = SEA_CELL;
    if (c < 0) { c = 0; ox = 0; } else if (c > SEA_BUF_MAX_COL) { c = SEA_BUF_MAX_COL; ox = 2 * SEA_CELL; }
    let r = wrow - 1, oy = SEA_CELL;
    if (r < 0) { r = 0; oy = 0; } else if (r > SEA_BUF_MAX_ROW) { r = SEA_BUF_MAX_ROW; oy = 2 * SEA_CELL; }
    wm.decode(seaScene.st, itIdx, SEA_PAGE_COLS * r + c, seaChunkTmpBox.v);
    chunk = new Uint8Array(SEA_CELL * SEA_CELL);
    for (let rr = 0; rr < SEA_CELL; rr++) {
      const srcOff = SEA_BUF_W * (oy + rr) + ox;
      chunk.set(seaChunkTmpBox.v.subarray(srcOff, srcOff + SEA_CELL), rr * SEA_CELL);
    }
    if (seaChunkCache.size > 400) {
      const firstKey = seaChunkCache.keys().next().value;
      if (firstKey !== undefined) seaChunkCache.delete(firstKey);
    }
    seaChunkCache.set(key, chunk);
  }
  return chunk[(wy % 24) * 24 + (gwx % 24)];
}

function isGlobalSeaTileLand(seaScene: SeaScene, wx: number, wy: number): boolean {
  if (wy < 0 || wy >= SEA_WORLD_H) return true;
  if (typeof seaScene?.wm?.decode === "function") {
    return getGlobalSeaTile(seaScene, wx, wy) >= SeaTile.LAND_MIN;
  }
  return false;
}

function isFootprint2x2Water(seaScene: SeaScene, bx: number, by: number): boolean {
  return !isGlobalSeaTileLand(seaScene, bx, by)
    && !isGlobalSeaTileLand(seaScene, bx + 1, by)
    && !isGlobalSeaTileLand(seaScene, bx, by + 1)
    && !isGlobalSeaTileLand(seaScene, bx + 1, by + 1);
}

function clampVisualSeaFootprint(
  seaScene: SeaScene,
  wx: number,
  wy: number,
  preferClampAxis: "x" | "y" | null = null,
): [number, number] {
  if (!seaScene?.wm?.decode) return [wrapMod(wx, SEA_WORLD_W), clamp(wy, 0, SEA_WORLD_H - 1)];
  const nwx = wrapMod(wx, SEA_WORLD_W);
  const nwy = clamp(wy, 0, SEA_WORLD_H - 1);
  const bx = Math.floor(nwx);
  const by = Math.floor(nwy);
  const fx = nwx - bx;
  const fy = nwy - by;
  const clampInCell = (
    cx: number,
    cy: number,
    cfx: number,
    cfy: number,
    pref: "x" | "y" | null,
  ): [number, number] => {
    let xOff = cfx;
    let yOff = cfy;
    if (xOff > 0 && (isGlobalSeaTileLand(seaScene, cx + 2, cy) || isGlobalSeaTileLand(seaScene, cx + 2, cy + 1))) {
      xOff = 0;
    }
    if (yOff > 0 && (isGlobalSeaTileLand(seaScene, cx, cy + 2) || isGlobalSeaTileLand(seaScene, cx + 1, cy + 2))) {
      yOff = 0;
    }
    if (xOff > 0 && yOff > 0 && isGlobalSeaTileLand(seaScene, cx + 2, cy + 2)) {
      if (pref === "y") yOff = 0;
      else if (pref === "x") xOff = 0;
      else if (xOff >= yOff) yOff = 0;
      else xOff = 0;
    }
    return [wrapMod(cx + xOff, SEA_WORLD_W), clamp(cy + yOff, 0, SEA_WORLD_H - 1)];
  };
  if (isFootprint2x2Water(seaScene, bx, by)) {
    return clampInCell(bx, by, fx, fy, preferClampAxis);
  }
  const neighbors: [number, number][] = [
    [wrapMod(bx - 1, SEA_WORLD_W), by],
    [wrapMod(bx + 1, SEA_WORLD_W), by],
    [bx, by - 1],
    [bx, by + 1],
  ];
  let bestPos: [number, number] | null = null;
  let bestDist = Infinity;
  for (const [nx, ny] of neighbors) {
    if (ny < 0 || ny >= SEA_WORLD_H - 1 || !isFootprint2x2Water(seaScene, nx, ny)) continue;
    const cfx = clamp(wrapSignedDelta(nwx - nx, SEA_WORLD_W), 0, 0.999);
    const cfy = clamp(nwy - ny, 0, 0.999);
    const [px, py] = clampInCell(nx, ny, cfx, cfy, null);
    const dist = Math.hypot(wrapSignedDelta(px - nwx, SEA_WORLD_W), py - nwy);
    if (dist < bestDist) {
      bestDist = dist;
      bestPos = [px, py];
    }
  }
  return bestPos ?? clampInCell(bx, by, fx, fy, preferClampAxis);
}

function exactFleetPos(seaScene: SeaScene, fl: FleetView): [number, number] {
  const subX = clamp(fl.subX / 60, -0.99, 0.99);
  const subY = clamp(fl.subY / 60, -0.99, 0.99);
  const bx = Math.trunc(seaScene.wx(fl.ref));
  const by = Math.trunc(seaScene.wy(fl.ref));
  let cx = subX;
  let cy = subY;
  if (cx > 0 && (isGlobalSeaTileLand(seaScene, bx + 2, by) || isGlobalSeaTileLand(seaScene, bx + 2, by + 1))) cx = 0;
  else if (cx < 0 && (isGlobalSeaTileLand(seaScene, bx - 1, by) || isGlobalSeaTileLand(seaScene, bx - 1, by + 1))) cx = 0;
  if (cy > 0 && (isGlobalSeaTileLand(seaScene, bx, by + 2) || isGlobalSeaTileLand(seaScene, bx + 1, by + 2))) cy = 0;
  else if (cy < 0 && (isGlobalSeaTileLand(seaScene, bx, by - 1) || isGlobalSeaTileLand(seaScene, bx + 1, by - 1))) cy = 0;
  if (cx !== 0 && cy !== 0) {
    const diagX = cx > 0 ? bx + 2 : bx - 1;
    const diagY = cy > 0 ? by + 2 : by - 1;
    if (isGlobalSeaTileLand(seaScene, diagX, diagY)) {
      if (Math.abs(cx) >= Math.abs(cy)) cy = 0;
      else cx = 0;
    }
  }
  const wx = wrapMod(bx + cx, SEA_WORLD_W);
  const wy = clamp(by + cy, 0, SEA_WORLD_H - 1);
  return clampVisualSeaFootprint(seaScene, wx, wy);
}

function evalSeaFleetRawInterp(
  seaScene: SeaScene,
  fl: FleetView,
  alpha: number,
): { pos: [number, number]; steppedOk: boolean; stepDist: number } {
  const interp = seaScene._seaInterp;
  const rawPrev = interp?.rawPrev?.get(fl.ref) as [number, number] | undefined;
  const rawCurr = interp?.rawCurr?.get(fl.ref) as [number, number] | undefined;
  if (rawPrev && rawCurr) {
    const dx = wrapSignedDelta(rawCurr[0] - rawPrev[0], SEA_WORLD_W);
    const dy = rawCurr[1] - rawPrev[1];
    const dist = Math.hypot(dx, dy);
    if (dist <= 2.5) {
      return {
        pos: [wrapMod(rawPrev[0] + dx * alpha, SEA_WORLD_W), clamp(rawPrev[1] + dy * alpha, 0, SEA_WORLD_H - 1)],
        steppedOk: true,
        stepDist: dist,
      };
    }
    return { pos: [rawCurr[0], rawCurr[1]], steppedOk: false, stepDist: 0 };
  }
  const prev = interp?.prev?.get(fl.ref) as [number, number] | undefined;
  const curr = interp?.curr?.get(fl.ref) as [number, number] | undefined;
  if (prev && curr) {
    const dx = wrapSignedDelta(curr[0] - prev[0], SEA_WORLD_W);
    const dy = curr[1] - prev[1];
    const dist = Math.hypot(dx, dy);
    if (dist <= 2.5) {
      return {
        pos: [wrapMod(prev[0] + dx * alpha, SEA_WORLD_W), clamp(prev[1] + dy * alpha, 0, SEA_WORLD_H - 1)],
        steppedOk: true,
        stepDist: dist,
      };
    }
    return { pos: [curr[0], curr[1]], steppedOk: false, stepDist: 0 };
  }
  return { pos: exactFleetPos(seaScene, fl), steppedOk: false, stepDist: 0 };
}

/** 依据原始亚格插值轨迹并叠加单向平滑海岸避让偏移，消除绕离陆地边角时的视觉回弹卡顿 */
export function evalSmoothSeaFleetPos(
  seaScene: SeaScene,
  fl: FleetView,
  alpha: number,
  tNow: number,
  speedScale = 1,
): [number, number] {
  const contPos = typeof seaScene.getContinuousFleetPos === "function"
    ? seaScene.getContinuousFleetPos(fl)
    : null;
  if (contPos) return contPos;
  if (seaVisBiasSceneBox.v !== seaScene) {
    seaVisClampBias.clear();
    seaVisBiasSceneBox.v = seaScene;
  }
  const { pos: rawPos, steppedOk, stepDist } = evalSeaFleetRawInterp(seaScene, fl, alpha);
  const [tgtX, tgtY] = clampVisualSeaFootprint(seaScene, rawPos[0], rawPos[1]);
  const prevBias = seaVisClampBias.get(fl.ref);
  const jumpDist = prevBias
    ? Math.hypot(wrapSignedDelta(rawPos[0] - prevBias.lastRawX, SEA_WORLD_W), rawPos[1] - prevBias.lastRawY)
    : 0;
  let candDx = 0;
  let candDy = 0;
  let hadPrev = false;
  if (steppedOk && prevBias && tNow >= prevBias.lastMs && jumpDist <= 2.5) {
    hadPrev = true;
    const dtSec = Math.max(0, Math.min(0.05, (tNow - prevBias.lastMs) / 1000));
    const dtEff = dtSec * Math.max(0.5, speedScale);
    const stepMs = Math.max(50, seaScene._seaInterp?.stepMs || 200);
    const rawSpeed = stepDist / (stepMs / 1000);
    const maxBiasVel = rawSpeed > 1e-4 ? Math.max(0.05, rawSpeed * 0.65) : 0.2;
    const shrinkBias = (val: number): number => {
      const absVal = Math.abs(val);
      if (absVal < 1e-3) return 0;
      const expStep = absVal * (1 - Math.exp(-5.0 * dtEff));
      const step = Math.min(expStep, maxBiasVel * dtEff);
      return absVal <= step + 1e-3 ? 0 : val - Math.sign(val) * step;
    };
    const baseCx = shrinkBias(prevBias.cx);
    const baseCy = shrinkBias(prevBias.cy);
    const prevVisDx = wrapSignedDelta(prevBias.visX - rawPos[0], SEA_WORLD_W);
    const prevVisDy = prevBias.visY - rawPos[1];
    candDx = baseCx < 0 ? Math.max(baseCx, Math.min(0, prevVisDx)) : baseCx > 0 ? Math.min(baseCx, Math.max(0, prevVisDx)) : 0;
    candDy = baseCy < 0 ? Math.max(baseCy, Math.min(0, prevVisDy)) : baseCy > 0 ? Math.min(baseCy, Math.max(0, prevVisDy)) : 0;
  }
  const candX = wrapMod(rawPos[0] + candDx, SEA_WORLD_W);
  const candY = clamp(rawPos[1] + candDy, 0, SEA_WORLD_H - 1);
  // 仅在同一格对角陆角处沿用上帧受限轴，避免跨入海峡等狭道后仍被旧轴向锁死在入口外
  let preferAxis: "x" | "y" | null = null;
  if (hadPrev && prevBias && Math.floor(candX) === Math.floor(rawPos[0]) && Math.floor(candY) === Math.floor(rawPos[1])) {
    if (prevBias.cy !== 0 && prevBias.cx === 0) preferAxis = "y";
    else if (prevBias.cx !== 0 && prevBias.cy === 0) preferAxis = "x";
  }
  let [safeX, safeY] = clampVisualSeaFootprint(seaScene, candX, candY, preferAxis);
  // 海岸偏移只可能发生在单格亚格范围 (<=1.0)；若跨入海峡等窄通道被对岸挡住导致滞后 >1.05 格或双轴停滞，切回合法通道轴
  if (hadPrev && prevBias) {
    const lagX = Math.abs(wrapSignedDelta(safeX - tgtX, SEA_WORLD_W));
    const lagY = Math.abs(safeY - tgtY);
    const wantMoveX = Math.abs(wrapSignedDelta(tgtX - prevBias.visX, SEA_WORLD_W)) > 0.02;
    const wantMoveY = Math.abs(tgtY - prevBias.visY) > 0.02;
    const stallX = Math.abs(wrapSignedDelta(safeX - prevBias.visX, SEA_WORLD_W)) < 1e-4;
    const stallY = Math.abs(safeY - prevBias.visY) < 1e-4;
    if (lagX > 1.25 || lagY > 1.25 || (wantMoveX && stallX && (!wantMoveY || stallY))) {
      [safeX, safeY] = clampVisualSeaFootprint(seaScene, candX, tgtY);
      if (Math.abs(wrapSignedDelta(safeX - tgtX, SEA_WORLD_W)) > 1.25) {
        [safeX, safeY] = clampVisualSeaFootprint(seaScene, tgtX, candY);
      }
      if (
        Math.abs(wrapSignedDelta(safeX - tgtX, SEA_WORLD_W)) > 1.25 ||
        Math.abs(safeY - tgtY) > 1.25
      ) {
        safeX = tgtX;
        safeY = tgtY;
      }
    }
  }
  const effCx = wrapSignedDelta(safeX - rawPos[0], SEA_WORLD_W);
  const effCy = safeY - rawPos[1];
  seaVisClampBias.set(fl.ref, {
    cx: Math.abs(effCx) < 1e-3 ? 0 : effCx,
    cy: Math.abs(effCy) < 1e-3 ? 0 : effCy,
    visX: safeX,
    visY: safeY,
    lastMs: tNow,
    lastRawX: rawPos[0],
    lastRawY: rawPos[1],
  });
  return [safeX, safeY];
}

/** 16:9 全球无缝海面渲染器（结合固定步长前后快照插值与 WebGL2 亚像素浮点镜头） */
export function renderWideSea(ctx: CanvasRenderingContext2D, scr: Screen, seaScene: SeaScene) {
  const art = seaScene.c.art;
  if (!art || !seaScene.wm) return;

  // 若新发现港口或发现物则自动失效海域块缓存，确保海面立即显示新发现的港口与遗迹
  const m = seaScene.st.model;
  const F = seaScene.fleet;
  const heroFl = fleetByRef(m, F);
  const discCacheKey = `${m.globals.daysAtSea}|${seaScene.c?.rt?.time ?? m.globals.time}|${heroFl.x}|${heroFl.y}|${m.globals.discoveryId ?? -1}`;
  seaDiscSigCache.frame = (seaDiscSigCache.frame + 1) % 12;
  if (
    seaDiscSigCache.st !== seaScene.st ||
    seaDiscSigCache.key !== discCacheKey ||
    seaDiscSigCache.frame === 0 ||
    seaDiscSigCache.sig < 0
  ) {
    seaDiscSigCache.st = seaScene.st;
    seaDiscSigCache.key = discCacheKey;
    seaDiscSigCache.sig = calcSeaDiscoverySig(m);
  }
  const discSig = seaDiscSigCache.sig;
  if (discSig !== seaChunkDiscSigBox.v) {
    seaChunkCache.clear();
    seaChunkDiscSigBox.v = discSig;
    seaBufKeyBox.v = "";
  }

  const WORLD_W = SEA_WORLD_W;

  const sys = seaScene.c?.sys;
  const tNow = sys?._frameDriverActive && typeof sys.lastFrameMs === "number" ? sys.lastFrameMs : nowMs();
  const paused = (seaScene.c?.sys?.timeScale ?? 1) === 0;
  const heroStopped = paused || !!(m.globals.seaFlags2 & SeaFlag2.STOPPED) || heroFl.dir === 8;
  const stepAlpha = typeof seaScene.getSeaInterpAlpha === "function" ? seaScene.getSeaInterpAlpha(tNow) : 1;

  const speedScale = Math.max(0, sys?.timeScale ?? 1);
  const [heroVisWX, heroVisWY] = evalSmoothSeaFleetPos(seaScene, heroFl, stepAlpha, tNow, speedScale);
  const heroSmooth = { wx: heroVisWX, wy: heroVisWY };

  const vw = scr?.viewW || VIEW_W;
  const vh = scr?.viewH || VIEW_H;
  const viewColsF = vw / TILE;
  const viewRowsF = vh / TILE;
  const maxCamWY = Math.max(0, SEA_WORLD_H - viewRowsF);
  const camWX = wrapMod(heroSmooth.wx - (viewColsF / 2 - 1), WORLD_W);
  const camWY = clamp(heroSmooth.wy - (viewRowsF / 2 - 1), 0, maxCamWY);

  // WebGL2 路径采用亚像素浮点镜头彻底消除 1px 阶梯抖动；2D Canvas 降级路径保留整像素对齐
  const baseWX = wrapMod(Math.floor(camWX), WORLD_W);
  const baseWY = clamp(Math.floor(camWY), 0, Math.max(0, SEA_WORLD_H - 1));
  const offPxXF = wrapMod(camWX - baseWX, WORLD_W) * TILE;
  const offPxYF = (camWY - baseWY) * TILE;
  const offPxXInt = Math.round(offPxXF);
  const offPxYInt = Math.round(offPxYF);
  const viewCols = Math.ceil((vw + offPxXF) / TILE) + 1;
  const viewRows = Math.ceil((vh + offPxYF) / TILE) + 1;

  scr._wideSeaCam = {
    camX: offPxXF / TILE,
    camY: offPxYF / TILE,
    baseWX,
    baseWY,
    tile: TILE,
    viewW: vw,
    viewH: vh,
    worldViewX: seaScene.worldViewX,
    worldViewY: seaScene.worldViewY,
    worldW: WORLD_W,
    worldH: SEA_WORLD_H,
    viewCols,
    viewRows,
  };

  const w = m.globals.weather & Weather.KIND_MASK;
  const heroId = m.globals.hero;

  const visibleSprites: StageSprite[] = [];
  let heroScreenX = vw * 0.5;
  let heroScreenY = vh * 0.5;

  // 平滑船体转向状态：直接驱动 sea_ships.png 全 16 角度 3D 等距转盘（col 0=N, 2=NE, 4=E, 6=SE, 8=S, 10=SW, 12=W, 14=NW）
  // 严格对齐 web/src/platform/iso.ts logicalToIso 屏幕移动矢量，零纸片压扁，带沉稳木船舵感与浪涌节奏
  const turnMap = ((seaScene as any)._shipTurnMap ??= new Map<number, { ang: number; lastMs: number }>()) as Map<number, { ang: number; lastMs: number }>;
  const wrapAngle = (a: number): number => {
    let r = a;
    while (r > Math.PI) r -= Math.PI * 2;
    while (r < -Math.PI) r += Math.PI * 2;
    return r;
  };
  const smoothShipHeading = (ref: number, targetDir8: number, now: number): { visAng: number; turnCol: number } => {
    const targetAng = (targetDir8 & 7) * (Math.PI / 4);
    const prev = turnMap.get(ref);
    if (!prev || now - prev.lastMs > 500) {
      turnMap.set(ref, { ang: targetAng, lastMs: now });
      const turnCol = (Math.round(targetAng / (Math.PI / 8)) % 16 + 16) % 16;
      return { visAng: targetAng, turnCol };
    }
    const dtSec = Math.min(0.05, Math.max(0.001, (now - prev.lastMs) / 1000));
    const diff = wrapAngle(targetAng - prev.ang);
    // 沉稳木船舵感：按当前偏角成比例回正（有启动重量与入位落定），且限制峰值角速度避免瞬间跳帧
    const maxRate = 3.8;
    const minRate = 1.6;
    const rate = Math.min(maxRate, Math.max(minRate, Math.abs(diff) * 4.2));
    const maxStep = rate * dtSec;
    const step = Math.abs(diff) <= maxStep ? diff : Math.sign(diff) * maxStep;
    const nextAng = prev.ang + step;
    turnMap.set(ref, { ang: nextAng, lastMs: now });
    // 16 向等距转盘严格一一对应 logical yaw：col 0=N, 2=NE, 4=E, 6=SE, 8=S, 10=SW, 12=W, 14=NW
    const turnCol = (Math.round(nextAng / (Math.PI / 8)) % 16 + 16) % 16;
    return { visAng: nextAng, turnCol };
  };

  const pushFleetSprite = (fl: FleetView, k: number, isHero: boolean) => {
    let pos: { wx: number; wy: number };
    if (isHero) {
      pos = heroSmooth;
    } else {
      const [wx, wy] = evalSmoothSeaFleetPos(seaScene, fl, stepAlpha, tNow, speedScale);
      pos = { wx, wy };
    }
    const fx = wrapSignedDelta(pos.wx - baseWX, WORLD_W);
    const fy = pos.wy - baseWY;
    if (!ISO_ENABLED && (fx < -2 || fx > viewCols + 1 || fy < -2 || fy > viewRows + 1)) return;
    const sx = fx * TILE - offPxXF;
    const sy = fy * TILE - offPxYF;
    const anchor = ISO_ENABLED ? logicalToIso(sx + TILE, sy + TILE * 2, vw, vh) : { x: sx + TILE, y: sy + TILE * 2 };
    if (anchor.x < -128 || anchor.x > vw + 128 || anchor.y < -128 || anchor.y > vh + 128) return;
    let isLarge = false;
    if (isHero) {
      let i = 0;
      while (i < GameConst.FLEET_SHIPS && m.crewSlot(i).captain !== heroId) i++;
      const shipId = fleetShipSlot(fl, i).ship;
      isLarge = (m.ship(shipId).flags & ShipFlag.LARGE) !== 0;
      const heroPoint = ISO_ENABLED ? logicalToIso(sx + TILE, sy + TILE * 1.3, vw, vh) : { x: sx + TILE, y: sy + TILE * 1.3 };
      heroScreenX = heroPoint.x;
      heroScreenY = heroPoint.y;
    } else {
      const shipId = fleetShipSlot(fl, 0).ship;
      isLarge = (m.ship(shipId).flags & ShipFlag.LARGE) !== 0;
    }
    const { visAng, turnCol } = smoothShipHeading(fl.ref, fl.dir & 7, tNow);
    const shipRow = (isHero ? 0 : 2) + (isLarge ? 1 : 0);
    const idx = shipRow * 16 + turnCol;
    const baseSz = Math.round(TILE * 2);
    const sw = baseSz;
    const sh = baseSz;
    // 1993 航海浪涌节奏感：航行时呈轻快的推进起伏，停泊时转为柔和波浪摇曳
    const isMoving = isHero ? !heroStopped : !paused && fl.dir < 8;
    const surgeBeat = isMoving
      ? Math.sin(tNow * 0.0062 + k * 1.1) * 1.8 + Math.sin(tNow * 0.0124 + k * 0.7) * 0.45
      : Math.sin(tNow * 0.0024 + k * 1.1) * 0.9;
    const dx = anchor.x - sw * 0.5;
    const dy = anchor.y - sh + surgeBeat;
    let wakeDir: [number, number] | undefined;
    // 补全主角舰队尾迹！所有移动中的船只都按实际等距航向绘制尾流
    if (isMoving && fl.dir < 8) {
      const logicalDir = [Math.sin(visAng), -Math.cos(visAng)];
      if (ISO_ENABLED) {
        const wdx = (logicalDir[0] - logicalDir[1]) * Math.SQRT1_2;
        const wdy = (logicalDir[0] + logicalDir[1]) * Math.SQRT1_2 * ISO_Y_SCALE;
        const length = Math.hypot(wdx, wdy);
        wakeDir = [wdx / length, wdy / length];
      } else wakeDir = [logicalDir[0], logicalDir[1]];
    }
    visibleSprites.push({ spriteIdx: idx, xPx: dx, yPx: dy, w: sw, h: sh, sortY: anchor.y, wakeDir });
  };

  if (w === 0 || w === 2) {
    for (let k = 0; k < WorldConst.TOTAL_FLEETS; k++) {
      const fl = m.fleet(k);
      if (fl.flags & FleetFlag.IN_PORT || !(fl.flags & FleetFlag.AT_SEA)) continue;
      const isHero = fl.ref === F;
      const rawWx = seaScene.wx(fl.ref);
      const rawWy = seaScene.wy(fl.ref);
      if (!isHero) {
        const rfx = wrapSignedDelta(rawWx - baseWX, WORLD_W);
        const rfy = rawWy - baseWY;
        if (rfx < -5 || rfx > viewCols + 4 || rfy < -5 || rfy > viewRows + 4) continue;
      }
      if (seaScene.landAt(rawWx, rawWy)) continue;
      pushFleetSprite(fl, k, isHero);
    }
  } else {
    pushFleetSprite(heroFl, 0, true);
  }

  // 优先走 WebGL2 全球实时洋面波光/大陆架浅水/山脉浮雕光影管线
  const glCandidate = getSharedStageRenderer();
  const glLive = glCandidate && glCandidate.isReady() ? glCandidate : null;
  if (glCandidate) {
    const seaMeta = art.sheet?.("seachip");
    const shipsMeta = art.sheet?.("sea_ships");
    const albS = resolveGlTex(glLive, art, "sea_alb", art.sheetUrl?.("seachip"));
    const nrmS = resolveGlTex(glLive, art, "sea_nrm", art.sheetNormalUrl?.("seachip"));
    const matS = resolveGlTex(glLive, art, "sea_mat", art.sheetMatUrl?.("seachip"));
    const shipsAlbS = resolveGlTex(glLive, art, "sea_chAlb", art.sheetUrl?.("sea_ships"));
    const shipsNrmS = resolveGlTex(glLive, art, "sea_chNrm", art.sheetNormalUrl?.("sea_ships"));
    if (glLive && seaMeta && shipsMeta && albS.ready && nrmS.ready && matS.ready && shipsAlbS.ready && shipsNrmS.ready) {
      const corners = ISO_ENABLED ? [[0, 0], [vw, 0], [0, vh], [vw, vh]].map(([x, y]) => isoToLogical(x, y, vw, vh)) : [{ x: 0, y: 0 }, { x: vw, y: vh }];
      const padLeft = ISO_ENABLED ? Math.ceil(Math.max(0, -Math.min(...corners.map(p => p.x))) / TILE) + 2 : 2;
      const padTop = ISO_ENABLED ? Math.ceil(Math.max(0, -Math.min(...corners.map(p => p.y))) / TILE) + 2 : 2;
      const padW = Math.max(viewCols + 4, Math.ceil(Math.max(...corners.map(p => p.x)) / TILE) + padLeft + 3);
      const padH = Math.max(viewRows + 4, Math.ceil(Math.max(...corners.map(p => p.y)) / TILE) + padTop + 3);
      const coveredPortTiles = loadedPortTiles(seaScene);
      const nextSeaBufKey = `${baseWX},${baseWY},${padLeft},${padTop},${padW},${padH},${discSig},${[...coveredPortTiles].join(",")}`;
      if (!seaBufCacheBox.v || seaBufCacheBox.v.length !== padW * padH) {
        seaBufCacheBox.v = new Uint8Array(padW * padH);
        seaBufKeyBox.v = "";
      }
      const seaBuf = seaBufCacheBox.v;
      if (seaBufKeyBox.v !== nextSeaBufKey) {
        seaBuf.fill(0);
        for (let r = 0; r < padH; r++) {
          const wy = baseWY - padTop + r;
          if (wy < 0 || wy >= SEA_WORLD_H) continue;
          const rowOff = r * padW;
          for (let c = 0; c < padW; c++) {
            const wx = baseWX - padLeft + c;
            seaBuf[rowOff + c] = hideLegacyPortTile(getGlobalSeaTile(seaScene, wx, wy), wx, wy, coveredPortTiles);
          }
        }
        seaBufKeyBox.v = nextSeaBufKey;
      }
      const seaTime = typeof seaScene.time === "number" ? seaScene.time : (m.globals.time ?? 30);
      const weatherMode = scr?.lightingMode || (w === 1 ? "night" : w === 3 ? "overcast" : portModeFromTime(seaTime));
      const { windDir, windStr } = getSeaEnv(m);
      const npcFleets: SeaDioramaNpc[] = [];
      for (let i = 0; i < WorldConst.TOTAL_FLEETS; i++) {
        const fl = m.fleet(i);
        if (fl.ref === F || (fl.flags & FleetFlag.IN_PORT) || !(fl.flags & FleetFlag.AT_SEA)) continue;
        const [nwx, nwy] = evalSmoothSeaFleetPos(seaScene, fl, stepAlpha, tNow, speedScale);
        const npcShipId = fleetShipSlot(fl, 0).ship;
        const npcShipType = m.ship(npcShipId).type ?? 0;
        npcFleets.push({
          id: i,
          wx: nwx,
          wy: nwy,
          dir: fl.dir ?? 0,
          isEnemy: false,
          shipType: npcShipType,
        });
      }
      const heroShipId = fleetShipSlot(heroFl, 0).ship;
      const heroShipType = m.ship(heroShipId).type ?? 0;
      if (renderSeaDiorama3D({
        model: m,
        heroWX: heroSmooth.wx,
        heroWY: heroSmooth.wy,
        heroDir: heroFl.dir ?? 8,
        heroStopped,
        heroShipType,
        windDir,
        windStr,
        timeMode: weatherMode as "day" | "dawn" | "dusk" | "night" | "storm" | "overcast",
        timeSec: tNow * 0.001,
        npcFleets,
        isLand: (wx, wy) => isGlobalSeaTileLand(seaScene, wx, wy),
      })) {
        drawFloatingHud(seaScene, true);
        return;
      }
      const { mode, fade } = calcFadeFactor(scr, weatherMode);
      let heroMoveDir: [number, number] = [0, 0];
      if (!heroStopped) {
        const interp = seaScene._seaInterp;
        const hp = (interp?.rawPrev?.get(F) ?? interp?.prev?.get(F)) as [number, number] | undefined;
        const hc = (interp?.rawCurr?.get(F) ?? interp?.curr?.get(F)) as [number, number] | undefined;
        const stepDx = hp && hc ? wrapSignedDelta(hc[0] - hp[0], WORLD_W) : 0;
        const stepDy = hp && hc ? hc[1] - hp[1] : 0;
        const mv = Math.hypot(stepDx, stepDy);
        if (mv > 1e-6) {
          heroMoveDir = [stepDx / mv, stepDy / mv];
        } else {
          // 原版 dir (0=北,1=东北,2=东,3=东南,4=南,5=西南,6=西,7=西北)
          const ang = ((heroFl.dir & 7) * Math.PI) / 4;
          heroMoveDir = [Math.sin(ang), -Math.cos(ang)];
        }
      }
      const oceanDrift = evalSmoothOceanDrift(m, tNow, paused);
      const portBeacons: Array<[number, number]> = [];
      const isPortTile = (t: number) => t >= 0x74 && t <= 0x7b;
      for (let r = 1; r < padH - 1; r++) {
        const rowOff = r * padW;
        for (let c = 1; c < padW - 1; c++) {
          const t = seaBuf[rowOff + c];
          if (isPortTile(t) && !isPortTile(seaBuf[rowOff + c - 1]) && !isPortTile(seaBuf[rowOff - padW + c])) {
            const bx = (c - padLeft + 1.0) * TILE - offPxXF;
            const by = (r - padTop + 0.48) * TILE - offPxYF;
            const beacon = ISO_ENABLED ? logicalToIso(bx, by, vw, vh) : { x: bx, y: by };
            if (beacon.x >= -48 && beacon.x <= vw + 48 && beacon.y >= -48 && beacon.y <= vh + 48) {
              portBeacons.push([beacon.x, beacon.y]);
            }
          }
        }
      }
      const baseRw = scr?.canvas?.width || vw;
      const baseRh = scr?.canvas?.height || vh;
      const glOut = glLive.render({
        vw,
        vh,
        rw: baseRw,
        rh: baseRh,
        mapBytes: seaBuf,
        mapW: padW,
        mapH: padH,
        camPxX: offPxXF + padLeft * TILE,
        camPxY: offPxYF + padTop * TILE,
        tilePx: TILE,
        timeSec: tNow * 0.001,
        mode,
        fade,
        heroScreenX,
        heroScreenY,
        albSheet: albS.img,
        nrmSheet: nrmS.img,
        matSheet: matS.img,
        charsAlb: shipsAlbS.img,
        charsNrm: shipsNrmS.img,
        sheetCols: seaMeta.cols,
        sheetRows: seaMeta.rows,
        charsCols: shipsMeta.cols,
        charsRows: shipsMeta.rows,
        sprites: visibleSprites,
        sceneKind: "sea",
        worldOriginPx: [camWX * TILE, camWY * TILE],
        stormMix: w === 1 ? 1.0 : w === 2 ? 0.35 : 0.0,
        heroMoveDir,
        oceanDrift,
        oceanVel: [curDriftBox.vx, curDriftBox.vy],
        portBeacons,
        imgUrls: {
          alb: albS.url,
          nrm: nrmS.url,
          mat: matS.url,
          chAlb: shipsAlbS.url,
          chNrm: shipsNrmS.url,
        },
      });
      if (glOut && glLive.isReady()) {
        lastSeaReadyBox.v = true;
        seaWaitStartMsBox.v = 0;
        evictUploadedGlImages(art, [albS, nrmS, matS, shipsAlbS, shipsNrmS]);
        if (landmarkImages.size > 0 || !scr?.presentGlCanvas?.(glOut)) {
          ctx.imageSmoothingEnabled = glOut.width !== baseRw || glOut.height !== baseRh;
          ctx.imageSmoothingQuality = "high";
          ctx.drawImage(glOut, 0, 0, glOut.width, glOut.height, 0, 0, vw, vh);
          drawPortLandmarks(ctx, seaScene, baseWX, baseWY, offPxXF, offPxYF, vw, vh);
        } else {
          drawPortLandmarks(ctx, seaScene, baseWX, baseWY, offPxXF, offPxYF, vw, vh);
        }
        drawFloatingHud(seaScene, true);
        return;
      }
    }
    if (!seaWaitStartMsBox.v) seaWaitStartMsBox.v = tNow;
    if (tNow - seaWaitStartMsBox.v < 1500) {
      if (!lastSeaReadyBox.v) {
        ctx.fillStyle = "#082040";
        ctx.fillRect(0, 0, vw, vh);
      } else {
        scr?.keepGlCanvas?.();
      }
      drawFloatingHud(seaScene, true);
      return;
    }
  } else {
    lastSeaReadyBox.v = false;
    seaWaitStartMsBox.v = 0;
  }

  const coveredPortTiles = loadedPortTiles(seaScene);
  const wctx = getWideStageCtx(ctx, vw, vh);
  wctx.fillStyle = "#082040";
  wctx.fillRect(0, 0, vw, vh);
  wctx.imageSmoothingEnabled = true;
  wctx.imageSmoothingQuality = "high";

  const fallbackCorners = ISO_ENABLED ? [[0, 0], [vw, 0], [0, vh], [vw, vh]].map(([x, y]) => isoToLogical(x, y, vw, vh)) : [{ x: 0, y: 0 }, { x: vw, y: vh }];
  const minR = Math.floor(Math.min(...fallbackCorners.map(p => p.y)) / TILE) - 1;
  const maxR = Math.ceil(Math.max(...fallbackCorners.map(p => p.y)) / TILE) + 1;
  const minC = Math.floor(Math.min(...fallbackCorners.map(p => p.x)) / TILE) - 1;
  const maxC = Math.ceil(Math.max(...fallbackCorners.map(p => p.x)) / TILE) + 1;
  wctx.save();
  if (ISO_ENABLED) {
    const a = Math.SQRT1_2;
    wctx.translate(vw * 0.5, vh * 0.5);
    wctx.transform(a, a * ISO_Y_SCALE, -a, a * ISO_Y_SCALE, 0, 0);
    wctx.translate(-vw * 0.5, -vh * 0.5);
  }
  for (let r = minR; r <= maxR; r++) {
    const wy = baseWY + r;
    if (wy < 0 || wy >= SEA_WORLD_H) continue;
    const dy = r * TILE - offPxYInt;
    for (let c = minC; c <= maxC; c++) {
      const wx = baseWX + c;
      const t = hideLegacyPortTile(getGlobalSeaTile(seaScene, wx, wy), wx, wy, coveredPortTiles);
      drawSheetTileDirect(wctx, art, "seachip", t, c * TILE - offPxXInt, dy, TILE, TILE, scr, true);
    }
  }

  wctx.restore();
  for (const sp of visibleSprites) {
    drawSheetTileDirect(wctx, art, "sea_ships", sp.spriteIdx, Math.round(sp.xPx), Math.round(sp.yPx), sp.w, sp.h, scr, false);
  }
  drawPortLandmarks(wctx, seaScene, baseWX, baseWY, offPxXInt, offPxYInt, vw, vh);
  applyAtmosphereTint(wctx, scr, vw, vh);

  if (wideStageCanvasBox.v && wctx !== ctx) {
    ctx.imageSmoothingEnabled = false;
    ctx.drawImage(wideStageCanvasBox.v, 0, 0, vw, vh, 0, 0, vw, vh);
  }

  drawFloatingHud(seaScene, true);
}
