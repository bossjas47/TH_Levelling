/** ทดสอบกติกาเซิร์ฟเวอร์ผ่านโปรโตคอลจริง: npm test */
import { describe, expect, it } from 'vitest';
import type { Sess } from '../src/server/core/game.ts';
import { Game } from '../src/server/core/game.ts';
import { parseUp } from '../src/server/core/check.ts';
import type { Player } from '../src/server/core/player.ts';
import { CLASS_IDS, CLASSES } from '../src/shared/data/classes.ts';
import { GATE_IDS, gateLevels, GATES } from '../src/shared/data/gates.ts';
import { BAG_SIZE, FORGE, GOODS, rollItem, SLOTS, traderStock } from '../src/shared/data/items.ts';
import { DEFAULT_LOOK } from '../src/shared/data/look.ts';
import { DAILY, QUESTS } from '../src/shared/data/quests.ts';
import { GRADES, promoteCost } from '../src/shared/data/shadows.ts';
import { POINTS_PER_LEVEL, STATS } from '../src/shared/data/stats.ts';
import { buildDungeon, type Dungeon } from '../src/shared/dungeon.ts';
import { shopSeed } from '../src/shared/hero.ts';
import { type Down, PROTO, type Up } from '../src/shared/net.ts';
import { hash, Rng } from '../src/shared/rng.ts';
import { boost, MemStore, Sim } from './sim.ts';

type Msg<T extends Down['t']> = Extract<Down, { t: T }>;
/** สายตรงไม่มีสมองบอท */
class Raw {
  out: Down[] = []; closed = 0; s: Sess;
  constructor(readonly w: World, ip = '1.1.1.1') { this.s = w.game.open({ send: (d) => { if (typeof d === 'string') this.out.push(...(JSON.parse(d) as Down[])); }, close: (c) => { this.closed = c ?? 1000; } }, ip); }
  up(m: Up) { this.w.game.message(this.s, JSON.stringify(m)); this.w.step(2); }
  get<T extends Down['t']>(t: T): Msg<T> | undefined { return this.out.findLast((m) => m.t === t) as Msg<T> | undefined; }
  says(s: string) { return this.out.some((m) => m.t === 'say' && m.m.includes(s)); }
  async hello(name: string, o: { code?: string; pin?: string; token?: string; v?: number } = {}) { this.out = []; this.up({ t: 'hello', v: o.v ?? PROTO, code: o.code ?? 'ห้องลับ', name, pin: o.pin ?? '1234', token: o.token }); await this.w.settle(() => !!this.get('hi') || !!this.get('no')); return this.get('hi') ?? this.get('no')!; }
  get p(): Player { return this.s.p!; }
  get h() { return this.p.hero; }
}
class World {
  T = 1.7e12; game: Game; errs: unknown[] = [];
  constructor(readonly store = new MemStore()) { this.game = new Game(store, () => this.T); this.game.onError = (e) => { this.errs.push(e); }; }
  step(n = 1) { for (let i = 0; i < n; i++) { this.T += 50; this.game.tick(); } }
  async settle(f: () => boolean) { for (let i = 0; i < 400 && !f(); i++) { this.step(); await new Promise((r) => setTimeout(r, 2)); } }
  /** สมัครแล้วเข้าเมืองพร้อมเล่น */
  async hero(name = 'สมชาย', cls: (typeof CLASS_IDS)[number] = 'assassin', ip?: string) { const r = new Raw(this, ip); await r.hello(name); r.up({ t: 'make', cls, look: DEFAULT_LOOK }); r.up({ t: 'ready' }); return r; }
}

describe('เข้าห้อง', () => {
  it('คนแรกตั้งรหัสห้อง คนต่อไปต้องใส่ให้ตรง', async () => {
    const w = new World(), a = new Raw(w);
    expect(w.game.info().fresh).toBe(true);
    const hi = await a.hello('สมชาย');
    expect(hi).toMatchObject({ t: 'hi', id: 1, hero: null, fresh: true });
    expect(w.game.info()).toMatchObject({ fresh: false, count: 1 });
    expect(await new Raw(w).hello('สมหญิง', { code: 'ผิดแน่' })).toMatchObject({ t: 'no', k: 'code' });
    expect(await new Raw(w).hello('สมหญิง')).toMatchObject({ t: 'hi', id: 2 });
  });
  it('ปฏิเสธชื่อ PIN และรุ่นที่ใช้ไม่ได้ พร้อมบอกเหตุผล', async () => {
    const w = new World();
    await new Raw(w).hello('สมชาย');
    for (const [name, o, k] of [['ก', {}, 'name'], ['<b>x</b>', {}, 'name'], ['ใหม่จ้า', { pin: '12' }, 'pin'], ['ใหม่จ้า', { pin: 'abcd' }, 'pin'], ['ใหม่จ้า', { v: PROTO - 1 }, 'ver'], ['สมชาย', { pin: '9999' }, 'pin']] as const)
      expect(await new Raw(w).hello(name, o)).toMatchObject({ t: 'no', k });
    expect(w.game.info().count).toBe(1);
  });
  it('เดารหัสผิดแปดครั้งต้องรอ แต่คนอื่นยังเข้าได้', async () => {
    const w = new World();
    await new Raw(w).hello('สมชาย');
    for (let i = 0; i < 8; i++) expect(await new Raw(w, '9.9.9.9').hello('สมชาย', { pin: `000${i}` })).toMatchObject({ k: 'pin' });
    expect(await new Raw(w, '9.9.9.9').hello('สมชาย')).toMatchObject({ k: 'slow' });
    expect(await new Raw(w, '2.2.2.2').hello('สมชาย')).toMatchObject({ t: 'hi', id: 1 });
    w.T += 61000;
    expect(await new Raw(w, '9.9.9.9').hello('สมชาย')).toMatchObject({ t: 'hi' });
  });
  it('เข้าด้วยเครื่องเดิมไม่ต้องใส่ PIN และเข้าซ้อนเตะเครื่องเก่าออก', async () => {
    const w = new World(), a = await w.hero(), token = (await (async () => a.get('hi')!)()).token;
    const b = new Raw(w);
    expect(await b.hello('สมชาย', { token, pin: '', code: '' })).toMatchObject({ t: 'hi', id: 1 });
    expect(a.get('no')).toMatchObject({ k: 'dup' });
    expect(a.closed).toBe(4001);
    expect(await new Raw(w).hello('สมชาย', { token: 'ปลอม', pin: '' })).toMatchObject({ t: 'no', k: 'token' });
  });
  it('รับได้เจ็ดคนพอดี', async () => {
    const w = new World();
    for (let i = 1; i <= 7; i++) expect(await new Raw(w).hello(`คนที่${i}`)).toMatchObject({ t: 'hi', id: i });
    expect(await new Raw(w).hello('คนที่8')).toMatchObject({ t: 'no', k: 'full' });
  });
  it('เพื่อนช่วยให้ตั้ง PIN ใหม่ได้ภายในสิบนาที', async () => {
    const w = new World(), a = await w.hero('สมชาย'), b = await w.hero('สมหญิง', 'healer');
    w.game.close(b.s); a.up({ t: 'repin', id: 2 });
    expect(await new Raw(w).hello('สมหญิง', { pin: '7777' })).toMatchObject({ t: 'hi', id: 2 });
    expect(await new Raw(w).hello('สมหญิง', { pin: '1234' })).toMatchObject({ t: 'no', k: 'pin' });
  });
  it('เซิร์ฟเวอร์ปิดแล้วเปิดใหม่ ตัวละครอยู่ครบ', async () => {
    const w = new World(), a = await w.hero('สมชาย', 'mystic');
    a.h.level = 33; a.h.gold = 4321; await w.game.saveAll();
    const w2 = new World(w.store); w2.T = w.T; await w2.game.load();
    const hi = await new Raw(w2).hello('สมชาย');
    expect(hi).toMatchObject({ t: 'hi', id: 1 });
    expect((hi as Msg<'hi'>).hero).toMatchObject({ cls: 'mystic', level: 33, gold: 4321 });
    expect(await new Raw(w2).hello('สมชาย', { code: 'คนละห้อง' })).toMatchObject({ k: 'code' });
  });
  it('ลบตัวละครต้องพิมพ์ชื่อให้ตรง', async () => {
    const w = new World(), a = await w.hero();
    a.up({ t: 'erase', name: 'ไม่ใช่' }); expect(w.game.info().count).toBe(1);
    a.up({ t: 'erase', name: 'สมชาย' }); expect(w.game.info().count).toBe(0); expect(a.closed).toBe(4002);
    expect(w.store.d['acc:1']).toBeUndefined();
  });
});

describe('อัปสเตตัสและสกิล', () => {
  it('แจกแต้มได้ไม่เกินที่มี และคืนแต้มได้ครบ', async () => {
    const a = await new World().hero(); a.h.points = 10; const hp = a.p.d.hp;
    a.up({ t: 'alloc', a: { vit: 11 } as never }); expect(a.h.points).toBe(10);
    a.up({ t: 'alloc', a: { vit: 6, str: 4, hack: 99, agi: -5 } as never }); expect(a.h.points).toBe(0); expect(a.h.alloc.vit).toBe(6); expect(a.p.d.hp).toBeGreaterThan(hp);
    a.up({ t: 'respec', k: 'stat' }); expect(a.h.points).toBe(10); expect(STATS.reduce((s, k) => s + a.h.alloc[k], 0)).toBe(0);
  });
  it('เลเวลขึ้นได้แต้มสเตตัสและแต้มสกิล', async () => {
    const w = new World(), a = await w.hero(), pt = a.h.points, sp = a.h.sp;
    w.game.give(a.p, { gold: 0, it: [], gd: {}, exp: 3000 }, 0, 0); w.step(30);
    expect(a.h.level).toBeGreaterThan(3); expect(a.h.points - pt).toBe((a.h.level - 1) * POINTS_PER_LEVEL); expect(a.h.sp - sp).toBe(a.h.level - 1);
    expect(a.get('level')).toMatchObject({ id: 1, lv: a.h.level });
  });
  it('สกิลต้องถึงเลเวลและมีแต้ม', async () => {
    const a = await new World().hero(); a.h.sp = 3; const s = a.h.skills.s4;
    a.up({ t: 'skill', id: 's4' }); expect(a.h.skills.s4).toBe(s); expect(a.h.sp).toBe(3);
    a.up({ t: 'skill', id: 's1' }); expect(a.h.sp).toBe(2);
    a.up({ t: 'respec', k: 'skill' }); expect(a.h.sp).toBe(3);
  });
  it('สายอาชีพเปิดที่เลเวล 40 ครั้งแรกฟรี ครั้งต่อไปเสียเบี้ย', async () => {
    const a = await new World().hero(), [x, y] = CLASSES.assassin.paths;
    a.up({ t: 'path', id: x!.id }); expect(a.h.path).toBe('');
    a.h.level = 40; a.h.gold = 6000; a.up({ t: 'path', id: x!.id }); expect(a.h.path).toBe(x!.id); expect(a.h.gold).toBe(6000);
    a.up({ t: 'path', id: y!.id }); expect(a.h.path).toBe(y!.id); expect(a.h.gold).toBe(1000);
    a.up({ t: 'path', id: x!.id }); expect(a.h.path).toBe(y!.id); expect(a.says('เบี้ยไม่พอ')).toBe(true);
  });
  it('เปลี่ยนอาชีพได้ทุกสาย แต้มไม่หาย', async () => {
    const a = await new World().hero(); a.h.points = 20; a.up({ t: 'alloc', a: { str: 20 } as never });
    for (const c of [...CLASS_IDS].reverse()) { a.up({ t: 'class', cls: c }); expect(a.h.cls).toBe(c); expect(a.h.points).toBe(20); expect(a.p.d.hp).toBeGreaterThan(0); }
  });
});

describe('ของและร้านค้า', () => {
  const kit = async () => { const w = new World(), a = await w.hero(); a.h.gold = 1e6; a.h.goods.crystal = 999; a.h.goods.shard = 999; a.h.goods.core = 99; return { w, a }; };
  it('สวม ถอด ขาย ย่อย และล็อก', async () => {
    const { w, a } = await kit(), mk = () => rollItem(w.game.rng, w.game.uid(), 1, 'E', 1, 'weapon'), x = mk(), y = mk(), z = mk(); a.h.bag = [x, y, z];
    const old = a.h.equip.weapon!; a.up({ t: 'equip', u: x.u }); expect(a.h.equip.weapon).toBe(x); expect(a.h.bag[0]).toBe(old);
    a.up({ t: 'unequip', s: 'weapon' }); expect(a.h.equip.weapon).toBeUndefined(); expect(a.h.bag).toHaveLength(4);
    a.up({ t: 'lock', u: y.u }); const g = a.h.gold; a.up({ t: 'sell', u: [y.u, z.u] }); expect(a.h.bag).toContain(y); expect(a.h.bag).not.toContain(z); expect(a.h.gold).toBeGreaterThan(g);
    const s = a.h.goods.shard = 5; a.up({ t: 'sell', u: [old.u], salt: true }); expect(a.h.goods.shard).toBeGreaterThan(s);
  });
  it('ตีบวกจนเต็มแล้วหยุด และเสียของทุกครั้ง', async () => {
    const { a } = await kit(), it0 = a.h.equip.weapon!; let n = 0; a.h.goods.crystal = 1e6; a.h.gold = 1e9;
    while (it0.p < 10 && n++ < 400) { const c = a.h.goods.crystal; a.up({ t: 'enhance', u: it0.u }); expect(a.h.goods.crystal).toBeLessThan(c); }
    expect(it0.p).toBeGreaterThanOrEqual(10); expect(a.get('enh')).toMatchObject({ u: it0.u });
  });
  it('ซื้อของใช้ได้ไม่เกินที่ถือไหว', async () => {
    const { a } = await kit(); a.h.goods.hp = 0; a.up({ t: 'buy', g: 'hp', n: 3 }); expect(a.h.goods.hp).toBe(3); a.up({ t: 'buy', g: 'hp', n: 999 }); expect(a.h.goods.hp).toBe(GOODS.hp.max);
    a.h.gold = 0; a.h.goods.mp = 0; a.up({ t: 'buy', g: 'mp', n: 1 }); expect(a.h.goods.mp).toBe(0);
  });
  it('พ่อค้าขายตามที่โชว์ และซื้อซ้ำชิ้นเดิมไม่ได้', async () => {
    const { a } = await kit(), q = traderStock(new Rng(hash(shopSeed(a.h.daily.day, 1))), a.h.level), n = a.h.bag.length, g = a.h.gold;
    a.up({ t: 'trade', i: 0 }); expect(a.h.bag).toHaveLength(n + 1); expect(a.h.gold).toBe(g - q[0]!.price); expect(a.h.bag.at(-1)).toMatchObject({ s: q[0]!.item.s, r: q[0]!.item.r });
    a.up({ t: 'trade', i: 0 }); a.up({ t: 'trade', i: 99 }); expect(a.h.bag).toHaveLength(n + 1);
  });
  it('ตีของใหม่ต้องเคยปิดเกตนั้น', async () => {
    const { a } = await kit(), n = a.h.bag.length; a.up({ t: 'forge', k: 'epic', s: 'weapon', g: 'E' }); expect(a.h.bag).toHaveLength(n);
    a.h.clears.E = 1; a.up({ t: 'forge', k: 'epic', s: 'weapon', g: 'E' }); expect(a.h.bag.at(-1)).toMatchObject({ s: 'weapon', r: FORGE.epic.r }); expect(a.h.goods.core).toBe(99 - FORGE.epic.core);
  });
  it('กล่องสุ่มเปิดได้เท่าที่มี', async () => {
    const { a } = await kit(); a.h.goods.box = 2; for (let i = 0; i < 4; i++) a.up({ t: 'box' }); expect(a.h.goods.box).toBe(0); expect(a.out.filter((m) => m.t === 'loot')).toHaveLength(2);
  });
  it('กระเป๋าเต็มแล้วของที่เกินถูกขายให้', async () => {
    const { w, a } = await kit(); a.h.bag = Array.from({ length: BAG_SIZE }, () => rollItem(w.game.rng, w.game.uid(), 1, 'E', 0, 'boots')); const g = a.h.gold;
    w.game.give(a.p, { gold: 0, it: [rollItem(w.game.rng, w.game.uid(), 1, 'E', 2, 'boots')], gd: {}, exp: 0 }, 0, 0); expect(a.h.bag).toHaveLength(BAG_SIZE); expect(a.h.gold).toBeGreaterThan(g);
  });
});

describe('คณะเงา', () => {
  const army = async () => { const w = new World(), a = await w.hero(); a.h.gold = 1e6; a.h.goods.shard = 999; a.h.level = 20; a.h.army = Array.from({ length: 8 }, () => ({ u: w.game.uid(), k: 'slime', g: 0, l: 1, x: 0, s: 0 })); return { w, a, u: a.h.army.map((s) => s.u) }; };
  it('หลอมจนครบดาวแล้วเลื่อนชั้น', async () => {
    const { a, u } = await army(); a.up({ t: 'promote', u: u[0]! }); expect(a.h.army[0]!.g).toBe(0);
    for (let i = 1; i <= 5; i++) a.up({ t: 'fuse', u: u[0]!, w: u[i]! }); expect(a.h.army).toHaveLength(3); expect(a.h.army[0]).toMatchObject({ s: 5, g: 0 });
    a.up({ t: 'fuse', u: u[0]!, w: u[6]! }); expect(a.h.army).toHaveLength(3);
    const c = promoteCost(a.h.army[0]!); a.up({ t: 'promote', u: u[0]! }); expect(a.h.army[0]).toMatchObject({ s: 0, g: 1 }); expect(a.h.goods.shard).toBe(999 - c.shard); expect(a.says(GRADES[1].name)).toBe(true);
  });
  it('ล็อกไว้ใช้หลอมหรือปล่อยไม่ได้ และตัวในทีมไม่ถูกปล่อย', async () => {
    const { a, u } = await army(); a.up({ t: 'lock', u: u[1]! }); a.up({ t: 'fuse', u: u[0]!, w: u[1]! }); expect(a.h.army).toHaveLength(8);
    a.up({ t: 'team', l: [u[2]!, u[2]!, 999999] }); expect(a.h.team).toEqual([u[2]]); a.up({ t: 'release', u }); expect(a.h.army.map((s) => s.u).sort()).toEqual([u[1]!, u[2]!].sort());
  });
  it('ฝึกเงาไม่เกินเลเวลนายบวกสาม และตั้งชื่อได้', async () => {
    const { a, u } = await army(); a.h.goods.shard = 999; for (let i = 0; i < 12; i++) { a.h.goods.shard = 999; a.up({ t: 'train', u: u[0]!, n: 999 }); } expect(a.h.army[0]!.l).toBe(23);
    a.up({ t: 'rename', u: u[0]!, n: 'เจ้าดำ' }); expect(a.h.army[0]!.n).toBe('เจ้าดำ'); a.up({ t: 'rename', u: u[0]!, n: '<script>' }); expect(a.h.army[0]!.n).toBe('เจ้าดำ'); a.up({ t: 'rename', u: u[0]!, n: '' }); expect(a.h.army[0]!.n).toBeUndefined();
  });
});

describe('ภารกิจ', () => {
  it('วินัยนายเงาให้แต้มสามแต้มวันละครั้ง แล้วเริ่มใหม่ตอนเที่ยงคืนไทย', async () => {
    const w = new World(), a = await w.hero(), pt = a.h.points; a.up({ t: 'daily' }); expect(a.h.points).toBe(pt);
    for (const d of DAILY) w.game.daily(a.p, d.id, d.need); a.up({ t: 'daily' }); a.up({ t: 'daily' }); expect(a.h.points).toBe(pt + 3); expect(a.h.goods.box).toBe(1);
    w.T += 24 * 3600e3; w.step(30); expect(a.h.daily).toMatchObject({ done: false }); expect(a.h.daily.n[DAILY[0].id]).toBe(0);
  });
  it('เควสต์หลักเดินได้จนจบทุกบท', async () => {
    const w = new World(), a = await w.hero(); a.up({ t: 'quest' }); expect(a.h.quest).toBe(0);
    a.h.level = 100; for (const g of GATE_IDS) a.h.clears[g] = 9; a.h.tally = { ...a.h.tally, carve: 999, enh: 99, duelWin: 9, duel: 9, daily: 9, boss: 99 } as typeof a.h.tally;
    a.h.army = Array.from({ length: 10 }, () => ({ u: w.game.uid(), k: 'slime', g: 4, l: 9, x: 0, s: 0 })); a.h.team = a.h.army.map((s) => s.u);
    for (let i = 0; i < QUESTS.length; i++) { a.h.qn = 999; a.up({ t: 'quest' }); expect(a.h.quest, QUESTS[i]!.id).toBe(i + 1); } a.up({ t: 'quest' }); expect(a.h.quest).toBe(QUESTS.length);
  });
});

describe('เกต', () => {
  it('เปิดเกตเกินเลเวลไปมากไม่ได้ เพื่อนตามเข้ามาได้ หลุดแล้วกลับที่เดิม', async () => {
    const w = new World(), a = await w.hero(), b = await w.hero('สมหญิง', 'healer');
    a.up({ t: 'open', g: 'S', lv: 70 }); expect(a.p.zone!.kind).toBe('hub'); a.up({ t: 'open', g: 'E', lv: 2 }); expect(a.p.zone!.kind).toBe('hub');
    a.up({ t: 'open', g: 'E', lv: 1 }); const z = a.p.zone!; expect(z.kind).toBe('gate'); a.up({ t: 'ready' }); w.step(25);
    b.up({ t: 'join', z: z.id }); expect(b.p.zone).toBe(z); b.up({ t: 'ready' }); expect(z.players.size).toBe(2);
    const tk = b.get('hi')!.token; w.game.close(b.s); w.step(20 * 20); const b2 = new Raw(w); await b2.hello('สมหญิง', { token: tk }); expect(b2.get('zone')).toMatchObject({ k: 'gate', id: z.id });
    w.game.close(b2.s); w.step(20 * 65); const b3 = new Raw(w); await b3.hello('สมหญิง', { token: tk }); expect(b3.get('zone')).toMatchObject({ k: 'hub' });
    a.up({ t: 'leave' }); expect(a.p.zone!.kind).toBe('hub'); w.step(20 * 8); expect(w.game.zones.has(z.id)).toBe(false); expect(w.errs).toEqual([]);
  });
  it('ผังเกตทุกแบบเดินถึงห้องบอสได้', () => {
    for (const g of GATE_IDS) for (let s = 1; s <= 60; s++) {
      const D = buildDungeon(g, s * 7919), seen = new Set([0]), q = [0];
      while (q.length) { const at = q.pop()!; for (const d of D.doors) if (d.rooms.includes(at)) for (const r of d.rooms) if (!seen.has(r)) { seen.add(r); q.push(r); } }
      expect(seen.size, `${g} เมล็ด ${s}`).toBe(D.rooms.length); expect(D.rooms.filter((r) => r.kind === 'boss')).toHaveLength(1); expect(D.seals).toHaveLength(6);
    }
  });
  it('บอทสองคนปิดเกต E ได้ และได้รางวัลครั้งแรก', async () => {
    const s = new Sim(), a = await s.join({ name: 'ก๊อก', cls: 'boxer', skill: 0.6 }), b = await s.join({ name: 'ข้าว', cls: 'healer', skill: 0.6 });
    s.until(() => s.bots.every((q) => q.kind === 'hub' && !!q.d), 5); a.up({ t: 'open', g: 'E', lv: 1 }); s.until(() => a.kind === 'gate', 3); b.up({ t: 'join', z: a.zone });
    const t = s.until(() => s.bots.every((q) => q.cleared), 900); expect(t).toBeGreaterThan(30); expect(s.errs).toEqual([]);
    const h = s.game.players.get(a.id)!.hero; expect(h.clears.E).toBe(1); expect(h.level).toBeGreaterThan(1); expect(h.gold).toBeGreaterThan(120);
  }, 60000);
  it('ล้มทั้งทีมแล้วกลับจุดเริ่มได้จริงแม้เน็ตช้า ตำแหน่งเก่าที่มาถึงทีหลังไม่ดึงตัวกลับ', async () => {
    const s = new Sim(110), l = [await s.join({ name: 'ก๊อก', cls: 'boxer' }), await s.join({ name: 'ข้าว', cls: 'healer' })];
    s.until(() => l.every((q) => q.kind === 'hub' && !!q.d), 5); l[0]!.up({ t: 'open', g: 'E', lv: 1 }); s.until(() => l[0]!.kind === 'gate', 3); l[1]!.up({ t: 'join', z: l[0]!.zone }); s.until(() => l[1]!.kind === 'gate', 3); s.until(() => false, 1.5);
    const ps = l.map((q) => s.game.players.get(q.id)!), z = ps[0]!.zone as unknown as { dun: Dungeon; now: number; hurtPlayer(p: Player, v: number, s: object, H: number): void }, D = z.dun, gap = (p: { x: number; z: number }, q: { x: number; z: number }) => Math.hypot(p.x - q.x, p.z - q.z);
    const far = D.rooms.reduce((a, r) => (gap(r, D.spawn) > gap(a, D.spawn) ? r : a)); expect(gap(far, D.spawn)).toBeGreaterThan(40);
    // เดินไปถึงห้องไกล (ปักตำแหน่งทั้งสองฝั่งจนข้อความเก่าในสายหมด) แล้วล้มพร้อมกัน
    for (let i = 0; i < 12; i++) { ps.forEach((p, k) => { p.x = l[k]!.x = far.x + k; p.z = l[k]!.z = far.z; p.hist.length = 0; }); s.step(); }
    for (const p of ps) { p.freeRise = false; p.hero.goods.wake = 0; p.inv.length = 0; z.hurtPlayer(p, 1e9, { id: 99, lv: 1, x: p.x, z: p.z }, z.now); }
    expect(ps.map((p) => p.down)).toEqual([true, true]); expect(s.until(() => ps.every((p) => !p.down), 9)).toBeGreaterThan(1); s.until(() => false, 0.7);
    ps.forEach((p, k) => { expect(gap(p, D.spawn)).toBeLessThan(10); expect(gap(p, l[k]!)).toBeLessThan(3); }); expect(s.errs).toEqual([]);
  });
  it('ทุกเกตเล่นจบได้ในระดับต้นและระดับสูงสุด', async () => {
    for (const g of GATE_IDS) for (const lv of [gateLevels(GATES[g])[0]!, gateLevels(GATES[g]).at(-1)!]) {
      const s = new Sim(); for (const [i, c] of (['guardian', 'mystic', 'glaive'] as const).entries()) await s.join({ name: `บอท${i}`, cls: c, skill: 0.5 });
      s.until(() => s.bots.every((q) => q.kind === 'hub' && !!q.d), 5); for (const q of s.bots) boost(s, q, Math.max(1, lv - 1)); s.until(() => false, 1.5);
      const a = s.bots[0]!; a.up({ t: 'open', g, lv }); s.until(() => a.kind === 'gate', 3); for (const q of s.bots.slice(1)) q.up({ t: 'join', z: a.zone });
      expect(s.until(() => s.bots.every((q) => q.cleared), 1500), `${g} ${lv}`).toBeGreaterThan(30); expect(s.errs).toEqual([]);
    }
  }, 120000);
});

describe('ลานประลอง', () => {
  const NAMES = ['สมชาย', 'สมหญิง', 'สมศักดิ์'];
  /** สามคนในเมือง คนแรกตั้งลาน ที่เหลือเข้าร่วม */
  const ring = async (mode: 'team' | 'ffa', sides: number[]) => {
    const w = new World(), l: Raw[] = [];
    for (const [i, n] of NAMES.entries()) l.push(await w.hero(n, CLASS_IDS[i], `1.1.1.${i}`));
    l[0]!.up({ t: 'duel', k: 'make', mode, army: false });
    const id = l[0]!.get('duels')!.l[0]!.id;
    for (const q of l.slice(1)) q.up({ t: 'duel', k: 'join', id });
    l.forEach((q, i) => q.up({ t: 'duel', k: 'side', side: sides[i]! }));
    return { w, l, id };
  };
  const begin = (w: World, l: Raw[]) => { l[0]!.up({ t: 'duel', k: 'start' }); for (const q of l) q.up({ t: 'ready' }); w.step(90); };
  const fell = (q: Raw, by: Raw) => { const z = q.p.zone as unknown as { hurtPlayer(p: Player, v: number, s: object, H: number): void; now: number }; q.p.inv.length = 0; z.hurtPlayer(q.p, 1e9, { id: by.p.id, lv: 60, x: by.p.x, z: by.p.z }, z.now); w1(q); };
  const w1 = (q: Raw) => q.w.step(1);

  it('ต้องมีสองฝ่าย และคนตั้งลานเท่านั้นที่กดเริ่มได้', async () => {
    const { w, l: [a, b, c] } = await ring('team', [1, 1, 1]);
    a!.up({ t: 'duel', k: 'start' }); expect(a!.p.zone!.kind).toBe('hub'); expect(a!.says('2 ฝ่าย')).toBe(true);
    c!.up({ t: 'duel', k: 'side', side: 2 }); b!.up({ t: 'duel', k: 'start' }); expect(b!.p.zone!.kind).toBe('hub');
    begin(w, [a!, b!, c!]); for (const q of [a!, b!, c!]) expect(q.p.zone!.kind).toBe('duel');
    expect([a!.p.team, b!.p.team, c!.p.team]).toEqual([1, 1, 2]); expect(w.errs).toEqual([]);
  });
  it('ล้มแล้วลุกเองไม่ได้ เพื่อนร่วมฝั่งดึงขวัญได้ยกละครั้ง ชนะสองยกจบ', async () => {
    const { w, l: [a, b, c] } = await ring('team', [1, 1, 2]);
    begin(w, [a!, b!, c!]); b!.h.goods.wake = 3;
    fell(b!, c!); expect(b!.p.down).toBe(true); w.step(30);
    b!.up({ t: 'rise' }); b!.up({ t: 'rise', wake: true }); expect(b!.p.down).toBe(true); expect(b!.h.goods.wake).toBe(3);
    c!.p.place(b!.p.x + 1, b!.p.z, 0); c!.up({ t: 'lift', id: b!.p.id }); expect(b!.p.down).toBe(true);
    a!.p.place(b!.p.x + 1, b!.p.z, 0); a!.up({ t: 'lift', id: b!.p.id }); expect(b!.p.down).toBe(false); expect(b!.p.hp / b!.p.d.hp).toBeCloseTo(0.22, 1);
    fell(b!, c!); a!.p.place(b!.p.x + 1, b!.p.z, 0); a!.up({ t: 'lift', id: b!.p.id }); expect(b!.p.down).toBe(true);
    fell(a!, c!); w.step(2); expect(c!.get('duelEnd')).toMatchObject({ win: -2 });
    c!.out = []; w.step(140); expect([a!.p.down, b!.p.down]).toEqual([false, false]); expect(c!.out.filter((m) => m.t === 'count').map((m) => (m as Msg<'count'>).n)).toEqual([3, 2, 1, 0]);
    fell(a!, c!); fell(b!, c!); w.step(2); expect(c!.get('duelEnd')).toMatchObject({ win: 2, names: [NAMES[2]] });
    w.step(150); expect(a!.p.zone!.kind).toBe('hub'); expect([a!.h.tally.duelWin, c!.h.tally.duelWin, a!.h.tally.duel]).toEqual([0, 1, 1]); expect(w.errs).toEqual([]);
  });
  it('ออกกลางคันแล้วตั้งลานใหม่ได้ทันที คนที่เหลือสู้กันต่อ', async () => {
    const { w, l: [a, b, c], id } = await ring('ffa', [1, 1, 1]);
    begin(w, [a!, b!, c!]); a!.up({ t: 'leave' }); a!.up({ t: 'ready' }); expect(a!.p.zone!.kind).toBe('hub'); expect(b!.p.zone!.kind).toBe('duel');
    a!.up({ t: 'duel', k: 'make', mode: 'team', army: true }); w.step(4); const l = a!.get('duels')!.l;
    expect(l.find((q) => q.id !== id)).toMatchObject({ host: a!.p.id, on: false }); expect(l.find((q) => q.id === id)!.sides.map((q) => q[0])).toEqual([b!.p.id, c!.p.id]);
    fell(b!, c!); w.step(2); expect(c!.get('duelEnd')).toMatchObject({ win: c!.p.id }); expect(w.errs).toEqual([]);
  });
});

describe('ข้อความแปลกปลอม', () => {
  it('ขยะจากเครื่องผู้เล่นไม่ทำให้เซิร์ฟเวอร์พัง', async () => {
    const w = new World(), a = await w.hero(), R = new Rng(7), kinds = ['cast', 'hit', 'dodge', 'use', 'order', 'carve', 'lift', 'rise', 'swap', 'domain', 'open', 'join', 'leave', 'retry', 'chest', 'rest', 'chat', 'emote', 'equip', 'unequip', 'sell', 'lock', 'enhance', 'buy', 'trade', 'forge', 'box', 'alloc', 'respec', 'skill', 'path', 'title', 'look', 'class', 'team', 'fuse', 'promote', 'train', 'release', 'rename', 'quest', 'daily', 'travel', 'repin', 'duel', 'ready'];
    const junk = () => R.pick([null, -1, 0, 1, 2, 7, 1e9, 0.5, '', 'E', 'hp', '__proto__', 'constructor', 'weapon', 'epic', 'a1', 's1', 'ult', 'make', 'start', [], [0, 0], [1e9, -1e9], [1, 2, 3], {}, { str: 1 }, { __proto__: 1 }, true]);
    for (const j of ['', 'x', '[]', '1', 'null', '{"t":"__proto__"}', '{"t":5}']) expect(parseUp(j)).toBeNull();
    for (let i = 0; i < 6000; i++) {
      if (i === 2000) a.up({ t: 'open', g: 'E', lv: 1 });
      const m: Record<string, unknown> = { t: R.pick(kinds) }; for (const k of ['n', 'a', 'y', 'p', 'at', 'h', 'e', 'g', 'o', 'tg', 'id', 'q', 'wake', 'lv', 'z', 'i', 'm', 'u', 's', 'salt', 'k', 'cls', 'look', 'l', 'w', 'to', 'side', 'mode', 'army']) if (R.chance(0.7)) m[k] = junk();
      w.game.message(a.s, JSON.stringify(m)); w.game.message(a.s, new Uint8Array(R.int(20)).map(() => R.int(256)).buffer); if (i % 40 === 0) w.step(21);
    }
    expect(w.errs).toEqual([]); expect(Number.isFinite(a.h.gold)).toBe(true); expect(a.h.gold).toBeGreaterThanOrEqual(0); expect(Number.isFinite(a.p.x)).toBe(true); for (const s of SLOTS) if (a.h.equip[s]) expect(a.h.equip[s]!.s).toBe(s);
  }, 60000);
});
