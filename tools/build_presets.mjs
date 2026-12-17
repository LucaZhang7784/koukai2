// tools/build_presets.mjs — 生成本篇 6 主角与外传 2 主角全章节预制剧本存档 (uw2-save-v4)
// 通过真实的 Monthly + FleetAI 世界推演、mapnodes 连续航道探索、差异化航海士招募与原版成长曲线构造贴近实机进度的预制存档。
import fs from "node:fs";
import path from "node:path";
import { buildSync } from "esbuild";
import readWorldSeed from "./emu/world_seed.cjs";

const ROOT = process.cwd();
const TMP = path.join(ROOT, "tools/work/presets_bundle.mjs");
const OUT_DIR = path.join(ROOT, "web/assets/presets");
const ASSETS_DIR = path.join(ROOT, "web/assets");

fs.mkdirSync(path.dirname(TMP), { recursive: true });
fs.mkdirSync(OUT_DIR, { recursive: true });

const existingSavedAt = new Map();
for (const f of fs.readdirSync(OUT_DIR)) {
  if (!f.endsWith(".json")) continue;
  const full = path.join(OUT_DIR, f);
  if (f !== "index.json") {
    try {
      const parsed = JSON.parse(fs.readFileSync(full, "utf8"));
      if (parsed?.summary?.savedAt) existingSavedAt.set(f, parsed.summary.savedAt);
    } catch {}
  }
}
const generatedFiles = new Set(["index.json"]);

buildSync({
  stdin: {
    contents: `
      export { GameState } from "./web/src/model/state.ts";
      export { NewGame } from "./web/src/game/newgame.ts";
      export { SeaScene } from "./web/src/scenes/sea.ts";
      export { Monthly } from "./web/src/game/monthly.ts";
      export { Rng } from "./web/src/platform/sys.ts";
      export { createDefaultPrefs } from "./web/src/platform/prefs.ts";
      export { loadPortAssets } from "./web/src/scenes/port/util.ts";
      export {
        DiscoveryFlag,
        FleetFlag,
        GameConst,
        ItemFlag,
        NobleFlag,
        OptionFlag,
        PersonFace,
        PersonFleet,
        PortRegion,
        ShipSlotFlag,
        SkillFlag,
      } from "./web/src/model/flags.ts";
      export { createNamedSaveSlot, validateSaveSlot } from "./web/src/save/format.ts";
      export { requestStoryCrew } from "./web/src/model/story/crew.ts";
      export { writeStoryFlag, writeStoryValue } from "./web/src/model/story/progress.ts";
      export {
        appendTradeLog,
        enlistCrew,
        fillMissingFleetStrengths,
        findShipRecord,
        heroFleet,
        isCapitalPort,
        isComposedPortrait,
        isWorldCellExplored,
        markExploreLocationNode,
        markWorldCellExplored,
        resolvePortOwner,
        setHeroMoney,
        setPartySalaryUnit,
        updateFleetStrength,
        WorldConst,
      } from "./web/src/model/world_helpers.ts";
    `,
    resolveDir: ROOT,
    loader: "ts",
  },
  bundle: true,
  format: "esm",
  platform: "node",
  outfile: TMP,
});

const M = await import("file://" + TMP.replace(/\\/g, "/"));
const {
  GameState,
  NewGame,
  SeaScene,
  Monthly,
  Rng,
  createDefaultPrefs,
  loadPortAssets,
  DiscoveryFlag,
  FleetFlag,
  GameConst,
  ItemFlag,
  NobleFlag,
  OptionFlag,
  PersonFace,
  PersonFleet,
  PortRegion,
  ShipSlotFlag,
  SkillFlag,
  createNamedSaveSlot,
  validateSaveSlot,
  requestStoryCrew,
  writeStoryFlag,
  writeStoryValue,
  appendTradeLog,
  enlistCrew,
  fillMissingFleetStrengths,
  findShipRecord,
  heroFleet,
  isCapitalPort,
  isComposedPortrait,
  isWorldCellExplored,
  markExploreLocationNode,
  markWorldCellExplored,
  resolvePortOwner,
  setHeroMoney,
  setPartySalaryUnit,
  updateFleetStrength,
  WorldConst,
} = M;

// 为 Node 离线推演提供本地静态资源 fetch 垫片
const readAssetJson = rel => JSON.parse(fs.readFileSync(path.join(ASSETS_DIR, rel), "utf8"));
globalThis.fetch = async url => {
  const rel = String(url).replace(/^\.\/assets\//, "").replace(/^web\/assets\//, "");
  return { ok: true, status: 200, json: async () => readAssetJson(rel) };
};

const portAssets = await loadPortAssets({ ASSETS: "./assets" });
const mapNodesRaw = readAssetJson("data/mapnodes.json").nodes ?? [];
const MAP_NODES = mapNodesRaw.map(({ x, y }) => ({ x, y }));

// 构造 mapnodes.json 海洋航路邻接图（用于沿真实航道连片点亮探索海图）
const MAP_ADJ = mapNodesRaw.map(() => []);
for (let i = 0; i < mapNodesRaw.length; i++) {
  for (const nb of mapNodesRaw[i].links ?? []) {
    if (Number.isInteger(nb) && nb >= 0 && nb < mapNodesRaw.length && nb !== i) {
      if (!MAP_ADJ[i].includes(nb)) MAP_ADJ[i].push(nb);
      if (!MAP_ADJ[nb].includes(i)) MAP_ADJ[nb].push(i);
    }
  }
}

function wrapDx(x1, x2) {
  return ((((x2 - x1) % 2160) + 3240) % 2160) - 1080;
}

function nearestMapNode(x, y) {
  let best = 0;
  let bestDist = Infinity;
  for (let i = 0; i < MAP_NODES.length; i++) {
    const dx = wrapDx(x, MAP_NODES[i].x);
    const dy = MAP_NODES[i].y - y;
    const d2 = dx * dx + dy * dy;
    if (d2 < bestDist) {
      bestDist = d2;
      best = i;
    }
  }
  return best;
}

function bfsMapNodePath(startNode, endNode) {
  if (startNode === endNode) return [startNode];
  const prev = new Int16Array(MAP_NODES.length).fill(-1);
  prev[startNode] = startNode;
  const q = [startNode];
  let head = 0;
  while (head < q.length) {
    const cur = q[head++];
    for (const nb of MAP_ADJ[cur]) {
      if (prev[nb] !== -1) continue;
      prev[nb] = cur;
      if (nb === endNode) {
        const pathOut = [];
        let p = endNode;
        while (p !== startNode) {
          pathOut.push(p);
          p = prev[p];
        }
        pathOut.push(startNode);
        pathOut.reverse();
        return pathOut;
      }
      q.push(nb);
    }
  }
  return [startNode, endNode];
}

function paintWorldPoint(m, x, y, radius = 1) {
  const wx = ((Math.round(x) % 2160) + 2160) % 2160;
  const wy = Math.max(0, Math.min(1079, Math.round(y)));
  const cx0 = Math.floor(wx / 24);
  const cy0 = Math.trunc(wy / 24);
  for (let dy = -radius; dy <= radius; dy++) {
    for (let dx = -radius; dx <= radius; dx++) {
      const cx = (cx0 + dx + 90) % 90;
      const cy = Math.max(0, Math.min(44, cy0 + dy));
      if (!isWorldCellExplored(m, cx, cy)) markWorldCellExplored(m, cx, cy);
    }
  }
}

function paintSeaRouteBetweenPorts(m, portA, portB) {
  const pA = m.port(portA);
  const pB = m.port(portB);
  const nA = nearestMapNode(pA.x, pA.y);
  const nB = nearestMapNode(pB.x, pB.y);
  const nodePath = bfsMapNodePath(nA, nB);
  const waypoints = [{ x: pA.x, y: pA.y }, ...nodePath.map(idx => MAP_NODES[idx]), { x: pB.x, y: pB.y }];
  for (const idx of nodePath) markExploreLocationNode(m, idx);
  for (let i = 0; i < waypoints.length - 1; i++) {
    const a = waypoints[i];
    const b = waypoints[i + 1];
    const dx = wrapDx(a.x, b.x);
    const dy = b.y - a.y;
    const dist = Math.hypot(dx, dy);
    const steps = Math.max(1, Math.ceil(dist / 12));
    for (let s = 0; s <= steps; s++) {
      const t = s / steps;
      paintWorldPoint(m, a.x + dx * t, a.y + dy * t, 1);
    }
  }
}

const noop = () => {};
const stubProxy = (overrides = {}) => new Proxy(overrides, { get: (t, k) => (k in t ? t[k] : noop) });

const HERO_DEFS = [
  {
    campaign: "uw2",
    heroId: 0,
    name: "约翰·法雷尔",
    given: "约翰",
    family: "法雷尔",
    storyFile: "scenario/story1.json",
    archetype: "explorer",
    ownNation: 0,
    preferredNations: [0, 4, 5],
    flagshipName: "海卢梅思2世",
    ch1ShipType: 5,
    skillsOrder: [SkillFlag.NEGOTIATE, SkillFlag.SURVEY, SkillFlag.CARTOGRAPHY, SkillFlag.ACCOUNTING, SkillFlag.GUNNERY],
    fleetPools: [
      [5],
      [11, 8, 5],
      [10, 11, 14, 19],
      [15, 16, 14, 10, 11],
      [15, 16, 20, 14, 15, 16, 17],
    ],
  },
  {
    campaign: "uw2",
    heroId: 1,
    name: "卡特琳娜·艾兰茨",
    given: "卡特琳娜",
    family: "艾兰茨",
    storyFile: "scenario/story2.json",
    archetype: "combat",
    ownNation: 6,
    preferredNations: [6, 0, 3, 4],
    flagshipName: "瑞贝尔",
    ch1ShipType: 10,
    skillsOrder: [SkillFlag.GUNNERY, SkillFlag.SURVEY, SkillFlag.NEGOTIATE, SkillFlag.CARTOGRAPHY, SkillFlag.ACCOUNTING],
    fleetPools: [
      [10],
      [10, 9, 14],
      [14, 10, 19, 9],
      [15, 20, 14, 10, 15],
      [22, 15, 20, 14, 15, 20, 14],
    ],
  },
  {
    campaign: "uw2",
    heroId: 2,
    name: "奥托·斯宾诺拉",
    given: "奥托",
    family: "斯宾诺拉",
    storyFile: "scenario/story3.json",
    archetype: "combat",
    ownNation: 3,
    preferredNations: [3, 5, 0],
    flagshipName: "巴克斯",
    ch1ShipType: 10,
    skillsOrder: [SkillFlag.GUNNERY, SkillFlag.SURVEY, SkillFlag.NEGOTIATE, SkillFlag.ACCOUNTING, SkillFlag.CARTOGRAPHY],
    fleetPools: [
      [10],
      [10, 14, 9],
      [15, 14, 10, 19, 14],
      [15, 22, 14, 15, 10, 14],
      [22, 15, 22, 14, 15, 20, 14],
    ],
  },
  {
    campaign: "uw2",
    heroId: 3,
    name: "恩斯特·洛佩斯",
    given: "恩斯特",
    family: "洛佩斯",
    storyFile: "scenario/story4.json",
    archetype: "explorer",
    ownNation: 5,
    preferredNations: [5, 3, 0],
    flagshipName: "梅尔卡特",
    ch1ShipType: 5,
    skillsOrder: [SkillFlag.CARTOGRAPHY, SkillFlag.SURVEY, SkillFlag.NEGOTIATE, SkillFlag.ACCOUNTING, SkillFlag.GUNNERY],
    fleetPools: [
      [5],
      [19, 11, 13],
      [19, 11, 14, 10],
      [15, 16, 19, 14, 11],
      [15, 16, 19, 14, 17, 16],
    ],
  },
  {
    campaign: "uw2",
    heroId: 4,
    name: "皮耶德·康迪",
    given: "皮耶德",
    family: "康迪",
    storyFile: "scenario/story5.json",
    archetype: "explorer",
    ownNation: 4,
    preferredNations: [4, 0, 2],
    flagshipName: "法尔孔",
    ch1ShipType: 5,
    skillsOrder: [SkillFlag.SURVEY, SkillFlag.CARTOGRAPHY, SkillFlag.NEGOTIATE, SkillFlag.ACCOUNTING, SkillFlag.GUNNERY],
    fleetPools: [
      [5],
      [11, 19, 13],
      [20, 11, 14, 19],
      [20, 15, 14, 16, 11],
      [20, 15, 16, 14, 17, 20],
    ],
  },
  {
    campaign: "uw2",
    heroId: 5,
    name: "阿兰·维斯特",
    given: "阿兰",
    family: "维斯特",
    storyFile: "scenario/story6.json",
    archetype: "merchant",
    ownNation: 2,
    preferredNations: [2, 4, 0],
    flagshipName: "友谊",
    ch1ShipType: 5,
    skillsOrder: [SkillFlag.ACCOUNTING, SkillFlag.NEGOTIATE, SkillFlag.SURVEY, SkillFlag.CARTOGRAPHY, SkillFlag.GUNNERY],
    fleetPools: [
      [5],
      [10, 8, 11],
      [16, 10, 20, 11],
      [16, 16, 15, 20, 10],
      [16, 16, 15, 20, 16, 15],
    ],
  },
  {
    campaign: "gaiden",
    heroId: 0,
    name: "米兰达·贝尔蒂",
    given: "米兰达",
    family: "贝尔蒂",
    storyFile: "gaiden/scenario/story1.json",
    seedFile: "gaiden/data/world_miranda.json",
    archetype: "explorer",
    ownNation: 4,
    preferredNations: [4, 0, 5],
    flagshipName: "南风",
    ch1ShipType: 5,
    skillsOrder: [SkillFlag.ACCOUNTING, SkillFlag.SURVEY, SkillFlag.CARTOGRAPHY, SkillFlag.NEGOTIATE, SkillFlag.GUNNERY],
    fleetPools: [
      [5],
      [11, 13, 8],
      [20, 11, 14, 19],
      [20, 15, 14, 16, 11],
      [20, 15, 16, 14, 17, 20],
    ],
  },
  {
    campaign: "gaiden",
    heroId: 1,
    name: "萨尔瓦多·雷斯",
    given: "萨尔瓦多",
    family: "雷斯",
    storyFile: "gaiden/scenario/story2.json",
    seedFile: "gaiden/data/world_salvador.json",
    archetype: "combat",
    ownNation: 6,
    preferredNations: [6, 2, 1, 4],
    flagshipName: "胜利者",
    ch1ShipType: 19,
    skillsOrder: [SkillFlag.GUNNERY, SkillFlag.SURVEY, SkillFlag.NEGOTIATE, SkillFlag.CARTOGRAPHY, SkillFlag.ACCOUNTING],
    fleetPools: [
      [19],
      [19, 14, 10],
      [15, 20, 14, 19, 10],
      [22, 20, 15, 14, 20, 15],
      [22, 20, 15, 22, 14, 20, 23],
    ],
  },
];

const CHAPTER_META = {
  // 本篇 0: 约翰·法雷尔
  uw2_h0_c00: { title: "启程里斯本", desc: "奉父亲莱昂公爵之命寻找普莱斯特·约翰国，在里斯本结识洛克、恩里克与多明戈，筹备首航。" },
  uw2_h0_c01: { title: "营救多明戈", desc: "发现同伴多明戈失踪并查明其王子身份，一路追寻线索将其救出并护送回里斯本王宫。" },
  uw2_h0_c02: { title: "卡特琳娜追击", desc: "海上遭遇卡特琳娜伏击，在伊斯坦堡与中东港口周旋脱身，同时协助打听萨莎下落。" },
  uw2_h0_c03: { title: "马沙华防卫战", desc: "远航至红海马沙华，结识麦克白并卷入当地防卫战，迎战来犯敌舰。" },
  uw2_h0_c04: { title: "东航寻踪路琪亚", desc: "路琪亚遭绑架，恩里克请求东航日本，舰队向长崎等东方海域追查线索。" },
  uw2_h0_c05: { title: "决战马丁内斯", desc: "追踪至界港与远海，与卡特琳娜联手营救路琪亚，在最终海战与单挑中击败马丁内斯。", port: 98 },

  // 本篇 1: 卡特琳娜·艾兰茨
  uw2_h1_c00: { title: "叛离塞维尔", desc: "获悉哥哥舰队遇袭内幕，与桑多中尉在塞维尔夺船「瑞贝尔」脱逃，踏上复仇之路。" },
  uw2_h1_c01: { title: "艾泽格围剿", desc: "遭西班牙司令艾泽格率舰队围捕，激战突围并收服海盗安德鲁·纪德加入麾下。" },
  uw2_h1_c02: { title: "追查法雷尔之子", desc: "从港口传闻中得知莱昂公爵之子约翰已出海，开始搜寻其行踪。" },
  uw2_h1_c03: { title: "港口仗义相助", desc: "途中遇人遭围攻出手解围，继续在各地王宫与码头打听法雷尔家族动向。" },
  uw2_h1_c04: { title: "佩罗的情报", desc: "通过佩罗获取约翰行踪与关键线索，在各地酒馆与王宫间追查真相。" },
  uw2_h1_c05: { title: "休达与亚力山卓追踪", desc: "循线追至里斯本、休达与亚力山卓，逐步揭开马丁内斯幕后阴谋并与敌舰交锋。" },
  uw2_h1_c06: { title: "马沙华并肩守城", desc: "追抵红海马沙华，得知约翰守城经历并与其并肩击退敌舰，化解旧怨。" },
  uw2_h1_c07: { title: "联手终结阴谋", desc: "赴里斯本面见公爵夫人，与约翰联手营救路琪亚，在最终海战与单挑中清算马丁内斯。" },

  // 本篇 2: 奥托·斯宾诺拉
  uw2_h2_c00: { title: "英王密令与潜入塞维尔", desc: "接受亨利八世私掠密令，与马休在伦敦整备后潜入塞维尔侦察西班牙舰队动向。" },
  uw2_h2_c01: { title: "神秘商船跟踪", desc: "航行途中遭可疑商船尾随，在港口调查并在海上迎战来袭敌舰。" },
  uw2_h2_c02: { title: "密会卡特琳娜", desc: "获知卡特琳娜行踪并设法与其在港口会面交涉，商讨对抗西班牙舰队之策。" },
  uw2_h2_c03: { title: "伦敦酒馆探情", desc: "返回伦敦酒馆打探军情，围绕西班牙舰队的新动向展开调查与备战。" },
  uw2_h2_c04: { title: "受领终极王命", desc: "奉亨利八世召见返回伦敦王宫受领军令，出击迎战西班牙主力舰队。" },
  uw2_h2_c05: { title: "决战艾泽格", desc: "在酒馆与王宫敲定决战部署，率领英国私掠舰队与艾泽格舰队展开最终较量。" },

  // 本篇 3: 恩斯特·洛佩斯
  uw2_h3_c00: { title: "梅尔卡特之托", desc: "在阿姆斯特丹受地理学家梅尔卡特所托，与路德·斯塔特驾「梅尔卡特」号启程测绘海图。" },
  uw2_h3_c01: { title: "海图初成扬名", desc: "首批测绘成果在欧洲大获成功，继续远航探索未知海域并向梅尔卡特汇报。" },
  uw2_h3_c02: { title: "结识少女劳拉", desc: "带着神秘少女劳拉拜访梅尔卡特，一边推进世界地图绘制一边探寻她的身世。" },
  uw2_h3_c03: { title: "世界地图风靡", desc: "梅尔卡特地图在各国出版热销，舰队筹备跨越印度洋、深入东方的远航。" },
  uw2_h3_c04: { title: "东航长安寻亲", desc: "循着黄金之国与东亚线索一路东行至长安，解开劳拉身世之谜并完成环球测绘。" },

  // 本篇 4: 皮耶德·康迪
  uw2_h4_c00: { title: "热那亚举债与受助", desc: "在热那亚与好友凯麦隆筹款还债，赴里斯本获公爵夫人资助，驾「法尔孔」号出海。" },
  uw2_h4_c01: { title: "金质奖章之谜", desc: "途中听闻神秘的「金质奖章」传闻，在各地酒馆与码头搜集探险线索。" },
  uw2_h4_c02: { title: "寻访圣人手杖", desc: "拿到圣人手杖藏宝图，经占卜师与酒馆指引远赴红海马沙华追寻秘宝。" },
  uw2_h4_c03: { title: "黄金国与东航寻踪", desc: "深入南美追查黄金国并在海上救起遇险者，随后远航日本与东亚揭晓真相。" },

  // 本篇 5: 阿兰·维斯特
  uw2_h5_c00: { title: "伊斯坦堡筹资启航", desc: "在伊斯坦堡与萨达姆借贷筹资，购得商船「友谊」号，踏上经商与寻找妹妹萨莎之旅。" },
  uw2_h5_c01: { title: "偿债与初获声望", desc: "在伊斯坦堡清偿酒馆、银行旧债，逐步建立商业信用并持续打听萨莎下落。" },
  uw2_h5_c02: { title: "重逢萨莎的线索", desc: "应对战时商税与海上袭击，找到酷似妹妹的少女萨莎并努力取得她的信任。" },
  uw2_h5_c03: { title: "远航界港寻皮耶德", desc: "经银行出纳拉迪楠提示，为查证身世信物远航至日本界港寻访冒险家皮耶德。" },
  uw2_h5_c04: { title: "苏丹召见与信物", desc: "受奥斯曼苏丹召见，为向萨莎证明亲兄身份而奔走寻找关键信物。" },
  uw2_h5_c05: { title: "兄妹团聚购置宅邸", desc: "战云之下妥善安置萨莎，筹足巨款向夏洛克行长买下伊斯坦堡大宅，迎来团圆。" },

  // 外传 0: 米兰达·贝尔蒂
  gaiden_h0_c00: { title: "热那亚追夫启程", desc: "听闻皮耶德出海，在热那亚拉上青梅竹马托尼，筹得帆船「南风」号扬帆追寻。" },
  gaiden_h0_c01: { title: "那不勒斯结识朱亚诺", desc: "前往那不勒斯拜访朱亚诺教授，接下地图与遗迹调查委托，正式踏上冒险之路。" },
  gaiden_h0_c02: { title: "狮身人面像首航", desc: "启程前往埃及一带调查狮身人面像，完成初次远航勘察并向教授复命。" },
  gaiden_h0_c03: { title: "英伦圣杯调查", desc: "奉教授之托赴伦敦酒馆打探圣杯线索，体验登陆探索并遭遇海盗伏击。", port: 29 },
  gaiden_h0_c04: { title: "获封爵位与新动向", desc: "凭借发现物获封爵位、受到热那亚总督嘉奖，并打听到皮耶德的最新去向。" },
  gaiden_h0_c05: { title: "韦拉克路斯救人", desc: "海上出手相助遇险少女，远航新大陆韦拉克路斯追查烟雾岛与玛雅遗迹线索。" },
  gaiden_h0_c06: { title: "阿姆斯特丹与非洲考据", desc: "赴阿姆斯特丹红鲸亭打听恩斯特下落，循线索向好望角与马达加斯加进发。" },
  gaiden_h0_c07: { title: "印度湿婆神像之谜", desc: "携带同伴卡秋帕深入印度洋，在各地酒馆搜集湿婆神像与印度奇观情报。" },
  gaiden_h0_c08: { title: "新大陆特产采购", desc: "奉教授之命赴危险港口采购稀缺特产，途中险象环生并初次品尝咖喱。" },
  gaiden_h0_c09: { title: "马萨瓦追踪皮耶德", desc: "经玛琪露塔与里斯本情报追踪至红海马萨瓦，在旅馆与码头探寻皮耶德踪迹。" },
  gaiden_h0_c10: { title: "东航大明与日本长崎", desc: "突破大明海禁并抵达日本长崎与界港，在酒馆与旅馆中卷入当地风波。" },
  gaiden_h0_c11: { title: "教授的奇梦委托", desc: "返回那不勒斯听取朱亚诺教授的奇异梦境，展开新一轮秘宝线索调查。" },
  gaiden_h0_c12: { title: "太阳石封印与终章", desc: "声望超越皮耶德后赴韦拉克路斯酒馆汇合，直奔封印湖决战并封印太阳石。", port: 49, sec: 6 },

  // 外传 1: 萨尔瓦多·雷斯
  gaiden_h1_c00: { title: "阿尔及尔违令出战", desc: "擅自出战遭黑胡子希尔顿斥责，获赠「胜利者」号与土耳其弯刀，开启海盗生涯。" },
  gaiden_h1_c01: { title: "塞维利亚初试锋芒", desc: "袭击商船积累海盗名声，按父亲派来的密使指引前往塞维利亚周边活动。" },
  gaiden_h1_c02: { title: "休达酒馆密探", desc: "遭阿尔及尔据点禁入，前往休达酒馆打探新目标与海上情报。" },
  gaiden_h1_c03: { title: "那不勒斯伏击雅各布", desc: "赴那不勒斯海域搜寻并截击雅各布舰队，途中与米兰达一行不期而遇。" },
  gaiden_h1_c04: { title: "首次缴纳贡金", desc: "遭遇总部催收贡金，继续劫掠商船扩充实力以赢得希尔顿重视。" },
  gaiden_h1_c05: { title: "讨伐风波与挽回声望", desc: "阿尔及尔派约克抢先立功，萨尔瓦多受命出击以挽回海盗声望。" },
  gaiden_h1_c06: { title: "北欧追击沃尔格·阿里", desc: "经休达与里斯本获取高价情报，一路北上斯德哥尔摩追击沃尔格·阿里。", port: 26 },
  gaiden_h1_c07: { title: "截击奥斯曼舰队", desc: "围绕阿尔金与休达追踪奥斯曼舰队动向，迎战增援舰队夺取海战胜利。", port: 26 },
  gaiden_h1_c08: { title: "归港受冷与新冲突", desc: "击溃奥斯曼舰队凯旋却遭冷遇，在休达与港口遭遇挑衅冲突。" },
  gaiden_h1_c09: { title: "新大陆追寻卡特琳娜", desc: "远赴新大陆海域搜寻活跃中的海盗卡特琳娜并展开海上交锋。", port: 48 },
  gaiden_h1_c10: { title: "红港潜行与突围", desc: "违抗待命命令在阿尔及尔与汉堡一带暗中侦察，深夜潜行并迎战拦截舰队。" },
  gaiden_h1_c11: { title: "东航泉州长崎寻火药", desc: "跨越好望角与印度洋，深入大明泉州与日本长崎打听新型火药下落。" },
  gaiden_h1_c12: { title: "交付火药与备战尼科西亚", desc: "将火药运抵汉堡交予沃尔夫博士，新型火炮完工，阿尔及尔宣布对尼科西亚开战。" },
  gaiden_h1_c13: { title: "新大陆催贡与英雄门槛", desc: "再次遭遇总部催缴贡金，为获得参加尼科西亚大战的资格而提升海盗威名。" },
  gaiden_h1_c14: { title: "奇袭尼科西亚夏洛克", desc: "潜入尼科西亚与托哥会合，在造船厂与酒馆摸清敌情后迎战夏洛克舰队。" },
  gaiden_h1_c15: { title: "战后归返与质询", desc: "击破夏洛克后得知同伴受牵连，决定返回阿尔及尔向养父希尔顿当面问明真相。" },
  gaiden_h1_c16: { title: "追寻传说之铠", desc: "赴那不勒斯、卑尔根与波尔多调查传说之铠与龙鳞线索，与神秘女盗再会。" },
  gaiden_h1_c17: { title: "突围英国舰队", desc: "海上突遭舰队合围，强行突围击退英国舰队后全速追击阿尔及尔主力。" },
  gaiden_h1_c18: { title: "卡特琳娜伏击战", desc: "再次陷入海上包围圈，与出动的卡特琳娜舰队正面交锋。" },
  gaiden_h1_c19: { title: "汉堡重逢里奥诺", desc: "追抵斯德哥尔摩与汉堡造船厂，与失散的里奥诺重逢并直面希尔顿追兵。" },
  gaiden_h1_c20: { title: "里斯本线索与终极决战", desc: "在里斯本与卡宴寻访生还海员与沃尔夫博士，引出阿尔及尔主力迎来最终海上决战。" },
};

// 外传米兰达 ch0 必定解锁的 10 个剧情发现物与按章汇报顺序
const MIRANDA_STORY_DISCOVERIES = [2, 87, 20, 60, 24, 33, 77, 68, 85, 61];
const MIRANDA_REPORTED_BY_CHAPTER = [
  { minChap: 3, ids: [2] },
  { minChap: 4, ids: [87] },
  { minChap: 5, ids: [20] },
  { minChap: 6, ids: [60] },
  { minChap: 8, ids: [24] },
  { minChap: 11, ids: [85, 33] },
  { minChap: 12, ids: [77] },
];

function resolveChapterPlan(heroDef, chapNo, ratio) {
  const { campaign, heroId, archetype } = heroDef;
  const isCombat = archetype === "combat";
  const isExplorer = archetype === "explorer";

  let primaryFame = Math.round(1800 + Math.pow(ratio, 1.25) * 43000);
  let rank = Math.max(1, Math.min(8, Math.round(1 + ratio * 7)));
  let money = Math.round(25000 + Math.pow(ratio, 1.55) * 650000);
  let bank = Math.round(Math.pow(ratio, 1.8) * 500000);
  let simMonths = chapNo === 1 ? 2 : Math.max(4, Math.round(3 + ratio * 30));
  let shipCount =
    chapNo === 1
      ? 1
      : ratio <= 0.28
        ? 2
        : ratio <= 0.48
          ? 3
          : ratio <= 0.68
            ? (isCombat ? 5 : 4)
            : ratio <= 0.85
              ? (isCombat ? 6 : 5)
              : (isCombat ? 7 : 6);
  let navLevel = Math.round(isExplorer ? 5 + ratio * 32 : 4 + ratio * 25);
  let battleLevel = Math.round(isCombat ? 6 + ratio * 32 : 3 + ratio * 22);
  let ottomanAlliedPorts = 0;

  if (campaign === "uw2") {
    switch (heroId) {
      case 0: {
        const f = [0, 2600, 9500, 18500, 32500, 43500];
        const r = [0, 1, 2, 4, 6, 8];
        const s = [0, 1, 3, 4, 5, 7];
        const mo = [0, 2, 8, 15, 22, 30];
        primaryFame = f[chapNo] ?? primaryFame;
        rank = r[chapNo] ?? rank;
        shipCount = s[chapNo] ?? shipCount;
        simMonths = mo[chapNo] ?? simMonths;
        break;
      }
      case 1: {
        const f = [0, 1200, 2600, 5200, 9500, 14000, 22000, 36000];
        const r = [0, 1, 2, 3, 4, 5, 6, 7];
        const s = [0, 1, 2, 3, 4, 5, 6, 7];
        const mo = [0, 2, 6, 10, 14, 18, 24, 30];
        primaryFame = f[chapNo] ?? primaryFame;
        rank = r[chapNo] ?? rank;
        shipCount = s[chapNo] ?? shipCount;
        simMonths = mo[chapNo] ?? simMonths;
        break;
      }
      case 2: {
        const f = [0, 2500, 7500, 22000, 32500, 42000];
        const r = [0, 1, 3, 5, 6, 8];
        const s = [0, 1, 3, 5, 6, 7];
        const mo = [0, 2, 8, 16, 24, 30];
        primaryFame = f[chapNo] ?? primaryFame;
        rank = r[chapNo] ?? rank;
        shipCount = s[chapNo] ?? shipCount;
        simMonths = mo[chapNo] ?? simMonths;
        if (chapNo === 3) money = Math.max(money, 180000);
        break;
      }
      case 3: {
        const f = [0, 2200, 8000, 23500, 43000];
        const r = [0, 1, 3, 5, 7];
        const s = [0, 1, 3, 4, 6];
        const mo = [0, 2, 10, 20, 30];
        primaryFame = f[chapNo] ?? primaryFame;
        rank = r[chapNo] ?? rank;
        shipCount = s[chapNo] ?? shipCount;
        simMonths = mo[chapNo] ?? simMonths;
        break;
      }
      case 4: {
        const f = [0, 3200, 14500, 42500];
        const r = [0, 1, 4, 7];
        const s = [0, 1, 4, 6];
        const mo = [0, 3, 14, 28];
        primaryFame = f[chapNo] ?? primaryFame;
        rank = r[chapNo] ?? rank;
        shipCount = s[chapNo] ?? shipCount;
        simMonths = mo[chapNo] ?? simMonths;
        break;
      }
      case 5: {
        const f = [0, 3500, 12000, 24000, 34000, 44000];
        const r = [0, 1, 2, 4, 6, 8];
        const s = [0, 1, 3, 4, 5, 6];
        const mo = [0, 2, 9, 17, 25, 32];
        const cash = [0, 120000, 1180000, 750000, 1650000, 3400000];
        const allied = [0, 0, 0, 32, 52, 55];
        primaryFame = f[chapNo] ?? primaryFame;
        rank = r[chapNo] ?? rank;
        shipCount = s[chapNo] ?? shipCount;
        simMonths = mo[chapNo] ?? simMonths;
        money = cash[chapNo] ?? money;
        bank = Math.round(ratio * 900000);
        ottomanAlliedPorts = allied[chapNo] ?? 0;
        break;
      }
    }
  } else if (campaign === "gaiden") {
    if (heroId === 0) {
      const f = [0, 400, 1200, 2600, 4200, 5600, 6800, 8800, 12500, 18000, 27500, 33500, 46500];
      const r = [0, 1, 1, 1, 1, 2, 2, 3, 4, 5, 6, 7, 8];
      const s = [0, 1, 2, 2, 3, 3, 4, 4, 5, 5, 6, 6, 6];
      const mo = [0, 2, 4, 6, 8, 11, 14, 17, 20, 23, 27, 30, 34];
      primaryFame = f[chapNo] ?? primaryFame;
      rank = r[chapNo] ?? rank;
      shipCount = s[chapNo] ?? shipCount;
      simMonths = mo[chapNo] ?? simMonths;
      if (chapNo >= 3) money = Math.max(money, 45000);
    } else if (heroId === 1) {
      const f = [
        0, 2400, 4600, 6500, 8200, 10200, 12200, 14200, 16200, 18200,
        21800, 24200, 26500, 29000, 32200, 34200, 37200, 39800, 42200, 44500, 48000,
      ];
      const r = [
        0, 1, 1, 1, 1, 1, 1, 1, 1, 1,
        2, 2, 2, 2, 3, 3, 3, 3, 3, 3, 3,
      ];
      const s = [
        0, 1, 2, 2, 3, 3, 4, 4, 4, 5,
        5, 5, 5, 6, 6, 6, 6, 7, 7, 7, 7,
      ];
      const mo = [
        0, 2, 4, 6, 8, 10, 12, 14, 16, 18,
        20, 22, 24, 26, 28, 30, 32, 34, 36, 38, 40,
      ];
      primaryFame = f[chapNo] ?? primaryFame;
      rank = r[chapNo] ?? rank;
      shipCount = s[chapNo] ?? shipCount;
      simMonths = mo[chapNo] ?? simMonths;
      if (chapNo === 6) money = Math.max(money, 60000);
    }
  }

  return {
    primaryFame,
    rank,
    money,
    bank,
    simMonths,
    shipCount,
    navLevel,
    battleLevel,
    ottomanAlliedPorts,
  };
}

function hasStoryProgress(node) {
  if (!node || typeof node !== "object") return false;
  if (Array.isArray(node)) return node.some(hasStoryProgress);
  if (
    node.op === "next_section" ||
    node.op === "next_chapter" ||
    node.op === "ending" ||
    node.op === "sea_fortress_battle" ||
    node.op === "voyage_to_algiers"
  ) {
    return true;
  }
  return Object.values(node).some(hasStoryProgress);
}

function collectProgressPorts(section) {
  const out = [];
  if (!section) return out;
  const handlers = section.handlers ?? {};
  for (const tr of section.triggers ?? []) {
    const port = Number(tr.port);
    if (!Number.isInteger(port) || port < 0 || port >= 130) continue;
    const hv = handlers[tr.handler];
    if (!hv || !hasStoryProgress(hv)) continue;
    if (!out.includes(port)) out.push(port);
  }
  return out;
}

function resolveChapterPort(chapObj, homePort) {
  const sections = (chapObj.sections ?? []).filter(Boolean);
  const s0ProgPorts = collectProgressPorts(sections[0]);
  if (s0ProgPorts.length > 0) {
    const nonHome = s0ProgPorts.find(p => p !== homePort);
    return nonHome ?? s0ProgPorts[0];
  }
  const allProgPorts = [];
  for (const sec of sections) {
    for (const p of collectProgressPorts(sec)) {
      if (!allProgPorts.includes(p)) allProgPorts.push(p);
    }
  }
  if (allProgPorts.length > 0) {
    const nonHome = allProgPorts.find(p => p !== homePort);
    return nonHome ?? allProgPorts[0];
  }
  return homePort;
}

function resolveCannonType(heroDef, chapNo, ratio, isFlagship) {
  if (heroDef.campaign === "gaiden") {
    if (heroDef.heroId === 1 && chapNo >= 13) return 7; // 萨尔瓦多第 12 章交付火药后解锁重加农炮
    if (ratio >= 0.7) return 6; // 散弹炮
    if (ratio >= 0.4) return 4; // 曲射炮
    return 2; // 轻加农炮
  }
  if (ratio >= 0.85 && heroDef.archetype === "combat") return isFlagship ? 7 : 6; // 臼炮 / 散弹炮
  if (ratio >= 0.65) return 6;
  if (ratio >= 0.35) return 4;
  return 2;
}

function pickShipTypesForFleet(heroDef, chapNo, shipCount, ratio) {
  if (chapNo === 1) return [heroDef.ch1ShipType];
  const pools = heroDef.fleetPools;
  const tierIdx = Math.min(pools.length - 1, Math.max(1, Math.floor(ratio * pools.length)));
  const pool = pools[tierIdx];
  const out = [];
  for (let i = 0; i < shipCount; i++) {
    out.push(pool[i % pool.length]);
  }
  return out;
}

function resolveFigurehead(ratio, isFlagship, rng) {
  // 船首像编号 0..9: 海兽(0)、船长(1)、独角兽(2)、狮子(3)、鹰(4)、伟人(5)、海神(6)、海龙(7)、天使(8)、女神(9)
  if (ratio < 0.2) return isFlagship ? 1 + rng.random(2) : 0;
  if (ratio < 0.5) return isFlagship ? 3 + rng.random(3) : 1 + rng.random(3);
  if (ratio < 0.8) return isFlagship ? 6 + rng.random(3) : 3 + rng.random(4);
  return isFlagship ? 8 + rng.random(2) : 5 + rng.random(4);
}

const HULL_SUFFIX = ["", "二号", "三号", "四号", "五号", "六号", "七号"];

function assignShipToSlot(m, fl, slotIdx, shipTypeId, shipDisplayName, captainId, cannonType, figurehead, isCombat, exactCh1Compat, rng) {
  const stype = m.shipType(shipTypeId);
  const tmpl = m.ship(shipTypeId + 0x28);
  const shipIdx = findShipRecord(m);
  if (shipIdx < 0) throw new Error(`预设第 ${slotIdx} 船没有可用的船只记录`);

  const ship = m.ship(shipIdx);
  ship.name = shipDisplayName || tmpl.name;
  ship.type = shipTypeId;
  ship.flags = tmpl.flags;
  ship.maxGuns = tmpl.maxGuns;
  ship.maxCrew = tmpl.maxCrew;
  ship.maxCargo = Math.max(0, stype.capacity - ship.maxGuns - ship.maxCrew);

  const sv = fl.shipSlot(slotIdx);
  const durFactor = exactCh1Compat ? 0.9 : 0.86 + rng.random(12) / 100;
  const dur = Math.max(10, Math.min(stype.durability, Math.trunc(stype.durability * durFactor)));
  sv.maxDurability = dur;
  sv.durability = dur;
  sv.turn = stype.turn;
  sv.propulsion = stype.propulsion;
  const gunJitter = exactCh1Compat ? 0 : (rng.random(11) - 5) / 100;
  const crewJitter = exactCh1Compat ? 0 : (rng.random(9) - 4) / 100;
  const gunRatio = Math.max(0.45, Math.min(1, (isCombat ? 0.88 : 0.68) + gunJitter));
  const crewRatio = Math.max(0.5, Math.min(0.96, (isCombat ? 0.84 : 0.7) + crewJitter));
  sv.guns = Math.min(ship.maxGuns, Math.max(5, Math.round(ship.maxGuns * gunRatio)));
  sv.crew = Math.min(ship.maxCrew, Math.max(stype.minCrew + 10, Math.round(ship.maxCrew * crewRatio)));
  sv.ship = shipIdx;
  sv.flags = ShipSlotFlag.ACTIVE | (cannonType & ShipSlotFlag.CANNON_MASK);

  const cs = m.crewSlot(slotIdx);
  const maxCargo = Math.max(20, ship.maxCargo);
  const waterUnits = Math.min(Math.floor(maxCargo * 0.32), 60) * 10;
  const foodUnits = Math.min(Math.floor(maxCargo * 0.32), 60) * 10;
  const material = Math.min(Math.floor(maxCargo * 0.12), 25);
  const ammo = Math.min(Math.floor(maxCargo * (isCombat ? 0.18 : 0.12)), 40);
  cs.water = waterUnits;
  cs.food = foodUnits;
  cs.material = material;
  cs.ammo = ammo;
  cs.navRatio = exactCh1Compat ? 25 : 25 + rng.random(16);
  cs.lookRatio = exactCh1Compat ? 50 : 35 + rng.random(21);
  cs.loadTotal = Math.floor(waterUnits / 10) + Math.floor(foodUnits / 10) + material + ammo;
  cs.captain = captainId;
  cs.morale = exactCh1Compat ? 90 : 88 + rng.random(11);
  cs.figurehead = figurehead;
  for (let k = 0; k < GameConst.CARGO_SLOTS; k++) {
    cs.setCargoGoods(k, null);
    cs.setCargoAmts(k, 0);
  }
  return ship.name;
}

// 按原版实机升级曲线成长属性：航海等级只涨 0..3（统御/航海/知识/直觉），战斗等级只涨 0/4/5（统御/勇气/剑术），绝不乱改魅力(6)或强刷全 100
function growPersonLikeRealPlay(p, targetNavLv, targetBatLv, rng) {
  const navGain = Math.max(0, targetNavLv - p.navLevel);
  const batGain = Math.max(0, targetBatLv - p.battleLevel);
  p.navLevel = Math.max(p.navLevel, targetNavLv);
  p.battleLevel = Math.max(p.battleLevel, targetBatLv);

  const add = (idx, steps, chancePct) => {
    let cur = p.getStats(idx);
    for (let i = 0; i < steps; i++) {
      if (rng.random(100) < chancePct) cur = Math.min(100, cur + 1 + rng.random(2));
    }
    p.setStats(idx, cur);
  };
  // 真实游戏中每升 1 级平均 +0.6~0.9 点（并非每级必满），后期自然呈现高低错落的真实面板
  add(0, Math.round((navGain + batGain) * 0.35), 48); // 统御力
  add(1, navGain, 55); // 航海术
  add(2, navGain, 45); // 知识
  add(3, navGain, 42); // 直觉
  add(4, batGain, 55); // 勇气
  add(5, batGain, 52); // 剑术

  // 写入符合当前等级的真实残余经验，避免人物面板和占卜师总是 0 经验
  const navNeed = Math.min(p.navLevel, 18) * Math.min(p.navLevel, 18) * 30;
  const batNeed = Math.min(p.battleLevel, 18) * Math.min(p.battleLevel, 18) * 30;
  p.navExp = Math.min(60000, Math.round(navNeed * (0.12 + rng.random(72) / 100)));
  p.battleExp = Math.min(60000, Math.round(batNeed * (0.12 + rng.random(72) / 100)));
}

function findFreePartySlot(m) {
  for (let i = 0; i < GameConst.PARTY_SLOTS; i++) {
    if (m.partyCrew(i) === null) return i;
  }
  return -1;
}

// 招募酒馆航海士（避开主角 0..5、海盗头目 60..68、剧情人物 69..78），按主角国籍倾向、海域与职责差异化选拔
const RESERVED_PERSON_IDS = new Set([0, 1, 2, 3, 4, 5, 60, 61, 62, 63, 64, 65, 66, 67, 68, 69, 70, 71, 72, 73, 74, 75, 76, 77, 78]);

function hireTavernOfficer(m, heroDef, role, targetNavLv, targetBatLv, rng, usedIds) {
  const slot = findFreePartySlot(m);
  if (slot < 0) return null;
  const pref = heroDef.preferredNations ?? [heroDef.ownNation];
  const candidates = [];
  for (let id = 6; id < WorldConst.TOTAL_PERSONS; id++) {
    if (RESERVED_PERSON_IDS.has(id) || usedIds.has(id)) continue;
    const p = m.person(id);
    if (!(p.face & PersonFace.ACTIVE) || p.fleet !== PersonFleet.NONE) continue;
    if (!p.givenName && !p.familyName) continue;
    const nat = p.face & PersonFace.NATION_MASK;
    const natBonus = nat === pref[0] ? 55 : pref.includes(nat) ? 28 : 0;
    let roleScore = p.getStats(0) + p.getStats(1);
    if (role === 2) roleScore = p.getStats(0) * 1.3 + p.getStats(1) + p.getStats(4) * 0.8;
    else if (role === 5) roleScore = p.getStats(2) * 1.4 + p.getStats(6) + ((p.skills & SkillFlag.ACCOUNTING) ? 45 : 0);
    else if (role === 4) roleScore = p.getStats(1) * 1.2 + p.getStats(3) * 1.2 + ((p.skills & SkillFlag.SURVEY) ? 45 : 0);
    else if (role === 6) roleScore = p.getStats(4) * 1.3 + p.getStats(5) * 1.1;
    // 用确定性但按主角/职责差异化的扰动，让 8 位主角各自形成不同班底
    const heroSalt = ((id * 37 + (heroDef.heroId + 1) * 89 + (heroDef.campaign === "gaiden" ? 41 : 7) + role * 19) % 53);
    const total = roleScore + natBonus + heroSalt + rng.random(25);
    candidates.push({ id, total });
  }
  if (!candidates.length) return null;
  candidates.sort((a, b) => b.total - a.total);
  const pick = candidates[rng.random(Math.min(3, candidates.length))].id;
  usedIds.add(pick);
  enlistCrew(m, slot, pick, null);
  const p = m.person(pick);
  p.role = role;
  p.loyalty = 86 + rng.random(12);
  p.face &= ~PersonFace.UNPAID;
  growPersonLikeRealPlay(p, targetNavLv, targetBatLv, rng);
  if (role === 5) p.skills |= SkillFlag.ACCOUNTING;
  else if (role === 4) p.skills |= SkillFlag.SURVEY;
  else if (role === 2 && heroDef.archetype === "combat") p.skills |= SkillFlag.GUNNERY;
  setPartySalaryUnit(m, slot, Math.max(1, Math.min(25, Math.round((p.navLevel + p.battleLevel) / 4))));
  return pick;
}

function equipStageGear(m, heroDef, chapNo, ratio) {
  for (let i = 0; i < GameConst.INV_SLOTS; i++) m.setInventory(i, null);
  for (let i = 0; i < 100; i++) m.item(i).kindFlags &= ~ItemFlag.EQUIPPED;

  const isGaiden = heroDef.campaign === "gaiden";
  let weaponId;
  let armorId;
  const extras = [];

  if (ratio < 0.25) {
    weaponId = isGaiden && heroDef.heroId === 1 ? 7 : 2;
    armorId = 17;
    extras.push(isGaiden ? 21 : 20, 24, 25);
  } else if (ratio < 0.65) {
    weaponId = isGaiden ? 27 : 11;
    armorId = 19;
    extras.push(21, 23, 24, 25, 42);
  } else if (ratio < 0.85) {
    weaponId = isGaiden ? (heroDef.heroId === 0 ? 28 : 73) : 74;
    armorId = isGaiden ? 48 : 78;
    extras.push(isGaiden ? 21 : 22, 23, 24, 25, 42, 43);
  } else {
    weaponId = isGaiden ? (heroDef.heroId === 0 ? 28 : 49) : 76;
    armorId = isGaiden ? (heroDef.heroId === 0 ? 46 : 75) : 75;
    extras.push(isGaiden ? 21 : 22, 23, 24, 25, 42, 43);
  }

  // 主线/职业专属官方许可证书
  if (!isGaiden && heroDef.heroId === 2 && chapNo >= 1) {
    extras.push(32); // 奥托：亨利八世颁发的英国私掠许可书(E)
  }
  if (!isGaiden && heroDef.heroId === 5 && chapNo >= 2) {
    extras.push(37); // 阿兰：奥斯曼免税证(O)
  }

  const bag = [weaponId, armorId, ...extras];
  for (let i = 0; i < bag.length && i < GameConst.INV_SLOTS; i++) {
    m.setInventory(i, bag[i]);
  }
  m.item(weaponId).kindFlags |= ItemFlag.EQUIPPED;
  m.item(armorId).kindFlags |= ItemFlag.EQUIPPED;

  return {
    weaponName: m.item(weaponId).name,
    armorName: m.item(armorId).name,
  };
}

// 各主角按剧情走向的必要入队/离队人物表（严格对齐 story1..6.json 与外传 story1..2.json）
function resolveStoryCrew(campaign, heroId, chapNo) {
  if (chapNo <= 0) return [];
  if (campaign === "uw2") {
    switch (heroId) {
      case 0: {
        const list = [{ personId: 69, role: 3 }];
        if (chapNo <= 4) list.push({ personId: 70, role: 4 });
        if (chapNo === 1) list.push({ personId: 71, role: 6 });
        return list;
      }
      case 1: {
        const list = [{ personId: 72, role: 3 }];
        if (chapNo >= 2) list.push({ personId: 73, role: 4 });
        return list;
      }
      case 2:
        return [{ personId: 75, role: 3 }];
      case 3:
        return [{ personId: 77, role: 3 }];
      case 4:
        return [{ personId: 76, role: 3 }];
      case 5:
        return [{ personId: 78, role: 3 }];
      default:
        return [];
    }
  }
  if (campaign === "gaiden") {
    if (heroId === 0) return [{ personId: 69, role: 3 }];
    if (heroId === 1) {
      const list = [{ personId: 70, role: 3 }];
      if (chapNo >= 2 && chapNo <= 15) list.push({ personId: 71, role: 4 });
      return list;
    }
  }
  return [];
}

function setBankBalance(g, amount) {
  const clamped = Math.max(-1000000, Math.min(1000000, Math.trunc(amount)));
  const q = clamped >= 0 ? Math.trunc(clamped / 100) : Math.trunc((clamped - 99) / 100);
  g.bankQuotient = q;
  g.bankRem = clamped - 100 * q;
}

function ensureOttomanAlliedPorts(m, targetCount, bumpEconomy = false) {
  if (targetCount <= 0) return;
  let current = 0;
  for (let p = 0; p < WorldConst.NORMAL_PORTS; p++) {
    if ((m.port(p).region & PortRegion.OWNER_MASK) === 2) current++;
  }
  if (current >= targetCount) return;
  const order = [];
  for (let p = 0; p < WorldConst.NORMAL_PORTS; p++) {
    if (isCapitalPort(m, p)) continue;
    if ((m.port(p).region & PortRegion.OWNER_MASK) === 2) continue;
    const grp = m.portEconomy(p).regionGroup;
    const prio = grp === 4 ? 0 : grp === 0 ? 1 : grp === 5 ? 2 : grp === 3 ? 3 : 4;
    order.push({ p, prio });
  }
  order.sort((a, b) => a.prio - b.prio || a.p - b.p);
  for (const { p } of order) {
    if (current >= targetCount) break;
    const port = m.port(p);
    const eco = m.portEconomy(p);
    for (let n = 0; n < 6; n++) eco.setInfluence(n, n === 2 ? 85 : Math.min(eco.getInfluence(n), 5));
    if (bumpEconomy) {
      eco.commerce = Math.min(1000, eco.commerce + 120);
      eco.industry = Math.min(1000, eco.industry + 80);
    }
    resolvePortOwner(port, eco, 2);
    current++;
  }
}

// 沿真实 mapnodes 航路网点亮连续海图、标记发现港口/发现物，并按时间线写入真实航海日志
function applyGeographyDiscoveriesAndLogs(m, heroDef, chapNo, ratio, targetPort, homePort, simMonths, rng) {
  const g = m.globals;
  const targetGroup = targetPort < WorldConst.NORMAL_PORTS ? m.portEconomy(targetPort).regionGroup : 0;
  const homeGroup = homePort < WorldConst.NORMAL_PORTS ? m.portEconomy(homePort).regionGroup : 0;
  const groups = new Set([0, homeGroup, targetGroup]);
  if (ratio >= 0.3) groups.add(2);
  if (ratio >= 0.4) groups.add(1);
  if (ratio >= 0.55) {
    groups.add(3);
    groups.add(4);
  }
  if (ratio >= 0.72) groups.add(5);
  if (ratio >= 0.85) {
    groups.add(6);
    groups.add(7);
  }

  const discoverChance = chapNo === 1 ? 0.32 : Math.min(0.92, 0.45 + ratio * 0.5);
  const visitChance = chapNo === 1 ? 0.14 : Math.min(0.62, 0.2 + ratio * 0.42);
  const visitedPorts = [];

  for (let p = 0; p < WorldConst.NORMAL_PORTS; p++) {
    const port = m.port(p);
    const grp = m.portEconomy(p).regionGroup;
    if (!groups.has(grp)) continue;
    const mustInclude = p === homePort || p === targetPort || isCapitalPort(m, p);
    if (mustInclude || rng.random(100) < discoverChance * 100) {
      port.region |= PortRegion.DISCOVERED;
      if (mustInclude || rng.random(100) < visitChance * 100) {
        port.region |= PortRegion.VISITED;
        visitedPorts.push(p);
      }
    }
  }

  // 按地理距离串连母港 → 各已到访核心港 → 当前目标港，沿真实 mapnodes 航道点亮连续海图
  const routeStops = [homePort];
  const hubs = visitedPorts
    .filter(p => p !== homePort && p !== targetPort)
    .sort((a, b) => m.portEconomy(a).regionGroup - m.portEconomy(b).regionGroup || a - b);
  const maxRouteHops = Math.min(hubs.length, chapNo === 1 ? 4 : Math.round(6 + ratio * 16));
  const step = maxRouteHops > 0 ? Math.max(1, Math.floor(hubs.length / maxRouteHops)) : 1;
  for (let i = 0; i < hubs.length && routeStops.length <= maxRouteHops; i += step) {
    routeStops.push(hubs[i]);
  }
  if (targetPort !== homePort) routeStops.push(targetPort);

  for (let i = 0; i < routeStops.length - 1; i++) {
    paintSeaRouteBetweenPorts(m, routeStops[i], routeStops[i + 1]);
  }
  for (const p of visitedPorts) paintWorldPoint(m, m.port(p).x, m.port(p).y, 1);
  paintWorldPoint(m, m.port(targetPort).x, m.port(targetPort).y, 2);
  paintWorldPoint(m, m.port(homePort).x, m.port(homePort).y, 2);

  // 写入与推演时间线对齐的真实航海日志（靠港、发现港口、交易购货、海战胜利）
  const endDays = (g.year * 12 + g.month) * 30 + g.day;
  const startDays = Math.max(30, endDays - Math.max(40, simMonths * 28));
  const logEvents = [];
  const sampleStops = routeStops.slice(1);
  const logCount = Math.min(14, Math.max(4, sampleStops.length + 3));
  for (let i = 0; i < logCount; i++) {
    const t = (i + 1) / (logCount + 1);
    const absDay = Math.min(endDays - 1, Math.max(startDays, Math.round(startDays + (endDays - startDays) * t)));
    const yr = Math.trunc(absDay / 360);
    const rem = absDay % 360;
    const mo = Math.trunc(rem / 30);
    const dy = rem % 30;
    const rt = { year: yr, month: mo, day: dy };
    const stopPort = sampleStops[i % Math.max(1, sampleStops.length)] ?? targetPort;
    if (i % 4 === 0 && stopPort !== homePort) {
      logEvents.push(() => appendTradeLog(m, rt, 9, stopPort, 0, 0)); // 发现港口
    } else if (i % 4 === 1) {
      const sailDays = 4 + rng.random(18);
      logEvents.push(() => appendTradeLog(m, rt, 0, sailDays, 0, 0, stopPort)); // 航行靠港
    } else if (i % 4 === 2 && (heroDef.archetype === "combat" || ratio >= 0.45)) {
      const enemyFleet = heroDef.ownNation === 6 ? 11 + rng.random(8) : 61 + rng.random(9);
      logEvents.push(() => appendTradeLog(m, rt, 2, enemyFleet, 0, 0, 0)); // 海战胜利
    } else {
      const eco = m.portEconomy(stopPort < WorldConst.NORMAL_PORTS ? stopPort : homePort);
      const goodId = 10 + rng.random(20);
      const base = Math.max(20, m.regionPrice(eco.priceRegion).getSellBase(goodId) || 80);
      const qty = 20 + rng.random(90);
      logEvents.push(() => appendTradeLog(m, rt, 12, goodId, base, qty)); // 购入商品
    }
  }
  for (const emit of logEvents) emit();
  // 最后补记一条刚抵达当前目标港的日志
  if (targetPort !== homePort || chapNo > 1) {
    appendTradeLog(m, { year: g.year, month: g.month, day: Math.max(0, g.day - 1) }, 0, 3 + rng.random(12), 0, 0, targetPort);
  }

  // 保护与设置剧情发现物
  const protectedDiscs = new Set();
  if (heroDef.campaign === "gaiden" && heroDef.heroId === 0) {
    for (const id of MIRANDA_STORY_DISCOVERIES) {
      protectedDiscs.add(id);
      m.discovery(id).flags = (m.discovery(id).flags & DiscoveryFlag.KIND_MASK) | DiscoveryFlag.FOUND;
    }
    for (const step of MIRANDA_REPORTED_BY_CHAPTER) {
      if (chapNo >= step.minChap) {
        for (const id of step.ids) {
          m.discovery(id).flags |= DiscoveryFlag.FOUND | DiscoveryFlag.SEEN_AT_SEA | DiscoveryFlag.KNOWN | DiscoveryFlag.REPORTED;
        }
      }
    }
  } else if (heroDef.campaign === "gaiden" && heroDef.heroId === 1) {
    protectedDiscs.add(19);
    const d19 = m.discovery(19);
    d19.flags = (d19.flags & DiscoveryFlag.KIND_MASK) | DiscoveryFlag.FOUND;
    if (chapNo >= 17) {
      d19.flags |= DiscoveryFlag.SEEN_AT_SEA | DiscoveryFlag.KNOWN | DiscoveryFlag.REPORTED;
    }
  }

  const targetDiscCount =
    chapNo === 1
      ? (heroDef.archetype === "explorer" ? 3 : 1)
      : Math.round((heroDef.archetype === "explorer" ? 36 : 16) * ratio);
  let marked = 0;
  for (let i = 0; i < WorldConst.MAP_DISCOVERIES && marked < targetDiscCount; i++) {
    if (protectedDiscs.has(i)) continue;
    const d = m.discovery(i);
    if (!(d.flags & DiscoveryFlag.FOUND) || (d.flags & DiscoveryFlag.REPORTED)) continue;
    if (rng.random(100) < 55) {
      d.flags |= DiscoveryFlag.SEEN_AT_SEA | DiscoveryFlag.KNOWN | DiscoveryFlag.REPORTED;
      marked++;
    }
  }
}

function applyStoryPrerequisites(m, heroDef, chapNo) {
  const g = m.globals;
  const heroProgress = m.runtime.story.hero;
  const today = (g.year * 12 + g.month) * 30 + g.day;

  if (heroDef.campaign === "uw2") {
    switch (heroDef.heroId) {
      case 0:
        if (chapNo === 2) writeStoryValue(heroProgress, "john.lockeSearchPort", 2);
        if (chapNo === 3) writeStoryValue(heroProgress, "john.staffWaitUntilMonth", (g.month + 1) % 12);
        break;
      case 1:
        if (chapNo === 5) writeStoryValue(heroProgress, "catarina.johnSearchPort", 0);
        break;
      case 2:
        if (chapNo === 1) writeStoryValue(heroProgress, "otto.openingMissionBranch", 0);
        if (chapNo === 5) writeStoryValue(heroProgress, "otto.missionDeadline", today + 90);
        break;
      case 3:
        m.noble(9).flags |= NobleFlag.CONTRACTED;
        break;
      case 4:
        m.noble(0).flags |= NobleFlag.CONTRACTED;
        break;
      case 5:
        if (chapNo >= 3) writeStoryValue(heroProgress, "ali.loanAccepted", 1);
        break;
    }
    return;
  }

  if (heroDef.heroId === 0) {
    if (chapNo >= 2) m.noble(18).flags |= NobleFlag.CONTRACTED;
    if (chapNo >= 7) m.noble(9).flags |= NobleFlag.CONTRACTED;
    if (chapNo >= 6) writeStoryValue(heroProgress, "miranda.discoveryStoryBits", 1);
    if (chapNo === 12) writeStoryValue(heroProgress, "miranda.missionDeadline", today + 180);
    return;
  }

  if (heroDef.heroId === 1) {
    const tributeTotals = [0, 0, 0, 0, 0, 30, 30, 50, 60, 70, 80, 100, 120, 150, 200, 200, 200, 200, 200, 200, 200];
    const tribute = tributeTotals[chapNo] ?? 200;
    if (tribute > 0) writeStoryValue(heroProgress, "salvador.tributeTotal", tribute);
    const daysSinceTribute = chapNo === 4 || chapNo === 13 ? 45 : 15;
    writeStoryValue(heroProgress, "salvador.tributeDate", Math.max(1, today - daysSinceTribute));

    if (chapNo === 6) {
      writeStoryValue(heroProgress, "salvador.rivalMissionResolved", 0);
      writeStoryValue(heroProgress, "salvador.rivalMissionBranch", 0);
    } else if (chapNo === 7) {
      writeStoryValue(heroProgress, "salvador.rivalMissionResolved", 0);
      writeStoryValue(heroProgress, "salvador.rivalMissionBranch", 1);
    } else if (chapNo === 8) {
      writeStoryValue(heroProgress, "salvador.rivalMissionResolved", 0);
      writeStoryValue(heroProgress, "salvador.rivalMissionBranch", 1);
    } else if (chapNo === 9) {
      writeStoryValue(heroProgress, "salvador.rivalMissionResolved", 1);
      writeStoryValue(heroProgress, "salvador.rivalMissionBranch", 1);
      writeStoryValue(heroProgress, "salvador.ottomanFleetResolved", 1);
    } else if (chapNo === 10) {
      writeStoryValue(heroProgress, "salvador.rivalMissionResolved", 1);
      writeStoryValue(heroProgress, "salvador.rivalMissionBranch", 1);
    } else if (chapNo === 11) {
      writeStoryValue(heroProgress, "salvador.gunpowderObtained", 0);
      writeStoryValue(heroProgress, "salvador.gunpowderMissionResolved", 0);
      writeStoryValue(heroProgress, "salvador.missionDeadline", today + 180);
    } else if (chapNo === 12) {
      writeStoryValue(heroProgress, "salvador.gunpowderObtained", 1);
      writeStoryValue(heroProgress, "salvador.gunpowderMissionResolved", 0);
      writeStoryValue(heroProgress, "salvador.missionDeadline", today + 120);
    } else if (chapNo >= 13) {
      writeStoryValue(heroProgress, "salvador.gunpowderObtained", 1);
      writeStoryValue(heroProgress, "salvador.gunpowderMissionResolved", 1);
      if (chapNo >= 17) writeStoryValue(heroProgress, "salvador.gunpowderClueResolved", 1);
      if (chapNo === 17) writeStoryValue(heroProgress, "salvador.rivalMissionBranch", 0);
      if (chapNo === 18) writeStoryValue(heroProgress, "salvador.rivalMissionBranch", 1);
      if (chapNo === 20) writeStoryValue(heroProgress, "salvador.finalDiscoveryResolved", 0);
    }
  }
}

async function simulateWorld(st, heroDef, simMonths, targetPort, rng) {
  const m = st.model;
  const g = m.globals;
  const prefs = createDefaultPrefs();
  const c = {
    state: st,
    ASSETS: "./assets",
    campaign: heroDef.campaign,
    portAssets,
    mapNodes: mapNodesRaw,
    mapNodePositions: MAP_NODES,
    prefs,
    noEvents: true,
    windSeason: g.month >= 3 && g.month < 9 ? "summerWind" : "winterWind",
    rt: { year: g.year, month: g.month, day: g.day, time: g.time },
    sys: stubProxy({ rng, timeScale: 1, mouse: {} }),
    palette: stubProxy({ ending: 0 }),
    menu: stubProxy(),
    ui: { primitives: stubProxy(), stage: stubProxy(), workbenches: stubProxy() },
    bgm: stubProxy(),
    sfx: stubProxy(),
    textOut: stubProxy(),
    scr: { clear: noop },
    shell: { isInGame: true },
  };
  const sea = new SeaScene(c, portAssets);
  sea.navalBattle = async () => {};
  const mon = new Monthly(sea.ai);

  const hf = heroFleet(m);
  g.port = hf.homePort;
  hf.flags = FleetFlag.AT_SEA | FleetFlag.IN_PORT;

  const pirateCapital = m.country(6).capitalPort;
  for (let k = 61; k < 70; k++) {
    const pf = m.fleet(k);
    pf.homePort = pirateCapital;
    if (pf.mission === 0) pf.target = pirateCapital;
    pf.stayDays = k % 9;
  }
  if (m.fleet(60).ref !== hf.ref) m.fleet(60).flags &= ~FleetFlag.AT_SEA;

  fillMissingFleetStrengths(m);
  mon.power();
  mon.enemies();
  mon.policy();
  mon.targets();

  for (let mo = 0; mo < simMonths; mo++) {
    for (let d = 0; d < 30; d++) {
      g.day = d;
      c.rt.day = d;
      for (let k = 0; k < WorldConst.TOTAL_FLEETS; k++) {
        sea.ai.v.curFleet = k;
        await sea.ai.daily(m.fleet(k), k + 1);
      }
    }
    mon.season();
    mon.economy();
    mon.power();
    mon.enemies();
    mon.policy();
    mon.targets();
    mon.diplomacy();
    mon.reinforce("first");
    mon.reinforce("second");
    mon.reinforce("third");
    mon.launch();
    mon.aid();
    mon.persons();
    mon.rivals();
    mon.upgrade();

    g.month = (g.month + 1) % 12;
    if (g.month === 0) {
      g.year = Math.min(50, g.year + 1);
      mon.yearEnd();
    }
    c.rt.month = g.month;
    c.rt.year = g.year;
    c.windSeason = g.month >= 3 && g.month < 9 ? "summerWind" : "winterWind";
  }

  c.prefs.fixPirateChase = false;
  g.port = null;
  hf.flags = FleetFlag.AT_SEA;
  hf.stayDays = 0;
  hf.x = 1650;
  hf.y = 760;
  g.seaViewX = hf.x - 11;
  g.seaViewY = hf.y - 11;

  const countActiveSea = () => {
    let pirates = 0;
    let nations = 0;
    for (let k = 0; k < WorldConst.TOTAL_FLEETS; k++) {
      const fl = m.fleet(k);
      if (fl.ref === hf.ref) continue;
      if ((fl.flags & FleetFlag.AT_SEA) && !(fl.flags & FleetFlag.IN_PORT)) {
        if (k >= 61) pirates++;
        else if (k < 60) nations++;
      }
    }
    return { pirates, nations };
  };

  const needFl1AtSea = heroDef.campaign === "uw2" && heroDef.heroId === 0;
  for (let extraDay = 0; extraDay < 45; extraDay++) {
    g.day = (g.day + 1) % 28;
    c.rt.day = g.day;
    for (let k = 0; k < WorldConst.TOTAL_FLEETS; k++) {
      sea.ai.v.curFleet = k;
      await sea.ai.daily(m.fleet(k), k + 1);
    }
    const { pirates, nations } = countActiveSea();
    const fl1Ok = !needFl1AtSea || ((m.fleet(1).flags & FleetFlag.AT_SEA) && !(m.fleet(1).flags & FleetFlag.IN_PORT));
    if (extraDay >= 10 && pirates >= 3 && nations >= 15 && fl1Ok) break;
    if (extraDay >= 18 && pirates < 3) {
      for (let k = 61; k < 70; k++) {
        const pf = m.fleet(k);
        if ((pf.flags & FleetFlag.IN_PORT) && pf.stayDays > 1) pf.stayDays = 1;
      }
    }
    if (needFl1AtSea && extraDay >= 18 && !fl1Ok && m.fleet(1).stayDays > 1) {
      m.fleet(1).stayDays = 1;
    }
  }

  const tp = m.port(targetPort);
  for (let k = 0; k < WorldConst.TOTAL_FLEETS; k++) {
    const fl = m.fleet(k);
    if (fl.ref === hf.ref || !(fl.flags & FleetFlag.AT_SEA)) continue;
    if (fl.flags & FleetFlag.SCENARIO) continue;
    const dx = wrapDx(tp.x, fl.x);
    const dy = fl.y - tp.y;
    if (!(fl.flags & FleetFlag.IN_PORT) && Math.abs(dx) <= 5 && Math.abs(dy) <= 5) {
      sea.ai.v.curFleet = k;
      sea.ai.goPort(0, fl.homePort, fl);
    }
  }

  if (needFl1AtSea) {
    for (const k of [1, 2]) {
      const flk = m.fleet(k);
      if (flk.admiral === null || isComposedPortrait(m.person(flk.admiral))) {
        for (let pid = 6; pid < 60; pid++) {
          const pv = m.person(pid);
          if ((pv.face & PersonFace.ACTIVE) && !isComposedPortrait(pv) && pv.fleet === PersonFleet.NONE) {
            pv.fleet = k;
            pv.stayPort = null;
            pv.role = 1;
            flk.admiral = pid;
            flk.flags |= FleetFlag.AT_SEA;
            break;
          }
        }
      }
      if (flk.flags & FleetFlag.IN_PORT) {
        const destPort = k === 1 ? 1 : 3;
        const dp = m.port(destPort);
        flk.mission = 2;
        flk.target = destPort;
        flk.destX = dp.x;
        flk.destY = dp.y;
        flk.flags = (flk.flags & ~(FleetFlag.IN_PORT | FleetFlag.ARRIVED)) | FleetFlag.AT_SEA;
      }
    }
    const fl61 = m.fleet(61);
    if (fl61.flags & FleetFlag.IN_PORT) {
      fl61.flags = (fl61.flags & ~(FleetFlag.IN_PORT | FleetFlag.ARRIVED)) | FleetFlag.AT_SEA;
    }
  }

  if (m.fleet(60).ref !== hf.ref) m.fleet(60).flags &= ~FleetFlag.AT_SEA;
  for (let k = 0; k < WorldConst.TOTAL_FLEETS; k++) {
    const fl = m.fleet(k);
    if (fl.flags & FleetFlag.AT_SEA) updateFleetStrength(fl);
  }
}

function extractChapterSnippet(chapObj, heroDef) {
  let found = "";
  const walk = node => {
    if (found || !node || typeof node !== "object") return;
    if (node.op === "say" && typeof node.text === "string" && node.text.trim()) {
      const cleaned = node.text
        .replace(/\{\{hero\.givenName\}\}/g, heroDef.given)
        .replace(/\{\{hero\.familyName\}\}/g, heroDef.family)
        .replace(/\{\{[^}]+\}\}/g, "…")
        .replace(/§[^§]+§\s*/g, "")
        .replace(/〔[^〕]+〕\s*/g, "")
        .replace(/\s+/g, " ")
        .trim();
      if (cleaned.length >= 6) {
        found = cleaned.length > 44 ? cleaned.slice(0, 44) + "…" : cleaned;
        return;
      }
    }
    if (Array.isArray(node)) {
      for (const item of node) walk(item);
    } else {
      for (const val of Object.values(node)) walk(val);
    }
  };
  walk(chapObj);
  return found;
}

const uw2Seed = readWorldSeed("data/world.json");
const indexEntries = [];
const tStart = Date.now();

for (const heroDef of HERO_DEFS) {
  const isGaiden = heroDef.campaign === "gaiden";
  const seed = isGaiden ? readWorldSeed(heroDef.seedFile) : uw2Seed;
  const storyDoc = JSON.parse(
    fs.readFileSync(path.join(ASSETS_DIR, heroDef.storyFile), "utf8"),
  );
  const chapters = (storyDoc.chapters ?? []).filter(Boolean);
  const maxIdx = Math.max(1, chapters.length - 1);

  for (let idx = 0; idx < chapters.length; idx++) {
    const chapObj = chapters[idx];
    const chapNo = Number(chapObj.chapter ?? idx);
    const ratio = idx / maxIdx;
    const id = `${heroDef.campaign}_h${heroDef.heroId}_c${String(chapNo).padStart(2, "0")}`;
    const meta = CHAPTER_META[id];

    const st = GameState.fromCurrentState(structuredClone(seed));
    const m = st.model;
    const g = m.globals;
    g.hero = heroDef.heroId;
    g.options |= OptionFlag.SCENARIO;

    const rng = new Rng((isGaiden ? 2000 : 100) + heroDef.heroId * 97 + chapNo * 13);
    const ng = new NewGame({ state: st, sys: { rng } }, MAP_NODES);
    ng.init();

    g.heroChap = chapNo;
    g.heroSec = Number.isInteger(meta?.sec) ? meta.sec : 0;

    const hp = m.heroPerson();
    const hi = m.heroInfo();
    const fl = m.fleet(hp.fleet);
    const homePort = fl.homePort;
    const targetPort = Number.isInteger(meta?.port)
      ? meta.port
      : chapNo === 0
        ? homePort
        : resolveChapterPort(chapObj, homePort);

    let shipCount = 0;
    let shipName = "";
    let weaponName = "";
    let armorName = "";
    const crewNames = [];

    if (chapNo === 0) {
      const portRec = m.port(targetPort);
      g.port = targetPort;
      g.lastPort = null;
      portRec.region |= PortRegion.DISCOVERED | PortRegion.VISITED;
      fl.x = portRec.x;
      fl.y = portRec.y;
      ng.mapView();
      fillMissingFleetStrengths(m);
    } else {
      const plan = resolveChapterPlan(heroDef, chapNo, ratio);

      // 1) 原版升级曲线成长主角等级、属性与经验，再设技能、爵位、声望与各国友好度
      growPersonLikeRealPlay(hp, plan.navLevel, plan.battleLevel, rng);

      const skillCount = Math.min(heroDef.skillsOrder.length, 1 + Math.floor(ratio * 4.5));
      for (let s = 0; s < skillCount; s++) hp.skills |= heroDef.skillsOrder[s];

      hi.rank = plan.rank;
      const primary = plan.primaryFame;
      const secondaryA = Math.min(48000, Math.round(primary * 0.42));
      const secondaryB = Math.min(48000, Math.round(primary * 0.28));
      if (heroDef.archetype === "combat") {
        hi.pirateFame = Math.max(hi.pirateFame, primary);
        hi.adventureFame = Math.max(hi.adventureFame, secondaryA);
        hi.tradeFame = Math.max(hi.tradeFame, secondaryB);
      } else if (heroDef.archetype === "merchant") {
        hi.tradeFame = Math.max(hi.tradeFame, primary);
        hi.adventureFame = Math.max(hi.adventureFame, secondaryA);
        hi.pirateFame = Math.max(hi.pirateFame, secondaryB);
      } else {
        hi.adventureFame = Math.max(hi.adventureFame, primary);
        hi.tradeFame = Math.max(hi.tradeFame, secondaryA);
        hi.pirateFame = Math.max(hi.pirateFame, secondaryB);
      }
      if (heroDef.campaign === "gaiden" && heroDef.heroId === 0 && chapNo === 6) {
        hi.adventureFame = plan.primaryFame;
      }

      for (let n = 0; n < 7; n++) {
        if (n === heroDef.ownNation) hi.setCountryStanding(n, Math.min(200, Math.round(125 + ratio * 75)));
        else if (n === 6) hi.setCountryStanding(n, heroDef.ownNation === 6 ? Math.min(200, Math.round(145 + ratio * 55)) : Math.max(40, Math.round(95 - ratio * 45)));
        else hi.setCountryStanding(n, Math.min(160, Math.round(100 + ratio * 25)));
      }
      if (heroDef.campaign === "uw2" && heroDef.heroId === 1) {
        hi.setCountryStanding(1, 0);
        hi.setCountryStanding(0, Math.min(170, Math.round(115 + ratio * 45)));
      } else if (heroDef.campaign === "uw2" && heroDef.heroId === 2) {
        hi.setCountryStanding(1, 20);
      } else if (heroDef.campaign === "gaiden" && heroDef.heroId === 1) {
        for (let n = 0; n < 6; n++) hi.setCountryStanding(n, Math.max(35, Math.round(80 - ratio * 35)));
      }

      // 2) 剧情同伴入队 + 差异化招募酒馆航海士组建混编多船舰队
      const usedCrewIds = new Set([heroDef.heroId]);
      const storyCrew = resolveStoryCrew(heroDef.campaign, heroDef.heroId, chapNo);
      const crewNavLv = Math.max(2, Math.round(hp.navLevel * 0.8));
      const crewBatLv = Math.max(2, Math.round(hp.battleLevel * 0.8));
      const filledRoles = new Set();
      for (const { personId, role } of storyCrew) {
        const status = requestStoryCrew(m, personId);
        if (status === "joined") {
          usedCrewIds.add(personId);
          filledRoles.add(role);
          const p = m.person(personId);
          p.role = role;
          p.loyalty = 95;
          p.face &= ~PersonFace.UNPAID;
          growPersonLikeRealPlay(p, crewNavLv, crewBatLv, rng);
          const fullName = [p.givenName, p.familyName].filter(Boolean).join("·");
          if (fullName) crewNames.push(fullName);
        }
      }

      const shipTypes = pickShipTypesForFleet(heroDef, chapNo, plan.shipCount, ratio);
      const isCombat = heroDef.archetype === "combat";
      const exactCh1Compat = heroDef.campaign === "uw2" && heroDef.heroId === 0 && chapNo === 1;
      const classCounts = new Map();
      for (let slot = 0; slot < shipTypes.length; slot++) {
        let captainId = heroDef.heroId;
        if (slot > 0) {
          captainId = hireTavernOfficer(m, heroDef, 2, crewNavLv, crewBatLv, rng, usedCrewIds);
          if (captainId === null) break;
        }
        const stId = shipTypes[slot];
        const cannon = resolveCannonType(heroDef, chapNo, ratio, slot === 0);
        const fig = resolveFigurehead(ratio, slot === 0, rng);
        let displayName = heroDef.flagshipName;
        if (slot > 0) {
          const baseName = m.ship(stId + 0x28).name;
          const cnt = (classCounts.get(stId) ?? 0) + 1;
          classCounts.set(stId, cnt);
          displayName = cnt === 1 ? baseName : `${baseName}${HULL_SUFFIX[cnt - 1] ?? cnt}`;
        }
        const sName = assignShipToSlot(m, fl, slot, stId, displayName, captainId, cannon, fig, isCombat, exactCh1Compat, rng);
        if (slot === 0) shipName = sName;
        shipCount++;
      }
      hp.role = 1;

      if (shipCount >= 3) {
        for (const extraRole of [5, 4, 6]) {
          if (filledRoles.has(extraRole)) continue;
          const hired = hireTavernOfficer(m, heroDef, extraRole, Math.max(3, crewNavLv - 2), Math.max(2, crewBatLv - 2), rng, usedCrewIds);
          if (hired !== null) filledRoles.add(extraRole);
        }
      }
      updateFleetStrength(fl);

      // 3) 阿兰中后期同盟港与商工业投资铺垫
      if (plan.ottomanAlliedPorts > 0) ensureOttomanAlliedPorts(m, plan.ottomanAlliedPorts, true);

      // 4) 运行真实世界推演 (Monthly + FleetAI.daily)
      await simulateWorld(st, heroDef, plan.simMonths, targetPort, rng);

      if (plan.ottomanAlliedPorts > 0) ensureOttomanAlliedPorts(m, plan.ottomanAlliedPorts, false);

      // 5) 落点目标港、现金/银行、随身装备与许可证、连续航道探索、航海日志与跨章剧情前置
      const portRec = m.port(targetPort);
      g.port = targetPort;
      g.lastPort = null;
      g.time = 24;
      portRec.region |= PortRegion.DISCOVERED | PortRegion.VISITED;
      fl.x = portRec.x;
      fl.y = portRec.y;
      fl.flags = FleetFlag.AT_SEA;
      fl.stayDays = 0;
      ng.mapView();

      setHeroMoney(m, Math.max(g.money, plan.money));
      setBankBalance(g, plan.bank);

      const gear = equipStageGear(m, heroDef, chapNo, ratio);
      weaponName = gear.weaponName;
      armorName = gear.armorName;

      applyGeographyDiscoveriesAndLogs(m, heroDef, chapNo, ratio, targetPort, homePort, plan.simMonths, rng);
      applyStoryPrerequisites(m, heroDef, chapNo);

      for (let i = 0; i < GameConst.PARTY_SLOTS; i++) {
        const pid = m.partyCrew(i);
        if (pid !== null) {
          const pv = m.person(pid);
          pv.face &= ~PersonFace.UNPAID;
          if (pv.loyalty < 85) pv.loyalty = 90;
        }
      }
      updateFleetStrength(fl);
    }

    const snap = st.captureNamedState(false);
    const slot = createNamedSaveSlot(0, snap);
    validateSaveSlot(slot);

    const file = `${id}.json`;
    generatedFiles.add(file);
    const outPath = path.join(OUT_DIR, file);
    const prevSavedAt = existingSavedAt.get(file);
    if (prevSavedAt && fs.existsSync(outPath)) {
      const prevRaw = fs.readFileSync(outPath, "utf8");
      const probe = { ...slot, summary: { ...slot.summary, savedAt: prevSavedAt } };
      if (JSON.stringify(probe) === prevRaw) {
        slot.summary.savedAt = prevSavedAt;
      }
    }
    const nextRaw = JSON.stringify(slot);
    if (!fs.existsSync(outPath) || fs.readFileSync(outPath, "utf8") !== nextRaw) {
      fs.writeFileSync(outPath, nextRaw, "utf8");
    }

    const chapterTitle = meta?.title || `第 ${chapNo + 1} 章`;
    const chapterDesc = meta?.desc || extractChapterSnippet(chapObj, heroDef) || `${heroDef.name} 第 ${chapNo + 1} 章剧情节点`;
    indexEntries.push({
      id,
      campaign: heroDef.campaign,
      heroId: heroDef.heroId,
      heroName: heroDef.name,
      chapterNo: chapNo,
      chapterLabel: `第 ${chapNo + 1} 章`,
      chapterTitle,
      desc: chapterDesc,
      file,
      dateStr: slot.summary.dateStr,
      year: slot.summary.year,
      month: slot.summary.month,
      day: slot.summary.day,
      portId: slot.summary.portId,
      portName: slot.summary.portName,
      money: slot.summary.money,
      shipCount,
      shipName,
      weaponName,
      armorName,
      crewNames,
      navLevel: hp.navLevel,
      battleLevel: hp.battleLevel,
    });
  }
}

const nextIndex = JSON.stringify({ format: "uw2-presets-v1", presets: indexEntries }, null, 2) + "\n";
const indexPath = path.join(OUT_DIR, "index.json");
if (!fs.existsSync(indexPath) || fs.readFileSync(indexPath, "utf8") !== nextIndex) {
  fs.writeFileSync(indexPath, nextIndex, "utf8");
}
for (const f of fs.readdirSync(OUT_DIR)) {
  if (f.endsWith(".json") && !generatedFiles.has(f)) {
    fs.unlinkSync(path.join(OUT_DIR, f));
  }
}
const elapsedSec = ((Date.now() - tStart) / 1000).toFixed(2);
console.log(`[build_presets] Generated ${indexEntries.length} validated presets in ${OUT_DIR} (${elapsedSec}s)`);
