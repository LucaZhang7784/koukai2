// renderer/stage_gl.ts — WebGL2 1-Pass 前向实时光影与材质引擎
// 类壳（字段 / 构造）在这里，方法按主题分在 renderer/stage_gl/*.ts，GLSL 源码在 stage_gl/shaders.ts。
import { mixinMethods } from "../platform/mixin.ts";
import type { TexEntry, PendingProgram, ProgramSpec } from "./stage_gl/types.ts";
import { lifecycleMethods, type LifecycleMethods } from "./stage_gl/lifecycle.ts";
import { texturesMethods, type TexturesMethods } from "./stage_gl/textures.ts";
import { warmupMethods, type WarmupMethods } from "./stage_gl/warmup.ts";
import { renderMethods, type RenderMethods } from "./stage_gl/render.ts";

export class StagePortRenderer {
  readonly canvas: HTMLCanvasElement;
  readonly gl: WebGL2RenderingContext;
  vw = 0;
  vh = 0;
  vao!: WebGLVertexArrayObject;
  spriteVao!: WebGLVertexArrayObject;
  spriteVbo: WebGLBuffer | null = null;

  progSea!: WebGLProgram;
  progPortGround!: WebGLProgram;
  progEntity!: WebGLProgram;
  progHeight!: WebGLProgram;
  progShadowMask!: WebGLProgram;
  progBloomExt!: WebGLProgram;
  progBloomBlur!: WebGLProgram;
  progFinal!: WebGLProgram;

  fboHeight: WebGLFramebuffer | null = null;
  texHeight: WebGLTexture | null = null;
  fboShadow: WebGLFramebuffer | null = null;
  texShadow: WebGLTexture | null = null;
  shW = 0;
  shH = 0;
  shHW = 0;
  shHH = 0;

  fboLit: WebGLFramebuffer | null = null;
  texLit: WebGLTexture | null = null;

  fboBloomA: WebGLFramebuffer | null = null;
  texBloomA: WebGLTexture | null = null;
  fboBloomB: WebGLFramebuffer | null = null;
  texBloomB: WebGLTexture | null = null;

  texMap!: WebGLTexture;
  texGroundMap!: WebGLTexture;
  texDummy: WebGLTexture | null = null;
  texNoise: WebGLTexture | null = null;
  mapHash = 0;
  groundHash = 0;
  imgTexCache = new Map<string, TexEntry>();
  uCache = new Map<WebGLProgram, Map<string, WebGLUniformLocation | null>>();
  pendingPrograms: PendingProgram[] = [];
  programQueue: ProgramSpec[] = [];
  totalPrograms = 0;
  parallelCompileExt: { COMPLETION_STATUS_KHR: number } | null = null;
  contextLost = false;
  permanentlyBroken = false;
  lostSinceForegroundMs = 0;
  pipelineWarmed = false;
  readonly onContextLostBound: (e: Event) => void;
  readonly onContextRestoredBound: () => void;

  constructor() {
    this.canvas = document.createElement("canvas");
    const gl = this.canvas.getContext("webgl2", {
      alpha: false,
      antialias: false,
      depth: false,
      stencil: false,
    });
    if (!gl) throw new Error("WebGL2 unavailable");
    this.gl = gl;
    this.parallelCompileExt = gl.getExtension("KHR_parallel_shader_compile") as { COMPLETION_STATUS_KHR: number } | null;

    this.onContextLostBound = (e: Event) => {
      e.preventDefault();
      this.handleContextLost();
    };
    this.onContextRestoredBound = () => {
      this.handleContextRestored();
    };
    this.canvas.addEventListener("webglcontextlost", this.onContextLostBound, false);
    this.canvas.addEventListener("webglcontextrestored", this.onContextRestoredBound, false);

    this.initGlResources();
  }
}
export interface StagePortRenderer extends LifecycleMethods, TexturesMethods, WarmupMethods, RenderMethods {}
mixinMethods(StagePortRenderer, lifecycleMethods, texturesMethods, warmupMethods, renderMethods);

let sharedStage: StagePortRenderer | null = null;

let sharedFailed = false;

let recreateAttempts = 0;

let lastRecreateMs = 0;

function tryRebuildSharedStage(): StagePortRenderer | null {
  const now = performance.now();
  if (recreateAttempts >= 6 && now - lastRecreateMs < 5000) return sharedStage;
  if (now - lastRecreateMs >= 5000) recreateAttempts = 0;
  recreateAttempts++;
  lastRecreateMs = now;
  const prev = sharedStage;
  sharedStage = null;
  try {
    prev?.dispose();
  } catch { /* ignore */ }
  try {
    sharedStage = new StagePortRenderer();
    return sharedStage;
  } catch (e) {
    console.warn("WebGL2 重建失败，自动回退 2D 管线:", e);
    sharedFailed = true;
    return null;
  }
}

/** 切回前台时唤醒已丢失的 WebGL2 上下文（若 WebView 未自动触发 contextrestored 则在短延迟后重建实例） */
export function recoverSharedStageOnForeground(): void {
  if (typeof document === "undefined" || document.hidden) return;
  if (!sharedStage) return;
  if (sharedStage.isPermanentlyBroken()) {
    tryRebuildSharedStage();
    return;
  }
  if (sharedStage.isLost()) {
    sharedStage.markForegroundResume();
  }
}

export function getSharedStageRenderer(): StagePortRenderer | null {
  if (sharedFailed || typeof document === "undefined") return null;
  if (!sharedStage) {
    try {
      sharedStage = new StagePortRenderer();
    } catch (e) {
      console.warn("WebGL2 初始化失败，自动回退 2D 管线:", e);
      sharedFailed = true;
      return null;
    }
    return sharedStage;
  }
  if (sharedStage.isPermanentlyBroken()) {
    return tryRebuildSharedStage();
  }
  if (sharedStage.isLost() && !document.hidden && sharedStage.getForegroundLostMs() > 250) {
    return tryRebuildSharedStage();
  }
  return sharedStage;
}
