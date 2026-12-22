/** ห้องทดลอง: รันเซิร์ฟเวอร์จริงกับบอทด้วยนาฬิกาจำลอง (เร็วกว่าเวลาจริงหลายสิบเท่า) */
import { Game } from '../src/server/core/game.ts';
import type { Store } from '../src/server/core/types.ts';
import { TICK_MS } from '../src/shared/net.ts';
import { Bot, type BotOpt } from './bot.ts';

export class MemStore implements Store { d: Record<string, unknown> = {}; puts = 0; async load() { return structuredClone(this.d); } async put(k: string, v: unknown) { this.puts++; if (v === null) delete this.d[k]; else this.d[k] = structuredClone(v); } }
export class Sim {
  T = 1.7e12;
  store = new MemStore();
  game = new Game(this.store, () => this.T);
  bots: Bot[] = [];
  errs: unknown[] = [];
  private mail: { at: number; fn: () => void }[] = [];
  constructor(readonly owl = 35) { this.game.onError = (e) => { this.errs.push(e); }; }
  async join(o: BotOpt): Promise<Bot> {
    const b = new Bot(o), post = (fn: () => void) => this.mail.push({ at: this.T + this.owl, fn });
    const s = this.game.open({ send: (d) => post(() => b.recv(d, this.T)), close: () => {} }, 'bot');
    b.send = (d) => post(() => this.game.message(s, d));
    this.bots.push(b);
    b.hello(); b.up({ t: 'ping', c: 0, r: this.owl * 2 });
    for (let i = 0; i < 200 && !b.hero; i++) { this.step(); await new Promise((r) => setTimeout(r, 1)); }
    b.up({ t: 'ping', c: 0, r: this.owl * 2 });
    if (!b.hero) throw new Error(`เข้าเกมไม่ได้: ${b.errors.join()}`);
    return b;
  }
  step() {
    this.T += TICK_MS;
    const due = this.mail.filter((m) => m.at <= this.T); this.mail = this.mail.filter((m) => m.at > this.T);
    for (const m of due) m.fn();
    this.game.tick();
    for (const b of this.bots) b.update(this.T);
  }
  /** เดินเวลาไปจนเงื่อนไขจริง  คืนวินาทีที่ใช้ (-1 = หมดเวลา) */
  until(f: () => boolean, max: number): number { const t = this.T; while (this.T - t < max * 1000) { this.step(); if (f()) return (this.T - t) / 1000; } return -1; }
}

import { rollItem, SLOTS } from '../src/shared/data/items.ts';
import { GATES, GATE_IDS } from '../src/shared/data/gates.ts';
import { CLASSES } from '../src/shared/data/classes.ts';
import { STATS } from '../src/shared/data/stats.ts';
import { MOBS } from '../src/shared/data/mobs.ts';
import { Rng } from '../src/shared/rng.ts';
/** ตั้งตัวละครบอทเป็นเลเวลที่ต้องการ ของตามวัย */
export function boost(s: Sim, b: Bot, L: number) {
  const p = s.game.players.get(b.id)!, h = p.hero, R = new Rng(L * 77 + b.id), g = CLASSES[h.cls].suggest, pts = 5 * (L - 1);
  h.level = L; h.exp = 0; h.points = 0;
  let sum = 0; for (const k of STATS) sum += g[k] ?? 0;
  for (const k of STATS) h.alloc[k] = Math.round((pts * (g[k] ?? 0)) / sum);
  h.sp = 0;
  const lv = Math.min(10, 1 + Math.floor(L / 9));
  for (const k of ['s1', 's2', 's3', 's4', 'ult'] as const) h.skills[k] = lv;
  for (const k of ['p1', 'p2', 'p3', 'p4'] as const) h.skills[k] = Math.max(0, lv - 1);
  if (L >= 40) h.path = CLASSES[h.cls].paths[b.id % 2]!.id;
  const og = [...GATE_IDS].reverse().find((k) => GATES[k].lv[0] <= L) ?? 'E';
  for (const q of SLOTS) h.equip[q] = { ...rollItem(R, s.game.uid(), Math.max(1, L - 1), og, L < 8 ? 1 : L < 40 ? 2 : 3, q), p: Math.min(8, Math.floor(L / 9)) };
  h.bag = []; h.goods.hp = 12; h.goods.mp = 8; h.goods.wake = 1; h.gold = 1000 * L;
  h.army = []; h.team = [];
  const near = GATE_IDS.filter((k) => GATES[k].lv[0] <= L).slice(-2);
  for (let i = 0; i < 10; i++) { const G = GATES[R.pick(near)], k = i < 2 && L >= 10 ? R.pick(G.elites) : R.weigh(G.mobs); const sh = { u: s.game.uid(), k, g: Math.min(4, MOBS[k]!.grade + (L > 50 ? 1 : 0)), l: L, x: 0, s: 1 }; h.army.push(sh); h.team.push(sh.u); }
  p.refresh(true); p.push({ t: 'me', h }); p.sync('level');
}
