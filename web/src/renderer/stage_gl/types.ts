// StagePortRenderer 各方法组共用的类型


// renderer/stage_gl/types.ts — WebGL2 1-Pass 前向实时光影与材质引擎
// 管线结构：
//   1-Pass 前向渲染：按海面 / 港内地形 / 实体拆分为独立轻量 FP16 着色器，零离屏 G-Buffer 拷贝；
//   可选后处理（仅桌面端）：1/4 分辨率 HDR Bloom + 移轴景深 + ACES 色调映射。

export type StageImageSource = HTMLImageElement | ImageBitmap;

export interface StageSprite {
  spriteIdx: number;
  xPx: number;
  yPx: number;
  w: number;
  h: number;
  sortY: number;
  isoX0?: number; isoY0?: number; isoX1?: number; isoY1?: number;
  wakeDir?: [number, number];
}

export interface StageBuilding {
  xPx: number;
  yPx: number;
  w: number;
  h: number;
  sortY: number;
  isoX0?: number; isoY0?: number; isoX1?: number; isoY1?: number;
  uvRect: [number, number, number, number];
}

export interface StageRenderParams {
  vw: number;
  vh: number;
  rw?: number;
  rh?: number;
  mapBytes: Uint8Array;
  mapW: number;
  mapH: number;
  camPxX: number;
  camPxY: number;
  tilePx: number;
  timeSec: number;
  mode: string;
  fade: number;
  heroScreenX: number;
  heroScreenY: number;
  albSheet?: StageImageSource | null;
  nrmSheet?: StageImageSource | null;
  matSheet?: StageImageSource | null;
  charsAlb?: StageImageSource | null;
  charsNrm?: StageImageSource | null;
  sheetCols: number;
  sheetRows: number;
  charsCols: number;
  charsRows: number;
  sprites: StageSprite[];
  bldAlb?: StageImageSource | null;
  bldNrm?: StageImageSource | null;
  bldMat?: StageImageSource | null;
  buildings?: StageBuilding[];
  doorArrows?: StageBuilding[];
  doorArrowAlb?: StageImageSource | null;
  doorArrowNrm?: StageImageSource | null;
  portShips?: StageBuilding[];
  portShipsAlb?: StageImageSource | null;
  portShipsNrm?: StageImageSource | null;
  groundProps?: StageBuilding[];
  uprightProps?: StageBuilding[];
  portPropsAlb?: StageImageSource | null;
  portPropsNrm?: StageImageSource | null;
  groundBytes?: Uint8Array | null;
  groundAtlas?: StageImageSource | null;
  groundNrm?: StageImageSource | null;
  imgUrls?: Partial<Record<string, string | null>>;
  portStyle?: number;
  snowFactor?: number;
  sceneKind?: "port" | "sea";
  worldOriginPx?: [number, number];
  stormMix?: number;
  heroMoveDir?: [number, number];
  oceanDrift?: [number, number];
  oceanVel?: [number, number];
  portBeacons?: Array<[number, number]>;
}

export interface TexEntry {
  tex: WebGLTexture;
  imgRef: StageImageSource | Uint8Array | null;
  url?: string;
  w?: number;
  h?: number;
}
export type ProgramField =
  | "progSea"
  | "progPortGround"
  | "progEntity"
  | "progHeight"
  | "progShadowMask"
  | "progBloomExt"
  | "progBloomBlur"
  | "progFinal";

export interface ProgramSpec {
  field: ProgramField;
  vs: string;
  fs: string;
}

export interface PendingProgram {
  prog: WebGLProgram;
  vs: WebGLShader;
  fs: WebGLShader;
}
