import assert from "node:assert/strict";

// Exercise the UI prices, quantity limits, cash and goods together, not just arithmetic helpers.
export async function testPortEconomy({ M, test, withFakeDom, createBuildingHarness, loadTestSnapshot }) {
  const bench = (name, check) => test("Port economy: " + name, () => withFakeDom(async dom => {
    const h = createBuildingHarness(dom.fakeBody), { b, m } = h;
    const flag = M.fleetShipSlot(M.heroFleet(m), 0);
    flag.ship = 0; flag.crew = 10; m.ship(0).maxCargo = 420; m.ship(0).maxCrew = 100;
    const cs = m.crewSlot(0);
    cs.water = cs.food = cs.material = cs.ammo = 0;
    for (let i = 0; i < 5; i++) { cs.setCargoGoods(i, null); cs.setCargoAmts(i, 0); }
    const cls = (c, root = dom.fakeBody) => dom.findAll(root, e => e.classList?.contains(c));
    const tab = name => cls("uw2-tab-btn").find(btn => btn.textContent === name).click();
    const button = name => dom.findAll(dom.fakeBody, el => el.tagName === "BUTTON" && el.textContent === name)[0];
    const read = () => Array.from({ length: 5 }, (_, i) => [cs.getCargoGoods(i), cs.getCargoAmts(i)]).filter(([g]) => g !== null);
    const visit = async id => { const closed = b.enter(id); await new Promise(r => setImmediate(r)); return { closed }; };
    const close = async v => { button("关闭").click(); await v.closed; };
    const reload = () => loadTestSnapshot(h, h.st.captureNamedState());
    await check({ ...h, cs, flag, cls, tab, button, read, visit, close, reload });
  }));

  await bench("bank: a partial repayment restores the last coins of credit across reload", async ({ b, m, button, visit, close, reload }) => {
    const bank = new M.Bank(b);
    m.heroInfo().rank = 0;
    b.money = 5000;
    bank.store(-1000, "loan");
    for (const amount of [1, 99, 100]) {
      const before = bank.money;
      bank.store(bank.bal + amount, "repay");
      bank.money -= amount;
      await reload();
      const v = await visit(8);
      button("贷款").click();
      button("全部")?.click();
      button("确认贷款")?.click();
      assert.deepEqual([bank.money, bank.bal], [before, -1000], "available credit " + amount);
      assert.equal(button("确认贷款"), undefined);
      await close(v);
    }
  });

  await bench("bank: withdraw all respects the exact cash limit", async ({ b, button, visit, close, reload }) => {
    const bank = new M.Bank(b);
    for (const space of [1, 99, 100, 250]) {
      bank.money = M.GameConst.MAX_CASH - space;
      bank.store(5000);
      const v = await visit(8);
      button("提款").click();
      button("全部")?.click();
      button("确认提款")?.click();
      await close(v);
      await reload();
      assert.deepEqual([bank.money, bank.bal], [M.GameConst.MAX_CASH, 5000 - space]);
    }
  });

  for (const [action, initial, changed] of [["存款", 0, 999990], ["提款", 5000, 200], ["还款", -5000, -200]]) {
    await bench("bank: changed balance before confirmation of " + action, async ({ b, button, visit, close }) => {
      const bank = new M.Bank(b);
      bank.money = 10000;
      bank.store(initial, initial < 0 ? "loan" : "normal");
      const v = await visit(8);
      button(action).click();
      button("全部").click();
      bank.store(changed, changed < 0 ? "repay" : "normal");
      button("确认" + action).click();
      assert.deepEqual([bank.money, bank.bal], [10000, changed]);
      await close(v);
    });
  }

  for (const [id, title, key] of [[0, "投资", "commerceInvest"], [2, "工业投资", "industryInvest"]]) {
    for (const changed of ["cash", "cap", "exact"]) {
      await bench(key + " validates live funds and monthly cap: " + changed, async ({ b, m, cls, tab, visit, close, reload }) => {
        m.globals.port = 49;
        const port = m.port(49), eco = m.portEconomy(49);
        m.heroPerson().face &= ~7;
        port.region = 6;
        eco.data.influence.splice(0, 6, 74, 26, 0, 0, 0, 0);
        eco[key] = M.GameConst.MAX_INVEST - 1000;
        b.money = 1000;
        const v = await visit(id);
        tab(title);
        const action = cls("uw2-btn-primary").find(e => e.textContent === title);
        assert.ok(action && !action.disabled);
        if (changed === "cash") b.money--;
        if (changed === "cap") eco[key]++;
        const state = () => [b.money, eco[key], [...eco.data.influence], port.region, structuredClone(m.heroInfo().data)];
        const before = state();
        action.click(); await close(v);
        if (changed !== "exact") assert.deepEqual(state(), before);
        else {
          assert.equal(b.money, 0);
          assert.equal(eco[key], M.GameConst.MAX_INVEST);
          assert.ok(eco.getInfluence(0) >= 75);
          assert.equal(port.region & 7, 0);
          assert.ok(m.heroInfo().tradeFame > before[4].tradeFame);
        }
        const after = state(); await reload(); assert.deepEqual(state(), after);
      });
    }
  }

  const setSupply = (cls, k, amount) => {
    const input = cls("uw2-input-num-sm")[k];
    input.value = String(amount); input.dispatch("change", {});
  };
  const confirmSupplies = cls => cls("uw2-btn").find(el => el.textContent.startsWith("确认补给")).click();

  for (const blocked of ["no driver", "no water", "crew reassigned"]) {
    await bench("failed departure preserves the pending supplies: " + blocked, async ({ b, m, cs, flag, scene, cls, button, visit, close, reload }) => {
      cs.lookRatio = blocked === "no driver" ? 0 : 50;
      cs.water = blocked === "no water" ? 0 : 51;
      cs.food = 3; cs.material = 4;
      m.portEconomy(0).setPrices(2, 100);
      const before = b.money;
      let attempts = 0;
      scene.departFromPort = async () => { attempts++; return false; };
      const v = await visit(3);
      setSupply(cls, 1, 5); setSupply(cls, 2, 1);
      if (blocked === "crew reassigned") flag.crew = 0;
      button("出航").click();
      await Promise.resolve();
      assert.deepEqual([attempts, b.money, cs.food, cs.material], [0, before, 3, 4]);
      confirmSupplies(cls);
      await close(v); await reload();
      assert.deepEqual([b.money, cs.food, cs.material], [before - 150, 53, 1]);
      assert.equal(cs.loadTotal, b.loadTotal(0));
    });
  }

  for (const changed of ["other hold full", "stock", "ship", "price", "negative cash"]) {
    await bench("wharf rechecks the entire order before writing: " + changed, async ({ b, m, cs, flag, cls, visit, close }) => {
      const other = M.fleetShipSlot(M.heroFleet(m), 1);
      Object.assign(other.data, flag.data, { ship: 1 });
      Object.assign(m.crewSlot(1).data, structuredClone(cs.data), { captain: 1 });
      m.ship(1).maxCargo = 20;
      m.portEconomy(0).setPrices(2, 100);
      const v = await visit(3);
      setSupply(cls, 1, 2); setSupply(cls, 5, 3);
      if (changed === "other hold full") {
        m.crewSlot(1).setCargoGoods(0, 1); m.crewSlot(1).setCargoAmts(0, 18);
      }
      if (changed === "stock") m.crewSlot(1).food = 50;
      if (changed === "ship") other.ship = 2;
      if (changed === "price") m.portEconomy(0).setPrices(2, 150);
      if (changed === "negative cash") b.money = -1;
      const state = () => [b.money, structuredClone(cs.data), structuredClone(m.crewSlot(1).data)];
      const before = state();
      confirmSupplies(cls);
      assert.deepEqual(state(), before);
      await close(v);
    });
  }

  await bench("changing supplies preserves partial barrels and persists the actual load", async ({ b, m, cs, cls, visit, close, reload }) => {
    m.party.waterRation = 50; m.party.foodRation = 50;
    cs.water = 59; cs.food = 57;
    const v = await visit(3);
    assert.ok(cls("uw2-pill").some(el => el.textContent === "9 天"), "each stock covers nine days at six units a day");
    setSupply(cls, 2, 1); confirmSupplies(cls);
    assert.deepEqual([cs.water, cs.food, cs.material], [59, 57, 1]);
    assert.equal(cs.loadTotal, b.loadTotal(0));
    setSupply(cls, 0, 6); setSupply(cls, 1, 4); confirmSupplies(cls);
    await close(v); await reload();
    assert.deepEqual([cs.water, cs.food], [69, 47]);
    assert.equal(cs.loadTotal, b.loadTotal(0));
  });

  await bench("buying after a hole keeps one row; split rows also sell at the aggregate price", async ({ b, m, cs, cls, tab, read, visit, close, reload }) => {
    const market = new M.Market(b), a = market.reg.getBuyGoods(0), g = market.reg.getBuyGoods(1);
    const v = await visit(0);
    const buy = (index, n) => {
      const list = cls("uw2-pane")[0];
      cls("uw2-row-card", list)[index].click();
      const slider = cls("uw2-slider")[0];
      slider.value = String(n); slider.dispatch("input", {});
      cls("uw2-btn-primary").at(-1).click();
    };
    buy(0, 10); buy(1, 20);
    assert.deepEqual(read(), [[a, 10], [g, 20]]);
    assert.equal(cs.loadTotal, b.loadTotal(0));
    tab("卖出"); cls("uw2-btn-primary").at(-1).click();
    assert.equal(cs.loadTotal, b.loadTotal(0));
    tab("买进"); buy(1, 3);
    assert.deepEqual(read(), [[g, 23]]);
    // Two cargo slots can contain the same good.
    cs.setCargoGoods(0, g); cs.setCargoAmts(0, 3);
    cs.setCargoGoods(1, g); cs.setCargoAmts(1, 20);
    await reload(); tab("卖出");
    const price = market.sellPrice(g), before = b.money, slider = cls("uw2-slider")[0];
    assert.equal(Number(slider.max), 23);
    slider.value = "1"; slider.dispatch("input", {});
    cls("uw2-btn-primary").at(-1).click(); await reload();
    assert.deepEqual([read(), b.money - before], [[[g, 22]], price]);
    await close(v);
  });
  for (const [label, units, extra] of [
    ["full wallet", 0, 0], ["one coin short", 0, -1],
    ["partial batch", 2, 1], ["exact proceeds", 10, 0], ["ordinary sale", 20, 0],
  ]) {
    await bench("market: " + label, async ({ b, cs, cls, tab, visit, close, reload }) => {
      const cap = M.GameConst.MAX_CASH;
      const market = new M.Market(b), code = market.reg.getBuyGoods(0), price = market.sellPrice(code);
      assert.ok(price > 1);
      cs.setCargoGoods(0, code); cs.setCargoAmts(0, 10);
      const room = extra < 0 ? price - 1 : price * units + extra;
      b.money = cap - room; const before = b.money;
      const v = await visit(0); tab("卖出");
      const slider = cls("uw2-slider")[0], action = cls("uw2-btn-primary").at(-1);
      const max = Math.min(10, Math.floor(room / price));
      assert.equal(Number(slider.max), max); assert.equal(Boolean(action.disabled), !max);
      if (max) action.click();
      if (max) assert.ok(cls("uw2-modal-footer")[0].children.some(el => el.textContent.includes("+" + max * price)));
      await reload();
      assert.deepEqual([cs.getCargoAmts(0), b.money - before], [10 - max, price * max]);
      await close(v);
    });
  }
  for (const [label, room, succeeds] of [
    ["full wallet", 0, false], ["one coin short", 2499, false],
    ["exact receipts", 2500, true], ["ordinary sale", 5000, true],
  ]) {
    await bench("indivisible item: " + label, async ({ m, b, cls, tab, visit, close, reload }) => {
      const cap = M.GameConst.MAX_CASH;
      for (let i = 0; i < M.GameConst.INV_SLOTS; i++) m.setInventory(i, null);
      const id = 24; m.setInventory(0, id); m.item(id).kindFlags &= ~0x10;
      m.item(id).priceDiv100 = 50; m.item(id).power = 1;
      b.money = cap - room; const before = b.money, v = await visit(9); tab("卖出");
      const sell = cls("uw2-btn-primary").at(-1);
      assert.ok(sell.textContent.includes("2,500")); assert.equal(!!sell.disabled, !succeeds);
      // Programmatic clicks in this fake DOM also exercise the guard at commit time.
      sell.click();
      if (succeeds) assert.ok(cls("uw2-modal-footer")[0].children.some(el => el.textContent.includes("+2,500")));
      await reload(); assert.deepEqual([m.inventory(0), b.money - before], [succeeds ? null : id, succeeds ? 2500 : 0]);
      await close(v);
    });
  }
  for (const [money, expected] of [[44 * 2, 2], [44 * 65536 - 1, 40], [44 * 65536, 40], [44 * 65536 + 132, 40]]) {
    await bench("crew offer and payment at " + money, async ({ c, m, b, flag, cls, button, reload }) => {
      m.portEconomy(0).commerce = 780; m.heroInfo().rank = 9; m.globals.dailyFlags &= ~1;
      b.money = money; b.tvA = 26;
      const oldCrew = flag.crew;
      const closed = c.ui.workbenches.runTavern(b, Uint8Array.of(0), 0, async () => {});
      await new Promise(r => setImmediate(r));
      assert.equal(Number(cls("uw2-slider")[0].max), expected);
      button("最大").click();
      const commit = cls("uw2-btn-primary").find(el => el.textContent.includes("水手"));
      assert.ok(commit && !commit.disabled); commit.click();
      assert.deepEqual([b.money, flag.crew], [money - expected * 44, oldCrew + expected]);
      assert.equal(m.crewSlot(0).loadTotal, b.loadTotal(0));
      await reload(); assert.equal(b.money, money - expected * 44);
      cls("uw2-tab-btn")[1].click();
      button("+1").click();
      cls("uw2-btn-primary").find(el => el.textContent.includes("水手")).click();
      assert.equal(flag.crew, oldCrew + expected - 1);
      assert.equal(m.crewSlot(0).loadTotal, b.loadTotal(0));
      button("关闭").click(); await closed;
    });
  }
  await bench("stale market sale cannot remove goods or shift prices without full payment", async ({ b, cs, cls, tab, visit, close }) => {
    const market = new M.Market(b), code = market.reg.getBuyGoods(0);
    cs.setCargoGoods(0, code); cs.setCargoAmts(0, 10);
    const v = await visit(0); tab("卖出");
    const oldButton = cls("uw2-btn-primary").at(-1), prices = () => Array.from({ length: 10 }, (_, i) => market.eco.getPrices(i));
    const prev = prices();
    b.money = M.GameConst.MAX_CASH - 1;
    oldButton.click();
    assert.deepEqual([cs.getCargoAmts(0), b.money, prices()], [10, M.GameConst.MAX_CASH - 1, prev]);
    await close(v);
  });
  await bench("a stale item quote or zero-price item cannot consume inventory", async ({ b, m, cls, tab, visit, close }) => {
    const id = 24;
    for (let i = 0; i < M.GameConst.INV_SLOTS; i++) m.setInventory(i, null);
    m.setInventory(0, id); m.item(id).kindFlags &= ~0x10; m.item(id).power = 1; m.item(id).priceDiv100 = 50;
    const v = await visit(9); tab("卖出");
    const old = cls("uw2-btn-primary").at(-1); b.money = M.GameConst.MAX_CASH - 1; old.click();
    assert.deepEqual([m.inventory(0), b.money], [id, M.GameConst.MAX_CASH - 1]);
    m.item(id).priceDiv100 = 1; tab("卖出");
    const free = cls("uw2-btn-primary").at(-1);
    assert.equal(free.disabled, true); free.click();
    assert.deepEqual([m.inventory(0), b.money], [id, M.GameConst.MAX_CASH - 1]); await close(v);
  });
  await bench("automatic stowage keeps the only free commodity row available for a new kind", async ({ b, m, cs, flag, button, read, reload }) => {
    const second = M.fleetShipSlot(M.heroFleet(m), 1), other = m.crewSlot(1);
    Object.assign(second.data, flag.data, { ship: 1 });
    Object.assign(other.data, structuredClone(cs.data), { captain: 1 });
    for (let j = 0; j < 5; j++) {
      if (j < 4) { cs.setCargoGoods(j, j); cs.setCargoAmts(j, 1); }
      other.setCargoGoods(j, j + 5); other.setCargoAmts(j, 1);
    }
    m.ship(0).maxCargo = 5; m.ship(1).maxCargo = 7;
    const goods = [0x80, 5, 12], amt = [1, 1, 1];
    const closed = b.leftovers({ goods, amt });
    button("一键装入舰队").click();
    assert.deepEqual(amt, [0, 0, 0]);
    await closed; await reload();
    assert.deepEqual(read().at(-1), [12, 1]);
    assert.deepEqual([other.water, other.getCargoAmts(0)], [10, 2]);
    for (const i of [0, 1]) assert.equal(b.cargoUsed(i), m.ship(i).maxCargo);
  });
  await bench("trade-in / prize cargo can auto-stow into an old split stack", async ({ b, cs, button, read, reload }) => {
    const code = 12, goods = new Array(9).fill(null), amt = new Uint16Array(9);
    goods[0] = code; amt[0] = 1;
    cs.setCargoGoods(0, code); cs.setCargoAmts(0, 3); cs.setCargoGoods(1, code); cs.setCargoAmts(1, 20);
    await reload();
    const closed = b.leftovers({ goods, amt });
    button("一键装入舰队").click(); await closed;
    await reload();
    assert.deepEqual([read(), goods[0], amt[0]], [[[code, 24]], null, 0]);
  });
  await bench("merging legacy stacks frees a commodity row in the same automatic load", async ({ b, cs, button, read }) => {
    for (const [i, code] of [12, 12, 2, 3, 4].entries()) { cs.setCargoGoods(i, code); cs.setCargoAmts(i, 1); }
    const goods = [12, 13, 12], amt = [1, 1, 1];
    const closed = b.leftovers({ goods, amt });
    button("一键装入舰队").click();
    assert.deepEqual(amt, [0, 0, 0]);
    await closed;
    assert.deepEqual(read(), [[12, 4], [13, 1], [2, 1], [3, 1], [4, 1]]);
  });
  await bench("automatic stowage splits a large stack without blocking a second type", async ({ b, m, cs, flag, button }) => {
    const other = m.crewSlot(1);
    Object.assign(M.fleetShipSlot(M.heroFleet(m), 1).data, flag.data, { ship: 1 });
    Object.assign(other.data, structuredClone(cs.data), { captain: 1 });
    for (const [i, code] of [1, 2, 3, 12, 13].entries()) { cs.setCargoGoods(i, code); cs.setCargoAmts(i, 1); }
    for (let i = 0; i < 4; i++) { other.setCargoGoods(i, i); other.setCargoAmts(i, 1); }
    m.ship(0).maxCargo = 7; m.ship(1).maxCargo = 6;
    const goods = [12, 13], amt = [3, 1];
    const closed = b.leftovers({ goods, amt });
    button("一键装入舰队").click();
    assert.deepEqual(amt, [0, 0]);
    await closed;
    assert.deepEqual([cs.getCargoAmts(3), cs.getCargoAmts(4), other.getCargoGoods(4), other.getCargoAmts(4)], [2, 2, 12, 2]);
  });
}
