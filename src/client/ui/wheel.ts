/** วงล้อเลือกเร็ว: สั่งคณะเงาและท่าทาง  กดค้างแล้วขยับเมาส์ ปล่อยเพื่อยืนยัน */
import { type Order, ORDERS } from '../../shared/data/shadows.ts';
import type { Game } from '../game/game.ts';
import type { Cmd } from '../game/input.ts';
import { cls, fill, h, text } from './dom.ts';
import { icon } from './icons.ts';

const EMOTES = [['wai', 'ไหว้', 'lotus'], ['wave', 'โบกมือ', 'hand'], ['cheer', 'ดีใจ', 'star'], ['dance', 'รำ', 'whirl'], ['sit', 'นั่ง', 'calm'], ['command', 'ชี้เป้า', 'target']] as const;
export class Wheel {
  readonly root = h('div.wheel'); open = false; private kind: 'order' | 'emote' = 'order'; private sel = -1; private x = 0; private y = 0; private ttl = h('h3'); private els: HTMLElement[] = []; private sticky = false; private at = 0;
  constructor(private g: Game) { this.root.style.display = 'none'; }
  show(kind: 'order' | 'emote', sticky: boolean) {
    this.kind = kind; this.sticky = sticky; this.open = true; this.sel = -1; this.x = this.y = 0; this.at = performance.now(); const L = kind === 'order' ? ORDERS.map((o) => [o.id, o.name, o.icon] as const) : EMOTES; this.root.style.display = '';
    this.els = L.map(([, n, i], k) => { const a = (k / L.length) * Math.PI * 2; return h('button', { style: { transform: `translate(${(Math.sin(a) * 8.4).toFixed(2)}rem, ${(-Math.cos(a) * 8.4).toFixed(2)}rem)` }, onclick: () => { this.sel = k; this.done(); } }, icon(i), `${n}`, !this.g.input.touch && k < 4 && h('small.mut', String(k + 1))); }); fill(this.root, this.els, this.ttl); text(this.ttl, kind === 'order' ? 'สั่งคณะเงา' : 'ท่าทาง'); this.g.input.grab = (c) => { const d = ['s1', 's2', 's3', 's4'].indexOf(c); if (d >= 0) { this.pick(d); return true; } if (c === 'atk' || c === 'use') { if (this.sel >= 0) this.done(); else if (this.sticky) this.hide(); return true; } if (c === 'dodge' || (this.sticky && c === this.kind)) { this.hide(); return true; } return false; }; this.g.sound.play('open'); if (sticky && !this.g.input.touch) this.g.input.unlock();
  }
  feed(dx: number, dy: number) { this.x += dx * 90; this.y += dy * 90; const m = Math.hypot(this.x, this.y); if (m > 26) { this.x *= 26 / m; this.y *= 26 / m; } if (m > 9) this.mark(Math.round((Math.atan2(this.x, -this.y) / (Math.PI * 2)) * this.els.length)); }
  private mark(i: number) { const k = ((i % this.els.length) + this.els.length) % this.els.length; if (k === this.sel) return; this.sel = k; this.els.forEach((e, n) => cls(e, 'on', n === k)); this.g.sound.play('click', undefined, undefined, 0.5); }
  pick(i: number) { if (i < this.els.length) { this.sel = i; this.done(); } }
  private done() { const k = this.sel; this.hide(); if (k < 0) return; if (this.kind === 'order') this.g.command(ORDERS[k]!.id as Order); else { const m = this.g.me; if (m && !m.doing && !m.av.down) this.g.net.send({ t: 'emote', e: EMOTES[k]![0] }); } }
  hide() { this.open = false; this.g.input.grab = null; this.root.style.display = 'none'; }
  frame() {
    const i = this.g.input; if (!this.open) { for (const c of ['order', 'emote'] as Cmd[]) if (i.take(c, 300)) { if (c === 'order' && this.g.hub) { this.g.deny('order', 'ใช้ในเกตและลานประลอง'); return; } this.show(c as 'order', i.touch); } return; }
    if (this.g.me?.av.down) { this.hide(); return; } if (!this.sticky && !i.held(this.kind) && performance.now() - this.at > 60) { if (this.sel >= 0 || performance.now() - this.at > 260) this.done(); else { this.sticky = true; } }
  }
}
