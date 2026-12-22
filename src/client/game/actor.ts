/** ร่างของผู้เล่นหนึ่งคน (ทั้งเราและเพื่อน): ท่าทาง อาวุธ รอยคม ออร่า และสถานะ */
import * as THREE from 'three';
import type { ActSlot, ClassId } from '../../shared/data/classes.ts';
import { CLASSES } from '../../shared/data/classes.ts';
import { AURAS, type Look } from '../../shared/data/look.ts';
import { PLAYER_META } from '../../shared/data/mobs.ts';
import { actMeta, hitAt } from '../../shared/hero.ts';
import { MV } from '../../shared/net.ts';
import type { Shape } from '../../shared/shapes.ts';
import { COL, type Fx, hex, rnd, type Token } from '../fx/fx.ts';
import { castFx } from '../fx/skills.ts';
import { type Shot, Ribbon } from '../fx/solids.ts';
import { Avatar, type PlayerKit } from '../gfx/avatar.ts';

export interface Playing { a: ActSlot; el: number; sp: number; dur: number; cancel: number; tok: Token; move?: [number, number, number]; p?: [number, number] }
export interface CastOpt { p?: [number, number]; skip?: number; reach: (x: number, z: number, yaw: number, max: number) => number; onShot?: (s: Shot, hit: number) => void; foes?: (r: number) => { x: number; y: number; z: number; h: number }[]; shapes?: (i: number) => Shape | undefined; /** ท่าของเราเอง */ mine?: boolean }

const v = new THREE.Vector3(), a0 = new THREE.Vector3(), b0 = new THREE.Vector3();
/** หาแกนใบอาวุธในพิกัดของกระดูก: ทิศที่ยาวใกล้เคียงกับปลายใบที่บันทึกไว้ */
function bladeAxis(av: Avatar, bone: string, tip: number): THREE.Vector3 {
  const w = [...av.kit.parts].find(([n]) => n.startsWith('weapon'))?.[1], out = new THREE.Vector3(0, 1, 0);
  if (!w) return out;
  const bi = w.skeleton.bones.findIndex((b) => b.name === bone), inv = w.skeleton.boneInverses[bi], p = w.geometry.getAttribute('position'), si = w.geometry.getAttribute('skinIndex'), sw = w.geometry.getAttribute('skinWeight');
  if (!inv) return out;
  const hi = new THREE.Vector3(-9, -9, -9), lo = new THREE.Vector3(9, 9, 9);
  for (let i = 0; i < p.count; i++) { let k = -1, m = 0; for (let j = 0; j < 4; j++) if (sw.getComponent(i, j) > m) { m = sw.getComponent(i, j); k = si.getComponent(i, j); } if (k !== bi) continue; v.fromBufferAttribute(p, i).applyMatrix4(inv); hi.max(v); lo.min(v); }
  let best = 9; for (const [x, y, z, e] of [[1, 0, 0, hi.x], [-1, 0, 0, -lo.x], [0, 1, 0, hi.y], [0, -1, 0, -lo.y], [0, 0, 1, hi.z], [0, 0, -1, -lo.z]] as const) { const d = Math.abs(e - tip); if (d < best) { best = d; out.set(x, y, z); } }
  return out;
}

export class Actor {
  readonly av: Avatar; readonly cls: ClassId;
  x = 0; y = 0; z = 0; yaw = 0; /** ความสูงจากพื้น (กระโดด/ลอย) */ hop = 0;
  mv: number = MV.idle; speed = 0; hp = 1; down = false;
  act: Playing | null = null; rollT = 0; hurtT = 0; emoteT = 0; emote = '';
  /** ในเมืองซ่อนอาวุธ */ combat = true; private shown = 1;
  readonly buffs = new Map<string, number>();
  readonly glow = new THREE.Color();
  private ribs: { r: Ribbon; b: THREE.Bone; from: THREE.Vector3; to: THREE.Vector3 }[] = [];
  private step = 0; private emit = 0; private t = 0;
  constructor(readonly id: number, kit: PlayerKit, look: Look, private fx: Fx, readonly root: THREE.Object3D, o: { outline?: boolean; face?: number } = {}) {
    this.cls = kit.id as ClassId; this.av = new Avatar(kit, look, o); root.add(this.av.group); this.paint(look);
    const tr = PLAYER_META[kit.id]?.trail ?? {};
    for (const [s, r] of [['R', tr.R], ['L', tr.L]] as const) {
      const b = this.av.bone(`prop${s}`); if (!r || !b) continue; const ax = bladeAxis(this.av, `prop${s}`, r[1]), q = new Ribbon(this.glow); root.add(q.mesh);
      this.ribs.push({ r: q, b, from: ax.clone().multiplyScalar(r[0]), to: ax.clone().multiplyScalar(r[1]) });
    }
    this.av.play('idle', { fade: 0 });
  }
  paint(look: Look) { this.glow.set(AURAS[look.aura]!.hex).multiplyScalar(1.45); }
  dress(look: Look) { this.av.dress(look); this.paint(look); this.av.setWeapon(this.shown); }
  has(b: string) { return (this.buffs.get(b) ?? 0) > this.t; }
  buff(b: string, sec: number) { if (sec > 0) this.buffs.set(b, this.t + sec); else this.buffs.delete(b); }
  left(b: string) { return Math.max(0, (this.buffs.get(b) ?? 0) - this.t); }

  /** เริ่มท่า: คืนข้อมูลจังหวะที่กำลังเล่น */
  cast(a: ActSlot, yaw: number, sp: number, o: CastOpt): Playing {
    this.stopAct(); const m = actMeta(this.cls, a), tok: Token = { live: true }; this.yaw = yaw; this.emoteT = 0; this.rollT = 0;
    this.av.play(a, { loop: false, speed: sp, fade: 0.07, restart: true }); if (o.skip) this.av.update(o.skip);
    if (a === 'ult') this.av.express(2, m.dur); else if (a[0] === 's') this.av.express(2, Math.min(0.8, m.dur));
    const C = CLASSES[this.cls], H = a[0] === 'a' ? C.combo[a as 'a1'] : C.skills[a as 's1'].hits, tint = a[0] === 'a' ? undefined : C.skills[a as 's1'].tint;
    this.act = { a, el: (o.skip ?? 0) * sp, sp, dur: m.dur, cancel: m.cancel, tok, move: m.move, p: o.p };
    for (const q of this.ribs) { q.r.on = false; q.r.power = a === 'ult' ? 1.5 : a[0] === 's' ? 1.25 : 1; }
    castFx({ fx: this.fx, cls: this.cls, a, tok, who: this, c: this.glow, tint, hits: m.hits.map((h) => Math.max(0, h / sp - (o.skip ?? 0))), dur: m.dur / sp, move: m.move && [m.move[0], m.move[1] / sp, m.move[2] / sp], shape: o.shapes ?? ((i) => hitAt(H, i)?.s), p: o.p, reach: o.reach, onShot: o.onShot, foes: o.foes, mine: o.mine });
    return this.act;
  }
  stopAct(cancelFx = true) { if (!this.act) return; if (cancelFx && this.act.el < this.act.cancel) this.act.tok.live = false; this.act = null; for (const q of this.ribs) q.r.on = false; }
  roll(yaw: number, sec: number) { this.stopAct(); this.yaw = yaw; this.rollT = sec; this.emoteT = 0; const d = this.av.kit.clips.get('roll')?.duration ?? 0.6; this.av.play('roll', { loop: false, speed: d / (sec * 1.25), fade: 0.05, restart: true }); }
  hurt(hard = false) { this.av.fx.uFlash.value = 0.9; if (hard && !this.down) { this.stopAct(); this.hurtT = 0.34; this.av.play('knock', { loop: false, speed: 1.4, fade: 0.05, restart: true }); } else if (!this.act && this.rollT <= 0 && this.hurtT <= 0 && !this.down && this.mv === MV.idle) { this.hurtT = 0.22; this.av.play('hit', { loop: false, speed: 1.3, fade: 0.05, restart: true }); } }
  fall() { this.stopAct(); this.down = true; this.emoteT = 0; this.av.play('knock', { loop: false, fade: 0.08, restart: true }); this.hurtT = (this.av.kit.clips.get('knock')?.duration ?? 0.8) * 0.9; }
  wake() { this.down = false; this.hurtT = (this.av.kit.clips.get('getup')?.duration ?? 1) * 0.6; this.av.play('getup', { loop: false, speed: 1.6, fade: 0.1, restart: true }); }
  /** ท่าทักทายหรือท่าเฉพาะกิจ */
  gesture(e: string, sec?: number) { const c = this.av.kit.clips.get(e); if (!c || this.down || this.act) return; const loop = e === 'dance' || e === 'sit'; this.emote = e; this.emoteT = sec ?? (loop ? 999 : c.duration); this.av.play(e, { loop, fade: 0.18, restart: true }); }

  /** dt = เวลาภาพ (หยุดได้ตอนตีโดน) */
  update(dt: number, detail = true) {
    this.t += dt; const g = this.av.group, sp = this.speed;
    if (this.act) { this.act.el += dt * this.act.sp; if (this.act.el >= this.act.dur) this.stopAct(false); }
    if (this.rollT > 0) this.rollT -= dt; if (this.hurtT > 0) this.hurtT -= dt; if (this.emoteT > 0 && (this.mv === MV.run || this.mv === MV.sprint || (this.emoteT -= dt) <= 0)) this.emoteT = 0;
    if (!this.act && this.rollT <= 0 && this.hurtT <= 0 && this.emoteT <= 0) {
      if (this.down) this.av.play('down', { fade: 0.2 });
      else if (this.mv === MV.run || this.mv === MV.sprint) this.av.play(this.combat ? 'crun' : 'run', { speed: Math.max(0.6, sp / 6), fade: 0.14 });
      else this.av.play(this.combat ? 'cidle' : 'idle', { fade: 0.2 });
    }
    const w = this.combat && this.emoteT <= 0 ? 1 : 0; if (this.shown !== w) { this.shown += Math.sign(w - this.shown) * Math.min(Math.abs(w - this.shown), dt * 4); this.av.setWeapon(this.shown); }
    // กลืนเงา
    const f = this.av.fx, vs = this.has('veil') ? 1 : 0; f.uShadow.value += (vs - f.uShadow.value) * Math.min(1, dt * 9); f.uDissolve.value += (vs * 0.42 - f.uDissolve.value) * Math.min(1, dt * 9);
    g.position.set(this.x, this.y + this.hop, this.z); g.rotation.y = this.yaw; this.av.update(dt);
    if (!detail) { for (const q of this.ribs) q.r.update(dt); return; }
    // รอยคมตามใบอาวุธ เฉพาะช่วงใกล้จังหวะโดน
    const ac = this.act; if (this.ribs.length) {
      let on = false; if (ac) { const H = actMeta(this.cls, ac.a).hits; for (const h of H) if (ac.el > h - 0.15 * ac.sp && ac.el < h + 0.09 * ac.sp) on = true; }
      if (on) g.updateMatrixWorld(true);
      for (const q of this.ribs) { q.r.on = on; if (on) { a0.copy(q.from).applyMatrix4(q.b.matrixWorld); b0.copy(q.to).applyMatrix4(q.b.matrixWorld); q.r.push(a0, b0); } q.r.update(dt); }
    }
    // ออร่าตามบัฟ + ฝุ่นใต้เท้า
    this.emit -= dt; if (this.emit <= 0) {
      this.emit = 0.09; const y = this.y + this.hop;
      if (this.has('rage')) this.fx.embers(this.x, y, this.z, 3, RAGE, 0.5, 3.4, 0.7); if (this.has('stance') || this.has('fort')) this.fx.embers(this.x, y, this.z, 2, this.glow, 0.5, 2.8, 0.7);
      if (this.has('domain') || this.has('haste')) this.fx.embers(this.x, y, this.z, 1, COL.amber, 0.5, 2.4, 0.7); if (this.has('regen')) this.fx.embers(this.x, y, this.z, 1, COL.green, 0.5, 1.8, 0.8); if (this.has('edge') || this.has('focus')) this.fx.spark(this.x, y + 1.1, this.z, 1, this.glow, 2.4, { up: 3, grav: 2 });
      if (vs) this.fx.ink(this.x, y + rnd(0.3, 1.3), this.z, 1, COL.ink, 0.6, 0.4);
    }
    if ((this.mv === MV.run || this.mv === MV.sprint) && !ac && this.hop < 0.05) { this.step += dt * sp; if (this.step > 2.6) { this.step = 0; this.fx.sound('step', this.x, this.z, this.id ? 0.6 : 1); if (sp > 7.4) this.fx.puff(this.x, this.z, 1, 1, 0.24); } }
  }
  dispose() { this.stopAct(); for (const q of this.ribs) q.r.dispose(); this.av.dispose(); }
}
const RAGE = hex('#ff4a3a', 1.4);
