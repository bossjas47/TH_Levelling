/** แผงแต่งตัว ใช้ทั้งตอนสร้างตัวละครและหน้ากระจกในเมือง */
import { ACC_NAMES, AURAS, BACK_NAMES, BANG_NAMES, BODY_NAMES, BROW_NAMES, CLOTH_NAMES, CLOTHS, EYE_NAMES, EYES, HAIRS, type Look, lookLimit, MARK_NAMES, MOUTH_NAMES, SKINS } from '../../shared/data/look.ts';
import { h, type Kid } from './dom.ts';

const NAMES: Partial<Record<keyof Look, string[]>> = { body: BODY_NAMES, eye: EYE_NAMES, brow: BROW_NAMES, mouth: MOUTH_NAMES, mark: MARK_NAMES, bang: BANG_NAMES, back: BACK_NAMES, acc: ACC_NAMES };
const COLORS: Partial<Record<keyof Look, string[]>> = { skin: SKINS.map((s) => s[0]), eyeColor: EYES, hair: HAIRS.map((s) => s[0]), tip: HAIRS.map((s) => s[0]), main: CLOTHS.map((s) => s[0]), sub: CLOTHS.map((s) => s[0]), aura: AURAS.map((a) => a.hex) };
export const LOOK_TABS: { id: string; name: string; rows: [keyof Look, string][] }[] = [
  { id: 'body', name: 'รูปร่าง', rows: [['body', 'ทรงร่าง'], ['skin', 'สีผิว'], ['mark', 'รอยบนหน้า'], ['acc', 'เครื่องประดับ']] },
  { id: 'face', name: 'ใบหน้า', rows: [['eye', 'ทรงตา'], ['eyeColor', 'สีตา'], ['brow', 'คิ้ว'], ['mouth', 'ปาก']] },
  { id: 'hair', name: 'ผม', rows: [['bang', 'หน้าม้า'], ['back', 'ผมหลัง'], ['hair', 'สีผม'], ['tip', 'สีปลายผม']] },
  { id: 'cloth', name: 'ชุดและแสง', rows: [['main', 'สีชุดหลัก'], ['sub', 'สีชุดรอง'], ['aura', 'แสงประจำตัว']] },
];
/** แถวตัวเลือกของแท็บหนึ่ง  used = แสงที่เพื่อนใช้แล้ว */
export function lookRows(tab: string, L: Look, set: (k: keyof Look, v: number) => void, used: number[] = []): Kid {
  return (LOOK_TABS.find((t) => t.id === tab) ?? LOOK_TABS[0]!).rows.map(([k, t]) => {
    const n = lookLimit(k), C = COLORS[k], v = L[k];
    if (C) return h('div.opt', h('span', t), h('div.pick', C.map((c, i) => h('button.sw', { class: i === v ? 'on' : '', title: k === 'aura' ? `${AURAS[i]!.name}${used.includes(i) ? ' (เพื่อนใช้อยู่)' : ''}` : k === 'main' || k === 'sub' ? CLOTH_NAMES[i]! : '', style: { background: c, opacity: k === 'aura' && used.includes(i) && i !== v ? '.35' : '1' }, onclick: () => set(k, i) }))));
    return h('div.opt', h('span', t), h('div.nav', h('button', { onclick: () => set(k, (v + n - 1) % n) }, '◀'), h('span', NAMES[k]?.[v] ?? String(v + 1)), h('button', { onclick: () => set(k, (v + 1) % n) }, '▶')));
  });
}
