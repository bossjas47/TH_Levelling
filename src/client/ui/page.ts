/** โครงของหน้าต่างหนึ่งหน้า และชิ้นส่วนที่ใช้ร่วมกัน */
import type { ClassId } from '../../shared/data/classes.ts';
import { type Good, GOODS, type Item, itemMods, itemName, itemScore, mainMods, RARITY, SETS, SLOT_NAMES, type Slot } from '../../shared/data/items.ts';
import type { Derived } from '../../shared/data/stats.ts';
import { type ModKey, MODS, type Mods } from '../../shared/data/stats.ts';
import type { Hero, Up } from '../../shared/net.ts';
import type { Game } from '../game/game.ts';
import { h, type Kid, num } from './dom.ts';
import { icon } from './icons.ts';

/** ค่าที่หน้านั้นจำไว้ระหว่างเปิดอยู่ */
export type State = Record<string, unknown>;
export interface Ctx {
  g: Game; h: Hero; d: Derived; town: boolean; arg: string; st: State;
  draw(): void; open(id: string, arg?: string): void; close(): void; send(m: Up): void;
  ask(text: Kid, yes: string, f: () => void, bad?: boolean): void;
}
export interface Page {
  title: string; icon: string; kind?: 'narrow' | 'side'; /** ไม่ต้องวาดใหม่เมื่อฮีโร่เปลี่ยน */ still?: boolean; cash?: Good[];
  view(c: Ctx): Kid; on?(c: Ctx): void; off?(c: Ctx): void; tick?(c: Ctx): void;
}
export const btn = (t: Kid, f: () => void, o: { c?: string; off?: boolean; tip?: string } = {}) => h('button.btn', { class: o.c ?? '', disabled: !!o.off, title: o.tip ?? '', onclick: f }, t);

const PC = / %$/;
/** ข้อความของตัวปรับหนึ่งค่า */
export const modText = (k: ModKey, v: number) => { const n = MODS[k], p = PC.test(n); return `${n.replace(PC, '')} ${v >= 0 ? '+' : ''}${Number.isInteger(v) ? num(v) : v.toFixed(1)}${p ? ' %' : ''}`; };
export const modsText = (m: Mods) => Object.entries(m).map(([k, v]) => modText(k as ModKey, v!)).join('  ·  ');

export const SLOT_ICON: Record<Slot, string> = { weapon: 'weapon', armor: 'armor', gloves: 'gloves', boots: 'boots', charm: 'charm' };
/** ช่องของหนึ่งช่อง */
export function slotEl(i: Item | undefined, o: { sel?: boolean; slot?: Slot; up?: boolean; click?: () => void; dbl?: () => void } = {}): HTMLElement {
  if (!i) return h('div.slot.none', { class: o.sel ? 'sel' : '', onclick: o.click ?? (() => {}) }, icon(SLOT_ICON[o.slot ?? 'charm']));
  return h('div.slot', { class: o.sel ? 'sel' : '', style: { '--c': RARITY[i.r]!.color }, onclick: o.click ?? (() => {}), ondblclick: o.dbl ?? (() => {}) }, icon(SLOT_ICON[i.s]), h('em', i.l), i.p > 0 && h('b', `+${i.p}`), h('u', i.k ? icon('lock') : o.up ? '▲' : ''));
}
/** รายละเอียดของ เทียบกับชิ้นที่ใส่อยู่ */
export function itemCard(i: Item, cls: ClassId, now?: Item): Kid {
  const M = itemMods(i), N: Mods = now ? itemMods(now) : {}, main = mainMods(i), S = SETS[i.o], d = itemScore(i) - (now ? itemScore(now) : 0);
  const diff = (k: ModKey) => { if (!now) return null; const v = (M[k] ?? 0) - (N[k] ?? 0); return Math.abs(v) < 0.05 ? null : h('small', { class: v > 0 ? 'good' : 'bad' }, ` ${v > 0 ? '▲' : '▼'} ${Number.isInteger(v) ? num(Math.abs(v)) : Math.abs(v).toFixed(1)}`); };
  const lost = now ? (Object.keys(N) as ModKey[]).filter((k) => M[k] === undefined) : [];
  return h('div.item', { style: { '--c': RARITY[i.r]!.color } }, h('h3', itemName(i, cls)), h('p.sm.mut', `${RARITY[i.r]!.name} · ${SLOT_NAMES[i.s]} · เลเวล ${i.l}`), h('p.pow', `คะแนน ${num(itemScore(i))}`, now && d !== 0 && h('small', { class: d > 0 ? 'good' : 'bad' }, ` ${d > 0 ? '▲' : '▼'} ${num(Math.abs(d))}`)), h('div.sep'),
    h('ul', (Object.entries(main) as [ModKey, number][]).map(([k, v]) => h('li', modText(k, v), diff(k)))), i.m.length > 0 && h('ul', { style: { 'margin-top': '.3rem' } }, i.m.map(([k, v]) => h('li.amb', modText(k, v), main[k] === undefined && diff(k)))), lost.length > 0 && h('ul.sm', lost.map((k) => h('li.bad', `เสีย ${modText(k, N[k]!)}`))),
    h('div.sep'), h('p.sm.mut', `${S.name}: 2 ชิ้น ${modsText(S.two)}  |  4 ชิ้น ${modsText(S.four)}`));
}
export const goodIcon = (g: Good) => { const s = icon(GOODS[g].icon); s.style.color = GOODS[g].color; return s; };
/** ราคาพร้อมบอกว่าพอหรือไม่ */
export const price = (h0: Hero, o: { gold?: number; g?: Partial<Record<Good, number>> }): Kid => h('span.row.sm', { style: { display: 'inline-flex', gap: '.7rem' } }, o.gold !== undefined && h('span.row', { style: { gap: '.25rem' }, class: h0.gold < o.gold ? 'bad' : '' }, coin(), num(o.gold)), Object.entries(o.g ?? {}).map(([k, n]) => h('span.row', { style: { gap: '.25rem' }, class: h0.goods[k as Good] < n! ? 'bad' : '' }, goodIcon(k as Good), `${num(h0.goods[k as Good])}/${n}`)));
export const coin = () => { const s = icon('coin'); s.style.color = '#ffcf4a'; return s; };
/** แถบเลือกหนึ่งอย่าง */
export const seg = <T extends string | number>(l: readonly (readonly [T, string])[], v: T, f: (v: T) => void) => h('div.row.wrap', { style: { gap: '.35rem' } }, l.map(([k, t]) => btn(t, () => f(k), { c: `sm ${k === v ? 'on' : ''}` })));
