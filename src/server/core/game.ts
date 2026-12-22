/** ศูนย์กลางของเซิร์ฟเวอร์: บัญชี การเชื่อมต่อ โซน การให้รางวัล และการบันทึก  ไม่ผูกกับ Node หรือ Cloudflare */
import { CLASS_IDS, type ClassId, UNLOCK, CLASSES, type SkillSlot, PATH_LEVEL, DOMAIN } from '../../shared/data/classes.ts';
import { AFFIXES, gateLevels, GATES } from '../../shared/data/gates.ts';
import { BAG_SIZE, type Good, GOODS, type Goods, type Item, rollItem, sellPrice } from '../../shared/data/items.ts';
import { cleanLook } from '../../shared/data/look.ts';
import type { GateId } from '../../shared/data/mobs.ts';
import { DAILY, type DailyId, hunterRank, TITLES } from '../../shared/data/quests.ts';
import { type Shadow, shadowExpNext } from '../../shared/data/shadows.ts';
import { expNext, LEVEL_CAP, POINTS_PER_LEVEL } from '../../shared/data/stats.ts';
import { dailyDone, emptyGoods, freshDaily, freshSkills, newHero, titleHave } from '../../shared/hero.ts';
import { decodeState, type Down, type DuelLobby, type Hero, MAX_PLAYERS, type Peer, PROTO, type Up } from '../../shared/net.ts';
import { clamp, dist2, Rng } from '../../shared/rng.ts';
import { cleanName, hashSecret, randomHex, same, sha } from './auth.ts';
import { parseUp } from './check.ts';
import { DuelZone } from './duel.ts';
import { GateZone } from './gate.ts';
import { growth } from './growth.ts';
import { HubZone } from './hub.ts';
import { Player } from './player.ts';
import type { Account, Conn, Meta, Store } from './types.ts';
import type { Zone } from './zone.ts';

export interface Sess { conn: Conn; ip: string; p: Player | null; n: number; at: number }
const dayOf = (ms: number) => new Date(ms + 7 * 3600000).toISOString().slice(0, 10);
const SLOT_RE = /^(a[1-4]|s[1-4]|ult)$/;
void AFFIXES;

export class Game {
  /** เวลาเซิร์ฟเวอร์ (มิลลิวินาทีนับจากเริ่ม) */ now = 0;
  private readonly t0: number;
  readonly players = new Map<number, Player>();
  readonly accs = new Map<number, Account>();
  readonly zones = new Map<string, Zone>();
  readonly hub: HubZone;
  readonly rng = new Rng((Math.random() * 4294967295) >>> 0);
  private meta: Meta | null = null;
  private lastUid = 1000;
  private zoneN = 1; private duelN = 1;
  private lobbies = new Map<number, DuelLobby>();
  private newGates = false; private newPeers = false; private newDuels = false;
  private slowAt = 0; private day = '';
  private queue: Promise<void> = Promise.resolve();
  private fails = new Map<string, { n: number; at: number }>();
  private repin = new Map<number, number>();
  onError: (e: unknown) => void = (e) => console.error(e);

  constructor(private readonly store: Store, private readonly clock: () => number = Date.now) {
    this.t0 = clock() - 1000;
    this.now = 1000;
    this.hub = new HubZone(this);
    this.zones.set('hub', this.hub);
  }
  async load() {
    const all = await this.store.load();
    this.meta = (all.meta as Meta | undefined) ?? null;
    for (let i = 1; i <= MAX_PLAYERS; i++) {
      const a = all[`acc:${i}`] as Account | undefined;
      if (!a) continue;
      if (a.hero) { this.mend(a.hero); for (const x of [...a.hero.bag, ...a.hero.army, ...Object.values(a.hero.equip)]) this.lastUid = Math.max(this.lastUid, x!.u); }
      this.accs.set(i, a);
    }
    this.day = dayOf(this.clock());
  }
  /** เติมช่องที่ขาดเมื่อข้อมูลเก่ามาจากรุ่นก่อน */
  private mend(h: Hero) {
    const d = newHero(h.name, h.cls, h.look, this.day);
    for (const k in d) if ((h as unknown as Record<string, unknown>)[k] === undefined) (h as unknown as Record<string, unknown>)[k] = (d as unknown as Record<string, unknown>)[k];
    h.goods = { ...emptyGoods(), ...h.goods }; h.skills = { ...freshSkills(), ...h.skills }; h.tally = { ...d.tally, ...h.tally };
    h.look = cleanLook(h.look);
  }
  info() { return { fresh: !this.meta, count: this.accs.size, max: MAX_PLAYERS, online: [...this.players.values()].filter((p) => p.conn).length }; }
  uid() { return ++this.lastUid; }
  nameOf(id: number) { return this.accs.get(id)?.name ?? '?'; }
  get busy() { return [...this.players.values()].some((p) => p.conn); }

  // ---------------------------------------------------------------- วงรอบ
  tick() {
    const t = this.clock() - this.t0, dt = clamp((t - this.now) / 1000, 0.001, 0.12);
    this.now = t;
    for (const z of [...this.zones.values()]) { z.now = t; try { z.step(z === this.hub ? dt : Math.min(dt, 0.1)); } catch (e) { this.onError(e); } }
    if (t > this.slowAt) { this.slowAt = t + 1000; this.slow(); }
    if (this.newGates) { this.newGates = false; this.all({ t: 'gates', l: this.gateList() }); }
    if (this.newDuels) { this.newDuels = false; this.all({ t: 'duels', l: [...this.lobbies.values()] }); }
    if (this.newPeers) { this.newPeers = false; this.all({ t: 'peers', l: this.peers() }); }
    for (const p of this.players.values()) { p.flushLate(t); this.flush(p); }
    for (const z of [...this.zones.values()]) {
      if (z.dead) { for (const p of [...z.players.values()]) if (p.conn) this.toHub(p); else z.leave(p); this.zones.delete(z.id); this.gatesChanged(); continue; }
      z.snap();
    }
  }
  private last = 0;
  private slow() {
    const t = this.now, wall = this.clock(), day = dayOf(wall), dt = this.last ? (t - this.last) / 1000 : 0;
    this.last = t;
    for (const p of [...this.players.values()]) {
      if (p.conn) {
        if (p.acc.hero) { p.hero.tally.play += dt; if (p.hero.daily.day !== day) this.newDay(p, day); }
        if (p.dirty && t > p.saveAt) this.save(p);
      } else if (t - p.goneAt > (p.zone?.kind === 'gate' ? 60000 : p.zone?.kind === 'duel' ? 12000 : 0)) {
        p.zone?.leave(p); this.save(p); this.players.delete(p.id); this.quitDuel(p.id); this.gatesChanged(); this.peersChanged();
      }
    }
    this.day = day;
  }
  private newDay(p: Player, day: string) { p.hero.daily = freshDaily(day); p.hero.shop = []; p.sync('daily', 'shop'); }
  private flush(p: Player) { if (p.out.length) { if (p.conn) p.conn.send(JSON.stringify(p.out)); p.out = []; } }
  private all(e: Down) { for (const p of this.players.values()) if (p.conn && p.acc.hero) p.push(e); }
  say(m: string, k: 'good' | 'bad' | 'info' | 'system' = 'info') { this.all({ t: 'say', m, k }); }
  gatesChanged() { this.newGates = true; this.newPeers = true; }
  peersChanged() { this.newPeers = true; }
  private gateList() { return [...this.zones.values()].filter((z): z is GateZone => z instanceof GateZone && z.open).map((z) => ({ z: z.id, g: z.gate, lv: z.lv, frenzy: z.frenzy, who: [...z.players.keys()], boss: z.bossOn })); }
  private peers(): Peer[] {
    const o: Peer[] = [];
    for (const a of this.accs.values()) {
      const h = a.hero, p = this.players.get(a.id);
      if (h) o.push({ id: a.id, name: h.name, cls: h.cls, path: h.path, look: h.look, level: h.level, title: h.title, rank: hunterRank(h.clears), zone: p?.zone?.id ?? '', online: !!p?.conn });
    }
    return o;
  }

  // ---------------------------------------------------------------- การเชื่อมต่อ
  open(conn: Conn, ip = ''): Sess { return { conn, ip, p: null, n: 0, at: 0 }; }
  close(s: Sess) {
    const p = s.p;
    if (!p || p.conn !== s.conn) return;
    p.conn = null; p.ready = false; p.out = []; p.goneAt = this.now;
    this.save(p); this.peersChanged(); this.quitDuel(p.id);
    if (p.zone?.kind === 'hub') { p.zone.leave(p); this.players.delete(p.id); }
  }
  message(s: Sess, data: string | ArrayBuffer) {
    const w = this.clock();
    if (w - s.at > 1000) { s.at = w; s.n = 0; }
    if (++s.n > 160) { if (s.n > 800) s.conn.close(4008, 'rate'); return; }
    const p = s.p && s.p.conn === s.conn ? s.p : null;
    this.now = Math.max(this.now, w - this.t0 - 50 > this.now ? this.now : w - this.t0);
    if (typeof data !== 'string') { if (p) this.state(p, data); return; }
    if (data.length > 6000) return;
    const m = parseUp(data);
    if (!m) return;
    if (m.t === 'ping') { s.conn.send(JSON.stringify([{ t: 'pong', c: m.c, s: Math.round(w - this.t0) }])); if (p && m.r > 0) p.owl = clamp(m.r / 2, 4, 260); return; }
    if (!p) { if (m.t === 'hello' && !s.p) this.queue = this.queue.then(() => this.hello(s, m)).catch(this.onError); return; }
    try { this.command(p, m); } catch (e) { this.onError(e); }
  }
  private state(p: Player, b: ArrayBuffer) {
    if (!p.ready || !p.zone) return;
    const q = decodeState(b);
    if (!q) return;
    p.lastSeen = this.now;
    if (p.down && p.zone.kind !== 'hub') return;
    // เพิ่งถูกย้ายที่: ตำแหน่งเก่าที่ยังค้างในสายไม่นับ จนกว่าเครื่องผู้เล่นจะตอบจากที่ใหม่
    if (p.hop) {
      p.hop.at ||= this.now;
      if (dist2(q.x, q.z, p.hop.x, p.hop.z) > 2.25) {
        if (this.now - p.hop.at > 2000) { p.hop.at = this.now; p.push({ t: 'tp', id: p.id, x: p.x, z: p.z, y: p.yaw, how: 'go' }); }
        return;
      }
      p.hop = null;
    }
    // กันค่าผิดปกติ: กระโดดไกลเกินจริงในครั้งเดียวไม่รับ
    if (p.zone.kind !== 'hub' && p.hist.length && dist2(p.x, p.z, q.x, q.z) > 26 * 26) { p.push({ t: 'tp', id: p.id, x: p.x, z: p.z, y: p.yaw, how: 'go' }); return; }
    p.move(clamp(q.t, this.now - 350, this.now), q.x, q.z, q.yaw, q.mv);
  }
  private blocked(ip: string) { const f = this.fails.get(ip); return !!f && f.n >= 8 && this.clock() - f.at < 60000; }
  private fail(ip: string) { const w = this.clock(), f = this.fails.get(ip); if (f && w - f.at < 60000) { f.n++; f.at = w; } else this.fails.set(ip, { n: 1, at: w }); }

  private async hello(s: Sess, m: Extract<Up, { t: 'hello' }>) {
    const no = (k: string, msg: string) => s.conn.send(JSON.stringify([{ t: 'no', k, m: msg }]));
    if (s.p) return;
    if (m.v !== PROTO) return no('ver', 'เกมมีรุ่นใหม่แล้ว รีเฟรชหน้านี้หนึ่งครั้ง');
    if (this.blocked(s.ip)) return no('slow', 'ลองผิดหลายครั้ง รอสักครู่แล้วลองใหม่');
    const name = cleanName(m.name);
    if (!name) return no('name', 'ชื่อต้องยาว 2–14 ตัว ใช้ไทย อังกฤษ หรือตัวเลข');
    let acc = [...this.accs.values()].find((a) => a.name.toLowerCase() === name.toLowerCase());
    if (m.token) {
      const t = await sha(m.token);
      if (acc?.tokens.some((x) => same(x, t))) return this.login(s, acc, m.token, false);
      if (!m.pin) return no('token', 'ออกจากระบบไปแล้ว ใส่รหัสอีกครั้ง');
    }
    if (!/^\d{4,8}$/.test(m.pin)) return no('pin', 'PIN เป็นตัวเลข 4–8 หลัก');
    const code = m.code.trim(), first = !this.meta;
    if (!this.meta) {
      if ([...code].length < 4) return no('code', 'ตั้งรหัสห้องอย่างน้อย 4 ตัว แล้วบอกเพื่อน');
      const salt = randomHex();
      this.meta = { v: 1, salt, hash: await hashSecret(code, salt), made: this.clock() };
      await this.store.put('meta', this.meta);
    } else if (!same(this.meta.hash, await hashSecret(code, this.meta.salt))) { this.fail(s.ip); return no('code', 'รหัสห้องไม่ถูก'); }
    if (acc) {
      const re = (this.repin.get(acc.id) ?? 0) > this.clock();
      if (!re && !same(acc.hash, await hashSecret(m.pin, acc.salt))) { this.fail(s.ip); return no('pin', 'ชื่อนี้มีเจ้าของแล้ว และ PIN ไม่ตรง'); }
      if (re) { this.repin.delete(acc.id); acc.salt = randomHex(); acc.hash = await hashSecret(m.pin, acc.salt); acc.tokens = []; }
    } else {
      let id = 1;
      while (this.accs.has(id)) id++;
      if (id > MAX_PLAYERS) return no('full', 'ห้องนี้ครบ 7 คนแล้ว');
      const salt = randomHex();
      acc = { id, name, salt, hash: await hashSecret(m.pin, salt), tokens: [], hero: null, seen: this.clock() };
      this.accs.set(id, acc);
    }
    const token = randomHex(24);
    acc.tokens = [await sha(token), ...acc.tokens].slice(0, 5);
    await this.store.put(`acc:${acc.id}`, acc);
    this.login(s, acc, token, first);
  }
  private login(s: Sess, acc: Account, token: string, fresh: boolean) {
    let p = this.players.get(acc.id);
    if (p?.conn) { const c = p.conn; p.conn = null; c.send(JSON.stringify([{ t: 'no', k: 'dup', m: 'มีการเข้าเล่นชื่อนี้จากเครื่องอื่น' }])); c.close(4001, 'dup'); }
    if (!p) { p = new Player(acc); this.players.set(acc.id, p); }
    acc.seen = this.clock();
    s.p = p; p.conn = s.conn; p.ready = false; p.out = [];
    p.push({ t: 'hi', id: acc.id, token, hero: acc.hero, now: Math.round(this.now), peers: this.peers(), fresh });
    if (acc.hero) this.begin(p);
  }
  private begin(p: Player) {
    const day = dayOf(this.clock());
    if (p.hero.daily.day !== day) this.newDay(p, day);
    p.push({ t: 'gates', l: this.gateList() });
    p.push({ t: 'duels', l: [...this.lobbies.values()] });
    if (p.zone) p.zone.sendZone(p); else this.hub.enter(p);
    this.peersChanged(); this.gatesChanged();
    for (const q of this.players.values()) if (q !== p && q.conn) q.say(`${p.hero.name} เข้ามาในพระนครแล้ว`, 'system');
  }

  // ---------------------------------------------------------------- คำสั่ง
  private command(p: Player, m: Up) {
    if (!p.acc.hero) { if (m.t === 'make') this.make(p, m.cls, m.look); return; }
    if (p.zone) p.zone.now = this.now;
    switch (m.t) {
      case 'hello': case 'make': case 'ping': return;
      case 'ready': if (p.zone && !p.ready) p.zone.onReady(p); return;
      case 'cast': if (SLOT_RE.test(m.a)) p.zone?.on(p, m); return;
      case 'chat': this.chat(p, m.m); return;
      case 'emote': if (p.ready && m.e.length < 24) p.zone?.bcast({ t: 'emote', id: p.id, e: m.e }); return;
      case 'open': this.openGate(p, m.g, m.lv); return;
      case 'join': { const z = this.zones.get(m.z); if (z instanceof GateZone && z.open && p.zone === this.hub) this.move(p, z); else p.say('เกตนี้ปิดไปแล้ว', 'bad'); return; }
      case 'leave': if (p.zone && p.zone !== this.hub) { const z = p.zone; this.toHub(p, z instanceof GateZone ? z.gate : undefined); } return;
      case 'duel': this.duel(p, m); return;
      case 'repin': { const a = this.accs.get(m.id); if (a && a.id !== p.id) { this.repin.set(a.id, this.clock() + 600000); this.say(`${p.hero.name} อนุญาตให้ ${a.name} ตั้ง PIN ใหม่ได้ใน 10 นาที`, 'system'); } return; }
      case 'erase': this.erase(p, m.name); return;
      default: if (!growth(this, p, m)) p.zone?.on(p, m);
    }
  }
  private make(p: Player, cls: string, look: unknown) {
    if (!(CLASS_IDS as readonly string[]).includes(cls)) return;
    const h = newHero(p.acc.name, cls as ClassId, cleanLook(look), dayOf(this.clock()));
    const R = this.rng;
    for (const s of ['weapon', 'armor', 'boots'] as const) h.equip[s] = { ...rollItem(R, this.uid(), 1, 'E', 0, s) };
    p.acc.hero = h; p.refresh(true); this.save(p);
    p.push({ t: 'me', h });
    this.say(`${h.name} ตื่นขึ้นเป็นนายเงาสาย${CLASSES[h.cls].name}`, 'system');
    this.begin(p);
  }
  private erase(p: Player, name: string) {
    if (name.trim() !== p.acc.name) { p.say('พิมพ์ชื่อไม่ตรง', 'bad'); return; }
    p.zone?.leave(p); this.quitDuel(p.id);
    this.players.delete(p.id); this.accs.delete(p.id);
    void this.store.put(`acc:${p.id}`, null).catch(this.onError);
    p.conn?.send(JSON.stringify([{ t: 'no', k: 'gone', m: 'ลบตัวละครแล้ว' }])); p.conn?.close(4002, 'erased'); p.conn = null;
    this.peersChanged();
  }
  private chat(p: Player, s: string) {
    const m = s.replace(/[\u0000-\u001f\u007f]/g, ' ').trim().slice(0, 140);
    if (m) this.all({ t: 'chat', id: p.id, m });
  }

  // ---------------------------------------------------------------- เปลี่ยนโซน
  private move(p: Player, z: Zone) { p.zone?.leave(p); z.now = this.now; z.enter(p); this.gatesChanged(); }
  toHub(p: Player, from?: GateId) {
    p.zone?.leave(p);
    this.hub.now = this.now; this.hub.enter(p, from); this.save(p); this.gatesChanged();
  }
  private openGate(p: Player, g: string, lv: number) {
    const d = Object.hasOwn(GATES, g) ? GATES[g as GateId] : null;
    if (!d || p.zone !== this.hub) return;
    if (!gateLevels(d).includes(lv)) return;
    if (lv > p.hero.level + 8) { p.say(`ลึกเกินไปสำหรับตอนนี้ ต้องเลเวล ${lv - 8} ขึ้นไป`, 'bad'); return; }
    if ([...this.zones.values()].filter((z) => z instanceof GateZone && !z.dead).length >= MAX_PLAYERS) { p.say('เปิดเกตพร้อมกันเกินไป', 'bad'); return; }
    const frenzy = p.hero.level >= 5 && Math.random() < 0.1, z = new GateZone(this, `g${this.zoneN++}`, d.id, frenzy ? Math.min(100, lv + 3) : lv, frenzy);
    this.zones.set(z.id, z);
    this.say(frenzy ? `เกต ${d.id} “${d.name}” คลั่ง! ${p.hero.name} ถูกดูดเข้าไปแล้ว ของข้างในดีกว่าปกติ` : `${p.hero.name} เปิดเกต ${d.id} “${d.name}” เลเวล ${lv}`, frenzy ? 'bad' : 'system');
    this.move(p, z);
  }
  /** จัดคณะเงาใหม่กลางเกต (เฉพาะตอนปลอดศัตรู) */
  regroup(p: Player) { if (p.zone instanceof GateZone && p.ready) p.zone.regroup(p); }

  // ---------------------------------------------------------------- ประลอง
  private lobbyOf(id: number) { return [...this.lobbies.values()].find((l) => l.sides.some(([i]) => i === id)); }
  private quitDuel(id: number) {
    const l = this.lobbyOf(id);
    if (!l || l.on) return;
    l.sides = l.sides.filter(([i]) => i !== id);
    if (!l.sides.length) this.lobbies.delete(l.id); else if (l.host === id) l.host = l.sides[0]![0];
    this.newDuels = true;
  }
  endDuel(id: number) { const l = this.lobbies.get(id); if (l) { l.on = false; l.z = ''; l.sides = l.sides.filter(([i]) => this.players.get(i)?.conn); if (!l.sides.length) this.lobbies.delete(id); this.newDuels = true; } }
  /** ออกกลางคันระหว่างประลอง: ถอดชื่อออก จะได้ตั้งหรือเข้าลานอื่นต่อได้ทันที */
  dropDuel(id: number, who: number) {
    const l = this.lobbies.get(id);
    if (!l?.on) return;
    l.sides = l.sides.filter(([i]) => i !== who);
    if (!l.sides.length) this.lobbies.delete(id); else if (l.host === who) l.host = l.sides[0]![0];
    this.newDuels = true;
  }
  private duel(p: Player, m: Extract<Up, { t: 'duel' }>) {
    const mine = this.lobbyOf(p.id);
    this.newDuels = true;
    switch (m.k) {
      case 'make': if (!mine) { const id = this.duelN++; this.lobbies.set(id, { id, host: p.id, mode: m.mode === 'ffa' ? 'ffa' : 'team', army: m.army !== false, sides: [[p.id, 1]], on: false, z: '' }); this.say(`${p.hero.name} ตั้งลานประลอง รอผู้ท้าชิง`, 'system'); } return;
      case 'join': {
        const l = this.lobbies.get(m.id ?? 0);
        if (!l || l.on || l === mine) return;
        this.quitDuel(p.id);
        const c = (s: number) => l.sides.filter((x) => x[1] === s).length;
        l.sides.push([p.id, c(1) <= c(2) ? 1 : 2]);
        return;
      }
      case 'side': { const q = mine?.sides.find(([i]) => i === p.id); if (q && !mine!.on && m.side !== undefined) q[1] = clamp(m.side, 0, 3); return; }
      case 'opt': if (mine && mine.host === p.id && !mine.on) { if (m.mode) mine.mode = m.mode === 'ffa' ? 'ffa' : 'team'; if (m.army !== undefined) mine.army = m.army; } return;
      case 'quit': this.quitDuel(p.id); return;
      case 'watch': { const l = this.lobbies.get(m.id ?? 0), z = l?.on ? this.zones.get(l.z) : null; if (z && p.zone === this.hub) this.move(p, z); return; }
      case 'start': {
        if (!mine || mine.host !== p.id || mine.on) return;
        const ok = mine.sides.filter(([i]) => { const q = this.players.get(i); return q?.conn && q.zone === this.hub; });
        const sides = new Set(ok.filter(([, s]) => s > 0).map(([i, s]) => (mine.mode === 'ffa' ? i : s)));
        if (sides.size < 2) { p.say('ต้องมีผู้เล่นในเมืองอย่างน้อย 2 ฝ่าย', 'bad'); return; }
        mine.sides = ok; mine.on = true;
        const z = new DuelZone(this, `d${this.zoneN++}`, { ...mine, sides: ok.map(([a, b]) => [a, b] as [number, number]) });
        mine.z = z.id; this.zones.set(z.id, z);
        for (const [i] of ok) this.move(this.players.get(i)!, z);
      }
    }
  }

  // ---------------------------------------------------------------- รางวัลและความคืบหน้า
  give(p: Player, o: { gold: number; it: Item[]; gd: Partial<Goods>; exp: number }, x: number, z: number, why?: string) {
    const h = p.hero;
    let gold = o.gold, over = 0;
    for (const i of o.it) { if (h.bag.length < BAG_SIZE) h.bag.push(i); else { gold += sellPrice(i); over++; } }
    if (over) p.say(`กระเป๋าเต็ม ขายให้อัตโนมัติ ${over} ชิ้น`, 'bad');
    if (gold) { h.gold += gold; p.late('gold'); }
    if (o.it.length > over) p.late('bag');
    const gd: Partial<Goods> = {};
    for (const k in o.gd) { const g = k as Good, n = Math.min(o.gd[g] ?? 0, GOODS[g].max - h.goods[g]); if (n > 0) { h.goods[g] += n; gd[g] = n; } }
    const some = Object.keys(gd).length > 0;
    if (some) p.late('goods');
    if (o.exp > 0) this.exp(p, o.exp);
    p.push({ t: 'loot', x: Math.round(x * 10) / 10, z: Math.round(z * 10) / 10, gold: gold || undefined, it: o.it.length ? o.it : undefined, gd: some ? gd : undefined, exp: o.exp || undefined, why });
  }
  private exp(p: Player, n: number) {
    const h = p.hero, was = h.level;
    if (h.level < LEVEL_CAP) {
      h.exp += n;
      while (h.level < LEVEL_CAP && h.exp >= expNext(h.level)) { h.exp -= expNext(h.level); h.level++; h.points += POINTS_PER_LEVEL; h.sp++; }
      if (h.level >= LEVEL_CAP) h.exp = 0;
      p.late('exp');
    }
    let a = false;
    for (const u of h.team) { const s = h.army.find((q) => q.u === u); if (s && this.shadowExp(h.level, s, n * 0.7)) a = true; }
    if (a) p.late('army');
    if (h.level === was) return;
    const down = p.down;
    p.refresh(true); if (down) p.hp = 0;
    p.sync('level', 'points', 'sp', 'exp');
    p.zone?.bcast({ t: 'level', id: p.id, lv: h.level });
    for (const k in UNLOCK) if (UNLOCK[k]! > was && UNLOCK[k]! <= h.level) p.say(k === 'domain' ? `ปลดล็อกท่านายเงา “${DOMAIN.name}”` : `ปลดล็อกสกิล “${CLASSES[h.cls].skills[k as SkillSlot].name}”`, 'good');
    if (was < PATH_LEVEL && h.level >= PATH_LEVEL) p.say('เลือกสายอาชีพขั้นสูงได้แล้วที่ครูหนัง', 'good');
    if (h.level % 10 === 0) this.say(`${h.name} ถึงเลเวล ${h.level}!`, 'good');
    this.peersChanged(); this.check(p);
  }
  /** เพิ่มประสบการณ์ให้เงา  คืน true ถ้าเลเวลขึ้น */
  shadowExp(lord: number, s: Shadow, n: number): boolean {
    const cap = Math.min(LEVEL_CAP, lord + 3), was = s.l;
    if (s.l >= cap) return false;
    s.x += n;
    while (s.l < cap && s.x >= shadowExpNext(s.l)) { s.x -= shadowExpNext(s.l); s.l++; }
    if (s.l >= cap) s.x = 0;
    s.x = Math.round(s.x);
    return s.l !== was;
  }
  kill(p: Player, g: GateId, boss: boolean) {
    const t = p.hero.tally;
    t.kills[g] = (t.kills[g] ?? 0) + 1;
    if (boss) t.boss++;
    p.late('tally'); this.check(p);
  }
  daily(p: Player, id: DailyId, n: number) {
    const d = p.hero.daily, need = DAILY.find((q) => q.id === id)!.need;
    if (d.done || d.n[id] >= need) return;
    d.n[id] = Math.min(need, d.n[id] + n);
    p.late('daily');
    if (dailyDone(p.hero)) p.say('วินัยนายเงาครบทุกข้อแล้ว รับรางวัลในหน้าต่างภารกิจ', 'good');
  }
  progress(p: Player, _k?: string, _v?: string, _n?: number) { p.late('tally'); this.check(p); }
  /** ตรวจฉายาใหม่ */
  check(p: Player) {
    const h = p.hero;
    for (const t of TITLES) if (!h.titles.includes(t.id) && titleHave(h, t) >= t.need.n) { h.titles.push(t.id); p.sync('titles'); p.push({ t: 'title', id: t.id }); }
  }
  save(p: Player) {
    if (!p.acc.hero || !this.accs.has(p.id)) return;
    p.dirty = false; p.saveAt = this.now + 10000;
    void this.store.put(`acc:${p.id}`, p.acc).catch(this.onError);
  }
  async saveAll() { for (const p of this.players.values()) if (p.acc.hero) await this.store.put(`acc:${p.id}`, p.acc); }
}
