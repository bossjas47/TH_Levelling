/** หน้าสถานะ (อัปสเตตัส) สกิล และกระเป๋า */
import { CLASSES, PASSIVES, PATH_LEVEL, SKILL_MAX, skillCd, skillMult, type SkillSlot, UNLOCK } from '../../shared/data/classes.ts';
import { BAG_SIZE, type Good, GOOD_IDS, GOODS, type Item, itemName, itemScore, RARITY, saltShards, sellPrice, SLOT_NAMES, SLOTS, type Slot, SETS } from '../../shared/data/items.ts';
import { TITLES } from '../../shared/data/quests.ts';
import { battlePower, BASE_STAT, type Derived, expNext, MILESTONES, PERK_TEXT, STAT_INFO, STATS, type StatKey, type StatMap } from '../../shared/data/stats.ts';
import { canSkill, deriveHero } from '../../shared/hero.ts';
import type { Hero, SkillId } from '../../shared/net.ts';
import { hunterRank } from '../../shared/data/quests.ts';
import { h, type Kid, num, pct } from './dom.ts';
import { icon } from './icons.ts';
import { btn, coin, type Ctx, goodIcon, itemCard, modsText, type Page, SLOT_ICON, slotEl } from './page.ts';

// ================================================================ สถานะ
type Pend = Partial<StatMap>;
const DERIVED: [string, (d: Derived) => number, (v: number) => string][] = [
  ['เลือด', (d) => d.hp, num], ['มานา', (d) => d.mp, num], ['พลังโจมตี', (d) => d.atk, num], ['ป้องกัน', (d) => d.def, num],
  ['โอกาสคริติคอล', (d) => d.crit, (v) => pct(v, 1)], ['ความแรงคริติคอล', (d) => d.critDmg, (v) => pct(v)], ['ความเร็วโจมตี', (d) => d.aspd, (v) => pct(v)], ['ความเร็วเดิน', (d) => d.move, (v) => `${v.toFixed(2)} ม./วิ`],
  ['ลดคูลดาวน์', (d) => d.cdr, (v) => pct(v, 1)], ['แรงเสียหลัก', (d) => d.stagger, (v) => pct(v)], ['พลังกองเงา', (d) => d.might, (v) => pct(v)], ['โอกาสฉลุเงา', (d) => d.carve, (v) => `+${v.toFixed(1)} %`],
  ['ของดรอป', (d) => d.loot, (v) => `+${v.toFixed(0)} %`], ['ฟื้นมานา', (d) => d.regenMp, (v) => `${v.toFixed(1)}/วิ`],
];
const spend = (p: Pend) => STATS.reduce((n, k) => n + (p[k] ?? 0), 0);
export const statusPage: Page = {
  title: 'หน้าต่างสถานะ', icon: 'status', kind: 'side',
  on(c) { const m = c.g.me; if (c.town && m && !m.av.down) c.g.cam.hold = { yaw: m.yaw + Math.PI, dist: 3.4, pitch: 0.06, up: 1.12, side: innerWidth > innerHeight ? 1.15 : 0 }; }, off(c) { c.g.cam.hold = null; },
  view(c) {
    const H = c.h, P = (c.st.p ??= {}) as Pend, used = spend(P), left = H.points - used, C = CLASSES[H.cls], alloc = { ...H.alloc }; for (const k of STATS) alloc[k] += P[k] ?? 0; const N = used ? deriveHero({ ...H, alloc }) : c.d;
    const add = (k: StatKey, n: number) => { const v = Math.max(0, Math.min((P[k] ?? 0) + n, (P[k] ?? 0) + left)); P[k] = v; c.g.sound.play('click'); c.draw(); }, path = C.paths.find((p) => p.id === H.path);
    const auto = () => { const s = Object.entries(C.suggest) as [StatKey, number][], T = s.reduce((a, [, n]) => a + n, 0); let r = left; for (const [k, n] of s) { const v = Math.floor((left * n) / T); P[k] = (P[k] ?? 0) + v; r -= v; } P[s[0]![0]] = (P[s[0]![0]] ?? 0) + r; c.draw(); };
    return [
      h('div.row', { style: { 'align-items': 'flex-start', gap: '1.2rem' } }, h('div.grow', h('div.row', h('b.lg.k', H.name), h('span.chip.amb', `ตรา ${hunterRank(H.clears)}`)), h('p.mut', `${path?.name ?? C.name} · ${C.role} · ${TITLES.find((t) => t.id === H.title)?.name ?? ''}`), h('div.meter', { style: { 'margin-top': '.45rem' } }, h('i', { style: { transform: `scaleX(${Math.min(1, H.exp / expNext(H.level))})` } })), h('p.xs.mut.num', Number.isFinite(expNext(H.level)) ? `ค่าประสบการณ์ ${num(H.exp)} / ${num(expNext(H.level))}` : 'เลเวลสูงสุดแล้ว')),
        h('div', { style: { 'text-align': 'center' } }, h('small.mut', 'เลเวล'), h('div.num.amb', { style: { 'font-size': '2.6rem', 'line-height': '1', 'font-weight': '600' } }, H.level)), h('div', { style: { 'text-align': 'center' } }, h('small.mut', 'พลังรบ'), h('div.num.gold', { style: { 'font-size': '1.6rem', 'line-height': '1.5', 'font-weight': '600' } }, num(battlePower(N))))),
      h('div.row', { style: { margin: '.8rem 0 .5rem' } }, h('span.chip', { class: left ? 'amb' : 'mut', style: { 'font-size': '1.05rem', padding: '.25rem .9rem' } }, icon('plus'), `แต้มคงเหลือ ${left}`), h('span.grow'), left > 0 && btn('แบ่งตามสายอาชีพ', auto, { c: 'sm', tip: 'กระจายแต้มที่เหลือให้ค่าที่อาชีพนี้ใช้' }), used > 0 && btn('ล้าง', () => { c.st.p = {}; c.draw(); }, { c: 'sm' }), used > 0 && btn(`ยืนยันอัป ${used} แต้ม`, () => { c.send({ t: 'alloc', a: { ...P } }); c.st.p = {}; c.g.sound.play('up'); }, { c: 'hot' })),
      h('div.col', { style: { gap: '.4rem' } }, STATS.map((k) => { const S = STAT_INFO[k], t = BASE_STAT + H.level - 1 + alloc[k], p = P[k] ?? 0; return h('div.st.card', { class: p ? 'sel' : '' }, h('div.v.num', t, h('small', p ? `+${p}` : '')), h('div', h('div.row', { style: { gap: '.45rem' } }, h('b.k', S.name), h('small.mut', S.en), C.main.includes(k) && h('small.amb', 'ค่าหลักของสายนี้')), h('div.sm.mut', S.desc)), h('div.row', { style: { gap: '.3rem' } }, p > 0 && btn('−', () => add(k, -1), { c: 'sm' }), btn('+1', () => add(k, 1), { c: 'sm', off: !left }), btn('+5', () => add(k, 5), { c: 'sm', off: !left }), btn('สุด', () => add(k, left), { c: 'sm', off: !left })), h('div.ms', MILESTONES[k].map((m) => h('span', { class: t >= m.at ? 'on' : '', title: `ถึง ${m.at}` }, `${m.at}  ${[m.mods && modsText(m.mods), m.perk && PERK_TEXT[m.perk]].filter(Boolean).join(' · ')}`)))); })),
      h('div.sep'), h('div.two', [DERIVED.slice(0, 7), DERIVED.slice(7)].map((l) => h('div.dv', l.map(([n, f, s]) => { const a = f(c.d), b = f(N); return [h('span.mut', n), h('b.num', s(b), Math.abs(b - a) > 1e-4 && h('i', '▲'))]; })))),
      N.perks.size > 0 && h('div', h('div.sep'), h('p.k.gold', 'ความสามารถพิเศษ'), [...N.perks].map((p) => h('p.sm', `· ${PERK_TEXT[p]}`))),
      h('div.sep'), h('div.row', h('p.sm.mut.grow', 'เลเวลขึ้นได้ 5 แต้ม ทำวินัยนายเงาครบทุกวันได้อีก 3 แต้ม'), btn('คืนแต้มทั้งหมด', () => c.ask('คืนแต้มสเตตัสที่อัปไว้ทั้งหมด แล้วอัปใหม่ได้เลย ไม่เสียอะไร', 'คืนแต้ม', () => { c.st.p = {}; c.send({ t: 'respec', k: 'stat' }); }), { c: 'sm', off: !c.town || !STATS.some((k) => H.alloc[k]), tip: 'ทำได้ในเมือง ฟรี' })),
    ];
  },
};

// ================================================================ สกิล
const ORDER: SkillSlot[] = ['s1', 's2', 's3', 's4', 'ult'], KEY: Record<string, string> = { s1: '1', s2: '2', s3: '3', s4: '4', ult: 'Q' };
export const skillPage: Page = {
  title: 'สกิล', icon: 'skill',
  view(c) {
    const H = c.h, C = CLASSES[H.cls], P = C.paths.find((p) => p.id === H.path);
    const up = (id: SkillId) => { const w = canSkill(H, id); return btn(H.skills[id] >= SKILL_MAX ? 'เต็ม' : 'อัป', () => { c.send({ t: 'skill', id }); c.g.sound.play('up'); }, { c: `sm ${w ? '' : 'hot'}`, off: !!w, tip: w }); };
    const bar = (n: number) => h('div.row', { style: { gap: '.18rem' } }, Array.from({ length: SKILL_MAX }, (_, i) => h('i', { style: { width: '.72rem', height: '.32rem', background: i < n ? 'var(--amber)' : 'rgba(217,178,106,.2)' } })));
    const pathCard = (p: (typeof C.paths)[number]) => { const on = H.path === p.id, lock = H.level < PATH_LEVEL; return h('div.card', { class: on ? 'sel' : '' }, h('div.row', h('b.k.lg', p.name), on && h('span.chip.amb', 'สายของคุณ'), h('span.grow'), !on && btn(H.path ? 'ย้ายสาย 5,000 เบี้ย' : 'เลือกสายนี้', () => c.ask([`ก้าวขึ้นเป็น “${p.name}”`, H.path ? ' ใช้ 5,000 เบี้ย' : ' ครั้งแรกไม่เสียอะไร'], 'ตกลง', () => c.send({ t: 'path', id: p.id })), { c: 'sm hot', off: lock || !c.town, tip: lock ? `เลเวล ${PATH_LEVEL}` : 'เลือกได้ในเมือง' })), h('p.sm', p.desc), h('p.sm.gold', modsText(p.mods)), Object.entries(p.up).map(([k, u]) => h('p.sm.mut', `${C.skills[k as SkillSlot].name}: ${u!.note}`)), p.perks?.map((q) => h('p.sm.amb', PERK_TEXT[q]))); };
    return [
      h('div.row', { style: { 'margin-bottom': '.7rem' } }, h('span.chip', { class: H.sp ? 'amb' : 'mut', style: { 'font-size': '1.05rem', padding: '.25rem .9rem' } }, icon('plus'), `แต้มสกิล ${H.sp}`), h('span.mut.sm.grow', 'ได้ 1 แต้มทุกเลเวล ระดับสูงสุดของสกิลเพิ่มตามเลเวลตัวละคร'), btn('คืนแต้มสกิล', () => c.ask('คืนแต้มสกิลทั้งหมดแล้วอัปใหม่ ไม่เสียอะไร', 'คืนแต้ม', () => c.send({ t: 'respec', k: 'skill' })), { c: 'sm', off: !c.town, tip: 'ทำได้ในเมือง ฟรี' })),
      h('div.two', h('div.col', ORDER.map((s) => { const d = C.skills[s], lv = H.skills[s], open = H.level >= (UNLOCK[s] ?? 1), u = P?.up[s]; return h('div.card', { style: { opacity: open ? '1' : '.6' } }, h('div.row', h('div.sk.s', { style: { '--c': d.tint ?? 'var(--amber)', flex: 'none' } }, icon(d.icon), h('kbd', KEY[s]!)), h('div.grow', h('div.row', h('b.k', d.name), s === 'ult' && h('small.amb', 'ไม้ตาย'), !open && h('small.bad', `ปลดที่เลเวล ${UNLOCK[s]}`)), bar(lv)), up(s)), h('p.sm', { style: { 'margin-top': '.35rem' } }, d.desc), u && h('p.sm.amb', `สาย ${P!.name}: ${u.note}`), h('p.xs.mut', s === 'ult' ? 'ใช้เกจไม้ตายเต็ม' : `มานา ${d.mp}  ·  คูลดาวน์ ${(d.cd * skillCd(lv) * (1 - c.d.cdr) * (u?.cd ?? 1)).toFixed(1)} วิ`, `  ·  แรง ${pct(skillMult(lv))}${lv < SKILL_MAX ? ` → ${pct(skillMult(lv + 1))}` : ''}`)); })),
        h('div.col', h('p.k.gold', 'วิชาติดตัว'), PASSIVES.map((p) => { const id = p.id as SkillId, lv = H.skills[id]; return h('div.card', h('div.row', h('span.gold', icon(p.icon)), h('div.grow', h('b.k', p.name), bar(lv)), up(id)), h('p.sm.mut', p.desc)); }), h('p.k.gold', { style: { 'margin-top': '.5rem' } }, `เส้นทางนายเงา (เลเวล ${PATH_LEVEL})`), C.paths.map(pathCard))),
    ];
  },
};

// ================================================================ กระเป๋า
type Sort = 'score' | 'slot' | 'rare';
const better = (H: Hero, i: Item) => { const n = H.equip[i.s]; return itemScore(i) > (n ? itemScore(n) : 0); };
export const bagPage: Page = {
  title: 'กระเป๋า', icon: 'bag', cash: ['shard', 'crystal', 'core'],
  view(c) {
    const H = c.h, st = c.st as { u?: number; f?: Slot | ''; s?: Sort }, f = st.f ?? '', s = st.s ?? 'score', L = H.bag.filter((i) => !f || i.s === f).sort((a, b) => (s === 'rare' ? b.r - a.r || itemScore(b) - itemScore(a) : s === 'slot' ? SLOTS.indexOf(a.s) - SLOTS.indexOf(b.s) || itemScore(b) - itemScore(a) : itemScore(b) - itemScore(a)));
    const eq = SLOTS.map((k) => H.equip[k]).find((i) => i?.u === st.u), it = eq ?? H.bag.find((i) => i.u === st.u), pick = (u?: number) => { st.u = st.u === u ? undefined : u; c.g.sound.play('click'); c.draw(); };
    const junk = (r: number) => H.bag.filter((i) => !i.k && i.r <= r && !better(H, i)), bulk = (r: number, salt: boolean) => { const l = junk(r); if (!l.length) return c.g.ui.toast('ไม่มีของที่เข้าเงื่อนไข', 'info'); c.ask(`${salt ? 'ย่อย' : 'ขาย'}ของระดับ “${RARITY[r]!.name}” ลงไปที่ด้อยกว่าของที่ใส่อยู่ ${l.length} ชิ้น ได้${salt ? `เศษเงา ${num(l.reduce((n, i) => n + saltShards(i), 0))}` : ` ${num(l.reduce((n, i) => n + sellPrice(i), 0))} เบี้ย`}`, salt ? 'ย่อย' : 'ขาย', () => c.send({ t: 'sell', u: l.map((i) => i.u), salt })); };
    const best = () => { for (const k of SLOTS) { const l = H.bag.filter((i) => i.s === k && better(H, i)).sort((a, b) => itemScore(b) - itemScore(a))[0]; if (l) c.send({ t: 'equip', u: l.u }); } c.g.sound.play('item'); };
    const sets = new Map<string, number>(); for (const k of SLOTS) { const i = H.equip[k]; if (i) sets.set(i.o, (sets.get(i.o) ?? 0) + 1); }
    let side: Kid;
    if (it) side = h('div.card', itemCard(it, H.cls, eq ? undefined : H.equip[it.s]), h('div.sep'), h('div.row.wrap', eq ? btn('ถอด', () => c.send({ t: 'unequip', s: it.s }), { c: 'sm' }) : btn('ใส่', () => { c.send({ t: 'equip', u: it.u }); st.u = undefined; c.g.sound.play('item'); }, { c: 'hot sm' }), btn('ตีบวก', () => c.open('forge', String(it.u)), { c: 'sm', off: !c.town, tip: 'กับช่างเปี๊ยกในเมือง' }), !eq && btn(it.k ? 'ปลดล็อก' : 'ล็อก', () => c.send({ t: 'lock', u: it.u }), { c: 'sm' }), !eq && btn([`ขาย ${num(sellPrice(it))}`], () => { c.send({ t: 'sell', u: [it.u] }); c.g.sound.play('coin'); }, { c: 'sm bad', off: !!it.k }), !eq && btn(`ย่อย ${saltShards(it)} เศษเงา`, () => c.send({ t: 'sell', u: [it.u], salt: true }), { c: 'sm bad', off: !!it.k })));
    else side = h('div.card', h('p.k.gold', 'ชุดที่ใส่อยู่'), sets.size ? [...sets].map(([o, n]) => { const S = SETS[o as 'E']; return h('div', h('p', `${S.name} ${n}/4`), h('p.sm', { class: n >= 2 ? 'amb' : 'mut' }, `2 ชิ้น ${modsText(S.two)}`), h('p.sm', { class: n >= 4 ? 'amb' : 'mut' }, `4 ชิ้น ${modsText(S.four)}`)); }) : h('p.mut.sm', 'ยังไม่ได้ใส่อะไร'), h('p.sm.mut', { style: { 'margin-top': '.6rem' } }, 'แตะของหนึ่งครั้งเพื่อดู กดสองครั้งเพื่อใส่'));
    return h('div', { style: { display: 'grid', 'grid-template-columns': 'minmax(0, 1fr) minmax(16rem, 23rem)', gap: '1.1rem' }, class: 'split' }, h('div',
      h('div.row', { style: { 'align-items': 'flex-start', 'margin-bottom': '.7rem' } }, SLOTS.map((k) => h('div', { style: { width: '4.6rem', 'text-align': 'center' } }, slotEl(H.equip[k], { slot: k, sel: !!H.equip[k] && H.equip[k]!.u === st.u, click: () => pick(H.equip[k]?.u) }), h('small.mut', SLOT_NAMES[k]))), h('span.grow'), H.bag.some((i) => better(H, i)) && btn('ใส่ชุดที่ดีสุด', best, { c: 'hot sm' })),
      h('div.row.wrap', { style: { gap: '.35rem', 'margin-bottom': '.5rem' } }, btn('ทั้งหมด', () => { st.f = ''; c.draw(); }, { c: `sm ${f ? '' : 'on'}` }), SLOTS.map((k) => btn(icon(SLOT_ICON[k]), () => { st.f = k; c.draw(); }, { c: `sm ${f === k ? 'on' : ''}`, tip: SLOT_NAMES[k] })), h('span.grow'), ([['score', 'คะแนน'], ['rare', 'ระดับ']] as [Sort, string][]).map(([k, t]) => btn(t, () => { st.s = k; c.draw(); }, { c: `sm ${s === k ? 'on' : ''}` }))),
      h('div.grid', L.map((i) => slotEl(i, { sel: i.u === st.u, up: better(H, i), click: () => pick(i.u), dbl: () => { c.send({ t: 'equip', u: i.u }); st.u = undefined; } })), Array.from({ length: Math.max(0, Math.min(18, BAG_SIZE) - L.length) }, () => h('div.slot.none'))),
      h('div.row.wrap', { style: { 'margin-top': '.7rem' } }, h('span.mut.sm', `${H.bag.length}/${BAG_SIZE} ช่อง`), h('span.grow'), btn('ขายของธรรมดา–ดี', () => bulk(1, false), { c: 'sm' }), btn('ย่อยของธรรมดา–ดี', () => bulk(1, true), { c: 'sm' }), btn('ย่อยถึงหายาก', () => bulk(2, true), { c: 'sm' }))),
      h('div.col', side, h('div.card', h('p.k.gold', 'ของใช้และวัสดุ'), GOOD_IDS.filter((g) => H.goods[g] > 0 || ['hp', 'mp', 'wake'].includes(g)).map((g) => goodRow(c, g)))));
  },
};
function goodRow(c: Ctx, g: Good): Kid {
  const G = GOODS[g], n = c.h.goods[g], gate = c.g.zone?.k === 'gate'; return h('div.row', { style: { padding: '.28rem 0' } }, goodIcon(g), h('div.grow', h('div', G.name, h('b.k.amb', `  ×${num(n)}`)), h('small.mut', G.desc)), g === 'box' ? btn('เปิด', () => { c.send({ t: 'box' }); c.g.sound.play('chest'); }, { c: 'sm hot', off: !n }) : g === 'hp' || g === 'mp' || g === 'full' ? btn('ใช้', () => c.g.potion(g), { c: 'sm', off: !n || !gate, tip: 'ใช้ได้ในเกต' }) : null);
}
export { coin, itemName };
