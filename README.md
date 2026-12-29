# 大航海时代 II · MOONTOWN 复刻版（Uncharted Waters II Remaster）

基于《大航海时代 II》（DOS 繁体中文版 `MAIN.EXE`）与《大航海时代 II 外传》（Windows 版 `koukaigd.exe`）逆向重制，采用 **TypeScript + Vite + WebGL2 / Canvas 2D + DOM** 架构，支持 **Web、Windows / macOS / Linux、Android**。

本分支（**`feat/moontown-reskin`**）在高清主线基础上完成了面向 **Behance MOONTOWN 社论航海绘本风格** 的全量美术与 UI 重构。

- **设计规范**：[DESIGN.md](DESIGN.md) ｜ [ART_BIBLE.md](ART_BIBLE.md) ｜ [逆向笔记](docs/RE_NOTES.md) ｜ [现代 UI 规范](docs/UI_SPEC.md)
- **授权协议**：**Commercial License（商业授权，保留所有权利）**，详见 [LICENSE](LICENSE)

## MOONTOWN 重构亮点

- **统一视觉语言（细钢笔排线 + 莫兰迪矿物水粉）**
  - **角色与立绘**：港内 12 组角色统一至 `R01`（约翰 / 卡特琳娜）画风，重构 4 帧交替步行节奏（无竖跳、自然起步回落）；主角与 NPC 立绘、3D 建筑贴图、道具/火炮/船首像/交易品与事件插画全面风格化。
  - **船舶与海面**：清理帆面封闭白边，采用平滑湿木吃水线渲染（移除生硬白沫底边与建筑投影）；海战海面重制为**无静态浪尖的无缝低多边形莫兰迪灰蓝海面**，仅保留随风向/洋流漂移的动态流线。
- **现代透明 HUD 与古典画框系统（`L0 / L1 / L2`）**
  - **纯透明角落叠加**：港口、航海与海战状态块移除半透明雾底底版，依靠暖深棕柔和阴影保证昼夜可读性；顶栏 `☰` 与港内 `设施` 采用悬停/点击展开收束。
  - **三层字体体系**：标题 `Noto Serif SC` Bold、日期/数字/刻度 `EB Garamond`（等宽 `tabular-nums` 本地 `woff2` 打包）、微 UI 无衬线；叠加全局极轻纸纹融合层。
  - **海战交互重构**：六角格线降噪、`战斗指令` 下移至屏幕底部居中、左下角统一圆形 **风向 / 海流 / 时间** 三仪表、左上角增加敌我菱形船队筹码、不可用指令采用冷灰石板斜纹视觉提示。
  - **古典铜版画弹窗装饰**：主级信息面板（`情报` / `交易所` / `造船厂` / `酒馆`）搭载磨砂 Voronoi 低多边形羊皮纸底纹、双细金棕线框、**双海仙女罗盘扇贝顶部冠饰**及**四角帆船/罗盘卷草角花**；导航页签（莫兰迪板岩蓝）与主操作按钮（莫兰迪陶土红）明确分离。
  - **航海 7 项竖条指标**：航海界面右上角将 `转向 / 推进 / 耐久 / 吃水 / 瞭望 / 水手 / 状态` 收束为 7 根竖向刻度条。

## 成品打包目录

本地执行打包后，独立成品目录位于项目根目录 **`release_moontown_v1/`**（已加入 `.gitignore`，不直接提交大体积二进制到 Git 历史）：

```text
release_moontown_v1/
├── win-unpacked/                     # Windows x64 免安装可执行版本（双击「大航海时代 II.exe」）
├── moontown_showcase_4scenes.mp4     # 4 场景实机演示合并视频（58.56s, 1280×720）
├── README.md
├── LICENSE
├── DESIGN.md
└── ART_BIBLE.md
```

## 快速开始

### 环境要求

- **Node.js 18+** 与 **npm**
- 可选：**Python 3**（资源处理与测试打包）；**JDK 17+ / Android SDK 35 / Gradle 8.x**（Android 打包）

### Web 开发与构建

```bash
npm install
npm run dev      # 默认 http://localhost:8080/
npm run build    # 自动执行 prebuild（预制剧本重建与校验）+ typecheck + vite build
npm run preview
```

### 桌面端打包

```bash
npm run electron:dev
npm run pack:exe     # -> release_exe/win-unpacked/大航海时代 II.exe
npm run pack:linux   # -> release_linux/
npm run pack:mac     # -> release_mac/（需 macOS）
```

## 校验与测试

```bash
npm run typecheck    # 未定义符号、架构分层与 UI 规范检查
npm run test:ui      # 现代 UI 弹窗与全建筑工作台
npm run test:domain  # 经济、舰队与海上规则
npm run test:battle  # 海战结算与单挑回归
npm run test:story   # 本篇剧本、委托与全入口回放比对
npm run test:gaiden  # 外传战役、剧本、舰队布局、决斗与要塞
```

## 项目致谢与说明

- 本仓库基于 [`coldshineb/koukai2`](https://github.com/coldshineb/koukai2) 分支演进，保留全部原逆向工程与核心玩法成果；`feat/moontown-reskin` 分支聚焦美术风格化、现代 UI 重构与桌面成品交付。
- **License**: [Commercial License (All Rights Reserved)](LICENSE)
