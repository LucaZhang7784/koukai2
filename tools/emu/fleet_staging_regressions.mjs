import fs from "node:fs";
import assert from "node:assert/strict";

// Optional read-only V2 fixture; CI doesn't depend on a player's save.
export async function testFleetStaging({ M, test, withFakeDom, createHubHarness }) {
  const json = p => JSON.parse(fs.readFileSync(p, "utf8"));
  const fixture = process.env.UW2_FLEET_TEST_SLOT;
  const harness = () => {
    const { cmd, m } = createHubHarness(M);
    if (fixture) {
      cmd.st.restoreCurrentState(M.namedWorldFromSave(M.validateSaveSlot(json(fixture)).state));
      cmd.b.fleetSlots = () => {
        const L = [];
        for (let i = 0; i < M.GameConst.FLEET_SHIPS; i++) {
          if ((M.heroOrDockSlot(m, i).flags & M.ShipSlotFlag.STATE_MASK) === M.ShipSlotFlag.ACTIVE) L.push(i);
        }
        return L;
      };
    } else {
      m.crewSlot(0).water = 833; m.crewSlot(0).food = 1018;
      m.ship(0).maxCargo = 420;
    }
    return { cmd, m };
  };
  const controls = ({ findAll, fakeBody }) => {
    const button = (root, name) => findAll(root, el => el.tagName === "BUTTON" && el.textContent === name)[0];
    return {
      crew: label => button(findAll(fakeBody, el => el.classList?.contains("uw2-fleet-crew-top"))[0], label).click(),
      cargo: (name, n) => {
        const input = findAll(fakeBody, el => el.classList?.contains("uw2-fleet-cargo-num") && el.getAttribute("aria-label") === name + "数量")[0];
        input.value = String(n); input.dispatch("change");
      },
      select: i => findAll(fakeBody, el => el.classList?.contains("uw2-fleet-ship-row"))[i].click(),
      click: name => button(fakeBody, name).click(),
    };
  };

  await test("Crew pay: only a raise that will be paid can increase loyalty", () => withFakeDom(async dom => {
    const { cmd, m } = createHubHarness(M);
    cmd.c.state = cmd.st; cmd.m = m;
    const orders = new M.Commands({ c: cmd.c });
    cmd.wageTerms = orders.wageTerms.bind(orders);
    cmd.applyWage = orders.applyWage.bind(orders);
    const mate = m.person(1);
    mate.loyalty = 20;
    M.setPartySalaryUnit(m, 1, 12);
    const hub = M.runDomInfoHub(cmd, M.INFO_HUB_TAB.PERSON);
    const cls = name => dom.findAll(dom.fakeBody, el => el.classList?.contains(name));
    cls("uw2-row-card")[1].click();
    const submit = value => {
      const input = cls("uw2-amount-input")[0];
      input.valueAsNumber = value; input.dispatch("input");
      const preview = cls("uw2-kv-val").map(el => el.textContent).find(t => t?.includes("→"));
      cls("uw2-order-wage-form")[0].dispatch("submit", { preventDefault() {} });
      return preview;
    };
    for (const v of [125, 129, 129]) {
      assert.equal(submit(v), undefined);
      assert.deepEqual([cmd.wageTerms(1).current, mate.loyalty], [120, 20]);
    }
    const stale = cmd.wageTerms(1);
    assert.equal(submit(139), "20 → 22");
    assert.deepEqual([cmd.wageTerms(1).current, mate.loyalty], [130, 22]);
    cmd.applyWage(stale, 139);
    assert.deepEqual([cmd.wageTerms(1).current, mate.loyalty], [130, 22]);
    controls(dom).click("关闭"); await hub;
    cmd.st.restoreCurrentState(cmd.st.captureNamedState());
    assert.deepEqual([cmd.wageTerms(1).current, m.person(1).loyalty], [130, 22]);
  }));

  await test("Crew pay: no changes to a replacement, missing person, locked or invalid wage", () => {
    const { cmd, m } = createHubHarness(M);
    cmd.c.state = cmd.st;
    const orders = new M.Commands({ c: cmd.c });
    const mate = m.person(1);
    mate.loyalty = 50; M.setPartySalaryUnit(m, 1, 12);
    for (const val of [0, -1, 119, 120, NaN, Infinity]) {
      orders.applyWage(orders.wageTerms(1), val);
      assert.deepEqual([orders.wageTerms(1).current, mate.loyalty], [120, 50]);
    }
    const stale = orders.wageTerms(1);
    mate.loyalty = 80;
    orders.applyWage(stale, 200);
    assert.deepEqual([orders.wageTerms(1).current, mate.loyalty], [120, 80]);
    mate.loyalty = 50;
    m.setPartyCrew(1, 7);
    orders.applyWage(stale, 200);
    orders.applyWage(orders.wageTerms(1), 200);
    assert.deepEqual([m.party.salaryUnits[0], m.party.salaryUnits[1], mate.loyalty], [0, 12, 50]);
  });

  await test("Fleet staging: automatic reload leaves the last commodity slot for goods", () => withFakeDom(async dom => {
    const { cmd, m } = createHubHarness(M);
    const { cargo, select, click } = controls(dom);
    for (const i of [0, 1]) {
      const s = m.crewSlot(i);
      for (let j = 0; j < 5; j++) { s.setCargoGoods(j, j + i * 5); s.setCargoAmts(j, 1); }
      m.ship(i).maxCargo = cmd.b.cargoUsed(i);
    }
    const before = m.crewSlot(1).water;
    const closed = M.runDomFleetHub(cmd);
    select(1); cargo("水", before / 10 - 1);
    select(0); cargo("货物#4", 0);
    assert.equal(m.crewSlot(0).getCargoGoods(4), null);
    click("一键装回舰队");
    assert.deepEqual([m.crewSlot(0).getCargoGoods(4), m.crewSlot(1).water], [4, before]);
    assert.deepEqual(cmd.st.captureNamedState(), cmd.st.captureNamedState(false));
    click("关闭"); await closed;
  }));

  await test("Fleet staging: hidden/pagehide saves the latest settled allocation, not a half-empty ship", () => withFakeDom(async dom => {
    const { cmd, m } = harness();
    const { fakeWin, fakeDoc, fakeBody } = dom;
    // Use an event target for document lifecycle events, just like the mock window.
    fakeDoc.addEventListener = fakeBody.addEventListener;
    fakeDoc.removeEventListener = fakeBody.removeEventListener;
    const { crew, cargo, click, select } = controls(dom);
    const counts = model => [0, 1].map(i => M.heroOrDockSlot(model, i).crew);
    const before = counts(m), water = m.crewSlot(0).water, food = m.crewSlot(0).food;
    const rt = { year: 34, month: 0, day: 9, time: 24 };
    let persisted, lastReason;
    const ctx = { state: cmd.st, rt, saveStore: { saveNamed(index, snapshot, logs) {
      persisted = JSON.stringify(M.createNamedSaveSlot(index,snapshot,logs));
    } } };
    const keep = new M.TabKeepAlive({ isBrowser: false, autoSaveIntervalMs: 0, minAutoSaveGapMs: 0, canAutoSave: () => true,
      performAutoSave: reason => { lastReason = reason; return M.saveEmergencyAutoSnapshot(ctx); } });
    const reload = () => {
      const restored = M.GameState.fromCurrentState(M.namedWorldFromSave(JSON.parse(persisted).state));
      return restored.model;
    };
    try {
      const closed = M.runDomFleetHub(cmd);
      crew("-1"); select(1); crew("+1"); // Complete one transfer before starting the unfinished batch.
      const settled = [before[0] - 1, before[1] + 1];
      assert.deepEqual(counts(m), settled);
      select(0); crew("-10"); cargo("水", 0); cargo("粮食", 0);
      const cash = m.globals.money + 77; m.globals.money = cash;
      const ration = cmd.setWaterRation;
      cmd.setWaterRation = n => { ration(n); m.party.waterRation = n; };
      click("舰队统筹");
      const waterCard = dom.findAll(fakeBody, el => el.classList?.contains("uw2-order-ration-card"))[0];
      dom.findAll(waterCard, el => el.tagName === "BUTTON" && el.textContent === "50%")[0].click();
      click("舰船整备");
      fakeDoc.hidden = true; fakeBody.dispatch("visibilitychange");
      assert.equal(lastReason, "hidden");
      const hidden = reload();
      assert.deepEqual(counts(hidden), settled, "latest committed crew arrangement, not the pool or modal-entry state");
      assert.equal(hidden.crewSlot(0).water, water);
      assert.equal(hidden.crewSlot(0).food, food);
      assert.equal(hidden.globals.money, cash, "independent state changes still save during staging");
      assert.equal(hidden.party.waterRation, 50, "the ration selected while a batch is pending is committed");
      assert.equal(M.heroOrDockSlot(m, 0).crew, settled[0] - 10, "saving must not disturb an open editor");
      fakeWin.dispatch("pagehide");
      assert.equal(lastReason, "pagehide");
      assert.equal(reload().crewSlot(0).water, water);
      // Settle the crew on the other ship while both supplies are still pending.
      select(1); crew("+10"); fakeWin.dispatch("pagehide");
      const moved = [settled[0] - 10, settled[1] + 10];
      assert.deepEqual(counts(reload()), moved);
      assert.equal(reload().crewSlot(0).food, food);
      select(0); cargo("水", Math.trunc(water / 10)); cargo("粮食", Math.trunc(food / 10));
      click("关闭");
      await closed;
      fakeWin.dispatch("pagehide");
      assert.deepEqual(counts(reload()), moved);
      // Confirmed dismiss/discard becomes authoritative, unlike an unconfirmed transfer.
      const again = M.runDomFleetHub(cmd);
      crew("-1"); cargo("水", Math.trunc(water / 10) - 1); click("关闭");
      click("解雇并关闭"); await Promise.resolve();
      click("放弃剩余"); await again;
      fakeWin.dispatch("pagehide");
      assert.deepEqual(counts(reload()), [moved[0] - 1, moved[1]]);
      assert.equal(reload().crewSlot(0).water, water - 10);
    } finally { keep.dispose(); }
  }));

  await test("Fleet staging: unloading the last whole water/food barrel preserves its raw remainder", () => withFakeDom(async dom => {
    const { cmd, m } = harness();
    const { cargo, click } = controls(dom);
    const closed = M.runDomFleetHub(cmd), cs = m.crewSlot(0);
    for (const [name, field] of [["水", "water"], ["粮食", "food"]]) {
      const raw = cs[field];
      assert.ok(raw > 10 && raw % 10 > 0);
      cargo(name, 0);
      assert.equal(cs[field], raw % 10, "only whole barrels entered staging");
      cargo(name, Math.trunc(raw / 10));
      assert.equal(cs[field], raw, "no units lost on an unload/reload round trip");
    }
    click("关闭"); await closed;
  }));
  await test("Fleet staging: move one unit from a loaded legacy split commodity without losing its other stack", () => withFakeDom(async dom => {
    const { cmd, m } = harness(), { click, select } = controls(dom);
    const src = m.crewSlot(0), dst = m.crewSlot(1), code = 12;
    for (const s of [src, dst]) for (let i = 0; i < 5; i++) { s.setCargoGoods(i, null); s.setCargoAmts(i, 0); }
    src.setCargoGoods(0, code); src.setCargoAmts(0, 3);
    src.setCargoGoods(1, code); src.setCargoAmts(1, 20);
    cmd.st.restoreCurrentState(cmd.st.captureNamedState());
    const closed = M.runDomFleetHub(cmd);
    const inputs = () => dom.findAll(dom.fakeBody, el => el.classList?.contains("uw2-fleet-cargo-num"));
    const send = (el, n) => { el.value = String(n); el.dispatch("change"); };
    const row = inputs().find(el => Number(el.value) === 23);
    assert.ok(row, "quantity editor shows both old physical rows as one good");
    const label = row.getAttribute("aria-label");
    send(row, 22); select(1); send(inputs().find(el => el.getAttribute("aria-label") === label), 1);
    click("关闭"); await closed;
    cmd.st.restoreCurrentState(cmd.st.captureNamedState());
    const stacks = s => Array.from({ length: 5 }, (_, i) => [s.getCargoGoods(i), s.getCargoAmts(i)]).filter(([id]) => id === code);
    assert.deepEqual([stacks(src), stacks(dst)], [[[code, 22]], [[code, 1]]]);
  }));
}
