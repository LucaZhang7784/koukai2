// renderer/world/port.ts — 港口宽屏渲染
import { ISO_ENABLED, ISO_Y_SCALE, logicalToIso, sortIsoQueue } from "../../platform/iso.ts";
import { isMirandaOttomanDisguised } from "../../model/world_helpers.ts";
import { VIEW_W, VIEW_H } from "../../platform/view.ts";
import type { Screen } from "../screen.ts";
import type { PortScene } from "../../scenes/port.ts";
import { getSharedStageRenderer } from "../stage_gl.ts";
import { hideSeaDiorama3D } from "../stage_3d/sea_diorama.ts";
import type { StageBuilding, StageSprite } from "../stage_gl/types.ts";
import { TILE, nowMs, clamp, portModeFromTime, resolveGlTex, calcFadeFactor, evictUploadedGlImages, readyImg, drawSheetTileDirect, applyAtmosphereTint } from "./tiles.ts";
import { portSmoothBox, stepGridTween, evalGridTween, lastPortIdBox, lastPortWBox, lastPortHBox, portWaitStartMsBox, drawFloatingHud, getWideStageCtx, wideStageCanvasBox } from "./stage.ts";
import { P_MAP_W, PORT_NPC_HIDDEN, PORT_WALK_TICKS } from "../../scenes/port/util.ts";

/** 16:9 全屏港口渲染器（60fps 平滑角色/NPC 移动与锁定居中镜头） */
export function renderWidePort(ctx: CanvasRenderingContext2D, scr: Screen, portScene: PortScene) {
  hideSeaDiorama3D();
  const art = portScene.c.art;
  const M = portScene.map;
  if (!M || !art) return;

  const vw = scr?.viewW || VIEW_W;
  const vh = scr?.viewH || VIEW_H;
  const heroWX = portScene.vx + portScene.hx;
  const heroWY = portScene.vy + portScene.hy;
  const viewCols = vw / TILE;
  const viewRows = vh / TILE;
  const maxCamX = Math.max(0, P_MAP_W - viewCols);
  const maxCamY = Math.max(0, P_MAP_W - viewRows);

  const sys = portScene.c?.sys;
  const tNow = sys?._frameDriverActive && typeof sys.lastFrameMs === "number" ? sys.lastFrameMs : nowMs();
  const portId = portScene.port ?? -1;
  const portY = portId >= 100 ? portScene.m.port(portId)?.y : undefined;
  const snowFactor = portY === undefined ? 0 : portY <= 165 ? 1 : portY <= 215 ? 0.72 : 0;
  const gapReset = !portSmoothBox.v || portSmoothBox.v.scene !== portScene || portSmoothBox.v.portId !== portId || tNow - portSmoothBox.v.lastMs > 220;
  const dt = gapReset ? 16 : Math.min(50, Math.max(0, tNow - portSmoothBox.v!.lastMs));

  const speedScale = Math.max(0.25, portScene.c?.sys?.timeScale || 1);
  const portWalkTicks = PORT_WALK_TICKS;
  const stepDur = Math.max(18, (portWalkTicks * 16.75) / speedScale);

  const rawCam = Boolean(portScene._rawCutsceneCamera);
  const heroTw = stepGridTween(portSmoothBox.v?.hero, heroWX, heroWY, dt, stepDur, gapReset || rawCam);
  const [visHeroX, visHeroY] = !rawCam ? evalGridTween(heroTw) : [heroWX, heroWY];
  const camX = clamp(visHeroX - (viewCols / 2 - 1), 0, maxCamX);
  const camY = clamp(visHeroY - (viewRows / 2 - 1), 0, maxCamY);

  portSmoothBox.v = {
    scene: portScene,
    portId,
    lastMs: tNow,
    hero: heroTw,
    npcs: gapReset ? Array(8).fill(undefined) : portSmoothBox.v!.npcs,
  };

  // 以整像素对齐相机，消除平滑卷动时的图块 1px 接缝
  const camPxX = clamp(Math.round(camX * TILE), 0, Math.round(maxCamX * TILE));
  const camPxY = clamp(Math.round(camY * TILE), 0, Math.round(maxCamY * TILE));
  const startCol = ISO_ENABLED ? 0 : Math.max(0, Math.floor(camPxX / TILE));
  const endCol = ISO_ENABLED ? P_MAP_W - 1 : Math.min(P_MAP_W - 1, Math.floor((camPxX + vw - 1) / TILE));
  const startRow = ISO_ENABLED ? 0 : Math.max(0, Math.floor(camPxY / TILE));
  const endRow = ISO_ENABLED ? P_MAP_W - 1 : Math.min(P_MAP_W - 1, Math.floor((camPxY + vh - 1) / TILE));

  const project = (x: number, y: number) => ISO_ENABLED ? logicalToIso(x, y, vw, vh) : { x, y };
  const onScreen = (x: number, y: number, pad: number) => x >= -pad && x <= vw + pad && y >= -pad && y <= vh + pad;
  const upright = (anchorX: number, anchorY: number, w: number, h: number) => {
    const p = project(anchorX, anchorY);
    return { xPx: p.x - w * 0.5, yPx: p.y - h, sortY: p.y, ...(ISO_ENABLED ? { isoX0: anchorX, isoY0: anchorY, isoX1: anchorX, isoY1: anchorY } : {}) };
  };

  // 收集角色清单 (先计算平滑位置以便 WebGL2 与 2D 两条路径复用)
  const visibleSprites: StageSprite[] = [];
  if (!portScene.night()) {
    for (let i = 0; i < 8; i++) {
      const n = portScene.npc(i);
      if (n.x === PORT_NPC_HIDDEN || n.y === PORT_NPC_HIDDEN) {
        portSmoothBox.v.npcs[i] = undefined;
        continue;
      }
      const nTw = stepGridTween(portSmoothBox.v.npcs[i], n.x, n.y, dt, stepDur * 1.15, gapReset);
      portSmoothBox.v.npcs[i] = nTw;
      const [nx, ny] = evalGridTween(nTw);
      const sx = Math.round(nx * TILE) - camPxX;
      const sy = Math.round(ny * TILE) - camPxY;
      if (!onScreen(project(sx + TILE, sy + TILE * 2).x, project(sx + TILE, sy + TILE * 2).y, 128)) continue;
      let globalIdx: number;
      if (i < 4) {
        // 城镇行走 NPC（0/2=帽女 Row 6 -> atlas 21..22; 1/3=胡子水手 Row 7 -> atlas 23..24）：
        // 统一使用新版 MOONTOWN v2 四帧四向图集（168..199），彻底告别旧版圆润高光图块！
        const npcCharRow = 6 + (i & 1);
        const npcMoving = nTw.elapsed < nTw.dur || Math.hypot(nx - n.x, ny - n.y) > 0.02;
        const nProg = nTw.dur > 0 ? Math.min(1, Math.max(0, nTw.elapsed / nTw.dur)) : 0;
        const nParity = ((n.x + n.y) & 1);
        const nIsPassing = !npcMoving || nProg >= 0.60;
        const nFrame = npcMoving ? (nIsPassing ? (nParity === 0 ? 1 : 3) : (nParity === 0 ? 0 : 2)) : 1;
        globalIdx = 72 + npcCharRow * 16 + n.d * 4 + nFrame;
      } else {
        const anim = portScene._npcFrames?.[i - 4] ?? ((portScene.toggle ^ i) & 1);
        const localIdx = (n.d + 12) * 2 + anim;
        globalIdx = 48 + Math.max(0, Math.min(23, localIdx - 8));
      }
      visibleSprites.push({ spriteIdx: globalIdx, ...upright(sx + TILE, sy + TILE * 2, TILE * 2, TILE * 2), w: TILE * 2, h: TILE * 2 });
    }
  } else {
    portSmoothBox.v.npcs.fill(undefined);
  }

  const hDir = portScene._lastDir ?? 2;
  const heroMoving = heroTw.elapsed < heroTw.dur || Math.hypot(visHeroX - heroWX, visHeroY - heroWY) > 0.02;
  const pState = portScene as any;
  const tileKey = `${heroWX},${heroWY}`;
  if (pState._heroLastTileKey !== tileKey) {
    pState._heroLastTileKey = tileKey;
    pState._heroStepCount = ((pState._heroStepCount ?? 0) + 1) | 0;
  }
  const stepProg = heroTw.dur > 0 ? Math.min(1, Math.max(0, heroTw.elapsed / heroTw.dur)) : 0;
  const stepParity = (pState._heroStepCount ?? 0) & 1;
  const hPhase = portScene.phase ? 1 : 0;
  const isMirandaDisguised = isMirandaOttomanDisguised(portScene.m);
  const heroSpriteRow =
    typeof portScene._overrideHeroSpriteRow === "number"
      ? portScene._overrideHeroSpriteRow
      : isMirandaDisguised
        ? 6
        : portScene.m.globals.hero;
  // 全 8 名主角/角色 4 帧完整步行周期（Row 9–24，globalIdx 72..199）：全 4 方向 W/A/S/D 全面启用！
  // 严格贴地（heroBob = 0，彻底禁止垂直跳动），仅靠水平 60/40 步态节拍与轻快 1/3 ease-out 落脚表现节奏感。
  let heroSpriteIdx: number;
  let drawHeroX = visHeroX;
  let drawHeroY = visHeroY;
  if (heroSpriteRow >= 0 && heroSpriteRow <= 7) {
    const dirBase = 72 + heroSpriteRow * 16 + hDir * 4;
    const isPassing = !heroMoving || stepProg >= 0.60;
    const frameOffset = heroMoving
      ? (isPassing ? (stepParity === 0 ? 1 : 3) : (stepParity === 0 ? 0 : 2))
      : 1;
    heroSpriteIdx = dirBase + frameOffset;
    if (heroMoving) {
      // 保留线性基准位移的 2/3，仅叠加原 ease-out 前蹿增量的 1/3（轻盈不窜跳）
      const easedPunch = 1 - Math.pow(1 - stepProg, 1.85);
      const eased = stepProg + (easedPunch - stepProg) / 3;
      drawHeroX = heroTw.fromX + (heroTw.toX - heroTw.fromX) * eased;
      drawHeroY = heroTw.fromY + (heroTw.toY - heroTw.fromY) * eased;
    }
  } else {
    heroSpriteIdx = heroSpriteRow * 8 + hDir * 2 + hPhase;
  }
  const hxPx = Math.round(drawHeroX * TILE) - camPxX;
  const hyPx = Math.round(drawHeroY * TILE) - camPxY;
  if (!portScene._hideHeroSprite) {
    visibleSprites.push({ spriteIdx: heroSpriteIdx, ...upright(hxPx + TILE, hyPx + TILE * 2, TILE * 2, TILE * 2), w: TILE * 2, h: TILE * 2 });
  }
  if (Array.isArray(portScene._extraCutsceneSprites)) {
    for (const ex of portScene._extraCutsceneSprites) {
      const exPx = Math.round(ex.wx * TILE) - camPxX;
      const eyPx = Math.round(ex.wy * TILE) - camPxY;
      if (!onScreen(project(exPx + TILE, eyPx + TILE * 2).x, project(exPx + TILE, eyPx + TILE * 2).y, 128)) continue;
      visibleSprites.push({ spriteIdx: ex.spriteIdx, ...upright(exPx + TILE, eyPx + TILE * 2, TILE * 2, TILE * 2), w: TILE * 2, h: TILE * 2 });
    }
  }

  const portMode = typeof portScene.time === "number" ? portModeFromTime(portScene.time) : undefined;

  const glCandidate = getSharedStageRenderer();
  const glLive = glCandidate && glCandidate.isReady() ? glCandidate : null;
  const portLayout = portScene.layoutBaseMap && portScene.portLayout ? portScene.portLayout : null;
  const bldAlbS = resolveGlTex(glLive, art, "bld_alb", portLayout ? art.buildingAtlasUrl?.(portLayout.style) : null);
  const bldNrmS = resolveGlTex(glLive, art, "bld_nrm", portLayout ? art.buildingAtlasNormalUrl?.(portLayout.style) : null);
  const bldMatS = resolveGlTex(glLive, art, "bld_mat", portLayout ? art.buildingAtlasMatUrl?.(portLayout.style) : null);
  const groundAlbS = resolveGlTex(glLive, art, "ground_alb", portLayout ? art.groundAtlasUrl?.() : null);
  const groundNrmS = resolveGlTex(glLive, art, "ground_nrm", portLayout ? art.groundNormalUrl?.() : null);
  const arrowAlbS = resolveGlTex(glLive, art, "door_arrow_alb", art.doorArrowsUrl?.());
  const arrowNrmS = resolveGlTex(glLive, art, "door_arrow_nrm", art.doorArrowsNormalUrl?.());
  const propsAlbS = resolveGlTex(glLive, art, "port_props_alb", portLayout ? art.portPropsUrl?.() : null);
  const propsNrmS = resolveGlTex(glLive, art, "port_props_nrm", portLayout ? art.portPropsNormalUrl?.() : null);
  const portShipsAlbS = resolveGlTex(glLive, art, "port_ships_alb", portLayout ? art.sheetUrl?.("sea_ships") : null);
  const portShipsNrmS = resolveGlTex(glLive, art, "port_ships_nrm", portLayout ? art.sheetNormalUrl?.("sea_ships") : null);
  const useLayoutBuildings = Boolean(portLayout && (portLayout.buildings.length === 0 || bldAlbS.ready));
  const mapBytes: Uint8Array = portScene.layoutBaseMap ?? M;
  const visibleBuildings: StageBuilding[] = [];
  if (useLayoutBuildings && portLayout) {
    for (const b of portLayout.buildings) {
      if (!b.uvRect) continue;
      const bx = b.x * TILE - camPxX;
      const by = b.y * TILE - camPxY;
      const bw = b.w * TILE;
      const bh = b.h * TILE;
      const spriteYShift = b.kStr.startsWith("shipyard|") ? 20 : 0;
      if (ISO_ENABLED) {
        const left = project(bx, by + bh);
        const right = project(bx + bw, by);
        const bottom = project(bx + bw, by + bh);
        const isoW = right.x - left.x;
        const isoH = isoW * (bh / Math.max(1, bw));
        const w = isoW * 1.25;
        const h = isoH * 1.25;
        const xPx = left.x + (isoW - w) * 0.5;
        const yPx = bottom.y - spriteYShift - h;
        if (xPx + w < -128 || xPx > vw + 128 || yPx + h < -128 || yPx > vh + 128) continue;
        visibleBuildings.push({ xPx, yPx, sortY: project(bx + bw * 0.5, by + bh * 0.5).y, w, h, isoX0: bx, isoY0: by, isoX1: bx + bw, isoY1: by + bh, uvRect: b.uvRect });
      } else {
        if (!onScreen(project(bx + bw * 0.5, by + bh).x, project(bx + bw * 0.5, by + bh).y, Math.max(128, bw, bh))) continue;
        const w = bw * 1.25;
        const h = bh * 1.25;
        visibleBuildings.push({
          ...upright(bx + bw * 0.5, by + bh - spriteYShift, w, h),
          w,
          h,
          uvRect: b.uvRect,
        });
      }
    }
  }

  // 港湾固定停泊帆船（配置写死在 port_layouts.json，位置恒定不随进港随机变化）
  const visiblePortShips: StageBuilding[] = [];
  if (useLayoutBuildings && portLayout && Array.isArray(portLayout.ships) && portLayout.ships.length > 0 && portShipsAlbS.ready) {
    const shipsMeta = art.sheet?.("sea_ships");
    const scols = shipsMeta?.cols || 8;
    const srows = shipsMeta?.rows || 4;
    const spPadU = 0.5 / Math.max(1, scols * 128);
    const spPadV = 0.5 / Math.max(1, srows * 128);
    for (const sh of portLayout.ships) {
      const sw = Math.round(sh.size * TILE * 1.20);
      const shPx = sw;
      const bob = Math.sin(tNow * 0.0022 + sh.x * 0.7 + sh.y * 0.5) * 1.4;
      if (!onScreen(project(sh.x * TILE - camPxX, sh.y * TILE - camPxY).x, project(sh.x * TILE - camPxX, sh.y * TILE - camPxY).y, Math.max(128, sw))) continue;
      const col = sh.spriteIdx % scols;
      const row = Math.floor(sh.spriteIdx / scols);
      visiblePortShips.push({
        ...(ISO_ENABLED ? upright(sh.x * TILE - camPxX, sh.y * TILE - camPxY + bob, sw, shPx) : { xPx: Math.round(sh.x * TILE - sw * 0.5 - camPxX), yPx: sh.y * TILE - shPx * 0.90 - camPxY + bob, sortY: Math.round(sh.y * TILE - camPxY) }),
        w: sw,
        h: shPx,
        uvRect: [col / scols + spPadU, row / srows + spPadV, (col + 1) / scols - spPadU, (row + 1) / srows - spPadV],
      });
    }
  }

  // 草地固定装饰：低矮野草/花丛（贴地绘于人物脚下）与立面树木/灌木（按树干底 sortY 交错遮挡，100% 不阻挡行走）
  const visibleGroundProps: StageBuilding[] = [];
  const visibleUprightProps: StageBuilding[] = [];
  if (useLayoutBuildings && portLayout && Array.isArray(portLayout.props) && portLayout.props.length > 0 && propsAlbS.ready) {
    for (const pr of portLayout.props) {
      const pw = Math.round(pr.size * TILE);
      const ph = pw;
      if (!onScreen(project(pr.x * TILE - camPxX, pr.y * TILE - camPxY).x, project(pr.x * TILE - camPxX, pr.y * TILE - camPxY).y, Math.max(128, pw))) continue;
      const item: StageBuilding = {
        ...(ISO_ENABLED ? upright(pr.x * TILE - camPxX, pr.y * TILE - camPxY, pw, ph) : { xPx: Math.round(pr.x * TILE - pw * 0.5 - camPxX), yPx: Math.round(pr.y * TILE - ph * 0.95 - camPxY), sortY: Math.round(pr.y * TILE - camPxY) }),
        w: pw,
        h: ph,
        uvRect: pr.uvRect,
      };
      if (pr.ground) visibleGroundProps.push(item);
      else visibleUprightProps.push(item);
    }
  }

  const visibleDoorArrows: StageBuilding[] = [];
  if (useLayoutBuildings && portScene.entrances && arrowAlbS.ready) {
    const arrowStyle = (portLayout?.style ?? 0) % 7;
    const u0 = arrowStyle / 7 + 0.002;
    const u1 = (arrowStyle + 1) / 7 - 0.002;
    const aSz = Math.round(TILE * 1.65);
    for (let k = 0; k < 12; k++) {
      const [dxTile, dyTile] = portScene.entrance(k);
      if ((dxTile === 0 && dyTile === 0) || dxTile >= P_MAP_W - 1 || dyTile >= P_MAP_W - 1) continue;
      const bob = Math.sin(tNow * 0.0045 + k * 0.7) * 3.0;
      const ax = Math.round((dxTile + 1.0) * TILE - aSz * 0.5 - camPxX);
      const ay = ISO_ENABLED
        ? Math.round((dyTile + 1.15) * TILE + bob - camPxY)
        : Math.round((dyTile + 0.35) * TILE - aSz * (37 / 96) + bob - camPxY);
      const bldBottom = (dyTile + 1.0) * TILE - camPxY;
      const arrowAnchorY = ISO_ENABLED ? ay : ay + aSz;
      if (!onScreen(project(ax + aSz * 0.5, arrowAnchorY).x, project(ax + aSz * 0.5, arrowAnchorY).y, 128)) continue;
      visibleDoorArrows.push({ ...(ISO_ENABLED ? { ...upright(ax + aSz * 0.5, ay, aSz, aSz), sortY: project(dxTile * TILE + TILE - camPxX, dyTile * TILE + TILE - camPxY).y + 2, isoX0: dxTile * TILE + TILE - camPxX, isoY0: dyTile * TILE + TILE - camPxY, isoX1: dxTile * TILE + TILE - camPxX, isoY1: dyTile * TILE + TILE - camPxY } : { xPx: ax, yPx: ay, sortY: bldBottom + 2 }), w: aSz, h: aSz, uvRect: [u0, 0.004, u1, 0.996] });
    }
  }

  // 优先走 WebGL2 实时光影/法线/阴影/波光水面/移轴景深管线
  if (glCandidate) {
    const charsMeta = art.sheet?.("chars");
    const glBldReady = !portLayout || portLayout.buildings.length === 0 || (bldAlbS.ready && bldNrmS.ready && bldMatS.ready);
    const glArrowReady = !portLayout || visibleDoorArrows.length === 0 || (arrowAlbS.ready && arrowNrmS.ready);
    const useGlGround = Boolean(useLayoutBuildings && portScene.groundMap && groundAlbS.ready && groundNrmS.ready);
    const chAlbS = resolveGlTex(glLive, art, "chAlb", art.sheetUrl?.("chars"));
    const chNrmS = resolveGlTex(glLive, art, "chNrm", art.sheetNormalUrl?.("chars"));
    const useGlArrows = Boolean(useLayoutBuildings && visibleDoorArrows.length > 0 && arrowAlbS.ready && arrowNrmS.ready);
    const useGlPortShips = Boolean(useLayoutBuildings && visiblePortShips.length > 0 && portShipsAlbS.ready && portShipsNrmS.ready);
    const useGlPortProps = Boolean(
      useLayoutBuildings &&
      (visibleGroundProps.length > 0 || visibleUprightProps.length > 0) &&
      propsAlbS.ready &&
      propsNrmS.ready,
    );
    if (
      glLive &&
      charsMeta &&
      glBldReady &&
      useGlGround &&
      glArrowReady &&
      chAlbS.ready &&
      chNrmS.ready
    ) {
      const { mode, fade } = calcFadeFactor(scr, portMode);
      const baseRw = scr?.canvas?.width || vw;
      const baseRh = scr?.canvas?.height || vh;
      const glOut = glLive.render({
        vw,
        vh,
        rw: baseRw,
        rh: baseRh,
        mapBytes,
        mapW: P_MAP_W,
        mapH: P_MAP_W,
        camPxX,
        camPxY,
        tilePx: TILE,
        timeSec: tNow * 0.001,
        mode,
        fade,
        heroScreenX: project(hxPx + TILE, hyPx + TILE * 1.4).x,
        heroScreenY: project(hxPx + TILE, hyPx + TILE * 1.4).y,
        albSheet: null,
        nrmSheet: null,
        matSheet: null,
        charsAlb: chAlbS.img,
        charsNrm: chNrmS.img,
        sheetCols: 16,
        sheetRows: 15,
        charsCols: charsMeta.cols,
        charsRows: charsMeta.rows,
        sprites: visibleSprites,
        bldAlb: useLayoutBuildings && bldAlbS.ready ? bldAlbS.img : null,
        bldNrm: useLayoutBuildings && bldNrmS.ready ? bldNrmS.img : null,
        bldMat: useLayoutBuildings && bldMatS.ready ? bldMatS.img : null,
        buildings: useLayoutBuildings && glBldReady ? visibleBuildings : undefined,
        doorArrows: useGlArrows ? visibleDoorArrows : undefined,
        doorArrowAlb: useGlArrows ? arrowAlbS.img : null,
        doorArrowNrm: useGlArrows ? arrowNrmS.img : null,
        portShips: useGlPortShips ? visiblePortShips : undefined,
        portShipsAlb: useGlPortShips ? portShipsAlbS.img : null,
        portShipsNrm: useGlPortShips ? portShipsNrmS.img : null,
        groundProps: useGlPortProps ? visibleGroundProps : undefined,
        uprightProps: useGlPortProps ? visibleUprightProps : undefined,
        portPropsAlb: useGlPortProps ? propsAlbS.img : null,
        portPropsNrm: useGlPortProps ? propsNrmS.img : null,
        groundBytes: portScene.groundMap,
        groundAtlas: groundAlbS.img,
        groundNrm: groundNrmS.img,
        imgUrls: {
          chAlb: chAlbS.url,
          chNrm: chNrmS.url,
          bld_alb: useLayoutBuildings && glBldReady ? bldAlbS.url : null,
          bld_nrm: useLayoutBuildings && glBldReady ? bldNrmS.url : null,
          bld_mat: useLayoutBuildings && glBldReady ? bldMatS.url : null,
          ground_alb: groundAlbS.url,
          ground_nrm: groundNrmS.url,
          door_arrow_alb: useGlArrows ? arrowAlbS.url : null,
          door_arrow_nrm: useGlArrows ? arrowNrmS.url : null,
          port_ships_alb: useGlPortShips ? portShipsAlbS.url : null,
          port_ships_nrm: useGlPortShips ? portShipsNrmS.url : null,
          port_props_alb: useGlPortProps ? propsAlbS.url : null,
          port_props_nrm: useGlPortProps ? propsNrmS.url : null,
        },
        portStyle: portLayout?.style ?? 0,
        snowFactor,
      });
      if (glOut && glLive.isReady()) {
        lastPortIdBox.v = portId;
        lastPortWBox.v = vw;
        lastPortHBox.v = vh;
        portWaitStartMsBox.v = 0;
        evictUploadedGlImages(art, [
          chAlbS, chNrmS, bldAlbS, bldNrmS, bldMatS, groundAlbS, groundNrmS, arrowAlbS, arrowNrmS,
          ...(useGlPortShips ? [portShipsAlbS, portShipsNrmS] : []),
          ...(useGlPortProps ? [propsAlbS, propsNrmS] : []),
        ]);
        if (!scr?.presentGlCanvas?.(glOut)) {
          ctx.imageSmoothingEnabled = glOut.width !== baseRw || glOut.height !== baseRh;
          ctx.imageSmoothingQuality = "high";
          ctx.drawImage(glOut, 0, 0, glOut.width, glOut.height, 0, 0, vw, vh);
        }
        if (!scr?._skipHud) drawFloatingHud(portScene, false);
        return;
      }
    }

    // 切后台恢复 WebGL2 上下文或重传高清贴图期间，保持上一帧干净画面而不回落到旧版 2D 图块，彻底杜绝新旧材质重叠闪烁
    if (!portWaitStartMsBox.v) portWaitStartMsBox.v = tNow;
    if (tNow - portWaitStartMsBox.v < 1500) {
      if (lastPortIdBox.v !== portId || lastPortWBox.v !== vw || lastPortHBox.v !== vh) {
        ctx.fillStyle = "#081424";
        ctx.fillRect(0, 0, vw, vh);
      } else {
        scr?.keepGlCanvas?.();
      }
      if (!scr?._skipHud) drawFloatingHud(portScene, false);
      return;
    }
  } else {
    lastPortIdBox.v = -1;
    portWaitStartMsBox.v = 0;
  }

  const bldAlb = !bldAlbS.isBitmap && readyImg(bldAlbS.img as HTMLImageElement | null) ? (bldAlbS.img as HTMLImageElement) : null;
  const groundAlb = !groundAlbS.isBitmap && readyImg(groundAlbS.img as HTMLImageElement | null) ? (groundAlbS.img as HTMLImageElement) : null;
  const arrowAlb = !arrowAlbS.isBitmap && readyImg(arrowAlbS.img as HTMLImageElement | null) ? (arrowAlbS.img as HTMLImageElement) : null;
  const propsAlb = !propsAlbS.isBitmap && readyImg(propsAlbS.img as HTMLImageElement | null) ? (propsAlbS.img as HTMLImageElement) : null;
  const portShipsAlb = !portShipsAlbS.isBitmap && readyImg(portShipsAlbS.img as HTMLImageElement | null) ? (portShipsAlbS.img as HTMLImageElement) : null;
  const useLayoutBuildings2d = Boolean(portLayout && portScene.groundMap && (portLayout.buildings.length === 0 || bldAlb));

  const wctx = getWideStageCtx(ctx, vw, vh);
  wctx.fillStyle = "#081424";
  wctx.fillRect(0, 0, vw, vh);
  wctx.imageSmoothingEnabled = true;
  wctx.imageSmoothingQuality = "high";

  let usedLayoutMap = false;
  wctx.save();
  if (ISO_ENABLED) {
    const a = Math.SQRT1_2;
    wctx.translate(vw * 0.5, vh * 0.5);
    wctx.transform(a, a * ISO_Y_SCALE, -a, a * ISO_Y_SCALE, 0, 0);
    wctx.translate(-vw * 0.5, -vh * 0.5);
  }
  if (useLayoutBuildings2d && portScene.groundMap) {
    const gMap: Uint8Array = portScene.groundMap;
    const gStyle = portLayout?.style ?? 0;
    const gw = groundAlb ? (groundAlb.naturalWidth || groundAlb.width) : 0;
    const gh = groundAlb ? (groundAlb.naturalHeight || groundAlb.height) : 0;
    for (let my = startRow; my <= endRow; my++) {
      const rowOff = my * P_MAP_W;
      const dy = my * TILE - camPxY;
      for (let mx = startCol; mx <= endCol; mx++) {
        const g = gMap[rowOff + mx];
        const dx = mx * TILE - camPxX;
        if (g === 0) {
          wctx.fillStyle = snowFactor > 0 ? "#31566d" : "#104490";
          wctx.fillRect(dx, dy, TILE, TILE);
        } else if (groundAlb && gw > 0 && gh > 0) {
          const qx = g === 3 ? 0 : g === 2 ? gw >> 1 : (gStyle < 2 ? 0 : gw >> 1);
          const qy = g === 1 ? 0 : gh >> 1;
          wctx.drawImage(groundAlb, qx, qy, gw >> 1, gh >> 1, dx, dy, TILE, TILE);
          if (snowFactor > 0) {
            wctx.fillStyle = g === 3 ? `rgba(208, 222, 235, ${snowFactor * 0.48})` : g === 2 ? `rgba(192, 218, 230, ${snowFactor * 0.85})` : `rgba(220, 234, 242, ${snowFactor * 0.9})`;
            wctx.fillRect(dx, dy, TILE, TILE);
          }
        } else {
          wctx.fillStyle = snowFactor > 0
            ? g === 3 ? "#aeb9c4" : g === 2 ? "#c0dae6" : "#dceaf2"
            : g === 3 ? "#8c8274" : g === 2 ? "#bea06e" : "#2f6b3a";
          wctx.fillRect(dx, dy, TILE, TILE);
        }
      }
    }
    usedLayoutMap = true;
  } else {
    wctx.fillStyle = "#104490";
    wctx.fillRect(0, 0, vw, vh);
  }

  wctx.restore();

  const drawAtlasSprite2d = (img: HTMLImageElement, b: StageBuilding) => {
    const [u0, v0, u1, v1] = b.uvRect;
    const sw = img.naturalWidth || img.width;
    const sh = img.naturalHeight || img.height;
    wctx.drawImage(
      img,
      Math.round(u0 * sw),
      Math.round(v0 * sh),
      Math.round((u1 - u0) * sw),
      Math.round((v1 - v0) * sh),
      b.xPx,
      b.yPx,
      b.w,
      b.h,
    );
  };

  if (useLayoutBuildings2d && visibleGroundProps.length > 0 && propsAlb) {
    for (const g of visibleGroundProps) drawAtlasSprite2d(propsAlb, g);
  }

  if (useLayoutBuildings2d && visibleDoorArrows.length > 0 && arrowAlb) {
    for (const a of visibleDoorArrows) drawAtlasSprite2d(arrowAlb, a);
  }

  type DrawItem = ({ kind: "bld" | "prop" | "ship"; b: StageBuilding } | { kind: "sp"; sp: StageSprite }) & Pick<StageBuilding, "sortY" | "xPx" | "yPx" | "w" | "h" | "isoX0" | "isoY0" | "isoX1" | "isoY1">;
  const drawItems: DrawItem[] = [];
  if (useLayoutBuildings2d && bldAlb) {
    for (const b of visibleBuildings) drawItems.push({ kind: "bld", ...b, b });
  }
  if (useLayoutBuildings2d && propsAlb) {
    for (const pr of visibleUprightProps) drawItems.push({ kind: "prop", ...pr, b: pr });
  }
  if (useLayoutBuildings2d && portShipsAlb) {
    for (const sh of visiblePortShips) drawItems.push({ kind: "ship", ...sh, b: sh });
  }
  for (const sp of visibleSprites) drawItems.push({ kind: "sp", ...sp, sp });
  if (ISO_ENABLED) drawItems.splice(0, drawItems.length, ...sortIsoQueue(drawItems));
  else drawItems.sort((a, b) => a.sortY - b.sortY);

  for (const it of drawItems) {
    if (it.kind === "bld" && bldAlb) {
      drawAtlasSprite2d(bldAlb, it.b);
    } else if (it.kind === "prop" && propsAlb) {
      drawAtlasSprite2d(propsAlb, it.b);
    } else if (it.kind === "ship" && portShipsAlb) {
      drawAtlasSprite2d(portShipsAlb, it.b);
    } else if (it.kind === "sp") {
      const sp = it.sp;
      drawSheetTileDirect(wctx, art, "chars", sp.spriteIdx, sp.xPx, sp.yPx, sp.w, sp.h, scr, false);
    }
  }

  if (usedLayoutMap) {
    applyAtmosphereTint(wctx, scr, vw, vh, portMode);
  }

  if (wideStageCanvasBox.v && wctx !== ctx) {
    ctx.imageSmoothingEnabled = false;
    ctx.drawImage(wideStageCanvasBox.v, 0, 0, vw, vh, 0, 0, vw, vh);
  }

  // 悬浮现代 HUD（所有日夜时段色调直接由原版 16 色调色盘呈现，无人工打灯覆层）
  if (!scr?._skipHud) drawFloatingHud(portScene, false);
}
