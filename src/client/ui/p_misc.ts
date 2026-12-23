/** ภารกิจ แผนที่ เพื่อน ตั้งค่า และวิธีเล่น */
import { SPOTS } from '../../shared/city.ts';
import { CLASSES } from '../../shared/data/classes.ts';
import { GATE_IDS, GATES } from '../../shared/data/gates.ts';
import { type Good, GOODS } from '../../shared/data/items.ts';
import { AURAS } from '../../shared/data/look.ts';
import { DAILY, QUESTS, TITLES } from '../../shared/data/quests.ts';
import { modText } from './page.ts';
import type { ModKey } from '../../shared/data/stats.ts';
import { dailyDone, questHave, titleHave } from '../../shared/hero.ts';
import { DEFAULTS, type Opts } from '../game/game.ts';
import { GateStage } from '../game/stage.ts';
import { h, mmss, num } from './dom.ts';
import { icon } from './icons.ts';
import { drawMap, type Fog, type Pin, SPOT_ICON } from './map.ts';
import { btn, coin, goodIcon, type Page, seg } from './page.ts';

const reward = (gold: number, exp: number, goods?: Partial<Record<string, number>>) => h('div.row.wrap.sm', h('span.row', { style: { gap: '.25rem' } }, coin(), num(gold)), exp > 0 && h('span.gold', `EXP ${num(exp)}`), Object.entries(goods ?? {}).map(([k, n]) => h('span.row', { style: { gap: '.25rem' } }, goodIcon(k as Good), `${GOODS[k as Good].name} ×${n}`)));

export const questPage: Page = {
  title: 'ภารกิจ', icon: 'quest',
  view(c) {
    const H = c.h, st = c.st as { tab?: string }, q = QUESTS[H.quest], n = q ? questHave(H, q) : 0, done = !!q && n >= q.goal.n, D = H.daily, all = dailyDone(H), tab = st.tab ?? 'main';
    const daily = h('div.card', { class: all && !D.done ? 'sel' : '' }, h('div.row', h('b.k.lg.gold', 'วินัยนายเงา'), h('span.mut.sm.grow', 'เริ่มใหม่ทุกเที่ยงคืน'), D.done ? h('span.chip.good', 'รับแล้ววันนี้') : btn('รับรางวัล', () => { c.send({ t: 'daily' }); c.g.sound.play('quest'); }, { c: 'hot sm', off: !all })), h('p.sm.mut', { style: { 'margin-bottom': '.5rem' } }, 'ทำครบทุกข้อ: แต้มสเตตัส +3 กล่องสุ่มเงา 1 พลังฟื้นคืน 1'),
      DAILY.map((d) => { const v = Math.min(d.need, Math.floor(D.n[d.id] ?? 0)); return h('div', { style: { margin: '.35rem 0' } }, h('div.row.sm', h('b.k', { style: { width: '5rem' } }, d.name), h('span.mut.grow', d.desc), h('span.num', { class: v >= d.need ? 'good' : '' }, `${num(v)} / ${num(d.need)} ${d.unit}`)), h('div.meter', { style: { height: '.35rem' } }, h('i', { style: { transform: `scaleX(${v / d.need})` } }))); }));
    const main = q ? h('div.card', { class: done ? 'sel' : '' }, h('small.mut', q.ch), h('h3.gold', { style: { 'font-size': '1.35rem' } }, q.name), h('p', { style: { margin: '.4rem 0' } }, h('b.amb', `${q.who}: `), `“${q.talk}”`), h('div.sep'), h('div.row', h('span.grow', q.text), h('b.num.k', `${num(n)} / ${num(q.goal.n)}`)), h('div.meter', { style: { margin: '.35rem 0 .6rem' } }, h('i', { style: { transform: `scaleX(${n / q.goal.n})` } })), h('div.row', h('div.grow', reward(q.gold, q.exp, q.goods)), btn('รับรางวัล', () => { c.send({ t: 'quest' }); c.g.sound.play('quest'); }, { c: 'hot', off: !done }))) : h('div.card', h('h3.gold', 'จบเรื่องหลักแล้ว'), h('p', 'แสงอีกครึ่งดวงกลับมาแล้ว แต่เกตยังเปิดอยู่ทุกคืน'));
    const titles = h('div', h('p.sm.mut', { style: { 'margin-bottom': '.5rem' } }, 'ใส่ฉายาได้ทีละหนึ่ง ผลของฉายามีเฉพาะตัวที่ใส่'), h('div.two', { style: { gap: '.5rem' } }, TITLES.map((t) => { const own = H.titles.includes(t.id), on = H.title === t.id, v = Math.min(t.need.n, titleHave(H, t)); return h('div.card', { class: `${on ? 'sel' : ''} ${own ? 'tap' : ''}`, style: { opacity: own ? '1' : '.62' }, onclick: () => { if (own && !on) { c.send({ t: 'title', id: t.id }); c.g.sound.play('click'); } } }, h('div.row', h('b.k', { class: own ? 'gold' : '' }, t.name), h('span.grow'), on ? h('small.amb', 'ใส่อยู่') : !own && h('small.num', `${num(v)}/${num(t.need.n)}`)), h('p.sm.mut', t.desc), h('p.sm.amb', [...Object.entries(t.mods).map(([k, x]) => modText(k as ModKey, x!)), ...(t.vs ? [`แรงขึ้น ${t.vs[1]} % ในเกต ${t.vs[0]}`] : [])].join('  ·  '))); })));
    return [seg([['main', 'เรื่องหลักและฝึกประจำวัน'], ['title', `ฉายา ${H.titles.length}/${TITLES.length}`]] as const, tab as 'main', (v) => { st.tab = v; c.draw(); }), h('div', { style: { height: '.8rem' } }), tab === 'title' ? titles : h('div.two', main, daily)];
  },
};

export const mapPage = (fog: Fog): Page => ({
  title: 'แผนที่', icon: 'map', still: true,
  view(c) {
    const cv = h('canvas', { width: 1200, height: 760, style: { width: '100%', height: 'calc(100% - 2.6rem)', display: 'block', 'object-fit': 'contain', background: '#0d0813', 'border-radius': '.4rem', cursor: c.g.hub ? 'pointer' : 'default' } }); c.st.cv = cv; let pins: Pin[] = []; c.st.pins = (p: Pin[]) => { pins = p; };
    const near = (e: MouseEvent) => { const r = cv.getBoundingClientRect(), k = Math.min(r.width / cv.width, r.height / cv.height), x = (e.clientX - r.left - (r.width - cv.width * k) / 2) / k, y = (e.clientY - r.top - (r.height - cv.height * k) / 2) / k; return pins.filter((p) => Math.hypot(p.sx - x, p.sy - y) < 34).sort((a, b) => Math.hypot(a.sx - x, a.sy - y) - Math.hypot(b.sx - x, b.sy - y))[0]; };
    const go = (s: (typeof SPOTS)[number], sure: boolean) => { const f = () => { c.send({ t: 'travel', to: s.id }); c.g.sound.play('portal'); c.close(); }; if (sure) f(); else c.ask(`ไป${s.gate ? `เกต ${s.gate} · ${GATES[s.gate as 'E'].place}` : s.name}เลยไหม`, 'ไปเลย', f); };
    cv.addEventListener('click', (e) => { if (!c.g.hub) return; const p = near(e), s = p && SPOTS.find((q) => q.id === p.id); if (s) go(s, false); });
    cv.addEventListener('mousemove', (e) => { c.st.hot = c.g.hub ? near(e)?.id : undefined; });
    if (!c.g.hub) return [h('p.sm.mut', { style: { height: '2rem' } }, 'เห็นเฉพาะห้องที่ทีมไปถึงแล้ว'), cv];
    const row = (s: (typeof SPOTS)[number]) => { const G = s.gate ? GATES[s.gate as 'E'] : null, i = icon(SPOT_ICON[s.act]!); i.style.color = G?.color ?? 'var(--gold)'; const live = G && c.g.gates.some((q) => q.g === G.id); return h('button.btn.sm', { style: { 'justify-content': 'flex-start', width: '100%' }, onclick: () => go(s, true), onmouseenter: () => { c.st.hot = s.id; }, onmouseleave: () => { c.st.hot = undefined; } }, i, h('span.cut', G ? `${G.id} · ${G.name}` : s.name), live && h('small.amb.end', 'เปิดอยู่')); };
    cv.style.height = '100%'; return h('div', { style: { display: 'grid', 'grid-template-columns': 'minmax(0, 1fr) 14.5rem', gap: '1rem', height: '100%' } }, cv, h('div.scroll.col', { style: { gap: '.28rem' } }, h('p.sm.mut', 'แตะเพื่อเดินทางไปทันที'), h('p.k.gold', 'เกต'), SPOTS.filter((s) => s.act === 'gate').map(row), h('p.k.gold', { style: { 'margin-top': '.4rem' } }, 'ในเมือง'), SPOTS.filter((s) => !['gate', 'boat', 'train'].includes(s.act)).map(row)));
  },
  tick(c) {
    const cv = c.st.cv as HTMLCanvasElement | undefined, S = c.g.stage; if (!cv || !S) return; const T = performance.now(); if (T - ((c.st.at as number) ?? 0) < 120) return; c.st.at = T; const r = cv.getBoundingClientRect(), dpr = Math.min(2, devicePixelRatio || 1), W = Math.max(300, Math.round(r.width * dpr)), H = Math.max(200, Math.round(r.height * dpr)); if (cv.width !== W || cv.height !== H) { cv.width = W; cv.height = H; }
    let x = 0, z = 0, k = Math.min(W / 420, H / 372); if (S instanceof GateStage) { const [a, b, d, e] = S.dun.box; x = (a + d) / 2; z = (b + e) / 2; k = Math.min(W / (d - a + 24), H / (e - b + 24)); } else if (S.kind === 'duel') k = H / 56;
    fog.update(c.g); (c.st.pins as (p: Pin[]) => void)(drawMap(cv.getContext('2d')!, W, H, c.g, fog, { x, z, k, rot: S.kind === 'hub' ? 0 : Math.PI, full: true, hot: c.st.hot as string }));
  },
});

export const friendPage: Page = {
  title: 'เพื่อนนายเงา', icon: 'friends',
  view(c) {
    const g = c.g, where = (z: string) => { if (!z) return ''; if (z === 'hub') return 'อยู่ในพระนคร'; const q = g.gates.find((x) => x.z === z); return q ? `ในเกต ${q.g} เลเวล ${q.lv}` : z[0] === 'd' ? 'บนลานประลอง' : 'ในเกต'; }, l = g.peers.slice().sort((a, b) => Number(b.online) - Number(a.online) || b.level - a.level);
    return h('div.col', h('p.mut.sm', `ห้องนี้มี ${l.length} จาก 7 คน เพื่อนใหม่เข้าได้ด้วยลิงก์เดียวกันกับรหัสห้อง`), l.map((p) => { const C = CLASSES[p.cls], gate = g.gates.find((x) => x.z === p.zone), T = TITLES.find((t) => t.id === p.title); return h('div.card.row', { style: { opacity: p.online ? '1' : '.55', '--a': AURAS[p.look.aura]!.hex } }, h('div.mate', { style: { display: 'block' } }, h('div.em', icon(C.skills.ult.icon))), h('div.grow', h('div.row', h('b.k', { style: { color: AURAS[p.look.aura]!.soft } }, p.name), p.id === g.id && h('small.amb', 'คุณ'), h('small.gold', T?.name ?? '')), h('p.sm.mut', `เลเวล ${p.level} · ${C.paths.find((q) => q.id === p.path)?.name ?? C.name} · ตรา ${p.rank}`)), h('span.sm', { class: p.online ? 'good' : 'mut' }, p.online ? where(p.zone) : 'ออฟไลน์'), gate && p.id !== g.id && g.hub && btn('ตามไป', () => { c.send({ t: 'join', z: gate.z }); c.close(); }, { c: 'hot sm' }), p.id !== g.id && !p.online && btn('ช่วยตั้ง PIN ใหม่', () => c.ask(`ให้ ${p.name} ตั้ง PIN ใหม่ได้ใน 10 นาที (ใช้เมื่อเพื่อนลืม PIN)`, 'อนุญาต', () => c.send({ t: 'repin', id: p.id })), { c: 'sm' })); }),
      h('div.sep'), h('p.k.gold', 'สถิติของคุณ'), h('div.two', h('div.dv', ([['ล้มเจ้าเกต', c.h.tally.boss], ['ฉลุเงาสำเร็จ', c.h.tally.carve], ['หลบสมบูรณ์แบบ', c.h.tally.perfect], ['ประลองชนะ', `${c.h.tally.duelWin}/${c.h.tally.duel}`]] as [string, number | string][]).map(([a, b]) => [h('span.mut', a), h('b.num', typeof b === 'number' ? num(b) : b)])), h('div.dv', GATE_IDS.filter((k) => c.h.clears[k]).map((k) => [h('span.mut', `เกต ${k} ปิด ${c.h.clears[k]} ครั้ง`), h('b.num', `เร็วสุด ${mmss(c.h.best[k] ?? 0)}`)]), !Object.keys(c.h.clears).length && h('span.mut', 'ยังไม่เคยปิดเกต'))));
  },
};

export const gearPage: Page = {
  title: 'ตั้งค่า', icon: 'gear', still: true,
  view(c) {
    const g = c.g, o = { ...g.opts }, put = (p: Partial<Opts>, redraw = true) => { Object.assign(o, p); g.apply({ ...o }); localStorage.setItem('ngao.opts', JSON.stringify(o)); if (redraw) c.draw(); };
    const slide = (t: string, k: 'all' | 'sfx' | 'mus' | 'sens' | 'shake' | 'dist', a: number, b: number, s: (v: number) => string) => { const out = h('b.num', { style: { width: '4rem', 'text-align': 'right' } }, s(o[k])); return h('div.opt', { style: { 'grid-template-columns': '11rem 1fr auto' } }, h('span', t), h('input', { type: 'range', min: a, max: b, step: (b - a) / 40, value: o[k], oninput: (e: Event) => { const v = Number((e.target as HTMLInputElement).value); out.textContent = s(v); put({ [k]: v }, false); } }), out); }, P = (v: number) => `${Math.round(v * 100)} %`, yes = (t: string, k: 'invert' | 'theatre' | 'numbers', d = '') => h('div.row', h('span.grow', t, d && h('small.mut', `  ${d}`)), seg([[1, 'เปิด'], [0, 'ปิด']] as const, o[k] ? 1 : 0, (v) => put({ [k]: v === 1 })));
    const gate = g.zone?.k !== 'hub';
    return h('div.two', h('div.col', h('p.k.gold', 'ภาพ'), h('div.row.wrap', h('span.grow', 'คุณภาพ'), seg([['auto', 'อัตโนมัติ'], ['low', 'เบา'], ['mid', 'กลาง'], ['high', 'สวย']] as const, o.tier, (v) => put({ tier: v }))), h('div.row.wrap', h('span.grow', 'เฟรมเรต', h('small.mut', o.free ? '  วาดเกินที่จอแสดงได้ กดไวขึ้นนิดหน่อย เครื่องร้อนขึ้น' : g.view.pace.hz > 48 ? `  จอนี้ ${Math.round(g.view.pace.hz)} Hz` : '')), seg([[0, 'ตามจอ'], [1, 'ไม่จำกัด']] as const, o.free ? 1 : 0, (v) => put({ free: v === 1 }))), h('div.row.wrap', h('span.grow', 'ความละเอียด', h('small.mut', o.sharp ? '  ภาพคมสุด เฟรมเรตอาจตก' : `  ลดเองเมื่อเฟรมเรตไม่ถึง ตอนนี้ ${Math.round(g.view.pace.scale * 100)} %`)), seg([[0, 'อัตโนมัติ'], [1, 'เต็มเสมอ']] as const, o.sharp ? 1 : 0, (v) => put({ sharp: v === 1 }))), slide('กล้องสั่น', 'shake', 0, 1.4, P), slide('ระยะกล้อง', 'dist', 3.2, 9.5, (v) => `${v.toFixed(1)} ม.`), yes('จังหวะโรงหนังเงา', 'theatre', 'ภาพเปลี่ยนเป็นหนังใหญ่แวบหนึ่งตอนท่าใหญ่'), yes('ตัวเลขความเสียหาย', 'numbers'), h('div.row', h('span.grow', 'เต็มจอ'), btn(document.fullscreenElement ? 'ออกจากเต็มจอ' : 'เปิดเต็มจอ', () => { void (document.fullscreenElement ? document.exitFullscreen() : document.documentElement.requestFullscreen?.())?.then(() => c.draw()).catch(() => {}); }, { c: 'sm' })), h('p.k.gold', { style: { 'margin-top': '.6rem' } }, 'เสียง'), slide('ทั้งหมด', 'all', 0, 1, P), slide('เอฟเฟกต์', 'sfx', 0, 1, P), slide('ดนตรี', 'mus', 0, 1, P)),
      h('div.col', h('p.k.gold', 'บังคับ'), slide('ความไวกล้อง', 'sens', 0.3, 2.5, (v) => `${v.toFixed(2)}×`), yes('กลับแกนตั้ง', 'invert'), btn([icon('help'), 'ดูปุ่มทั้งหมด'], () => c.open('help')), btn('คืนค่าตั้งต้นทั้งหมด', () => put({ ...DEFAULTS })), h('p.k.gold', { style: { 'margin-top': '.6rem' } }, 'เกม'), gate && btn([icon('door'), g.zone?.k === 'duel' ? 'ออกจากลาน' : 'ออกจากเกตกลับพระนคร'], () => c.ask(g.zone?.k === 'gate' ? 'ออกจากเกตตอนนี้ ของที่ได้แล้วไม่หาย' : 'ออกจากลานประลอง', 'ออก', () => { c.send({ t: 'leave' }); c.close(); }, true), { c: 'bad' }), btn('ออกจากระบบ', () => c.ask('ออกจากระบบในเครื่องนี้ ครั้งหน้าต้องใส่รหัสห้องและ PIN', 'ออกจากระบบ', () => { localStorage.removeItem('ngao.who'); location.reload(); }, true)),
        btn('ลบตัวละครนี้', () => { const i = h('input', { placeholder: c.h.name }); c.ask(h('div.col', h('p', 'ลบตัวละคร คณะเงา และของทั้งหมด กู้คืนไม่ได้ พิมพ์ชื่อตัวละครเพื่อยืนยัน'), i), 'ลบถาวร', () => c.send({ t: 'erase', name: i.value }), true); }, { c: 'bad sm' })));
  },
};

const PC: [string, string][] = [['W A S D', 'เดิน (วิ่งนาน ๆ นอกการต่อสู้จะเร็วขึ้นเอง)'], ['เมาส์', 'หันกล้อง  ·  ล้อเมาส์ปรับระยะ'], ['คลิกซ้าย', 'ตีต่อเนื่อง 4 จังหวะ กดค้างได้'], ['1 2 3 4', 'สกิล'], ['Q', 'ไม้ตาย (เกจเต็ม 100)'], ['Space / คลิกขวา', 'ม้วนหลบ'], ['F', 'ใช้ คุย ฉลุเงา เปิดหีบ ดึงขวัญเพื่อน'], ['Tab', 'ล็อกเป้า'], ['V', 'สลับที่กับเงา'], ['R ค้าง', 'วงล้อสั่งคณะเงา'], ['G', 'ม่านหนังใหญ่ (เลเวล 50)'], ['Z / X', 'ชาเลือด / ชามานา'], ['T ค้าง', 'ท่าทาง'], ['Enter', 'แชต'], ['C K B N', 'สถานะ สกิล กระเป๋า คณะเงา'], ['M J O H', 'แผนที่ ภารกิจ เพื่อน วิธีเล่น']];
const TOUCH: [string[], string][] = [[['attack'], 'ตี กดค้างได้ ลากออกเพื่อหันกล้อง'], [['fist'], 'สกิล 4 ปุ่มรอบปุ่มตี ปุ่มขอบหนาคือไม้ตาย (เกจเต็ม 100)'], [['dodge'], 'ม้วนหลบ'], [['target'], 'ล็อกเป้า'], [['swap'], 'สลับที่กับเงา'], [['follow'], 'สั่งคณะเงา แตะแล้วเลือกคำสั่ง'], [['domain'], 'ม่านหนังใหญ่ (เลเวล 50)'], [['potion'], 'ชาเลือด (แดง) ชามานา (ฟ้า)'], [['chat', 'emote'], 'แชต และท่าทาง']];
export const helpPage: Page = {
  title: 'วิธีเล่น', icon: 'help', still: true,
  view(c) {
    const tip = (t: string, d: string) => h('div.card', h('b.k.gold', t), h('p.sm', d));
    return h('div.two', h('div', c.g.input.touch ? h('div.card', h('b.k.gold', 'จอสัมผัส'), h('p.sm', 'ครึ่งซ้าย: แตะแล้วลากเพื่อเดิน'), h('p.sm', 'ครึ่งขวา: ลากเพื่อหันกล้อง'), h('table.keys', TOUCH.map(([i, t]) => h('tr', h('td', i.map((q) => icon(q))), h('td', t))))) : h('table', PC.map(([k, t]) => h('tr', h('td', { style: { width: '9rem' } }, h('b.amb.k', k)), h('td', { style: { 'text-align': 'left' } }, t))))),
      h('div.col', tip('สีบานเย็นคืออันตราย', 'พื้นลายสีบานเย็นบอกว่าท่าศัตรูจะลงตรงไหน เมื่อสีเต็มวงคือจังหวะที่โดน ม้วนหลบพอดีจังหวะได้หลบสมบูรณ์แบบ คืนแรงม้วนและตีแรงขึ้น'), tip('ฉลุเงา', 'ศัตรูที่ล้มบางตัวทิ้งเงาไว้ เดินเข้าไปใกล้แล้วกดปุ่มที่ขึ้นมา จากนั้นกดอีกครั้งตอนวงแหวนหดมาทับเส้นทอง ตรงเป๊ะได้โอกาสสูงสุด'), tip('ทำให้เสียหลัก', 'ท่าหนักสะสมแรงเสียหลัก ศัตรูที่เสียหลักรับดาเมจมากขึ้น'), tip('เกราะเจ้าเกต', 'เมื่อเจ้าเกตตั้งเกราะ เงาจะกระจายไปยึดจุดกลไกเอง คุณช่วยยืนจุดที่เหลือให้ครบพร้อมกัน'), tip('อัปสเตตัส', 'เลเวลขึ้นหนึ่งครั้งได้ 5 แต้ม เปิดหน้าสถานะแล้วแบ่งเอง ถึง 30 60 100 150 220 ได้ความสามารถพิเศษ')));
  },
};
