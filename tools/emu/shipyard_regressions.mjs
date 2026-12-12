import assert from "node:assert/strict";

export async function testShipyardTransactions({ M, test, withFakeDom, createBuildingHarness, loadTestSnapshot }) {
  const { ACTIVE, BUILDING } = M.ShipSlotFlag;
  const { MAX_CASH, DOCKED_CAPTAIN, PARTY_SLOTS } = M.GameConst;
  const tick = () => new Promise(resolve => setImmediate(resolve));
  const bench = (name, check) => test("Shipyard: " + name, () => withFakeDom(async ({ fakeBody, findAll }) => {
    const h = createBuildingHarness(fakeBody), { b, m, st } = h;
    const slot = i => M.heroOrDockSlot(m, i);
    const eco = m.currentPortEconomy().data;
    eco.buildDays = null;
    for (let i = 0; i < PARTY_SLOTS; i++) m.setPartyCrew(i, null);
    m.setPartyCrew(0, 1);
    const setup = (i, type, captain) => {
      Object.assign(m.ship(i).data, m.ship(40 + type).data, { name: "船" + i });
      const { turn, propulsion } = m.shipType(type);
      Object.assign(slot(i).data, { ship: i, flags: ACTIVE, crew: 10, guns: 0, turn, propulsion, maxDurability: 30, durability: 20 });
      Object.assign(m.crewSlot(i).data, { captain, water: 0, food: 0, material: 0, ammo: 0,
        cargoGoods: Array(5).fill(null), cargoAmts: Array(5).fill(0) });
      m.person(captain).role = captain ? 2 : 1;
      m.crewSlot(i).loadTotal = b.loadTotal(i);
    };
    setup(0, 0, 0);
    setup(1, 1, 1);
    b.fleetRecalc();
    const buttons = prefix => findAll(fakeBody, e => e.tagName === "BUTTON" && e.textContent.startsWith(prefix));
    const click = (prefix, index = 0) => {
      const btn = buttons(prefix).at(index);
      assert.ok(btn && !btn.disabled, "missing action " + prefix);
      btn.click();
    };
    const rows = () => fakeBody.querySelectorAll(".uw2-row-card");
    const visit = async (id = 2) => {
      const closed = b.enter(id);
      await tick();
      return async () => { click("关闭"); await closed; };
    };
    const reload = () => loadTestSnapshot(h, st.captureNamedState());
    await check({ ...h, eco, setup, slot, visit, click, rows, fakeBody, reload });
  }));

  for (const mode of ["sell", "deliver", "buy"]) {
    await bench(mode + " rejects an overflowing payment before changing ships, then accepts exact room", async h => {
      const { b, m, st, eco, setup, slot, visit, click, reload } = h;
      if (mode === "deliver") {
        setup(10, 1, 1);
        slot(10).flags = BUILDING;
        m.crewSlot(10).captain = b.port | DOCKED_CAPTAIN;
        eco.buildDays = 0;
      } else if (mode === "buy") {
        setup(0, 16, 0);
        m.usedShipCache(0).setShipTypes(0, 1);
      }
      const price = mode === "buy" ? Math.trunc((b.priceIndex() + 50) * m.shipType(1).price / 100) * 10 : 0;
      const gain = Math.trunc(b.shipPrice(0) / 2) - price;
      assert.ok(gain > 0);
      const action = { sell: "卖船（", buy: "买旧船（", deliver: "领取新船" }[mode];
      for (const overflow of [1, 0]) {
        b.money = MAX_CASH - gain + overflow;
        const close = await visit();
        if (mode !== "deliver") click(mode === "sell" ? "卖船" : "买旧船");
        const before = st.captureNamedState();
        click(action);
        if (overflow) assert.deepEqual(st.captureNamedState(), before, "lost a ship, order or payment");
        await close();
      }
      await reload();
      assert.equal(b.money, MAX_CASH);
      assert.equal(m.crewSlot(0).captain, m.globals.hero);
      assert.equal(m.ship(slot(0).ship).type, 1);
      assert.equal(b.fleetSlots().length, mode === "sell" ? 1 : 2);
      assert.equal(m.currentPortEconomy().data.buildDays, null);
      if (mode === "buy") assert.equal(m.usedShipCache(0).getShipTypes(0), null);
    });
  }

  await bench("switching ships cannot apply the previous ship's capacity to its escort", async h => {
    const { m, slot, visit, click, rows, reload } = h;
    slot(1).crew = 19;
    const before = structuredClone(m.ship(1).data);
    const close = await visit();
    click("改造"); click("积载比例变更");
    rows()[1].click();
    click("积载比例变更（");
    await close(); await reload();
    assert.deepEqual(m.ship(1).data, before);
    assert.equal(slot(1).crew, 19);
  });

  await bench("repair updates the fleet strength before a save while the yard is still open", async h => {
    const { m, visit, click } = h;
    const close = await visit();
    click("修理"); click("修理（");
    const fleet = M.heroFleet(m);
    assert.equal(fleet.strength, M.fleetStrength(fleet));
    await close();
  });

  for (const change of ["rename", "resize", "no room", "template"]) {
    await bench("protect other owners when editing an aliased ship: " + change, async h => {
      const { b, m, slot, visit, click, rows, fakeBody, reload } = h;
      const original = change === "template" ? 40 : 0;
      slot(1).ship = original;
      if (change === "no room") for (let i = 0; i < 40; i++) m.ship(i).type = 0;
      const other = structuredClone(m.ship(original).data), money = b.money;
      const close = await visit();
      click("改造"); rows()[1].click();
      if (change === "rename" || change === "template") {
        click("船名变更");
        fakeBody.querySelector(".uw2-input-block").value = "新船名";
        click("船名变更", -1);
      } else {
        click("积载比例变更"); click("+1"); click("积载比例变更（");
      }
      await close(); await reload();
      assert.deepEqual(m.ship(original).data, other);
      if (change === "no room") {
        assert.equal(slot(1).ship, original);
        assert.equal(b.money, money);
      } else {
        assert.notEqual(slot(1).ship, original);
        const edited = m.ship(slot(1).ship);
        assert.equal(edited.type, other.type);
        if (change === "resize") {
          assert.equal(edited.maxCrew, other.maxCrew + 1);
          assert.equal(edited.maxCargo, other.maxCargo - 1);
          assert.equal(b.money, money - m.shipType(other.type).price);
        } else assert.equal(edited.name, "新船名");
      }
    });
  }

  for (const order of [false, true]) {
    await bench("a stale quote cannot restore old cash on " + (order ? "order" : "purchase"), async h => {
      const { b, m, st, visit, click } = h;
      m.usedShipCache(0).setShipTypes(0, 1);
      const close = await visit();
      if (!order) click("买旧船");
      b.money = 0;
      const before = st.captureNamedState();
      click(order ? "签约造船" : "买旧船（");
      assert.deepEqual(st.captureNamedState(), before, "spent more cash than available");
      await close();
    });
  }

  for (const mode of ["sell escort", "sell flagship", "buy", "deliver"]) {
    await bench("redistribute cargo and preserve partial barrels: " + mode, async h => {
      const { b, m, c, slot, setup, eco, visit, click, rows, reload } = h;
      const sold = mode === "sell escort" ? 1 : 0;
      const src = m.crewSlot(sold), dst = m.crewSlot(1 - sold);
      Object.assign(src.data, { water: 37, food: 28, material: 3, ammo: 1,
        cargoGoods: [1, 2, null, 2, null], cargoAmts: [3, 4, 0, 2, 0] });
      Object.assign(dst.data, { water: 15, food: 14 });
      for (const i of b.fleetSlots()) m.crewSlot(i).loadTotal = b.loadTotal(i);
      if (mode === "buy") m.usedShipCache(0).setShipTypes(0, 1);
      if (mode === "deliver") {
        setup(10, 1, 1);
        slot(10).flags = BUILDING;
        m.crewSlot(10).captain = b.port | DOCKED_CAPTAIN;
        m.ship(10).maxCargo = 8;
        eco.buildDays = 0;
      }
      const close = await visit();
      assert.ok(M.canCaptureSave(c));
      if (mode === "buy") { click("买旧船"); click("买旧船（"); }
      else if (mode === "deliver") click("领取新船");
      else {
        click("卖船");
        rows()[sold].click();
        click("卖船（");
      }
      assert.equal(M.canCaptureSave(c), false, "cannot save before redistribution starts");
      await tick();
      assert.equal(M.canCaptureSave(c), false);
      click("一键装入舰队"); await tick();
      assert.ok(M.canCaptureSave(c));
      await close(); await reload();
      const sums = [0, 0, 0, 0, 0, 0];
      for (const i of b.fleetSlots()) {
        const cs = m.crewSlot(i);
        sums[0] += cs.water; sums[1] += cs.food; sums[2] += cs.material; sums[3] += cs.ammo;
        for (let k = 0; k < 5; k++) if (cs.getCargoGoods(k) !== null) sums[3 + cs.getCargoGoods(k)] += cs.getCargoAmts(k);
        assert.equal(cs.loadTotal, b.loadTotal(i));
        assert.ok(b.cargoUsed(i) <= m.ship(slot(i).ship).maxCargo);
      }
      assert.deepEqual(sums, [52, 42, 3, 1, 3, 6]);
      assert.equal(m.crewSlot(0).captain, m.globals.hero);
      assert.equal(m.heroPerson().role, 1);
      assert.equal(m.person(1).role, mode.startsWith("sell") ? 6 : 2);
    });
  }
}
