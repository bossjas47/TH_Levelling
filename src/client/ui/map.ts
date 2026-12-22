/** แผนที่: พระนครวาดครั้งเดียวเก็บไว้ ส่วนในเกตวาดเฉพาะห้องที่ไปถึงแล้ว */
import { buildCity, CANAL, HALF, LAKE, PLAZAS, type Pt, RIVER, ROADS, SPOTS } from '../../shared/city.ts';
import { AURAS } from '../../shared/data/look.ts';
import { GATES } from '../../shared/data/gates.ts';
import type { GateId } from '../../shared/data/mobs.ts';
import type { Dungeon } from '../../shared/dungeon.ts';
import type { Game } from '../game/game.ts';
import { GateStage } from '../game/stage.ts';
import { icon } from './icons.ts';

const S = 3;
const pics = new Map<string, HTMLImageElement>();
/** ไอคอนเดียวกับปุ่ม ใช้วาดบนแคนวาส */
export function pic(name: string, color: string): HTMLImageElement {
  const k = name + color; let i = pics.get(k); if (i) return i; const s = icon(name); s.setAttribute('width', '64'); s.setAttribute('height', '64'); s.setAttribute('style', `color:${color};--cut:#120b1a`); s.setAttribute('xmlns', 'http://www.w3.org/2000/svg');
  i = new Image(); i.src = `data:image/svg+xml,${encodeURIComponent(new XMLSerializer().serializeToString(s))}`; pics.set(k, i); return i;
}
export const SPOT_ICON: Record<string, string> = { quest: 'quest', army: 'army', forge: 'anvil', tea: 'tea', trader: 'coin', duel: 'duel', mirror: 'mirror', gate: 'door', boat: 'boat', train: 'train', dummy: 'target' };

let city: HTMLCanvasElement | null = null;
function cityMap(): HTMLCanvasElement {
  if (city) return city; const c = document.createElement('canvas'); c.width = c.height = HALF * 2 * S; const g = c.getContext('2d')!, X = (x: number) => (x + HALF) * S, Y = (y: number) => (HALF - y) * S;
  g.fillStyle = '#1b1322'; g.fillRect(0, 0, c.width, c.height); g.lineCap = g.lineJoin = 'round';
  const line = (l: Pt[], w: number, col: string, dash: number[] = []) => { g.strokeStyle = col; g.lineWidth = w * S; g.setLineDash(dash); g.beginPath(); l.forEach(([x, y], i) => (i ? g.lineTo(X(x), Y(y)) : g.moveTo(X(x), Y(y)))); g.stroke(); g.setLineDash([]); };
  for (const p of PLAZAS) { g.fillStyle = p.kind === 'grass' ? '#23301f' : p.kind === 'market' ? '#3a2a24' : '#33293a'; g.beginPath(); g.arc(X(p.x), Y(p.y), p.r * S, 0, 7); g.fill(); }
  for (const r of ROADS) if (r.kind !== 'road') line(r.pts, r.half * 2, r.kind === 'path' ? '#352a2c' : '#3a3040'); for (const r of ROADS) if (r.kind === 'road') line(r.pts, r.half * 2 + 1.4, '#5a4a4a'); for (const r of ROADS) if (r.kind === 'road') line(r.pts, r.half * 2, '#463b4c');
  line(RIVER.pts, RIVER.half * 2 + 3, '#5d4a34'); line(RIVER.pts, RIVER.half * 2, '#12304a'); line(CANAL.pts, CANAL.half * 2 + 2, '#4b3d30'); line(CANAL.pts, CANAL.half * 2, '#12304a'); g.fillStyle = '#12304a'; g.beginPath(); g.arc(X(LAKE.x), Y(LAKE.y), LAKE.r * S, 0, 7); g.fill();
  for (const o of buildCity().col.solids) { const big = o.hx !== undefined ? o.hx * o.hz! : o.r * o.r; if (big < 1.2) continue; g.fillStyle = big > 70 ? '#6b5338' : '#4e3f43'; g.save(); g.translate((o.x + HALF) * S, (o.z + HALF) * S); if (o.hx !== undefined) { g.rotate(-(o.yaw ?? 0)); g.fillRect(-o.hx * S, -o.hz! * S, o.hx * 2 * S, o.hz! * 2 * S); } else { g.beginPath(); g.arc(0, 0, o.r * S, 0, 7); g.fill(); } g.restore(); }
  return (city = c);
}

/** ห้องที่เคยเห็นในเกตนี้ */
export class Fog {
  private id = ''; readonly seen = new Set<number>(); ver = 0;
  update(g: Game) {
    const z = g.zone, st = g.stage; if (!(st instanceof GateStage) || !z) return; if (z.id !== this.id) { this.id = z.id; this.seen.clear(); this.ver++; }
    const add = (r: number) => { if (r >= 0 && !this.seen.has(r)) { this.seen.add(r); this.ver++; } }; add(0); st.state.forEach((s, i) => { if (s) add(i); }); if (g.me) add(st.dun.roomAt(g.me.x, g.me.z)); for (const m of g.mates.values()) add(st.dun.roomAt(m.x, m.z));
  }
  /** ห้องติดกันที่รู้ว่ามีแต่ยังไม่เข้า */
  near(d: Dungeon) { const o = new Set<number>(); for (const q of d.doors) { const [a, b] = q.rooms; if (this.seen.has(a) !== this.seen.has(b)) o.add(this.seen.has(a) ? b : a); } return o; }
}

export interface MapOpt { /** กึ่งกลาง (เมตร) */ x: number; z: number; /** พิกเซลต่อเมตร */ k: number; rot: number; full?: boolean; hot?: string }
/** จุดที่กดได้บนแผนที่ใหญ่ */
export interface Pin { id: string; sx: number; sy: number }

export function drawMap(c: CanvasRenderingContext2D, W: number, H: number, g: Game, fog: Fog, o: MapOpt): Pin[] {
  const pins: Pin[] = [], st = g.stage, me = g.me; if (!st || !me) return pins; const co = Math.cos(o.rot), si = Math.sin(o.rot), P = (x: number, z: number): [number, number] => { const dx = (x - o.x) * o.k, dz = (z - o.z) * o.k; return [W / 2 + dx * co - dz * si, H / 2 + dx * si + dz * co]; };
  c.clearRect(0, 0, W, H); c.save(); c.translate(W / 2, H / 2); c.rotate(o.rot); c.scale(o.k, o.k); c.translate(-o.x, -o.z);
  const u = Math.min(W, H) / 170, px = (n: number) => (n * (o.full ? Math.min(1.5, Math.max(1, Math.min(W, H) / 520)) : u));
  if (st.kind === 'hub') { c.imageSmoothingEnabled = true; c.drawImage(cityMap(), -HALF, -HALF, HALF * 2, HALF * 2); }
  else if (st instanceof GateStage) {
    const D = st.dun, near = fog.near(D);
    for (let i = 0; i + 1 < D.doors.length; i += 2) { const a = D.doors[i]!, b = D.doors[i + 1]!, [p, q] = a.rooms; if (!fog.seen.has(p) && !fog.seen.has(q)) continue; c.strokeStyle = '#3a2b30'; c.lineWidth = 7.4; c.lineCap = 'butt'; c.beginPath(); c.moveTo(a.x, a.z); c.lineTo(b.x, b.z); c.stroke(); }
    for (const r of D.rooms) {
      const seen = fog.seen.has(r.id), s = st.state[r.id]; if (!seen && !near.has(r.id)) continue; c.globalAlpha = seen ? 1 : 0.45; c.fillStyle = s === 1 ? '#5a2030' : r.kind === 'rest' ? '#1f4a40' : r.kind === 'chest' ? '#5a4420' : seen ? '#4a3742' : '#2a2030'; c.strokeStyle = s === 1 ? '#ff5a5a' : seen ? '#d9b26a' : '#6b5a4a'; c.lineWidth = 0.8;
      c.beginPath(); if (r.kind === 'boss') c.arc(D.arena.x, D.arena.z, 28, 0, 7); else c.rect(r.x - r.w * 2, r.z - r.h * 2, r.w * 4, r.h * 4); c.fill(); c.stroke();
    }
    c.globalAlpha = 1;
  } else { c.fillStyle = '#3d2c38'; c.strokeStyle = '#d9b26a'; c.lineWidth = 0.6; c.beginPath(); c.arc(0, 0, 21, 0, 7); c.fill(); c.stroke(); }
  c.restore();
  const put = (n: string, col: string, x: number, z: number, s: number, clampTo = 0): [number, number] => { let [a, b] = P(x, z); if (clampTo) { const dx = a - W / 2, dy = b - H / 2, d = Math.hypot(dx, dy); if (d > clampTo) { a = W / 2 + (dx / d) * clampTo; b = H / 2 + (dy / d) * clampTo; } } const i = pic(n, col), q = px(s); if (i.complete) c.drawImage(i, a - q / 2, b - q / 2, q, q); return [a, b]; };
  const label = (t: string, a: number, b: number, col = '#f6ecdb') => { c.font = `500 ${px(13)}px Kanit`; c.textAlign = 'center'; c.lineWidth = px(3.4); c.strokeStyle = 'rgba(8,5,14,.9)'; c.strokeText(t, a, b); c.fillStyle = col; c.fillText(t, a, b); };
  if (st.kind === 'hub') for (const s of SPOTS) {
    if (s.act === 'dummy' && !o.full) continue; const G = s.gate ? GATES[s.gate as GateId] : null, live = G && g.gates.some((q) => q.g === G.id), rim = !o.full && G ? Math.min(W, H) / 2 - px(9) : 0, [a, b] = P(s.x, s.z);
    if (G) { const [x, y] = put('door', G.color, s.x, s.z, live ? 27 : 21, rim); c.font = `700 ${px(12)}px Kanit`; c.textAlign = 'center'; c.lineWidth = px(3); c.strokeStyle = '#0a0711'; c.strokeText(G.id, x, y + px(4)); c.fillStyle = '#fff'; c.fillText(G.id, x, y + px(4)); } else put(SPOT_ICON[s.act]!, s.id === o.hot ? '#ffffff' : '#ffcf7a', s.x, s.z, o.full ? 24 : 18);
    if (o.full) { if (G || s.act === 'boat' || s.act === 'train' || s.id === o.hot) label(G ? `${G.name}` : s.name, a, b + px(25), G ? G.color : '#f6ecdb'); pins.push({ id: s.id, sx: a, sy: b }); }
  }
  if (st instanceof GateStage) {
    const D = st.dun, near = fog.near(D); for (const r of D.rooms) { const seen = fog.seen.has(r.id); if (r.kind === 'boss' && (seen || near.has(r.id))) put('skull', '#ff7568', D.arena.x, D.arena.z, 24); if (!seen) continue; if (r.kind === 'elite' && st.state[r.id] !== 2) put('skull', '#ffcf7a', r.x, r.z, 17); }
    if (fog.seen.has(D.rooms.find((r) => r.kind === 'rest')?.id ?? -9)) put('sun', '#7dffce', D.shrine.x, D.shrine.z, 18); D.chests.forEach((q, i) => { if (fog.seen.has(q.room) && !g.opened.has(i)) put('box', '#ffd24a', q.x, q.z, 17); }); if (st.exitOn) put('door', D.gate ? GATES[D.gate].color : '#fff', st.exit.position.x, st.exit.position.z, 24);
    if (o.k > 0.6) for (const q of g.corpses.values()) if (q.left > 0) put('chisel', '#ffb03a', q.x, q.z, q.tier ? 18 : 13);
  }
  if (st.kind !== 'hub') { for (const q of g.units.map.values()) { if (!q.alive) continue; const [a, b] = P(q.x, q.z), foe = q.tm !== me.team; if (!foe && q.own !== g.id && !o.full) continue; c.fillStyle = foe ? (q.boss ? '#ff2e88' : '#ff5a5a') : AURAS[g.peer(q.own)?.look.aura ?? 0]!.hex; c.globalAlpha = foe ? 1 : 0.6; c.beginPath(); c.arc(a, b, px(foe ? (q.boss ? 6 : q.def.tier ? 4.4 : 3) : 2.2), 0, 7); c.fill(); c.globalAlpha = 1; } }
  const arrow = (x: number, z: number, yaw: number, col: string, s: number, name?: string) => { const [a, b] = P(x, z); c.save(); c.translate(a, b); c.rotate(o.rot + Math.PI - yaw); c.fillStyle = col; c.strokeStyle = '#0a0711'; c.lineWidth = px(1.6); c.beginPath(); c.moveTo(0, -px(s)); c.lineTo(px(s * 0.72), px(s * 0.8)); c.lineTo(0, px(s * 0.4)); c.lineTo(-px(s * 0.72), px(s * 0.8)); c.closePath(); c.fill(); c.stroke(); c.restore(); if (name && o.full) label(name, a, b - px(12), col); };
  for (const m of g.mates.values()) { const q = g.peer(m.id); if (q) arrow(m.x, m.z, m.a?.yaw ?? 0, m.down ? '#8a7f8f' : AURAS[q.look.aura]!.hex, 7, q.name); }
  arrow(me.x, me.z, me.yaw, '#ffffff', 9, o.full ? 'คุณ' : undefined);
  return pins;
}
