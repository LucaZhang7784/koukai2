// domain/economy.ts — 纯 TypeScript 经济领域规则 (银行 / 交易所定价 / 议价 / 物价指数波动)
// 无任何 DOM / Canvas / 帧缓冲依赖，便于单元测试。

export type BankStoreMode = "normal" | "loan" | "repay";

/**
 * 原版写回帐户编码:
 * - bankQuotient = trunc(balance / 100)，贷款时若 balance < 0 再减 1，还款时若 balance !== 0 再减 1
 * - bankRem = balance - 100 * q
 */
export function encodeBankBalance(balance: number, mode: BankStoreMode = "normal"): { quotient: number; rem: number } {
  const nb = balance;
  let q = Math.trunc(nb / 100);
  if (mode === "loan" && nb < 0) q--;
  else if (mode === "repay" && nb !== 0) q--;
  return {
    quotient: q,
    rem: nb - 100 * q,
  };
}

export function calcDepositLimit(bankQuotient: number, bankRem: number, cash: number): number {
  const max = (10000 - bankQuotient) * 100 - bankRem;
  return max > cash ? cash : max;
}

export function canTakeLoan(rank: number, bankQuotient: number, bankRem = 0): boolean {
  // 旧账本的整百借款也可能带有 100 的余数，须先还原实际欠款。
  const balance = 100 * bankQuotient + bankRem;
  return balance <= 0 && calcLoanLimit(rank, balance) > 0;
}

export function calcLoanLimit(rank: number, balance: number): number {
  return 10000 * rank * rank + balance + 1000;
}

/** 月薪以十金币为单位入账，忠诚增量只按实际增加的月薪计算。 */
export function calcWageRaise(current: number, requested: number, max: number, loyalty: number) {
  if (!Number.isFinite(requested)) return null;
  const units = Math.floor(Math.min(requested, max) / 10);
  const increase = units * 10 - current;
  if (increase <= 0) return null;
  return { units, loyalty: Math.min(100, loyalty + Math.trunc(increase / 5)) };
}

// ---------------- 交易所 ----------------

export function goodsCategory(goodsId: number, catEnd: ReadonlyArray<number>): number {
  const g = goodsId;
  for (let i = 0; i < 10; i++) if (catEnd[i] > g) return i;
  return 0;
}

export function hasTradeLicense(portRegion: number, inventory: ReadonlyArray<number>): boolean {
  const n = portRegion & 7;
  if (n >= 6) return false;
  for (let i = 0; i < inventory.length; i++) {
    if (inventory[i] - n === 35) return true;
  }
  return false;
}

export function calcBuyPrice(priceIndex: number, basePrice: number, licensed: boolean): number {
  const v = Math.trunc((priceIndex + 50) * basePrice / 100);
  return Math.trunc((v * (licensed ? 10 : 12)) / 10);
}

export function calcSellPrice(priceIndex: number, basePrice: number, isSpecialty: boolean): number {
  return Math.trunc((priceIndex + 50) * basePrice / (isSpecialty ? 200 : 100));
}

export function calcHaggleBounds(price: number, bonus: number): { lo: number; mid: number } {
  const p = price;
  const lo = Math.trunc((p * (19 - bonus)) / 20);
  const mid = p - ((p - lo) >>> 1);
  return { lo, mid };
}

export function calcBuyPriceShift(totalCost: number, commerce: number): { catDelta: number; allDelta: number } {
  const cost = totalCost;
  return {
    catDelta: Math.min(10, Math.floor(cost / (commerce + 500))),
    allDelta: Math.min(3, Math.floor(cost / 1000)),
  };
}

export function calcSellPriceShift(totalRevenue: number, commerce: number): { catDelta: number; allDelta: number } {
  return {
    catDelta: Math.min(10, Math.trunc(totalRevenue / (commerce + 500))),
    allDelta: Math.min(3, Math.floor(totalRevenue / 1000)),
  };
}

export function clampPriceIndexUp(cur: number, delta: number): number {
  return Math.min(100, cur + delta);
}

export function clampPriceIndexDown(cur: number, delta: number): number {
  return cur - Math.min(cur, delta);
}

// ---------------- 道具店 & 码头补给 ----------------

export function calcItemBuyPrice(priceDiv100: number): number {
  return 100 * priceDiv100;
}

export function calcItemSellBasePrice(priceDiv100: number): number {
  return Math.trunc(priceDiv100 / 2) * 100;
}

export function calcItemHaggleSellPrice(basePrice: number, stat6: number): number {
  return basePrice + Math.trunc((basePrice * stat6) / 200);
}

export function getWharfSupplyPriceCategory(itemKind: number): number {
  if (itemKind === 1) return 2;
  if (itemKind === 2) return 9;
  if (itemKind === 3) return 2;
  return -1;
}

export function calcWharfSupplyUnitPrice(priceIndex: number, itemKind: number): number {
  if (itemKind === 0) return 0;
  const base = itemKind === 1 ? 20 : itemKind === 2 ? 90 : itemKind === 3 ? 120 : 0;
  if (!base) return 0;
  return Math.trunc(((priceIndex + 50) * base) / 100);
}
