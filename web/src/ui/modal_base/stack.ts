// ui/modal_base/stack.ts — 弹窗栈、滚动记忆、头像缓存与输入锁
import { dialogEl } from "./dialog.ts";

export let modalDepth = 0;
export const modalStack: HTMLElement[] = [];
export const modalIdBox = { v: 0 };

export function isDialogInputCovered(): boolean {
  return !!document.querySelector(".uw2-modal-backdrop, .uw2-gaiden-video-overlay, .uw2-gaiden-intro-overlay, .uw2-gaiden-ending-overlay");
}
const COMPOSITE_PORTRAIT_SEEDS = new Set<number>([
  49305, 49444, 49596, 49643, 49804, 50190, 50442, 51021,
  51236, 51485, 51938, 52147, 52487, 52664, 52681, 53054,
  53816, 53979, 54495, 54588, 54599, 54857, 55486, 56020,
  56050, 56580, 56863, 57233, 58316, 58436, 59046, 59068,
  59113, 59269, 59731, 60413, 60630, 60690, 60914, 61022,
  61094, 61472, 61534, 62127, 63102, 63756, 63923, 64091,
  64293, 64739, 64876, 65160, 65431, 65526
]);
const COMPOSITE_PORTRAIT_SEED_LIST = Array.from(COMPOSITE_PORTRAIT_SEEDS);
const composedCache = new Map<string, string>();

const SCROLL_SELECTORS = [
  ".uw2-list-col",
  ".uw2-wharf-grid",
  ".uw2-slot-list",
  ".uw2-pane",
  ".uw2-tut-list",
  ".uw2-tut-tips-list",
  ".uw2-tut-reader",
  ".uw2-exp-list",
  ".uw2-float-body",
  ".uw2-modal-body",
  "[data-uw2-scroll]",
] as const;

interface ScrollSnapshot {
  rootTop: number;
  lists: number[][];
}

function captureScrollSnapshot(root: HTMLElement): ScrollSnapshot {
  return {
    rootTop: root.scrollTop,
    lists: SCROLL_SELECTORS.map(sel =>
      Array.from(root.querySelectorAll<HTMLElement>(sel)).map(el => el.scrollTop),
    ),
  };
}

function restoreScrollSnapshot(root: HTMLElement, snap: ScrollSnapshot, resetSelectors?: readonly string[]): void {
  root.scrollTop = snap.rootTop;
  SCROLL_SELECTORS.forEach((sel, selIdx) => {
    const next = root.querySelectorAll<HTMLElement>(sel);
    if (resetSelectors?.includes(sel)) {
      next.forEach(el => { el.scrollTop = 0; });
      return;
    }
    const arr = snap.lists[selIdx] ?? [];
    for (let i = 0; i < Math.min(arr.length, next.length); i++) {
      next[i].scrollTop = arr[i];
    }
  });
}

function resetScrollSnapshot(root: HTMLElement): void {
  root.scrollTop = 0;
  for (const sel of SCROLL_SELECTORS) {
    root.querySelectorAll<HTMLElement>(sel).forEach(el => {
      el.scrollTop = 0;
    });
  }
}

/** 重绘弹窗内容时自动保留所有清单与滚动区的位置，避免点击项目后跳回顶部 */
export function preserveScroll(root: HTMLElement, fn: () => void, keep = true) {
  const saved = keep ? captureScrollSnapshot(root) : null;
  fn();
  const apply = () => {
    if (saved) restoreScrollSnapshot(root, saved);
    else resetScrollSnapshot(root);
  };
  apply();
  if (typeof requestAnimationFrame === "function") requestAnimationFrame(apply);
}

export interface ScrollMemory {
  attach: (nextRoot: HTMLElement) => void;
  save: () => void;
  run: (viewKey: string, fn: () => void, opts?: { keep?: boolean; resetSelectors?: readonly string[] }) => void;
  clear: () => void;
}

/** 分页签独立的滚动位置记忆；支持通过 save()/attach() 在关闭重开工作台弹窗后继续恢复原位置，新页签固定从顶部开始 */
export function createScrollMemory(initialRoot: HTMLElement | null = null): ScrollMemory {
  const map = new Map<string, ScrollSnapshot>();
  let root: HTMLElement | null = initialRoot;
  let activeKey: string | null = null;
  let seq = 0;

  return {
    attach(nextRoot: HTMLElement) {
      root = nextRoot;
      activeKey = null;
      seq++;
    },
    save() {
      if (root && activeKey !== null) map.set(activeKey, captureScrollSnapshot(root));
    },
    run(viewKey: string, fn: () => void, opts?: { keep?: boolean; resetSelectors?: readonly string[] }) {
      if (root && activeKey !== null) map.set(activeKey, captureScrollSnapshot(root));
      activeKey = viewKey;
      const mySeq = ++seq;
      const curRoot = root;
      fn();
      if (!curRoot) return;
      const snap = opts?.keep === false ? null : map.get(viewKey);
      const apply = () => {
        if (mySeq !== seq || root !== curRoot) return;
        if (snap) restoreScrollSnapshot(curRoot, snap, opts?.resetSelectors);
        else resetScrollSnapshot(curRoot);
      };
      apply();
      if (typeof requestAnimationFrame === "function") requestAnimationFrame(apply);
    },
    clear() {
      map.clear();
      activeKey = null;
      seq++;
    },
  };
}

const COMPOSED_CACHE_MAX = 64;

/** 返回已缓存的拼合头像图片地址 */
export function getComposedPortraitCached(type: number, parts: number): string | null {
  return composedCache.get(`${type}_${parts}`) ?? null;
}

export async function getComposedPortraitSrc(art: any, type: number, parts: number): Promise<string | null> {
  if (!art) return null;
  if (!art.baseUrl) return null;
  const idx = ((parts * 2654435761) ^ (type * 40503)) >>> 0;
  const seed = COMPOSITE_PORTRAIT_SEED_LIST[idx % COMPOSITE_PORTRAIT_SEED_LIST.length];
  const url = `${art.baseUrl}/portraits/composite/${seed}.png`;
  const key = `${type}_${parts}`;
  if (composedCache.size >= COMPOSED_CACHE_MAX) {
    const oldest = composedCache.keys().next().value;
    if (oldest !== undefined) composedCache.delete(oldest);
  }
  composedCache.set(key, url);
  return url;
}

export interface PersonPortraitOptions {
  isGaiden?: boolean;
  personId?: number;
}

/** 渲染任意人物头像（同时支持具名头像 kao_NNN.png 与 5 层拼合随机头像 kao_parts_a..e.png） */
export async function getPersonPortraitSrc(
  art: any,
  rec: import("../../model/world_helpers.ts").PersonPortraitData,
  opts?: PersonPortraitOptions,
): Promise<string | null> {
  if (!art || !rec) return null;
  const parts = rec.portrait;
  if (!(parts & 49152)) {
    const isGaiden = opts?.isGaiden ?? Boolean(art.hasOverlay);
    let faceId = parts;
    if (isGaiden && faceId === 0) {
      if (opts?.personId === 0) faceId = 130;
      else if (opts?.personId === 1) faceId = 131;
      else if (!rec.hasName) return null;
    }
    return art.portraitUrl?.(faceId) ?? null;
  }
  if (!(opts?.isGaiden ?? Boolean(art.hasOverlay)) && COMPOSITE_PORTRAIT_SEEDS.has(parts)) {
    return `${art.baseUrl}/portraits/composite/${parts}.png`;
  }
  return getComposedPortraitSrc(art, rec.face & 15, parts);
}

export function clearWorldHeldInputs(): void {
  const fn = (globalThis as { __uw2ClearHeldDirs?: () => void }).__uw2ClearHeldDirs;
  fn?.();
  if (typeof window !== "undefined") {
    window.dispatchEvent(new CustomEvent("uw2:modal-open"));
  }
}

export function syncHudInputLock(): void {
  const { dataset } = document.body;
  const locked =
    dataset.uw2Modal === "open" ||
    dataset.uw2DialogChoice === "open" ||
    dataset.uw2WidePrompt === "open" ||
    Boolean(dialogEl);
  if (locked) dataset.uw2HudLocked = "1";
  else delete dataset.uw2HudLocked;
}

export function isWorldInputLocked(): boolean {
  const { uw2Modal, uw2DialogChoice, uw2WidePrompt } = document.body.dataset;
  return uw2Modal === "open" || uw2DialogChoice === "open" || uw2WidePrompt === "open";
}

export function isWidePromptInputLocked(): boolean {
  return document.body.dataset.uw2WidePrompt === "open";
}

export function lockWidePromptInput(): (() => void) | undefined {
  const { dataset } = document.body;
  dataset.uw2WidePrompt = "open";
  syncHudInputLock();
  clearWorldHeldInputs();
  return () => {
    delete dataset.uw2WidePrompt;
    syncHudInputLock();
  };
}

export function pushModalLock() {
  modalDepth++;
  document.body.dataset.uw2Modal = "open";
  syncHudInputLock();
  clearWorldHeldInputs();
}

export function popModalLock() {
  modalDepth = Math.max(0, modalDepth - 1);
  if (modalDepth === 0) {
    if (document.body.dataset.uw2TitleActive === "1" && !document.querySelector(".uw2-title-screen.dimmed")) {
      document.body.dataset.uw2Modal = "open";
    } else {
      delete document.body.dataset.uw2Modal;
    }
  }
  syncHudInputLock();
}
