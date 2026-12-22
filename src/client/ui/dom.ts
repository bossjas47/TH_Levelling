/** ตัวช่วยสร้างหน้าจอแบบไม่พึ่งเฟรมเวิร์ก */
export type Kid = Node | string | number | false | null | undefined | Kid[];
type Props = Record<string, unknown>;
type Tags = HTMLElementTagNameMap;
/** h('div.a.b', {onclick}, ลูก...)  ใส่ลูกตัวแรกแทน props ได้ */
export function h<K extends keyof Tags>(tag: K | `${K}.${string}`, props?: Props | Kid, ...kids: Kid[]): Tags[K] {
  const [n, ...c] = (tag as string).split('.'), e = document.createElement(n!) as Tags[K]; if (c.length) e.className = c.join(' ');
  if (props && typeof props === 'object' && !(props instanceof Node) && !Array.isArray(props)) {
    for (const [k, v] of Object.entries(props)) {
      if (v === undefined || v === null || v === false) continue;
      if (k.startsWith('on') && typeof v === 'function') e.addEventListener(k.slice(2), v as EventListener);
      else if (k === 'style' && typeof v === 'object') for (const [a, b] of Object.entries(v as Record<string, string>)) e.style.setProperty(a, String(b));
      else if (k === 'class') e.className += ` ${v}`; else if (k === 'html') e.innerHTML = String(v);
      else if (k in e && !k.startsWith('aria') && k !== 'list') (e as unknown as Props)[k] = v; else e.setAttribute(k, v === true ? '' : String(v));
    }
  } else if (props !== undefined) kids.unshift(props as Kid);
  add(e, kids); return e;
}
export function add(e: Node, kids: Kid[]) { for (const k of kids) { if (k === null || k === undefined || k === false) continue; if (Array.isArray(k)) add(e, k); else e.appendChild(k instanceof Node ? k : document.createTextNode(String(k))); } }
export function fill(e: Element, ...kids: Kid[]) { e.replaceChildren(); add(e, kids); return e; }
/** เปลี่ยนข้อความเฉพาะเมื่อค่าเปลี่ยน */
export function text(e: Element, s: string | number) { const v = String(s); if (e.textContent !== v) e.textContent = v; }
export function cls(e: Element, c: string, on: boolean) { if (e.classList.contains(c) !== on) e.classList.toggle(c, on); }
const memo = new WeakMap<HTMLElement, Record<string, string>>();
export function css(e: HTMLElement, k: string, v: string) { let m = memo.get(e); if (!m) { m = {}; memo.set(e, m); } if (m[k] !== v) { m[k] = v; e.style.setProperty(k, v); } }

export const num = (n: number) => Math.round(n).toLocaleString('en');
export const short = (n: number) => (n >= 1e6 ? `${(n / 1e6).toFixed(n >= 1e7 ? 0 : 1)}ล.` : n >= 1e5 ? `${Math.round(n / 1000)}k` : num(n));
export const mmss = (s: number) => `${Math.floor(s / 60)}:${String(Math.floor(s % 60)).padStart(2, '0')}`;
export const pct = (n: number, d = 0) => `${(n * 100).toFixed(d)} %`;
export const store = {
  get<T>(k: string, d: T): T { try { const v = localStorage.getItem(`ngao.${k}`); return v === null ? d : (JSON.parse(v) as T); } catch { return d; } },
  set(k: string, v: unknown) { try { localStorage.setItem(`ngao.${k}`, JSON.stringify(v)); } catch { /* โหมดส่วนตัว */ } },
};
