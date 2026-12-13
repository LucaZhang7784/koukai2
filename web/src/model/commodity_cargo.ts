// Trading and fleet management show one quantity per commodity, even for old split stacks.
import { GameConst, Supply } from "./flags.ts";
import type { CrewSlotView, WorldModel } from "./schema_views.ts";

export function inspectCommodity(cargo: CrewSlotView, code: number) {
  const matches: number[] = [];
  let empty = -1, quantity = 0;
  for (let i = 0; i < GameConst.CARGO_SLOTS; i++) {
    const kind = cargo.getCargoGoods(i);
    if (kind === code) {
      matches.push(i);
      quantity += cargo.getCargoAmts(i);
    } else if (kind === null && empty < 0) empty = i;
  }
  return { quantity, matches, empty };
}

/** Replace only this commodity's total. Prefer its existing row over an earlier empty one. */
export function setCommodityQuantity(cargo: CrewSlotView, code: number, quantity: number): boolean {
  const { matches, empty } = inspectCommodity(cargo, code);
  if (!Number.isSafeInteger(quantity) || quantity < 0) return false;
  if (!matches.length && quantity > 0 && empty >= 0) matches.push(empty);
  // Preserve unusually large imported stacks rather than overflowing a 16-bit save field.
  if (quantity > matches.length * 0xffff) return false;
  let left = quantity;
  for (const i of matches) {
    const n = Math.min(left, 0xffff);
    cargo.setCargoGoods(i, n ? code : null);
    cargo.setCargoAmts(i, n);
    left -= n;
  }
  return true;
}

/** 一键装载只预排数量，确定方案后再由调配界面一次执行。 */
export function planCargoLoading(
  m: WorldModel,
  ships: readonly { slot: number; free: number }[],
  items: readonly { code: number; amt: number }[],
) {
  const pool = new Map<number, number>();
  for (const { code, amt } of items) if (amt > 0) pool.set(code, (pool.get(code) ?? 0) + amt);
  const attempt = (reserveRows: boolean) => {
    const holds = ships.map(({ slot, free }) => {
      const cs = m.crewSlot(slot);
      const goods = Array.from({ length: GameConst.CARGO_SLOTS }, (_, i) => cs.getCargoGoods(i));
      return { slot, free, goods };
    });
    type Hold = typeof holds[number];
    const accepts = (h: Hold, code: number) => h.free > 0
      && (!!(code & Supply.FLAG) || h.goods.includes(code) || h.goods.includes(null));
    const order = [...pool.keys()];
    if (reserveRows) {
      // 商品受五格限制，优先处理可用舱容最紧张的品种，水粮等补给可填入任意余舱。
      const spare = (code: number) => holds.reduce((sum, h) => sum + (accepts(h, code) ? h.free : 0), 0) - pool.get(code)!;
      order.sort((a, b) => (a & Supply.FLAG) - (b & Supply.FLAG) || spare(a) - spare(b));
    }
    const moves: { slot: number; code: number; amount: number }[] = [];
    const left = new Map(pool);
    for (const code of order) {
      const amount = pool.get(code)!;
      const commodity = !(code & Supply.FLAG);
      const candidates = holds.filter(h => accepts(h, code));
      if (reserveRows && commodity && candidates.length > 1) {
        const pending = [...left.keys()].filter(k => k !== code && !(k & Supply.FLAG));
        const options = (h: Hold) => pending.filter(k => accepts(h, k)).length;
        // 需要拆分时，先装满分配这种货之后可选品种较少的船。
        const optionsAfter = (h: Hold) => {
          const empty = h.goods.filter(k => k === null).length;
          return empty > (h.goods.includes(code) ? 0 : 1) ? pending.length : pending.filter(k => h.goods.includes(k)).length;
        };
        candidates.sort((a, b) => options(a) - options(b)
          || Number(b.free >= amount) - Number(a.free >= amount)
          || (a.free < amount ? optionsAfter(a) - optionsAfter(b) : optionsAfter(b) - optionsAfter(a))
          || b.free - a.free);
      }
      let remaining = amount;
      for (const h of candidates) {
        const take = Math.min(remaining, h.free);
        if (commodity) {
          if (!h.goods.includes(code)) h.goods[h.goods.indexOf(null)] = code;
          else {
            // 写回同类商品时 setCommodityQuantity 也会合并旧档的拆行。
            const { quantity, matches } = inspectCommodity(m.crewSlot(h.slot), code);
            for (const i of matches.slice(Math.ceil((quantity + take) / 0xffff))) h.goods[i] = null;
          }
        }
        moves.push({ slot: h.slot, code, amount: take });
        h.free -= take;
        remaining -= take;
        if (!remaining) break;
      }
      if (remaining) left.set(code, remaining);
      else left.delete(code);
    }
    return { moves, left, space: holds.reduce((sum, h) => sum + h.free, 0) };
  };
  const normal = attempt(false);
  if (!normal.left.size || !normal.space) return normal.moves;
  const retry = attempt(true);
  // 舱位不足时保留原先能装下的每种物资，不能用多装商品换掉水粮。
  if (retry.space >= normal.space) return normal.moves;
  for (const [code, amount] of retry.left) if (amount > (normal.left.get(code) ?? 0)) return normal.moves;
  return retry.moves;
}
