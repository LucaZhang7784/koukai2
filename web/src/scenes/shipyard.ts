// scenes/shipyard.ts — 造船厂状态与折抵/余货桥接 (现代工作台逻辑见 ui/buildings/shipyard.ts)
import { GameConst, DailyFlag, Supply } from "../model/flags.ts";
import { findShipRecord, heroOrDockSlot } from "../model/world_helpers.ts";
import { withSaveBlocked } from "../game/save_guard.ts";
import type { Buildings } from "./buildings.ts";

export interface ShipyardLeftovers {
  goods: (number | null)[];
  amt: Uint16Array | number[];
}

// 先计入折抵，再减成交价。购买时可用额暂时超过现金上限，最终余额不能超过。
export function shipyardFunds(b: Buildings, slot: number): number {
  return b.money + (slot < 0 ? 0 : Math.trunc(b.shipPrice(slot) / 2));
}

/** 由 buildings.ts 的 mixinMethods 挂到 Buildings.prototype 上 */
export class ShipyardMethods {
  async shipyard(this: Buildings): Promise<void> {
    const m = this.m;
    const g = m.globals;
    if (g.dailyFlags & DailyFlag.SHIPYARD_ANGRY) {
      this.greet(0xf9);
      await this.wait();
      return;
    }
    await this.ui.workbenches.runShipyard?.(this);
    this.fleetRecalc();
  }

  async leftovers(this: Buildings, left: ShipyardLeftovers): Promise<unknown> {
    return this.distribute(left.goods, left.amt);
  }

  async distribute(this: Buildings, lg: (number | null)[], la: Uint16Array | number[]): Promise<unknown> {
    // 尚未装船的物资只存在于分配窗口，在玩家确认装船或放弃前不能截取存档。
    return withSaveBlocked(this.c, async () => this.ui.workbenches.runLeftovers?.(this, lg, la));
  }

  // 换船时水粮零头留给新船。直接卖船时并入留队船，凑成整桶的部分也要参加分配。
  shipLeftovers(this: Buildings, slot: number, remainderSlot?: number): ShipyardLeftovers | null {
    const src = this.m.crewSlot(slot);
    let water = src.water, food = src.food;
    if (remainderSlot !== undefined) {
      const dst = this.m.crewSlot(remainderSlot);
      water += dst.water % 10;
      food += dst.food % 10;
      dst.water = dst.water - dst.water % 10 + water % 10;
      dst.food = dst.food - dst.food % 10 + food % 10;
    }
    const size = 4 + GameConst.CARGO_SLOTS;
    const goods = new Array<number | null>(size).fill(null), amt = new Array<number>(size).fill(0);
    let count = 0;
    const add = (code: number | null, amount: number) => {
      if (code === null || amount <= 0) return;
      goods[count] = code;
      amt[count++] = amount;
    };
    add(Supply.WATER, Math.trunc(water / 10));
    add(Supply.FOOD, Math.trunc(food / 10));
    add(Supply.MATERIAL, src.material);
    add(Supply.AMMO, src.ammo);
    for (let k = 0; k < GameConst.CARGO_SLOTS; k++) {
      add(src.getCargoGoods(k), src.getCargoAmts(k));
    }
    return count ? { goods, amt } : null;
  }

  // 与船坞配备共用顺序。主角先接管首艘船，之后优先选闲置同伴。
  findMate(this: Buildings): 0 | 1 {
    const captain = this.captainCandidates()[0];
    if (captain === undefined) return 0;
    this.deliveryCaptain = captain;
    return 1;
  }

  // 旧存档可能有多个船位共用一条记录，或直接引用船型模板。
  // 只在确认改名、改舱时分离记录，分离失败时保留旧船且不收费。
  editableShip(this: Buildings, slot: number) {
    const m = this.m, s = heroOrDockSlot(m, slot);
    const record = findShipRecord(m, slot);
    if (record < 0) return null;
    const ship = m.ship(record);
    if (record !== s.ship) {
      Object.assign(ship.data, m.ship(s.ship).data);
      s.ship = record;
    }
    return ship;
  }

  // 交新船时被折抵的旧船已经换到原建造位，价款在换位前核定。
  sellDone(this: Buildings, slot: number, balance: number, captainSwapSlot: number | null = null): void {
    const m = this.m;
    const M = m.crewSlot(slot);
    if (captainSwapSlot !== null) {
      const M2 = m.crewSlot(captainSwapSlot);
      M.captain = M2.captain;
      M2.captain = m.globals.hero;
    }
    this.money = balance;
    this.removeShip(slot);
  }
}
