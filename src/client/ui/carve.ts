/** วงจังหวะฉลุเงา: กดตอนวงแหวนหดมาทับเส้นทอง */
import type { Corpse, Game } from '../game/game.ts';
import { MOBS } from '../../shared/data/mobs.ts';
import { h, text } from './dom.ts';

const NS = 'http://www.w3.org/2000/svg', R0 = 47, T = 21;
const el = (n: string, a: Record<string, string | number>) => { const e = document.createElementNS(NS, n); for (const k in a) e.setAttribute(k, String(a[k])); return e; };
export class Carve {
  readonly root = h('div.carve'); private ring = el('circle', { cx: 0, cy: 0, r: R0, fill: 'none', stroke: '#fff4d8', 'stroke-width': 2.4 }); private good = el('circle', { cx: 0, cy: 0, r: T, fill: 'none', stroke: 'rgba(255,176,58,.38)' }); private best = el('circle', { cx: 0, cy: 0, r: T, fill: 'none', stroke: '#ffd27a' }); private orn = el('g', { fill: '#ffb03a', opacity: 0.9 }); private msg = h('p.sh.k'); private t = 0; private n = 0; private on = false; private end = 0; private w: [number, number] = [2, 5.4]; private speed = 1; private done: (q: 0 | 1 | 2) => void = () => {}; private cancel: () => void = () => {};
  constructor(private g: Game) {
    const s = el('svg', { viewBox: '-52 -52 104 104' }), bg = el('circle', { cx: 0, cy: 0, r: 50, fill: 'rgba(8,5,14,.55)', stroke: 'rgba(217,178,106,.55)', 'stroke-width': 0.7 }); for (let i = 0; i < 12; i++) this.orn.append(el('path', { d: 'M0 -13c4 3 5 7 0 12c-5-5-4-9 0-12z', transform: `rotate(${i * 30}) translate(0 -1)` })); s.append(bg, this.good, this.best, this.orn, this.ring); this.root.append(s, this.msg); this.root.style.display = 'none'; this.root.addEventListener('pointerdown', (e) => { e.preventDefault(); this.hit(); });
  }
  start(c: Corpse, wide: boolean, done: (q: 0 | 1 | 2) => void, cancel: () => void) {
    this.on = true; this.t = 0; this.n = 0; this.end = 0; this.done = done; this.cancel = cancel; this.w = wide ? [3, 7.6] : [2, 5.4]; this.speed = [1.18, 1.02, 0.86][c.tier]!; this.good.setAttribute('stroke-width', String(this.w[1] * 2)); this.best.setAttribute('stroke-width', String(this.w[0] * 2)); this.ring.setAttribute('stroke', '#fff4d8'); this.root.style.display = ''; text(this.msg, `ฉลุเงา ${MOBS[c.k]!.name} — ${this.g.input.touch ? 'แตะ' : 'กด F'} ตอนวงทับเส้นทอง`); this.g.input.drop();
  }
  off() { this.on = false; this.root.style.display = 'none'; }
  private r() { const k = Math.min(1, this.t / this.speed); return R0 * (1 - k ** 1.25) + 3 * k; }
  private hit() { if (!this.on || this.end) return; const d = Math.abs(this.r() - T), q = d <= this.w[0] ? 2 : d <= this.w[1] ? 1 : 0; this.finish(q); }
  private finish(q: 0 | 1 | 2) { this.end = 0.42; this.ring.setAttribute('stroke', q === 2 ? '#7dffb0' : q ? '#ffd27a' : '#ff7568'); text(this.msg, q === 2 ? 'คมกริบ!' : q ? 'ใช้ได้' : 'พลาดจังหวะ'); this.done(q); }
  frame(real: number) {
    if (this.end) { this.end -= real; if (this.end <= 0) { this.end = 0; this.off(); } return; } if (!this.on) return; const i = this.g.input; if (i.take('use', 160) || i.take('atk', 160)) { this.hit(); return; } if (i.mx || i.my) { this.off(); this.cancel(); return; }
    this.t += real; if (this.t > this.speed + 0.12) { this.t = 0; if (++this.n > 3) { this.finish(0); return; } } const r = this.r(); this.ring.setAttribute('r', r.toFixed(2)); this.orn.setAttribute('transform', `rotate(${(this.t * 40 + this.n * 50).toFixed(1)}) scale(${(0.9 + 0.12 * (1 - Math.min(1, Math.abs(r - T) / 10))).toFixed(3)})`); this.best.setAttribute('stroke', Math.abs(r - T) <= this.w[0] ? '#fff6dc' : '#ffd27a');
  }
}
