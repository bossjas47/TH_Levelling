/** ตัวจัดการหน้าต่าง: เปิดทีละบาน วาดใหม่เมื่อข้อมูลเปลี่ยน และถามยืนยัน */
import { GOODS, type Good } from '../../shared/data/items.ts';
import { QUESTS } from '../../shared/data/quests.ts';
import { dailyDone, deriveHero, questHave } from '../../shared/hero.ts';
import type { Game } from '../game/game.ts';
import { fill, h, type Kid, num } from './dom.ts';
import { icon } from './icons.ts';
import type { Fog } from './map.ts';
import { armyPage, canRaise } from './p_army.ts';
import { bagPage, skillPage, statusPage } from './p_hero.ts';
import { friendPage, gearPage, helpPage, mapPage, questPage } from './p_misc.ts';
import { duelPage, forgePage, gatePage, mirrorPage, teaPage, traderPage } from './p_town.ts';
import { btn, coin, type Ctx, goodIcon, type Page, type State } from './page.ts';

const TABS = ['status', 'skill', 'bag', 'army', 'quest', 'map', 'friends', 'gear', 'help'];
const KEYS: Record<string, string> = { status: 'C', skill: 'K', bag: 'B', army: 'N', quest: 'J', map: 'M', friends: 'O', gear: 'Esc', help: 'H' };

export class Windows {
  readonly pages: Record<string, Page>; cur = ''; private arg = ''; private st: State = {}; private keep = new Map<string, State>(); private veil: HTMLElement | null = null; private main!: HTMLElement; private cash!: HTMLElement; private nav: HTMLElement | null = null; private askEl: HTMLElement | null = null; private pending = false;
  constructor(private g: Game, private root: HTMLElement, fog: Fog) { this.pages = { status: statusPage, skill: skillPage, bag: bagPage, army: armyPage, quest: questPage, map: mapPage(fog), friends: friendPage, gear: gearPage, help: helpPage, gate: gatePage, tea: teaPage, trader: traderPage, forge: forgePage, mirror: mirrorPage, duel: duelPage }; }
  get open() { return !!this.cur; }
  /** หน้าต่างบังทั้งจอ (ซ่อนแถบด้านหลัง) */ get wide() { return this.pages[this.cur]?.kind !== 'side'; }
  private ctx(): Ctx {
    const g = this.g, H = g.hero!; return { g, h: H, d: g.me?.d ?? deriveHero(H), town: g.hub, arg: this.arg, st: this.st, draw: () => this.draw(), open: (i, a) => this.show(i, a), close: () => this.close(), send: (m) => g.net.send(m), ask: (t, y, f, b) => this.ask(t, y, f, b) };
  }
  toggle(id: string, arg = '') { if (this.cur === id && this.arg === arg) this.close(); else this.show(id, arg); }
  show(id: string, arg = '') {
    const P = this.pages[id]; if (!P || !this.g.hero || !this.g.me) return; const was = !!this.cur; if (was) this.leave(false); this.cur = id; this.arg = arg; this.st = TABS.includes(id) ? this.keep.get(id) ?? {} : {}; this.keep.set(id, this.st); const tab = TABS.includes(id);
    this.main = h('main'); this.cash = h('div.cash'); this.nav = tab ? h('nav') : null; const w = h('div.win.pane', { class: P.kind ?? '' }, h('header', h('span.gold', icon(P.icon)), h('h2', P.title), this.cash, h('button.btn.sq.x', { title: 'ปิด (Esc)', onclick: () => this.close() }, icon('close'))), this.nav, this.main); if (!tab) w.style.gridTemplateColumns = '1fr';
    this.veil = h('div.veil', { class: P.kind === 'side' ? 'side' : '', onpointerdown: (e: Event) => { if (e.target === this.veil) this.close(); } }, w); if (was) { this.veil.style.animation = 'none'; w.style.animation = 'none'; } this.root.append(this.veil); P.on?.(this.ctx()); this.draw(); if (!was) this.g.sound.play('open'); this.g.input.unlock();
  }
  private leave(last: boolean) { const P = this.pages[this.cur]; P?.off?.(this.ctx()); this.veil?.remove(); this.veil = null; this.askEl = null; if (last) this.cur = ''; }
  close() { if (!this.cur) return; if (this.askEl) { this.askEl.remove(); this.askEl = null; return; } this.leave(true); this.g.sound.play('close'); this.g.input.reset(); this.g.input.lock(); }
  /** ปิดทันทีโดยไม่ล็อกเมาส์ (ตอนเปลี่ยนฉาก) */
  drop() { if (this.cur) this.leave(true); }
  draw() {
    const P = this.pages[this.cur]; if (!P || !this.veil) return; const c = this.ctx(), y = this.main.scrollTop, H = c.h; fill(this.main, P.view(c)); this.main.scrollTop = y;
    fill(this.cash, h('span', coin(), num(H.gold)), (P.cash ?? []).map((k: Good) => h('span', { title: GOODS[k].name }, goodIcon(k), num(H.goods[k]))));
    if (this.nav) { const q = QUESTS[H.quest], dot: Record<string, boolean> = { status: H.points > 0, skill: H.sp > 0, bag: H.goods.box > 0, army: canRaise(H), quest: (!!q && questHave(H, q) >= q.goal.n) || (!H.daily.done && dailyDone(H)) }; fill(this.nav, TABS.map((t) => h('button', { class: `${t === this.cur ? 'on' : ''} ${dot[t] ? 'dot' : ''}`, title: KEYS[t], onclick: () => { this.g.sound.play('click'); this.show(t); } }, icon(this.pages[t]!.icon), this.pages[t]!.title.replace('หน้าต่าง', '').replace('เพื่อนนายเงา', 'เพื่อน')))); }
  }
  /** ข้อมูลเปลี่ยน: วาดใหม่ในเฟรมถัดไป ถ้าไม่ได้กำลังพิมพ์หรือลากอยู่ */
  touch(force = false) { if (this.cur && (force || !this.pages[this.cur]!.still)) this.pending = true; }
  frame() {
    if (!this.cur) return; const a = document.activeElement; if (this.pending && !(a instanceof HTMLInputElement && this.main.contains(a))) { this.pending = false; this.draw(); } this.pages[this.cur]?.tick?.(this.ctx());
  }
  ask(t: Kid, yes: string, f: () => void, bad = false) {
    this.askEl?.remove(); const shut = () => { this.askEl?.remove(); this.askEl = null; }; this.askEl = h('div.veil', { style: { 'z-index': '30' }, onpointerdown: (e: Event) => { if (e.target === this.askEl) shut(); } }, h('div.pane.box', { style: { position: 'absolute', left: '50%', top: '50%', transform: 'translate(-50%, -50%)', width: 'min(30rem, 92vw)' } }, h('div', { style: { 'margin-bottom': '1rem', 'font-size': '1.1rem' } }, t), h('div.row', h('span.grow'), btn('ยกเลิก', shut), btn(yes, () => { shut(); f(); }, { c: bad ? 'bad' : 'hot' })))); (this.veil ?? this.root).append(this.askEl); this.g.sound.play('click');
  }
  note(k: string, v: unknown) { this.st[k] = v; this.touch(true); }
}
