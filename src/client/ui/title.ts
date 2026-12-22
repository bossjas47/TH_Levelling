/** หน้าแรก หน้าโหลด และหน้าสร้างตัวละคร */
import { CLASS_IDS, CLASSES, type ClassId, SKILL_SLOTS, UNLOCK } from '../../shared/data/classes.ts';
import { cleanLook, DEFAULT_LOOK, type Look, randomLook } from '../../shared/data/look.ts';
import { STAT_INFO, type StatKey } from '../../shared/data/stats.ts';
import type { Game } from '../game/game.ts';
import { Flyover, Studio } from '../game/studio.ts';
import { drawPuppet } from '../gfx/puppet.ts';
import { HubStage } from '../game/stage.ts';
import { cls, css, fill, h, store, text } from './dom.ts';
import { icon } from './icons.ts';
import { LOOK_TABS, lookRows } from './look.ts';
import { btn, seg } from './page.ts';

interface Info { fresh: boolean; count: number; max: number; online: number }
export class Title {
  readonly el = h('div.title'); private form = h('form.pane', { onsubmit: (e: Event) => { e.preventDefault(); this.go(); } }); private err = h('div.err'); private btnEl = h('button.btn.hot.big', { type: 'submit' }, 'เข้าพระนคร'); private code = h('input', { autocomplete: 'off', maxLength: 32, placeholder: 'อย่างน้อย 4 ตัว' }); private name = h('input', { autocomplete: 'username', maxLength: 14, placeholder: '2–14 ตัวอักษร' }); private pin = h('input', { type: 'password', inputMode: 'numeric', autocomplete: 'current-password', maxLength: 8, placeholder: 'ตัวเลข 4–8 หลัก' }); private info: Info | null = null; private who: { name: string; token: string } | null = null; private on = false; private fly: Flyover | null = null;
  constructor(private g: Game, private started: () => void) {
    this.el.append(h('div.logo', h('h1', 'เงาพระนคร'), h('p', 'รอยแยกเปิดเหนือเจ้าพระยา เมืองทั้งเมืองเสียเงาไปในคืนเดียว', h('br'), 'เหลือเจ็ดคนที่เงายังเดินตาม')), this.form);
  }
  get showing() { return this.on; }
  show(msg = '') {
    if (!this.on) { this.on = true; void this.scene(); void this.ask(); } this.el.style.display = ''; let w: { name?: string; token?: string } | null = null; try { w = JSON.parse(localStorage.getItem('ngao.who') ?? 'null'); } catch { /* ข้อมูลเสีย */ } this.who = w?.name && w.token ? { name: w.name, token: w.token } : null; const l = store.get<{ code?: string; name?: string }>('last', {}); this.code.value ||= l.code ?? ''; this.name.value ||= l.name ?? ''; this.draw(); this.fail(msg);
  }
  hide() { this.on = false; this.el.style.display = 'none'; this.fly?.leave(); this.fly = null; }
  fail(m: string) { text(this.err, m); this.busy(false); }
  busy(b: boolean) { this.btnEl.disabled = b; text(this.btnEl, b ? 'กำลังเข้า…' : this.who ? 'เล่นต่อ' : this.info?.fresh ? 'สร้างห้องและเข้าเล่น' : 'เข้าพระนคร'); }
  private draw() {
    const I = this.info, line = h('p.mut.sm', I ? (I.fresh ? 'ห้องนี้ยังไม่มีใครเข้า คนแรกเป็นคนตั้งรหัสห้อง แล้วบอกรหัสให้เพื่อนอีก 6 คน' : `มีนายเงาแล้ว ${I.count} จาก ${I.max} คน · ออนไลน์ ${I.online}`) : 'กำลังหาพระนคร…');
    if (this.who) fill(this.form, h('p.mut', 'ยินดีต้อนรับกลับ'), h('h2.gold', { style: { 'font-size': '2rem' } }, this.who.name), line, this.err, this.btnEl, h('button.btn', { type: 'button', onclick: () => { this.who = null; localStorage.removeItem('ngao.who'); this.draw(); this.busy(false); } }, 'ใช้ชื่ออื่น'));
    else fill(this.form, h('label', I?.fresh ? 'ตั้งรหัสห้อง' : 'รหัสห้อง', this.code), h('label', 'ชื่อตัวละคร', this.name), h('label', 'PIN ของคุณ', this.pin), line, this.err, this.btnEl);
    this.busy(false);
  }
  private async ask() { try { const r = await fetch('api/info'); this.info = (await r.json()) as Info; } catch { this.info = null; setTimeout(() => { if (this.on) void this.ask(); }, 3000); } if (this.on && this.btnEl.disabled === false) { const f = document.activeElement; this.draw(); if (f instanceof HTMLInputElement) f.focus(); } }
  private async scene() { try { const st = await HubStage.load(); if (this.on) { this.fly = new Flyover(this.g.view, st); this.g.show = this.fly; cls(this.el, 'lit', true); } } catch (e) { console.error(e); } }
  private go() {
    this.started(); this.fail(''); if (this.who) { this.busy(true); this.g.login({ code: this.code.value.trim(), name: this.who.name, pin: '', token: this.who.token }); return; }
    const code = this.code.value.trim(), name = this.name.value.trim(), pin = this.pin.value.trim(); if ([...code].length < 4) return this.fail('รหัสห้องอย่างน้อย 4 ตัว'); if ([...name].length < 2) return this.fail('ใส่ชื่อตัวละคร 2–14 ตัว'); if (!/^\d{4,8}$/.test(pin)) return this.fail('PIN เป็นตัวเลข 4–8 หลัก');
    store.set('last', { code, name }); this.busy(true); this.g.login({ code, name, pin });
  }
}

/** หน้าโหลดหลังผ้าอำพัน */
export class Loader {
  readonly el = h('div.load.out'); private fig = h('canvas.fig', { width: 512, height: 512 }); private n = Math.floor(Math.random() * 4); private t = h('h2'); private s = h('p'); private bar = h('i'); private f = 0;
  constructor() { this.el.append(this.fig, this.t, this.s, h('div.meter', this.bar)); this.el.style.visibility = 'hidden'; }
  set(on: boolean, t = '', s = '', ic = 'crown') { if (on) { text(this.t, t); text(this.s, s); const g = this.fig.getContext('2d')!; g.clearRect(0, 0, 512, 512); void ic; drawPuppet(g, this.n++ % 4, 0, 0, 2, '#0c0503'); this.f = 0; this.el.style.visibility = ''; } else setTimeout(() => { if (this.el.classList.contains('out')) this.el.style.visibility = 'hidden'; }, 700); cls(this.el, 'out', !on); }
  progress(f: number) { this.f = Math.max(this.f, f); }
  tick(real: number) { if (this.el.classList.contains('out')) return; this.f += (0.94 - this.f) * real * 0.5; css(this.bar, 'transform', `scaleX(${this.f.toFixed(3)})`); }
}

export class Maker {
  readonly el = h('div.make'); private left = h('div.pane.left'); private right = h('div.pane.right'); private foot = h('div.foot'); private cls: ClassId = 'assassin'; private look: Look; private tab = 'body'; private st: Studio | null = null; private drag = 0; private sent = false;
  constructor(private g: Game) {
    this.look = { ...DEFAULT_LOOK, ...randomLook() }; const pad = h('div', { style: { position: 'absolute', inset: '0', cursor: 'grab', 'touch-action': 'none' } }); this.el.append(pad, this.left, this.right, this.foot); pad.addEventListener('pointerdown', (e) => { this.drag = e.clientX; pad.setPointerCapture(e.pointerId); }); pad.addEventListener('pointermove', (e) => { if (!pad.hasPointerCapture(e.pointerId) || !this.st) return; this.st.spin += (e.clientX - this.drag) * 0.011; this.drag = e.clientX; }); pad.addEventListener('wheel', (e) => { if (this.st) this.st.zoom = Math.max(0, Math.min(1, this.st.zoom - Math.sign(e.deltaY) * 0.25)); }, { passive: true });
  }
  show() { this.sent = false; const used = this.g.peers.map((p) => p.look.aura); while (used.length < 10 && used.includes(this.look.aura)) this.look.aura = (this.look.aura + 1) % 10; const taken = this.g.peers.map((p) => p.cls); this.cls = CLASS_IDS.find((c) => !taken.includes(c)) ?? 'assassin'; this.st = new Studio(this.g.view); this.g.show = this.st; this.el.style.display = ''; void this.st.set(this.cls, this.look).catch(console.error); this.draw(); this.g.sound.music('hub', 0); }
  hide() { this.el.style.display = 'none'; if (this.st) { if (this.g.show === this.st) this.g.show = null; this.st.dispose(); this.st = null; } }
  private set(k: keyof Look, v: number) { this.look[k] = v; this.g.sound.play('click'); void this.st?.set(this.cls, this.look, false); this.draw(); }
  private pick(c: ClassId) { this.cls = c; this.g.sound.play('open'); void this.st?.set(c, this.look).catch(console.error); this.draw(); }
  draw() {
    const C = CLASSES[this.cls], g = this.g, same = g.peers.filter((p) => p.cls === this.cls), yl = this.left.scrollTop, yr = this.right.scrollTop;
    fill(this.left, h('h2.gold', { style: { 'font-size': '1.5rem' } }, 'เลือกอาชีพ'), h('div.cls', CLASS_IDS.map((c) => h('button', { class: c === this.cls ? 'on' : '', title: CLASSES[c].name, onclick: () => this.pick(c) }, icon(CLASSES[c].skills.ult.icon)))), h('div', h('b.k.lg.amb', C.name), h('span.mut', `  ${C.role} · ${C.weapon}`)), h('p', C.blurb), h('p.sm', h('span.mut', 'ความยาก '), h('span.amb', '★'.repeat(C.hard)), h('span.mut', '★'.repeat(3 - C.hard)), h('span.mut', '   ค่าหลัก '), C.main.map((k) => STAT_INFO[k as StatKey].name).join(' · ')), h('div.sep'),
      SKILL_SLOTS.map((s) => { const k = C.skills[s]; return h('div.row.card.tap', { style: { padding: '.35rem .6rem' }, onclick: () => this.st?.demo(s) }, h('div.sk.s', { style: { '--c': k.tint ?? 'var(--amber)', flex: 'none', width: '2.4rem', height: '2.4rem' } }, icon(k.icon)), h('div.grow', h('div.row', { style: { gap: '.4rem' } }, h('b.k.sm', k.name), h('small.mut', s === 'ult' ? 'ไม้ตาย' : `เลเวล ${UNLOCK[s]}`)), h('p.xs.mut', k.desc))); }), h('p.xs.mut', 'แตะสกิลเพื่อดูท่า เปลี่ยนอาชีพทีหลังได้ฟรีที่กระจกในเมือง'), same.length > 0 && h('p.xs.amb', `${same.map((p) => p.name).join(', ')} เล่นอาชีพนี้อยู่`));
    fill(this.right, h('h2.gold', { style: { 'font-size': '1.5rem' } }, 'แต่งตัว'), seg(LOOK_TABS.map((t) => [t.id, t.name] as const), this.tab, (t) => { this.tab = t; if (this.st) this.st.zoom = t === 'face' || t === 'hair' ? 1 : 0; this.draw(); }), h('div.col', { style: { 'min-height': '13rem' } }, lookRows(this.tab, this.look, (k, v) => this.set(k, v), g.peers.map((p) => p.look.aura))), h('div.row', btn([icon('dice'), 'สุ่มทั้งหมด'], () => { const a = this.look.aura; Object.assign(this.look, randomLook(), { aura: a }); void this.st?.set(this.cls, this.look, false); this.st?.smile(); g.sound.play('open'); this.draw(); }), h('span.grow'), h('small.mut', 'ลากเพื่อหมุนตัว')));
    fill(this.foot, btn('ออกอาวุธ', () => this.st?.demo(`a${1 + Math.floor(Math.random() * 4)}`)), btn('เริ่มตำนานนายเงา', () => { if (this.sent) return; this.sent = true; g.sound.play('up'); g.net.send({ t: 'make', cls: this.cls, look: cleanLook(this.look) }); }, { c: 'hot big' })); this.left.scrollTop = yl; this.right.scrollTop = yr;
  }
}
