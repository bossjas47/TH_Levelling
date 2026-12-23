/** หน้าจอระหว่างเล่น: เลือด สกิล ทีม แผนที่ย่อ บอส ป้ายชื่อ และแผงบอกสถานการณ์ */
import * as THREE from 'three';
import { CLASSES, type SkillSlot, SKILL_SLOTS } from '../../shared/data/classes.ts';
import { SPOTS } from '../../shared/city.ts';
import { AFFIXES, GATES } from '../../shared/data/gates.ts';
import { GOODS } from '../../shared/data/items.ts';
import { AURAS } from '../../shared/data/look.ts';
import type { GateId } from '../../shared/data/mobs.ts';
import { QUESTS, TITLES } from '../../shared/data/quests.ts';
import { fieldCap, ORDERS } from '../../shared/data/shadows.ts';
import { expNext } from '../../shared/data/stats.ts';
import { dailyDone, questHave } from '../../shared/hero.ts';
import { angDiff } from '../../shared/rng.ts';
import type { Game, Msg } from '../game/game.ts';
import { foeH } from '../game/me.ts';
import { GateStage, HubStage } from '../game/stage.ts';
import type { Cmd } from '../game/input.ts';
import { cls, css, fill, h, mmss, num, pct, text } from './dom.ts';
import { icon } from './icons.ts';
import { drawMap, Fog } from './map.ts';

const BUFF: Record<string, [string, string, string?]> = {
  veil: ['กลืนเงา', 'veil'], stance: ['ตั้งท่า', 'stance'], guard: ['ตั้งการ์ด', 'shield'], fort: ['ป้อม', 'wall'], rage: ['เดือด', 'rage'], shield: ['เกราะเงา', 'shield'], regen: ['ฟื้นตัว', 'heart'], haste: ['เร่ง', 'breath'], domain: ['ม่านหนังใหญ่', 'domain'], edge: ['สวนคม', 'blade'], focus: ['จดจ่อ', 'eye'], barrier: ['ม่านกัน', 'shield'],
  bleed: ['เลือดไหล', 'blade', 'b'], burn: ['ไหม้', 'fire', 'b'], slow: ['ช้า', 'chain', 'b'], root: ['ตรึง', 'chain', 'b'], stun: ['มึน', 'star', 'b'], mark: ['ถูกหมาย', 'target', 'b'],
};
const SIDES: Record<number, string> = { 1: 'ฝั่งตะวันออก', 2: 'ฝั่งตะวันตก', 3: 'ฝั่งเหนือ' }, SIDEC: Record<number, string> = { 1: '#ffc46b', 2: '#8fcbff', 3: '#d3a8ff' };
/** ปุ่มสกิลหนึ่งปุ่ม */
export class Key {
  readonly el: HTMLElement; private b = h('b'); private em = h('em'); private pic = ''; private noT = 0;
  constructor(readonly cmd: Cmd, k: string, extra = '', ic = 'fist') { this.el = h('div.sk', { class: extra }, icon(ic), this.b, k && h('kbd', k), this.em); this.pic = ic; this.em.style.display = 'none'; }
  icon(n: string) { if (n === this.pic) return; this.pic = n; this.el.querySelector('.ic')?.replaceWith(icon(n)); }
  cd(left: number, frac: number) { css(this.el, '--cd', left > 0 ? frac.toFixed(2) : '0'); text(this.b, left > 0 ? (left > 9500 ? Math.ceil(left / 1000) : (left / 1000).toFixed(1)) : ''); }
  badge(s: string) { text(this.em, s); css(this.em, 'display', s ? '' : 'none'); }
  no() { this.el.classList.remove('no'); clearTimeout(this.noT); void this.el.offsetWidth; this.el.classList.add('no'); this.noT = window.setTimeout(() => this.el.classList.remove('no'), 260); }
  hit() { this.el.classList.add('hit'); setTimeout(() => this.el.classList.remove('hit'), 90); }
}
const SK: [SkillSlot, string][] = [['s1', '1'], ['s2', '2'], ['ult', 'Q'], ['s3', '3'], ['s4', '4']];

interface Tag { el: HTMLElement; nm: HTMLElement; sm: HTMLElement; bub: HTMLElement; t: number; on: boolean }
const V = new THREE.Vector3();

export class Hud {
  readonly root = h('div'); readonly keys = new Map<string, Key>(); readonly fog = new Fog();
  private lag = 1; private lagB = 1; private slow = 0; private mapT = 0;
  private lv = h('span.lv'); private nm = h('span'); private cn = h('small.mut'); private pt = h('small.amb.end');
  private hp = h('i.hp'); private lg = h('i.lag'); private sd = h('i.shd'); private hpT = h('b'); private mp = h('i'); private xp = h('i'); private buffs = h('div.buffs'); private bufEl = new Map<string, HTMLElement>();
  private pips = h('div.pips'); private party = h('div.party'); private mates = new Map<number, { el: HTMLElement; bar: HTMLElement; sub: HTMLElement; key: string }>();
  private canvas = h('canvas', { width: 340, height: 340 }); private mapN = h('div.nm'); private ping = h('div.net'); private track = h('div.track.sh');
  private bossEl = h('div.boss.sh'); private bossN = h('span'); private bossS = h('small'); private bossH = h('i.hp'); private bossL = h('i.lag'); private sealEl = h('div.seal'); private sealT = h('span'); private sealI = h('span.row');
  private useK = h('kbd', 'F'); private useI = ''; private useT = h('span'); private useS = h('small'); private useEl = h('div.use', { onclick: () => this.tapUse() }, this.useK, h('span', this.useT, this.useS));
  private tags = h('div.tags'); private tagM = new Map<string, Tag>(); private ret = h('div.ret'); private guide = h('div.guide.sh', icon('back')); private guideT = h('span');
  private menuB = new Map<string, HTMLElement>(); private trackKey = ''; private bufKey = ''; private bubs = new Map<number, { m: string; t: number }>();
  private seatT = h('small.amb'); private seatN = h('b'); private seatC = h('small.mut'); private seatEl = h('div.seatbar.sh', h('button', { onclick: () => this.g.seatGo(-1) }, icon('back')), h('div', this.seatT, this.seatN, this.seatC), h('button.fw', { onclick: () => this.g.seatGo(1) }, icon('back')), h('p.pc.mut', 'คลิกซ้ายหรือขวาเพื่อเปลี่ยนคน'));
  readonly fallEl = h('div.fall.sh'); readonly cntEl = h('div.cnt'); readonly sideEl = h('div.result'); private fallT = h('p.mut'); private fallOn = false; private fallW = 0; private cntT = 0;

  constructor(private g: Game, private act: { open(w: string): void; say(): void }) {
    this.root.id = 'hud'; const K = (c: Cmd, k: string, x: string, ic: string) => { const q = new Key(c, k, x, ic); this.keys.set(c, q); return q.el; };
    const bar = h('div.skills', K('hp', 'Z', 's', 'potion'), K('mp', 'X', 's', 'potion'), SK.map(([s, k]) => K(s, k, s === 'ult' ? 'ult' : '', 'fist')), K('swap', 'V', 's', 'swap'), K('domain', 'G', 's', 'domain'), K('order', 'R', 's', 'follow'));
    this.keys.get('hp')!.el.style.setProperty('--c', GOODS.hp.color); this.keys.get('mp')!.el.style.setProperty('--c', GOODS.mp.color);
    for (const [c, q] of this.keys) q.el.addEventListener('pointerdown', (e) => { e.preventDefault(); q.hit(); g.input.tap(c as Cmd, false); });
    const mini = h('div.mini', { onclick: () => act.open('map') }, this.canvas, this.mapN, this.ping), menu = h('div.menu', ([['status', 'C', 'สถานะ'], ['skill', 'K', 'สกิล'], ['bag', 'B', 'ของ'], ['army', 'N', 'คณะเงา'], ['quest', 'J', 'ภารกิจ'], ['friends', 'O', 'เพื่อน'], ['gear', 'Esc', 'ตั้งค่า']] as const).map(([w, k, t]) => { const b = h('button', { title: `${t} (${k})`, onclick: () => act.open(w) }, icon(w), h('kbd', k)); this.menuB.set(w, b); return b; }));
    const bar2 = h('div.bbar', this.bossL, this.bossH, h('u', { style: { left: '70%' } }), h('u', { style: { left: '35%' } }));
    this.bossEl.append(h('h3', this.bossN, this.bossS), bar2, this.sealEl); this.sealEl.append(icon('seal'), this.sealT, this.sealI); this.guide.append(this.guideT);
    this.root.append(this.tags, this.ret, this.guide, h('div.vit', this.buffs, h('div.nm.sh', this.lv, this.nm, this.cn, this.pt), h('div.hpb', this.lg, this.hp, this.sd, this.hpT), h('div.mpb', this.mp)), this.pips, bar, this.seatEl, this.party, mini, menu, this.track, this.bossEl, this.useEl, this.fallEl, this.sideEl, this.cntEl, h('div.xpb', this.xp));
    for (const e of [this.useEl, this.ret, this.guide, this.bossEl, this.fallEl, this.cntEl, this.sideEl]) e.style.display = 'none';
  }
  tapUse() { const A = this.g.act; if (!A) return; if (A.hold) { this.g.input.tap('use', true); setTimeout(() => this.g.input.lift('use'), A.hold * 1000 + 150); } else this.g.input.tap('use', false); }
  deny(s: string) { this.keys.get(s)?.no(); }
  bubble(id: number, m: string) { this.bubs.set(id, { m, t: performance.now() + 5200 + m.length * 45 }); }
  /** จุดในโลก → จุดบนจอ */
  proj(x: number, y: number, z: number): [number, number, number] | null { const v = this.g.view; V.set(x, y, z).project(v.cam); if (V.z > 1) return null; return [(V.x * 0.5 + 0.5) * v.w, (-V.y * 0.5 + 0.5) * v.h, V.z]; }

  /** ข้อมูลที่ไม่เปลี่ยนบ่อย เรียกเมื่อฮีโร่เปลี่ยน */
  hero() {
    const g = this.g, H = g.hero; if (!H) return; const C = CLASSES[H.cls]; text(this.lv, `เลเวล ${H.level}`); text(this.nm, H.name); text(this.cn, H.path ? C.paths.find((p) => p.id === H.path)?.name ?? C.name : C.name);
    text(this.pt, H.points ? `${H.points} แต้มรออัป${g.input.touch ? '' : ' (C)'}` : H.sp ? `${H.sp} แต้มสกิล${g.input.touch ? '' : ' (K)'}` : ''); css(this.xp, 'transform', `scaleX(${Math.min(1, H.exp / expNext(H.level)).toFixed(3)})`);
    for (const s of SKILL_SLOTS) { const q = C.skills[s], k = this.keys.get(s)!; k.icon(q.icon); k.el.title = q.name; }
    this.keys.get('hp')!.badge(String(H.goods.hp)); this.keys.get('mp')!.badge(String(H.goods.mp)); css(this.keys.get('domain')!.el, 'display', H.level >= 50 ? '' : 'none');
    const q = QUESTS[H.quest], qd = !!q && questHave(H, q) >= q.goal.n, dd = !H.daily.done && dailyDone(H); for (const [w, on] of [['status', H.points > 0], ['skill', H.sp > 0 && H.level > 1], ['quest', qd || dd], ['army', false], ['bag', H.goods.box > 0]] as const) cls(this.menuB.get(w)!, 'dot', on); this.trackKey = '';
  }

  frame(real: number) {
    const g = this.g, me = g.me, H = g.hero; if (!me || !H) return; const T = performance.now(), hub = g.hub;
    // ที่นั่งคนดู
    cls(this.root, 'seat', g.seated); if (g.seated) { const p = g.eye ? g.peer(g.eye) : null; text(this.seatT, g.watching ? 'กำลังดู' : 'ล้มแล้ว กำลังดู'); text(this.seatN, p ? p.name : 'ทั้งลาน'); text(this.seatC, p ? CLASSES[p.cls].name : ''); css(this.seatN, 'color', p ? AURAS[p.look.aura]!.soft : ''); }
    // เลือดและมานา
    const f = me.hp / me.mx; this.lag = f > this.lag ? f : Math.max(f, this.lag - real * (0.12 + (this.lag - f) * 1.4)); css(this.hp, 'transform', `scaleX(${f.toFixed(3)})`); css(this.lg, 'transform', `scaleX(${this.lag.toFixed(3)})`); css(this.sd, 'transform', `scaleX(${Math.min(1, me.sh / me.mx).toFixed(3)})`);
    css(this.mp, 'transform', `scaleX(${(me.mp / me.mm).toFixed(3)})`); text(this.hpT, `${num(me.hp)} / ${num(me.mx)}${me.sh > 0 ? `  +${num(me.sh)}` : ''}`);
    // ปุ่มสกิล
    for (const s of SKILL_SLOTS) { const i = me.skillInfo(s), k = this.keys.get(s)!; k.cd(i.left, i.frac); cls(k.el, 'off', !i.open); cls(k.el, 'low', i.low); if (s === 'ult') { css(k.el, '--g', (me.ult / 100).toFixed(2)); cls(k.el, 'full', me.ult >= 99.5 && i.open); } }
    for (const c of ['swap', 'domain'] as const) { const q = me.cds.get(c), l = me.cd(c), k = this.keys.get(c)!; k.cd(l, q ? l / q.len : 0); } const pc = me.cds.get('pot'), pl = me.cd('pot'); for (const c of ['hp', 'mp'] as const) { const k = this.keys.get(c)!; k.cd(pl, pc ? pl / pc.len : 0); cls(k.el, 'off', hub || !H.goods[c]); }
    cls(this.keys.get('swap')!.el, 'off', hub); cls(this.keys.get('order')!.el, 'off', hub);
    // แรงม้วน
    const n = me.d.dodges; if (this.pips.childElementCount !== n) fill(this.pips, Array.from({ length: n }, () => h('i'))); for (let i = 0; i < n; i++) css(this.pips.children[i] as HTMLElement, '--f', String(i < me.rolls ? 1 : i === me.rolls ? me.rollFill().toFixed(2) : 0)); css(this.pips, 'opacity', me.rolls >= n && (hub || !me.combat) ? '0' : '1');
    // บัฟ
    let bk = ''; for (const b in BUFF) if (me.av.has(b)) bk += `${b},`; if (bk !== this.bufKey) { this.bufKey = bk; this.bufEl.clear(); fill(this.buffs, bk.split(',').filter(Boolean).map((b) => { const [t, ic, bad] = BUFF[b]!, e = h('span', { title: t, style: bad ? { color: 'var(--bad)', 'border-color': 'var(--bad)' } : {} }, icon(ic)); this.bufEl.set(b, e); return e; })); }
    for (const [b, e] of this.bufEl) { const l = me.av.left(b); css(e, 'opacity', l < 1.2 ? String(0.45 + 0.55 * Math.abs(Math.sin(T / 110))) : '1'); }
    // ปุ่มใช้
    const A = g.act, vis = !!A && !g.ui.modal && !g.busyLoad; css(this.useEl, 'display', vis ? '' : 'none'); if (A && vis) { text(this.useT, A.text); text(this.useS, A.sub ?? ''); const ic = A.icon ?? 'door'; if (g.input.touch && this.useI !== ic) { this.useI = ic; fill(this.useK, icon(ic)); } css(this.useK, '--h', A.hold ? (g.hold / A.hold).toFixed(2) : '0'); }
    this.boss(real); this.marks(T); if (this.fallOn) this.fallTick(T); if (this.wiped && T - this.wipeAt > 900 && g.input.take('use', 400)) g.net.send({ t: 'retry' }); if (this.cntT && T > this.cntT) { this.cntT = 0; this.cntEl.style.display = 'none'; }
    if ((this.slow -= real) <= 0) { this.slow = 0.2; this.often(H); }
    if ((this.mapT -= real) <= 0) { this.mapT = 0.09; this.fog.update(g); const c = this.canvas.getContext('2d')!; const o = g.seated ? g.seat : me; drawMap(c, 340, 340, g, this.fog, { x: o.x, z: o.z, k: hub ? 2.1 : 2.7, rot: Math.PI + g.cam.yaw }); text(this.mapN, hub ? this.area(me.x, me.z) : g.zone?.g ? `เกต ${g.zone.g} · ${GATES[g.zone.g].name}` : 'ลานประลอง'); text(this.ping, `${Math.round(g.view.pace.fps)} fps · ${Math.round(g.net.rtt)} ms`); }
  }
  /** ชื่อย่านตามตำแหน่ง */
  private area(x: number, z: number) { let b = '', d = 60; for (const s of SPOTS) if (s.act !== 'dummy') { const q = Math.hypot(s.x - x, s.z - z); if (q < d) { d = q; b = s.gate ? GATES[s.gate as GateId].place : s.name; } } return b || 'พระนคร'; }

  private often(H: NonNullable<Game['hero']>) {
    const g = this.g, z = g.zone;
    // เพื่อนในฉากเดียวกัน
    const l = g.peers.filter((p) => p.online && p.id !== g.id && (p.zone === z?.id)), ids = new Set(l.map((p) => p.id)); for (const [id, m] of this.mates) if (!ids.has(id)) { m.el.remove(); this.mates.delete(id); }
    for (const p of l) { let m = this.mates.get(p.id); const duel = z?.k === 'duel', key = `${p.cls}${p.look.aura}${p.level}${p.name}${duel}`; if (!m || m.key !== key) { m?.el.remove(); const bar = h('i'), sub = h('small.mut'); m = { key, bar, sub, el: h('div.mate.sh', { style: { '--a': AURAS[p.look.aura]!.hex }, onclick: () => { if (g.seated) g.seatTo(g.eye === p.id ? 0 : p.id); } }, h('div.em', icon(CLASSES[p.cls].skills.ult.icon)), h('div', h('div.row.sm', h('b.cut', { style: { 'font-weight': '500' } }, p.name), h('small.gold', duel ? CLASSES[p.cls].name : `Lv ${p.level}`)), h('div.bar', bar), sub)) }; this.mates.set(p.id, m); this.party.append(m.el); }
      const q = g.mates.get(p.id); css(m.bar, 'transform', `scaleX(${(q?.down ? 0 : q?.hp ?? 1).toFixed(2)})`); cls(m.el, 'dn', !!q?.down); cls(m.el, 'eye', g.seated && g.eye === p.id); const tm = duel ? z.duel!.sides.find(([i]) => i === p.id)?.[1] ?? 0 : 0, team = z?.duel?.mode === 'team'; css(m.sub, 'color', team && tm ? SIDEC[tm]! : ''); text(m.sub, duel ? (!tm ? 'นั่งดู' : q?.down ? 'ล้มแล้ว' : team ? SIDES[tm] ?? '' : g.watching ? '' : 'คู่แข่ง') : q?.down ? 'ล้มอยู่ เข้าไปดึงขวัญ' : q && g.me && !g.hub ? `${Math.round(Math.hypot(q.x - g.me.x, q.z - g.me.z))} ม.` : ''); }
    // เงาในสนาม
    const n = g.ghosts().length; this.keys.get('swap')!.badge(n ? String(n) : ''); const o = ORDERS.find((q) => q.id === g.order); this.keys.get('order')!.icon(o?.icon ?? 'seal');
    // ภารกิจ
    let k = '', kids: Parameters<typeof fill>[1] = ''; const S = g.stage;
    if (S instanceof GateStage && z) { const R = S.dun.rooms.filter((r) => r.kind !== 'start' && r.kind !== 'rest'), done = R.filter((r) => S.state[r.id] === 2).length, sec = (g.net.now() - g.startAt) / 1000, txt = S.exitOn || g.cleared ? 'เกตปิดแล้ว ฉลุเจ้าเกตแล้วเดินเข้าประตูกลับ' : S.state.includes(1) ? (g.boss ? 'ล้มเจ้าเกต' : 'กวาดห้องนี้ให้หมด') : 'หาทางไปห้องเจ้าเกต'; k = `g${done}${txt}`; if (k !== this.trackKey) kids = [h('h4', `เกต ${z.g} เลเวล ${z.lv}${z.frenzy ? ' · คลั่ง' : ''}`), h('p', txt), h('p.mut.sm', `ห้อง ${done}/${R.length}  ·  เงาออกรบได้ ${fieldCap(g.mates.size + 1, H.level, g.me!.d.slots)} ตน`), h('p.mut.sm.num.tm')]; const tm = this.track.querySelector('.tm'); if (tm) text(tm, g.cleared ? mmss(g.cleared.sec) : mmss(Math.max(0, sec))); }
    else if (z?.k === 'duel') { const W = [...new Set((z.duel?.sides ?? []).map(([, s]) => s).filter((s) => s > 0))].sort(), sc = z.duel?.mode === 'team' ? W.map((s) => g.score.get(s) ?? 0) : []; k = `duel${sc}`; if (k !== this.trackKey) kids = [h('h4', 'ลานประลอง'), sc.length > 1 && h('p.scr', W.map((s, i) => h('span', { class: g.me?.team === s ? 'gold' : '' }, h('small', { style: { color: SIDEC[s]! } }, SIDES[s]!), h('b', String(sc[i]))))), h('p', z.duel?.mode === 'ffa' ? 'ตัวใครตัวมัน' : 'แบ่งทีม ชนะ 2 ใน 3 ยก'), h('p.mut.sm', z.duel?.army ? 'พาคณะเงาลงสนาม' : 'ไม่ใช้เงา')]; }
    else { const q = QUESTS[H.quest]; if (q) { const v = Math.min(q.goal.n, questHave(H, q)); k = `q${q.id}${v}`; if (k !== this.trackKey) kids = [h('small.mut', q.ch), h('h4', q.name), h('p', v >= q.goal.n ? (g.input.touch ? 'สำเร็จแล้ว แตะปุ่มม้วนกระดาษเพื่อรับรางวัล' : 'สำเร็จแล้ว กด J รับรางวัล') : q.text), h('div.meter', h('i', { style: { transform: `scaleX(${v / q.goal.n})` } }))]; } else { k = 'end'; if (k !== this.trackKey) kids = [h('h4', 'จบเรื่องหลักแล้ว'), h('p', 'ลงเกต S แบบคลั่งต่อได้เลย')]; } }
    if (k !== this.trackKey) { this.trackKey = k; fill(this.track, kids); }
  }

  private boss(real: number) {
    const g = this.g, B = g.boss, on = !!B && !B.dead && !!g.me; css(this.bossEl, 'display', on ? '' : 'none'); cls(this.root, 'bossy', on); if (!on || !B) { this.lagB = 1; return; }
    this.lagB = Math.max(B.hp, this.lagB - real * (0.05 + (this.lagB - B.hp) * 1.2)); css(this.bossH, 'transform', `scaleX(${B.hp.toFixed(3)})`); css(this.bossL, 'transform', `scaleX(${this.lagB.toFixed(3)})`); text(this.bossN, B.name); text(this.bossS, `เลเวล ${B.lv}   ${B.af.map((a) => AFFIXES[a].name).join(' · ')}   ${pct(B.hp)}`);
    const s = g.seal; cls(this.bossEl, 'shut', !!s); css(this.sealEl, 'display', s ? '' : 'none'); if (s) { text(this.sealT, `${GATES[g.zone!.g!].seal.hint}${g.ghosts().length < s.got.length ? ' วงที่ว่างเข้าไปยืนเองได้' : ''}`); if (this.sealI.childElementCount !== s.got.length) fill(this.sealI, s.got.map(() => h('i'))); s.got.forEach((q, i) => cls(this.sealI.children[i]!, 'on', q)); }
  }

  /** ป้ายที่ตามตำแหน่งในโลก */
  private em = 16; private emAt = 0;
  private marks(T: number) {
    const g = this.g, me = g.me!, U = this.tagM; for (const t of U.values()) t.on = false; let n = 0; if (T > this.emAt) { this.emAt = T + 1500; this.em = parseFloat(getComputedStyle(document.documentElement).fontSize) || 16; }
    const put = (k: string, x: number, y: number, z: number, name: string, sub: string, col: string, c: string, far: number, id = 0) => {
      const d = Math.hypot(x - me.x, z - me.z); if (d > far || n >= 14) return; const q = this.proj(x, y, z); if (!q || q[0] < -60 || q[0] > g.view.w + 60 || q[1] < -20 || q[1] > g.view.h || (q[0] > g.view.w - this.em * 17 && q[1] < this.em * 19)) return; n++;
      let t = U.get(k); if (!t) { const nm = h('span'), sm = h('small'), bub = h('div.bub'); t = { el: h('div.tag.sh', { class: c }, bub, nm, sm), nm, sm, bub, t: 0, on: true }; U.set(k, t); this.tags.append(t.el); } t.on = true;
      text(t.nm, name); text(t.sm, sub); css(t.nm, 'color', col); css(t.el, 'transform', `translate(${q[0].toFixed(1)}px,${q[1].toFixed(1)}px) translate(-50%,-100%)`); css(t.el, 'opacity', Math.min(1, (far - d) / 4 + 0.15).toFixed(2)); const b = this.bubs.get(id); if (b && T > b.t) this.bubs.delete(id); const s = b && T < b.t ? b.m : ''; text(t.bub, s); css(t.bub, 'display', s ? '' : 'none');
    };
    for (const m of g.mates.values()) { const p = g.peer(m.id); if (p) put(`p${m.id}`, m.x, (m.a?.y ?? 0) + (m.down ? 0.9 : 2.05), m.z, p.name, g.hub ? TITLES.find((t) => t.id === p.title)?.name ?? '' : '', g.foeOf(m.id) ? '#ff86b6' : g.watching && g.zone!.duel?.mode === 'team' ? SIDEC[m.tm] ?? '#fff' : AURAS[p.look.aura]!.soft, '', 60, m.id); }
    const mine = this.bubs.get(g.id); if (mine) put('me', me.x, me.y + 2.05, me.z, '', '', '#fff', '', 99, g.id);
    if (g.stage instanceof HubStage) for (const q of g.stage.npcs) put(`n${q.spot.id}`, q.spot.x, g.stage.yAt(q.spot.x, q.spot.z) + 2.1, q.spot.z, q.spot.who ?? q.spot.name, q.spot.who ? q.spot.name : '', '#ffcf7a', '', 26);
    if (g.hub) { for (const s of SPOTS) if (s.act === 'gate' && Math.hypot(s.x - me.x, s.z - me.z) < 70) { const G = GATES[s.gate as GateId]; put(`g${s.id}`, s.x, g.stage.yAt(s.x, s.z) + 6.6, s.z, `เกต ${G.id} · ${G.name}`, `เลเวล ${G.lv[0]}–${G.lv[1]}`, G.color, '', 70); } }
    else for (const u of g.units.map.values()) if (u.alive && u.def.tier === 1 && u.tm !== me.team) put(`u${u.id}`, u.x, u.y + u.h + 0.75, u.z, u.name, `เลเวล ${u.lv}${u.af.length ? ` · ${u.af.map((a) => AFFIXES[a].name).join(' · ')}` : ''}`, '#ffd9a0', '', 24);
    for (const [k, t] of U) if (!t.on) { t.el.remove(); U.delete(k); }
    // เป้าที่เล็ง
    const L = g.seated || (g.hub && !me.combat) ? null : me.target, q = L && this.proj(L.x, L.y + foeH(L) * 0.55, L.z); css(this.ret, 'display', q ? '' : 'none'); if (q) { css(this.ret, 'transform', `translate(${q[0].toFixed(1)}px,${q[1].toFixed(1)}px)`); cls(this.ret, 'lk', !!me.lock); }
    this.way();
  }
  /** ลูกศรนำทางไปจุดหมายของภารกิจ */
  private way() {
    const g = this.g, me = g.me!, w = this.goal(); css(this.guide, 'display', w ? '' : 'none'); if (!w) { this.turn = null; return; }
    // มองไม่เห็นจุดหมายตรง ๆ ให้ชี้ไปหัวเลี้ยวถัดไปแทน
    const now = performance.now(); if (!g.hub && now > this.turnAt) { this.turnAt = now + 280; const c = g.stage.col; this.turn = c.sight(me.x, me.z, w.x, w.z, 0.5) ? null : c.route(me.x, me.z, w.x, w.z); } const q = this.turn ?? w; const d = Math.hypot(w.x - me.x, w.z - me.z); if (d < (g.hub ? 6 : 3)) { css(this.guide, 'display', 'none'); return; }
    const y = g.stage.yAt(q.x, q.z) + 2.6, p = this.proj(q.x, y, q.z), W = g.view.w, H = g.view.h; let x = 0, Y = 0, a = Math.PI * 1.5; if (p && p[0] > 60 && p[0] < W - 60 && p[1] > 60 && p[1] < H - 160) { x = p[0]; Y = p[1] - 20; }
    else { const t = angDiff(Math.atan2(q.x - me.x, q.z - me.z), g.cam.yaw), rx = Math.min(W * 0.36, 460), ry = Math.min(H * 0.3, 260); x = W / 2 - Math.sin(t) * rx; Y = H * 0.44 - Math.cos(t) * ry; a = Math.atan2(-Math.cos(t), -Math.sin(t)) + Math.PI; }
    css(this.guide, 'transform', `translate(${x.toFixed(1)}px,${Y.toFixed(1)}px) translate(-50%,-50%)`); css(this.guide.firstElementChild as HTMLElement, 'rotate', `${a.toFixed(2)}rad`); text(this.guideT, `${w.t} ${Math.round(d)} ม.`);
  }
  turn: { x: number; z: number } | null = null; private turnAt = 0;
  private goal(): { x: number; z: number; t: string } | null {
    const g = this.g, H = g.hero!, S = g.stage, me = g.me!;
    if (S instanceof GateStage) {
      if (S.exitOn) return { x: S.exit.position.x, z: S.exit.position.z, t: 'กลับ' }; if (S.state.includes(1) || g.cleared) return null; const D = S.dun, here = D.roomAt(me.x, me.z), from = here >= 0 ? here : D.rooms.reduce((b, r) => (Math.hypot(r.x - me.x, r.z - me.z) < Math.hypot(b.x - me.x, b.z - me.z) && S.state[r.id] === 2 ? r : b), D.rooms[0]!).id;
      if (here >= 0 && S.state[here] !== 2 && !['rest', 'start'].includes(D.rooms[here]!.kind)) { const r = D.rooms[here]!; return { x: r.x, z: r.z, t: r.kind === 'boss' ? 'เจ้าเกต' : 'ไปต่อ' }; }
      // เดินตามประตูไปห้องที่ยังไม่เคลียร์ใกล้ที่สุด
      const prev = new Map<number, [number, number]>([[from, [-1, -1]]]), q = [from]; let end = -1; while (q.length) { const r = q.shift()!; if (r !== from && S.state[r] !== 2 && !['rest', 'start'].includes(D.rooms[r]!.kind)) { end = r; break; } for (const d of D.doors) if (d.rooms.includes(r)) { const o = d.rooms[0] === r ? d.rooms[1] : d.rooms[0]; if (!prev.has(o)) { prev.set(o, [r, d.id]); q.push(o); } } }
      if (end < 0) return null; let nx = end; for (let r = end; r !== from; r = prev.get(r)![0]) nx = r;
      const R = D.rooms[nx]!, far = (o: { x: number; z: number }) => Math.hypot(o.x - R.x, o.z - R.z), ds = D.doors.filter((d) => d.rooms.includes(from) && d.rooms.includes(nx)).sort((p, q) => far(q) - far(p)), a = ds[0]!, b = ds[ds.length - 1]!, my = (o: { x: number; z: number }) => Math.hypot(o.x - me.x, o.z - me.z);
      const w = here === from && my(a) > 4 ? a : my(b) > 3.4 ? b : R; return { x: w.x, z: w.z, t: nx === end && R.kind === 'boss' ? 'เจ้าเกต' : 'ไปต่อ' };
    }
    if (!g.hub) return null; const Q = QUESTS[H.quest]; if (!Q || questHave(H, Q) >= Q.goal.n) return null; const G = Q.goal, id = G.k === 'clear' || G.k === 'kill' || G.k === 'carve' ? `gate${G.v ?? 'E'}` : G.k === 'enh' ? 'chang' : G.k === 'duel' ? 'yak' : G.k === 'team' ? 'khru' : ''; const s = SPOTS.find((q) => q.id === id); return s ? { x: s.x, z: s.z, t: s.gate ? `เกต ${s.gate}` : s.name } : null;
  }

  // ---------------------------------------------------------------- แผงสถานการณ์
  fall(on: boolean, free = false) {
    this.fallOn = on; this.fallEl.style.display = on ? '' : 'none'; if (!on) return; const g = this.g, w = this.fallW = g.hero!.goods.wake, rise = (wake: boolean) => () => g.net.send({ t: 'rise', wake });
    fill(this.fallEl, h('h2', 'ล้มแล้ว'), this.fallT, g.zone?.k !== 'duel' && h('div.row', free && h('button.btn.hot', { onclick: rise(false) }, icon('sun'), 'ลุกขึ้นเอง', h('span.pc', ' (F)')), w > 0 && h('button.btn', { onclick: rise(true) }, icon('thread'), `ใช้${GOODS.wake.name} ×${w}`, h('span.pc', ` (${free ? 'G' : 'F'})`))));
  }
  private fallTick(T: number) {
    const g = this.g, i = g.input; if (g.hero!.goods.wake !== this.fallW) this.fall(true, g.free); const w = this.fallW > 0, ok = T - g.fell > 950, duel = g.zone?.duel; css(this.fallEl, 'display', g.seated ? 'none' : ''); if (duel) { text(this.fallT, duel.mode === 'team' && g.free ? 'เพื่อนร่วมฝั่งดึงขวัญขึ้นมาได้ยกละครั้ง' : 'ตกรอบแล้ว ดูคนที่เหลือสู้ต่อ'); return; } text(this.fallT, g.free ? 'เกตนี้ลุกเองได้หนึ่งครั้ง' : w ? 'ใช้ของเรียกขวัญ หรือรอเพื่อนมาดึง' : g.mates.size ? 'รอเพื่อนมาดึงขวัญขึ้นมา' : 'ไม่มีใครดึงขึ้นมาแล้ว…');
    if (!ok) return; if (i.take('use', 400)) { if (g.free) g.net.send({ t: 'rise' }); else if (w) g.net.send({ t: 'rise', wake: true }); } else if (g.free && w && i.take('domain', 400)) g.net.send({ t: 'rise', wake: true });
  }
  private wipeAt = 0;
  wipe(on: boolean) {
    this.wiped = on; this.wipeAt = performance.now(); this.sideEl.style.display = on ? '' : 'none'; this.sideEl.className = 'result mid'; if (!on) return; const g = this.g; fill(this.sideEl, h('div.pane.box', h('h2.bad', 'ล้มทั้งทีม'), h('p', 'เริ่มใหม่จากจุดพักล่าสุด ห้องที่เคลียร์แล้วยังเปิดอยู่'), h('div.row', h('button.btn.hot', { onclick: () => g.net.send({ t: 'retry' }) }, 'สู้ต่อจากจุดพัก', h('span.pc', ' (F)')), h('button.btn', { onclick: () => g.net.send({ t: 'leave' }) }, 'กลับพระนคร')))); g.input.unlock();
  }
  wiped = false;
  clear(m: Msg<'clear'>) {
    const g = this.g, z = g.zone!; this.sideEl.className = 'result'; this.sideEl.style.display = ''; const top = Math.max(1, ...m.rank.map((r) => r.dmg)), l = [...m.rank].sort((a, b) => b.dmg - a.dmg);
    fill(this.sideEl, h('div.pane.box', h('h2.gold', `ปิดเกต ${z.g} สำเร็จ`), h('p', `ใช้เวลา ${mmss(m.sec)}`, m.best && h('span.chip.amb', { style: { 'margin-left': '.5rem' } }, 'สถิติใหม่'), m.first && h('span.chip.good', { style: { 'margin-left': '.5rem' } }, 'ปิดครั้งแรก')),
      h('table', h('tr', h('th', ''), h('th', 'ดาเมจ'), h('th', 'รับ'), h('th', 'ฟื้น'), h('th', 'ล้ม')), l.map((r) => h('tr', h('td', { style: { color: AURAS[g.peer(r.id)?.look.aura ?? 0]!.soft } }, g.name(r.id), h('div.meter', { style: { height: '.22rem' } }, h('i', { style: { transform: `scaleX(${r.dmg / top})` } }))), h('td.num', num(r.dmg)), h('td.num', num(r.taken)), h('td.num', num(r.heal)), h('td.num', r.kills)))),
      h('p.mut.sm', `ฉลุเงาเจ้าเกตให้ทันก่อนจาง แล้วเดินเข้าประตูกลับ${g.input.touch ? ' · แตะแผงนี้เพื่อปิด' : ''}`))); this.sideEl.onclick = () => { if (!this.wiped) this.sideEl.style.display = 'none'; };
    clearTimeout(this.sideT); this.sideT = window.setTimeout(() => { if (!this.wiped) this.sideEl.style.display = 'none'; }, 22000);
  }
  private sideT = 0;
  count(n: number) { text(this.cntEl, n || 'เริ่ม!'); this.cntEl.style.display = ''; this.cntEl.style.animation = 'none'; void this.cntEl.offsetWidth; this.cntEl.style.animation = ''; this.cntT = performance.now() + (n ? 1100 : 700); }
  reset() { this.fall(false); this.wipe(false); this.cntEl.style.display = 'none'; this.lag = 1; this.trackKey = ''; for (const t of this.tagM.values()) t.el.remove(); this.tagM.clear(); this.bubs.clear(); clearTimeout(this.sideT); this.hero(); }
}
