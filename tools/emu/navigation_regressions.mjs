// 用真实航海时钟、舰队和存读档检查单刻航程、目的地与靠港结算。
import assert from "node:assert/strict";

export async function testNavigation({ M, test, session, depart, snapshot, restore }) {
  await test("海上每天 72 刻，顺流、逆流和横流各按每刻六十分之一格换算一次", async () => {
    for (const [dir, dx, dy] of [[2, 3, 0], [6, -3, 0], [4, 0, 3]]) {
      const a = session(), { sea, g, F } = a;
      await depart(a);
      assert.deepEqual(sea.teleportToSeaNear(100, 400), [100, 400]);
      g.windCur = (dir << 3) | 3;
      sea.continuousHeroSpeed = () => 8;
      sea.steer(2);
      sea.physics.setHeroTargetHeading(F, Math.PI / 2, () => false, true);
      for (let i = 0; i < 72; i++) await sea.seaTick();
      const [x, y] = sea.getContinuousFleetPos(F);
      assert.ok(Math.abs(x - 100 - (8 + dx) * 72 / 60) < 1e-7, String(x));
      assert.ok(Math.abs(y - 400 - dy * 72 / 60) < 1e-7, String(y));
    }
  });

  await test("其他舰队的实航速度与侦察计算相符，海流不再叠加到移动向量", async () => {
    for (const dir of [2, 6, 4]) {
      const a = session(), { sea, g, c, m } = a;
      await depart(a);
      sea.teleportToSeaNear(100, 400);
      for (let i = 2; i < M.WorldConst.TOTAL_FLEETS; i++) m.fleet(i).flags = 0;
      const f = m.fleet(1);
      Object.assign(f.data, { x: 110, y: 400, dir: 2, destX: 120, destY: 400, mission: 3,
        routeFlags: M.RouteFlag.TO_DESTINATION | M.RouteFlag.NEEDS_ROUTE });
      g.windCur = (dir << 3) | 3;
      g.portFlags = (2 << 3) | 4;
      c.noFleets = false;
      await sea.fleetsMove();
      const speed = sea.fleetSpeed(f, 2, 4, 3, dir);
      sea.stepContinuousFrame(sea.calcSeaStepMs() / 1000);
      const [x, y] = sea.getContinuousFleetPos(f);
      assert.ok(speed > 0 && Math.abs(x - 110 - speed / 60) < 1e-7, String(x));
      assert.ok(Math.abs(y - 400) < 1e-7, String(y));
    }
  });

  await test("海图点选码头旁的水格，存读后仍以水格为终点，改委任港口后恢复靠港判定", async () => {
    const a = session(), { sea, c, m, F } = a;
    await depart(a);
    const port = m.port(1);
    port.region |= M.PortRegion.DISCOVERED;
    m.person(m.partyCrew(0)).skills |= M.SkillFlag.SURVEY;
    const [wx, wy] = sea.findPortSeaCoord(port.x, port.y);
    c.ui.primitives.selectSeaWorldTarget = async () => ({ wx, wy });
    assert.equal(await sea.chooseDest(), 1);
    assert.equal(sea.resolveDelegatedPortId(F), null);
    await sea.heroMove();
    const slot = await snapshot(c);
    for (const game of [await restore(slot), await restore(slot, a)]) {
      assert.deepEqual([game.F.destX, game.F.destY], [wx, wy]);
      assert.equal(game.sea.resolveDelegatedPortId(game.F), null);
      assert.equal(game.sea.delegatedPortName(), "");
      assert.equal(game.sea.delegateToPort(1), 1);
      const back = await restore(await snapshot(game.c));
      assert.equal(back.sea.resolveDelegatedPortId(back.F), 1);
    }
  });
}
