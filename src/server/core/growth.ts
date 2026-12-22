/** การเติบโตของตัวละคร: แต้มสเตตัส สกิล อุปกรณ์ ร้านค้า ทหารเงา เควสต์ ฉายา */
import { CLASSES, CLASS_IDS, type ClassId, PATH_LEVEL, PASSIVES, SKILL_MAX } from '../../shared/data/classes.ts';
import { GATES } from '../../shared/data/gates.ts';
import { BAG_SIZE, ENH_MAX, enhanceChance, enhanceCost, FORGE, type Good, GOODS, type Item, itemName, RARITY, rollItem, saltShards, sellPrice, SLOTS, type Slot, traderStock } from '../../shared/data/items.ts';
import { cleanLook } from '../../shared/data/look.ts';
import type { GateId } from '../../shared/data/mobs.ts';
import { QUESTS } from '../../shared/data/quests.ts';
import { gradeCap, GRADES, promoteCost, releaseShards, shadowExpNext, STAR_MAX, TEAM_MAX } from '../../shared/data/shadows.ts';
import { mobExp, STATS, zeroStats } from '../../shared/data/stats.ts';
import { canSkill, dailyDone, freshSkills, questHave, shopSeed } from '../../shared/hero.ts';
import type { SkillId, Up } from '../../shared/net.ts';
import { clamp, hash, Rng } from '../../shared/rng.ts';
import { cleanName } from './auth.ts';
import type { Game } from './game.ts';
import type { Player } from './player.ts';

const has = <T extends object>(o: T, k: string): k is Extract<keyof T, string> => Object.hasOwn(o, k);
/** ค่าย้ายสายอาชีพครั้งต่อไป */ export const REPATH_GOLD = 5000;

/** คืน true ถ้าเป็นคำสั่งกลุ่มนี้ */
export function growth(g: Game, p: Player, m: Up): boolean {
  const h = p.hero, town = p.zone?.kind === 'hub', no = (s: string) => { p.say(s, 'bad'); return true; };
  const pay = (gold: number) => { if (h.gold < gold) { p.say('เบี้ยไม่พอ', 'bad'); return false; } h.gold -= gold; return true; };
  if (p.zone?.kind === 'duel' && m.t !== 'title') { if (['equip', 'unequip', 'alloc', 'skill', 'team', 'path', 'class'].includes(m.t)) return no('เปลี่ยนไม่ได้ระหว่างประลอง'); }
  switch (m.t) {
    // ------------------------------------------------ สเตตัสและสกิล
    case 'alloc': {
      let sum = 0;
      const a = zeroStats();
      for (const k of STATS) { const v = m.a[k]; if (typeof v === 'number' && Number.isInteger(v) && v > 0) { a[k] = v; sum += v; } }
      if (!sum || sum > h.points) return true;
      for (const k of STATS) h.alloc[k] += a[k];
      h.points -= sum;
      p.refresh(); p.sync('alloc', 'points');
      return true;
    }
    case 'respec':
      if (!town) return no('คืนแต้มได้เฉพาะในเมือง');
      if (m.k === 'stat') { for (const k of STATS) { h.points += h.alloc[k]; h.alloc[k] = 0; } p.sync('alloc', 'points'); }
      else { const f = freshSkills(); for (const k in f) { h.sp += h.skills[k as SkillId] - f[k as SkillId]; h.skills[k as SkillId] = f[k as SkillId]; } p.sync('skills', 'sp'); }
      p.refresh(true); p.say('คืนแต้มให้ครบแล้ว อัปใหม่ได้เลย', 'good');
      return true;
    case 'skill': {
      if (!has(h.skills, m.id) || h.skills[m.id] >= SKILL_MAX) return true;
      const why = canSkill(h, m.id);
      if (why) return no(why);
      h.sp--; h.skills[m.id]++;
      p.refresh(); p.sync('skills', 'sp');
      return true;
    }
    case 'path': {
      if (!town) return no('เลือกสายอาชีพได้เฉพาะในเมือง');
      if (h.level < PATH_LEVEL || !CLASSES[h.cls].paths.some((x) => x.id === m.id) || h.path === m.id) return true;
      if (h.path && !pay(REPATH_GOLD)) return true;
      h.path = m.id;
      p.refresh(true); p.sync('path', 'gold'); g.peersChanged();
      g.say(`${h.name} ก้าวขึ้นเป็น “${CLASSES[h.cls].paths.find((x) => x.id === m.id)!.name}”`, 'good');
      return true;
    }
    case 'title':
      if (!h.titles.includes(m.id)) return true;
      h.title = m.id; if (p.zone?.kind !== 'duel') p.refresh(); p.sync('title'); g.peersChanged();
      return true;
    case 'look':
      if (!town) return true;
      h.look = cleanLook(m.look); p.sync('look'); g.peersChanged();
      return true;
    case 'class': {
      if (!town || !(CLASS_IDS as readonly string[]).includes(m.cls) || m.cls === h.cls) return true;
      h.cls = m.cls as ClassId; h.path = '';
      for (const k of STATS) { h.points += h.alloc[k]; h.alloc[k] = 0; }
      const f = freshSkills();
      for (const q of PASSIVES) f[q.id as SkillId] = h.skills[q.id as SkillId];
      for (const k in f) h.sp += h.skills[k as SkillId] - f[k as SkillId];
      h.skills = f;
      p.refresh(true); p.sync('cls', 'path', 'points', 'alloc', 'sp', 'skills'); g.peersChanged();
      p.say(`เปลี่ยนเป็น “${CLASSES[h.cls].name}” แล้ว แต้มคืนให้ครบ อย่าลืมอัปใหม่`, 'good');
      return true;
    }
    // ------------------------------------------------ อุปกรณ์
    case 'equip': {
      const i = h.bag.findIndex((x) => x.u === m.u);
      if (i < 0) return true;
      const it = h.bag[i]!, old = h.equip[it.s];
      if (old) h.bag[i] = old; else h.bag.splice(i, 1);
      h.equip[it.s] = it;
      p.refresh(); p.sync('bag', 'equip');
      return true;
    }
    case 'unequip': {
      if (!(SLOTS as readonly string[]).includes(m.s)) return true;
      const it = h.equip[m.s];
      if (!it) return true;
      if (h.bag.length >= BAG_SIZE) return no('กระเป๋าเต็ม');
      delete h.equip[m.s]; h.bag.push(it);
      p.refresh(); p.sync('bag', 'equip');
      return true;
    }
    case 'sell': {
      const s = new Set(m.u);
      let gold = 0, shard = 0, n = 0;
      h.bag = h.bag.filter((x) => { if (!s.has(x.u) || x.k) return true; if (m.salt) shard += saltShards(x); else gold += sellPrice(x); n++; return false; });
      if (!n) return true;
      h.gold += gold; h.goods.shard = Math.min(GOODS.shard.max, h.goods.shard + shard);
      p.sync('bag', 'gold', 'goods');
      p.say(m.salt ? `ย่อย ${n} ชิ้น ได้เศษเงา ${shard}` : `ขาย ${n} ชิ้น ได้ ${gold.toLocaleString('en')} เบี้ย`, 'good');
      return true;
    }
    case 'lock': {
      const it = h.bag.find((x) => x.u === m.u);
      if (it) { if (it.k) delete it.k; else it.k = 1; p.sync('bag'); return true; }
      const s = h.army.find((x) => x.u === m.u);
      if (s) { if (s.lock) delete s.lock; else s.lock = 1; p.sync('army'); }
      return true;
    }
    case 'enhance': {
      const it = h.bag.find((x) => x.u === m.u) ?? SLOTS.map((s) => h.equip[s]).find((x) => x?.u === m.u);
      if (!it || !town) return true;
      if (it.p >= ENH_MAX) return no('ตีบวกเต็มแล้ว');
      const c = enhanceCost(it);
      if (h.goods.crystal < c.crystal) return no(`ต้องใช้ผลึกเสริม ${c.crystal} ก้อน`);
      if (!pay(c.gold)) return true;
      h.goods.crystal -= c.crystal;
      const ok = Math.random() < enhanceChance(it);
      if (ok) { it.p++; delete it.f; h.tally.enh++; if (it.p >= 8) g.say(`${h.name} ตีบวก ${itemName(it, h.cls)} สำเร็จ!`, 'good'); } else it.f = (it.f ?? 0) + 1;
      p.push({ t: 'enh', u: it.u, ok, p: it.p });
      p.refresh(); p.sync('bag', 'equip', 'gold', 'goods', 'tally'); g.check(p);
      return true;
    }
    // ------------------------------------------------ ร้านค้า
    case 'buy': {
      if (!town || !has(GOODS, m.g)) return true;
      const d = GOODS[m.g], n = clamp(Math.min(m.n, d.max - h.goods[m.g]), 0, 99);
      if (!d.price) return true;
      if (n < 1) return no('ถือได้เต็มจำนวนแล้ว');
      if (!pay(d.price * n)) return true;
      h.goods[m.g] += n; p.sync('goods', 'gold');
      return true;
    }
    case 'trade': {
      if (!town || h.shop.includes(m.i)) return true;
      const q = traderStock(new Rng(hash(shopSeed(h.daily.day, p.id))), h.level)[m.i];
      if (!q) return true;
      if (h.bag.length >= BAG_SIZE) return no('กระเป๋าเต็ม');
      if (!pay(q.price)) return true;
      h.shop.push(m.i); h.bag.push({ ...q.item, u: g.uid() }); p.sync('shop', 'bag', 'gold');
      return true;
    }
    case 'forge': {
      if (!town || !has(FORGE, m.k) || !(SLOTS as readonly string[]).includes(m.s) || !has(GATES, m.g)) return true;
      const f = FORGE[m.k], gate = GATES[m.g as GateId];
      if (!h.clears[m.g]) return no(`ต้องปิดเกต ${m.g} ให้ได้ก่อน`);
      if (h.bag.length >= BAG_SIZE) return no('กระเป๋าเต็ม');
      if (h.goods.core < f.core) return no(`ต้องใช้แกนเจ้าเกต ${f.core} ดวง`);
      if (!pay(f.gold)) return true;
      h.goods.core -= f.core;
      const it = rollItem(g.rng, g.uid(), clamp(h.level + 1, gate.lv[0], gate.lv[1]), m.g, f.r, m.s as Slot);
      h.bag.push(it); p.push({ t: 'forge', it }); p.sync('bag', 'goods', 'gold');
      if (f.r === 4) g.say(`${h.name} ตีของตำนาน “${itemName(it, h.cls)}” สำเร็จ!`, 'good');
      return true;
    }
    case 'box': {
      if (h.goods.box < 1) return true;
      if (h.bag.length >= BAG_SIZE) return no('กระเป๋าเต็ม');
      h.goods.box--;
      const R = g.rng, l = h.level, top = (Object.keys(GATES) as GateId[]).filter((k) => GATES[k].lv[0] <= l + 2).pop() ?? 'E';
      const it: Item[] = [], gd: Partial<Record<Good, number>> = {};
      let gold = 0;
      const w = R.weigh([['item', 50], ['crystal', 16], ['shard', 16], ['gold', 10], ['core', 8]] as const);
      if (w === 'item') it.push(rollItem(R, g.uid(), Math.min(100, l + R.between(0, 2)), top, R.weigh([[2, 56], [3, 37], [4, 7]] as const)));
      else if (w === 'gold') gold = 400 + l * 90; else gd[w] = w === 'core' ? 2 : 8 + R.int(8) + Math.floor(l / 6);
      p.sync('goods');
      g.give(p, { gold, it, gd, exp: 0 }, p.x, p.z, 'กล่องสุ่มเงา');
      if (it[0] && it[0].r === 4) g.say(`${h.name} เปิดกล่องได้ของ${RARITY[4].name} “${itemName(it[0], h.cls)}”!`, 'good');
      return true;
    }
    // ------------------------------------------------ คณะเงา
    case 'team': {
      const l = [...new Set(m.l)].filter((u) => h.army.some((s) => s.u === u)).slice(0, TEAM_MAX);
      h.team = l; p.sync('team'); g.regroup(p); g.check(p);
      return true;
    }
    case 'fuse': {
      const a = h.army.find((s) => s.u === m.u), b = h.army.find((s) => s.u === m.w);
      if (!a || !b || a === b || !town) return true;
      if (a.k !== b.k) return no('ต้องเป็นเงาชนิดเดียวกัน');
      if (b.lock) return no('เงาตัวที่จะใช้ถูกล็อกไว้');
      if (a.s >= STAR_MAX) return no('ดาวเต็มแล้ว เลื่อนชั้นได้เลย');
      if (b.g > a.g) return no('ตัวที่จะใช้มีชั้นสูงกว่า สลับตัวกันก่อน');
      a.s = Math.min(STAR_MAX, a.s + 1 + b.s); a.l = Math.max(a.l, b.l);
      h.army = h.army.filter((s) => s !== b); h.team = h.team.filter((u) => u !== b.u);
      p.sync('army', 'team');
      return true;
    }
    case 'promote': {
      const a = h.army.find((s) => s.u === m.u);
      if (!a || !town || a.s < STAR_MAX) return true;
      if (a.g >= gradeCap(a.k)) return no('ชั้นสูงสุดของเงาชนิดนี้แล้ว');
      const c = promoteCost(a);
      if (h.goods.shard < c.shard) return no(`ต้องใช้เศษเงา ${c.shard}`);
      if (!pay(c.gold)) return true;
      h.goods.shard -= c.shard; a.g++; a.s = 0;
      p.sync('army', 'goods', 'gold'); g.check(p);
      p.say(`เลื่อนชั้นเป็น “${GRADES[a.g]!.name}” แล้ว`, 'good');
      return true;
    }
    case 'train': {
      const a = h.army.find((s) => s.u === m.u), n = clamp(m.n, 0, h.goods.shard);
      if (!a || n < 1 || !town) return true;
      if (a.l >= Math.min(100, h.level + 3)) return no('เงาเลเวลสูงกว่านายไม่ได้เกิน 3');
      h.goods.shard -= n; g.shadowExp(h.level, a, n * 7 * mobExp(h.level));
      p.sync('army', 'goods');
      return true;
    }
    case 'release': {
      const s = new Set(m.u);
      let n = 0, c = 0;
      h.army = h.army.filter((x) => { if (!s.has(x.u) || x.lock || h.team.includes(x.u)) return true; n += releaseShards(x); c++; return false; });
      if (!c) return true;
      h.goods.shard = Math.min(GOODS.shard.max, h.goods.shard + n);
      p.sync('army', 'goods'); p.say(`ปล่อยเงา ${c} ตน ได้เศษเงา ${n}`, 'good');
      return true;
    }
    case 'rename': {
      const a = h.army.find((s) => s.u === m.u);
      if (!a) return true;
      const n = m.n.trim() ? cleanName(m.n) : '';
      if (n === null) return no('ชื่อนี้ใช้ไม่ได้');
      if (n) a.n = n; else delete a.n;
      p.sync('army');
      return true;
    }
    // ------------------------------------------------ เควสต์และการฝึก
    case 'quest': {
      const q = QUESTS[h.quest];
      if (!q || questHave(h, q) < q.goal.n) return true;
      h.quest++; h.qn = 0; p.sync('quest', 'qn');
      const gd: Partial<Record<Good, number>> = {};
      for (const k in q.goods) if (has(GOODS, k)) gd[k] = q.goods[k];
      g.give(p, { gold: q.gold, it: [], gd, exp: q.exp }, p.x, p.z, `สำเร็จ: ${q.name}`);
      g.save(p);
      return true;
    }
    case 'daily':
      if (h.daily.done || !dailyDone(h)) return true;
      h.daily.done = true; h.points += 3; h.tally.daily++;
      p.sync('daily', 'points', 'tally');
      g.give(p, { gold: 0, it: [], gd: { box: 1, full: 1 }, exp: 0 }, p.x, p.z, 'วินัยนายเงาครบ: แต้มสเตตัส +3');
      g.check(p); g.save(p);
      return true;
    default: return false;
  }
}
