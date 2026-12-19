// Shared reversible projection for the port and ocean world stages.
export const ISO_ENABLED = true;
export const ISO_Y_SCALE = 0.50;
export const ISO_INV_SQRT2 = Math.SQRT1_2;

export function logicalToIso(lx: number, ly: number, vw: number, vh: number): { x: number; y: number } {
  const cx = vw * 0.5, cy = vh * 0.5;
  const dx = lx - cx, dy = ly - cy;
  return { x: cx + (dx - dy) * ISO_INV_SQRT2, y: cy + (dx + dy) * ISO_INV_SQRT2 * ISO_Y_SCALE };
}

export function isoToLogical(ix: number, iy: number, vw: number, vh: number): { x: number; y: number } {
  const cx = vw * 0.5, cy = vh * 0.5;
  const u = (ix - cx) / ISO_INV_SQRT2;
  const v = (iy - cy) / (ISO_INV_SQRT2 * ISO_Y_SCALE);
  return { x: cx + (u + v) * 0.5, y: cy + (v - u) * 0.5 };
}

export interface IsoSortItem {
  sortY: number;
  xPx?: number; yPx?: number; w?: number; h?: number;
  isoX0?: number; isoY0?: number; isoX1?: number; isoY1?: number;
}

export function sortIsoQueue<T extends IsoSortItem>(items: T[]): T[] {
  if (!ISO_ENABLED) return items.slice().sort((a, b) => a.sortY - b.sortY);

  const edges: number[][] = items.map(() => []);
  const inDegree = items.map(() => 0);
  const hasBounds = (item: IsoSortItem) =>
    item.xPx !== undefined && item.yPx !== undefined && item.w !== undefined && item.h !== undefined &&
    item.isoX0 !== undefined && item.isoY0 !== undefined && item.isoX1 !== undefined && item.isoY1 !== undefined;
  for (let i = 0; i < items.length; i++) {
    const a = items[i];
    if (!hasBounds(a)) continue;
    for (let j = i + 1; j < items.length; j++) {
      const b = items[j];
      if (!hasBounds(b)) continue;
      if (!(a.xPx! < b.xPx! + b.w! && b.xPx! < a.xPx! + a.w! &&
            a.yPx! < b.yPx! + b.h! && b.yPx! < a.yPx! + a.h!)) continue;
      const aBehindB = a.isoX1! <= b.isoX0! + 1e-3 || a.isoY1! <= b.isoY0! + 1e-3;
      const bBehindA = b.isoX1! <= a.isoX0! + 1e-3 || b.isoY1! <= a.isoY0! + 1e-3;
      // A footprint behind a building's north or west edge draws first;
      // beyond its south or east edge, the building draws first.
      if (aBehindB && !bBehindA) { edges[i].push(j); inDegree[j]++; }
      else if (bBehindA && !aBehindB) { edges[j].push(i); inDegree[i]++; }
    }
  }

  const emitted = items.map(() => false);
  const result: T[] = [];
  while (result.length < items.length) {
    let next = -1;
    for (let i = 0; i < items.length; i++) {
      if (emitted[i] || inDegree[i] !== 0) continue;
      if (next < 0 || items[i].sortY < items[next].sortY) next = i;
    }
    // A degenerate cycle must still emit each item once.
    if (next < 0) for (let i = 0; i < items.length; i++) {
      if (!emitted[i] && (next < 0 || items[i].sortY < items[next].sortY)) next = i;
    }
    emitted[next] = true;
    result.push(items[next]);
    for (const neighbor of edges[next]) inDegree[neighbor]--;
  }
  return result;
}
