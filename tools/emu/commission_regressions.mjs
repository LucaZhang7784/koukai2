import { readAssetJson } from "./assets.mjs";
import readWorldSeed from "./world_seed.cjs";
// node tools/emu/commission_regressions.mjs [optional exported UW2 slot]
// Construct quest states in RAM; never modify the source slot or write a build artifact.
import fs from "node:fs";
import assert from "node:assert/strict";
import { buildSync } from "esbuild";
import { createRequire } from "node:module";

const bundled = buildSync({
  stdin: { resolveDir: process.cwd(), loader: "ts", contents: [
    'export { GameState } from "./web/src/model/state.ts";',
    'export { namedWorldFromSave, validateSaveSlot } from "./web/src/save/format";',
    'export { Title } from "./web/src/app/title";',
    'export { StorySession, ENV_COMMON } from "./web/src/game/story/session";',
    'export { Buildings } from "./web/src/scenes/buildings.ts";',
    'export { mainEnding } from "./web/src/app/endgame";',
    'export { MainExit } from "./web/src/game/main_exit";',
    'export { heroFleet, fleetShipSlot } from "./web/src/model/world_helpers";',
    'export { GameConst, OptionFlag, ShipSlotFlag } from "./web/src/model/flags";',
  ].join("\n") },
  platform: "node", format: "cjs", bundle: true, write: false,
}).outputFiles[0].text;
const box = { exports: {} };
new Function("module", "exports", "require", bundled)(box, box.exports, createRequire(import.meta.url));
const M = box.exports;
const json = name => readAssetJson(`web/assets/${name}.json`);
const main = process.argv[2] ? M.namedWorldFromSave(M.validateSaveSlot(JSON.parse(fs.readFileSync(process.argv[2], "utf8"))).state) : readWorldSeed("data/world.json");
const gaiden = readWorldSeed("gaiden/data/world_miranda.json");
const story = { uw2: json("scenario/story0"), gaiden: json("gaiden/scenario/story0") };
const noop = () => {};
function make(campaign) {
  const state = M.GameState.fromCurrentState(structuredClone(campaign === "uw2" ? main : gaiden));
  state.setCampaign(campaign);
  const g = state.model.globals;
  Object.assign(g, { port: 12, year: 22, month: 4, day: 10, time: 18 });
  const host = {
    openWindow: noop, closeWindow: noop, clearWindowText: noop, selectWindow: noop, drawFace: noop,
    showText: noop, waitKey: noop, confirmYesNo: () => true,
    refreshPanels: noop, closeAllPictures: noop, screenOp: noop,
  };
  const c = { campaign, state, sys: { rng: { random: () => 0 } },
    rt: { year: g.year, month: g.month, day: g.day, time: g.time }, storyHost: host,
    storyData: { [campaign === "uw2" ? "story" : "gaidenStory"]: { 0: story[campaign] } } };
  const sc = new M.StorySession(c);
  sc.runner.env = M.ENV_COMMON;
  return { state, m: state.model, g, c, host, sc, v: (i, x) => sc.runner.writeValue(({16:"contractOriginPort",17:"contractDestination",21:"contractReward",22:"contractFameReward",23:"contractDifficulty",24:"contractDeadline"})[i], x) };
}
async function enter(h, kind) {
  assert.equal(await h.sc.check(M.ENV_COMMON, h.g.port, kind), 1);
  return h.sc.run(M.ENV_COMMON);
}
let count = 0;
async function test(label, fn) { await fn(); count++; console.log("OK  ", label); }
async function reload(h) {
  const snapshot = JSON.parse(JSON.stringify(h.state.captureNamedState()));
  h.c.saveStore = {
    loadNamed: () => snapshot,
    loadSlotExtraTradeLogs: () => [],
  };
  assert.equal(await new M.Title(h.c).loadSlot(0), true);
}

for (const ready of [true, false]) {
  await test(`Courier paid exactly once after two loads (endingReady=${ready})`, async () => {
    const h = make("uw2");
    h.g.options = (h.g.options | M.OptionFlag.SCENARIO) & ~M.OptionFlag.ENDING_READY;
    if (ready) h.g.options |= M.OptionFlag.ENDING_READY;
    Object.assign(h.g, { commonChap: 3, commonSec: 0, money: 1000 });
    for (const [i, x] of [[16, 12], [17, 13], [21, 700], [22, 50], [24, 22 * 360 + 5 * 30 + 10]]) h.v(i, x);
    h.sc.runner.writeFlag("chapter.completedOnTime", true);
    await reload(h); await reload(h);
    assert.deepEqual([h.g.commonChap, h.g.commonSec], [3, 0]);
    await enter(h, 6);
    assert.deepEqual([h.g.money, h.g.commonChap, h.g.commonSec], [1700, 0, 0]);
    await reload(h); await enter(h, 6); assert.equal(h.g.money, 1700);
  });
}
for (const [code, chap, expectedChap, mode] of [[15, 11, 0, 3], [15, 3, 3, 3], [0, 3, 3, 2]]) {
  await test(`Clear file code=${code}, incoming chapter=${chap}`, async () => {
    const h = make("uw2");
    Object.assign(h.g, { commonChap: chap, commonSec: 1, heroChap: 2, heroSec: 1 });
    h.g.options |= M.OptionFlag.SCENARIO | M.OptionFlag.ENDING_READY;
    Object.assign(h.c, { scr: { clear: noop }, textOut: { setCursor: noop, puts: noop }, palette: { fadeBlack: noop },
      message: noop, messageString: () => "", printfString: () => "", composeText: () => "", menu: {}, ui: { stage: { clearStage: noop, hideAllHuds: noop },
        primitives: { showStoryCard: async () => {}, endTalk: noop } } });
    let writes = 0;
    const scene = { c: h.c, commands: { save: m => { writes++; assert.equal(m, mode); assert.equal(h.g.commonChap, expectedChap); } } };
    await assert.rejects(M.mainEnding(scene, code), e => e instanceof M.MainExit && e.code === code);
    assert.equal(writes, 1);
    await reload(h);
    assert.equal(h.g.options & M.OptionFlag.ENDING_READY, 0);
    assert.equal(h.g.commonChap, expectedChap);
    assert.equal(h.g.heroChap, code === 15 ? 2 : 0xff);
  });
}

for (const campaign of ["uw2", "gaiden"]) {
  let offered;
  for (const mode of ["open", "blocked", "mixed", "stale", "overloaded"]) {
    await test(`${campaign} merchant freight: ${mode}`, async () => {
      const h = make(campaign), { m, g, sc, host } = h;
      Object.assign(g, { commonChap: 1, commonSec: 0 });
      h.v(16, 12); h.v(17, 13); h.v(23, 0); h.v(24, 2000);
      m.heroPerson().fleet = 0;
      const blockers = [0, 1, 2, 3, 4, 5].filter(x => x !== offered).slice(0, 5);
      for (let i = 0; i < M.GameConst.FLEET_SHIPS; i++) {
        const sv = M.fleetShipSlot(M.heroFleet(m), i);
        sv.flags = i < 3 ? M.ShipSlotFlag.ACTIVE : 0;
        if (i >= 3) continue;
        sv.ship = i;
        m.ship(i).maxCargo = mode === "overloaded" ? 1 : ((mode === "mixed" || mode === "stale") && i === 0 ? 32 : 400);
        const cs = m.crewSlot(i);
        Object.assign(cs, { water: 10, food: 10, ammo: 0, material: 0 });
        for (let k = 0; k < 5; k++) {
          const empty = (mode === "open" || mode === "stale" || mode === "overloaded") && k === 4;
          cs.setCargoGoods(k, mode === "mixed" && i === 0 && k === 1 ? offered : empty ? null : blockers[k]);
          cs.setCargoAmts(k, empty ? 0 : 1);
        }
      }
      let yes = 0;
      host.confirmYesNo = () => {
        yes++;
        if (mode === "stale") for (const i of [1, 2]) {
          m.crewSlot(i).setCargoGoods(4, blockers[4]); m.crewSlot(i).setCargoAmts(4, 1);
        }
        return true;
      };
      await enter(h, 0);
      const goods = sc.runner.readNumber("contractSubject"), qty = sc.runner.readNumber("contractQuantity");
      if (mode === "open") offered = goods; else assert.equal(goods, offered);
      let carried = 0;
      for (let i = 0; i < 3; i++) for (let k = 0; k < 5; k++)
        if (m.crewSlot(i).getCargoGoods(k) === goods) carried += m.crewSlot(i).getCargoAmts(k);
      if (mode === "open") { assert.ok(qty >= 50); assert.deepEqual([yes, carried, g.commonSec], [1, qty, 1]); }
      if (mode === "mixed") assert.deepEqual([qty, yes, carried, g.commonSec], [20, 1, 21, 1]);
      if (mode === "blocked" || mode === "overloaded") assert.deepEqual([qty, yes, carried, g.commonSec], [0, 0, 0, 0]);
      if (mode === "stale") {
        assert.ok(qty >= 50); assert.deepEqual([yes, carried, g.commonSec], [1, 0, 0]);
        assert.equal(sc.runner.readNumber("contractDeadline"), 2000, "failed loading must not start the deadline");
        assert.equal(sc.runner.readFlag("chapter.cargoDelivered"), false);
      }
    });
  }
}
function job(campaign, kind, section = 0) {
  const h = make(campaign);
  Object.assign(h.g, { commonChap: kind, commonSec: section, money: 0 });
  h.m.heroPerson().fleet = 0;
  h.v(16, 12); h.v(17, 13); h.v(21, 700); h.v(22, 50); h.v(24, 9000);
  h.sc.runner.writeValue("contractKind", kind);
  return h;
}

function hold(h, i, qty = 0) {
  const ship = M.fleetShipSlot(M.heroFleet(h.m), i), cs = h.m.crewSlot(i);
  ship.flags = M.ShipSlotFlag.ACTIVE; ship.ship = i;
  h.m.ship(i).maxCargo = 500;
  for (let k = 0; k < M.GameConst.CARGO_SLOTS; k++) {
    cs.setCargoGoods(k, !k && qty ? 36 : null);
    cs.setCargoAmts(k, !k ? qty : 0);
  }
}

const cap = M.GameConst.MAX_CASH;
for (const campaign of ["uw2", "gaiden"]) {
  await test(campaign + " transport chooses real goods even when the sixth regional slot is empty", async () => {
    const h = job(campaign, 1);
    h.g.port = 42; h.v(16, 42);
    hold(h, 0);
    const reg = h.m.regionPrice(h.m.portEconomy(42).priceRegion);
    assert.equal(reg.getBuyGoods(5), null);
    h.sc.runner.nextRand = n => n - 1;
    await enter(h, 0);
    const goods = h.sc.runner.readNumber("contractSubject");
    assert.ok(reg.data.buyGoods.includes(goods) && goods !== null);
    assert.equal(h.g.commonSec, 1);
    await reload(h);
    assert.equal(h.m.crewSlot(0).getCargoGoods(0), goods);
    assert.equal(h.m.crewSlot(0).getCargoAmts(0), h.sc.runner.readNumber("contractQuantity"));
  });

  await test(campaign + " purchase advance respects the budget and the 10000 limit", async () => {
    for (const [difficulty, budget] of [1000, 5000, 20000].entries()) {
      const h = job(campaign, 2), r = h.sc.runner;
      h.v(23, difficulty);
      await enter(h, 0);
      const price = h.m.regionPrice(h.m.portEconomy(12).priceRegion).getSellBase(r.readNumber("contractSubject"));
      const qty = Math.trunc(budget / price);
      const advance = Math.min(10000, qty > 250 ? Math.ceil(250 * price / 100) * 100 : budget);
      assert.equal(h.g.money, advance);
      assert.equal(r.readNumber("purchaseAdvance"), advance);
      assert.equal(r.readNumber("contractReward"), budget + advance);
    }
  });

  await test(campaign + " an advance must fit before starting the purchase contract", async () => {
    const h = job(campaign, 2);
    h.g.money = cap - 999;
    const logs = structuredClone(h.m.runtime.journal);
    await enter(h, 0); await reload(h);
    assert.deepEqual([h.g.money, h.g.commonChap, h.g.commonSec], [cap - 999, 2, 0]);
    assert.equal(h.sc.runner.readFlag("chapter.cargoDelivered"), false);
    assert.equal(h.sc.runner.readNumber("contractDeadline"), 9000);
    assert.deepEqual(h.m.runtime.journal, logs);
    h.g.money = cap - 1000;
    await enter(h, 0);
    assert.deepEqual([h.g.money, h.g.commonSec], [cap, 1]);
  });

  await test(campaign + " partial purchase deliveries keep their balance and unpaid final cargo", async () => {
    const h = job(campaign, 2, 1), r = h.sc.runner;
    r.writeValue("contractSubject", 36); r.writeValue("contractQuantity", 10);
    h.g.money = cap - 699;
    hold(h, 0, 2); hold(h, 1, 3);
    await enter(h, 0);
    assert.equal(r.readNumber("contractQuantity"), 5);
    hold(h, 0, 3); hold(h, 1, 4);
    const amounts = () => [0, 1].map(i => h.m.crewSlot(i).getCargoAmts(0));
    await enter(h, 0); await reload(h);
    assert.deepEqual(amounts(), [3, 4]);
    assert.deepEqual([h.g.money, h.g.commonChap, r.readNumber("contractQuantity")], [cap - 699, 2, 5]);
    h.g.money--;
    await enter(h, 0); await reload(h);
    assert.deepEqual(amounts(), [0, 2]);
    assert.deepEqual([h.g.money, h.g.commonChap], [cap, 0]);
  });

  for (const [kind, flag, pay] of [[1, "cargoDelivered", 700], [3, "completedOnTime", 700],
    [3, "completedLate", 350], [4, "completedLate", 350], [4, null, 700]]) {
    await test(campaign + " retry unpaid commission " + kind + "/" + flag + " after reload", async () => {
      const h = job(campaign, kind, kind === 1 ? 1 : 0), r = h.sc.runner;
      if (flag) r.writeFlag("chapter." + flag, true);
      r.writeValue("contractQuantity", 0);
      h.g.money = cap - pay + 1;
      const fame = () => [h.m.heroInfo().tradeFame, h.m.heroInfo().pirateFame];
      const start = fame(), logs = structuredClone(h.m.runtime.journal);
      for (let attempt = 0; attempt < 2; attempt++) {
        await enter(h, kind === 1 ? 0 : 6); await reload(h);
        assert.deepEqual([h.g.money, h.g.commonChap, r.readNumber("contractReward")], [cap - pay + 1, kind, 700]);
        assert.deepEqual(fame(), start);
        assert.deepEqual(h.m.runtime.journal, logs);
      }
      h.g.money--;
      await enter(h, kind === 1 ? 0 : 6); await reload(h);
      assert.deepEqual([h.g.money, h.g.commonChap], [cap, 0]);
    });
  }

  await test(campaign + " royal treasure and promotion wait for all ten gold bars", async () => {
    const h = job(campaign, 11, 2);
    M.heroFleet(h.m).homePort = h.g.port;
    h.sc.runner.writeValue("contractSubject", 90);
    h.m.setInventory(0, 90); h.m.discovery(0).item = 90;
    h.m.heroInfo().rank = 2; h.g.money = cap - 99999;
    const actual = () => [h.m.inventory(0), h.m.heroInfo().rank, h.g.commonChap, h.g.money];
    await enter(h, 21); await reload(h);
    assert.deepEqual(actual(), [90, 2, 11, cap - 99999]);
    h.g.money--;
    await enter(h, 21); await reload(h);
    assert.deepEqual(actual(), [null, 3, 0, cap]);
  });

  await test(campaign + " Venice bank ends an impossible search without a penalty or an endless loop", async () => {
    for (const difficulty of [0, 1]) {
      const h = job(campaign, 5), r = h.sc.runner;
      h.g.port = 13; h.v(23, difficulty);
      for (let id = 79; id < 120; id++) h.m.person(id).stayPort = difficulty ? 13 : 42;
      const hidden = h.m.person(79);
      hidden.stayPort = difficulty ? 42 : 13; hidden.face &= ~0x20;
      const before = structuredClone(h.m.heroInfo().data);
      let budget = 500;
      const exec = r.execOne.bind(r);
      r.execOne = step => { assert.ok(--budget > 0, "debtor search stalled"); return exec(step); };
      await enter(h, 8); await reload(h);
      assert.deepEqual([h.g.commonChap, h.g.commonSec, h.g.money], [0, 0, 0]);
      assert.deepEqual(h.m.heroInfo().data, before);
    }
  });

  await test(campaign + " debtor cannot pay before bank acceptance, twice, or beyond the cash limit", async () => {
    const h = job(campaign, 5), { g, m, c, sc } = h, r = sc.runner;
    const b = new M.Buildings({ c, panels: noop });
    b.talkPerson = b.talkTop = b.talkClear = b.wait = noop;
    c.message = noop; c.textOut = { puts: noop };
    const collect = async id => {
      b.mateNo = id; b.mate = m.person(id).ref;
      return b.mateStory(false);
    };
    r.writeValue("contractSubject", 36);
    r.writeValue("contractQuantity", 100);
    assert.equal(await collect(13), null);
    assert.equal(g.money, 0);
    g.port = 13; h.v(23, 1);
    for (let i = 79; i < 120; i++) m.person(i).stayPort = i === 90 ? 42 : 13;
    r.nextRand = () => 0;
    let attempts = 0;
    const exec = r.execOne.bind(r);
    r.execOne = step => { assert.ok(++attempts < 1000); return exec(step); };
    await enter(h, 8); await reload(h);
    assert.deepEqual([g.commonSec, r.readNumber("contractDestination"), r.readNumber("contractSubject")], [1, 90, 255]);
    g.port = 42; g.money = cap - 99999;
    await collect(90); await reload(h);
    assert.deepEqual([g.money, r.readNumber("contractSubject")], [cap - 99999, 255]);
    g.money--;
    await collect(90); await reload(h);
    assert.deepEqual([g.money, r.readNumber("contractSubject")], [cap, 0]);
    g.money -= 100000;
    assert.equal(await collect(90), null);
    assert.equal(g.money, cap - 100000);
    g.port = 13;
    await enter(h, 8); await reload(h);
    assert.deepEqual([g.money, g.commonChap], [cap - 180000, 0]);
  });
}
console.log(`[commissions] ${count}/${count} passed`);
