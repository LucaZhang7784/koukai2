import assert from "node:assert/strict";

export async function testTreasureAndReports({ M, test, withFakeDom, createBuildingHarness, loadTestSnapshot }) {
  const { FOUND, KNOWN, REPORTED, SEEN_AT_SEA } = M.DiscoveryFlag;
  const { MAX_CASH, INV_SLOTS } = M.GameConst;
  const map = M.ItemId.TREASURE_MAP_FIRST, item = M.ItemId.TREASURE_DISCOVERY_BASE;
  const index = M.WorldConst.MAP_DISCOVERIES - 1;
  const bench = (name, check) => test("Exploration: " + name, () => withFakeDom(async ({ fakeBody, findAll }) => {
    const h = createBuildingHarness(fakeBody), { c, b, m, st, scene } = h;
    const d = m.discovery(index);
    m.item(map).power = index;
    d.flags = FOUND; d.item = item;
    for (let i = 0; i < INV_SLOTS; i++) m.setInventory(i, null);
    const reload = () => loadTestSnapshot(h, st.captureNamedState());
    const atHouse = async (kind, tab) => {
      const n = m.noble(0);
      n.port = 0; n.kind = kind; n.flags = M.NobleFlag.CONTRACTED;
      const visit = b.enter(7);
      await new Promise(resolve => setImmediate(resolve));
      const buttons = () => findAll(fakeBody, e => e.tagName === "BUTTON");
      buttons().filter(e => e.classList.contains("uw2-tab-btn"))[tab].click();
      return {
        confirm: () => buttons().findLast(e => e.classList.contains("uw2-btn-primary")).click(),
        close: async () => { buttons().find(e => e.textContent === "关闭").click(); await visit; },
      };
    };
    const quest = () => {
      m.globals.commonChap = 11;
      M.writeStoryValue(m.runtime.story.common, "contractKind", 11);
      const work = M.getWorkState(m);
      work.targetItemWord = item; work.targetPerson = 79;
      b.talkPerson = b.talkClear = b.crewSpeaks = () => {};
      b.closeTalk = b.wait = async () => {};
      c.message = () => {};
      c.menu.yesNo = async () => true;
      return { ...scene, st, b, landFlag: 1 };
    };
    await check({ ...h, d, reload, quest, atHouse });
  }));

  await bench("discarded map does not consume the site, a replacement works in a full pack", async h => {
    const { m, b, d, reload, quest } = h;
    const land = new M.Land(quest());
    for (let i = 0; i < INV_SLOTS - 1; i++) m.setInventory(i, 1);
    b.money = 2000;
    await b.questItem();
    assert.equal(m.inventory(INV_SLOTS - 1), map);
    M.discardInventorySlot(m, INV_SLOTS - 1);
    m.globals.discoveryId = index;
    await land.search();
    assert.equal(d.flags, FOUND | KNOWN);
    assert.equal(m.inventory(INV_SLOTS - 1), null);
    await b.questItem();
    assert.equal(b.money, 0);
    assert.equal(m.inventory(INV_SLOTS - 1), map);
    await land.search();
    assert.equal(d.flags, FOUND | KNOWN | REPORTED);
    await reload();
    assert.equal(m.inventory(INV_SLOTS - 1), item);
    assert.ok(m.discovery(index).flags & REPORTED);
  });

  await bench("a replacement map reopens only the mistaken claim in an old active contract", async h => {
    const { m, b, d, quest, reload } = h;
    const scene = quest();
    d.flags |= KNOWN | REPORTED;
    m.discovery(index - 1).flags = KNOWN | REPORTED | FOUND;
    await reload();
    scene.nearAdmirals = () => [79];
    const picks = [0, -1];
    b.listSel = () => ({ select: async () => picks.shift() ?? -1 });
    const cash = b.money;
    await M.seaNegotiate(scene);
    assert.equal(b.money, cash - 1000);
    assert.equal(m.inventory(0), map);
    assert.equal(m.discovery(index).flags, KNOWN | FOUND);
    assert.equal(m.discovery(index - 1).flags, KNOWN | REPORTED | FOUND);
    m.globals.discoveryId = index;
    await new M.Land(scene).search();
    await reload();
    assert.equal(m.inventory(0), item);
  });

  for (const where of ["tavern", "sea"]) {
    await bench("do not resell a spent map to the treasure holder at " + where, async h => {
      const { quest, m, d, b } = h;
      const scene = quest();
      m.setInventory(1, item);
      d.flags |= KNOWN | REPORTED;
      const before = b.money;
      if (where === "sea") {
        scene.nearAdmirals = () => [79];
        const picks = [0, -1];
        b.listSel = () => ({ select: async () => picks.shift() ?? -1 });
        await M.seaNegotiate(scene);
      } else await b.questItem();
      assert.equal(b.money, before);
      assert.equal(m.inventory(0), null);
      assert.equal(m.inventory(1), item);
    });
  }

  await bench("treasure map appraisal accepts the exact fee and rejects a vanished map", async h => {
    const { b, m, atHouse } = h;
    b.money = 20001; m.setInventory(4, map);
    let panel = await atHouse(1, 3);
    m.setInventory(4, null);
    panel.confirm();
    assert.equal(b.money, 20001);
    await panel.close();
    m.setInventory(4, map);
    for (const cash of [19999, 20000]) {
      b.money = cash;
      panel = await atHouse(1, 3);
      panel.confirm(); await panel.close();
      assert.equal(b.money, cash < 20000 ? cash : 0);
    }
  });

  for (const kind of [0, 1]) {
    await bench("preserve unpaid " + (kind ? "chart" : "discovery") + " reports across reload", async h => {
      const { m, b, d, reload, atHouse } = h;
      for (let i = 0; i < M.WorldConst.TOTAL_DISCOVERIES; i++) m.discovery(i).flags = FOUND;
      d.flags = KNOWN | SEEN_AT_SEA; d.importance = 100;
      m.runtime.exploration.total = 50; m.runtime.exploration.unreported = 5;
      m.heroInfo().adventureFame = 0;
      const pay = kind ? 500 : 100000;
      for (const extra of [1, 0]) {
        b.money = MAX_CASH - pay + extra;
        const before = b.money;
        const panel = await atHouse(kind, kind + 1);
        panel.confirm(); await panel.close(); await reload();
        assert.equal(b.money, extra ? before : MAX_CASH);
        assert.equal(m.heroInfo().adventureFame, extra ? 0 : kind ? 25 : 1500);
        if (kind) assert.equal(m.runtime.exploration.unreported, extra ? 5 : 0);
        else assert.equal(Boolean(m.discovery(index).flags & REPORTED), !extra);
      }
    });
  }

  await bench("rumors consider the last map location and use both hemispheres", async h => {
    const { m, c, d, atHouse } = h;
    for (let i = 0; i < M.WorldConst.MAP_DISCOVERIES; i++) m.discovery(i).flags = FOUND;
    d.flags = 0; d.x = 239; d.y = 497;
    const directions = c.menuItems(M.MenuId.COORDINATE_DIRECTIONS);
    const calls = [], original = c.messageString;
    c.messageString = (id, ...args) => { if (id === 0x1ec) calls.push(args); return original(id, ...args); };
    const panel = await atHouse(0, 2);
    panel.confirm();
    assert.deepEqual(calls.at(-1), [directions[0], 10, directions[2], 20]);
    m.heroPerson().setStats(7, 0);
    for (const [roll, dir] of [[15, 2], [5, 3]]) {
      c.sys.rng.random = n => n === 27 ? roll : 1;
      panel.confirm();
      assert.deepEqual(calls.at(-1).slice(2), [directions[dir], 25]);
    }
    await panel.close();
  });
}
