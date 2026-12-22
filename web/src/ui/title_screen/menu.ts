// ui/title_screen/menu.ts — 标题菜单、预热状态与入口锁
import { hideDomWorldHud } from "../world_hud.ts";
import { getBuildBadgeLabel, getBuildInfo } from "../../platform/build_info.ts";
import type { UserPrefs } from "../../platform/prefs.ts";
import { getCachedUpdateResult, isUpdateAvailableForUser, subscribeUpdateResult, type UpdateCheckResult } from "../../platform/updater.ts";

const TITLE_MENU_META: Record<string, { ico: string; sub: string; numeral: string }> = {
  继续航海进度: { ico: "/assets/art/ui/tb_save.png", sub: "CONTINUE VOYAGE", numeral: "I" },
  开始新航海: { ico: "/assets/art/ui/compass_face.png", sub: "NEW EXPEDITION", numeral: "II" },
  预制剧本: { ico: "/assets/art/ui/tb_book.png", sub: "PRESET SCENARIOS", numeral: "III" },
  设置: { ico: "/assets/art/ui/tb_settings.png", sub: "PREFERENCES", numeral: "IV" },
};

export interface TitleWarmupStatus {
  active: boolean;
  label: string;
  progress: number;
  done?: boolean;
}

let lastWarmupStatus: TitleWarmupStatus | null = null;
let warmupHideTimer: number | null = null;
export let titleEntryLocked = false;
const titleEntryLockListeners = new Set<(locked: boolean) => void>();

let activeTitleScreen: {
  backdrop: HTMLElement;
  stop: () => void;
  rearm: () => Promise<number>;
  wake: () => void;
  syncWarmup: (status: TitleWarmupStatus | null) => void;
} | null = null;

/** 当前主标题是否仍在首次着色器/贴图预热中，未就绪前禁止读档/开新档进入游戏 */
export function isDomTitleEntryLocked(): boolean {
  return titleEntryLocked;
}

/** 订阅首次预热锁定状态变化（用于读档/选角弹窗就绪时自动解锁进入按钮） */
export function subscribeTitleEntryLock(fn: (locked: boolean) => void): () => void {
  titleEntryLockListeners.add(fn);
  return () => titleEntryLockListeners.delete(fn);
}

/** 切换进入游戏按钮锁定状态（不阻塞设置、退出及存档导入/导出） */
export function setDomTitleEntryLocked(locked: boolean): void {
  if (titleEntryLocked === locked) return;
  titleEntryLocked = locked;
  for (const fn of titleEntryLockListeners) {
    try { fn(locked); } catch { /* ignore */ }
  }
}

function scheduleWarmupHide(): void {
  if (warmupHideTimer !== null) {
    window.clearTimeout(warmupHideTimer);
    warmupHideTimer = null;
  }
  if (!lastWarmupStatus?.done) return;
  warmupHideTimer = window.setTimeout(() => {
    warmupHideTimer = null;
    if (lastWarmupStatus?.done) {
      lastWarmupStatus = null;
      activeTitleScreen?.syncWarmup(null);
    }
  }, 1400);
}

/** 更新主标题右下角的后台着色器/贴图预热进度条 */
export function setDomTitleWarmupStatus(status: TitleWarmupStatus | null): void {
  if (warmupHideTimer !== null) {
    window.clearTimeout(warmupHideTimer);
    warmupHideTimer = null;
  }
  lastWarmupStatus = status && status.active
    ? { ...status, progress: Math.max(0, Math.min(1, status.progress)) }
    : null;
  activeTitleScreen?.syncWarmup(lastWarmupStatus);
  if (lastWarmupStatus?.done) {
    scheduleWarmupHide();
  }
}

/** 保持主标题底图覆盖在底层画布之上，待首帧港口/海面渲染就绪后平滑淡出 */
export function hasActiveDomTitleScreen(): boolean {
  return !!(activeTitleScreen && activeTitleScreen.backdrop.isConnected);
}

/** 唤醒主标题等待循环（供顶部「存档管理」直接读档进入游戏） */
export function wakeDomTitleMenu(): boolean {
  if (titleEntryLocked) return false;
  if (!activeTitleScreen || !activeTitleScreen.backdrop.isConnected) return false;
  activeTitleScreen.wake();
  return true;
}

/** 立即销毁主标题画布层 */
function disposeDomTitleScreen(): void {
  if (!activeTitleScreen) return;
  if (warmupHideTimer !== null) {
    window.clearTimeout(warmupHideTimer);
    warmupHideTimer = null;
  }
  if (lastWarmupStatus?.done) {
    lastWarmupStatus = null;
  }
  activeTitleScreen.stop();
  activeTitleScreen.backdrop.remove();
  activeTitleScreen = null;
  delete document.body.dataset.uw2TitleActive;
}

/** 进入游戏（新航海 / 读档 / 预制剧本）前先将主标题平滑淡入纯黑幕布，避免加载期间停在冻结标题或闪现进港 */
export async function fadeDomTitleScreenToBlack(durationMs = 220): Promise<void> {
  if (!activeTitleScreen || !activeTitleScreen.backdrop.isConnected) return;
  const bd = activeTitleScreen.backdrop;
  if (bd.classList.contains("to-black")) return;
  activeTitleScreen.stop();
  bd.classList.add("to-black");
  await new Promise<void>(r => window.setTimeout(r, durationMs));
}

/** 在首帧港口/海域就绪后，将保留的主标题画面（或黑幕）平滑淡出（无闪现，不阻塞进港交互） */
export async function fadeOutDomTitleScreen(): Promise<void> {
  if (warmupHideTimer !== null) {
    window.clearTimeout(warmupHideTimer);
    warmupHideTimer = null;
  }
  if (lastWarmupStatus?.done) {
    lastWarmupStatus = null;
  }
  if (!activeTitleScreen || !activeTitleScreen.backdrop.isConnected) {
    disposeDomTitleScreen();
    return;
  }
  const ref = activeTitleScreen;
  activeTitleScreen = null;
  ref.stop();
  ref.backdrop.style.pointerEvents = "none";
  delete document.body.dataset.uw2TitleActive;
  // 等浏览器实际合成出底层港口/海面首帧与 HUD 后，再平滑淡出黑幕并异步卸载节点
  await new Promise<void>(r => requestAnimationFrame(() => requestAnimationFrame(() => r())));
  ref.backdrop.classList.add("fade-out");
  window.setTimeout(() => {
    ref.backdrop.remove();
  }, 360);
}
/** 主标题界面：港湾绘景、微光与菜单面板 */
export function runDomTitleMenu(
  labels: string[],
  keepBackdrop = false,
  opts?: { prefs?: UserPrefs; onOpenUpdate?: () => void | Promise<void> },
): Promise<number> {
  hideDomWorldHud();
  if (keepBackdrop && activeTitleScreen && activeTitleScreen.backdrop.isConnected) {
    return activeTitleScreen.rearm();
  }
  disposeDomTitleScreen();

  let selected = 0;
  let rafId = 0;
  let settled = false;
  let resolveCurrent: (v: number) => void = () => {};
  let unsubUpdate: (() => void) | null = null;

  const backdrop = document.createElement("div");
  backdrop.className = "uw2-title-screen";

  const bgArt = document.createElement("img");
  bgArt.className = "uw2-title-bg-art";
  bgArt.src = "/assets/art/backgrounds/title_bg.webp";
  bgArt.alt = "";
  bgArt.setAttribute("aria-hidden", "true");
  backdrop.appendChild(bgArt);

  const canvas = document.createElement("canvas");
  canvas.className = "uw2-title-canvas";
  backdrop.appendChild(canvas);

  const vignette = document.createElement("div");
  vignette.className = "uw2-title-vignette";
  backdrop.appendChild(vignette);

  const grain = document.createElement("div");
  grain.className = "uw2-title-grain";
  grain.setAttribute("aria-hidden", "true");
  backdrop.appendChild(grain);

  const updateBtn = document.createElement("button");
  updateBtn.type = "button";
  updateBtn.className = "uw2-title-update-btn";
  const syncUpdateBadge = (res: UpdateCheckResult | null) => {
    const info = getBuildInfo();
    const baseLabel = getBuildBadgeLabel(info);
    if (isUpdateAvailableForUser(res, opts?.prefs)) {
      const cnt = res?.newCommits.length ?? 0;
      const suffix = cnt > 0 ? ` · ${cnt} 项新提交` : "";
      updateBtn.classList.add("has-update");
      updateBtn.innerHTML = `<span class="uw2-title-update-dot"></span><span>发现新版 Nightly (${res!.latest!.shortSha}${suffix})</span>`;
    } else {
      updateBtn.classList.remove("has-update");
      updateBtn.textContent = baseLabel;
    }
  };
  syncUpdateBadge(getCachedUpdateResult());
  unsubUpdate = subscribeUpdateResult(syncUpdateBadge);
  if (opts?.onOpenUpdate) {
    updateBtn.addEventListener("click", async () => {
      if (settled || backdrop.classList.contains("dimmed")) return;
      backdrop.classList.add("dimmed");
      pauseLoop();
      try {
        await opts.onOpenUpdate!();
      } finally {
        if (!settled && backdrop.isConnected) {
          backdrop.classList.remove("dimmed");
          document.body.dataset.uw2Modal = "open";
          resumeLoop();
        }
      }
    });
  }
  backdrop.appendChild(updateBtn);

  const stage = document.createElement("div");
  stage.className = "uw2-title-stage";

  const hero = document.createElement("div");
  hero.className = "uw2-title-hero";
  hero.innerHTML =
    '<div class="uw2-title-plate-top" aria-hidden="true"><span class="uw2-title-hairline"></span><span class="uw2-title-diamond-open">◇</span><span class="uw2-title-hairline"></span><span class="uw2-title-star-accent">✦</span></div>' +
    '<div class="uw2-title-lockup"><h1 class="uw2-title-main"><span class="uw2-title-cap">大</span>航海时代</h1><span class="uw2-title-numeral">II</span></div>' +
    '<div class="uw2-title-plate-bottom" aria-hidden="true"><span class="uw2-title-hairline"></span><span class="uw2-title-diamond-solid">◆</span><span class="uw2-title-hairline"></span></div>' +
    '<div class="uw2-title-sub">UNCHARTED WATERS · LISBOA 1522</div>';
  stage.appendChild(hero);

  const card = document.createElement("div");
  card.className = "uw2-title-menu";
  const primaryRow = document.createElement("div");
  primaryRow.className = "uw2-title-menu-primary";
  const secondaryRow = document.createElement("div");
  secondaryRow.className = "uw2-title-menu-row";
  card.append(primaryRow, secondaryRow);
  const btns: HTMLButtonElement[] = [];

  const sync = () => btns.forEach((b, i) => b.classList.toggle("selected", i === selected));
  const onKey = (e: KeyboardEvent) => {
    if (backdrop.classList.contains("dimmed") || document.querySelector(".uw2-modal-backdrop")) return;
    if (e.key === "ArrowUp") { e.preventDefault(); e.stopPropagation(); selected = (selected + labels.length - 1) % labels.length; sync(); }
    else if (e.key === "ArrowDown") { e.preventDefault(); e.stopPropagation(); selected = (selected + 1) % labels.length; sync(); }
    else if ((e.key === "ArrowLeft" || e.key === "ArrowRight") && selected > 0) { e.preventDefault(); e.stopPropagation(); selected = 1 + (selected - 1 + (e.key === "ArrowRight" ? 1 : labels.length - 2)) % (labels.length - 1); sync(); }
    else if (e.key === "Enter" || e.key === " ") { e.preventDefault(); e.stopPropagation(); done(selected); }
  };

  let resizeCanvas = () => {};
  let startRenderLoop = () => {};
  const pauseLoop = () => {
    if (rafId) { cancelAnimationFrame(rafId); rafId = 0; }
  };
  const resumeLoop = () => {
    if (!settled && backdrop.isConnected && !backdrop.classList.contains("dimmed") && !rafId) {
      startRenderLoop();
    }
  };
  const stopLoop = () => {
    pauseLoop();
    window.removeEventListener("keydown", onKey, true);
    window.removeEventListener("resize", resizeCanvas);
    if (unsubUpdate) { unsubUpdate(); unsubUpdate = null; }
  };

  const done = (idx: number) => {
    if (settled) return;
    settled = true;
    window.removeEventListener("keydown", onKey, true);
    delete document.body.dataset.uw2Modal;
    if (keepBackdrop) {
      backdrop.classList.add("dimmed");
      pauseLoop();
    } else {
      stopLoop();
      delete document.body.dataset.uw2TitleActive;
      backdrop.remove();
      activeTitleScreen = null;
    }
    resolveCurrent(idx);
  };

  labels.forEach((raw, i) => {
    const label = raw.replace(/\s+/g, "");
    const meta = TITLE_MENU_META[label] ?? { ico: "/assets/art/ui/tb_fleet.png", sub: "", numeral: "·" };
    const btn = document.createElement("button");
    btn.className = `uw2-title-btn ${i === 0 ? "is-primary" : "is-secondary"} ${i === selected ? "selected" : ""}`;
    btn.type = "button";
    btn.setAttribute("aria-label", label);
    btn.innerHTML = '<span class="uw2-plaque-frame"><span class="uw2-plaque-core">' +
      (i === 0
        ? '<span class="uw2-plaque-star" aria-hidden="true">✦</span>'
        : '<span class="uw2-plaque-ico"><img src="' + meta.ico + '" alt="" aria-hidden="true"></span>') +
      '<span class="uw2-plaque-label"></span>' +
      (i === 0 ? '<span class="uw2-plaque-star" aria-hidden="true">✦</span>' : '') +
      '</span></span>';
    (btn.querySelector(".uw2-plaque-label") as HTMLElement).textContent = label;
    btn.addEventListener("mouseenter", () => { selected = i; sync(); });
    btn.addEventListener("click", () => done(i));
    btns.push(btn);
    (i === 0 ? primaryRow : secondaryRow).appendChild(btn);
  });

  stage.appendChild(card);
  backdrop.appendChild(stage);

  const blackout = document.createElement("div");
  blackout.className = "uw2-title-blackout";
  backdrop.appendChild(blackout);

  const warmupEl = document.createElement("div");
  warmupEl.className = "uw2-title-warmup";
  warmupEl.setAttribute("aria-live", "polite");
  warmupEl.innerHTML =
    `<div class="uw2-title-warmup-row">` +
      `<span class="uw2-title-warmup-dot"></span>` +
      `<span class="uw2-title-warmup-label"></span>` +
      `<span class="uw2-title-warmup-pct"></span>` +
    `</div>` +
    `<div class="uw2-title-warmup-track"><div class="uw2-title-warmup-bar"></div></div>`;
  const warmupLabelEl = warmupEl.querySelector(".uw2-title-warmup-label") as HTMLElement;
  const warmupPctEl = warmupEl.querySelector(".uw2-title-warmup-pct") as HTMLElement;
  const warmupBarEl = warmupEl.querySelector(".uw2-title-warmup-bar") as HTMLElement;
  const syncWarmup = (st: TitleWarmupStatus | null) => {
    if (!st || !st.active) {
      warmupEl.classList.remove("visible", "done");
      return;
    }
    const pct = Math.max(0, Math.min(1, st.progress));
    warmupLabelEl.textContent = st.label;
    warmupPctEl.textContent = `${Math.round(pct * 100)}%`;
    warmupBarEl.style.width = `${(pct * 100).toFixed(1)}%`;
    warmupEl.classList.toggle("done", Boolean(st.done));
    warmupEl.classList.add("visible");
  };
  backdrop.appendChild(warmupEl);
  syncWarmup(lastWarmupStatus);
  if (lastWarmupStatus?.done && warmupHideTimer === null) {
    scheduleWarmupHide();
  }

  if (document.body.dataset.uw2FromOpening === "1") {
    delete document.body.dataset.uw2FromOpening;
    const curtain = document.createElement("div");
    curtain.className = "uw2-title-curtain";
    curtain.addEventListener("animationend", () => curtain.remove(), { once: true });
    backdrop.appendChild(curtain);
  }

  return new Promise(resolve => {
    resolveCurrent = resolve;
    activeTitleScreen = {
      backdrop,
      stop: stopLoop,
      wake: () => done(0xff),
      syncWarmup,
      rearm: () => new Promise(res => {
        settled = false;
        resolveCurrent = res;
        backdrop.classList.remove("dimmed", "to-black");
        document.body.dataset.uw2Modal = "open";
        sync();
        window.addEventListener("keydown", onKey, true);
        resumeLoop();
      }),
    };

    // Painted harbor remains the scene; canvas adds only quiet light and drifting dust.
    const ctx = canvas.getContext("2d");
    const embers = Array.from({ length: 24 }, (_, idx) => ({
      x: ((idx * 241) % 1000) / 1000,
      y: 0.22 + ((idx * 193) % 620) / 1000,
      r: 0.7 + ((idx * 13) % 8) * 0.16,
      vx: -0.003 - ((idx * 7) % 5) * 0.0015,
      vy: -0.004 - ((idx * 11) % 6) * 0.0015,
      phase: idx * 1.13,
    }));
    let cw = 0;
    let ch = 0;
    resizeCanvas = () => {
      cw = window.innerWidth;
      ch = window.innerHeight;
      canvas.width = cw;
      canvas.height = ch;
    };

    const startTs = performance.now();
    let lastDrawMs = -Infinity;
    const renderFrame = (now: number) => {
      rafId = 0;
      if (!ctx || !backdrop.isConnected || settled || backdrop.classList.contains("dimmed")) return;
      if (now - lastDrawMs < 30) {
        rafId = requestAnimationFrame(renderFrame);
        return;
      }
      lastDrawMs = now;
      const t = (now - startTs) * 0.001;
      ctx.clearRect(0, 0, cw, ch);

      // A faint sunset halo and smaller lantern glow breathe over the painting.
      for (const light of [
        { x: 0.86, y: 0.39, radius: 0.25, alpha: 0.055 },
        { x: 0.69, y: 0.55, radius: 0.085, alpha: 0.085 },
      ]) {
        const pulse = 0.75 + 0.25 * Math.sin(t * 0.65 + light.x * 8);
        const radius = Math.max(cw, ch) * light.radius;
        const glow = ctx.createRadialGradient(light.x * cw, light.y * ch, 0, light.x * cw, light.y * ch, radius);
        glow.addColorStop(0, `rgba(255, 198, 105, ${(light.alpha * pulse).toFixed(3)})`);
        glow.addColorStop(1, "rgba(255, 198, 105, 0)");
        ctx.fillStyle = glow;
        ctx.fillRect(light.x * cw - radius, light.y * ch - radius, radius * 2, radius * 2);
      }

      for (const ember of embers) {
        const x = (((ember.x + t * ember.vx) % 1) + 1) % 1;
        const y = (((ember.y + t * ember.vy) % 1) + 1) % 1;
        const alpha = 0.1 + 0.2 * (0.5 + 0.5 * Math.sin(t * 1.2 + ember.phase));
        ctx.fillStyle = `rgba(255, 213, 137, ${alpha.toFixed(3)})`;
        ctx.beginPath();
        ctx.arc(x * cw, y * ch, ember.r, 0, Math.PI * 2);
        ctx.fill();
      }
      rafId = requestAnimationFrame(renderFrame);
    };
    startRenderLoop = () => {
      if (!rafId) rafId = requestAnimationFrame(renderFrame);
    };
    resizeCanvas();
    window.addEventListener("resize", resizeCanvas);
    startRenderLoop();

    document.body.dataset.uw2Modal = "open";
    document.body.dataset.uw2TitleActive = "1";
    document.body.appendChild(backdrop);
    window.addEventListener("keydown", onKey, true);
  });
}
