import assert from "node:assert/strict";
import { test } from "node:test";

export async function testCalendar({ M, session, depart, snapshot, restore, readAuto, noop, presetFiles }) {
  await test("旅馆淡出不能覆盖完整存档，跨天后保留自选起床时间，港内不增加出海天数", async () => {
    const { sea, g, c, clock } = session();
    g.time = c.rt.time = 40;
    g.daysAtSea = 7;
    const last = await snapshot(c);
    c.palette.fadeBlack = () => assert.equal(M.saveEmergencyAutoSnapshot(c), false);
    sea.action = async () => {
      await sea.b.innSleep(3);
      assert.equal(M.canCaptureSave(c), false);
      return 2;
    };
    await clock.day();
    assert.deepEqual(readAuto(), last);
    assert.equal(g.daysAtSea, 7);
    assert.equal(g.time, 9);
    c.rt.day++;
    c.rt.time = g.time;
    assert.equal((await restore(await snapshot(c))).c.rt.time, 9);
    sea.teleportToSeaNear(118, 358);
    assert.equal(g.daysAtSea, 0);
  });

  await test("旧档已在旅馆就寝时直接结算到次日，不再额外行动", async () => {
    const { sea, g, c, clock } = session();
    g.time = c.rt.time = 40;
    g.dailyFlags |= M.DailyFlag.SLEPT_AT_INN;
    sea.action = () => assert.fail("已就寝不应再请求一次港内操作");
    await clock.day();
    assert.equal(g.time, 24);
    assert.equal(g.dailyFlags, 0);
  });

  await test("跨年住宿先结清当日舰队行动，次年起床前只补跑新年时刻，旧旅馆存档同样处理", async () => {
    for (const slept of [false, true]) {
      const { g, c, sea, clock } = session();
      const year = c.rt.year;
      g.month = c.rt.month = 11; g.day = c.rt.day = 30;
      g.time = c.rt.time = 40;
      if (slept) g.dailyFlags |= M.DailyFlag.SLEPT_AT_INN;
      const turns = [];
      clock.fleetDaily = async k => turns.push([c.rt.year, c.rt.month, c.rt.day, k]);
      sea.redraw = noop;
      sea.action = async () => {
        if (c.rt.year === year) {
          assert.ok(!slept);
          await sea.b.innSleep(8);
        } else {
          assert.equal(c.rt.time, 24);
          c.palette.ending = M.EndingCode.QUIT_TO_TITLE;
        }
        return 1;
      };
      await clock.mainLoop();
      assert.deepEqual(turns, [
        ...Array.from({ length: 30 }, (_, k) => [year, 11, 30, k + 40]),
        ...Array.from({ length: 24 }, (_, k) => [year + 1, 0, 0, k]),
      ]);
    }
  });

  await test("海上日初剧情只触发一次，零点及午间读档都不能额外推进剧情", async () => {
    const a = session();
    await depart(a);
    a.g.time = a.c.rt.time = 71;
    a.g.daysAtSea = 0;
    a.g.heroChap = a.g.heroSec = 0;
    a.g.options |= M.OptionFlag.SCENARIO;
    a.g.seaFlags2 = M.SeaFlag2.STOPPED;
    a.c.noEvents = false;
    const sc = new M.StorySession(a.c), check = sc.check.bind(sc), times = [];
    a.c.events = sc;
    sc.check = (...args) => { times.push(a.c.rt.time); return check(...args); };
    let morning;
    a.sea.seaInput = async () => {
      if (!a.g.daysAtSea) return;
      assert.equal(a.g.heroSec, 1);
      morning = await snapshot(a.c);
      a.c.palette.ending = M.EndingCode.QUIT_TO_TITLE;
    };
    await a.clock.mainLoop();
    assert.deepEqual(times, [0]);
    for (const time of [0, 37]) {
      const b = await restore(morning);
      b.g.time = b.c.rt.time = time;
      if (time) b.g.dailyFlags &= ~M.DailyFlag.WEATHER_APPLIED;
      b.c.noEvents = false;
      b.c.events = { check: () => assert.fail("读档不应重复触发日初剧情") };
      b.sea.seaInput = async () => { b.c.palette.ending = M.EndingCode.QUIT_TO_TITLE; };
      await b.clock.day();
    }
  });

  await test("靠港后附近舰队的每日航点不再依赖已卸下的海图，存读档前后相同", async () => {
    const a = session();
    await depart(a, 0);
    a.sea.askDock = async () => 1;
    await a.sea.dock(0);
    assert.equal(a.g.port, 0);
    const f = a.m.fleet(1);
    f.flags = M.FleetFlag.AT_SEA;
    f.x = a.F.x; f.y = a.F.y;
    f.mission = 0; f.target = 3;
    f.destX = a.m.port(3).x; f.destY = a.m.port(3).y;
    f.routeFlags = M.RouteFlag.NEEDS_ROUTE;
    const b = await restore(await snapshot(a.c));
    for (const s of [a, b]) {
      s.c.noFleetAI = false;
      s.c.sys.rng = new M.Rng(7);
      await s.clock.fleetDaily(1);
      assert.notDeepEqual([s.m.fleet(1).x, s.m.fleet(1).y], [s.F.x, s.F.y]);
    }
    assert.deepEqual(f.data, b.m.fleet(1).data);
  });

  await test("同一支舰队在区内、区外或跨区停港，每天只扣一次停留天数", async () => {
    for (const [start, end] of [[false, false], [true, true], [false, true], [true, false]]) {
      const a = session(), { c, m, sea, clock, g } = a;
      await depart(a);
      c.noFleets = c.noFleetAI = false;
      g.time = c.rt.time = 0;
      for (let k = 1; k < M.WorldConst.TOTAL_FLEETS; k++) m.fleet(k).flags = 0;
      const f = m.fleet(1);
      f.flags = M.FleetFlag.AT_SEA | M.FleetFlag.IN_PORT;
      f.mission = 0; f.target = f.homePort; f.stayDays = 10;
      sea.inRegion = () => Number(start);
      await sea.fleetsMove();
      sea.inRegion = () => Number(end);
      c.rt.time = 2;
      await clock.fleetDaily(f.id);
      assert.equal(f.stayDays, 9, "in region " + start + " → " + end);
      sea.ai.rnd = () => 0;
      sea.ai.arrive(f);
      assert.equal(f.stayDays, 8, "刚到港不应立刻多扣一天");
    }
  });

  await test("已解散舰队和自己不占用同组出港名额，现役同组舰队仍占用", () => {
    const { m, sea } = session(), ai = sea.ai;
    for (const [id, others, max] of [[1, [2, 3, 4], 2], [5, [6], 1], [7, [8, 9], 1]]) {
      ai.v.curFleet = id;
      m.fleet(id).flags = M.FleetFlag.AT_SEA;
      for (const other of others) m.fleet(other).flags = 0;
      assert.equal(ai.groupBusy(), 0);
      for (const [index, other] of others.entries()) {
        m.fleet(other).flags = M.FleetFlag.AT_SEA;
        assert.equal(ai.groupBusy(), Number(index + 1 >= max));
        m.fleet(other).flags |= M.FleetFlag.IN_PORT;
        assert.equal(ai.groupBusy(), Number(index >= max));
        m.fleet(other).flags &= ~M.FleetFlag.IN_PORT;
      }
    }
  });

  await test("住宿期间的白天交战和逐刻推进结果相同，夜间不能开战", async () => {
    for (const [fleet, expected] of [[21, 98], [57, 100]]) for (const sleep of [false, true]) {
      const { c, g, sea, clock, m } = session();
      const first = m.fleet(fleet), target = m.fleet(11);
      c.noFleetAI = false;
      for (const f of [first, target]) {
        f.flags = M.FleetFlag.AT_SEA;
        f.x = 321; f.y = 500;
        for (let k = 0; k < M.GameConst.FLEET_SHIPS; k++) f.shipSlot(k).flags = k ? 0 : M.ShipSlotFlag.ACTIVE;
        f.shipSlot(0).durability = 100;
        sea.ai.strength(f);
      }
      first.mission = 7; first.target = target.admiral;
      const daily = clock.fleetDaily.bind(clock);
      clock.fleetDaily = async k => { if (k === fleet) await daily(k); };
      g.time = c.rt.time = fleet;
      sea.redraw = noop;
      sea.inRegion = () => false;
      sea.ai.rnd = n => n - 1;
      sea.action = async () => {
        if (sleep) await sea.b.innSleep(0);
        return 1;
      };
      await clock.day();
      assert.equal(target.shipSlot(0).durability, expected);
    }
  });

  await test("海盗与各国交战双边关系一致，同国交战只影响个人声望", async () => {
    for (const [a, b] of [[1, 2], [61, 2], [2, 61]]) {
      const { m, sea } = session(), ai = sea.ai;
      const attacker = m.fleet(a), defender = m.fleet(b);
      const i = Math.trunc(a / 10), j = Math.trunc(b / 10);
      const before = m.country(i).getRelations(j);
      attacker.mission = 7;
      ai.v.curFleet = a;
      sea.inRegion = () => true;
      await ai.fight(defender.admiral, attacker);
      assert.equal(m.country(i).getRelations(j), m.country(j).getRelations(i));
      if (i === j) assert.equal(m.country(i).getRelations(i), 100);
      else assert.ok(m.country(i).getRelations(j) < before);
    }
    const { m, sea } = session(), battle = new M.NavalBattle(sea);
    battle.combat.fleet(1).admiralId = m.globals.hero;
    battle.combat.fleet(2).admiralId = m.fleet(1).admiral;
    battle.endReason = 0;
    const standing = m.heroInfo().getCountryStanding(0);
    await battle.repute();
    assert.equal(m.country(0).getRelations(0), 100);
    assert.ok(m.heroInfo().getCountryStanding(0) < standing);
  });

  await test("年末海上读档和连续航行的工资、利息、年龄及补给一致", async () => {
    for (const [cash, balance, after] of [[150, 12345, 12715], [149, -99, -108], [5555, -10900, -11990]]) {
      const a = session();
      await depart(a);
      const { g, c, m } = a;
      g.month = c.rt.month = 11;
      g.day = c.rt.day = 30;
      g.time = c.rt.time = 71;
      g.money = cash;
      g.bankQuotient = Math.trunc(balance / 100);
      g.bankRem = balance % 100;
      g.seaFlags2 = M.SeaFlag2.STOPPED;
      a.crew(0).food = a.crew(0).water = 600;
      M.setPartySalaryUnit(m, 0, 11);
      const age = m.heroPerson().age, year = c.rt.year;
      for (const b of [a, await restore(await snapshot(c))]) {
        let prompts = 0, ticks = 0;
        b.c.ui.stage.notifySeaSalary = async ({ paid, amount }) => {
          assert.equal(M.canCaptureSave(b.c), false);
          assert.equal(paid, cash >= 150);
          assert.equal(amount, 150);
          prompts++;
        };
        b.sea.seaInput = async () => {
          if (ticks++) b.c.palette.ending = M.EndingCode.QUIT_TO_TITLE;
        };
        await b.clock.mainLoop();
        assert.equal(prompts, 1);
        assert.deepEqual(b.c.rt, { year: year + 1, month: 0, day: 0, time: 0 });
        assert.deepEqual([b.g.money, b.g.bankBalance, b.m.heroPerson().age], [cash >= 150 ? cash - 150 : cash, after, age + 1]);
        assert.deepEqual([b.g.daysAtSea, b.crew(0).food, b.crew(0).water], [1, 578, 578]);
      }
    }
  });

  await test("月末封锁国夺港保留条约标记，次日结算及重读仍由新国家控制", async () => {
    const a = session(), { m, c, clock } = a;
    const winner = m.country(0), loser = m.country(2), mon = clock.monthly;
    const port = 80, otherFlags = m.port(port).region & ~M.PortRegion.OWNER_MASK;
    assert.equal(m.port(port).region & M.PortRegion.OWNER_MASK, 2);
    assert.notEqual(loser.capitalPort, port);
    winner.power = 1200; loser.power = 300;
    winner.setRelations(2, 50);
    winner.setTreaties(2, M.TreatyFlag.BLOCKADE);
    mon.rnd = () => 0;
    mon.relState(0, 2);
    assert.equal(winner.getTreaties(2), M.TreatyFlag.BLOCKADE | 4);
    mon.relAct(0, 2);
    assert.equal(winner.getTreaties(2), M.TreatyFlag.BLOCKADE | 4);
    assert.equal(m.port(port).region, otherFlags | 0);
    assert.equal(m.portEconomy(port).getInfluence(0), 80);
    for (const b of [a, await restore(await snapshot(c))]) {
      const e = b.m.portEconomy(port);
      assert.ok(e.data.influence.reduce((s, v) => s + v, 0) <= 100);
      assert.ok(e.getInfluence(2) < 75);
      b.clock.portsDaily();
      assert.equal(b.m.port(port).region & M.PortRegion.OWNER_MASK, 0);
    }
  });

  await test("旧存档两国同时过线时保留现有属国，正常未分配的份额不变", async () => {
    const a = session();
    a.m.port(80).region &= ~M.PortRegion.OWNER_MASK;
    a.m.portEconomy(80).setInfluence(0, 81);
    const { m, clock } = await restore(await snapshot(a.c));
    clock.portsDaily();
    assert.equal(m.port(80).region & M.PortRegion.OWNER_MASK, 0);
    assert.deepEqual(m.portEconomy(80).data.influence, [81, 0, 19, 0, 0, 0]);
    m.portEconomy(80).setInfluence(2, 5);
    clock.portsDaily();
    assert.deepEqual(m.portEconomy(80).data.influence, [81, 0, 5, 0, 0, 0]);
  });

  await test("电脑舰队只按实际能投的整百金额结算，额度用完和首都均不扣钱或转移支持度", () => {
    const cap = M.GameConst.MAX_INVEST;
    for (const [commerceRoom, industryRoom, funds, spent, gain] of [
      [0, 0, 100, 0, 0], [99, 0, 100, 0, 0], [250, 0, 100, 2, 1],
      [0, 300, 100, 3, 1], [99, 500, 100, 5, 3], [cap, cap, 100, 50, 30],
      [cap, cap, 9, 4, 3],
    ]) {
      for (const id of [49, 0, 1]) {
        const { m, sea } = session(), ai = sea.ai, fl = m.fleet(1);
        const port = id === 49 ? id : m.country(id).capitalPort;
        const eco = m.portEconomy(port);
        eco.commerce = 80; eco.industry = 150;
        eco.commerceInvest = cap - commerceRoom;
        eco.industryInvest = cap - industryRoom;
        eco.data.influence.splice(0, 6, 0, 100, 0, 0, 0, 0);
        fl.target = port; fl.stayDays = 1; fl.mission = 1; fl.funds = funds;
        ai.v.curFleet = fl.id;
        let dispatched = 0;
        ai.dispatch = () => dispatched++;
        ai.mission(fl);
        const cost = id === 49 ? spent : 0, support = id === 49 ? gain : 0;
        assert.deepEqual([fl.mission, dispatched, fl.funds], [0, 1, funds - cost]);
        assert.equal(eco.commerceInvest, cap - commerceRoom + (commerceRoom >= 100 ? cost * 100 : 0));
        assert.equal(eco.industryInvest, cap - industryRoom + (commerceRoom >= 100 ? 0 : cost * 100));
        assert.deepEqual(eco.data.influence, [support, 100 - support, 0, 0, 0, 0]);
      }
    }
  });

  await test("读档后支持度越界或带小数，日结和双方投资都能有限步结算", async () => {
    for (const mode of ["daily", "computer", "player"]) {
      for (const own of [101, 98.5]) {
        const a = session(), id = 49;
        a.m.port(id).region = 0;
        a.m.portEconomy(id).data.influence.splice(0, 6, own, -1, 100, 0, 0, 0);
        a.m.portEconomy(50).data.influence.splice(0, 6, 60, 60, 0, 0, 0, 0);
        const { m, sea, clock, g } = await restore(await snapshot(a.c));
        const eco = m.portEconomy(id), get = eco.getInfluence.bind(eco);
        let reads = 0;
        eco.getInfluence = i => {
          assert.ok(++reads < 1500, "支持度转移循环未终止");
          return get(i);
        };
        if (mode === "computer") {
          const ai = sea.ai, fl = m.fleet(1);
          fl.target = id; fl.stayDays = 1; fl.mission = 1; fl.funds = 100;
          ai.v.curFleet = fl.id;
          ai.dispatch = noop;
          ai.mission(fl);
        } else if (mode === "player") {
          g.port = id; g.money = 5000; m.heroPerson().face &= ~M.PersonFace.NATION_MASK;
          eco.commerce = 100;
          assert.ok(sea.b.invest(id, "commerce", 5000));
        }
        clock.portsDaily();
        const expected = mode === "daily" ? Math.min(100, Math.trunc(own)) : 100;
        assert.deepEqual(eco.data.influence, [expected, 0, 100 - expected, 0, 0, 0]);
        assert.deepEqual(m.portEconomy(50).data.influence, [50, 50, 0, 0, 0, 0]);
      }
    }
  });

  await test("玩家投资与日结的港口归属一致，待开发港只在商业达标时涨价一次", async () => {
    for (const immediate of [true, false]) {
      const a = session(), id = 49, port = a.m.port(id), eco = a.m.portEconomy(id);
      const { DISCOVERED, VISITED, IMPORTANT, OWNER_MASK } = M.PortRegion;
      port.region = DISCOVERED | VISITED | 6;
      eco.commerce = 80;
      eco.data.influence.splice(0, 6, 75, 25, 0, 0, 0, 0);
      eco.data.prices.fill(50);
      if (immediate) { a.g.port = id; a.sea.b.investOwner(); }
      else a.clock.portsDaily();
      assert.equal(port.region, DISCOVERED | VISITED | IMPORTANT);
      const b = await restore(await snapshot(a.c));
      const saved = b.m.portEconomy(id);
      saved.commerce = 150;
      b.clock.portsDaily();
      assert.equal(b.m.port(id).region, DISCOVERED | VISITED);
      const first = [...saved.data.prices];
      assert.ok(first.every(p => p >= 60 && p <= 64));
      b.clock.portsDaily();
      assert.deepEqual(saved.data.prices, first);
      b.g.port = id;
      b.m.port(id).region |= IMPORTANT;
      saved.setInfluence(0, 74);
      b.sea.b.investOwner();
      assert.equal(b.m.port(id).region & (IMPORTANT | OWNER_MASK), 6);
    }
  });

  await test("连续夺港不会叠加多国多数支持，首都不可被夺", () => {
    const { m, clock } = session();
    const port = m.port(99), eco = m.portEconomy(99);
    port.region = (port.region & ~M.PortRegion.OWNER_MASK) | 2;
    eco.data.influence.splice(0, 6, 0, 12, 75, 8, 3, 2);
    const capital = m.country(2).capitalPort;
    for (const [i, j] of [[0, 2], [1, 0], [3, 1], [4, 3], [5, 4]]) {
      clock.monthly.capture(i, j);
      const values = eco.data.influence;
      assert.ok(values.every(v => Number.isInteger(v) && v >= 0));
      assert.equal(values.reduce((s, v) => s + v, 0), 100);
      assert.ok(values[i] >= 80 && values[i] <= 89);
      clock.portsDaily();
      assert.equal(port.region & M.PortRegion.OWNER_MASK, i);
    }
    assert.equal(m.port(capital).region & M.PortRegion.OWNER_MASK, 2);
  });

  await test("同盟标记不阻断友好度更新，满值及旧档越界值不再污染条约位", () => {
    const { m, clock } = session(), a = m.country(0), b = m.country(1), mon = clock.monthly;
    a.power = 200; b.power = 1000;
    for (const n of [16, 98, 100, 111]) {
      a.setRelations(1, n);
      b.setRelations(0, n);
      a.setTreaties(1, M.TreatyFlag.ALLY);
      mon.rnd = () => 0;
      mon.relState(0, 1);
      assert.equal(a.getTreaties(1), M.TreatyFlag.ALLY | (n === 16 ? 1 : 6));
      if (n > 16) a.setTreaties(1, M.TreatyFlag.ALLY | 1);
      mon.relAct(0, 1);
      assert.equal(a.getRelations(1), Math.min(n + 3, 100));
      assert.equal(b.getRelations(0), a.getRelations(1));
    }
  });

  if (process.argv.includes("--routes")) {
    await test("其他舰队从各港海域四边进入时停在与目标连通的水面，整条边是陆地时绕行", async () => {
      const a = session(), { m, sea, c, g } = a, f = m.fleet(1);
      const last = M.SEA_BUF_INNER - 2;
      let trials = 0, blocked = 0;
      for (let port = 0; port < M.WorldConst.TOTAL_PORTS; port++) {
        await depart(a, port);
        const left = sea.item * M.SEA_PAGE_W + sea.bufOriginX, top = sea.bufOriginY;
        const target = { x: a.F.x, y: a.F.y };
        for (let edge = 0; edge < 4; edge++) {
          const point = (i, distance) => {
            const offset = edge % 2 ? last + distance : -distance;
            return { x: left + (edge < 2 ? offset : i), y: top + (edge < 2 ? i : offset) };
          };
          const water = ({ x, y }) => x >= 0 && x < M.SEA_WORLD_W && y >= 0 && y < M.SEA_WORLD_H && !sea.landAt(x, y);
          let start, open = false;
          for (let i = 0; i <= last; i++) if (water(point(i, 0))) open = true;
          for (let d = 1; d < 90 && !start; d++) for (let i = 0; i <= last; i++) {
            const p = point(i, edge % 2 ? d + 1 : d);
            if (water(p)) { start = p; break; }
          }
          if (!start) continue;
          trials++;
          if (!open) blocked++;
          for (const fix of [false, true]) {
            c.prefs.fixDelegateRoute = fix;
            f.x = start.x; f.y = start.y; f.subX = 20; f.subY = -10;
            f.flags = M.FleetFlag.AT_SEA; f.routeFlags = M.RouteFlag.NEEDS_ROUTE;
            f.destX = target.x; f.destY = target.y; f.mission = 5; f.target = g.hero;
            const tag = "port " + port + " edge " + edge + " fix " + fix;
            sea.ai.jump(target, f);
            assert.ok(sea.inRegion(f.x, f.y) && water(f), tag);
            assert.ok([0, last].includes(f.x - left) || [0, last].includes(f.y - top), tag);
            assert.deepEqual([f.subX, f.subY], [0, 0], tag);
            assert.equal(sea.pathField(f, target), 1, tag);
          }
        }
      }
      assert.equal(trials, 499);
      assert.equal(blocked, 61);
    });
  }

  if (process.argv.includes("--years")) {
    await test("全部开局在换季或跨年时住宿，同一随机种子下连续游玩与读档后的世界表逐项相同", async () => {
      for (const [index, file] of presetFiles.entries()) {
        const preset = file.slice(0, -5);
        const a = session(preset), { c, g, sea } = a;
        await sea.enter({ immediate: true });
        const month = [2, 8, 11][index % 3], hour = index % 24;
        g.month = c.rt.month = month;
        g.day = c.rt.day = month === 8 ? 29 : 30;
        g.time = c.rt.time = 19;
        c.windSeason = month === 8 ? "summerWind" : "winterWind";
        g.bankQuotient = index % 2 ? -3 : 50;
        g.bankRem = 51;
        const b = await restore(await snapshot(c), session(preset));
        const advance = async ({ clock, c, g, sea }) => {
          c.noFleets = c.noFleetAI = false;
          c.sys.rng = new M.Rng(5000 + index);
          sea.redraw = noop;
          let slept = false;
          sea.action = async () => {
            if (slept) { c.palette.ending = M.EndingCode.QUIT_TO_TITLE; return 0; }
            slept = true;
            await sea.b.innSleep(hour);
            return 1;
          };
          await clock.mainLoop();
          assert.deepEqual([c.rt.month, c.rt.day, c.rt.time], [(month + 1) % 12, 0, hour * 3], preset);
          return {
            date: c.rt, bank: g.bankBalance, cash: g.money, flags: g.dailyFlags, season: c.windSeason,
            daysAtSea: g.daysAtSea, rng: c.sys.rng.state, tables: c.state.captureNamedState().tables,
          };
        };
        assert.deepEqual(await advance(a), await advance(b), preset);
      }
    });

    const presets = ["uw2_h0", "uw2_h1", "uw2_h2", "uw2_h3", "uw2_h4", "uw2_h5", "gaiden_h0", "gaiden_h1"];
    for (const [index, hero] of presets.entries()) {
      await test(hero + " 连续三年在港，逐日核对提督归属、舰队战力、等级和外交关系", async () => {
        const { c, m, g, sea, clock, F } = session(hero + "_c01");
        c.sys.rng = new M.Rng(42 + index);
        c.noFleetAI = c.noFleets = false;
        assert.notEqual(g.port, null);
        await sea.enter({ immediate: true });
        // 仅替代玩家操作和画面刷新。交给主循环推进日期、每日舰队行动、月底和年底结算。
        sea.action = async () => 1;
        sea.redraw = noop;
        const start = { ...c.rt }, day = clock.day.bind(clock);
        let days = 0;
        clock.day = async () => {
          const { year, month, day: date } = c.rt;
          const tag = hero + " day " + days;
          const party = new Set([g.hero, ...M.partyMembers(m)]);
          for (let i = 0; i < M.WorldConst.TOTAL_FLEETS; i++) {
            const f = m.fleet(i);
            if (!(f.flags & M.FleetFlag.AT_SEA)) continue;
            const where = tag + " fleet " + i;
            assert.notEqual(f.admiral, null, where);
            assert.equal(m.person(f.admiral).fleet, i, where);
            assert.equal(party.has(f.admiral), i === F.id, where);
            assert.equal(f.strength, M.fleetStrength(f), where);
          }
          for (let i = 0; i < M.WorldConst.TOTAL_PERSONS; i++) {
            const p = m.person(i);
            if (party.has(i)) assert.equal(p.fleet, F.id, tag);
            else if (p.fleet < M.WorldConst.TOTAL_FLEETS) assert.equal(m.fleet(p.fleet).admiral, i, tag);
            assert.ok(p.navLevel <= 100 && p.battleLevel <= 100, tag);
          }
          for (let p = 0; p < M.WorldConst.NORMAL_PORTS; p++) {
            const support = m.portEconomy(p).data.influence;
            assert.ok(support.every(v => v >= 0 && Number.isInteger(v)) && support.reduce((sum, v) => sum + v, 0) <= 100, tag + " port " + p);
          }
          for (let i = 0; i <= M.WorldConst.TOTAL_COUNTRIES; i++) {
            assert.equal(m.country(i).getRelations(i), 100, tag);
            for (let j = 0; j < i; j++) {
              const rel = m.country(i).getRelations(j);
              assert.ok(rel >= 0 && rel <= 100, tag);
              assert.equal(rel, m.country(j).getRelations(i), tag);
            }
          }
          if (year === start.year + 3 && month === start.month && date === start.day) {
            c.palette.ending = M.EndingCode.QUIT_TO_TITLE;
            return;
          }
          assert.ok(++days <= 1096, tag);
          await day();
        };
        await clock.mainLoop();
        assert.equal(days, 1095);
      });
    }
  }
}
