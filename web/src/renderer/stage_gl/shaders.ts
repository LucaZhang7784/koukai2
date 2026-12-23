// renderer/stage_gl/shaders.ts — StagePortRenderer 1-Pass 前向渲染 GLSL 着色器
export const VS_QUAD = `#version 300 es
precision highp float;
out highp vec2 vUV;
void main() {
  vec2 pos = vec2((gl_VertexID == 1) ? 3.0 : -1.0, (gl_VertexID == 2) ? 3.0 : -1.0);
  vUV = pos * 0.5 + 0.5;
  gl_Position = vec4(pos, 0.0, 1.0);
}`;

const GLSL_ENV_UNIFORMS = `
uniform float uIsoMode;
uniform float uIsoYScale;
uniform float uNightMix;
uniform float uDawnMix;
uniform float uDuskMix;
uniform float uOvercastMix;
uniform vec2 uHeroUv;
uniform float uDirectFinal;
uniform float uFade;
uniform float uVignetteStrength;
`;

const GLSL_SUN_DIR = `
vec3 calcSunDir() {
  const vec3 dDay = vec3(0.757731, 0.338985, 0.558328);
  const vec3 dDawn = vec3(0.839664, 0.339864, 0.419832);
  const vec3 dDusk = vec3(-0.865521, 0.322054, 0.382440);
  const vec3 dNight = vec3(-0.483416, 0.523701, 0.704982);
  return normalize(
    dDay * max(0.0, 1.0 - uDawnMix - uDuskMix - uNightMix)
    + dDawn * uDawnMix
    + dDusk * uDuskMix
    + dNight * uNightMix
  );
}
`;

const GLSL_ENV_HELPERS = `
highp vec2 logicalScreenPx(highp vec2 screenPx, highp vec2 viewSize) {
  if (uIsoMode < 0.5) return screenPx;
  highp vec2 center = viewSize * 0.5;
  highp vec2 d = screenPx - center;
  highp float u = d.x / 0.7071067811865476;
  highp float v = d.y / (0.7071067811865476 * uIsoYScale);
  return center + vec2((u + v) * 0.5, (v - u) * 0.5);
}

const float TAU = 6.28318530718;
const float INV_TAU = 0.15915494309;
${GLSL_SUN_DIR}
vec2 planarFacet(highp vec2 px, float scale) {
  highp vec2 p = px / scale;
  highp vec2 cell = floor(p);
  float d1 = 1e6;
  float d2 = 1e6;
  float id = 0.0;
  vec2 local = vec2(0.0);
  for (int y = -1; y <= 1; y++) {
    for (int x = -1; x <= 1; x++) {
      highp vec2 c = cell + vec2(float(x), float(y));
      vec2 seed = c + 0.5 + 0.86 * (vec2(
        fract(sin(dot(c, vec2(127.1, 311.7))) * 43758.5453),
        fract(sin(dot(c, vec2(269.5, 183.3))) * 43758.5453)
      ) - 0.5);
      float d = length(p - seed);
      if (d < d1) {
        d2 = d1;
        d1 = d;
        id = fract(sin(dot(c, vec2(419.2, 371.9))) * 43758.5453);
        local = p - seed;
      } else if (d < d2) {
        d2 = d;
      }
    }
  }
  float plane = clamp(id * 0.82 + dot(local, vec2(0.18, -0.12)), 0.0, 1.0);
  float edge = 1.0 - smoothstep(0.015, 0.055, d2 - d1);
  return vec2(plane, edge);
}

vec3 calcSunCol() {
  vec3 c = mix(vec3(1.06, 1.00, 0.90), vec3(1.12, 0.70, 0.50), uDawnMix);
  c = mix(c, vec3(1.24, 0.66, 0.30), uDuskMix);
  c = mix(c, vec3(0.26, 0.36, 0.56), uNightMix);
  return mix(c, vec3(0.68, 0.74, 0.84), uOvercastMix * 0.70);
}

vec3 calcSkyAmb() {
  vec3 c = mix(vec3(0.32, 0.36, 0.43), vec3(0.26, 0.24, 0.39), uDawnMix);
  c = mix(c, vec3(0.23, 0.18, 0.34), uDuskMix);
  c = mix(c, vec3(0.11, 0.15, 0.25), uNightMix);
  return mix(c, vec3(0.28, 0.33, 0.42), uOvercastMix * 0.65);
}

vec3 packFinalColor(vec3 lit, vec2 screenUV) {
  float ign = fract(52.9829189 * fract(dot(gl_FragCoord.xy, vec2(0.06711056, 0.00583715))));
  if (uDirectFinal > 0.5) {
    vec3 x = lit * 0.95;
    vec3 mapped = clamp((x * (2.51 * x + 0.03)) / (x * (2.43 * x + 0.59) + 0.14), 0.0, 1.0);
    mapped = mix(mapped, mapped * mapped * (3.0 - 2.0 * mapped), 0.18);
    vec2 vig = screenUV - 0.5;
    mapped *= clamp(1.0 - dot(vig, vig) * uVignetteStrength, 0.65, 1.0) * uFade;
    return clamp(mapped + (ign - 0.5) / 255.0, 0.0, 1.0);
  }
  return clamp(lit * 0.5 + (ign - 0.5) / 255.0, 0.0, 1.0);
}
`;

// 1-Pass 海上全屏前向渲染（地形平滑 + 动态涌浪 + 岸浪 + 船尾V浪 + 云影 + 提灯 + ACES/暗角直出）
export const FS_SEA_FORWARD = `#version 300 es
precision mediump float;
precision highp int;
precision highp usampler2D;
in highp vec2 vUV;

uniform usampler2D uMapTex;
uniform sampler2D uAlbTex;
uniform sampler2D uNrmTex;
uniform sampler2D uMatTex;
uniform sampler2D uNoiseTex;
uniform highp vec2 uViewSize;
uniform highp vec2 uCamPx;
uniform highp vec2 uWorldOriginPx;
uniform highp vec2 uMapSize;
uniform highp vec2 uAtlasGrid;
uniform highp float uTilePx;
uniform highp float uSeaMip;
uniform highp vec2 uSeaPadHalf;
uniform highp float uTimeSec;
uniform float uStormMix;
uniform vec2 uHeroMoveDir;
uniform highp vec2 uOceanDrift;
uniform vec2 uOceanVel;
uniform float uAtmosphereLevel;
uniform float uSimpleWater;
uniform float uShadowLevel;
${GLSL_ENV_UNIFORMS}
out vec4 fragColor;

${GLSL_ENV_HELPERS}

const vec3 SEA_TILE0_ALB = vec3(0.045, 0.30, 0.42);
const vec3 SEA_VIEW_DIR = vec3(0.0, -0.2425356, 0.9701425);

bool isHazardTile(uint tid) {
  return tid >= 0x30u && tid <= 0x32u;
}

bool isSeaArchTile(uint tid) {
  return tid >= 0x71u && tid <= 0x7fu;
}

bool isUniformSeaTile(uint tid) {
  return tid == 0x00u || tid == 0x41u || tid == 0x49u || tid == 0x51u || tid == 0x59u || tid == 0x61u || tid == 0x72u;
}

bool isTallSeaTile(uint tid) {
  return (tid >= 0x34u && tid <= 0x3fu) || (tid >= 0x71u && tid <= 0x7fu);
}

highp vec2 tileAtlasUV(uint tid, highp vec2 tc, highp vec2 padHalf) {
  highp vec2 padL = clamp(fract(tc), padHalf, 1.0 - padHalf);
  uint gx = uint(uAtlasGrid.x);
  highp float col = float(tid % gx);
  highp float row = float(tid / gx);
  return (vec2(col, row) + padL) / uAtlasGrid;
}

float sampleSeaHeight(highp vec2 tc, highp vec2 padHalf, float mip) {
  ivec2 mc = clamp(ivec2(floor(tc)), ivec2(0), ivec2(uMapSize) - 1);
  uint tid = texelFetch(uMapTex, mc, 0).r;
  if (tid == 0x00u) return 0.0;
  if (isUniformSeaTile(tid)) return 0.14;
  return textureLod(uNrmTex, tileAtlasUV(tid, tc, padHalf), mip).a;
}

vec3 gammaApprox(vec3 c, float k) {
  return c * mix(vec3(1.0), c, k);
}

float sampleSeaWater(highp vec2 tc) {
  ivec2 mc = clamp(ivec2(floor(tc)), ivec2(0), ivec2(uMapSize) - 1);
  uint tid = texelFetch(uMapTex, mc, 0).r;
  if (tid == 0x00u) return 1.0;
  return textureLod(uMatTex, tileAtlasUV(tid, tc, uSeaPadHalf), uSeaMip).r;
}

vec3 evalSeaWaveNormal(highp vec2 worldPx, highp float t, float amp, highp vec2 drift, out float depthVar) {
  highp vec2 p = worldPx - drift;
  highp float ux = fract(p.x / 69120.0);
  highp vec2 uv1 = vec2(ux * 96.0 + t * 0.009, p.y * (1.0 / 720.0) + t * 0.005);
  highp vec2 uv2 = vec2(ux * 216.0 - t * 0.012, p.y * (1.0 / 320.0) + t * 0.015);
  vec4 n1 = texture(uNoiseTex, uv1);
  vec2 g1 = n1.ba - 0.5;
  vec2 g2 = texture(uNoiseTex, uv2).ba - 0.5;
  depthVar = n1.r * 0.65 + n1.g * 0.35;
  vec2 grad = (g1 * 0.22 + g2 * 0.14) * amp;
  return normalize(vec3(-grad.x, -grad.y, 1.0));
}

vec3 evalSeaWaveNormalSimple(highp vec2 worldPx, highp float t, float amp, highp vec2 drift) {
  highp vec2 p = worldPx - drift;
  highp float ux = fract(p.x / 69120.0);
  float p1 = fract(ux * 310.0 + p.y * (0.011 * INV_TAU) + fract(t * 0.13)) * TAU;
  float p2 = fract(ux * -230.0 + p.y * (0.033 * INV_TAU) - fract(t * 0.18)) * TAU;
  float gx = (cos(p1) * 0.024 - cos(p2) * 0.018) * amp;
  float gy = (cos(p1) * 0.010 + cos(p2) * 0.022) * amp;
  return normalize(vec3(-gx * 0.95, -gy * 0.95, 1.0));
}

vec3 shadeOceanSurface(
  vec3 albedo,
  vec3 N,
  float isWater,
  float sunShadow,
  float ao,
  vec3 sunDir,
  vec3 sunCol,
  vec3 skyAmb,
  highp vec2 worldPx,
  highp vec2 screenPx,
  vec3 baseLit
) {
  float depthVar = 0.5;
  float tWave = uTimeSec * (1.0 + uStormMix * 0.9);
  float ampWave = 1.0 + uStormMix * 0.85;
  vec3 wN = uSimpleWater > 0.5
    ? evalSeaWaveNormalSimple(worldPx, tWave, ampWave, uOceanDrift)
    : evalSeaWaveNormal(worldPx, tWave, ampWave, uOceanDrift, depthVar);
  vec3 surfN = normalize(mix(N, wN, 0.88));
  float deepMask = smoothstep(0.45, 0.95, isWater);
  highp float absLat = abs(worldPx.y - 20480.0);
  float tropicMix = 1.0 - smoothstep(1800.0, 6400.0, absLat);
  float polarMix = smoothstep(10500.0, 16500.0, absLat);
  vec2 facet = planarFacet(worldPx + uOceanDrift * 0.12, 56.0);
  vec3 pureOcean = mix(vec3(0.185, 0.310, 0.375), vec3(0.285, 0.430, 0.495), facet.x);
  pureOcean += vec3(0.004, 0.010, 0.012) * facet.y;
  pureOcean = mix(pureOcean, vec3(0.220, 0.405, 0.475), tropicMix * 0.24);
  pureOcean = mix(pureOcean, vec3(0.205, 0.285, 0.340), polarMix * 0.28);
  pureOcean = mix(pureOcean, vec3(0.160, 0.225, 0.275), uStormMix * 0.72);
  vec3 oceanAlbedo = mix(albedo, pureOcean, deepMask * 0.85);
  oceanAlbedo = mix(oceanAlbedo, pureOcean, deepMask * 0.92);
  oceanAlbedo *= 1.0 + clamp((wN.x + wN.y) * 0.36, -0.16, 0.28) * deepMask;
  float facetCrest = facet.y * step(0.82, facet.x) * 0.055 * deepMask;

  float curMag = length(uOceanVel);
  if (uSimpleWater < 0.5 && curMag > 0.16) {
    vec2 curDir = uOceanVel / curMag;
    vec2 curSide = vec2(-curDir.y, curDir.x);
    highp float along = dot(worldPx, curDir);
    highp float across = dot(worldPx, curSide);
    float flowPhase = along * 0.0032 - uTimeSec * (0.35 + curMag * 0.22);
    vec2 st = texture(uNoiseTex, vec2(flowPhase * 0.20, across * 0.0065)).rg;
    float ribbon = smoothstep(0.66, 0.84, st.r * 0.72 + st.g * 0.28);
    float segments = smoothstep(0.18, 0.65, sin(flowPhase + st.g * 6.28318));
    float streak = ribbon * segments * smoothstep(0.16, 0.75, curMag);
    oceanAlbedo = mix(oceanAlbedo, vec3(0.450, 0.580, 0.615), streak * deepMask * 0.34 * (1.0 - uNightMix * 0.50));
  }

  float surfFoam = 0.0;
  if (isWater < 0.78) {
    float wJitter = 0.0;
    if (uSimpleWater < 0.5) {
      vec2 jv = texture(uNoiseTex, worldPx * 0.0026).rg;
      wJitter = jv.r * 0.65 + jv.g * 0.35;
    }
    float shoreLine = smoothstep(0.14, 0.22, isWater) * (1.0 - smoothstep(0.27, 0.37, isWater));
    surfFoam = shoreLine * (0.64 + 0.12 * wJitter);
    float shelfTint = smoothstep(0.04, 0.35, isWater) * (1.0 - smoothstep(0.35, 0.78, isWater));
    vec3 shelfCol = mix(vec3(0.28, 0.45, 0.49), vec3(0.32, 0.50, 0.52), tropicMix);
    oceanAlbedo = mix(oceanAlbedo, shelfCol, shelfTint * 0.45);
  }

  if (length(uHeroMoveDir) > 0.1) {
    vec2 heroPx = vec2(uHeroUv.x * uViewSize.x, (1.0 - uHeroUv.y) * uViewSize.y) + vec2(0.0, 6.0);
    vec2 rel = logicalScreenPx(screenPx, uViewSize) - logicalScreenPx(heroPx, uViewSize);
    vec2 back = -normalize(uHeroMoveDir);
    vec2 side = vec2(-back.y, back.x);
    float b = dot(rel, back);
    float s = dot(rel, side);
    if (b > 4.0 && b < 88.0) {
      vec2 wN2 = texture(uNoiseTex, (worldPx - uHeroMoveDir * uTimeSec * 9.0) * 0.008).rg;
      float froth = smoothstep(0.28, 0.78, wN2.r * 0.65 + wN2.g * 0.45);
      float armWidth = mix(3.2, 8.5, clamp(b / 80.0, 0.0, 1.0));
      float arm = abs(abs(s) - (5.0 + b * 0.34 + (wN2.r - 0.5) * 4.5));
      float vArm = smoothstep(armWidth, 0.5, arm) * smoothstep(4.0, 14.0, b) * (1.0 - smoothstep(18.0, 86.0, b));
      float centerWake = smoothstep(6.5, 0.8, abs(s)) * (1.0 - smoothstep(8.0, 58.0, b)) * 0.60;
      float ripple = 0.55 + 0.45 * sin(b * 0.42 - uTimeSec * 6.0 + wN2.r * 4.0);
      surfFoam = max(surfFoam, clamp((vArm + centerWake) * froth * ripple * 0.92, 0.0, 0.78));
    }
  }

  if (uStormMix > 0.1) {
    surfFoam = max(surfFoam, smoothstep(0.20, 0.48, wN.y - abs(wN.x) * 0.4) * uStormMix * deepMask * 0.52);
  }
  vec2 coastDir = normalize(vec2(-sunDir.x, sunDir.y));
  highp vec2 coastTc = (logicalScreenPx(screenPx, uViewSize) + uCamPx) / uTilePx;
    float baseLand = 1.0 - smoothstep(0.40, 0.58, sampleSeaWater(coastTc + coastDir * (6.0 / uTilePx)));
    float nearLand = 1.0 - smoothstep(0.35, 0.55, sampleSeaWater(coastTc + coastDir * (10.0 / uTilePx)));
  float midLand = 1.0 - smoothstep(0.35, 0.55, sampleSeaWater(coastTc + coastDir * (24.0 / uTilePx)));
    float farLand = 1.0 - smoothstep(0.35, 0.55, sampleSeaWater(coastTc + coastDir * (42.0 / uTilePx)));
    float coastShadow = max(baseLand * 0.72, max(nearLand, max(midLand * 0.76, farLand * 0.48)));
    coastShadow *= smoothstep(0.42, 0.68, isWater);
    float cliffFoam = smoothstep(0.42, 0.46, isWater) * (1.0 - smoothstep(0.50, 0.54, isWater));
    surfFoam = max(surfFoam, cliffFoam * 0.58);
    surfFoam *= mix(1.0, 0.42, coastShadow);
    oceanAlbedo *= mix(1.0, 0.44, coastShadow);
  oceanAlbedo = mix(oceanAlbedo, vec3(0.80, 0.91, 0.91), max(surfFoam, facetCrest) * (1.0 - uNightMix * 0.45));

  vec3 skyRefl = mix(vec3(0.26, 0.56, 0.90), vec3(0.92, 0.52, 0.34), uDuskMix);
  skyRefl = mix(skyRefl, vec3(0.84, 0.62, 0.70), uDawnMix);
  skyRefl = mix(skyRefl, vec3(0.045, 0.085, 0.19), uNightMix);
  skyRefl = mix(skyRefl, vec3(0.22, 0.28, 0.36), uOvercastMix * 0.75);

  vec3 waterLightDir = normalize(vec3(sunDir.x * 0.75, 0.72, 0.42));
  vec3 waterHalf = normalize(waterLightDir + vec3(0.0, -0.35, 1.0));
  float specBase = max(dot(wN, waterHalf), 0.0);
  float sp = max(0.0, (specBase - 0.92) * 12.5);
  float sp2 = sp * sp;
  float sparkle = sp2 * sp2 * sp2 * 0.35 * (1.0 - coastShadow * 0.85);
  float waveCrest = (smoothstep(0.90, 0.992, specBase) * 0.26 * deepMask + facetCrest * 0.18) * (1.0 - coastShadow * 0.65);
  float glintScale = mix(0.85, 0.42, uNightMix) * (1.0 - 0.75 * uOvercastMix);

  float ndotl = max(dot(surfN, sunDir), 0.0);
  float f1 = 1.0 - max(dot(surfN, SEA_VIEW_DIR), 0.0);
  float fresnel = f1 * f1 * f1 * 0.42 + 0.14;
  float waterAmbOcc = mix(0.62, 1.0, sunShadow);
  vec3 waterBase = oceanAlbedo * (skyAmb * 1.50 * waterAmbOcc + sunCol * ndotl * 0.88 * sunShadow) * ao;
  vec3 waterLit = mix(waterBase, skyRefl * mix(0.72, 1.0, sunShadow) * mix(1.0, 0.56, coastShadow), fresnel * (1.0 - surfFoam * 0.7)) + sunCol * (sparkle + waveCrest) * glintScale * sunShadow;
  return mix(baseLit, waterLit, smoothstep(0.06, 0.68, isWater));
}

vec4 finishSeaFrag(vec3 lit, vec3 albedo, float cloudVal, highp vec2 worldPx) {
  float lanternPhase = uNightMix + uDuskMix * 0.52 + uDawnMix * 0.25;
  if (lanternPhase > 0.02) {
    vec2 dHero = (vUV - uHeroUv) * vec2(uViewSize.x / uViewSize.y, 1.0);
    float heroGlow = exp(-dot(dHero, dHero) * 240.0) * (uNightMix * 0.42 + uDuskMix * 0.14);
    lit += albedo * vec3(1.25, 0.84, 0.44) * heroGlow;
  }

  if (uAtmosphereLevel > 1.5 && uNightMix < 0.85 && uOvercastMix < 0.8) {
    float cornerMask = smoothstep(0.0, 0.85, vUV.y) * smoothstep(1.0, 0.1, vUV.x);
    if (cornerMask > 0.001) {
      float rayCoord = (vUV.x * 0.72 + (1.0 - vUV.y) * 0.55) * 9.0 - uTimeSec * 0.14;
      float gs = max(0.0, sin(rayCoord) * 0.5 + 0.5);
      float shafts = gs * gs * gs * cloudVal;
      lit += mix(vec3(0.42, 0.36, 0.24), vec3(0.65, 0.36, 0.16), uDuskMix) * shafts * cornerMask * (0.06 - 0.04 * uNightMix);
    }
  }

  float polarMix = smoothstep(10500.0, 16500.0, abs(worldPx.y - 20480.0));
  float horizonFog = smoothstep(0.76, 1.0, vUV.y) * (0.08 + polarMix * 0.045) * (1.0 - uNightMix * 0.55);
  vec3 fogCol = mix(vec3(0.42, 0.64, 0.86), vec3(0.76, 0.46, 0.36), uDuskMix);
  fogCol = mix(fogCol, vec3(0.74, 0.58, 0.66), uDawnMix);
  fogCol = mix(fogCol, vec3(0.56, 0.72, 0.88), polarMix * 0.38 * (1.0 - uDuskMix * 0.6));
  lit = mix(lit, fogCol, horizonFog);
  return vec4(packFinalColor(lit, vUV), 1.0);
}

void main() {
  highp vec2 screenPx = vec2(vUV.x * uViewSize.x, (1.0 - vUV.y) * uViewSize.y);
  highp vec2 tileCoord = (logicalScreenPx(screenPx, uViewSize) + uCamPx) / uTilePx;
  highp vec2 worldPx = logicalScreenPx(screenPx, uViewSize) + uWorldOriginPx;
  highp float mip = uSeaMip;
  highp vec2 padHalf = uSeaPadHalf;

  ivec2 mMax = ivec2(uMapSize) - 1;
  ivec2 mcSelf = clamp(ivec2(floor(tileCoord)), ivec2(0), mMax);
  uint tileId = texelFetch(uMapTex, mcSelf, 0).r;

  bool skipNeighborBlend = false;
  if (isUniformSeaTile(tileId)) {
    highp vec2 cf = fract(tileCoord);
    int sx = cf.x < 0.19 ? -1 : (cf.x > 0.81 ? 1 : 0);
    int sy = cf.y < 0.19 ? -1 : (cf.y > 0.81 ? 1 : 0);
    if (sx == 0 && sy == 0) {
      skipNeighborBlend = true;
    } else {
      bool sameAll = true;
      if (sx != 0 && texelFetch(uMapTex, clamp(mcSelf + ivec2(sx, 0), ivec2(0), mMax), 0).r != tileId) sameAll = false;
      if (sameAll && sy != 0 && texelFetch(uMapTex, clamp(mcSelf + ivec2(0, sy), ivec2(0), mMax), 0).r != tileId) sameAll = false;
      if (sameAll && sx != 0 && sy != 0 && texelFetch(uMapTex, clamp(mcSelf + ivec2(sx, sy), ivec2(0), mMax), 0).r != tileId) sameAll = false;
      skipNeighborBlend = sameAll;
    }
  }

  vec3 sunDir = calcSunDir();
  vec3 sunCol = calcSunCol();
  vec3 skyAmb = calcSkyAmb();

  float cloudVal = 0.5;
  float cloudShadow = 1.0;
  if (uAtmosphereLevel > 0.5 && uOvercastMix < 0.78 && uNightMix < 0.85) {
    vec2 cn = texture(uNoiseTex, vec2(worldPx.x * (18.0 / 69120.0) + uTimeSec * 0.004, worldPx.y * (1.0 / 3840.0) + uTimeSec * 0.0018)).rg;
    cloudVal = cn.r;
    float cNoise = cn.r * 0.65 + cn.g * 0.35;
    cloudShadow = 1.0 - smoothstep(0.54, 0.82, cNoise) * 0.28 * (1.0 - uOvercastMix) * (1.0 - uNightMix);
  }

  if (tileId == 0x00u && skipNeighborBlend) {
    bool noShadow = uShadowLevel <= 0.5 || uOvercastMix >= 0.85;
    if (!noShadow) {
      vec2 sdir = vec2(sunDir.x, -sunDir.y);
      float stepTiles = 0.62 / uTilePx;
      ivec2 mc2 = clamp(ivec2(floor(tileCoord + sdir * (18.0 * stepTiles))), ivec2(0), mMax);
      if (mc2 == mcSelf) {
        noShadow = true;
      } else {
        uint t2 = texelFetch(uMapTex, mc2, 0).r;
        ivec2 mc1 = clamp(ivec2(floor(tileCoord + sdir * (9.0 * stepTiles))), ivec2(0), mMax);
        uint t1 = texelFetch(uMapTex, mc1, 0).r;
        noShadow = (t1 == 0x00u && t2 == 0x00u);
      }
    }
    if (noShadow) {
      vec3 openAlb = gammaApprox(SEA_TILE0_ALB, 0.16);
      vec3 litOpen = shadeOceanSurface(openAlb, vec3(0.0, 0.0, 1.0), 1.0, cloudShadow, 1.0, sunDir, sunCol, skyAmb, worldPx, screenPx, vec3(0.0));
      fragColor = finishSeaFrag(litOpen, openAlb, cloudVal, worldPx);
      return;
    }
  }

  vec4 alb, nrm, mat;
  if (tileId == 0x00u) {
    alb = vec4(SEA_TILE0_ALB, 1.0);
    nrm = vec4(0.5, 0.5, 1.0, 0.0);
    mat = vec4(1.0, 0.0, 0.08, 1.0);
  } else {
    highp vec2 selfUV = tileAtlasUV(tileId, tileCoord, padHalf);
    alb = textureLod(uAlbTex, selfUV, mip);
    nrm = textureLod(uNrmTex, selfUV, mip);
    mat = textureLod(uMatTex, selfUV, mip);
  }

  bool selfProtected = isHazardTile(tileId) || (isSeaArchTile(tileId) && mat.b > 0.85);
  if (selfProtected) skipNeighborBlend = false;

  if (!skipNeighborBlend && !selfProtected) {
    highp vec2 wTile = worldPx / uTilePx;
    float wobble = sin(wTile.x * (TAU * 1478.0 / 2160.0) + wTile.y * 2.9) * 0.024
                 + cos(wTile.x * (TAU * 722.0 / 2160.0) - wTile.y * 4.7) * 0.020;
    float rd = (0.14 + wobble) * 0.85;

    float wSelf = 0.90;
    float wSum = wSelf;
    float wWater = mat.r * wSelf;
    vec3 watAlbAcc = (mat.r > 0.5) ? alb.rgb * wSelf : vec3(0.0);
    float watCnt = (mat.r > 0.5) ? wSelf : 0.0;
    vec3 lndAlbAcc = (mat.r <= 0.5) ? alb.rgb * wSelf : vec3(0.0);
    float biomeAcc = (mat.r <= 0.5) ? mat.b * wSelf : 0.0;
    float lndCnt = (mat.r <= 0.5) ? wSelf : 0.0;
    float elevAcc = (mat.r <= 0.5) ? nrm.a * wSelf : 0.0;

    for (int i = 0; i < 4; i++) {
      vec2 off = vec2((i & 1) == 0 ? -rd : rd, i < 2 ? -rd : rd);
      highp vec2 ntc = tileCoord + off;
      uint ntid = texelFetch(uMapTex, clamp(ivec2(floor(ntc)), ivec2(0), mMax), 0).r;
      if (isHazardTile(ntid)) continue;
      if (ntid == 0x00u) {
        wSum += 1.0;
        wWater += 1.0;
        watAlbAcc += SEA_TILE0_ALB;
        watCnt += 1.0;
      } else {
        highp vec2 nUV = tileAtlasUV(ntid, ntc, padHalf);
        vec3 na = textureLod(uAlbTex, nUV, mip).rgb;
        vec4 nm = textureLod(uMatTex, nUV, mip);
        bool nArchStruct = isSeaArchTile(ntid) && (nm.b > 0.85);
        wSum += 1.0;
        if (nArchStruct) {
          lndAlbAcc += vec3(0.173, 0.447, 0.243);
          biomeAcc += 0.25;
          lndCnt += 1.0;
          elevAcc += 0.14;
        } else {
          wWater += nm.r;
          if (nm.r > 0.5) {
            watAlbAcc += na;
            watCnt += 1.0;
          } else {
            lndAlbAcc += na;
            biomeAcc += nm.b;
            elevAcc += 0.14;
            lndCnt += 1.0;
          }
        }
      }
    }
    if (wSum > 0.0) {
      float sw = wWater / wSum;
      if (watCnt > 0.001 && lndCnt > 0.001) {
        float waterBlend = smoothstep(0.22, 0.58, sw);
        alb.rgb = mix(lndAlbAcc / lndCnt, watAlbAcc / watCnt, waterBlend);
        mat.b = mix(biomeAcc / lndCnt, 0.08, waterBlend);
        nrm.a = mix(elevAcc / lndCnt, 0.06, waterBlend);
        mat.r = smoothstep(0.18, 0.68, sw);
      } else {
        if (mat.r < 0.35 && lndCnt > 0.0) {
          float nbBiome = biomeAcc / lndCnt;
          if (abs(nbBiome - mat.b) > 0.06) {
            alb.rgb = mix(alb.rgb, lndAlbAcc / lndCnt, 0.45);
            mat.b = mix(mat.b, nbBiome, 0.45);
          }
        }
        mat.r = sw;
      }
    }
  }

  vec3 N = normalize(nrm.rgb * 2.0 - 1.0);
  float isWater = mat.r;
  float specStr = mat.b;
  vec3 albedo = gammaApprox(max(alb.rgb, vec3(0.001)), specStr > 0.88 ? 0.04 : 0.16);

  float sunShadow = 1.0;
  float ao = 1.0;
  if (uShadowLevel > 0.5 && nrm.a < 0.36 && uOvercastMix < 0.85) {
    vec2 sdir = vec2(sunDir.x, -sunDir.y);
    float stepTiles = 0.62 / uTilePx;
    ivec2 mc1 = clamp(ivec2(floor(tileCoord + sdir * (9.0 * stepTiles))), ivec2(0), mMax);
    ivec2 mc2 = clamp(ivec2(floor(tileCoord + sdir * (18.0 * stepTiles))), ivec2(0), mMax);
    uint t0 = tileId;
    uint t1 = texelFetch(uMapTex, mc1, 0).r;
    uint t2 = texelFetch(uMapTex, mc2, 0).r;
    bool allOcean = (t0 == 0x00u && t1 == 0x00u && t2 == 0x00u);
    bool allFlatLand = (!allOcean && isUniformSeaTile(t0) && t0 != 0x00u && isUniformSeaTile(t1) && t1 != 0x00u && isUniformSeaTile(t2) && t2 != 0x00u);
    if (!allOcean && !allFlatLand) {
      bool highShadow = uShadowLevel > 1.5;
      bool hasTall = isTallSeaTile(t0) || isTallSeaTile(t1) || isTallSeaTile(t2);
      float maxHit = 0.0;
      if (!hasTall) {
        for (int s = 0; s < 2; s++) {
          float fs = (s == 0) ? 1.5 : 3.0;
          float sh = sampleSeaHeight(tileCoord + sdir * (fs * stepTiles), padHalf, mip);
          float needed = nrm.a + fs * 0.036;
          maxHit = max(maxHit, smoothstep(needed, needed + 0.13, sh) * 0.92);
        }
      } else {
        int maxSteps = highShadow ? 6 : 4;
        for (int s = 0; s < 6; s++) {
          if (s >= maxSteps) break;
          float fs = highShadow
            ? (s == 0 ? 1.5 : s == 1 ? 3.0 : s == 2 ? 5.5 : s == 3 ? 8.5 : s == 4 ? 12.0 : 16.0)
            : (s == 0 ? 2.5 : s == 1 ? 6.5 : s == 2 ? 11.5 : 16.0);
          float sh = sampleSeaHeight(tileCoord + sdir * (fs * stepTiles), padHalf, mip);
          float needed = nrm.a + fs * 0.036;
          float occ = smoothstep(needed, needed + 0.13, sh);
          float atten = smoothstep(23.0, 9.0, fs);
          maxHit = max(maxHit, occ * atten * 0.92);
          if (maxHit > 0.90) break;
        }
      }
      sunShadow = clamp(1.0 - maxHit * mix(1.0, 0.40, uOvercastMix), 0.54, 1.0);

      if (highShadow && nrm.a < 0.30) {
        float aoRad = 4.5 / uTilePx;
        float occ = 0.0;
        occ += max(0.0, sampleSeaHeight(tileCoord + vec2( aoRad, 0.0), padHalf, mip) - nrm.a);
        occ += max(0.0, sampleSeaHeight(tileCoord + vec2(0.0, -aoRad), padHalf, mip) - nrm.a);
        ao = clamp(1.0 - occ * 0.52, 0.72, 1.0);
      }
    }
  }
  sunShadow *= cloudShadow;

  if (uSimpleWater < 0.5 && isWater < 0.45 && specStr > 0.14 && specStr < 0.88) {
    float forestW = 1.0 - smoothstep(0.28, 0.50, specStr);
    float duneW = smoothstep(0.38, 0.58, specStr) * (1.0 - smoothstep(0.66, 0.76, specStr));
    if (forestW > 0.02) {
      highp float fx = fract(worldPx.x / 69120.0);
      vec4 fTex = texture(uNoiseTex, vec2(fx * 140.0, worldPx.y * 0.0020));
      vec2 gradT = (fTex.ba - 0.5) * 0.26 * forestW;
      N = normalize(N + vec3(-gradT.x, -gradT.y, 0.0));
      vec3 procForest = mix(vec3(0.14, 0.32, 0.14), vec3(0.32, 0.54, 0.22), fTex.r);
      float isGreenish = smoothstep(-0.02, 0.05, alb.g - alb.r * 0.88);
      albedo = mix(albedo, procForest, isGreenish * 0.20 * forestW * (1.0 - isWater));
    }
    if (duneW > 0.02) {
      highp float fx = fract(worldPx.x / 69120.0);
      vec4 wTex = texture(uNoiseTex, vec2(fx * 64.0, worldPx.y * 0.0011));
      vec2 duneGrad = (wTex.ba - 0.5) * 0.28 * duneW;
      N = normalize(N + vec3(-duneGrad.x, -duneGrad.y, 0.0));
      vec3 procDune = mix(vec3(0.56, 0.42, 0.25), vec3(0.78, 0.64, 0.41), smoothstep(0.25, 0.82, wTex.r));
      albedo = mix(albedo, procDune, 0.18 * duneW * (1.0 - isWater));
    }
  }

  if (isWater < 0.45 && specStr < 0.88) {
    vec2 landFacet = planarFacet(worldPx, 52.0);
    float green = smoothstep(-0.02, 0.06, albedo.g - albedo.r * 0.88);
    float facetTone = (landFacet.x - 0.5) * mix(0.10, 0.22, green) + landFacet.y * 0.045;
    vec3 facetTint = vec3(1.0 + facetTone * 0.12, 1.0 + facetTone * 0.02, 1.0 - facetTone * 0.10);
    albedo *= (vec3(1.0 + facetTone) * facetTint) * (1.0 - isWater) + vec3(isWater);
  }

  if (isWater > 0.04 && isWater < 0.50 && specStr < 0.88) {
    highp vec2 coastTc = (logicalScreenPx(screenPx, uViewSize) + uCamPx) / uTilePx;
    float coastStep = 6.0 / uTilePx;
    vec2 g = vec2(
      sampleSeaWater(coastTc + vec2(coastStep, 0.0)) - sampleSeaWater(coastTc - vec2(coastStep, 0.0)),
      sampleSeaWater(coastTc + vec2(0.0, coastStep)) - sampleSeaWater(coastTc - vec2(0.0, coastStep))
    );
    vec2 shoreGrad = length(g) > 1e-4 ? g / length(g) : vec2(0.0);
    float cliffMask = smoothstep(0.04, 0.22, isWater) * (1.0 - smoothstep(0.32, 0.50, isWater));
    vec2 landFacet = planarFacet(worldPx, 52.0);
    float sunFace = clamp(dot(shoreGrad, sunDir.xy) * 0.5 + 0.5, 0.0, 1.0);
    vec3 cliffRock = mix(vec3(0.365, 0.290, 0.208), vec3(0.788, 0.682, 0.494), sunFace);
    cliffRock *= 0.82 + landFacet.x * 0.30 + landFacet.y * 0.08;
    albedo = mix(albedo, cliffRock, cliffMask * 0.88);
    N = normalize(N + vec3(shoreGrad * cliffMask * 0.68, 0.0));
  }

  vec3 lit = vec3(0.0);
  if (isWater < 0.96) {
    float ndotlS = max(dot(N, sunDir), 0.0);
    float r1 = 1.0 - max(dot(N, SEA_VIEW_DIR), 0.0);
    float rimS = r1 * r1 * (0.14 + 0.18 * uDuskMix + 0.12 * uDawnMix);
    vec3 halfVecS = normalize(sunDir + SEA_VIEW_DIR);
    float matSpec = specStr > 0.88 ? 0.10 : specStr;
    float sh = max(dot(N, halfVecS), 0.0);
    float sh2 = sh * sh;
    float sh4 = sh2 * sh2;
    float spec = sh4 * sh4 * mix(sh4, sh4 * sh4 * sh4, matSpec) * matSpec * 0.45;
    vec3 direct = sunCol * (ndotlS * 0.95 + spec) * sunShadow;
    float ambShadow = mix(0.66, 1.0, sunShadow);
    vec3 groundBounce = vec3(0.08, 0.06, 0.04) * (1.0 - uNightMix * 0.88);
    vec3 ambient = skyAmb * (0.78 + 0.22 * N.z) * ao * ambShadow + groundBounce * max(0.0, -N.y) * ao * ambShadow;
    lit = albedo * (ambient + direct) + sunCol * rimS * sunShadow;
  }

  if (isWater > 0.04) {
    lit = shadeOceanSurface(albedo, N, isWater, sunShadow, ao, sunDir, sunCol, skyAmb, worldPx, screenPx, lit);
  }

  fragColor = finishSeaFrag(lit, albedo, cloudVal, worldPx);
}`;

// 1-Pass 港内地面与港湾水面全屏前向渲染
export const FS_PORT_GROUND_FORWARD = `#version 300 es
precision mediump float;
precision highp int;
precision highp usampler2D;
in highp vec2 vUV;

uniform usampler2D uGroundMapTex;
uniform sampler2D uGroundAtlas;
uniform sampler2D uGroundNrmTex;
uniform sampler2D uNoiseTex;
uniform sampler2D uShadowTex;
uniform float uUseShadowTex;
uniform highp vec2 uViewSize;
uniform highp vec2 uCamPx;
uniform highp vec2 uMapSize;
uniform highp float uTilePx;
uniform float uPortStyle;
uniform float uSnowFactor;
uniform highp float uTimeSec;
uniform float uAtmosphereLevel;
uniform float uSimpleWater;
${GLSL_ENV_UNIFORMS}
out vec4 fragColor;

${GLSL_ENV_HELPERS}

highp float hash21(highp vec2 p) {
  highp vec3 p3 = fract(vec3(p.xyx) * 0.1031);
  p3 += dot(p3, p3.yzx + 33.33);
  return fract((p3.x + p3.y) * p3.z);
}

void evalProcHarborWater(highp vec2 tc, out vec3 alb, out vec3 nrm) {
  vec2 facet = planarFacet(tc * uTilePx, 56.0);
  alb = mix(vec3(0.185, 0.310, 0.375), vec3(0.285, 0.430, 0.495), facet.x);
  alb += vec3(0.004, 0.010, 0.012) * facet.y;
  if (uSnowFactor > 0.01) alb = mix(alb, vec3(0.26, 0.38, 0.44), uSnowFactor * 0.55);
  nrm = vec3(0.5, 0.5, 1.0);
}

vec3 evalWaveNormal(highp vec2 worldPx, highp float t) {
  highp vec2 uv1 = worldPx * (1.0 / 224.0) + vec2(t * 0.014, t * 0.009);
  highp vec2 uv2 = worldPx * (1.0 / 120.0) + vec2(-t * 0.017, t * 0.020);
  vec2 g1 = texture(uNoiseTex, uv1).ba - 0.5;
  vec2 g2 = texture(uNoiseTex, uv2).ba - 0.5;
  float p1 = fract(worldPx.x * (0.060 * INV_TAU) + worldPx.y * (0.020 * INV_TAU) + fract(t * 0.16)) * TAU;
  float p2 = fract(worldPx.x * (-0.036 * INV_TAU) + worldPx.y * (0.052 * INV_TAU) - fract(t * 0.19)) * TAU;
  vec2 grad = g1 * 0.18 + g2 * 0.11 + vec2(cos(p1) * 0.026 - cos(p2) * 0.020, cos(p1) * 0.010 + cos(p2) * 0.024);
  return normalize(vec3(-grad.x, -grad.y, 1.0));
}

vec3 evalWaveNormalSimple(highp vec2 worldPx, highp float t) {
  float p1 = fract(worldPx.x * (0.060 * INV_TAU) + worldPx.y * (0.020 * INV_TAU) + fract(t * 0.16)) * TAU;
  float p2 = fract(worldPx.x * (-0.036 * INV_TAU) + worldPx.y * (0.052 * INV_TAU) - fract(t * 0.19)) * TAU;
  float gx = cos(p1) * 0.030 - cos(p2) * 0.022;
  float gy = cos(p1) * 0.012 + cos(p2) * 0.028;
  return normalize(vec3(-gx * 0.90, -gy * 0.90, 1.0));
}

void main() {
  highp vec2 screenPx = vec2(vUV.x * uViewSize.x, (1.0 - vUV.y) * uViewSize.y);
  highp vec2 worldPx = logicalScreenPx(screenPx, uViewSize) + uCamPx;
  highp vec2 tileCoord = worldPx / uTilePx;

  vec2 gp = tileCoord - 0.5;
  ivec2 gi0 = ivec2(floor(gp));
  vec2 gf = fract(gp);
  float wx[4], wy[4];
  for (int k = 0; k < 4; k++) {
    float fk = float(k - 1);
    wx[k] = smoothstep(2.0, 0.0, abs(fk - gf.x));
    wy[k] = smoothstep(2.0, 0.0, abs(fk - gf.y));
  }
  float wW = 0.0, wG = 0.0, wS = 0.0, wR = 0.0, wTot = 0.0;
  for (int dy = 0; dy < 4; dy++) {
    float wyv = wy[dy];
    int my = clamp(gi0.y + dy - 1, 0, int(uMapSize.y) - 1);
    for (int dx = 0; dx < 4; dx++) {
      float gw = wx[dx] * wyv;
      int mx = clamp(gi0.x + dx - 1, 0, int(uMapSize.x) - 1);
      uint g = texelFetch(uGroundMapTex, ivec2(mx, my), 0).r;
      wTot += gw;
      if (g == 0u) wW += gw;
      else if (g == 1u) wG += gw;
      else if (g == 2u) wS += gw;
      else wR += gw;
    }
  }
  wW /= wTot;

  vec3 baseCol;
  vec3 nrmEnc;
  float isWater = 0.0;
  float specStr = 0.08;

  if (wW < 0.992) {
    float landSum = max(0.001, (wG + wS + wR));
    float nG = wG / landSum;
    float nS = wS / landSum;
    float nR = wR / landSum;

    float edgeNoise = sin(tileCoord.x * 6.5 + cos(tileCoord.y * 5.9) * 1.6) * 0.09
                    + sin(tileCoord.x * 16.3 - tileCoord.y * 14.9) * 0.05;
    float rSharpen = smoothstep(0.34, 0.64, nR + edgeNoise * 0.35);
    float gsSum = max(0.001, nG + nS);
    float gVsS = smoothstep(0.18, 0.82, (nG / gsSum) + edgeNoise * 1.15);

    bool needCobble = rSharpen > 0.001;
    bool needGS = rSharpen < 0.999;
    bool needGrass = needGS && gVsS > 0.001;
    bool needSand = needGS && gVsS < 0.999;

    highp vec2 tcLand = tileCoord / 4.2;
    vec2 gdx = dFdx(tcLand) * 0.5;
    vec2 gdy = dFdy(tcLand) * 0.5;
    highp vec2 pLocal = clamp(fract(tcLand) * 0.5, vec2(0.008), vec2(0.492));

    highp vec2 tcLand2 = vec2(tileCoord.x * 0.8 + tileCoord.y * 0.6, -tileCoord.x * 0.6 + tileCoord.y * 0.8) / 5.7 + vec2(0.37, 0.71);
    vec2 gdx2 = dFdx(tcLand2) * 0.5;
    vec2 gdy2 = dFdy(tcLand2) * 0.5;
    highp vec2 pLocal2 = clamp(fract(tcLand2) * 0.5, vec2(0.008), vec2(0.492));

    vec3 cGrass = vec3(0.0), nGrass = vec3(0.5, 0.5, 1.0);
    if (needGrass) {
      vec2 qGrass = (uPortStyle < 1.5) ? vec2(0.0, 0.0) : vec2(0.5, 0.0);
      cGrass = mix(
        textureGrad(uGroundAtlas, qGrass + pLocal, gdx, gdy).rgb,
        textureGrad(uGroundAtlas, qGrass + pLocal2, gdx2, gdy2).rgb,
        0.42
      );
      cGrass *= 1.0 + sin(tileCoord.x * 0.55 + tileCoord.y * 0.42) * cos(tileCoord.x * 0.27 - tileCoord.y * 0.61) * 0.045;
      if (uPortStyle < 0.5) cGrass *= vec3(1.03, 1.01, 0.93);
      else if (abs(uPortStyle - 1.0) < 0.4) cGrass *= vec3(0.92, 1.01, 1.04);
      else if (abs(uPortStyle - 2.0) < 0.4) cGrass *= vec3(1.06, 0.99, 0.88);
      else if (abs(uPortStyle - 3.0) < 0.4 || abs(uPortStyle - 4.0) < 0.4) cGrass *= vec3(0.97, 1.06, 0.92);
      else if (abs(uPortStyle - 5.0) < 0.4) cGrass *= vec3(0.95, 1.03, 0.98);
      if (uSnowFactor > 0.01) {
        float drift = texture(uNoiseTex, tileCoord * 0.018).r * 0.65
                    + texture(uNoiseTex, tileCoord * 0.047 + vec2(0.31, 0.17)).r * 0.35;
        vec3 snow = mix(vec3(0.64, 0.76, 0.86), vec3(0.88, 0.92, 0.95), smoothstep(0.25, 0.78, drift));
        cGrass = mix(cGrass, snow, uSnowFactor);
      }
      nGrass = textureGrad(uGroundNrmTex, qGrass + pLocal, gdx, gdy).rgb;
    }

    highp vec2 tcCobble = tileCoord / 2.35;
    vec2 gcdx = dFdx(tcCobble) * 0.5;
    vec2 gcdy = dFdy(tcCobble) * 0.5;
    vec3 cCobble = vec3(0.0), nCobble = vec3(0.5, 0.5, 1.0);
    if (needCobble) {
      highp vec2 pCobble = clamp(fract(tcCobble) * 0.5, vec2(0.008), vec2(0.492));
      highp vec2 pMacro = clamp(fract(tileCoord * 0.11 + vec2(0.31, 0.67)) * 0.5, vec2(0.008), vec2(0.492));
      vec2 qCobble = vec2(0.0, 0.5);
      cCobble = textureGrad(uGroundAtlas, qCobble + pCobble, gcdx, gcdy).rgb;
      vec3 cCobbleM = textureGrad(uGroundAtlas, qCobble + pMacro, gdx * 0.4, gdy * 0.4).rgb;
      cCobble *= (0.94 + 0.12 * dot(cCobbleM, vec3(0.333)));
      if (abs(uPortStyle - 1.0) < 0.4 || abs(uPortStyle - 4.0) < 0.4 || abs(uPortStyle - 5.0) < 0.4) {
        cCobble *= vec3(0.84, 0.87, 0.93);
      }
      if (uSnowFactor > 0.01) cCobble = mix(cCobble, vec3(0.82, 0.87, 0.92), uSnowFactor * 0.48);
      nCobble = textureGrad(uGroundNrmTex, qCobble + pCobble, gcdx, gcdy).rgb;
    }

    vec3 cSand = vec3(0.0), nSand = vec3(0.5, 0.5, 1.0);
    if (needSand) {
      vec2 qSand = vec2(0.5, 0.5);
      cSand = mix(
        textureGrad(uGroundAtlas, qSand + pLocal, gdx, gdy).rgb,
        textureGrad(uGroundAtlas, qSand + pLocal2, gdx2, gdy2).rgb,
        0.38
      );
      if (abs(uPortStyle - 1.0) < 0.4) cSand *= vec3(0.95, 0.97, 1.01);
      else if (uPortStyle < 0.5 || abs(uPortStyle - 2.0) < 0.4) cSand *= vec3(1.04, 0.99, 0.91);
      if (uSnowFactor > 0.01) {
        float frost = texture(uNoiseTex, tileCoord * 0.035 + vec2(0.19, 0.43)).r;
        cSand = mix(cSand, vec3(0.75, 0.84, 0.90) * (0.94 + frost * 0.10), uSnowFactor);
      }
      nSand = textureGrad(uGroundNrmTex, qSand + pLocal, gdx, gdy).rgb;
    }

    vec3 baseGS = mix(cSand, cGrass, gVsS);
    vec3 nrmGS = mix(nSand, nGrass, gVsS);
    float roadCrease = 1.0 - smoothstep(0.0, 0.25, abs(rSharpen - 0.5)) * 0.12 * step(0.02, rSharpen) * step(rSharpen, 0.98);
    vec3 landCol = mix(baseGS, cCobble, rSharpen) * roadCrease;
    vec3 landNrm = normalize(mix(nrmGS, nCobble, rSharpen) * 2.0 - 1.0) * 0.5 + 0.5;
    float landSpec = mix(mix(0.09, 0.04, gVsS), 0.18, rSharpen);

    if (wW > 0.008) {
      vec3 wAlb, wNrmEnc;
      evalProcHarborWater(tileCoord, wAlb, wNrmEnc);
      float coastNoise = sin(tileCoord.x * 3.1 + cos(tileCoord.y * 2.7)) * 0.08
                       + cos(tileCoord.x * 7.3 - tileCoord.y * 6.9) * 0.04;
      bool isQuayWall = (rSharpen > 0.58);
      float shoreMix = isQuayWall
        ? smoothstep(0.42, 0.58, wW + coastNoise * 0.25)
        : smoothstep(0.18, 0.82, wW + coastNoise);
      float wallLip = isQuayWall ? (1.0 - smoothstep(0.0, 0.14, abs(wW - 0.50)) * 0.24) : 1.0;
      baseCol = mix(landCol * wallLip, wAlb, shoreMix);
      if (uSnowFactor > 0.01 && !isQuayWall) {
        float iceEdge = smoothstep(0.20, 0.43, wW) * (1.0 - smoothstep(0.48, 0.78, wW));
        baseCol = mix(baseCol, vec3(0.72, 0.84, 0.89), iceEdge * uSnowFactor * 0.28);
      }
      nrmEnc = mix(landNrm, wNrmEnc, shoreMix);
      isWater = shoreMix;
      specStr = mix(landSpec, 0.08, shoreMix);
    } else {
      baseCol = landCol;
      nrmEnc = landNrm;
      specStr = landSpec;
    }
  } else {
    evalProcHarborWater(tileCoord, baseCol, nrmEnc);
    isWater = 1.0;
  }

  vec3 N = normalize(nrmEnc * 2.0 - 1.0);
  vec3 sunDir = calcSunDir();
  vec3 sunCol = calcSunCol();
  vec3 skyAmb = calcSkyAmb();
  vec3 viewDir = normalize(vec3(0.0, -0.25, 1.0));
  vec3 albedo = pow(max(baseCol, vec3(0.001)), vec3(1.18));

  if (isWater < 0.96) {
    vec2 groundFacet = planarFacet(worldPx, 48.0);
    float grassFacet = 1.0 + (groundFacet.x - 0.5) * 0.18 + groundFacet.y * 0.035;
    float stoneFacet = 1.0 + (groundFacet.x - 0.5) * 0.11 - groundFacet.y * 0.025;
    float grassWeight = (1.0 - smoothstep(0.055, 0.11, specStr)) * (1.0 - isWater);
    albedo *= mix(1.0, mix(stoneFacet, grassFacet, grassWeight), 1.0 - isWater);
  }

  if (uSimpleWater < 0.5 && isWater < 0.30) {
    if (specStr >= 0.135) {
      vec2 slabSize = vec2(56.0, 38.0);
      float rowId = floor(worldPx.y / slabSize.y);
      vec2 cellUv = vec2(mod(worldPx.x + mod(rowId, 2.0) * slabSize.x * 0.5, slabSize.x) / slabSize.x, mod(worldPx.y, slabSize.y) / slabSize.y);
      float colId = floor((worldPx.x + mod(rowId, 2.0) * slabSize.x * 0.5) / slabSize.x);
      float slabRnd = hash21(vec2(colId, rowId));
      float dEdge = min(min(cellUv.x, 1.0 - cellUv.x) * slabSize.x, min(cellUv.y, 1.0 - cellUv.y) * slabSize.y);
      float mortar = 1.0 - smoothstep(0.6, 2.2, dEdge);
      vec2 bevelDir = vec2(
        cellUv.x < 0.12 ? -1.0 : (cellUv.x > 0.88 ? 1.0 : 0.0),
        cellUv.y < 0.16 ? 1.0 : (cellUv.y > 0.84 ? -1.0 : 0.0)
      );
      N = normalize(N + vec3(bevelDir * (1.0 - mortar) * 0.03, 0.0));
      vec3 stoneCol = albedo * mix(vec3(0.985, 0.980, 0.970), vec3(1.015, 1.012, 1.000), slabRnd);
      albedo = mix(albedo, stoneCol * (1.0 - mortar * 0.025), 0.18);
    } else if (specStr < 0.065) {
      float isGreenLawn = smoothstep(0.015, 0.085, baseCol.g - baseCol.r * 0.96);
      if (isGreenLawn > 0.02) {
        vec2 nGrass = texture(uNoiseTex, worldPx * 0.0045).rg;
        float glade = smoothstep(0.28, 0.72, texture(uNoiseTex, worldPx * 0.0009).r);
        float grassShade = mix(0.84, 1.12, clamp(nGrass.r * 0.52 + nGrass.g * 0.32 + glade * 0.28, 0.0, 1.0));
        albedo = mix(albedo, albedo * grassShade * vec3(0.95, 1.02, 0.90), isGreenLawn * 0.78);
      }
    } else {
      vec2 nSand = texture(uNoiseTex, worldPx * vec2(0.0028, 0.0068)).rg;
      albedo = mix(albedo, albedo * mix(0.94, 1.05, nSand.r * 0.68 + nSand.g * 0.32), 0.45);
    }
  }

  vec2 shAo = uUseShadowTex > 0.5 ? texture(uShadowTex, vUV).rg : vec2(1.0);
  float sunShadow = shAo.r;
  float ao = shAo.g;
  float ambShadow = mix(0.66, 1.0, sunShadow);

  vec3 lit = vec3(0.0);
  if (isWater < 0.96) {
    float ndotlS = max(dot(N, sunDir), 0.0);
    float rimS = pow(1.0 - max(dot(N, viewDir), 0.0), 2.2) * (0.14 + 0.18 * uDuskMix + 0.12 * uDawnMix);
    vec3 halfVecS = normalize(sunDir + viewDir);
    float spec = pow(max(dot(N, halfVecS), 0.0), mix(12.0, 44.0, specStr)) * specStr * 0.45;
    vec3 direct = sunCol * (ndotlS * 0.95 + spec) * sunShadow;
    vec3 groundBounce = vec3(0.08, 0.06, 0.04) * (1.0 - uNightMix * 0.88);
    vec3 ambient = skyAmb * (0.78 + 0.22 * N.z) * ao * ambShadow + groundBounce * max(0.0, -N.y) * ao * ambShadow;
    lit = albedo * (ambient + direct) + sunCol * rimS * sunShadow;
  }

  if (isWater > 0.04) {
    vec3 wN = uSimpleWater > 0.5 ? evalWaveNormalSimple(worldPx, uTimeSec) : evalWaveNormal(worldPx, uTimeSec);
    vec3 surfN = normalize(mix(N, wN, 0.92));
    float deepMask = smoothstep(0.45, 0.95, isWater);
    vec2 facet = planarFacet(worldPx, 56.0);
    vec3 oceanAlbedo = mix(albedo, mix(vec3(0.031, 0.188, 0.267), vec3(0.067, 0.310, 0.404), facet.x), deepMask * 0.92);
    if (isWater < 0.86) {
      float wJitter = 0.0;
      if (uSimpleWater < 0.5) {
        vec2 jv = texture(uNoiseTex, worldPx * 0.0035).rg;
        wJitter = jv.r * 0.65 + jv.g * 0.35;
      }
      float shoreLine = smoothstep(0.14, 0.22, isWater) * (1.0 - smoothstep(0.27, 0.37, isWater));
      float surfFoam = shoreLine * (0.64 + 0.12 * wJitter);
      float shelfTint = smoothstep(0.04, 0.36, isWater) * (1.0 - smoothstep(0.38, 0.82, isWater));
      oceanAlbedo = mix(oceanAlbedo, vec3(0.28, 0.45, 0.49), shelfTint * 0.58);
      oceanAlbedo = mix(oceanAlbedo, vec3(0.80, 0.91, 0.91), max(surfFoam, facet.y * step(0.82, facet.x) * 0.055 * deepMask) * (1.0 - uNightMix * 0.45));
    }

    vec3 skyRefl = mix(vec3(0.26, 0.56, 0.90), vec3(0.92, 0.52, 0.34), uDuskMix);
    skyRefl = mix(skyRefl, vec3(0.84, 0.62, 0.70), uDawnMix);
    skyRefl = mix(skyRefl, vec3(0.045, 0.085, 0.19), uNightMix);
    skyRefl = mix(skyRefl, vec3(0.22, 0.28, 0.36), uOvercastMix * 0.75);

    vec3 waterLightDir = normalize(vec3(sunDir.x * 0.75, 0.72, 0.42));
    vec3 waterHalf = normalize(waterLightDir + vec3(0.0, -0.35, 1.0));
    float specBase = max(dot(wN, waterHalf), 0.0);
    float sparkle = pow(specBase, 220.0) * 0.35;
    float waveCrest = facet.y * step(0.82, facet.x) * 0.012;
    float glintScale = mix(0.85, 0.42, uNightMix) * (1.0 - 0.75 * uOvercastMix);

    float ndotl = max(dot(surfN, sunDir), 0.0);
    float fresnel = pow(1.0 - max(dot(surfN, viewDir), 0.0), 2.6) * 0.42 + 0.14;
    float waterAmbOcc = mix(0.62, 1.0, sunShadow);
    vec3 waterBase = oceanAlbedo * (skyAmb * 1.25 * waterAmbOcc + sunCol * ndotl * 0.68 * sunShadow) * ao;
    vec3 waterLit = mix(waterBase, skyRefl * mix(0.72, 1.0, sunShadow), fresnel) + sunCol * (sparkle + waveCrest) * glintScale * sunShadow;
    lit = mix(lit, waterLit, smoothstep(0.06, 0.68, isWater));
  }

  float lanternPhase = uNightMix + uDuskMix * 0.52 + uDawnMix * 0.25;
  if (lanternPhase > 0.02) {
    vec2 dHero = (vUV - uHeroUv) * vec2(uViewSize.x / uViewSize.y, 1.0);
    float heroGlow = exp(-dot(dHero, dHero) * 32.0) * (uNightMix * 0.92 + uDuskMix * 0.25);
    lit += albedo * vec3(1.25, 0.84, 0.44) * heroGlow;
  }

  if (uAtmosphereLevel > 1.5 && uNightMix < 0.85 && uOvercastMix < 0.8) {
    float cornerMask = smoothstep(0.0, 0.85, vUV.y) * smoothstep(1.0, 0.1, vUV.x);
    if (cornerMask > 0.001) {
      float rayCoord = (vUV.x * 0.72 + (1.0 - vUV.y) * 0.55) * 9.0 - uTimeSec * 0.14;
      float shafts = pow(max(0.0, sin(rayCoord) * 0.5 + 0.5), 3.0) * texture(uNoiseTex, vec2(rayCoord * 0.05, uTimeSec * 0.01)).r;
      lit += mix(vec3(0.42, 0.36, 0.24), vec3(0.65, 0.36, 0.16), uDuskMix) * shafts * cornerMask * (0.06 - 0.04 * uNightMix);
    }
  }

  if (uAtmosphereLevel > 1.5) {
    highp vec2 pCoord = vUV * vec2(12.0, 7.0) + vec2(uTimeSec * 0.10, -uTimeSec * 0.06);
    highp vec2 cell = floor(pCoord);
    highp vec2 fcell = fract(pCoord);
    highp float rnd = hash21(cell);
    if (rnd > 0.89) {
      highp vec2 center = vec2(0.5) + 0.26 * vec2(sin(uTimeSec * 0.85 + rnd * 25.0), cos(uTimeSec * 0.65 + rnd * 19.0));
      float mote = smoothstep(0.075, 0.0, length(fcell - center)) * (0.35 + 0.65 * sin(uTimeSec * 2.0 + rnd * 30.0));
      vec3 moteCol = mix(vec3(1.10, 0.92, 0.58), vec3(1.30, 0.76, 0.26), uNightMix + uDuskMix * 0.5);
      lit += moteCol * mote * (0.12 + 0.30 * (uNightMix + uDuskMix));
    }
  }

  if (uPortStyle > 0.5) {
    vec3 styleFog = abs(uPortStyle - 1.0) < 0.4 ? vec3(0.58, 0.68, 0.78)
      : abs(uPortStyle - 2.0) < 0.4 ? vec3(0.82, 0.68, 0.48)
      : (abs(uPortStyle - 3.0) < 0.4 || abs(uPortStyle - 4.0) < 0.4) ? vec3(0.56, 0.74, 0.76)
      : vec3(0.64, 0.72, 0.78);
    float fogAmt = smoothstep(0.70, 1.0, vUV.y) * 0.045 * (1.0 - uNightMix * 0.65);
    lit = mix(lit, styleFog, fogAmt);
  }

  fragColor = vec4(packFinalColor(lit, vUV), 1.0);
}`;

// 1-Pass 统一实体、港内脚底软影与海上战船水面倒影顶点着色器
export const VS_ENTITY = `#version 300 es
precision highp float;
in vec2 aQuad;
uniform highp vec2 uViewSize;
uniform vec4 uRect; // x, y, w, h (top-left origin pixels)
uniform vec4 uUvRect;
uniform highp float uEntityMode; // 0=建筑, 1=门前箭头, 2=贴地草丛, 3=立面树木, 4=停泊帆船, 5=角色/海上战船
uniform highp float uShadowMode; // 0=实体本体, 1=港内角色脚底软影, 2=海上战船水面倒影
uniform vec2 uShadowShear;
out highp vec2 vTexUV;
out highp vec2 vScreenUV;
out highp vec2 vLocalUV;

void main() {
  vec2 px;
  if (uShadowMode > 3.5) {
    // 海上港口灯塔夜间暖光晕（单一柔和圆形光晕，跨格无裁切）
    vec2 rel = aQuad * 2.0 - 1.0;
    px = vec2(uRect.x + rel.x * uRect.z, uRect.y + rel.y * uRect.w);
  } else if (uShadowMode > 2.5) {
    // 海上 NPC 航行舰船轻量尾流
    vec2 back = -normalize(uShadowShear + vec2(0.0, -0.001));
    vec2 rel = aQuad * 2.0 - 1.0;
    px = vec2(
      uRect.x + uRect.z * 0.5 + back.x * 22.0 + rel.x * 34.0,
      uRect.y + uRect.w * 0.68 + back.y * 22.0 + rel.y * 34.0
    );
  } else if (uShadowMode > 1.5) {
    // 海上战船水面倒影：沿船底水线垂直倒映向下延伸
    float waterY = uRect.y - 3.0 + uRect.w * 0.92;
    float up = 0.94 - aQuad.y;
    px = vec2(
      uRect.x + aQuad.x * uRect.z,
      waterY + up * uRect.w * 0.66
    );
  } else if (uShadowMode > 0.5) {
    // 港内角色脚底紧凑软影
    float footX = uRect.x + uRect.z * 0.5;
    float footY = uRect.y + uRect.w - 3.0;
    float up = 1.0 - aQuad.y;
    px = vec2(
      footX + (aQuad.x - 0.5) * uRect.z * 0.56 + up * uShadowShear.x * uRect.z,
      footY + up * uShadowShear.y * uRect.w * 0.18
    );
  } else {
    float yShift = uEntityMode > 4.5 ? -3.0 : 0.0;
    px = vec2(uRect.x + aQuad.x * uRect.z, uRect.y + yShift + aQuad.y * uRect.w);
  }
  vec2 ndc = vec2(px.x / uViewSize.x * 2.0 - 1.0, 1.0 - px.y / uViewSize.y * 2.0);
  gl_Position = vec4(ndc, 0.0, 1.0);
  vTexUV = mix(uUvRect.xy, uUvRect.zw, aQuad);
  vScreenUV = ndc * 0.5 + 0.5;
  vLocalUV = aQuad;
}`;

export const FS_ENTITY_FORWARD = `#version 300 es
precision mediump float;
precision highp int;
precision highp usampler2D;
in highp vec2 vTexUV;
in highp vec2 vScreenUV;
in highp vec2 vLocalUV;

uniform sampler2D uAlbTex;
uniform sampler2D uNrmTex;
uniform sampler2D uMatTex;
uniform sampler2D uShadowTex;
uniform usampler2D uSeaMapTex;
uniform float uUseShadowTex;
uniform highp vec2 uViewSize;
uniform highp vec4 uUvRect;
uniform highp vec2 uCamPx;
uniform highp vec2 uMapSize;
uniform highp float uTilePx;
uniform highp vec2 uAtlasGrid;
uniform highp float uEntityMode;
uniform highp float uShadowMode;
uniform float uAlphaCut;
uniform float uShadowAlpha;
uniform highp float uTimeSec;
${GLSL_ENV_UNIFORMS}
out vec4 fragColor;

${GLSL_ENV_HELPERS}

void main() {
  if (uShadowMode > 3.5) {
    // 海上港口灯塔柔和圆形暖光晕
    vec2 p = vLocalUV * 2.0 - 1.0;
    float d2 = dot(p, p);
    if (d2 >= 1.0) discard;
    float beaconPhase = uShadowAlpha;
    if (beaconPhase <= 0.01) discard;
    float falloff = exp(-d2 * 5.2) * smoothstep(1.0, 0.20, sqrt(d2));
    float pulse = 0.82 + 0.18 * sin(uTimeSec * 1.9 + uUvRect.x * 13.0 + uUvRect.y * 7.0);
    float alpha = falloff * pulse * beaconPhase * 0.62;
    vec3 glowCol = mix(vec3(1.05, 0.74, 0.34), vec3(1.18, 0.82, 0.38), uNightMix);
    fragColor = vec4(glowCol * uFade, alpha);
    return;
  }
  if (uShadowMode > 2.5) {
    // 海上 NPC 航行舰船轻量 V 浪尾流
    vec2 back = -normalize(uUvRect.xy + vec2(0.0, -0.001));
    vec2 side = vec2(-back.y, back.x);
    vec2 lp = (vLocalUV * 2.0 - 1.0) * 34.0 + back * 22.0;
    float b = dot(lp, back);
    float s = dot(lp, side);
    if (b <= 3.0 || b >= 54.0) discard;
    float armWidth = mix(2.4, 5.8, clamp(b / 52.0, 0.0, 1.0));
    float arm = abs(abs(s) - (4.0 + b * 0.34));
    float vArm = smoothstep(armWidth, 0.4, arm) * smoothstep(3.0, 11.0, b) * (1.0 - smoothstep(14.0, 52.0, b));
    float centerWake = smoothstep(4.5, 0.5, abs(s)) * (1.0 - smoothstep(6.0, 38.0, b)) * 0.50;
    float ripple = 0.60 + 0.40 * sin(b * 0.46 - uTimeSec * 6.0);
    float alpha = clamp((vArm + centerWake) * ripple * 0.62, 0.0, 0.62) * (1.0 - uNightMix * 0.45);
    if (alpha <= 0.01) discard;
    vec3 wakeCol = mix(vec3(0.78, 0.90, 0.96), vec3(0.42, 0.56, 0.72), uNightMix * 0.65);
    fragColor = vec4(packFinalColor(wakeCol, vScreenUV), alpha);
    return;
  }
  if (uShadowMode > 1.5) {
    // 海上战船动态水波倒影（仅在水面绘制，靠岸时按海岸水体掩码自然裁切）
    highp vec2 screenPx = vec2(vScreenUV.x * uViewSize.x, (1.0 - vScreenUV.y) * uViewSize.y);
    highp vec2 tileCoord = (screenPx + uCamPx) / max(uTilePx, 1.0);
    ivec2 mMax = max(ivec2(uMapSize) - 1, ivec2(0));
    uint tid = texelFetch(uSeaMapTex, clamp(ivec2(floor(tileCoord)), ivec2(0), mMax), 0).r;
    float waterMask = 1.0;
    if (tid != 0x00u) {
      vec2 cellF = clamp(fract(tileCoord), vec2(0.02), vec2(0.98));
      highp vec2 mUV = (vec2(float(tid & 15u), float(tid >> 4u)) + cellF) / max(uAtlasGrid, vec2(1.0));
      waterMask = smoothstep(0.20, 0.72, texture(uMatTex, mUV).r);
      if (waterMask < 0.02) discard;
    }

    float depth = clamp((0.94 - vLocalUV.y) / 0.94, 0.0, 1.0);
    highp vec2 wavePx = logicalScreenPx(screenPx, uViewSize) + uCamPx;
    float wave = sin(wavePx.y * 0.36 + uTimeSec * 3.1 + wavePx.x * 0.032) * 0.62
               + sin(wavePx.y * 0.74 - uTimeSec * 4.2 - wavePx.x * 0.055) * 0.38;
    vec2 cellSize = uUvRect.zw - uUvRect.xy;
    float rippleX = wave * (0.010 + 0.030 * depth) * cellSize.x;
    float rippleY = cos(wavePx.y * 0.30 + uTimeSec * 2.5) * 0.010 * depth * cellSize.y;
    highp vec2 rUV = clamp(vTexUV + vec2(rippleX, rippleY), uUvRect.xy, uUvRect.zw);
    vec4 rAlb = texture(uAlbTex, rUV);
    if (rAlb.a < uAlphaCut) discard;

    vec3 sunCol = calcSunCol();
    vec3 skyAmb = calcSkyAmb();
    vec3 rAlbedo = pow(max(rAlb.rgb, vec3(0.001)), vec3(1.04));
    vec3 waterTint = mix(vec3(0.54, 0.76, 0.94), vec3(0.86, 0.60, 0.48), uDuskMix);
    waterTint = mix(waterTint, vec3(0.76, 0.64, 0.74), uDawnMix);
    waterTint = mix(waterTint, vec3(0.30, 0.42, 0.62), uNightMix);
    waterTint = mix(waterTint, vec3(0.62, 0.68, 0.74), uOvercastMix * 0.65);
    vec3 reflLit = rAlbedo * (skyAmb * 0.90 + sunCol * 0.50) * waterTint;
    float fadeY = 1.0 - smoothstep(0.04, 0.96, depth);
    float rippleBreak = 0.76 + 0.24 * sin(wavePx.y * 0.50 - uTimeSec * 3.8 + wavePx.x * 0.038);
    float reflAlpha = rAlb.a * waterMask * fadeY * rippleBreak * mix(0.46, 0.28, uNightMix) * (1.0 - uOvercastMix * 0.18);
    fragColor = vec4(packFinalColor(reflLit, vScreenUV), reflAlpha);
    return;
  }

  vec4 alb = texture(uAlbTex, vTexUV);
  if (alb.a < uAlphaCut) discard;

  if (uShadowMode > 0.5) {
    vec3 shCol = uDirectFinal > 0.5 ? vec3(0.03, 0.05, 0.10) * uFade : vec3(0.0);
    fragColor = vec4(shCol, alb.a * uShadowAlpha);
    return;
  }

  vec3 nrm = texture(uNrmTex, vTexUV).rgb;
  vec3 N = normalize(nrm * 2.0 - 1.0);
  vec3 sunDir = calcSunDir();
  vec3 sunCol = calcSunCol();
  vec3 skyAmb = calcSkyAmb();
  vec3 viewDir = normalize(vec3(0.0, -0.25, 1.0));

  float specStr = uEntityMode > 4.5 ? 0.05 : 0.04;
  vec3 albedo = pow(max(alb.rgb, vec3(0.001)), vec3(1.04));

  float sunShadow = 1.0;
  float ao = 1.0;
  if (uUseShadowTex > 0.5 && uEntityMode > 1.5 && uEntityMode < 2.5) {
    vec2 shAo = texture(uShadowTex, vScreenUV).rg;
    sunShadow = shAo.r;
    ao = shAo.g;
  }
  float ambShadow = mix(0.66, 1.0, sunShadow);

  float ndotl = max(dot(N, sunDir), 0.0);
  float rim = pow(1.0 - max(dot(N, viewDir), 0.0), 2.2) * (0.14 + 0.18 * uDuskMix + 0.12 * uDawnMix);
  vec3 halfVec = normalize(sunDir + viewDir);
  float spec = pow(max(dot(N, halfVec), 0.0), mix(12.0, 44.0, specStr)) * specStr * 0.45;
  vec3 direct = sunCol * (ndotl * 0.95 + spec) * sunShadow;
  vec3 groundBounce = vec3(0.08, 0.06, 0.04) * (1.0 - uNightMix * 0.88);
  vec3 ambient = skyAmb * (0.78 + 0.22 * N.z) * ao * ambShadow + groundBounce * max(0.0, -N.y) * ao * ambShadow;
  vec3 lit = albedo * (ambient + direct) + sunCol * rim * sunShadow;

  // 门前入口箭头夜间保持柔和清晰的原本金色
  if (uEntityMode > 0.5 && uEntityMode < 1.5) {
    lit = mix(lit, albedo * 0.88, uNightMix * 0.52 + uDuskMix * 0.20);
  }

  float lanternPhase = uNightMix + uDuskMix * 0.52 + uDawnMix * 0.25;
  if (lanternPhase > 0.02) {
    if (uEntityMode < 0.5) {
      float emissive = texture(uMatTex, vTexUV).g;
      if (emissive > 0.01) {
        float flicker = 0.95 + 0.05 * sin(uTimeSec * 4.5 + vScreenUV.x * 40.0 + vScreenUV.y * 30.0);
        vec3 emTint = mix(vec3(1.18, 0.78, 0.36), albedo * 1.15 + vec3(0.10, 0.08, 0.04), 0.62);
        lit += emTint * emissive * lanternPhase * 0.78 * flicker;
      }
    }
    vec2 dHero = (vScreenUV - uHeroUv) * vec2(uViewSize.x / uViewSize.y, 1.0);
    float glowRadius = uEntityMode > 4.5 ? 120.0 : 32.0;
    float heroGlow = exp(-dot(dHero, dHero) * glowRadius) * (uNightMix * 0.65 + uDuskMix * 0.20);
    lit += albedo * vec3(1.25, 0.84, 0.44) * heroGlow;
  }

  fragColor = vec4(packFinalColor(lit, vScreenUV), alb.a);
}`;

// 港内高程写入着色器（仅写 R8 高程，用于太阳斜向投影与接触 AO）
export const FS_HEIGHT = `#version 300 es
precision mediump float;
in highp vec2 vTexUV;
uniform sampler2D uAlbTex;
uniform sampler2D uNrmTex;
uniform highp float uEntityMode;
out vec4 fragColor;

void main() {
  float a = textureLod(uAlbTex, vTexUV, 0.0).a;
  float w = smoothstep(0.35, 0.78, a);
  if (w <= 0.001) discard;
  float h = 0.78;
  if (uEntityMode < 0.5) {
    h = max(textureLod(uNrmTex, vTexUV, 0.0).a, 0.52);
  } else if (uEntityMode > 2.5 && uEntityMode < 3.5) {
    h = clamp(textureLod(uNrmTex, vTexUV, 0.0).a, 0.50, 0.90);
  }
  fragColor = vec4(mix(0.04, h, w), 0.0, 0.0, 1.0);
}`;

// 港内太阳光线步进投影 + Contact AO 着色器（精确还原原版方向、软边与接触遮蔽）
export const FS_SHADOW_MASK = `#version 300 es
precision mediump float;
in highp vec2 vUV;
uniform sampler2D uHeightTex;
uniform highp vec2 uViewSize;
uniform highp float uHeightPad;
uniform float uNightMix;
uniform float uDawnMix;
uniform float uDuskMix;
uniform float uOvercastMix;
uniform float uShadowLevel;
out vec4 fragColor;
${GLSL_SUN_DIR}
void main() {
  vec3 sunDir = calcSunDir();
  highp vec2 hSize = uViewSize + vec2(uHeightPad * 2.0);
  highp vec2 hTexel = 1.0 / hSize;
  highp vec2 hUV = (vUV * uViewSize + vec2(uHeightPad)) * hTexel;
  float elev = 0.04;

  float sunShadow = 1.0;
  if (uShadowLevel > 0.5 && uOvercastMix < 0.85) {
    bool highShadow = uShadowLevel > 1.5;
    float stepPx = highShadow ? 1.30 : 2.40;
    int maxSteps = highShadow ? 24 : 12;
    float maxHit = 0.0;
    for (int s = 1; s <= 24; s++) {
      if (s > maxSteps) break;
      float distPx = float(s) * stepPx;
      vec2 suv = clamp(hUV + vec2(sunDir.x, sunDir.y) * hTexel * distPx, vec2(0.001), vec2(0.999));
      float sh = texture(uHeightTex, suv).r;
      float needed = elev + distPx * 0.0129;
      float occ = smoothstep(needed, needed + 0.13, sh);
      float atten = smoothstep(34.0, 14.0, distPx);
      maxHit = max(maxHit, occ * atten * 0.92);
      if (maxHit > 0.92) break;
    }
    float shadowFloor = mix(0.32, 0.52, uNightMix);
    sunShadow = clamp(1.0 - maxHit * mix(1.0, 0.40, uOvercastMix), shadowFloor, 1.0);
  }

  float ao = 1.0;
  if (uShadowLevel > 1.5) {
    float occ = 0.0;
    vec2 aoStep = hTexel * 5.3;
    occ += max(0.0, texture(uHeightTex, clamp(hUV + vec2( aoStep.x,  aoStep.y), vec2(0.001), vec2(0.999))).r - elev);
    occ += max(0.0, texture(uHeightTex, clamp(hUV + vec2(-aoStep.x,  aoStep.y), vec2(0.001), vec2(0.999))).r - elev);
    occ += max(0.0, texture(uHeightTex, clamp(hUV + vec2(-aoStep.x, -aoStep.y), vec2(0.001), vec2(0.999))).r - elev);
    occ += max(0.0, texture(uHeightTex, clamp(hUV + vec2( aoStep.x, -aoStep.y), vec2(0.001), vec2(0.999))).r - elev);
    ao = clamp(1.0 - occ * 0.26, 0.56, 1.0);
  }

  fragColor = vec4(sunShadow, ao, 0.0, 1.0);
}`;

// Pass 3 (桌面端): HDR 高光阈值抽取 & 双向高斯模糊 (Bloom)
export const FS_BLOOM_EXTRACT = `#version 300 es
precision mediump float;
in highp vec2 vUV;
uniform sampler2D uLitTex;
out vec4 fragColor;
void main() {
  vec3 c = texture(uLitTex, vUV).rgb * 2.0;
  float lum = dot(c, vec3(0.2126, 0.7152, 0.0722));
  float soft = smoothstep(1.06, 1.65, lum);
  fragColor = vec4(c * soft * 0.5, 1.0);
}`;

export const FS_BLOOM_BLUR = `#version 300 es
precision mediump float;
in highp vec2 vUV;
uniform sampler2D uTex;
uniform vec2 uDir;
out vec4 fragColor;
void main() {
  vec3 acc = texture(uTex, vUV).rgb * 0.227027;
  acc += texture(uTex, vUV + uDir * 1.384615).rgb * 0.316216;
  acc += texture(uTex, vUV - uDir * 1.384615).rgb * 0.316216;
  acc += texture(uTex, vUV + uDir * 3.230769).rgb * 0.070270;
  acc += texture(uTex, vUV - uDir * 3.230769).rgb * 0.070270;
  fragColor = vec4(acc, 1.0);
}`;

// Pass 4 (桌面端): 最终合成 (移轴微距 Tilt-Shift DoF + HDR Bloom 叠加 + ACES Filmic + 渐隐淡出 + 暗角)
export const FS_FINAL = `#version 300 es
precision mediump float;
in highp vec2 vUV;
uniform sampler2D uLitTex;
uniform sampler2D uBloomTex;
uniform highp vec2 uViewSize;
uniform float uFade;
uniform float uDofStrength;
uniform float uBloomStrength;
uniform float uVignetteStrength;
out vec4 fragColor;

vec3 acesFilm(vec3 x) {
  float a = 2.51, b = 0.03, c = 2.43, d = 0.59, e = 0.14;
  return clamp((x * (a * x + b)) / (x * (c * x + d) + e), 0.0, 1.0);
}

void main() {
  float focusDist = max(0.0, abs(vUV.y - 0.50) - 0.22) / 0.28;
  float coc = smoothstep(0.0, 1.0, focusDist) * uDofStrength;

  vec3 hdr;
  if (coc > 0.02) {
    vec2 rad = (coc * 1.35 * 0.75) / uViewSize;
    vec3 sum = texture(uLitTex, vUV).rgb;
    sum += texture(uLitTex, vUV + vec2(rad.x, rad.y)).rgb;
    sum += texture(uLitTex, vUV + vec2(-rad.x, rad.y)).rgb;
    sum += texture(uLitTex, vUV + vec2(rad.x, -rad.y)).rgb;
    sum += texture(uLitTex, vUV + vec2(-rad.x, -rad.y)).rgb;
    hdr = (sum * 0.2) * 2.0;
  } else {
    hdr = texture(uLitTex, vUV).rgb * 2.0;
  }

  if (uBloomStrength > 0.001) {
    vec3 bloom = texture(uBloomTex, vUV).rgb * 2.0;
    hdr += bloom * uBloomStrength;
  }

  vec3 mapped = acesFilm(hdr * 0.95);
  mapped = mix(mapped, mapped * mapped * (3.0 - 2.0 * mapped), 0.18);
  vec2 vig = vUV - 0.5;
  float vigMul = 1.0 - dot(vig, vig) * uVignetteStrength;
  mapped *= clamp(vigMul, 0.65, 1.0) * uFade;

  float finalIgn = fract(52.9829189 * fract(dot(gl_FragCoord.xy, vec2(0.06711056, 0.00583715))));
  mapped = clamp(mapped + (finalIgn - 0.5) / 255.0, 0.0, 1.0);
  fragColor = vec4(mapped, 1.0);
}`;
