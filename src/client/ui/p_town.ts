/** หน้าต่างบริการในเมือง: ป้ายเกต ร้านชา นายหน้า ช่างตีเหล็ก กระจก และลานประลอง */
import { CLASS_IDS, CLASSES, type ClassId } from '../../shared/data/classes.ts';
import { gateLevels, GATES } from '../../shared/data/gates.ts';
import { BAG_SIZE, ENH_MAX, enhanceChance, enhanceCost, FORGE, type Good, GOODS, type Item, itemName, RARITY, SETS, SLOT_NAMES, SLOTS, type Slot, traderStock } from '../../shared/data/items.ts';
import { AURAS, cleanLook, type Look, randomLook } from '../../shared/data/look.ts';
import { type GateId, MOBS } from '../../shared/data/mobs.ts';
import { shopSeed } from '../../shared/hero.ts';
import { hash, Rng } from '../../shared/rng.ts';
import type { DuelLobby } from '../../shared/net.ts';
import { h, type Kid, mmss, num, pct } from './dom.ts';
import { icon } from './icons.ts';
import { LOOK_TABS, lookRows } from './look.ts';
import { btn, type Ctx, goodIcon, itemCard, modsText, type Page, price, seg, slotEl } from './page.ts';

// ================================================================ เกต
export const gatePage: Page = {
  title: 'ปากเกต', icon: 'door', kind: 'narrow',
  view(c) {
    const G = GATES[(c.arg || 'E') as GateId], H = c.h, lv = gateLevels(G), ok = lv.filter((l) => l <= H.level + 8), st = c.st as { lv?: number }, best = ok.reduce((b, l) => (Math.abs(l - H.level) <= Math.abs(b - H.level) ? l : b), ok[0] ?? lv[0]!), cur = st.lv && lv.includes(st.lv) ? st.lv : best, open = c.g.gates.filter((z) => z.g === G.id), n = H.clears[G.id] ?? 0, gap = cur - H.level;
    const seen = n > 0, elites = G.elites.map((k) => MOBS[k]!.name).join(' และ ');
    return h('div.gate', { style: { '--c': G.color } }, h('div', h('div.rk', h('span', G.id)), h('p.xs.mut', { style: { 'text-align': 'center' } }, `เลเวล ${G.lv[0]}–${G.lv[1]}`)), h('div.col', h('div', h('h2', { style: { color: G.color } }, G.name), h('p.gold', G.sub), h('p.sm.mut', G.intro)),
      h('div.dv.sm', h('span.mut', 'ศัตรู'), h('b', G.mobs.map(([k]) => MOBS[k]!.name).join(' · ')), h('span.mut', 'ตัวเก่ง'), h('b', elites), h('span.mut', 'เจ้าเกต'), h('b.amb', seen ? MOBS[G.boss]!.name : 'ยังไม่มีใครรู้'), h('span.mut', 'ของประจำเกต'), h('b', SETS[G.id].name), h('span.mut', 'ปิดได้แล้ว'), h('b.num', n ? `${n} ครั้ง · เร็วสุด ${mmss(H.best[G.id] ?? 0)}` : 'ยังไม่เคย')),
      open.length > 0 && h('div.col', { style: { gap: '.35rem' } }, h('p.k.amb', 'เพื่อนเปิดอยู่'), open.map((z) => h('div.card.sel.row', h('div.grow', h('b.k', `เลเวล ${z.lv}${z.frenzy ? ' · คลั่ง' : ''}`), h('p.sm.mut', `${z.who.map((i) => c.g.name(i)).join(', ')}${z.boss ? ' · กำลังสู้เจ้าเกต' : ''}`)), btn('เข้าไปช่วย', () => { c.send({ t: 'join', z: z.z }); c.close(); }, { c: 'hot sm' })))),
      h('div', h('p.k.gold', { style: { 'margin-bottom': '.35rem' } }, 'ความลึก (เลเวลศัตรู)'), h('div.row.wrap', lv.map((l) => btn(`${l}`, () => { st.lv = l; c.draw(); }, { c: l === cur ? 'on' : '', off: l > H.level + 8, tip: l > H.level + 8 ? `ต้องเลเวล ${l - 8}` : '' }))), h('p.sm', { class: gap > 4 ? 'bad' : gap > 1 ? 'amb' : 'mut', style: { 'margin-top': '.35rem' } }, gap > 4 ? `สูงกว่าคุณ ${gap} เลเวล ควรมีเพื่อนไปด้วย` : gap > 1 ? 'ท้าทาย ได้ค่าประสบการณ์มากกว่าปกติ' : gap < -8 ? 'ต่ำกว่าคุณมาก ได้ค่าประสบการณ์น้อย' : 'พอดีกับเลเวลของคุณ')),
      h('div.row', h('p.sm.mut.grow', 'ศัตรูเก่งขึ้นตามจำนวนคนที่เข้าไป เพื่อนเดินตามเข้ามาทีหลังได้'), btn([icon('door'), 'เปิดเกต'], () => { c.send({ t: 'open', g: G.id, lv: cur }); c.close(); }, { c: 'hot big', off: !ok.length }))));
  },
};

// ================================================================ ร้านชา / นายหน้า
export const teaPage: Page = {
  title: 'ชาป้าแดง', icon: 'tea', kind: 'narrow', cash: [],
  view(c) {
    const H = c.h, l: Good[] = ['hp', 'mp', 'wake', 'crystal']; return h('div.col', h('p.mut', '“กินน้ำกินท่าก่อนสิลูก ลงไปท้องว่างเดี๋ยวก็เป็นลมในนั้น”'), l.map((g) => { const G = GOODS[g], room = G.max - H.goods[g], many = Math.min(room, g === 'crystal' ? 10 : 5), all = Math.min(room, Math.floor(H.gold / G.price), g === 'crystal' ? 99 : 20); const b = (n: number, t: string) => btn(t, () => { c.send({ t: 'buy', g, n }); c.g.sound.play('coin'); }, { c: 'sm', off: n < 1 || H.gold < G.price * n }); return h('div.card.row', goodIcon(g), h('div.grow', h('b.k', G.name), h('small.mut', `  มี ${num(H.goods[g])}${G.max < 1000 ? `/${G.max}` : ''}`), h('p.sm.mut', G.desc)), price(H, { gold: G.price }), b(Math.min(1, room), 'ซื้อ 1'), many > 1 && b(many, `ซื้อ ${many}`), g !== 'crystal' && room > 0 && b(all, 'เติมเต็ม')); }));
  },
};
export const traderPage: Page = {
  title: 'นายหน้าเงียบ', icon: 'coin', cash: [],
  view(c) {
    const H = c.h, st = c.st as { i?: number }, L = traderStock(new Rng(hash(shopSeed(H.daily.day, c.g.id))), H.level), s = st.i !== undefined ? L[st.i] : undefined;
    return h('div.split', { style: { display: 'grid', 'grid-template-columns': 'minmax(0, 1fr) minmax(16rem, 22rem)', gap: '1.1rem' } }, h('div.col', h('p.mut', '“…” (ของเปลี่ยนใหม่ทุกวัน แต่ละคนเห็นไม่เหมือนกัน)'), L.map((q, i) => { const sold = H.shop.includes(i); return h('div.card.row.tap', { class: st.i === i ? 'sel' : '', style: { opacity: sold ? '.4' : '1' }, onclick: () => { st.i = i; c.draw(); } }, h('div', { style: { width: '3.4rem' } }, slotEl(q.item)), h('div.grow', h('b.k', { style: { color: RARITY[q.item.r]!.color } }, itemName(q.item, H.cls)), h('p.sm.mut', `${SLOT_NAMES[q.item.s]} · เลเวล ${q.item.l}`)), sold ? h('span.mut', 'ขายแล้ว') : price(H, { gold: q.price })); })),
      h('div.col', s ? h('div.card', itemCard(s.item, H.cls, H.equip[s.item.s]), h('div.sep'), h('div.row', price(H, { gold: s.price }), h('span.grow'), btn('ซื้อ', () => { c.send({ t: 'trade', i: st.i! }); c.g.sound.play('coin'); }, { c: 'hot', off: H.gold < s.price || H.shop.includes(st.i!) || H.bag.length >= BAG_SIZE }))) : h('div.card.mut', 'เลือกของเพื่อดูและเทียบกับที่ใส่อยู่')));
  },
};

// ================================================================ ช่างเปี๊ยก
export const forgePage: Page = {
  title: 'ช่างเปี๊ยก', icon: 'anvil', cash: ['crystal', 'core', 'shard'],
  on(c) { if (c.arg) { c.st.u = Number(c.arg); c.st.tab = 'enh'; } },
  view(c) {
    const H = c.h, st = c.st as { tab?: 'enh' | 'make'; u?: number; k?: 'epic' | 'legend'; s?: Slot; g?: GateId; res?: { ok: boolean; t: number } }, tab = st.tab ?? 'enh', all = [...SLOTS.map((s) => H.equip[s]).filter((i): i is Item => !!i), ...H.bag.filter((i) => i.r >= 1 || i.p > 0)];
    let body: Kid;
    if (tab === 'enh') {
      const it = all.find((i) => i.u === st.u) ?? all[0], C = it && enhanceCost(it), ch = it ? enhanceChance(it) : 0, full = !!it && it.p >= ENH_MAX;
      body = h('div.split', { style: { display: 'grid', 'grid-template-columns': 'minmax(0, 1fr) minmax(17rem, 24rem)', gap: '1.1rem' } }, h('div', h('p.sm.mut', { style: { 'margin-bottom': '.4rem' } }, 'พลาดแล้วของไม่หาย และโอกาสครั้งต่อไปเพิ่มขึ้น 8 %'), h('div.grid', all.map((i) => h('div', { style: { position: 'relative' } }, slotEl(i, { sel: i === it, click: () => { st.u = i.u; st.res = undefined; c.draw(); } }), H.equip[i.s] === i && h('small.amb', { style: { position: 'absolute', left: '.2rem', bottom: '0' } }, 'ใส่'))))),
        it && C && h('div.card', itemCard(it, H.cls), h('div.sep'), full ? h('p.amb.k', 'ตีบวกเต็มแล้ว') : [h('div.row', h('b.k.lg', `+${it.p} → +${it.p + 1}`), h('span.grow'), h('b.k.lg', { class: ch >= 0.8 ? 'good' : ch >= 0.5 ? 'amb' : 'bad' }, pct(ch))), h('div.meter', { style: { margin: '.35rem 0' } }, h('i', { style: { transform: `scaleX(${ch})` } })), h('div.row', price(H, { gold: C.gold, g: { crystal: C.crystal } }), h('span.grow'), btn([icon('anvil'), 'ตีบวก'], () => { st.u = it.u; c.send({ t: 'enhance', u: it.u }); }, { c: 'hot', off: H.gold < C.gold || H.goods.crystal < C.crystal })), h('p.k', { class: st.res?.ok ? 'good' : 'bad', style: { 'min-height': '1.6rem', 'text-align': 'center' } }, st.res ? (st.res.ok ? 'สำเร็จ!' : 'พลาด… เหล็กยังร้อนอยู่ ลองอีกที') : '')]));
    } else {
      const k = st.k ?? 'epic', F = FORGE[k], s = st.s ?? 'weapon', gs = (Object.keys(GATES) as GateId[]).filter((q) => H.clears[q]), g = st.g ?? gs[gs.length - 1] ?? 'E', S = SETS[g];
      body = h('div.col', h('p.mut', '“แกนของมันยังเต้นอยู่เลยนะ เอามาตีตอนนี้แหละ ได้ของดี”'), h('div.opt', h('span', 'ระดับ'), seg([['epic', 'วิเศษ'], ['legend', 'ตำนาน']] as const, k, (v) => { st.k = v; c.draw(); })), h('div.opt', h('span', 'ชิ้น'), seg(SLOTS.map((q) => [q, SLOT_NAMES[q]] as const), s, (v) => { st.s = v; c.draw(); })), h('div.opt', h('span', 'จากเกต'), gs.length ? seg(gs.map((q) => [q, `${q} ${GATES[q].name}`] as const), g, (v) => { st.g = v; c.draw(); }) : h('span.bad', 'ต้องปิดเกตให้ได้สักครั้งก่อน')),
        h('div.card', h('p.k', { style: { color: RARITY[F.r]!.color } }, `${RARITY[F.r]!.name} · ${SLOT_NAMES[s]} · ${S.name}`), h('p.sm.mut', `2 ชิ้น ${modsText(S.two)}  |  4 ชิ้น ${modsText(S.four)}`), h('p.sm.mut', `ออปชันสุ่ม ${F.r} อย่าง เลเวลตามตัวคุณ (ไม่เกินช่วงของเกต)`)), h('div.row', price(H, { gold: F.gold, g: { core: F.core } }), h('span.grow'), btn([icon('anvil'), 'ตีขึ้นรูป'], () => c.send({ t: 'forge', k, s, g }), { c: 'hot big', off: !gs.length || H.goods.core < F.core || H.gold < F.gold })));
    }
    return [h('div', { style: { 'margin-bottom': '.8rem' } }, seg([['enh', 'ตีบวก'], ['make', 'ใช้แกนตีของใหม่']] as const, tab, (v) => { st.tab = v; c.draw(); })), body];
  },
};

// ================================================================ กระจกเงา
export const mirrorPage: Page = {
  title: 'กระจกเงา', icon: 'mirror', kind: 'side', still: true,
  on(c) { c.st.look = { ...c.h.look }; const m = c.g.me; if (m) c.g.cam.hold = { yaw: m.yaw + Math.PI, dist: 2.9, pitch: 0.05, up: 1.22, side: innerWidth > innerHeight ? 1 : 0 }; }, off(c) { c.g.cam.hold = null; c.g.me?.av.dress(c.h.look); },
  view(c) {
    const L = c.st.look as Look, st = c.st as { tab?: string; cls?: ClassId }, tab = st.tab ?? 'body', set = (k: keyof Look, v: number) => { L[k] = v; c.g.me?.av.dress(L); c.draw(); }, used = c.g.peers.filter((p) => p.id !== c.g.id).map((p) => p.look.aura), q = st.cls ?? c.h.cls, C = CLASSES[q];
    return h('div.col', h('p.mut.sm', 'กระจกบานนี้สะท้อนเงาก่อนตัวคน แต่งใหม่ได้ไม่จำกัด ไม่เสียอะไร'), seg(LOOK_TABS.map((t) => [t.id, t.name] as const), tab, (v) => { st.tab = v; c.draw(); }), h('div.card.col', lookRows(tab, L, set, used)), h('div.row', btn([icon('dice'), 'สุ่ม'], () => { Object.assign(L, randomLook(), { aura: L.aura }); c.g.me?.av.dress(L); c.draw(); }), h('span.grow'), btn('คืนค่าเดิม', () => { Object.assign(L, c.h.look); c.g.me?.av.dress(L); c.draw(); }), btn('ใช้ลุคนี้', () => { c.send({ t: 'look', look: cleanLook(L) }); Object.assign(c.h.look, L); c.close(); }, { c: 'hot' })),
      h('div.sep'), h('p.k.gold', 'เปลี่ยนอาชีพ (ฟรี แต้มสเตตัสและสกิลคืนครบ)'), h('div.cls', CLASS_IDS.map((k) => h('button', { class: k === q ? 'on' : '', title: CLASSES[k].name, onclick: () => { st.cls = k; c.draw(); } }, icon(CLASSES[k].skills.ult.icon)))), h('div.card', h('b.k', `${C.name} · ${C.role}`), h('p.sm.mut', `${C.weapon} — ${C.blurb}`), q !== c.h.cls && h('div.row', h('span.grow'), btn(`เปลี่ยนเป็น ${C.name}`, () => c.ask(`เปลี่ยนเป็น “${C.name}” แต้มคืนครบ อาวุธที่ใส่อยู่เปลี่ยนรูปตามอาชีพ`, 'เปลี่ยน', () => { c.send({ t: 'class', cls: q }); st.cls = undefined; c.close(); }), { c: 'hot sm' }))));
  },
};

// ================================================================ ลานประลอง
export const duelPage: Page = {
  title: 'ลานพี่ยักษ์', icon: 'duel', kind: 'narrow', still: true,
  view(c) {
    const g = c.g, me = g.id, mine = g.duels.find((l) => l.sides.some(([i]) => i === me)), st = c.st as { mode?: 'team' | 'ffa'; army?: boolean };
    const who = (i: number) => h('span', { style: { color: AURAS[g.peer(i)?.look.aura ?? 0]!.soft } }, g.name(i), h('small.mut', ` เลเวล ${g.peer(i)?.level ?? '?'}`));
    const room = (l: DuelLobby): Kid => { const host = l.host === me, side = (n: number, t: string) => { const q = l.sides.filter(([, s]) => s === n), here = q.some(([i]) => i === me); return h('div.card.grow', { class: here ? 'sel' : '' }, h('p.k.gold', t), q.map(([i]) => h('p', who(i), i === l.host && h('small.amb', ' หัวหน้า'))), !here && btn('มาฝั่งนี้', () => c.send({ t: 'duel', k: 'side', side: n }), { c: 'sm' })); };
      const sides = new Set(l.sides.filter(([, s]) => s > 0).map(([i, s]) => (l.mode === 'ffa' ? i : s))), size = [...sides].map((s) => l.sides.filter(([, q]) => q === s).length), odd = l.mode === 'team' && sides.size > 1 && Math.min(...size) < Math.max(...size);
      return h('div.col', h('div.row.wrap', h('span.k.grow', `ลานของ ${g.name(l.host)}`), host ? [seg([['team', 'แบ่งทีม'], ['ffa', 'ตัวใครตัวมัน']] as const, l.mode, (v) => c.send({ t: 'duel', k: 'opt', mode: v })), seg([[1, 'พาเงาลง'], [0, 'ไม่ใช้เงา']] as const, l.army ? 1 : 0, (v) => c.send({ t: 'duel', k: 'opt', army: v === 1 }))] : h('span.chip', `${l.mode === 'ffa' ? 'ตัวใครตัวมัน' : 'แบ่งทีม'} · ${l.army ? 'พาเงาลง' : 'ไม่ใช้เงา'}`)),
        l.mode === 'team' ? h('div.row', { style: { 'align-items': 'stretch' } }, side(1, 'ฝั่งตะวันออก'), side(2, 'ฝั่งตะวันตก'), l.sides.length > 4 && side(3, 'ฝั่งเหนือ')) : side(1, 'ลงสนาม'), side(0, 'ข้างสนาม (ดูอย่างเดียว)'), odd && h('p.sm.gold', 'คนไม่เท่ากัน: ฝั่งที่น้อยกว่าได้แรงกับเลือดเพิ่มให้สูสี'), h('div.row', btn('ออกจากลาน', () => c.send({ t: 'duel', k: 'quit' }), { c: 'bad' }), h('span.grow'), host ? btn([icon('duel'), 'เริ่มประลอง'], () => c.send({ t: 'duel', k: 'start' }), { c: 'hot big', off: sides.size < 2, tip: 'ต้องมีอย่างน้อย 2 ฝ่าย' }) : h('span.mut', 'รอหัวหน้าลานเริ่ม'))); };
    return h('div.col', h('p.mut', '“ขึ้นลานมา แพ้ชนะไม่มีใครตาย” ทุกคนถูกปรับเป็นเลเวล 60 เท่ากัน ฝีมือกับการจัดคณะเงาเท่านั้นที่ตัดสิน'), mine && !mine.on ? room(mine) : [
      h('div.card.col', h('p.k.gold', 'ตั้งลานใหม่'), h('div.row.wrap', seg([['team', 'แบ่งทีม (3 ยก)'], ['ffa', 'ตัวใครตัวมัน']] as const, st.mode ?? 'team', (v) => { st.mode = v; c.draw(); }), seg([[1, 'พาคณะเงาลง'], [0, 'ไม่ใช้เงา']] as const, st.army === false ? 0 : 1, (v) => { st.army = v === 1; c.draw(); }), h('span.grow'), btn('ตั้งลาน', () => c.send({ t: 'duel', k: 'make', mode: st.mode ?? 'team', army: st.army !== false }), { c: 'hot' }))),
      g.duels.map((l) => h('div.card.row', h('div.grow', h('b.k', `ลานของ ${g.name(l.host)}`), h('p.sm.mut', `${l.mode === 'ffa' ? 'ตัวใครตัวมัน' : 'แบ่งทีม'} · ${l.army ? 'พาเงาลง' : 'ไม่ใช้เงา'} · ${l.sides.map(([i]) => g.name(i)).join(', ')}`)), l.on ? btn([icon('eye'), 'ดูสด'], () => { c.send({ t: 'duel', k: 'watch', id: l.id }); c.close(); }) : btn('เข้าร่วม', () => c.send({ t: 'duel', k: 'join', id: l.id }), { c: 'hot' }))), !g.duels.length && h('p.mut', { style: { 'text-align': 'center', padding: '1rem' } }, 'ยังไม่มีใครตั้งลาน')]);
  },
};
export type { Ctx };
