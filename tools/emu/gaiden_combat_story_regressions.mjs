import { readAssetJson } from "./assets.mjs";
import readWorldSeed from "./world_seed.cjs";
// Real Salvador chapter 15/20 handlers, with hardware-facing combat/input stubbed.
import fs from "node:fs";
import assert from "node:assert/strict";
import { buildSync } from "esbuild";

const bundle = buildSync({
  stdin: {
    contents: `
      export { GameState } from "./web/src/model/state.ts";
      export { StorySession, ENV_HERO } from "./web/src/game/story/session.ts";
      export { Duel, duelFromStory, duelFromGaidenIntro, isGaidenIntroDuelWin } from "./web/src/scenes/duel.ts";
      export { NavalBattle, launchSeaFortressBattle } from "./web/src/scenes/battle.ts";
      export { GAIDEN_FORTRESS_BATTLE_UNAVAILABLE } from "./web/src/domain/gaiden_fortress.ts";
      export { writeStoryFlag, writeStoryValue, readStoryValue } from "./web/src/model/story/progress.ts";
      export { FleetAI } from "./web/src/game/fleetai.ts";
      export { FleetFlag, ShipSlotFlag, GameConst } from "./web/src/model/flags.ts";
      export { cannonGunnery } from "./web/src/data/battle_data.ts";
      export { cannonItems } from "./web/src/data/name_items.ts";
    `,
    resolveDir: process.cwd(),
    loader: "ts",
  },
  bundle: true,
  write: false,
  format: "esm",
  platform: "node",
});

const {
  GameState,
  StorySession, ENV_HERO, Duel, duelFromStory, duelFromGaidenIntro, isGaidenIntroDuelWin, NavalBattle, launchSeaFortressBattle,
  GAIDEN_FORTRESS_BATTLE_UNAVAILABLE: unavailable,
  writeStoryFlag, writeStoryValue, readStoryValue, FleetAI, FleetFlag, ShipSlotFlag, GameConst, cannonGunnery, cannonItems,
} = await import("data:text/javascript;base64," + Buffer.from(bundle.outputFiles[0].text).toString("base64"));

const json = name => readAssetJson(new URL("../../web/assets/" + name, import.meta.url));
const world = readWorldSeed("gaiden/data/world_salvador.json");
const story2 = json("gaiden/scenario/story2.json");
const portAssets = { worldmap: new Uint8Array(0) };

const no = () => {};
const asyncNo = async () => {};

// The DOS fallback still reads the original six C strings through their DS pointer tables.
{
  const calls = [];
  const d = new Duel({
    ui: { primitives: { pickDuelMove: async () => null } },
    scr: {}, textOut: { puts: no }, printf: no,
    menu: { listMenuKeep: async (_x, _y, labels) => {
      calls.push(labels.map(bytes => (bytes)));
      return 1;
    } },
  }, portAssets);
  assert.equal(await d.ask(0, true), 1);
  assert.equal(await d.ask(0, false), 1);
  assert.deepEqual(calls, [
    ["劈刺", "横斩", "力劈"],
    ["化解", "力敌", "闪躲"],
  ]);
  console.log("OK   Unicode duel fallback keeps action order");
}

function fixture(chapter, section, port) {
  const state = GameState.fromCurrentState(structuredClone(world));
  state.setCampaign("gaiden");
  const m = state.model;
  const g = m.globals;
  g.port = port;
  g.heroChap = chapter;
  g.heroSec = section;
  const log = { endings: [], text: [] };
  const host = {
    openWindow: no, closeWindow: asyncNo, clearWindowText: no,
    selectWindow: no, drawFace: no,
    showText(text) { log.text.push(text); },
    waitKey: asyncNo, selectMenu: async () => 0,
    confirmYesNo: async () => true,
    playMusic: no, playGaidenMusic: no, showPicture: asyncNo, sleep: asyncNo,
    screenOp: asyncNo, refreshBuilding: asyncNo, refreshPanels: no,
    recalcFleetStrength: () => true, resumeFleet: () => true,
    async triggerEnding(code) { log.endings.push(code); },
    runDuel: duelFromStory,
  };
  const ctx = {
    state, rt: { year: 24, month: 4, day: 8, time: 0 },
    textOut: { puts: no },
    palette: { fadeBlack: asyncNo, fadeToTarget: asyncNo },
    ui: {
      stage: { pushStage: no, clearStage: no, hideDuelHud: no },
      primitives: { getBuildingArtUrl: no },
    },
    portAssets, storyHost: host,
    storyData: { gaidenStory: { 2: story2 } },
  };
  const scenario = new StorySession(ctx);
  return { ctx, m, g, log, scenario,
    async trigger(at, building) {
      assert.equal(await scenario.check(ENV_HERO, at, building), 1);
      await scenario.run(ENV_HERO);
    },
  };
}

const realDuelBody = Duel.prototype.body;
const realBattle = NavalBattle.prototype.run;

try {
  const h = fixture(15, 0, 4); // 阿尔及尔住宅：里奥诺与萨尔瓦多的决斗
  h.m.setPartyCrew(1, 71);
  h.m.person(71).fleet = h.m.heroPerson().fleet;
  h.m.person(71).role = 6;
  let duels = 0;
  Duel.prototype.body = async function () {
    assert.equal(++duels, 1, "a defeated player must not be forced to duel again");
    assert.equal(h.m.person(60).portrait, 0x93);
    assert.equal(this.healthBalance, 100);
    this.healthBalance = 0; // Test only the real post-combat path, not input or AI.
  };
  await h.trigger(4, 7);
  assert.equal(h.scenario.duelHp(), 0);
  assert.deepEqual(h.log.endings, [27]);
  assert.deepEqual([h.g.heroChap, h.g.heroSec], [15, 0]);
  console.log("OK   Salvador ch15: real duel handoff preserves 0 HP and takes defeat ending 27");

  const finals = mode => {
    const h = fixture(20, 5, null);
    h.m.fleet(10).x = 1970;
    h.m.fleet(10).y = 680;
    if (mode !== "no launcher") {
      h.ctx.launchSeaFortressBattle = runner => launchSeaFortressBattle(runner);
      if (mode !== "no sea scene") h.ctx.seaScene = {
        c: h.ctx, P: mode === "no sea assets" ? {} : portAssets,
      };
    }
    return h;
  };

  for (const mode of ["no launcher", "no sea scene", "no sea assets", "no result"]) {
    const h = finals(mode);
    let started = 0;
    NavalBattle.prototype.run = async function () {
      started++;
      this.endReason = 0;
    };
    await h.trigger(0xa0, 2);
    assert.equal(started, mode === "no result" ? 1 : 0);
    assert.equal(h.scenario.runner.readNumber("local.salvadorFortressBattleOutcome"), unavailable);
    assert.equal(h.m.runtime.story.hero.values["salvador.fortressBattleOutcome"],undefined,"battle result must not enter the save");
    assert.deepEqual(h.log.endings, []);
    assert.deepEqual([h.g.heroChap, h.g.heroSec, h.g.port], [20, 5, null]);
    assert.ok(h.log.text.some(line => line.includes("请稍后再试")));
    h.ctx.launchSeaFortressBattle = runner => launchSeaFortressBattle(runner);
    h.ctx.seaScene = { c: h.ctx, P: portAssets };
    NavalBattle.prototype.run = async function (attacker, defender) {
      assert.deepEqual([attacker, defender], [1, 60]);
      this.endReason = 4;
    };
    await h.trigger(0xa0, 2);
    assert.deepEqual(h.log.endings, [2]);
    console.log("OK   Sea Fortress " + mode + ": no ending; next trigger can launch and win");
  }

  for (const { code, result, endings } of [
    { code: 4, result: 0, endings: [2] },
    { code: 5, result: 1, endings: [] },
    { code: 2, result: 2, endings: [27] },
  ]) {
    const h = finals("normal");
    NavalBattle.prototype.run = async function () {
      this.endReason = code;
    };
    await h.trigger(0xa0, 2);
    assert.equal(h.scenario.runner.readNumber("local.salvadorFortressBattleOutcome"), result);
    assert.deepEqual(h.log.endings, endings);
  }
  console.log("OK   Sea Fortress: real script still handles victory, defeat and retreat");

  // 萨尔瓦多序章甲板单挑：海上背景、临时佩剑、不改背包与全局人物表、胜负分支对应 17000 / 8000 金币
  assert.equal(isGaidenIntroDuelWin(200), true);
  assert.equal(isGaidenIntroDuelWin(125), true);
  assert.equal(isGaidenIntroDuelWin(100), false);
  assert.equal(isGaidenIntroDuelWin(0), false);
  {
    const h = fixture(1, 0, 4);
    const invBefore = h.m.st.session.party.inventory.slice();
    const personsBefore = JSON.stringify(h.m.st.records.persons);
    let fadeBlacks = 0;
    h.ctx.palette.fadeBlack = async () => { fadeBlacks++; };
    h.ctx.scr = { dirty: false };
    h.ctx.ui.stage.popStage = no;
    Duel.prototype.body = async function () {
      assert.equal(fadeBlacks, 1, "duelFromGaidenIntro fades to black before entering duel");
      this.equip();
      assert.equal(this.duelBgMode(), "sea");
      assert.equal(this.enemy.person.givenName, "敌船长");
      assert.equal(this.enemy.person.portrait, 151);
      assert.equal(this.player.equipment.weapon, 15);
      assert.equal(this.player.equipment.armor, GameConst.EMPTY_SLOT);
      this.healthBalance = 140;
    };
    const hp = await duelFromGaidenIntro(h.ctx);
    assert.equal(fadeBlacks, 2, "duelFromGaidenIntro fades to black on exit too");
    assert.equal(hp, 140);
    assert.equal(isGaidenIntroDuelWin(hp), true);
    assert.equal(h.ctx.duelHealthBalance, undefined);
    assert.deepEqual(h.m.st.session.party.inventory, invBefore);
    assert.equal(JSON.stringify(h.m.st.records.persons), personsBefore);

    for (const [won, expectedMoney] of [[true, 17000], [false, 8000]]) {
      const c = fixture(0, 1, 4);
      c.m.globals.money = 0;
      writeStoryFlag(c.m.runtime.story.hero, "chapter.salvador.victoryShipReceived", true);
      writeStoryFlag(c.m.runtime.story.hero, "chapter.salvador.tavernMeetingClue", true);
      writeStoryValue(c.m.runtime.story.hero, "salvador.tributePayment", won ? 1 : 0);
      await c.trigger(4, 1);
      assert.equal(c.m.globals.money, expectedMoney);
    }
    console.log("OK   Salvador intro duel: sea deck, temp sabre, and 17000/8000 starting funds");
  }

  // Issue #10: 萨尔瓦多第3章那不勒斯剧情，雅各布追踪入港主角、单挑获胜后正确结算旗舰消失与战利品
  {
    const h = fixture(3, 0, 10);
    const heroFleet = h.m.fleet(h.m.heroPerson().fleet);
    heroFleet.flags &= ~FleetFlag.AT_SEA;
    heroFleet.x = 290;
    heroFleet.y = 75;
    const jacob = h.m.fleet(60);
    jacob.admiral = 60;
    jacob.mission = 7;
    jacob.target = 1;
    jacob.flags = FleetFlag.AT_SEA | FleetFlag.SCENARIO;
    jacob.strength = 0;
    const sh = jacob.shipSlot(0);
    sh.flags = ShipSlotFlag.ACTIVE;
    sh.type = 22;
    sh.sailors = 100;
    sh.guns = 20;
    sh.durability = 80;
    const fc = new FleetAI({ c: h.ctx, st: h.m.st, land: () => false });
    fc.resume(jacob);
    assert.equal(Boolean(jacob.flags & FleetFlag.AT_SEA), true, "Jacob scenario fleet stays at sea while hero is docked in Naples");
    assert.equal(jacob.mission, 7);
    assert.equal(jacob.target, 1);
    assert.ok(jacob.strength > 0, "Jacob scenario fleet computes positive strength");

    const h2 = fixture(3, 2, null);
    h2.m.person(60).fleet = 255;
    writeStoryValue(h2.m.runtime.story.hero, "battleOpponent", 60);
    writeStoryValue(h2.m.runtime.story.hero, "salvador.fleetXCoordinate", 290);
    await h2.trigger(0xa2, 60);
    assert.equal(h2.log.text.some(line => line.includes("敌人的旗舰还在")), false, "post-battle check must not see high-byte X coordinate as remaining flagship");
    assert.equal(h2.scenario.runner.readNumber("local.salvadorOpponentFleetId2"), 255);
    assert.ok(h2.m.st.session.party.inventory.includes(71), "awards 豪华之剑 (item 71)");
    assert.ok(h2.m.st.session.party.inventory.includes(72), "awards 华丽之铠 (item 72)");
    assert.equal(h2.g.heroChap, 4, "advances Salvador to chapter 4");
    console.log("OK   Issue #10: Jacob chases docked hero and post-duel victory advances chapter");
  }

  // Issue #11: 剧情对话连续使用 win 0/1/2 时，第 3 个窗口也必须入栈并在结束时全部关闭
  {
    const h = fixture(0, 1, 4);
    const opened = [];
    const closed = [];
    h.ctx.storyHost.openWindow = w => { opened.push(w); };
    h.ctx.storyHost.closeWindow = async w => { closed.push(w); };
    writeStoryFlag(h.m.runtime.story.hero, "chapter.salvador.victoryShipReceived", true);
    writeStoryFlag(h.m.runtime.story.hero, "chapter.salvador.togoReprimandConversation", false);
    await h.trigger(4, 11);
    assert.deepEqual(opened, [0, 1, 2], "opens all three windows 0, 1, 2");
    assert.deepEqual(closed, [2, 1, 0], "closes all three windows in reverse order");
    console.log("OK   Issue #11: 3-window story dialog opens and closes all windows cleanly");
  }

  // Issue #12-1: 外传火炮 #7 重加农炮 (射程4) / #8 臼炮 (射程5) 与低 4 位 CANNON_MASK、汉堡码头检查一致
  {
    assert.equal(ShipSlotFlag.CANNON_MASK, 0x0f);
    assert.deepEqual(cannonGunnery(7, true), { range: 4, hitScale: 20 });
    assert.deepEqual(cannonGunnery(8, true), { range: 5, hitScale: 20 });
    assert.deepEqual(cannonGunnery(7, false), { range: 5, hitScale: 20 });
    assert.equal(cannonItems({}, true)[7], "重加农炮");
    assert.equal(cannonItems({}, true)[8], "臼炮");
    assert.equal(cannonItems({}, false)[7], "臼炮");

    // Ch11 s5 汉堡码头 h_215 检查重加农炮 (#7)
    const h7 = fixture(11, 5, 35);
    writeStoryValue(h7.m.runtime.story.hero, "salvador.gunpowderMissionResolved", 1);
    const s7 = h7.m.fleet(h7.m.heroPerson().fleet).shipSlot(0);
    s7.flags = ShipSlotFlag.ACTIVE | 7;
    await h7.trigger(35, 3);
    assert.equal(h7.log.text.some(line => line.includes("没有装备新型炮")), false, "equipped Heavy Cannon #7 passes h_215");

    // Ch20 s5 汉堡码头 h_63 检查臼炮 (#8 = bit3)
    const h8 = fixture(20, 5, 35);
    writeStoryValue(h8.m.runtime.story.hero, "salvador.finalDiscoveryResolved", 1);
    const s8 = h8.m.fleet(h8.m.heroPerson().fleet).shipSlot(0);
    s8.flags = ShipSlotFlag.ACTIVE | 8;
    assert.equal(s8.flags & ShipSlotFlag.CANNON_MASK, 8, "CANNON_MASK preserves mortar #8");
    await h8.trigger(35, 3);
    assert.equal(h8.log.text.some(line => line.includes("还没有装配新型炮")), false, "equipped Mortar #8 passes h_63");
    console.log("OK   Issue #12-1: Gaiden cannons #7 (重加农炮) and #8 (臼炮) preserve 4-bit mask and pass story checks");
  }

  // Issue #12-2: 萨尔瓦多第5章与约克竞争海盗声望时，海战结算写入 salvador.battleContribution 并由 h_2021 累加
  {
    const h = fixture(5, 3, 4);
    const m = h.m;
    const today = (h.ctx.rt.year * 12 + h.ctx.rt.month) * 30 + h.ctx.rt.day;
    writeStoryValue(m.runtime.story.hero, "salvador.missionStartDate", today - 5);
    writeStoryValue(m.runtime.story.hero, "salvador.missionDeadline", today + 55);
    writeStoryValue(m.runtime.story.hero, "salvador.battleContributionTotal", 0);
    // 准备一个海盗敌方提督 (fleet 61 -> nation 6, battleLevel 10)
    const enemyId = 61;
    m.person(enemyId).fleet = 61;
    m.person(enemyId).battleLevel = 10;
    const beforeFame = m.heroInfo().pirateFame;
    const battleStub = {
      m,
      c: {
        message: no,
        messageString: () => "",
        menu: { waitPrompt: asyncNo },
        bgm: { playSong: no },
        rt: h.ctx.rt,
        palette: { ending: 0 },
      },
      ui: { primitives: { showStoryCard: asyncNo } },
      sea: { b: { closeTalk: asyncNo }, ai: { goPort: no } },
      nations: ["葡萄牙","西班牙","奥斯曼帝国","英国","义大利","荷兰","海盗"],
      endReason: 4,
      classify: () => 0,
      loot: asyncNo,
      leave: no,
      fadeOutField: asyncNo,
    };
    await NavalBattle.prototype.result.call(battleStub, enemyId);
    const expectedGain = (10 * 10 * 9) + 200; // pirate hero => fameScale = 3*3 = 9
    assert.equal(m.heroInfo().pirateFame, Math.min(50000, beforeFame + expectedGain));
    assert.equal(readStoryValue(m.runtime.story.hero, "salvador.battleContribution"), expectedGain);
    await h.trigger(0xa2, enemyId);
    assert.equal(readStoryValue(m.runtime.story.hero, "salvador.battleContributionTotal"), expectedGain);

    // 下一场日落休战 (endReason=1) 不得重复累加前一场贡献
    battleStub.endReason = 1;
    await NavalBattle.prototype.result.call(battleStub, enemyId);
    assert.equal(readStoryValue(m.runtime.story.hero, "salvador.battleContribution"), 0);
    await h.trigger(0xa2, enemyId);
    assert.equal(readStoryValue(m.runtime.story.hero, "salvador.battleContributionTotal"), expectedGain);

    // 回到阿尔及尔海盗总部 (port=4, building=7 -> h_32) 汇报应显示提高了 expectedGain 点海盗声望
    h.log.text.length = 0;
    await h.trigger(4, 7);
    assert.equal(h.log.text.some(line => line.includes("还没有提高")), false, "Algiers HQ must not claim no pirate fame gain");
    assert.ok(h.log.text.some(line => line.includes(`${expectedGain}点海盗声望`)), `Algiers HQ reports exact ${expectedGain} gain`);
    console.log("OK   Issue #12-2: Salvador battle fame gain feeds salvador.battleContribution and York contest");
  }
} finally {
  Duel.prototype.body = realDuelBody;
  NavalBattle.prototype.run = realBattle;
}
