// Focused sea regression scenarios. Optional: UW2_EXPLORATION_SLOT=<read-only V2 save>.
import fs from "node:fs";
import assert from "node:assert/strict";

export async function testSeaExploration({ M, test, withFakeDom, createHubHarness }) {
  const json = p => JSON.parse(fs.readFileSync(p, "utf8"));


  const fixture = process.env.UW2_EXPLORATION_SLOT;
  const host = () => {
    const { cmd, m } = createHubHarness(M);
    if (fixture) cmd.st.restoreCurrentState(M.namedWorldFromSave(M.validateSaveSlot(json(fixture)).state));
    const c = Object.assign(cmd.c, { state: cmd.st, sys: { rng: { random: () => 0 } },
      prefs: { fixPirateChase: true }, rt: { time: 23, day: 2, month: 1, year: 30 },
      palette: {}, scr: {}, portAssets: {} });
    const s = Object.assign(Object.create(M.SeaScene.prototype), { c, P: c.portAssets,
      seaPanel() {}, seaView() {}, timeAbort: () => false, landFlag: 0, landVisitId: 0 });
    const f = M.heroFleet(m);
    return { s, m, f, c };
  };

  await test("Sea: the wharf departure button enters through the protected port departure path", () => withFakeDom(async ({ fakeBody, findAll }) => {
    const { s, m, f } = host();
    m.globals.port = 0; f.x = 118; f.y = 358;
    const entries = []; s.enterSea = opts => { entries.push(opts); m.globals.port = null; };
    s.foodDaily = s.waterDaily = () => {};
    const open = M.runDomWharfWorkbench(s.b);
    const button = findAll(fakeBody, el => el.tagName === "BUTTON" && el.textContent === "出航")[0];
    assert.ok(button && !button.disabled);
    button.dispatch("click", {});
    await open;
    assert.deepEqual(entries, [{ fromPort: true }]);
  }));

  for (const berth of [false, true]) {
    await test("Sea: wharf supplies and the first day settle together, berth=" + berth, () => withFakeDom(async ({ fakeBody, findAll }) => {
      const { s, m, f } = host(), g = m.globals;
      g.port = 0; g.money = 1000; f.x = 500; f.y = 500;
      m.portEconomy(0).setPrices(2, 100);
      m.party.foodRation = m.party.waterRation = 100;
      for (let i = 0; i < 2; i++) {
        const cs = m.crewSlot(i);
        cs.food = i === 0 ? 5 : 0; cs.morale = 100;
      }
      s.findPortSeaCoord = () => berth ? [118, 358] : null;
      s.panels = () => {};
      s.enterSea = () => { g.port = null; };
      const open = M.runDomWharfWorkbench(s.b);
      const food = findAll(fakeBody, el => el.classList?.contains("uw2-input-num-sm"))[1];
      food.value = "15"; food.dispatch("change", {});
      const before = s.st.captureNamedState();
      findAll(fakeBody, el => el.tagName === "BUTTON" && el.textContent === "出航")[0].click();
      assert.equal(await open, berth ? 1 : 0);
      if (!berth) return assert.deepEqual(s.st.captureNamedState(), before);
      assert.deepEqual([g.port, g.money, m.crewSlot(0).food, m.crewSlot(1).food], [null, 550, 83, 0]);
      assert.deepEqual([m.crewSlot(0).water, m.crewSlot(1).water], [159, 169]);
      const log = m.runtime.journal.filter(r => r.dateWord !== 65535).at(-1);
      assert.deepEqual([log.type, log.arg4], [1, 2]);
    }));
  }

  await test("Sea: native camp bits restore coast, desert and village on fresh and reused scenes", async () => {
    const { s, m, c } = host();
    m.globals.port = null; m.globals.discoveryId = null; m.heroPerson().setStats(7,100);
    c.ui = { workbenches: { runLandHub: () => {} } };
    for (const [bits, stale, expected] of [[8,0,1], [16,1,0], [8,1,1], [16,0,0], [24,0,1]]) {
      m.globals.seaFlags2 = 32 | bits;
      const snap = s.st.captureNamedState();
      m.globals.seaFlags2 = 0; s.landFlag = stale;
      s.st.restoreCurrentState(snap);
      const land = new M.Land(s); await land.run();
      assert.deepEqual([land.flag, land.rt.waterFound], [expected, expected], "camp bits " + bits + ", previous " + stale);
    }
  });

  await test("Sea: relocating from camp clears the old site but inspecting/targeting the current anchorage does not", () => {
    const { s, m, f, c } = host(), g = m.globals;
    c.ui = { stage: { runClassicOnly() {} } }; c.landRT = { waterFound: 1, guideCount: 10 };
    g.port = null; g.seaFlags2 = 0x28; g.discoveryId = 3;
    f.x = 118; f.y = 357; f.subX = 11; f.subY = 0xff; s.landSite = { x: 120, y: 357 };
    s.findNearestSeaCoord = (x, y) => [x, y];
    const oldLand = new M.Land(s);
    s.teleportToSeaNear(118, 357);
    assert.equal(g.seaFlags2 & 24, 8); assert.equal(g.discoveryId, 3);
    assert.equal(oldLand.explorationInterrupted(), false);
    g.seaFlags2 |= 0x80;
    assert.deepEqual(s.teleportToSeaNear(228, 321), [228, 321]);
    assert.equal(g.seaFlags2 & (0x80 | 0x20 | 0x18), 0x20);
    assert.equal(g.discoveryId, null); assert.equal(s.landSite, undefined);
    assert.deepEqual([f.x, f.y, f.subX, f.subY, f.dir, f.mission, f.routeFlags], [228,321,0,0,8,0,0]);
    assert.equal(oldLand.explorationInterrupted(), true, "previous shore UI cannot resume its old camp");
    const water = m.crewSlot(0).water;
    oldLand.applyWater([[0, 2]]);
    assert.equal(m.crewSlot(0).water, water, "a closed camp cannot supply the relocated fleet");
    assert.equal(s.nearbyLandInfo().landed, false);
    g.seaFlags2 = 0x30; g.discoveryId = 9; s.landSite = { x: 230, y: 320 };
    s.findPortSeaCoord = () => [f.x, f.y];
    assert.equal(s.teleportToPort(8), true);
    assert.equal(g.seaFlags2 & 24, 0, "entering a port leaves camp even when anchored on its dock ring");
    assert.equal(g.discoveryId, null); assert.equal(s._pendingTeleportPort, 8);
  });

  await test("Sea: NPC negotiation crosses longitude zero in both directions but never wraps latitude", () => {
    const { s, m, f, c } = host();
    m.globals.port = null;
    for (let k = 0; k < 70; k++) m.fleet(k).flags = 0;
    const npc = m.fleet(1); npc.flags = 1; npc.admiral = 6;
    for (const [x, y, tx, ty, n] of [[2159,168,0,168,1],[0,168,2159,168,1],[1,168,0,168,1],[2157,168,0,168,0],[0,2,0,1077,0]]) {
      f.x=x; f.y=y; npc.x=tx; npc.y=ty;
      assert.deepEqual(s.nearAdmirals(2), n ? [6] : [], String([x,y,tx,ty]));
      assert.equal(s.commandsObj().orderSummary().nearFleets, n, "HUD and negotiation use the same distance");
    }
    npc.x = f.x; npc.y = f.y; npc.admiral = null;
    assert.deepEqual(s.nearAdmirals(2), []);
    assert.equal(s.commandsObj().orderSummary().nearFleets, 0);
  });

  await test("Land: whole barrels keep partial water and respect hold limits; match-food uses the same arithmetic", () => {
    const { s, m } = host(), land = new M.Land(s);
    m.globals.port = null;
    const slot = M.heroOrDockSlot(m,0), cs = m.crewSlot(0), ship = m.ship(slot.ship);
    cs.water = 764; ship.maxCargo = s.b.cargoUsed(0) + 2;
    land.applyWater([[0,1]]); assert.equal(cs.water, 774);
    land.applyWater([[0,50]]); assert.equal(cs.water, 784, "only one barrel of hold space remains");
    land.applyWater([[0,1],[0,0],[0,-1]]); assert.equal(cs.water, 784);
    assert.equal(s.b.cargoUsed(0), ship.maxCargo);
    assert.deepEqual(Array.from(M.calcLandWaterMatchFood([{slot:0,crew:10,waterRaw:17,foodRaw:25,free:3}])), [[0,1]]);
  });
}

// Use the full clock and save harness to cover changes spanning several visits.
export async function testShoreVisits({ M, test, session, depart, extraShip, snapshot, restore }) {
  await test("预设和旧船位出港时定位到当前码头，只扣一次出港补给", async () => {
    for (const preset of ["uw2_h0_c05", "gaiden_h0_c01"]) {
      const a = session(preset), { sea, g, F, c } = a;
      const pid = g.port;
      if (preset.startsWith("gaiden")) { F.x = 118; F.y = 358; }
      g.daysAtSea = 10;
      g.seaFlags2 |= M.SeaFlag2.DELEGATED;
      const stock = () => sea.commandsObj().orderSummary().waterDays;
      const days = stock();
      assert.ok(days > 0);
      g.seaFlags2 |= M.SeaFlag2.LANDED_DISCOVERY;
      g.discoveryId = 1;
      c.palette.fadeBlack = () => assert.equal(M.canCaptureSave(c), false);
      assert.equal(await sea.departFromPort(days), true);
      assert.equal(g.port, null);
      assert.equal(g.lastPort, null);
      assert.equal(g.seaFlags2 & (M.SeaFlag2.AUTO_MASK | M.SeaFlag2.LANDED_MASK), 0);
      assert.equal(g.discoveryId, null);
      assert.equal(g.daysAtSea, 0);
      assert.equal(stock(), days - 1);
      assert.equal(sea.nearbyDockPort(), pid);
      assert.deepEqual(sea.getContinuousFleetPos(F), [F.x, F.y]);
      assert.equal(M.canCaptureSave(c), true);
    }
  });

  await test("正常离岸后旧营地不能再补水或重新驻扎", async () => {
    const a = session();
    await depart(a);
    let oldLand;
    a.sea.b.crewSpeaks = () => {};
    a.c.ui.workbenches.runLandHub = land => { oldLand = land; };
    await a.sea.landExplore();
    const before = a.c.state.captureNamedState();
    oldLand.applyWater([[0, 1]]);
    oldLand.stay(false);
    assert.deepEqual(a.c.state.captureNamedState(), before);
    assert.ok(oldLand.explorationInterrupted());
  });

  await test("到港时地区旧船从符合工业门槛的船型中抽取，商业船另算", async () => {
    const { sea, c, g, m } = session();
    g.port = 9; g.daysAtSea = 0;
    const eco = m.portEconomy(9);
    eco.industry = 540; eco.commerce = 0;
    const draws = [3, 4, 5, 0, 0];
    c.sys.rng.random = n => {
      const pick = draws.shift();
      assert.ok(pick < n);
      return pick;
    };
    await sea.arrival();
    assert.deepEqual(m.usedShipCache(0).data, { port: 9, shipTypes: [19, 8, 20, 0, 0] });
    assert.deepEqual(draws, []);
    g.port = 10;
    m.portEconomy(10).industry = 0;
    c.sys.rng.random = () => 0;
    await sea.arrival();
    assert.deepEqual(m.usedShipCache(0).data, { port: 10, shipTypes: [0, 0, null, null, null] });
  });

  await test("港内和海上传送都切换旧船库存，返回缓存港口和读档不补回已售船", async () => {
    const a = session(), { sea, c, clock, g, m } = a;
    const start = g.port;
    const stock = m.usedShipCache(0);
    stock.setShipTypes(0, null);
    const initial = [...stock.data.shipTypes];
    const exp = m.heroPerson().navExp;
    assert.ok(sea.teleportToPort(9));
    assert.equal(stock.port, 9);
    stock.setShipTypes(1, null);
    const pisa = [...stock.data.shipTypes];
    assert.ok(sea.teleportToPort(10));
    assert.equal(stock.port, 10);
    assert.ok(sea.teleportToPort(start));
    assert.deepEqual(stock.data, { port: start, shipTypes: initial });
    await depart(a);
    sea.seaInput = async () => { assert.ok(sea.teleportToPort(9)); };
    await clock.slot();
    assert.deepEqual([g.port, stock.port, m.heroPerson().navExp], [9, 9, exp]);
    assert.deepEqual(stock.data.shipTypes, pisa);
    const b = await restore(await snapshot(c));
    assert.deepEqual(b.m.records.usedShipCache, m.records.usedShipCache);
    assert.ok(b.sea.teleportToPort(100));
    assert.deepEqual(b.m.records.usedShipCache, m.records.usedShipCache, "补给港不占用缓存");
  });

  async function landSession() {
    const a = session();
    await depart(a);
    extraShip(a);
    a.sea.b.crewSpeaks = () => {};
    a.land = new M.Land(a.sea);
    return a;
  }

  await test("宴请只动用现役船的粮食，合计够两桶才扣，优先保留原有整船扣粮顺序", async () => {
    const a = await landSession();
    a.ship(2).flags = M.ShipSlotFlag.BUILDING;
    a.crew(2).food = 100;
    a.crew(10).food = 100;
    for (const [left, right, first, second, guides] of [[11, 8, 11, 8, 0], [11, 9, 0, 0, 5], [12, 25, 12, 5, 10]]) {
      a.crew(0).food = left; a.crew(1).food = right;
      await a.land.guides();
      assert.deepEqual([a.crew(0).food, a.crew(1).food, a.land.rt.guideCount], [first, second, guides]);
      assert.deepEqual([a.crew(2).food, a.crew(10).food], [100, 100]);
    }
    const b = await restore(await snapshot(a.c));
    assert.deepEqual([b.crew(0).food, b.crew(1).food], [12, 5]);
    for (const i of [0, 1]) assert.equal(b.crew(i).loadTotal, b.sea.b.loadTotal(i));
  });

  await test("掠夺粮食不会把低魅力抬到五十，也不会扣出负数", async () => {
    const a = await landSession(), hero = a.m.heroPerson();
    a.c.sys.rng.random = () => 1;
    a.land.giveFood = async n => assert.equal(n, 30);
    for (const [start, end] of [[49, 47], [1, 0], [0, 0], [50, 50], [51, 50], [62, 60]]) {
      hero.setStats(6, start); hero.setStats(7, 1);
      a.land.rt.guideCount = 5;
      await a.land.hunt();
      assert.deepEqual([hero.getStats(6), hero.getStats(7), a.land.rt.guideCount], [end, 0, 0]);
    }
  });

  await test("岸上修理在确认时核对船位、缺口和现存资材，失效选择不扣料也不修船", async () => {
    const a = await landSession(), target = a.ship(1);
    for (const invalid of ["不足", "已修", "换船", "停用", "负数", "小数", "超额", "离岸"]) {
      target.ship = 1; target.flags = M.ShipSlotFlag.ACTIVE; target.durability = target.maxDurability - 8;
      a.crew(0).material = 1; a.crew(1).material = 1;
      let before;
      const state = () => [target.durability, a.crew(0).material, a.crew(1).material, a.F.strength];
      a.c.numpad = { input: async (_, max) => {
        assert.equal(max, 2);
        if (invalid === "不足") a.crew(1).material = 0;
        if (invalid === "已修") target.durability = target.maxDurability - 4;
        if (invalid === "换船") target.ship = 0;
        if (invalid === "停用") target.flags = 0;
        if (invalid === "离岸") a.sea.leaveLandForMapTravel();
        before = state();
        return ({ "负数": -1, "小数": 1.5, "超额": 3 })[invalid] ?? 2;
      } };
      await a.land.repairDo(1, 0);
      assert.deepEqual(state(), before, invalid);
    }
  });

  await test("两种岸上修理入口都按五点一份跨船扣料，修后战力和载重可存读", async () => {
    for (const workbench of [false, true]) {
      const a = await landSession(), target = a.ship(1);
      const input = async (_, max) => { assert.equal(max, 2); return max; };
      if (workbench) a.land.workbench = { repairAmount: input };
      else a.c.numpad = { input };
      for (const [index, field] of ["durability", "turn", "propulsion"].entries()) {
        const max = a.land.repairRows(target)[index].max;
        target[field] = max - 8;
        a.sea.b.fleetRecalc();
        a.crew(0).material = 1; a.crew(1).material = 2;
        await a.land.repairDo(1, index);
        assert.deepEqual([target[field], a.crew(0).material, a.crew(1).material], [max, 0, 1]);
        assert.equal(a.F.strength, M.fleetStrength(a.F));
        for (const i of [0, 1]) assert.equal(a.crew(i).loadTotal, a.sea.b.loadTotal(i));
      }
      const b = await restore(await snapshot(a.c));
      assert.deepEqual(b.ship(1).data, target.data);
      assert.deepEqual([b.crew(0).material, b.crew(1).material, b.F.strength], [0, 1, a.F.strength]);
    }
  });
}
