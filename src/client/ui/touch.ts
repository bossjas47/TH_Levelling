/** ปุ่มบนจอสัมผัส: จอยเดินฝั่งซ้าย ลากหันกล้องฝั่งขวา ปุ่มสกิลเรียงรอบปุ่มตี */
import type { Game } from '../game/game.ts';
import type { Cmd } from '../game/input.ts';
import { css, h } from './dom.ts';
import { Key } from './hud.ts';
import { icon } from './icons.ts';

/** มุม (องศา 0 = ขวา 90 = ขึ้น) และระยะจากปุ่มตี (rem) ขนาดปุ่ม */
const AT: Record<string, [number, number, number]> = {
  dodge: [190, 7.4, 4.3], s1: [155, 7.4, 3.9], s2: [121, 7.4, 3.9], s3: [87, 7.4, 3.9], ult: [138, 11.3, 4.7], s4: [104, 10.8, 3.7], lock: [76, 10.6, 2.9], swap: [172, 10.8, 3.2], order: [191, 11.5, 3.2], domain: [156, 14.6, 3.3], hp: [188, 14.9, 3], mp: [174, 14.7, 3],
};
export class Pad {
  readonly root = h('div.pad'); private look = h('div.look'); private stick = h('div.stick', h('i')); private move = -1; private turn = -1; private cx = 0; private cy = 0; private lx = 0; private ly = 0; private atk = new Key('atk', '', 'atk', 'attack');
  constructor(private g: Game, keys: Map<string, Key>, chat: () => void) {
    this.stick.style.opacity = '.35'; css(this.stick, 'left', '8.5rem'); css(this.stick, 'bottom', '7.5rem'); css(this.stick, 'top', 'auto'); this.root.append(this.look, this.stick, this.atk.el);
    const extra = (c: Cmd, i: string) => { const k = new Key(c, '', 's', i); k.el.addEventListener('pointerdown', (e) => { e.preventDefault(); k.hit(); g.input.tap(c, false); }); keys.set(c, k); }; extra('dodge', 'dodge'); extra('lock', 'lock' in AT ? 'target' : 'target');
    for (const [c, [a, r, s]] of Object.entries(AT)) { const k = keys.get(c); if (!k) continue; const t = (a * Math.PI) / 180, e = k.el; e.style.width = e.style.height = `${s}rem`; e.style.right = `calc(${(4.9 - Math.cos(t) * r - s / 2).toFixed(2)}rem + env(safe-area-inset-right))`; e.style.bottom = `calc(${(4.9 + Math.sin(t) * r - s / 2).toFixed(2)}rem + env(safe-area-inset-bottom) * .5)`; this.root.append(e); }
    const L = this.look; L.addEventListener('pointerdown', (e) => { L.setPointerCapture(e.pointerId); if (e.clientX < innerWidth * 0.44 && this.move < 0) { this.move = e.pointerId; this.cx = e.clientX; this.cy = e.clientY; this.stick.style.opacity = '1'; css(this.stick, 'left', `${this.cx}px`); css(this.stick, 'top', `${this.cy}px`); css(this.stick, 'bottom', 'auto'); this.joy(0, 0); } else if (this.turn < 0) { this.turn = e.pointerId; this.lx = e.clientX; this.ly = e.clientY; } });
    L.addEventListener('pointermove', (e) => { if (e.pointerId === this.move) this.joy(e.clientX - this.cx, e.clientY - this.cy); else if (e.pointerId === this.turn) this.rot(e); }); const up = (e: PointerEvent) => { if (e.pointerId === this.move) { this.move = -1; this.joy(0, 0); this.stick.style.opacity = '.35'; } if (e.pointerId === this.turn) this.turn = -1; }; L.addEventListener('pointerup', up); L.addEventListener('pointercancel', up);
    // ปุ่มตี: กดค้างตีต่อเนื่อง ลากออกเพื่อหันกล้อง
    const A = this.atk.el; let id = -1; A.addEventListener('pointerdown', (e) => { e.preventDefault(); id = e.pointerId; A.setPointerCapture(id); this.lx = e.clientX; this.ly = e.clientY; A.classList.add('hit'); g.input.tap('atk', true); }); A.addEventListener('pointermove', (e) => { if (e.pointerId === id && this.turn < 0) this.rot(e); }); const out = (e: PointerEvent) => { if (e.pointerId !== id) return; id = -1; A.classList.remove('hit'); g.input.lift('atk'); }; A.addEventListener('pointerup', out); A.addEventListener('pointercancel', out);
    const quick = (i: string, f: () => void) => h('button', { onpointerdown: (e: Event) => { e.preventDefault(); f(); } }, icon(i)); this.root.append(h('div.quick', quick('chat', chat), quick('emote', () => g.input.tap('emote', false))));
  }
  private rot(e: PointerEvent) { const k = 2.35 * (820 / Math.max(520, Math.min(1400, innerWidth))) ** 0.5; this.g.input.turn((e.clientX - this.lx) * k, (e.clientY - this.ly) * k * 0.85); this.lx = e.clientX; this.ly = e.clientY; }
  private joy(x: number, y: number) { const R = 3.4 * parseFloat(getComputedStyle(document.documentElement).fontSize), m = Math.hypot(x, y), k = m > R ? R / m : 1; (this.stick.firstElementChild as HTMLElement).style.transform = `translate(${x * k}px, ${y * k}px)`; const j = this.g.input.joy, q = Math.min(1, m / R); if (m < 6) { j.x = j.y = 0; return; } j.x = (x / m) * q; j.y = (-y / m) * q; }
  reset() { this.move = this.turn = -1; this.joy(0, 0); this.stick.style.opacity = '.35'; }
}
