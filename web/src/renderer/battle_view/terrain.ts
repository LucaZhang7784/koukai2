// renderer/battle_view/terrain.ts — 海战类型、六角几何、海面、地形与战术标记
import { BattleCell, ROUTE_MARK, BATTLE_WIDTH, BATTLE_HEIGHT } from "../../model/battle_state.ts";


export interface BattleViewport {
  x: number;
  y: number;
  w: number;
  h: number;
  srcW: number;
  srcH: number;
  coreX?: number;
  coreY?: number;
  coreW?: number;
  coreH?: number;
  scale?: number;
  camX?: number;
  camY?: number;
  visCols?: number;
  visRows?: number;
}

interface ShipSmooth {
  visX: number;
  visY: number;
  prevX: number;
  prevY: number;
  moving: number;
}

interface BattleSmoothState {
  battle: any;
  lastMs: number;
  ships: Map<number, ShipSmooth>;
}

const WIND_RAD = [
  -Math.PI / 2,        // 0: 北
  -Math.PI / 6,        // 1: 东北
  Math.PI / 6,         // 2: 东南
  Math.PI / 2,         // 3: 南
  (5 * Math.PI) / 6,   // 4: 西南
  (-5 * Math.PI) / 6,  // 5: 西北
];

// 6 方向单位向量 (用于航线箭头绘制: 0=北, 1=东北, 2=东南, 3=南, 4=西南, 5=西北)
export const DIR_VEC: readonly [number, number][] = [
  [0, -1],
  [0.866, -0.5],
  [0.866, 0.5],
  [0, 1],
  [-0.866, 0.5],
  [-0.866, -0.5],
];

export const smoothStateBox: { v: BattleSmoothState | null } = { v: null };

export function battleModeFromTime(time: number, weather: number): "day" | "dawn" | "dusk" | "night" | "storm" | "overcast" {
  const w = weather & 15;
  if (w === 1) return "storm";
  if (w === 3) return "overcast";
  const t = time;
  if (t >= 24 && t < 48) return "day";
  if (t >= 12 && t < 24) return "dawn";
  if (t >= 48 && t < 60) return "dusk";
  return "night";
}

export function readyImg(im: HTMLImageElement | null | undefined): im is HTMLImageElement {
  return Boolean(im && im.complete && (im.naturalWidth || im.width) > 0);
}

/** 绘制精确无缝密铺的平顶六角形路径（匹配 32×32 奇偶半格错排矩阵: halfH=16, flatHalfW=10.67, tipHalfW=21.33） */
export function traceHex(ctx: CanvasRenderingContext2D, cx: number, cy: number, scale: number, shrink = 1.0) {
  const hh = 16 * scale * shrink;
  const a = 10.67 * scale * shrink;
  const r = 21.33 * scale * shrink;
  ctx.beginPath();
  ctx.moveTo(cx - a, cy - hh);
  ctx.lineTo(cx + a, cy - hh);
  ctx.lineTo(cx + r, cy);
  ctx.lineTo(cx + a, cy + hh);
  ctx.lineTo(cx - a, cy + hh);
  ctx.lineTo(cx - r, cy);
  ctx.closePath();
}

export function battleHexCenter(
  gx: number,
  gy: number,
  ox: number,
  oy: number,
  vp: BattleViewport,
  scale: number,
): [number, number] {
  const cx0 = vp.coreX ?? vp.x;
  const cy0 = vp.coreY ?? vp.y;
  const vx = (gx - ox) * 32 + 16;
  const vy = (gy - oy) * 32 + ((gx & 1) ? 16 : 0) + 16;
  return [cx0 + vx * scale, cy0 + vy * scale];
}

export function hexCenter(gx: number, gy: number, ox: number, oy: number, vp: BattleViewport, scale: number): [number, number] {
  return battleHexCenter(gx, gy, ox, oy, vp, scale);
}

export function visibleGridBounds(ox: number, oy: number, vp: BattleViewport) {
  const camX = vp.camX ?? ox;
  const camY = vp.camY ?? oy;
  const visCols = vp.visCols ?? 13;
  const visRows = vp.visRows ?? 12.5;
  return {
    minGx: Math.max(0, Math.floor(camX) - 1),
    maxGx: Math.min(BATTLE_WIDTH - 1, Math.ceil(camX + visCols) + 1),
    minGy: Math.max(0, Math.floor(camY) - 1),
    maxGy: Math.min(BATTLE_HEIGHT - 1, Math.ceil(camY + visRows) + 1),
  };
}

function hash2(x: number, y: number): number {
  const n = Math.sin(x * 127.1 + y * 311.7) * 43758.5453123;
  return n - Math.floor(n);
}

export function drawAnimatedOcean(
  ctx: CanvasRenderingContext2D, vp: BattleViewport, scale: number, ox: number, oy: number,
  tSec: number, windDir: number, windStr: number, mode: ReturnType<typeof battleModeFromTime>,
) {
  const dark = mode === "night" || mode === "storm";
  ctx.fillStyle = dark ? "#193947" : "#527f8b";
  ctx.fillRect(vp.x, vp.y, vp.w, vp.h);
  const palette = dark ? ["#244b57", "#2c5260", "#315665", "#1d424e"] : ["#65939b", "#719ba0", "#5b8994", "#477581"];
  const size = 42 * scale;
  const camX = vp.camX ?? ox, camY = vp.camY ?? oy;
  const offX = camX * 32 * scale, offY = camY * 32 * scale;
  const firstCol = Math.floor(offX / size) - 1, firstRow = Math.floor(offY / size) - 1;
  for (let row = firstRow; row < firstRow + Math.ceil(vp.h / size) + 4; row++) {
    for (let col = firstCol; col < firstCol + Math.ceil(vp.w / size) + 4; col++) {
      const x = vp.x + col * size - offX, y = vp.y + row * size - offY;
      const j = (hash2(col, row) - 0.5) * size * 0.28;
      ctx.fillStyle = palette[Math.floor(hash2(col + 17, row - 9) * palette.length)];
      ctx.globalAlpha = 0.42;
      ctx.beginPath();
      ctx.moveTo(x - size * 0.16, y + j);
      ctx.lineTo(x + size * 0.55, y - size * 0.16);
      ctx.lineTo(x + size * 1.18, y + size * 0.24 + j);
      ctx.lineTo(x + size * 0.94, y + size * 0.91);
      ctx.lineTo(x + size * 0.17, y + size * 1.17);
      ctx.closePath(); ctx.fill();
      ctx.globalAlpha = 1;
      // Flow traces travel across the painted facets and remain visible at night.
      const angle = WIND_RAD[windDir % 6] ?? 0;
      const dx = Math.cos(angle), dy = Math.sin(angle);
      const phase = (tSec * (8 + windStr * 2) + hash2(col - 23, row + 4) * size) % size;
      const sx = x + size * 0.36 + dx * phase, sy = y + size * 0.48 + dy * phase;
      ctx.strokeStyle = dark ? "rgba(194,221,217,0.42)" : "rgba(236,240,218,0.56)";
      ctx.lineWidth = Math.max(1, scale * 1.4);
      ctx.beginPath(); ctx.moveTo(sx - dx * size * 0.2, sy - dy * size * 0.2);
      ctx.quadraticCurveTo(sx - dy * size * 0.08, sy + dx * size * 0.08, sx + dx * size * 0.25, sy + dy * size * 0.25);
      ctx.stroke();
    }
  }
}

export function drawTerrainAndHexGrid(
  ctx: CanvasRenderingContext2D,
  battle: any,
  vp: BattleViewport,
  scale: number,
  ox: number,
  oy: number,
  mode: ReturnType<typeof battleModeFromTime>,
) {
  const { minGx, maxGx, minGy, maxGy } = visibleGridBounds(ox, oy, vp);
  // 无人船所在格在原版里被标成不可通行 (bit7)，但仍是水格：按被标记前的地形绘制，不画陆地贴图
  const unmanned: Set<string> | undefined = battle._unmanned;
  const cellAt = (gx: number, gy: number): number => {
    const c = battle.combat.terrain[battle.mapAt(gx, gy)];
    return unmanned?.has(`${gx},${gy}`) ? c & ~BattleCell.BLOCKED : c;
  };
  // Terrain cells define the land mask; clipped irregular facets erase the tiled look.
  for (let gy = minGy; gy <= maxGy; gy++) for (let gx = minGx; gx <= maxGx; gx++) {
    const cell = cellAt(gx, gy), tile = cell & BattleCell.TILE_MASK;
    if (!(cell & BattleCell.BLOCKED) && tile < 2) continue;
    const [sx, sy] = hexCenter(gx, gy, ox, oy, vp, scale);
    const reef = tile === 2, shoal = tile === 3 && !(cell & BattleCell.BLOCKED);
    ctx.save(); traceHex(ctx, sx, sy, scale, 1.015); ctx.clip();
    ctx.fillStyle = reef ? "#647b7b" : shoal ? "#a4ac95" : tile === 4 ? "#758b70" : "#b5a886";
    ctx.fillRect(sx - 23 * scale, sy - 17 * scale, 46 * scale, 34 * scale);
    for (let k = 0; k < 4; k++) {
      const n = hash2(gx * 7 + k, gy * 11 - k);
      const px = sx + (n - 0.5) * 38 * scale, py = sy + (hash2(gy + k, gx) - 0.5) * 28 * scale;
      ctx.fillStyle = reef ? "rgba(42,65,67,0.3)" : "rgba(59,83,62,0.24)";
      ctx.beginPath(); ctx.moveTo(px - 15 * scale, py - 5 * scale); ctx.lineTo(px + 4 * scale, py - 10 * scale);
      ctx.lineTo(px + 17 * scale, py + 4 * scale); ctx.lineTo(px - 3 * scale, py + 11 * scale); ctx.closePath(); ctx.fill();
    }
    ctx.restore();
  }
  // The tactical grid is always drawn last, including across islands and reefs.
  ctx.save();
  ctx.strokeStyle = mode === "night" ? "rgba(208,225,215,0.31)" : "rgba(252,245,212,0.38)";
  ctx.lineWidth = Math.max(0.8, scale * 0.8);
  for (let gy = minGy; gy <= maxGy; gy++) for (let gx = minGx; gx <= maxGx; gx++) {
    const [sx, sy] = hexCenter(gx, gy, ox, oy, vp, scale);
    traceHex(ctx, sx, sy, scale, 0.99); ctx.stroke();
  }
  ctx.restore();
}

export function drawTacticalMarks(
  ctx: CanvasRenderingContext2D,
  battle: any,
  vp: BattleViewport,
  scale: number,
  ox: number,
  oy: number,
  tSec: number,
) {
  const marks: Map<string, number> | undefined = battle._marks;
  const pulse = 0.5 + 0.5 * Math.sin(tSec * 5.2);

  const { minGx, maxGx, minGy, maxGy } = visibleGridBounds(ox, oy, vp);
  if (marks && marks.size > 0) {
    for (const [key, t] of marks.entries()) {
      const comma = key.indexOf(",");
      if (comma < 0) continue;
      const gx = Number(key.slice(0, comma));
      const gy = Number(key.slice(comma + 1));
      if (gx < minGx || gx > maxGx || gy < minGy || gy > maxGy) continue;
      const [sx, sy] = hexCenter(gx, gy, ox, oy, vp, scale);

      ctx.save();
      if (t & ROUTE_MARK) {
        // 已规划航线节点 + 方向箭头
        const dir = t & 7;
        const [dx, dy] = DIR_VEC[dir % 6] || [0, -1];
        traceHex(ctx, sx, sy, scale, 0.90);
        ctx.fillStyle = "rgba(86, 212, 255, 0.24)";
        ctx.fill();
        ctx.strokeStyle = "rgba(176, 240, 255, 0.88)";
        ctx.lineWidth = Math.max(1.5, 1.8 * scale * 0.65);
        ctx.stroke();

        // 方向锐角箭头
        const ang = Math.atan2(dy, dx);
        ctx.translate(sx, sy);
        ctx.rotate(ang);
        const r = 8.5 * scale;
        ctx.fillStyle = "#fff1a8";
        ctx.strokeStyle = "#1b3a5c";
        ctx.lineWidth = 1.5;
        ctx.beginPath();
        ctx.moveTo(r, 0);
        ctx.lineTo(-r * 0.65, -r * 0.62);
        ctx.lineTo(-r * 0.25, 0);
        ctx.lineTo(-r * 0.65, r * 0.62);
        ctx.closePath();
        ctx.fill();
        ctx.stroke();
      } else if (t === 1) {
        // 第一步可达格 / 我方选中船
        traceHex(ctx, sx, sy, scale, 0.92);
        ctx.fillStyle = `rgba(56, 224, 152, ${(0.20 + 0.08 * pulse).toFixed(2)})`;
        ctx.fill();
        ctx.strokeStyle = "#6ef7be";
        ctx.lineWidth = Math.max(1.8, 2.2 * scale * 0.65);
        ctx.stroke();
      } else if (t === 2) {
        // 后续可达格 / 可检视目标
        traceHex(ctx, sx, sy, scale, 0.91);
        ctx.fillStyle = "rgba(92, 184, 255, 0.16)";
        ctx.fill();
        ctx.strokeStyle = "rgba(148, 218, 255, 0.72)";
        ctx.lineWidth = Math.max(1.2, 1.5 * scale * 0.65);
        ctx.stroke();
      } else if (t === 3) {
        // 炮击射程内敌舰：琥珀金准星六角框
        traceHex(ctx, sx, sy, scale, 0.94);
        ctx.fillStyle = `rgba(255, 192, 56, ${(0.22 + 0.10 * pulse).toFixed(2)})`;
        ctx.fill();
        ctx.strokeStyle = "#ffd666";
        ctx.lineWidth = Math.max(2.0, 2.4 * scale * 0.65);
        ctx.stroke();
      } else if (t === 4) {
        // 接舷白刃目标：猩红警示六角框
        traceHex(ctx, sx, sy, scale, 0.94);
        ctx.fillStyle = `rgba(255, 72, 82, ${(0.24 + 0.10 * pulse).toFixed(2)})`;
        ctx.fill();
        ctx.strokeStyle = "#ff6b74";
        ctx.lineWidth = Math.max(2.2, 2.6 * scale * 0.65);
        ctx.stroke();
      }
      ctx.restore();
    }
  }

  // 当前正在选格 (pickCell) 的鼠标/键盘呼吸金框
  if (battle._pickActive) {
    const cur = battle._pickCursor;
    if (cur >= 0 && cur < 156) {
      const gx = ox + (cur % 13);
      const gy = oy + Math.floor(cur / 13);
      const [sx, sy] = hexCenter(gx, gy, ox, oy, vp, scale);
      ctx.save();
      traceHex(ctx, sx, sy, scale, 0.96);
      ctx.fillStyle = `rgba(255, 232, 128, ${(0.14 + 0.10 * pulse).toFixed(2)})`;
      ctx.fill();
      ctx.strokeStyle = "#fff099";
      ctx.lineWidth = Math.max(2.2, 2.8 * scale * 0.65);
      ctx.shadowColor = "rgba(255, 220, 96, 0.85)";
      ctx.shadowBlur = 10;
      ctx.stroke();
      ctx.restore();
    }
  }
}
