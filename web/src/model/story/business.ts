// 剧本变量与标志的业务语义适配器。
// 普通游戏代码通过具名业务接口访问剧情状态。
import type { WorldModel } from "../schema_views.ts";
import { readStoryValue,writeStoryValue,readStoryFlag,writeStoryFlag } from "./progress.ts";
import { GameConst, PersonFace, PersonFleet, WorkFlag, WorkKind } from "../flags.ts";
import { WorldConst } from "../world_helpers.ts";


function readProgress(m:WorldModel,scope:"common"|"hero",name:string):number{
  const value=readStoryValue(m.runtime.story[scope],name);
  if(typeof value!=="number")throw Error("Expected numeric progress field "+name);
  return value;
}
function writeProgress(m:WorldModel,scope:"common"|"hero",name:string,value:number):void{
  writeStoryValue(m.runtime.story[scope],name,value);
}
const workFlags=["chapter.cargoDelivered","chapter.completedOnTime","chapter.completedLate","chapter.battleTargetMatches"];
const offerKinds=["offerKindA","offerKindB","offerKindC"];
const offerSeeds=["offerSeedA","offerSeedB","offerSeedC"];

/** 共用剧本（工作 / 国王召见 / 探索进度）状态 */
export function getWorkState(m: WorldModel) {
  const progress = m.runtime.story.common;
  return {
    get flags(): number { return workFlags.reduce((v, name, i) => v | (readStoryFlag(progress,name) ? 1 << i : 0), 0); },
    set flags(v: number) { for (let i = 0; i < workFlags.length; i++) writeStoryFlag(progress,workFlags[i],Boolean(v & (1 << i))); },
    get commissionFameEligible(): boolean { return readStoryFlag(progress, "chapter.commissionFameEligible"); },
    set commissionFameEligible(v: boolean) { writeStoryFlag(progress, "chapter.commissionFameEligible", v); },
    get royalRequestPending(): boolean { return readStoryFlag(progress, "chapter.royalRequestPending"); },
    set royalRequestPending(v: boolean) { writeStoryFlag(progress, "chapter.royalRequestPending", v); },
    get royalAudienceStarted(): boolean { return readStoryFlag(progress, "chapter.royalAudienceStarted"); },
    set royalAudienceStarted(v: boolean) { writeStoryFlag(progress, "chapter.royalAudienceStarted", v); },
    get curKind(): number { return readProgress(m, "common", "contractKind"); },
    get curParam(): number { return readProgress(m, "common", "selectedOfferSeed"); },
    set curParam(v: number) { writeProgress(m, "common", "selectedOfferSeed", v); },
    get targetPort(): number { return readProgress(m, "common", "contractOriginPort"); },
    set targetPort(v: number) { writeProgress(m, "common", "contractOriginPort", v); },
    get targetPerson(): number { return readProgress(m, "common", "contractDestination"); },
    set targetPerson(v: number) { writeProgress(m, "common", "contractDestination", v); },
    get targetItem(): number { return readProgress(m, "common", "contractSubject"); },
    get targetItemWord(): number { return readProgress(m, "common", "contractSubject"); },
    set targetItemWord(v: number) { writeProgress(m, "common", "contractSubject", v); },
    get rewardScale(): number { return readProgress(m, "common", "contractQuantity"); },
    get randRange(): number { return readProgress(m, "common", "contractDifficulty"); },
    get royalChap(): number { return readProgress(m, "common", "royalRequestKind"); },
    get commonEvent(): number { return readProgress(m, "common", "eventHandled"); },
    get heroEvent(): number { return readProgress(m, "hero", "eventHandled"); },
    get commonBattleTarget(): number { return readProgress(m, "common", "battleOpponent"); },
    set commonBattleTarget(v: number) { writeProgress(m, "common", "battleOpponent", v); },
    get heroBattleTarget(): number { return readProgress(m, "hero", "battleOpponent"); },
    set heroBattleTarget(v: number) { writeProgress(m, "hero", "battleOpponent", v); },
    get exploreTotal(): number { return m.runtime.exploration.total; },
    get exploreUnrep(): number { return m.runtime.exploration.unreported; },
    set exploreUnrep(v: number) { m.runtime.exploration.unreported = v; },
    kindAt: (i: number) => readProgress(m,"common",offerKinds[i]),
    paramAt: (i: number) => readProgress(m,"common",offerSeeds[i]),
  };
}


export function setWorkCurParam(m: WorldModel, v: number): void {
  writeProgress(m, "common", "selectedOfferSeed", v);
}

/** 委托款项需要全额交割，收不下时保留原任务。 */
export function receiveCommission(m: WorldModel, amount: number): boolean {
  if (!Number.isSafeInteger(amount) || amount < 0 || amount > GameConst.MAX_CASH - m.globals.money) return false;
  m.globals.money += amount;
  return true;
}

/** 银行只委托追讨已登场、能在指定区域找到的流浪航海士。 */
export function chooseDebtor(m: WorldModel, difficulty: number, random: (n: number) => number): number {
  const first = 79, count = WorldConst.TOTAL_PERSONS - first;
  const candidates: number[] = [];
  for (let id = first; id < WorldConst.TOTAL_PERSONS; id++) {
    const person = m.person(id), port = person.stayPort;
    if (!(person.face & PersonFace.ACTIVE) || person.fleet !== PersonFleet.NONE ||
        port === null || port < 0 || port >= WorldConst.NORMAL_PORTS) continue;
    if ((port >= 42) === (difficulty >= 1)) candidates.push(id);
  }
  if (!candidates.length) return GameConst.EMPTY_SLOT;
  // 保留正常开局按原种子抽到的人，候选人很少时直接从有效名单选取。
  for (let i = 0; i < count; i++) {
    const id = first + random(count);
    if (candidates.includes(id)) return id;
  }
  return candidates[random(candidates.length)];
}

export function isPendingDebtor(m: WorldModel, person: number): boolean {
  const w = getWorkState(m);
  return person >= 79 && person < WorldConst.TOTAL_PERSONS &&
    m.globals.commonChap === WorkKind.FIND_PERSON && m.globals.commonSec === 1 &&
    w.curKind === WorkKind.FIND_PERSON && w.targetPerson === person && w.targetItemWord === GameConst.EMPTY_SLOT;
}


export function getCommonProgress(m:WorldModel,name:string):number{return readProgress(m,"common",name);}
export function getHeroProgress(m:WorldModel,name:string):number{return readProgress(m,"hero",name);}
export function getHeroFlag(m:WorldModel,name:string):boolean{return readStoryFlag(m.runtime.story.hero,name);}
export function getCommonFlag(m:WorldModel,name:string):boolean{return readStoryFlag(m.runtime.story.common,name);}

// story0 chapters 4/0 and 12/2: the division of a person's fleet code by
// ten selects their nation. The selected nation is the active contract target.
export function assessCommissionBattleTarget(m: WorldModel): void {
  const work = getWorkState(m);
  const enemy = m.person(work.commonBattleTarget);
  const enemyNation = Math.trunc(enemy.fleet / 10);
  const targetNation = readProgress(m, "common", "contractSubject");
  work.flags = (work.flags & ~WorkFlag.BATTLE_TARGET) | (enemyNation === targetNation ? WorkFlag.BATTLE_TARGET : 0);
}
