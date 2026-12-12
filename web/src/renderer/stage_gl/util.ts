// StagePortRenderer 各方法组共用的小工具（原文件里的模块级工具函数）
import type { PendingProgram } from "./types.ts";


export function startProgram(gl: WebGL2RenderingContext, vsSrc: string, fsSrc: string): PendingProgram {
  const vs = gl.createShader(gl.VERTEX_SHADER)!;
  gl.shaderSource(vs, vsSrc);
  gl.compileShader(vs);

  const fs = gl.createShader(gl.FRAGMENT_SHADER)!;
  gl.shaderSource(fs, fsSrc);
  gl.compileShader(fs);

  const prog = gl.createProgram()!;
  gl.attachShader(prog, vs);
  gl.attachShader(prog, fs);
  gl.linkProgram(prog);
  return { prog, vs, fs };
}

export function finalizeProgram(gl: WebGL2RenderingContext, item: PendingProgram): void {
  const { prog, vs, fs } = item;
  const linked = gl.getProgramParameter(prog, gl.LINK_STATUS);
  if (!linked) {
    const vsOk = gl.getShaderParameter(vs, gl.COMPILE_STATUS);
    const fsOk = gl.getShaderParameter(fs, gl.COMPILE_STATUS);
    const errMsg = !vsOk
      ? `GL VS compile error: ${gl.getShaderInfoLog(vs)}`
      : !fsOk
        ? `GL FS compile error: ${gl.getShaderInfoLog(fs)}`
        : `GL Program link error: ${gl.getProgramInfoLog(prog)}`;
    gl.deleteShader(vs);
    gl.deleteShader(fs);
    gl.deleteProgram(prog);
    throw new Error(errMsg);
  }
  gl.deleteShader(vs);
  gl.deleteShader(fs);
}

export function createRgbaTex(gl: WebGL2RenderingContext, w: number, h: number, linear: boolean): WebGLTexture {
  const t = gl.createTexture()!;
  gl.bindTexture(gl.TEXTURE_2D, t);
  gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA8, w, h, 0, gl.RGBA, gl.UNSIGNED_BYTE, null);
  gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MIN_FILTER, linear ? gl.LINEAR : gl.NEAREST);
  gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MAG_FILTER, linear ? gl.LINEAR : gl.NEAREST);
  gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_S, gl.CLAMP_TO_EDGE);
  gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_T, gl.CLAMP_TO_EDGE);
  return t;
}

export function createNoiseTex(gl: WebGL2RenderingContext): WebGLTexture {
  const S = 256;
  const valNoise = (period: number, seed: number): Float32Array => {
    const grid = new Float32Array(period * period);
    let st = (seed >>> 0) || 1;
    for (let i = 0; i < grid.length; i++) {
      st = (Math.imul(st, 1664525) + 1013904223) >>> 0;
      grid[i] = st / 4294967296;
    }
    const out = new Float32Array(S * S);
    const scale = period / S;
    for (let y = 0; y < S; y++) {
      const fy = y * scale;
      const iy0 = Math.floor(fy) % period;
      const iy1 = (iy0 + 1) % period;
      const ty = fy - Math.floor(fy);
      const wy = ty * ty * ty * (ty * (ty * 6 - 15) + 10);
      for (let x = 0; x < S; x++) {
        const fx = x * scale;
        const ix0 = Math.floor(fx) % period;
        const ix1 = (ix0 + 1) % period;
        const tx = fx - Math.floor(fx);
        const wx = tx * tx * tx * (tx * (tx * 6 - 15) + 10);
        const a = grid[iy0 * period + ix0];
        const b = grid[iy0 * period + ix1];
        const c = grid[iy1 * period + ix0];
        const d = grid[iy1 * period + ix1];
        out[y * S + x] = (a + (b - a) * wx) * (1 - wy) + (c + (d - c) * wx) * wy;
      }
    }
    return out;
  };
  const rArr = valNoise(16, 0x9e3779b9);
  const gArr = valNoise(32, 0x85ebca6b);
  const data = new Uint8Array(S * S * 4);
  for (let y = 0; y < S; y++) {
    const ym = (y - 1 + S) & 255;
    const yp = (y + 1) & 255;
    for (let x = 0; x < S; x++) {
      const xm = (x - 1 + S) & 255;
      const xp = (x + 1) & 255;
      const i = y * S + x;
      const drdx = (rArr[y * S + xp] - rArr[y * S + xm]) * 0.5;
      const drdy = (rArr[yp * S + x] - rArr[ym * S + x]) * 0.5;
      const o = i * 4;
      data[o] = Math.max(0, Math.min(255, Math.round(rArr[i] * 255)));
      data[o + 1] = Math.max(0, Math.min(255, Math.round(gArr[i] * 255)));
      data[o + 2] = Math.max(0, Math.min(255, Math.round((0.5 + drdx * 8.0) * 255)));
      data[o + 3] = Math.max(0, Math.min(255, Math.round((0.5 + drdy * 8.0) * 255)));
    }
  }
  const tex = gl.createTexture()!;
  gl.bindTexture(gl.TEXTURE_2D, tex);
  gl.pixelStorei(gl.UNPACK_ALIGNMENT, 1);
  gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA8, S, S, 0, gl.RGBA, gl.UNSIGNED_BYTE, data);
  gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MIN_FILTER, gl.LINEAR);
  gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MAG_FILTER, gl.LINEAR);
  gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_S, gl.REPEAT);
  gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_T, gl.REPEAT);
  return tex;
}

export function createShadowTarget(gl: WebGL2RenderingContext, w: number, h: number, rg: boolean): { tex: WebGLTexture; fbo: WebGLFramebuffer } {
  const candidates: Array<[number, number]> = rg
    ? [[gl.RG8, gl.RG], [gl.RGBA8, gl.RGBA]]
    : [[gl.R8, gl.RED], [gl.RGBA8, gl.RGBA]];
  for (const [internalFmt, fmt] of candidates) {
    const tex = gl.createTexture()!;
    gl.bindTexture(gl.TEXTURE_2D, tex);
    gl.texImage2D(gl.TEXTURE_2D, 0, internalFmt, w, h, 0, fmt, gl.UNSIGNED_BYTE, null);
    gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MIN_FILTER, gl.LINEAR);
    gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MAG_FILTER, gl.LINEAR);
    gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_S, gl.CLAMP_TO_EDGE);
    gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_T, gl.CLAMP_TO_EDGE);
    const fbo = gl.createFramebuffer()!;
    gl.bindFramebuffer(gl.FRAMEBUFFER, fbo);
    gl.framebufferTexture2D(gl.FRAMEBUFFER, gl.COLOR_ATTACHMENT0, gl.TEXTURE_2D, tex, 0);
    if (gl.checkFramebufferStatus(gl.FRAMEBUFFER) === gl.FRAMEBUFFER_COMPLETE) {
      return { tex, fbo };
    }
    gl.deleteFramebuffer(fbo);
    gl.deleteTexture(tex);
  }
  throw new Error("GL failed to allocate shadow framebuffer");
}

export function createLitTarget(gl: WebGL2RenderingContext, w: number, h: number): { tex: WebGLTexture; fbo: WebGLFramebuffer } {
  const tex = createRgbaTex(gl, w, h, true);
  const fbo = gl.createFramebuffer()!;
  gl.bindFramebuffer(gl.FRAMEBUFFER, fbo);
  gl.framebufferTexture2D(gl.FRAMEBUFFER, gl.COLOR_ATTACHMENT0, gl.TEXTURE_2D, tex, 0);
  if (gl.checkFramebufferStatus(gl.FRAMEBUFFER) === gl.FRAMEBUFFER_COMPLETE) {
    return { tex, fbo };
  }
  gl.deleteFramebuffer(fbo);
  gl.deleteTexture(tex);
  throw new Error("GL failed to allocate lit framebuffer");
}
