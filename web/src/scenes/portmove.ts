// scenes/portmove.ts — 港内移动: **非原版的扩充功能（仿《大航海时代外传》）**
import type { GameContext } from "../ports/context.ts";
import type { PortScene } from "./port.ts";
import { P_MAP_W, P_VIEW_MAX, PORT_NPC_HIDDEN } from "./port/util.ts";

const PM_W = 96;
const PM_LAST = P_MAP_W - 2;
const pmClamp = (v: number): number => (v < 0 ? 0 : v > P_VIEW_MAX ? P_VIEW_MAX : v);

const PM_DX = [0, 1, 0, -1] as const;
const PM_DY = [-1, 0, 1, 0] as const;
const pmSeen = new Uint8Array(PM_W * PM_W);
const pmOpenDoor = new Uint8Array(PM_W * PM_W);
const pmQueue = new Int32Array(PM_W * PM_W);
const pmGuardX = new Int32Array(4);
const pmGuardY = new Int32Array(4);
const pmTargetX = new Int32Array(12);
const pmTargetY = new Int32Array(12);

export class PortMove {
  static enabled(ctx: GameContext): boolean { return !!ctx.portMove; }
  static label(): string { return "港内移动"; }

  static present(p: PortScene, k: number): boolean {
    const x = p.entrance(k)[0];
    const y = p.entrance(k)[1];
    return !(x === 0 && y === 0) && !(x === PORT_NPC_HIDDEN && y === PORT_NPC_HIDDEN) && x <= PM_LAST && y <= PM_LAST;
  }

  static walkable(p: PortScene, x: number, y: number): boolean {
    return x >= 0 && y >= 0 && x <= PM_LAST && y <= PM_LAST && !p.blockedAt((y + 1) * PM_W + x);
  }

  // 卫兵: 站立行人 4..7 中 6172 会返回 7 的 (种类 2); 夜间 6172 不判断碰撞 → 没有卫兵
  static guards(p: PortScene): Array<{ x: number; y: number; d: number }> {
    const g: Array<{ x: number; y: number; d: number }> = [];
    if (p.night()) return g;
    for (let b = 4; b < 8; b++) {
      const n = p.npc(b);
      if (n.d === 2 && n.x !== PORT_NPC_HIDDEN) g.push(n);
    }
    return g;
  }

  // 一次 4 方向 BFS 计算当前可走达的全部 12 个建筑入口掩码 (bit k 表示第 k 号建筑可达)
  static reachableMask(p: PortScene): number {
    let gCount = 0;
    if (!p.night()) {
      for (let b = 4; b < 8; b++) {
        const n = p.npc(b);
        if (n.d === 2 && n.x !== PORT_NPC_HIDDEN) {
          pmGuardX[gCount] = n.x;
          pmGuardY[gCount] = n.y;
          gCount++;
        }
      }
    }
    const isNearGuard = (x: number, y: number): boolean => {
      for (let g = 0; g < gCount; g++) {
        if (pmGuardX[g] - 1 <= x && pmGuardX[g] + 1 >= x && pmGuardY[g] - 1 <= y && pmGuardY[g] + 1 >= y) {
          return true;
        }
      }
      return false;
    };

    pmOpenDoor.fill(0);
    let presentMask = 0;
    for (let j = 0; j < 12; j++) {
      if (!PortMove.present(p, j)) continue;
      presentMask |= 1 << j;
      const ox = p.entrance(j)[0];
      const rawOy = p.entrance(j)[1];
      const oy = p.doorEntryY ? p.doorEntryY(rawOy) : rawOy;
      pmTargetX[j] = ox;
      pmTargetY[j] = oy;
      if (p.isOpen(j) && ox >= 0 && ox < PM_W && oy >= 0 && oy < PM_W) {
        pmOpenDoor[oy * PM_W + ox] = 1;
      }
    }
    if (!presentMask) return 0;

    const sx = p.hx + p.vx;
    const sy = p.hy + p.vy;
    const startIdx = sy * PM_W + sx;
    pmSeen.fill(0);
    let head = 0;
    let tail = 0;
    if (sx >= 0 && sx < PM_W && sy >= 0 && sy < PM_W) {
      pmSeen[startIdx] = 1;
      pmQueue[tail++] = startIdx;
    }

    while (head < tail) {
      const idx = pmQueue[head++];
      const x = idx % PM_W;
      const y = (idx / PM_W) | 0;
      for (let d = 0; d < 4; d++) {
        const nx = x + PM_DX[d];
        const ny = y + PM_DY[d];
        const ni = ny * PM_W + nx;
        if (!PortMove.walkable(p, nx, ny) || pmSeen[ni] || isNearGuard(nx, ny)) continue;
        pmSeen[ni] = 1;
        if (pmOpenDoor[ni] === 0) {
          pmQueue[tail++] = ni;
        }
      }
    }

    let mask = 0;
    for (let k = 0; k < 12; k++) {
      if (!(presentMask & (1 << k))) continue;
      const tx = pmTargetX[k];
      const ty = pmTargetY[k];
      if (!PortMove.walkable(p, tx, ty) || isNearGuard(tx, ty)) continue;
      if (pmSeen[ty * PM_W + tx] === 1) {
        mask |= 1 << k;
      }
    }
    return mask;
  }

  // 能否从主角目前位置走到入口 k (4 方向 BFS; 主角每步只走上下左右一格, 被挡住时也只横移一格)
  static reachable(p: PortScene, k: number): boolean {
    if (k < 0 || k >= 12) return false;
    return (PortMove.reachableMask(p) & (1 << k)) !== 0;
  }

  // 瞬移到入口 k: 主角座标 = 入口, 窗口照进港的规则; 然后清缓存、画地图、主角朝下。之后由调用端照原版进门
  static teleport(p: PortScene, k: number): void {
    const ex = p.entrance(k)[0];
    const rawEy = p.entrance(k)[1];
    const ey = p.doorEntryY ? p.doorEntryY(rawEy) : rawEy;
    if (!p.night() && !p.isOpen(k)) PortMove.clearDoor(p, ex, ey);
    const vx = pmClamp(ex - 12);
    const vy = pmClamp(ey - 13);
    p.vx = vx;
    p.vy = vy;
    p.hx = ex - vx;
    p.hy = ey - vy;
    p.viewBufOffset = vy * PM_W + vx;
    p.redraw();
  }

  // 门口那一格的行人挪到最近的空格 (4 方向 BFS, 上/右/下/左; 地形可走、x,y < 0x5e、离主角 ≥ 3 格 (切比雪夫距离)、不在其他行人 ±1)
  static clearDoor(p: PortScene, ex: number, ey: number): void {
    for (let b = 0; b < 8; b++) {
      const n = p.npc(b);
      if (n.x !== ex || n.y !== ey) continue;
      const free = (x: number, y: number): boolean => {
        if (x >= P_MAP_W - 2 || y >= P_MAP_W - 2) return false;
        if (Math.abs(x - ex) <= 2 && Math.abs(y - ey) <= 2) return false;   // 主角往任何方向走第一步都不会撞到 (目标格 ±1)
        for (let o = 0; o < 8; o++) {
          if (o === b) continue;
          const m = p.npc(o);
          if (m.x - 1 <= x && m.x + 1 >= x && m.y - 1 <= y && m.y + 1 >= y) return false;
        }
        return true;
      };
      const seen = new Uint8Array(PM_W * PM_W);
      const q = [ey * PM_W + ex];
      seen[q[0]] = 1;
      for (let h = 0; h < q.length; h++) {
        const x = q[h] % PM_W;
        const y = Math.trunc(q[h] / PM_W);
        if (h && free(x, y)) {
          p.setNpc(b, 0, x);
          p.setNpc(b, 1, y);
          break;
        }
        for (const [dx, dy] of [[0, -1], [1, 0], [0, 1], [-1, 0]] as const) {
          const nx = x + dx;
          const ny = y + dy;
          const i = ny * PM_W + nx;
          if (!PortMove.walkable(p, nx, ny) || seen[i]) continue;
          seen[i] = 1;
          q.push(i);
        }
      }
    }
  }
}
