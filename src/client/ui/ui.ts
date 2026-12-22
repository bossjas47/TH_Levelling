/** รวมหน้าจอทั้งหมด: หน้าแรก หน้าโหลด หน้าสร้างตัว แถบระหว่างเล่น หน้าต่าง แชต และข้อความ */
import { CLASSES } from '../../shared/data/classes.ts';
import { type Good, GOODS, itemName, RARITY } from '../../shared/data/items.ts';
import { AURAS } from '../../shared/data/look.ts';
import type { Hero } from '../../shared/net.ts';
import type { Corpse, Game, Msg, Screen } from '../game/game.ts';
import type { Cmd } from '../game/input.ts';
import type { NetState } from '../game/net.ts';
import { Carve } from './carve.ts';
import { cls, css, fill, h, type Kid, num, text } from './dom.ts';
import { Hud } from './hud.ts';
import { icon } from './icons.ts';
import { coin, goodIcon, SLOT_ICON } from './page.ts';
import { Loader, Maker, Title } from './title.ts';
import { Pad } from './touch.ts';
import { Wheel } from './wheel.ts';
import { Windows } from './windows.ts';

interface Line { el: HTMLElement; t: number; k: string; n: number }
interface Banner { title: string; sub?: string; note?: string; rank?: string; color?: string; sec?: number }
const PAGE: Partial<Record<Cmd, string>> = { status: 'status', skill: 'skill', bag: 'bag', army: 'army', map: 'map', quest: 'quest', friends: 'friends', help: 'help' };

export class Ui implements Screen {
  readonly root = document.getElementById('ui')!; readonly hud: Hud; readonly win: Windows; readonly wheel: Wheel; private ring: Carve; private pad: Pad | null = null; private title: Title; private maker: Maker; private loader = new Loader();
  private inPlay = false; private loading = false; private chatOn = false; private toasts: Line[] = []; private toastEl = h('div.toast.sh'); private feeds: Line[] = []; private feedEl = h('div.feed.sh'); private bigs: Banner[] = []; private bigEl: HTMLElement | null = null; private bigT = 0; private lostEl = h('div.lost.pane', h('span.spin'), h('b.k', 'สัญญาณหลุด'), h('span.mut', 'กำลังต่อใหม่…'));
  private log = h('div.log'); private chatIn = h('input', { maxLength: 140, placeholder: 'พิมพ์ข้อความถึงทุกคน แล้วกด Enter' }); private chatEl = h('div.chat.sh', this.log, this.chatIn); private lines: Line[] = []; private woke = false;

  constructor(private g: Game) {
    this.hud = new Hud(g, { open: (w) => this.win.toggle(w), say: () => this.talk(true) }); this.win = new Windows(g, this.root, this.hud.fog); this.wheel = new Wheel(g); this.ring = new Carve(g); this.title = new Title(g, () => this.first()); this.maker = new Maker(g);
    this.root.append(this.hud.root, this.feedEl, this.chatEl, this.ring.root, this.wheel.root, this.toastEl, this.title.el, this.maker.el, this.lostEl, this.loader.el); this.hud.root.classList.add('hide'); this.title.el.style.display = this.maker.el.style.display = this.lostEl.style.display = 'none'; this.chatEl.style.display = 'none';
    g.input.onMenu = (c) => this.menu(c); g.input.onUnlock = () => { if (this.inPlay && !this.modal && !this.hud.wiped && !this.wheel.open) this.win.show('gear'); };
    this.chatIn.addEventListener('keydown', (e) => { e.stopPropagation(); if (e.key === 'Enter' && !e.isComposing) { const m = this.chatIn.value.trim(); if (m) g.net.send({ t: 'chat', m }); this.chatIn.value = ''; this.talk(false); } else if (e.key === 'Escape') this.talk(false); }); this.chatIn.addEventListener('blur', () => this.talk(false));
    if (g.input.touch) this.touch(); else addEventListener('pointerdown', (e) => { if (e.pointerType === 'touch') this.touch(); }, { capture: true });
    addEventListener('pointerdown', () => this.first(), { once: true }); addEventListener('keydown', () => this.first(), { once: true });
  }
  /** ท่าทางแรกของผู้ใช้: เปิดเสียง และเต็มจอบนมือถือ */
  private first() {
    this.g.sound.start(); if (this.woke || !this.g.input.touch) return; this.woke = true; const d = document.documentElement; void d.requestFullscreen?.({ navigationUI: 'hide' }).then(() => (screen.orientation as unknown as { lock?(o: string): Promise<void> }).lock?.('landscape')).catch(() => {}); void navigator.wakeLock?.request('screen').catch(() => {});
    setTimeout(() => { if (innerHeight > innerWidth) this.toast('หมุนเครื่องเป็นแนวนอนจะเห็นสนามรบกว้างกว่า'); }, 5000);
  }
  private touch() { if (this.pad) return; this.g.input.touch = true; document.body.classList.add('touch'); this.pad = new Pad(this.g, this.hud.keys, () => this.talk(true)); this.hud.root.prepend(this.pad.root); }

  get modal() { return this.win.open || this.chatOn || this.loading || !this.inPlay; }
  private menu(c: Cmd): boolean {
    if (!this.inPlay || this.loading) return false;
    if (c === 'menu') { if (this.chatOn) this.talk(false); else if (this.wheel.open) this.wheel.hide(); else if (this.win.open) this.win.close(); else this.win.show('gear'); return true; }
    if (this.chatOn) return true; const p = PAGE[c]; if (p) { if (this.wheel.open) this.wheel.hide(); this.win.toggle(p); return true; } if (c === 'chat') { if (!this.win.open) this.talk(true); return true; } return false;
  }
  private talk(on: boolean) { if (this.chatOn === on) return; this.chatOn = on; cls(this.chatEl, 'on', on); if (on) { this.g.input.reset(); this.g.input.unlock(); this.chatIn.focus(); } else { this.chatIn.blur(); this.g.input.reset(); if (!this.win.open) this.g.input.lock(); } }

  frame(real: number) {
    const g = this.g, T = performance.now(); g.input.enabled = !this.modal; this.loader.tick(real);
    if (this.inPlay && !this.loading && g.me) { this.hud.frame(real); this.wheel.frame(); this.ring.frame(real); this.win.frame(); cls(this.hud.root, 'hide', this.win.open); cls(this.root, 'inwin', this.win.open); cls(this.root, 'hasres', this.hud.sideEl.style.display !== 'none' && this.hud.sideEl.className === 'result'); css(this.chatEl, 'opacity', this.win.open ? '0' : '1'); }
    this.prune(this.toasts, T, 3400); this.prune(this.feeds, T, 5200); for (const l of this.lines) if (T > l.t) cls(l.el, 'old', true);
    cls(this.root, 'hasbnr', !!this.bigEl);
    if (this.bigEl) { if (T > this.bigT) { const e = this.bigEl; this.bigEl = null; e.classList.add('out'); setTimeout(() => e.remove(), 620); this.bigT = T + 260; } } else if (this.bigs.length && T > this.bigT && !this.loading) { const b = this.bigs.shift()!, c = b.color ?? '#ffe6b4'; this.bigT = T + (b.sec ?? 2.6) * 1000; this.bigEl = h('div.bnr', b.rank && h('div.rk', { style: { color: c } }, h('span', b.rank)), b.sub && h('h2', b.sub), h('h1', { style: b.color ? { color: `color-mix(in srgb, ${c} 45%, #fff3da)`, 'text-shadow': `0 0 1.6rem color-mix(in srgb, ${c} 80%, transparent), 0 2px 0 #1c0d06` } : {} }, b.title), b.note && h('p', b.note)); this.root.insertBefore(this.bigEl, this.toastEl); }
  }
  private prune(l: Line[], T: number, life: number) { for (let i = l.length - 1; i >= 0; i--) { const q = l[i]!; if (T - q.t > life + 600) { q.el.remove(); l.splice(i, 1); } else if (T - q.t > life) q.el.classList.add('fade'); } }

  // ---------------------------------------------------------------- ข้อความ
  toast(m: string, k = 'info') {
    const T = performance.now(), old = this.toasts.find((q) => q.k === m); if (old) { old.t = T; old.el.classList.remove('fade'); return; } const el = h('p', { class: { good: 'good', bad: 'bad', system: 'gold' }[k] ?? '' }, m); this.toastEl.append(el); this.toasts.push({ el, t: T, k: m, n: 1 }); if (this.toasts.length > 4) this.toasts.shift()!.el.remove(); if (k === 'system') this.sys(m); if (this.title.showing) this.title.fail(m);
  }
  big(o: Banner) { if (this.bigs.length > 2) this.bigs.shift(); this.bigs.push(o); if (this.bigEl && this.bigs.length > 1) this.bigT = Math.min(this.bigT, performance.now() + 900); }
  private feed(k: string, n: number, c: string, kid: (n: number) => Kid[]) {
    const T = performance.now(), l = this.feeds.find((q) => q.k === k && T - q.t < 2600); if (l) { l.n += n; l.t = T; fill(l.el, kid(l.n)); return; } const el = h('div', { style: { '--c': c } }, kid(n)); this.feedEl.append(el); this.feeds.push({ el, t: T, k, n }); if (this.feeds.length > 9) this.feeds.shift()!.el.remove();
  }
  loot(m: Msg<'loot'>) {
    const H = this.g.hero!; if (m.exp) this.feed('exp', m.exp, 'var(--goldd)', (n) => [h('span.mut', 'EXP'), `+${num(n)}`]); if (m.gold) this.feed('gold', m.gold, '#ffcf4a', (n) => [coin(), `+${num(n)}`]);
    for (const [k, n] of Object.entries(m.gd ?? {})) this.feed(`g${k}`, n!, GOODS[k as Good].color, (q) => [goodIcon(k as Good), `${GOODS[k as Good].name} ×${num(q)}`]); for (const i of m.it ?? []) this.feed(`i${i.u}`, 1, RARITY[i.r]!.color, () => [icon(SLOT_ICON[i.s]), itemName(i, H.cls)]);
  }
  private say(el: HTMLElement) { this.log.append(el); this.lines.push({ el, t: performance.now() + 11000, k: '', n: 0 }); if (this.lines.length > 40) this.lines.shift()!.el.remove(); }
  private sys(m: string) { this.say(h('p.sys', m)); }
  chat(id: number, m: string) { this.say(h('p', h('b', { style: { color: AURAS[this.g.peer(id)?.look.aura ?? 0]!.soft, 'font-weight': '600' } }, this.g.name(id), ': '), m)); this.hud.bubble(id, m); }
  deny(slot: string, why: string) { this.hud.deny(slot); if (why && why !== 'ยังไม่พร้อม') this.toast(why, 'bad'); }

  // ---------------------------------------------------------------- สถานะ
  hero(_h: Partial<Hero>) { this.hud.hero(); this.win.touch(); }
  peers() { if (this.win.cur === 'friends' || this.win.cur === 'duel') this.win.touch(true); }
  gates() { if (this.win.cur === 'gate' || this.win.cur === 'friends') this.win.touch(true); }
  duels() { if (this.win.cur === 'duel') this.win.touch(true); }
  net(s: NetState, why?: string, kind?: string) {
    this.lostEl.style.display = s === 'lost' && this.inPlay ? '' : 'none'; if (s === 'join' && this.title.showing) this.title.busy(true); if (s === 'lost' && this.title.showing) this.title.fail('ต่อเซิร์ฟเวอร์ไม่ได้ กำลังลองใหม่…');
    if (s === 'off' && why !== undefined) { if (kind === 'ver') { this.loader.set(true, 'เกมมีเวอร์ชันใหม่', 'กำลังโหลดให้ใหม่…', 'back'); setTimeout(() => location.reload(), 1200); return; } if (kind || !this.title.showing) { this.stop(); this.title.show(why); } }
  }
  private stop() { this.inPlay = false; this.loading = false; this.loader.set(false); this.win.drop(); this.wheel.hide(); this.ring.off(); this.maker.hide(); this.hud.root.classList.add('hide'); this.chatEl.style.display = 'none'; this.g.input.unlock(); }
  login() { this.title.show(); }
  create() { this.title.hide(); this.loader.set(false); this.maker.show(); }
  load(on: boolean, t = '', s = '', ic = 'crown') { this.loading = on; this.loader.set(on, t, s, ic); if (on) { this.title.hide(); this.maker.hide(); this.wheel.hide(); this.ring.off(); if (this.bigEl) { this.bigEl.remove(); this.bigEl = null; } this.bigs.length = 0; } }
  progress(f: number) { this.loader.progress(f); }
  play() {
    const was = this.inPlay; this.inPlay = true; this.hud.reset(); this.hud.root.classList.remove('hide'); this.chatEl.style.display = ''; this.pad?.reset(); this.lostEl.style.display = 'none'; if (!was) { this.sys(this.g.input.touch ? 'แตะรูปลูกโป่งเพื่อคุยกับเพื่อน แตะเฟืองเพื่อดูวิธีเล่น' : 'กด H ดูวิธีเล่น · กด Enter คุยกับเพื่อน'); const H = this.g.hero!; if (H.level === 1 && !H.tally.kills) { this.big({ title: 'เงาพระนคร', sub: `นายเงาคนที่ ${this.g.id}`, note: CLASSES[H.cls].name, sec: 3 }); this.toast(this.g.input.touch ? 'ลากนิ้วซ้ายเพื่อเดิน ลากนิ้วขวาเพื่อหันกล้อง' : 'คลิกที่จอเพื่อคุมกล้อง · W A S D เดิน · F คุยหรือใช้', 'info'); } if (innerHeight > innerWidth) this.toast('หมุนจอเป็นแนวนอนจะเล่นสบายกว่า'); }
  }
  open(w: string, a = '') { this.win.show(w, a); } close() { this.win.drop(); }
  carve(c: Corpse, wide: boolean, done: (q: 0 | 1 | 2) => void, cancel: () => void) { this.ring.start(c, wide, done, cancel); } carveOff() { this.ring.off(); }
  fall(on: boolean, free = false) { if (on) this.win.drop(); this.hud.fall(on, free); if (on && this.g.input.touch === false && !this.g.input.locked) this.g.input.unlock(); }
  wipe(on: boolean) { if (on) this.win.drop(); this.hud.wipe(on); } clear(m: Msg<'clear'>) { this.hud.clear(m); } count(n: number) { this.hud.count(n); }
  duelEnd(m: Msg<'duelEnd'>) { this.big({ title: m.win === 0 ? 'เสมอ' : m.names.join(' · '), sub: m.win > 0 ? 'ชนะการประลอง' : m.win < 0 ? 'ได้ยกนี้' : 'ไม่มีใครล้มใครได้', sec: m.win > 0 ? 4 : 2 }); }
  enh(m: Msg<'enh'>) { this.win.note('res', { ok: m.ok, t: performance.now() }); this.g.sound.play(m.ok ? 'up' : 'deny'); if (m.ok && m.p >= 7) this.big({ title: `+${m.p}`, sub: 'ตีบวกสำเร็จ', sec: 1.6 }); }
  forged(m: Msg<'forge'>) { const R = RARITY[m.it.r]!; this.big({ title: itemName(m.it, this.g.hero!.cls), sub: `ตีขึ้นรูปสำเร็จ · ${R.name}`, color: R.color, sec: 2.8 }); this.g.sound.play('rare'); }
}
export { text };
