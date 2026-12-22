// renderer/stage_gl/render.ts — StagePortRenderer: 1-Pass 前向渲染（地形 + 阴影 + 实体，桌面端可选 Bloom/DoF）
import { ISO_ENABLED, ISO_Y_SCALE, sortIsoQueue } from "../../platform/iso.ts";
import type { StagePortRenderer } from "../stage_gl.ts";
import type { StageSprite, StageBuilding, StageRenderParams } from "./types.ts";
import { getGraphicsQualityProfile } from "../../platform/graphics_quality.ts";

function invalidateFbo(gl: WebGL2RenderingContext, attachments: number[]): void {
  if (typeof gl.invalidateFramebuffer === "function") {
    gl.invalidateFramebuffer(gl.FRAMEBUFFER, attachments);
  }
}

const beaconMixState = { val: 0, lastMs: 0 };
const portEnvMixState = { active: false, night: 0, dawn: 0, dusk: 0, overcast: 0, lastMs: 0 };

export const renderMethods = {

  render(p: StageRenderParams): HTMLCanvasElement | null {
    if (!this.isReady()) return null;
    try {
      this.finalizePendingPrograms();
      return this.renderInternal(p);
    } catch (e) {
      if (this.gl.isContextLost() || this.contextLost) {
        this.handleContextLost();
        return null;
      }
      console.error("WebGL2 渲染异常，回退 2D 渲染:", e);
      this.permanentlyBroken = true;
      return null;
    }
  },

  renderInternal(p: StageRenderParams): HTMLCanvasElement | null {
    const gl = this.gl;
    const isSea = p.sceneKind === "sea";
    const keyPfx = isSea ? "sea_" : "";
    const rw = Math.max(1, Math.round(p.rw ?? p.vw));
    const rh = Math.max(1, Math.round(p.rh ?? p.vh));
    const q = getGraphicsQualityProfile();
    const directToScreen =
      q.bloomPasses === 0 &&
      q.bloomStrength <= 0.001 &&
      q.dofScale <= 0.001;
    this.ensureTargets(rw, rh, !directToScreen);

    const urls = p.imgUrls;
    const chAlbTex = this.getImageTex(keyPfx + "chAlb", p.charsAlb, true, urls?.chAlb);
    const chNrmTex = this.getImageTex(keyPfx + "chNrm", p.charsNrm, true, urls?.chNrm);
    const dummyTex = this.getDummyTex();

    const sortedSpr = [...p.sprites].sort((a, b) => a.sortY - b.sortY);
    const hasBlds = Boolean(
      p.buildings &&
      p.buildings.length > 0 &&
      (p.bldAlb || this.hasImageTex("bld_alb", urls?.bld_alb)) &&
      (p.bldNrm || this.hasImageTex("bld_nrm", urls?.bld_nrm)) &&
      (p.bldMat || this.hasImageTex("bld_mat", urls?.bld_mat)),
    );
    const bldList = hasBlds ? [...p.buildings!].sort((a, b) => a.sortY - b.sortY) : [];
    const hasArrows = Boolean(
      p.doorArrows &&
      p.doorArrows.length > 0 &&
      (p.doorArrowAlb || this.hasImageTex("door_arrow_alb", urls?.door_arrow_alb)) &&
      (p.doorArrowNrm || this.hasImageTex("door_arrow_nrm", urls?.door_arrow_nrm)),
    );
    const hasPortShips = Boolean(
      !isSea &&
      p.portShips &&
      p.portShips.length > 0 &&
      (p.portShipsAlb || this.hasImageTex("port_ships_alb", urls?.port_ships_alb)) &&
      (p.portShipsNrm || this.hasImageTex("port_ships_nrm", urls?.port_ships_nrm)),
    );
    const hasPropsTex = Boolean(
      !isSea &&
      (p.portPropsAlb || this.hasImageTex("port_props_alb", urls?.port_props_alb)) &&
      (p.portPropsNrm || this.hasImageTex("port_props_nrm", urls?.port_props_nrm)),
    );
    const hasGroundProps = Boolean(hasPropsTex && p.groundProps && p.groundProps.length > 0);
    const hasUprightProps = Boolean(hasPropsTex && p.uprightProps && p.uprightProps.length > 0);
    const hasEntities = sortedSpr.length > 0 || bldList.length > 0 || hasArrows || hasPortShips || hasGroundProps || hasUprightProps;

    const pPropsAlbTex = (hasGroundProps || hasUprightProps)
      ? this.getImageTex("port_props_alb", p.portPropsAlb, true, urls?.port_props_alb)
      : null;
    const pPropsNrmTex = (hasGroundProps || hasUprightProps)
      ? this.getImageTex("port_props_nrm", p.portPropsNrm, true, urls?.port_props_nrm)
      : null;
    const bAlbTex = hasBlds ? this.getImageTex("bld_alb", p.bldAlb, true, urls?.bld_alb) : null;
    const bNrmTex = hasBlds ? this.getImageTex("bld_nrm", p.bldNrm, true, urls?.bld_nrm) : null;
    const bMatTex = hasBlds ? this.getImageTex("bld_mat", p.bldMat, true, urls?.bld_mat) : null;
    const aAlbTex = hasArrows ? this.getImageTex("door_arrow_alb", p.doorArrowAlb, true, urls?.door_arrow_alb) : null;
    const aNrmTex = hasArrows ? this.getImageTex("door_arrow_nrm", p.doorArrowNrm, true, urls?.door_arrow_nrm) : null;
    const shAlbTex = hasPortShips ? this.getImageTex("port_ships_alb", p.portShipsAlb, true, urls?.port_ships_alb) : null;
    const shNrmTex = hasPortShips ? this.getImageTex("port_ships_nrm", p.portShipsNrm, true, urls?.port_ships_nrm) : null;

    const chAlbEnt = this.imgTexCache.get(keyPfx + "chAlb");
    const chW = p.charsAlb ? ("naturalWidth" in p.charsAlb ? p.charsAlb.naturalWidth || p.charsAlb.width : p.charsAlb.width) : 0;
    const chH = p.charsAlb ? ("naturalHeight" in p.charsAlb ? p.charsAlb.naturalHeight || p.charsAlb.height : p.charsAlb.height) : 0;
    const padU = 0.5 / Math.max(1, chW || chAlbEnt?.w || p.charsCols * 128);
    const padV = 0.5 / Math.max(1, chH || chAlbEnt?.h || p.charsRows * 128);

    const tgtNight = p.mode === "night" ? 1 : 0;
    const tgtDawn = p.mode === "dawn" ? 1 : 0;
    const tgtDusk = p.mode === "dusk" ? 1 : 0;
    const tgtOvercast = p.mode === "overcast" ? 1 : 0;
    const nowMs = p.timeSec * 1000;
    let nightMix = tgtNight;
    let dawnMix = tgtDawn;
    let duskMix = tgtDusk;
    let overcastMix = tgtOvercast;
    if (!isSea) {
      const dtPort = portEnvMixState.lastMs > 0 ? Math.max(0, (nowMs - portEnvMixState.lastMs) * 0.001) : 1;
      portEnvMixState.lastMs = nowMs;
      if (!portEnvMixState.active || dtPort > 0.5) {
        portEnvMixState.active = true;
        portEnvMixState.night = tgtNight;
        portEnvMixState.dawn = tgtDawn;
        portEnvMixState.dusk = tgtDusk;
        portEnvMixState.overcast = tgtOvercast;
      } else {
        const a = Math.min(1, dtPort * 1.4);
        portEnvMixState.night += (tgtNight - portEnvMixState.night) * a;
        portEnvMixState.dawn += (tgtDawn - portEnvMixState.dawn) * a;
        portEnvMixState.dusk += (tgtDusk - portEnvMixState.dusk) * a;
        portEnvMixState.overcast += (tgtOvercast - portEnvMixState.overcast) * a;
      }
      nightMix = portEnvMixState.night;
      dawnMix = portEnvMixState.dawn;
      duskMix = portEnvMixState.dusk;
      overcastMix = portEnvMixState.overcast;
    } else {
      portEnvMixState.active = false;
    }
    const tgtBeacon = isSea ? Math.min(1, nightMix + duskMix * 0.52) : 0;
    const dtSec = beaconMixState.lastMs > 0 ? Math.max(0, (nowMs - beaconMixState.lastMs) * 0.001) : 1;
    beaconMixState.lastMs = nowMs;
    if (!isSea || dtSec > 0.5) {
      beaconMixState.val = tgtBeacon;
    } else {
      beaconMixState.val += (tgtBeacon - beaconMixState.val) * Math.min(1, dtSec * 1.4);
    }
    const beaconFade = beaconMixState.val;
    const heroUvX = p.heroScreenX / p.vw;
    const heroUvY = 1.0 - p.heroScreenY / p.vh;
    const directVal = directToScreen ? 1.0 : 0.0;
    const fadeVal = directToScreen ? p.fade : 1.0;
    const vigVal = directToScreen ? q.vignetteStrength : 0.0;

    // ---- 0. 港内阴影与 Contact AO Pass（完全还原原版太阳斜射投影方向与软边） ----
    const usePortShadow = Boolean(
      !isSea &&
      q.shadowLevel > 0 &&
      (bldList.length > 0 || hasUprightProps || hasPortShips || sortedSpr.length > 0),
    );
    if (usePortShadow) {
      const SHADOW_PAD = 48;
      const sw = Math.max(64, Math.min(rw, Math.round(p.vw)));
      const sh = Math.max(64, Math.min(rh, Math.round(p.vh)));
      const hw = Math.max(64, Math.round((sw * (p.vw + SHADOW_PAD * 2)) / Math.max(1, p.vw)));
      const hh = Math.max(64, Math.round((sh * (p.vh + SHADOW_PAD * 2)) / Math.max(1, p.vh)));
      this.ensureShadowTargets(sw, sh, hw, hh);
      gl.bindFramebuffer(gl.FRAMEBUFFER, this.fboHeight);
      gl.viewport(0, 0, this.shHW, this.shHH);
      gl.enable(gl.BLEND);
      gl.blendEquation(gl.MAX);
      gl.blendFunc(gl.ONE, gl.ONE);
      gl.clearColor(0.04, 0, 0, 1);
      gl.clear(gl.COLOR_BUFFER_BIT);
      gl.bindVertexArray(this.spriteVao);
      gl.useProgram(this.progHeight);
      const uHAlbL = this.uLoc(this.progHeight, "uAlbTex");
      const uHNrmL = this.uLoc(this.progHeight, "uNrmTex");
      const uHViewL = this.uLoc(this.progHeight, "uViewSize");
      const uHModeL = this.uLoc(this.progHeight, "uEntityMode");
      const uHShdModeL = this.uLoc(this.progHeight, "uShadowMode");
      const uHRectL = this.uLoc(this.progHeight, "uRect");
      const uHUvL = this.uLoc(this.progHeight, "uUvRect");
      gl.uniform2f(uHViewL, p.vw + SHADOW_PAD * 2, p.vh + SHADOW_PAD * 2);
      gl.uniform1f(uHShdModeL, 0.0);
      const bindH = (alb: WebGLTexture, nrm: WebGLTexture, mode: number) => {
        gl.activeTexture(gl.TEXTURE0); gl.bindTexture(gl.TEXTURE_2D, alb);
        gl.activeTexture(gl.TEXTURE1); gl.bindTexture(gl.TEXTURE_2D, nrm);
        gl.uniform1i(uHAlbL, 0);
        gl.uniform1i(uHNrmL, 1);
        gl.uniform1f(uHModeL, mode);
      };
      if (bldList.length > 0 && bAlbTex && bNrmTex) {
        bindH(bAlbTex, bNrmTex, 0.0);
        for (const b of bldList) {
          gl.uniform4f(uHRectL, b.xPx + SHADOW_PAD, b.yPx + SHADOW_PAD, b.w, b.h);
          gl.uniform4f(uHUvL, b.uvRect[0], b.uvRect[1], b.uvRect[2], b.uvRect[3]);
          gl.drawArrays(gl.TRIANGLE_STRIP, 0, 4);
        }
      }
      if (hasUprightProps && pPropsAlbTex && pPropsNrmTex) {
        bindH(pPropsAlbTex, pPropsNrmTex, 3.0);
        for (const pr of p.uprightProps!) {
          gl.uniform4f(uHRectL, pr.xPx + SHADOW_PAD, pr.yPx + SHADOW_PAD, pr.w, pr.h);
          gl.uniform4f(uHUvL, pr.uvRect[0], pr.uvRect[1], pr.uvRect[2], pr.uvRect[3]);
          gl.drawArrays(gl.TRIANGLE_STRIP, 0, 4);
        }
      }
      if (hasPortShips && shAlbTex && shNrmTex) {
        bindH(shAlbTex, shNrmTex, 4.0);
        for (const sh of p.portShips!) {
          gl.uniform4f(uHRectL, sh.xPx + SHADOW_PAD, sh.yPx + SHADOW_PAD, sh.w, sh.h);
          gl.uniform4f(uHUvL, sh.uvRect[0], sh.uvRect[1], sh.uvRect[2], sh.uvRect[3]);
          gl.drawArrays(gl.TRIANGLE_STRIP, 0, 4);
        }
      }
      if (sortedSpr.length > 0) {
        bindH(chAlbTex, chNrmTex, 5.0);
        for (const sp of sortedSpr) {
          const col = sp.spriteIdx % p.charsCols;
          const row = Math.floor(sp.spriteIdx / p.charsCols);
          gl.uniform4f(uHRectL, sp.xPx + SHADOW_PAD, sp.yPx + SHADOW_PAD, sp.w, sp.h);
          gl.uniform4f(uHUvL, col / p.charsCols + padU, row / p.charsRows + padV, (col + 1) / p.charsCols - padU, (row + 1) / p.charsRows - padV);
          gl.drawArrays(gl.TRIANGLE_STRIP, 0, 4);
        }
      }

      gl.blendEquation(gl.FUNC_ADD);
      gl.disable(gl.BLEND);
      gl.bindFramebuffer(gl.FRAMEBUFFER, this.fboShadow);
      gl.viewport(0, 0, this.shW, this.shH);
      gl.bindVertexArray(this.vao);
      gl.useProgram(this.progShadowMask);
      gl.activeTexture(gl.TEXTURE0); gl.bindTexture(gl.TEXTURE_2D, this.texHeight);
      gl.uniform1i(this.uLoc(this.progShadowMask, "uHeightTex"), 0);
      gl.uniform2f(this.uLoc(this.progShadowMask, "uViewSize"), p.vw, p.vh);
      gl.uniform1f(this.uLoc(this.progShadowMask, "uHeightPad"), SHADOW_PAD);
      gl.uniform1f(this.uLoc(this.progShadowMask, "uNightMix"), nightMix);
      gl.uniform1f(this.uLoc(this.progShadowMask, "uDawnMix"), dawnMix);
      gl.uniform1f(this.uLoc(this.progShadowMask, "uDuskMix"), duskMix);
      gl.uniform1f(this.uLoc(this.progShadowMask, "uOvercastMix"), overcastMix);
      gl.uniform1f(this.uLoc(this.progShadowMask, "uShadowLevel"), q.shadowLevel);
      gl.drawArrays(gl.TRIANGLES, 0, 3);
      gl.bindFramebuffer(gl.FRAMEBUFFER, this.fboHeight);
      invalidateFbo(gl, [gl.COLOR_ATTACHMENT0]);
    }

    const bindEnvUniforms = (prog: WebGLProgram) => {
      gl.uniform1f(this.uLoc(prog, "uIsoMode"), ISO_ENABLED ? 1.0 : 0.0);
      gl.uniform1f(this.uLoc(prog, "uIsoYScale"), ISO_Y_SCALE);
      gl.uniform1f(this.uLoc(prog, "uNightMix"), nightMix);
      gl.uniform1f(this.uLoc(prog, "uDawnMix"), dawnMix);
      gl.uniform1f(this.uLoc(prog, "uDuskMix"), duskMix);
      gl.uniform1f(this.uLoc(prog, "uOvercastMix"), overcastMix);
      gl.uniform2f(this.uLoc(prog, "uHeroUv"), heroUvX, heroUvY);
      gl.uniform1f(this.uLoc(prog, "uDirectFinal"), directVal);
      gl.uniform1f(this.uLoc(prog, "uFade"), fadeVal);
      gl.uniform1f(this.uLoc(prog, "uVignetteStrength"), vigVal);
    };

    if (directToScreen) {
      gl.bindFramebuffer(gl.FRAMEBUFFER, null);
    } else {
      gl.bindFramebuffer(gl.FRAMEBUFFER, this.fboLit);
      invalidateFbo(gl, [gl.COLOR_ATTACHMENT0]);
    }
    gl.viewport(0, 0, rw, rh);
    gl.disable(gl.BLEND);
    gl.bindVertexArray(this.vao);

    // ---- 1. 地形 / 海面前向绘制 ----
    let seaMatTex: WebGLTexture | null = null;
    if (isSea) {
      this.syncMapTexture(p.mapBytes, p.mapW, p.mapH);
      const albTex = this.getImageTex("sea_alb", p.albSheet, true, urls?.alb);
      const nrmTex = this.getImageTex("sea_nrm", p.nrmSheet, true, urls?.nrm);
      const matTex = this.getImageTex("sea_mat", p.matSheet, true, urls?.mat);
      seaMatTex = matTex;
      const wo = p.worldOriginPx ?? [p.camPxX, p.camPxY];
      const md = p.heroMoveDir ?? [0, 0];
      const od = p.oceanDrift ?? [0, 0];
      const ov = p.oceanVel ?? [0, 0];
      const albEnt = this.imgTexCache.get("sea_alb");
      const tileTexW = (albEnt?.w || p.sheetCols * 64) / Math.max(1, p.sheetCols);
      const tileTexH = (albEnt?.h || p.sheetRows * 64) / Math.max(1, p.sheetRows);
      const pxPerTileX = (p.tilePx * rw) / Math.max(1, p.vw);
      const pxPerTileY = (p.tilePx * rh) / Math.max(1, p.vh);
      const rawMip = Math.log2(Math.max(tileTexW / Math.max(1, pxPerTileX), tileTexH / Math.max(1, pxPerTileY)));
      const seaMip = Math.max(0, Math.min(2, Number.isFinite(rawMip) ? rawMip : 0));
      const mipScale = Math.pow(2, Math.ceil(seaMip));
      const seaPadHalfX = Math.min(0.25, (0.75 * mipScale) / Math.max(1, tileTexW));
      const seaPadHalfY = Math.min(0.25, (0.75 * mipScale) / Math.max(1, tileTexH));

      gl.useProgram(this.progSea);
      gl.activeTexture(gl.TEXTURE0); gl.bindTexture(gl.TEXTURE_2D, this.texMap);
      gl.activeTexture(gl.TEXTURE1); gl.bindTexture(gl.TEXTURE_2D, albTex);
      gl.activeTexture(gl.TEXTURE2); gl.bindTexture(gl.TEXTURE_2D, nrmTex);
      gl.activeTexture(gl.TEXTURE3); gl.bindTexture(gl.TEXTURE_2D, matTex);
      gl.activeTexture(gl.TEXTURE4); gl.bindTexture(gl.TEXTURE_2D, this.texNoise);
      gl.uniform1i(this.uLoc(this.progSea, "uMapTex"), 0);
      gl.uniform1i(this.uLoc(this.progSea, "uAlbTex"), 1);
      gl.uniform1i(this.uLoc(this.progSea, "uNrmTex"), 2);
      gl.uniform1i(this.uLoc(this.progSea, "uMatTex"), 3);
      gl.uniform1i(this.uLoc(this.progSea, "uNoiseTex"), 4);
      gl.uniform2f(this.uLoc(this.progSea, "uViewSize"), p.vw, p.vh);
      gl.uniform2f(this.uLoc(this.progSea, "uCamPx"), p.camPxX, p.camPxY);
      gl.uniform2f(this.uLoc(this.progSea, "uWorldOriginPx"), wo[0], wo[1]);
      gl.uniform2f(this.uLoc(this.progSea, "uMapSize"), p.mapW, p.mapH);
      gl.uniform2f(this.uLoc(this.progSea, "uAtlasGrid"), p.sheetCols, p.sheetRows);
      gl.uniform1f(this.uLoc(this.progSea, "uTilePx"), p.tilePx);
      gl.uniform1f(this.uLoc(this.progSea, "uSeaMip"), seaMip);
      gl.uniform2f(this.uLoc(this.progSea, "uSeaPadHalf"), seaPadHalfX, seaPadHalfY);
      gl.uniform1f(this.uLoc(this.progSea, "uTimeSec"), p.timeSec);
      gl.uniform1f(this.uLoc(this.progSea, "uStormMix"), p.stormMix ?? 0);
      gl.uniform2f(this.uLoc(this.progSea, "uHeroMoveDir"), md[0], md[1]);
      gl.uniform2f(this.uLoc(this.progSea, "uOceanDrift"), od[0], od[1]);
      gl.uniform2f(this.uLoc(this.progSea, "uOceanVel"), ov[0], ov[1]);
      gl.uniform1f(this.uLoc(this.progSea, "uAtmosphereLevel"), q.atmosphereLevel);
      gl.uniform1f(this.uLoc(this.progSea, "uSimpleWater"), q.simpleWater ? 1.0 : 0.0);
      gl.uniform1f(this.uLoc(this.progSea, "uShadowLevel"), q.shadowLevel);
      bindEnvUniforms(this.progSea);
      gl.drawArrays(gl.TRIANGLES, 0, 3);
    } else if (p.groundBytes) {
      this.syncGroundMapTexture(p.groundBytes, p.mapW, p.mapH);
      const gAlbTex = this.getImageTex("ground_alb", p.groundAtlas, true, urls?.ground_alb);
      const gNrmTex = this.getImageTex("ground_nrm", p.groundNrm, true, urls?.ground_nrm);

      gl.useProgram(this.progPortGround);
      gl.activeTexture(gl.TEXTURE0); gl.bindTexture(gl.TEXTURE_2D, this.texGroundMap);
      gl.activeTexture(gl.TEXTURE1); gl.bindTexture(gl.TEXTURE_2D, gAlbTex);
      gl.activeTexture(gl.TEXTURE2); gl.bindTexture(gl.TEXTURE_2D, gNrmTex);
      gl.activeTexture(gl.TEXTURE3); gl.bindTexture(gl.TEXTURE_2D, this.texNoise);
      gl.activeTexture(gl.TEXTURE4); gl.bindTexture(gl.TEXTURE_2D, usePortShadow ? this.texShadow : dummyTex);
      gl.uniform1i(this.uLoc(this.progPortGround, "uGroundMapTex"), 0);
      gl.uniform1i(this.uLoc(this.progPortGround, "uGroundAtlas"), 1);
      gl.uniform1i(this.uLoc(this.progPortGround, "uGroundNrmTex"), 2);
      gl.uniform1i(this.uLoc(this.progPortGround, "uNoiseTex"), 3);
      gl.uniform1i(this.uLoc(this.progPortGround, "uShadowTex"), 4);
      gl.uniform1f(this.uLoc(this.progPortGround, "uUseShadowTex"), usePortShadow ? 1.0 : 0.0);
      gl.uniform2f(this.uLoc(this.progPortGround, "uViewSize"), p.vw, p.vh);
      gl.uniform2f(this.uLoc(this.progPortGround, "uCamPx"), p.camPxX, p.camPxY);
      gl.uniform2f(this.uLoc(this.progPortGround, "uMapSize"), p.mapW, p.mapH);
      gl.uniform1f(this.uLoc(this.progPortGround, "uTilePx"), p.tilePx);
      gl.uniform1f(this.uLoc(this.progPortGround, "uPortStyle"), p.portStyle ?? 0);
       gl.uniform1f(this.uLoc(this.progPortGround, "uSnowFactor"), p.snowFactor ?? 0);
      gl.uniform1f(this.uLoc(this.progPortGround, "uTimeSec"), p.timeSec);
      gl.uniform1f(this.uLoc(this.progPortGround, "uAtmosphereLevel"), q.atmosphereLevel);
      gl.uniform1f(this.uLoc(this.progPortGround, "uSimpleWater"), q.simpleWater ? 1.0 : 0.0);
      bindEnvUniforms(this.progPortGround);
      gl.drawArrays(gl.TRIANGLES, 0, 3);
    }

    // ---- 2. 实体与脚底软影单通道前向绘制 ----
    const hasBeacons = Boolean(isSea && p.portBeacons && p.portBeacons.length > 0 && beaconFade > 0.01);
    if (hasEntities || hasBeacons) {
      gl.bindVertexArray(this.spriteVao);
      gl.enable(gl.BLEND);
      gl.blendFuncSeparate(gl.SRC_ALPHA, gl.ONE_MINUS_SRC_ALPHA, gl.ONE, gl.ONE_MINUS_SRC_ALPHA);
      gl.useProgram(this.progEntity);
      bindEnvUniforms(this.progEntity);

      const uAlbL = this.uLoc(this.progEntity, "uAlbTex");
      const uNrmL = this.uLoc(this.progEntity, "uNrmTex");
      const uMatL = this.uLoc(this.progEntity, "uMatTex");
      const uViewL = this.uLoc(this.progEntity, "uViewSize");
      const uModeL = this.uLoc(this.progEntity, "uEntityMode");
      const uShdModeL = this.uLoc(this.progEntity, "uShadowMode");
      const uCutL = this.uLoc(this.progEntity, "uAlphaCut");
      const uShdAlphaL = this.uLoc(this.progEntity, "uShadowAlpha");
      const uShearL = this.uLoc(this.progEntity, "uShadowShear");
      const uRectL = this.uLoc(this.progEntity, "uRect");
      const uUvL = this.uLoc(this.progEntity, "uUvRect");
      gl.activeTexture(gl.TEXTURE3); gl.bindTexture(gl.TEXTURE_2D, usePortShadow ? this.texShadow : dummyTex);
      gl.activeTexture(gl.TEXTURE4); gl.bindTexture(gl.TEXTURE_2D, this.texMap);
      gl.uniform1i(this.uLoc(this.progEntity, "uShadowTex"), 3);
      gl.uniform1i(this.uLoc(this.progEntity, "uSeaMapTex"), 4);
      gl.uniform1f(this.uLoc(this.progEntity, "uUseShadowTex"), usePortShadow ? 1.0 : 0.0);
      gl.uniform2f(uViewL, p.vw, p.vh);
      gl.uniform2f(this.uLoc(this.progEntity, "uCamPx"), p.camPxX, p.camPxY);
      gl.uniform2f(this.uLoc(this.progEntity, "uMapSize"), p.mapW, p.mapH);
      gl.uniform1f(this.uLoc(this.progEntity, "uTilePx"), p.tilePx);
      gl.uniform2f(this.uLoc(this.progEntity, "uAtlasGrid"), p.sheetCols, p.sheetRows);
      gl.uniform1f(this.uLoc(this.progEntity, "uTimeSec"), p.timeSec);

      const bindSet = (alb: WebGLTexture, nrm: WebGLTexture, mat: WebGLTexture, mode: number) => {
        gl.activeTexture(gl.TEXTURE0); gl.bindTexture(gl.TEXTURE_2D, alb);
        gl.activeTexture(gl.TEXTURE1); gl.bindTexture(gl.TEXTURE_2D, nrm);
        gl.activeTexture(gl.TEXTURE2); gl.bindTexture(gl.TEXTURE_2D, mat);
        gl.uniform1i(uAlbL, 0);
        gl.uniform1i(uNrmL, 1);
        gl.uniform1i(uMatL, 2);
        gl.uniform1f(uModeL, mode);
      };

      // 2a) 贴地草丛/蕨类/野花
      if (hasGroundProps && pPropsAlbTex && pPropsNrmTex) {
        bindSet(pPropsAlbTex, pPropsNrmTex, dummyTex, 2.0);
        gl.uniform1f(uShdModeL, 0.0);
        gl.uniform1f(uCutL, 0.04);
        for (const g of p.groundProps!) {
          gl.uniform4f(uRectL, g.xPx, g.yPx, g.w, g.h);
          gl.uniform4f(uUvL, g.uvRect[0], g.uvRect[1], g.uvRect[2], g.uvRect[3]);
          gl.drawArrays(gl.TRIANGLE_STRIP, 0, 4);
        }
      }

      // 2b) 港内角色脚底软影 / 海上战船动态水面倒影与 NPC 尾流
      if (sortedSpr.length > 0) {
        if (isSea) {
          let drewWake = false;
          for (const sp of sortedSpr) {
            if (!sp.wakeDir) continue;
            if (!drewWake) {
              drewWake = true;
              bindSet(dummyTex, dummyTex, dummyTex, 5.0);
              gl.uniform1f(uShdModeL, 3.0);
              gl.uniform1f(uCutL, 0.0);
            }
            gl.uniform2f(uShearL, sp.wakeDir[0], sp.wakeDir[1]);
            gl.uniform4f(uRectL, sp.xPx, sp.yPx, sp.w, sp.h);
            gl.uniform4f(uUvL, sp.wakeDir[0], sp.wakeDir[1], 0, 0);
            gl.drawArrays(gl.TRIANGLE_STRIP, 0, 4);
          }
          bindSet(chAlbTex, chNrmTex, seaMatTex ?? dummyTex, 5.0);
          gl.uniform1f(uShdModeL, 2.0);
          gl.uniform1f(uCutL, 0.08);
          for (const sp of sortedSpr) {
            const col = sp.spriteIdx % p.charsCols;
            const row = Math.floor(sp.spriteIdx / p.charsCols);
            gl.uniform4f(uRectL, sp.xPx, sp.yPx, sp.w, sp.h);
            gl.uniform4f(uUvL, col / p.charsCols + padU, row / p.charsRows + padV, (col + 1) / p.charsCols - padU, (row + 1) / p.charsRows - padV);
            gl.drawArrays(gl.TRIANGLE_STRIP, 0, 4);
          }
        } else {
          const footShearX = p.mode === "dusk" ? 0.42 : p.mode === "dawn" ? -0.34 : -0.18;
          bindSet(chAlbTex, chNrmTex, dummyTex, 5.0);
          gl.uniform1f(uShdModeL, 1.0);
          gl.uniform1f(uCutL, 0.12);
          gl.uniform1f(uShdAlphaL, 0.28);
          gl.uniform2f(uShearL, footShearX, 0.24);
          for (const sp of sortedSpr) {
            const col = sp.spriteIdx % p.charsCols;
            const row = Math.floor(sp.spriteIdx / p.charsCols);
            gl.uniform4f(uRectL, sp.xPx, sp.yPx, sp.w, sp.h);
            gl.uniform4f(uUvL, col / p.charsCols + padU, row / p.charsRows + padV, (col + 1) / p.charsCols - padU, (row + 1) / p.charsRows - padV);
            gl.drawArrays(gl.TRIANGLE_STRIP, 0, 4);
          }
        }
      }

      // 2c) 单遍按 sortY 交错绘制全部直立实体
      type DrawItem = ({ kind: 0 | 1 | 3 | 4; b: StageBuilding } | { kind: 5; s: StageSprite }) & Pick<StageBuilding, "sortY" | "xPx" | "yPx" | "w" | "h" | "isoX0" | "isoY0" | "isoX1" | "isoY1">;
      const queue: DrawItem[] = [];
      for (const b of bldList) queue.push({ ...b, kind: 0, b });
      if (hasArrows) for (const a of p.doorArrows!) queue.push({ ...a, kind: 1, b: a });
      if (hasUprightProps) for (const pr of p.uprightProps!) queue.push({ ...pr, kind: 3, b: pr });
      if (hasPortShips) for (const sh of p.portShips!) queue.push({ ...sh, kind: 4, b: sh });
      for (const s of sortedSpr) queue.push({ ...s, kind: 5, s });
      if (ISO_ENABLED) queue.splice(0, queue.length, ...sortIsoQueue(queue));
      else queue.sort((a, b) => a.sortY - b.sortY);

      gl.uniform1f(uShdModeL, 0.0);
      gl.uniform1f(uCutL, 0.04);
      let activeKind = -1;
      for (const it of queue) {
        if (it.kind !== activeKind) {
          activeKind = it.kind;
          if (it.kind === 0) bindSet(bAlbTex!, bNrmTex!, bMatTex!, 0.0);
          else if (it.kind === 1) bindSet(aAlbTex!, aNrmTex!, dummyTex, 1.0);
          else if (it.kind === 3) bindSet(pPropsAlbTex!, pPropsNrmTex!, dummyTex, 3.0);
          else if (it.kind === 4) bindSet(shAlbTex!, shNrmTex!, dummyTex, 4.0);
          else bindSet(chAlbTex, chNrmTex, dummyTex, 5.0);
        }
        if (it.kind === 5) {
          const sp = it.s;
          const col = sp.spriteIdx % p.charsCols;
          const row = Math.floor(sp.spriteIdx / p.charsCols);
          gl.uniform4f(uRectL, sp.xPx, sp.yPx, sp.w, sp.h);
          gl.uniform4f(uUvL, col / p.charsCols + padU, row / p.charsRows + padV, (col + 1) / p.charsCols - padU, (row + 1) / p.charsRows - padV);
        } else {
          const b = it.b;
          gl.uniform4f(uRectL, b.xPx, b.yPx, b.w, b.h);
          gl.uniform4f(uUvL, b.uvRect[0], b.uvRect[1], b.uvRect[2], b.uvRect[3]);
        }
        gl.drawArrays(gl.TRIANGLE_STRIP, 0, 4);
      }
      if (hasBeacons) {
        gl.blendFunc(gl.SRC_ALPHA, gl.ONE);
        bindSet(dummyTex, dummyTex, dummyTex, 5.0);
        gl.uniform1f(uShdModeL, 4.0);
        gl.uniform1f(uCutL, 0.0);
        gl.uniform1f(uShdAlphaL, beaconFade);
        const rad = p.tilePx * 0.72;
        for (const [bx, by] of p.portBeacons!) {
          gl.uniform4f(uRectL, bx, by, rad, rad);
          gl.uniform4f(uUvL, bx * 0.01, by * 0.01, 0, 0);
          gl.drawArrays(gl.TRIANGLE_STRIP, 0, 4);
        }
        gl.blendFuncSeparate(gl.SRC_ALPHA, gl.ONE_MINUS_SRC_ALPHA, gl.ONE, gl.ONE_MINUS_SRC_ALPHA);
      }
    }

    if (usePortShadow && this.fboShadow) {
      gl.bindFramebuffer(gl.FRAMEBUFFER, this.fboShadow);
      invalidateFbo(gl, [gl.COLOR_ATTACHMENT0]);
      gl.bindFramebuffer(gl.FRAMEBUFFER, directToScreen ? null : this.fboLit);
    }

    if (directToScreen) {
      if (gl.isContextLost()) {
        this.handleContextLost();
        return null;
      }
      return this.canvas;
    }

    // ---- 3. 桌面端 HDR Bloom ----
    gl.bindVertexArray(this.vao);
    gl.disable(gl.BLEND);
    if (q.bloomPasses > 0 && q.bloomStrength > 0.001) {
      const bw = Math.max(64, Math.floor(rw / 4));
      const bh = Math.max(64, Math.floor(rh / 4));
      gl.viewport(0, 0, bw, bh);

      gl.bindFramebuffer(gl.FRAMEBUFFER, this.fboBloomA);
      invalidateFbo(gl, [gl.COLOR_ATTACHMENT0]);
      gl.useProgram(this.progBloomExt);
      gl.activeTexture(gl.TEXTURE0); gl.bindTexture(gl.TEXTURE_2D, this.texLit);
      gl.uniform1i(this.uLoc(this.progBloomExt, "uLitTex"), 0);
      gl.drawArrays(gl.TRIANGLES, 0, 3);

      gl.useProgram(this.progBloomBlur);
      const uTexLoc = this.uLoc(this.progBloomBlur, "uTex");
      const uDirLoc = this.uLoc(this.progBloomBlur, "uDir");
      const blurStep = q.bloomPasses === 1 && q.bloomStrength > 0.3 ? 1.8 : 1.4;
      for (let pass = 0; pass < q.bloomPasses; pass++) {
        gl.bindFramebuffer(gl.FRAMEBUFFER, this.fboBloomB);
        invalidateFbo(gl, [gl.COLOR_ATTACHMENT0]);
        gl.activeTexture(gl.TEXTURE0); gl.bindTexture(gl.TEXTURE_2D, this.texBloomA);
        gl.uniform1i(uTexLoc, 0);
        gl.uniform2f(uDirLoc, (blurStep + pass * 1.1) / bw, 0);
        gl.drawArrays(gl.TRIANGLES, 0, 3);

        gl.bindFramebuffer(gl.FRAMEBUFFER, this.fboBloomA);
        invalidateFbo(gl, [gl.COLOR_ATTACHMENT0]);
        gl.activeTexture(gl.TEXTURE0); gl.bindTexture(gl.TEXTURE_2D, this.texBloomB);
        gl.uniform1i(uTexLoc, 0);
        gl.uniform2f(uDirLoc, 0, (blurStep + pass * 1.1) / bh);
        gl.drawArrays(gl.TRIANGLES, 0, 3);
      }
    }

    // ---- 4. 桌面端移轴景深 + Bloom + ACES 合成输出 ----
    gl.bindFramebuffer(gl.FRAMEBUFFER, null);
    gl.viewport(0, 0, rw, rh);
    gl.useProgram(this.progFinal);
    gl.activeTexture(gl.TEXTURE0); gl.bindTexture(gl.TEXTURE_2D, this.texLit);
    gl.activeTexture(gl.TEXTURE1); gl.bindTexture(gl.TEXTURE_2D, this.texBloomA);
    gl.uniform1i(this.uLoc(this.progFinal, "uLitTex"), 0);
    gl.uniform1i(this.uLoc(this.progFinal, "uBloomTex"), 1);
    gl.uniform2f(this.uLoc(this.progFinal, "uViewSize"), p.vw, p.vh);
    gl.uniform1f(this.uLoc(this.progFinal, "uFade"), p.fade);
    gl.uniform1f(this.uLoc(this.progFinal, "uDofStrength"), (isSea ? 0.08 : 0.45) * q.dofScale);
    gl.uniform1f(this.uLoc(this.progFinal, "uBloomStrength"), q.bloomStrength);
    gl.uniform1f(this.uLoc(this.progFinal, "uVignetteStrength"), q.vignetteStrength);
    gl.drawArrays(gl.TRIANGLES, 0, 3);
    for (const fbo of [this.fboLit, this.fboBloomA, this.fboBloomB]) {
      if (fbo) {
        gl.bindFramebuffer(gl.FRAMEBUFFER, fbo);
        invalidateFbo(gl, [gl.COLOR_ATTACHMENT0]);
      }
    }
    gl.bindFramebuffer(gl.FRAMEBUFFER, null);
    if (gl.isContextLost()) {
      this.handleContextLost();
      return null;
    }
    return this.canvas;
  },
} satisfies ThisType<StagePortRenderer>;

export type RenderMethods = typeof renderMethods;
