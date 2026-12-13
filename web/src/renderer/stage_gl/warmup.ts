// renderer/stage_gl/warmup.ts — StagePortRenderer: 着色器编译进度与管线预热
// 这组方法由 stage_gl.ts 的 mixinMethods 挂到 StagePortRenderer.prototype 上； 方法里的 this 即 StagePortRenderer（ThisType）。
import type { StagePortRenderer } from "../stage_gl.ts";
import { isMobileHandheld } from "../../platform/prefs.ts";
import { finalizeProgram, startProgram } from "./util.ts";

export const warmupMethods = {

  /** 增量启动 1 套着色器编译与链接（用于主标题后台错峰预热，避免单帧主线程卡顿） */
  startNextProgram(): boolean {
    if (!this.isReady() || this.programQueue.length === 0) return false;
    const spec = this.programQueue.shift()!;
    const item = startProgram(this.gl, spec.vs, spec.fs);
    this[spec.field] = item.prog;
    this.pendingPrograms.push(item);
    this.gl.flush();
    return true;
  },

  /** 确保全部 8 套着色器均已提交到 GPU 队列 */
  ensureAllProgramsStarted(): void {
    while (this.programQueue.length > 0) {
      if (!this.startNextProgram()) break;
    }
  },

  finalizePendingPrograms(): void {
    this.ensureAllProgramsStarted();
    if (this.pendingPrograms.length === 0) return;
    for (const item of this.pendingPrograms) {
      finalizeProgram(this.gl, item);
    }
    this.pendingPrograms = [];
  },

  /**
   * 标题界面后台无阻塞单步编译：
   * 1. 每次最多启动 1 套着色器；
   * 2. 若支持 KHR_parallel_shader_compile，每次最多回收 1 套已编译完成的着色器；
   * 3. 若浏览器不支持并行编译扩展，不在主标题同步阻塞查询 LINK_STATUS，留到进游戏黑屏阶段统一收尾。
   */
  stepBackgroundCompile(): boolean {
    if (!this.isReady()) return true;
    if (this.programQueue.length > 0) {
      this.startNextProgram();
      return false;
    }
    if (this.pendingPrograms.length === 0) return true;
    if (!this.parallelCompileExt) return true;
    for (let i = 0; i < this.pendingPrograms.length; i++) {
      const item = this.pendingPrograms[i];
      if (this.gl.getProgramParameter(item.prog, this.parallelCompileExt.COMPLETION_STATUS_KHR)) {
        this.pendingPrograms.splice(i, 1);
        finalizeProgram(this.gl, item);
        break;
      }
    }
    return this.pendingPrograms.length === 0;
  },

  areProgramsCompiled(): boolean {
    if (this.programQueue.length > 0) return false;
    if (this.pendingPrograms.length === 0) return true;
    if (this.parallelCompileExt) {
      for (const item of this.pendingPrograms) {
        if (!this.gl.getProgramParameter(item.prog, this.parallelCompileExt.COMPLETION_STATUS_KHR)) {
          return false;
        }
      }
    }
    this.finalizePendingPrograms();
    return true;
  },

  /** 非阻塞读取当前 8 套着色器的并行编译完成进度 */
  getCompileProgress(): { done: number; total: number } {
    const total = this.totalPrograms || 8;
    const started = total - this.programQueue.length;
    const finalized = Math.max(0, started - this.pendingPrograms.length);
    if (this.pendingPrograms.length === 0) return { done: finalized, total };
    if (this.parallelCompileExt) {
      let readyPending = 0;
      for (const item of this.pendingPrograms) {
        if (this.gl.getProgramParameter(item.prog, this.parallelCompileExt.COMPLETION_STATUS_KHR)) {
          readyPending++;
        }
      }
      return { done: finalized + readyPending, total };
    }
    return { done: finalized, total };
  },

  flush(): void {
    if (this.isReady()) this.gl.flush();
  },

  isPipelineWarmed(): boolean {
    return this.pipelineWarmed;
  },

  /**
   * 离屏 16×16 像素最小化预热全部着色器与管线状态（PSO），
   * 避免首次进港/出海 drawArrays 时被显卡驱动同步编译硬件管线拖慢主线程。
   */
  warmUpPipeline(vw = 1280, vh = 720): boolean {
    if (!this.isReady()) return false;
    if (this.pipelineWarmed) return true;
    const gl = this.gl;
    try {
      this.finalizePendingPrograms();
      const needPostFx = !isMobileHandheld();
      this.ensureTargets(vw, vh, needPostFx);

      const dummyTex = this.getDummyTex();
      const oneByte = new Uint8Array([0]);
      gl.bindTexture(gl.TEXTURE_2D, this.texMap);
      gl.pixelStorei(gl.UNPACK_ALIGNMENT, 1);
      gl.texImage2D(gl.TEXTURE_2D, 0, gl.R8UI, 1, 1, 0, gl.RED_INTEGER, gl.UNSIGNED_BYTE, oneByte);
      gl.bindTexture(gl.TEXTURE_2D, this.texGroundMap);
      gl.texImage2D(gl.TEXTURE_2D, 0, gl.R8UI, 1, 1, 0, gl.RED_INTEGER, gl.UNSIGNED_BYTE, oneByte);
      this.mapHash = 0;
      this.groundHash = 0;

      const pickTex = (key: string) => this.imgTexCache.get(key)?.tex ?? dummyTex;
      const bindEnv = (prog: WebGLProgram) => {
        gl.uniform1f(this.uLoc(prog, "uNightMix"), 0);
        gl.uniform1f(this.uLoc(prog, "uDawnMix"), 0);
        gl.uniform1f(this.uLoc(prog, "uDuskMix"), 0);
        gl.uniform1f(this.uLoc(prog, "uOvercastMix"), 0);
        gl.uniform2f(this.uLoc(prog, "uHeroUv"), 0.5, 0.5);
        gl.uniform1f(this.uLoc(prog, "uDirectFinal"), needPostFx ? 0.0 : 1.0);
        gl.uniform1f(this.uLoc(prog, "uFade"), 1.0);
        gl.uniform1f(this.uLoc(prog, "uVignetteStrength"), 0.0);
      };

      gl.enable(gl.SCISSOR_TEST);
      gl.scissor(0, 0, 16, 16);
      gl.bindFramebuffer(gl.FRAMEBUFFER, needPostFx ? this.fboLit : null);
      gl.viewport(0, 0, vw, vh);
      gl.disable(gl.BLEND);
      gl.bindVertexArray(this.vao);

      // 1. Sea Forward
      gl.useProgram(this.progSea);
      gl.activeTexture(gl.TEXTURE0); gl.bindTexture(gl.TEXTURE_2D, this.texMap);
      gl.activeTexture(gl.TEXTURE1); gl.bindTexture(gl.TEXTURE_2D, pickTex("sea_alb"));
      gl.activeTexture(gl.TEXTURE2); gl.bindTexture(gl.TEXTURE_2D, pickTex("sea_nrm"));
      gl.activeTexture(gl.TEXTURE3); gl.bindTexture(gl.TEXTURE_2D, pickTex("sea_mat"));
      gl.activeTexture(gl.TEXTURE4); gl.bindTexture(gl.TEXTURE_2D, this.texNoise);
      gl.uniform1i(this.uLoc(this.progSea, "uMapTex"), 0);
      gl.uniform1i(this.uLoc(this.progSea, "uAlbTex"), 1);
      gl.uniform1i(this.uLoc(this.progSea, "uNrmTex"), 2);
      gl.uniform1i(this.uLoc(this.progSea, "uMatTex"), 3);
      gl.uniform1i(this.uLoc(this.progSea, "uNoiseTex"), 4);
      gl.uniform2f(this.uLoc(this.progSea, "uViewSize"), vw, vh);
      gl.uniform2f(this.uLoc(this.progSea, "uCamPx"), 0, 0);
      gl.uniform2f(this.uLoc(this.progSea, "uWorldOriginPx"), 0, 0);
      gl.uniform2f(this.uLoc(this.progSea, "uMapSize"), 1, 1);
      gl.uniform2f(this.uLoc(this.progSea, "uAtlasGrid"), 16, 8);
      gl.uniform1f(this.uLoc(this.progSea, "uTilePx"), 32);
      gl.uniform1f(this.uLoc(this.progSea, "uSeaMip"), 0.0);
      gl.uniform2f(this.uLoc(this.progSea, "uSeaPadHalf"), 0.015, 0.015);
      gl.uniform1f(this.uLoc(this.progSea, "uTimeSec"), 0);
      gl.uniform1f(this.uLoc(this.progSea, "uStormMix"), 0);
      gl.uniform2f(this.uLoc(this.progSea, "uHeroMoveDir"), 0, 0);
      gl.uniform2f(this.uLoc(this.progSea, "uOceanDrift"), 0, 0);
      gl.uniform2f(this.uLoc(this.progSea, "uOceanVel"), 0, 0);
      gl.uniform1f(this.uLoc(this.progSea, "uAtmosphereLevel"), 2.0);
      gl.uniform1f(this.uLoc(this.progSea, "uSimpleWater"), 0.0);
      gl.uniform1f(this.uLoc(this.progSea, "uShadowLevel"), 2.0);
      bindEnv(this.progSea);
      gl.drawArrays(gl.TRIANGLES, 0, 3);

      // 2. Port Ground Forward
      gl.useProgram(this.progPortGround);
      gl.activeTexture(gl.TEXTURE0); gl.bindTexture(gl.TEXTURE_2D, this.texGroundMap);
      gl.activeTexture(gl.TEXTURE1); gl.bindTexture(gl.TEXTURE_2D, pickTex("ground_alb"));
      gl.activeTexture(gl.TEXTURE2); gl.bindTexture(gl.TEXTURE_2D, pickTex("ground_nrm"));
      gl.activeTexture(gl.TEXTURE3); gl.bindTexture(gl.TEXTURE_2D, this.texNoise);
      gl.activeTexture(gl.TEXTURE4); gl.bindTexture(gl.TEXTURE_2D, dummyTex);
      gl.uniform1i(this.uLoc(this.progPortGround, "uGroundMapTex"), 0);
      gl.uniform1i(this.uLoc(this.progPortGround, "uGroundAtlas"), 1);
      gl.uniform1i(this.uLoc(this.progPortGround, "uGroundNrmTex"), 2);
      gl.uniform1i(this.uLoc(this.progPortGround, "uNoiseTex"), 3);
      gl.uniform1i(this.uLoc(this.progPortGround, "uShadowTex"), 4);
      gl.uniform1f(this.uLoc(this.progPortGround, "uUseShadowTex"), 0.0);
      gl.uniform2f(this.uLoc(this.progPortGround, "uViewSize"), vw, vh);
      gl.uniform2f(this.uLoc(this.progPortGround, "uCamPx"), 0, 0);
      gl.uniform2f(this.uLoc(this.progPortGround, "uMapSize"), 1, 1);
      gl.uniform1f(this.uLoc(this.progPortGround, "uTilePx"), 32);
      gl.uniform1f(this.uLoc(this.progPortGround, "uPortStyle"), 0);
      gl.uniform1f(this.uLoc(this.progPortGround, "uTimeSec"), 0);
      gl.uniform1f(this.uLoc(this.progPortGround, "uAtmosphereLevel"), 2.0);
      gl.uniform1f(this.uLoc(this.progPortGround, "uSimpleWater"), 0.0);
      bindEnv(this.progPortGround);
      gl.drawArrays(gl.TRIANGLES, 0, 3);

      // 3. Port Height + Shadow Mask + Entity Forward
      gl.bindVertexArray(this.spriteVao);
      gl.useProgram(this.progHeight);
      gl.activeTexture(gl.TEXTURE0); gl.bindTexture(gl.TEXTURE_2D, pickTex("bld_alb"));
      gl.activeTexture(gl.TEXTURE1); gl.bindTexture(gl.TEXTURE_2D, pickTex("bld_nrm"));
      gl.uniform1i(this.uLoc(this.progHeight, "uAlbTex"), 0);
      gl.uniform1i(this.uLoc(this.progHeight, "uNrmTex"), 1);
      gl.uniform2f(this.uLoc(this.progHeight, "uViewSize"), vw, vh);
      gl.uniform1f(this.uLoc(this.progHeight, "uEntityMode"), 0.0);
      gl.uniform1f(this.uLoc(this.progHeight, "uShadowMode"), 0.0);
      gl.uniform4f(this.uLoc(this.progHeight, "uRect"), 0, 0, 16, 16);
      gl.uniform4f(this.uLoc(this.progHeight, "uUvRect"), 0, 0, 1, 1);
      gl.drawArrays(gl.TRIANGLE_STRIP, 0, 4);

      gl.bindVertexArray(this.vao);
      gl.useProgram(this.progShadowMask);
      gl.activeTexture(gl.TEXTURE0); gl.bindTexture(gl.TEXTURE_2D, dummyTex);
      gl.uniform1i(this.uLoc(this.progShadowMask, "uHeightTex"), 0);
      gl.uniform2f(this.uLoc(this.progShadowMask, "uViewSize"), vw, vh);
      gl.uniform1f(this.uLoc(this.progShadowMask, "uHeightPad"), 0.0);
      gl.uniform1f(this.uLoc(this.progShadowMask, "uNightMix"), 0);
      gl.uniform1f(this.uLoc(this.progShadowMask, "uDawnMix"), 0);
      gl.uniform1f(this.uLoc(this.progShadowMask, "uDuskMix"), 0);
      gl.uniform1f(this.uLoc(this.progShadowMask, "uOvercastMix"), 0);
      gl.uniform1f(this.uLoc(this.progShadowMask, "uShadowLevel"), 2.0);
      gl.drawArrays(gl.TRIANGLES, 0, 3);

      gl.bindVertexArray(this.spriteVao);
      gl.enable(gl.BLEND);
      gl.blendFuncSeparate(gl.SRC_ALPHA, gl.ONE_MINUS_SRC_ALPHA, gl.ONE, gl.ONE_MINUS_SRC_ALPHA);
      gl.useProgram(this.progEntity);
      gl.activeTexture(gl.TEXTURE0); gl.bindTexture(gl.TEXTURE_2D, pickTex("bld_alb"));
      gl.activeTexture(gl.TEXTURE1); gl.bindTexture(gl.TEXTURE_2D, pickTex("bld_nrm"));
      gl.activeTexture(gl.TEXTURE2); gl.bindTexture(gl.TEXTURE_2D, pickTex("bld_mat"));
      gl.activeTexture(gl.TEXTURE3); gl.bindTexture(gl.TEXTURE_2D, dummyTex);
      gl.activeTexture(gl.TEXTURE4); gl.bindTexture(gl.TEXTURE_2D, this.texMap);
      gl.uniform1i(this.uLoc(this.progEntity, "uAlbTex"), 0);
      gl.uniform1i(this.uLoc(this.progEntity, "uNrmTex"), 1);
      gl.uniform1i(this.uLoc(this.progEntity, "uMatTex"), 2);
      gl.uniform1i(this.uLoc(this.progEntity, "uShadowTex"), 3);
      gl.uniform1i(this.uLoc(this.progEntity, "uSeaMapTex"), 4);
      gl.uniform1f(this.uLoc(this.progEntity, "uUseShadowTex"), 0.0);
      gl.uniform2f(this.uLoc(this.progEntity, "uViewSize"), vw, vh);
      gl.uniform2f(this.uLoc(this.progEntity, "uCamPx"), 0, 0);
      gl.uniform2f(this.uLoc(this.progEntity, "uMapSize"), 1, 1);
      gl.uniform1f(this.uLoc(this.progEntity, "uTilePx"), 48);
      gl.uniform2f(this.uLoc(this.progEntity, "uAtlasGrid"), 16, 8);
      gl.uniform1f(this.uLoc(this.progEntity, "uEntityMode"), 0.0);
      gl.uniform1f(this.uLoc(this.progEntity, "uShadowMode"), 0.0);
      gl.uniform1f(this.uLoc(this.progEntity, "uAlphaCut"), 0.04);
      gl.uniform1f(this.uLoc(this.progEntity, "uShadowAlpha"), 0.22);
      gl.uniform2f(this.uLoc(this.progEntity, "uShadowShear"), -0.22, 0.22);
      gl.uniform1f(this.uLoc(this.progEntity, "uTimeSec"), 0);
      gl.uniform4f(this.uLoc(this.progEntity, "uRect"), 0, 0, 16, 16);
      gl.uniform4f(this.uLoc(this.progEntity, "uUvRect"), 0, 0, 1, 1);
      bindEnv(this.progEntity);
      gl.drawArrays(gl.TRIANGLE_STRIP, 0, 4);

      if (needPostFx && this.fboBloomA && this.fboBloomB && this.fboLit) {
        gl.bindVertexArray(this.vao);
        gl.disable(gl.BLEND);
        const bw = Math.max(64, Math.floor(vw / 4));
        const bh = Math.max(64, Math.floor(vh / 4));
        gl.viewport(0, 0, bw, bh);
        gl.bindFramebuffer(gl.FRAMEBUFFER, this.fboBloomA);
        gl.useProgram(this.progBloomExt);
        gl.activeTexture(gl.TEXTURE0); gl.bindTexture(gl.TEXTURE_2D, this.texLit);
        gl.uniform1i(this.uLoc(this.progBloomExt, "uLitTex"), 0);
        gl.drawArrays(gl.TRIANGLES, 0, 3);

        gl.useProgram(this.progBloomBlur);
        const uTexLoc = this.uLoc(this.progBloomBlur, "uTex");
        const uDirLoc = this.uLoc(this.progBloomBlur, "uDir");
        gl.bindFramebuffer(gl.FRAMEBUFFER, this.fboBloomB);
        gl.activeTexture(gl.TEXTURE0); gl.bindTexture(gl.TEXTURE_2D, this.texBloomA);
        gl.uniform1i(uTexLoc, 0);
        gl.uniform2f(uDirLoc, 1.4 / bw, 0);
        gl.drawArrays(gl.TRIANGLES, 0, 3);

        gl.bindFramebuffer(gl.FRAMEBUFFER, this.fboBloomA);
        gl.activeTexture(gl.TEXTURE0); gl.bindTexture(gl.TEXTURE_2D, this.texBloomB);
        gl.uniform1i(uTexLoc, 0);
        gl.uniform2f(uDirLoc, 0, 1.4 / bh);
        gl.drawArrays(gl.TRIANGLES, 0, 3);

        gl.bindFramebuffer(gl.FRAMEBUFFER, null);
        gl.viewport(0, 0, vw, vh);
        gl.useProgram(this.progFinal);
        gl.activeTexture(gl.TEXTURE0); gl.bindTexture(gl.TEXTURE_2D, this.texLit);
        gl.activeTexture(gl.TEXTURE1); gl.bindTexture(gl.TEXTURE_2D, this.texBloomA);
        gl.uniform1i(this.uLoc(this.progFinal, "uLitTex"), 0);
        gl.uniform1i(this.uLoc(this.progFinal, "uBloomTex"), 1);
        gl.uniform2f(this.uLoc(this.progFinal, "uViewSize"), vw, vh);
        gl.uniform1f(this.uLoc(this.progFinal, "uFade"), 1.0);
        gl.uniform1f(this.uLoc(this.progFinal, "uDofStrength"), 0.45);
        gl.uniform1f(this.uLoc(this.progFinal, "uBloomStrength"), 0.38);
        gl.uniform1f(this.uLoc(this.progFinal, "uVignetteStrength"), 0.42);
        gl.drawArrays(gl.TRIANGLES, 0, 3);
      }
      gl.flush();
      if (gl.isContextLost()) {
        this.handleContextLost();
        return false;
      }
      this.pipelineWarmed = true;
      return true;
    } catch {
      if (gl.isContextLost() || this.contextLost) this.handleContextLost();
      return false;
    } finally {
      try {
        if (!gl.isContextLost()) {
          gl.disable(gl.SCISSOR_TEST);
          gl.disable(gl.BLEND);
          gl.bindFramebuffer(gl.FRAMEBUFFER, null);
        }
      } catch { /* ignore */ }
    }
  },
} satisfies ThisType<StagePortRenderer>;

export type WarmupMethods = typeof warmupMethods;
