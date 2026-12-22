/** ปุ่มทั้งหมด: คีย์บอร์ด เมาส์ จอสัมผัส และจอยเกม แปลงเป็นคำสั่งชุดเดียวกัน */
export type Cmd = 'atk' | 's1' | 's2' | 's3' | 's4' | 'ult' | 'dodge' | 'use' | 'lock' | 'swap' | 'domain' | 'hp' | 'mp' | 'order' | 'emote' | 'chat' | 'menu' | 'status' | 'skill' | 'bag' | 'army' | 'map' | 'quest' | 'friends' | 'help' | 'next';
const KEYS: Record<string, Cmd> = {
  Digit1: 's1', Digit2: 's2', Digit3: 's3', Digit4: 's4', KeyQ: 'ult', Space: 'dodge', ShiftLeft: 'dodge', ShiftRight: 'dodge', KeyF: 'use', KeyE: 'use', Tab: 'lock', KeyV: 'swap', KeyG: 'domain', KeyZ: 'hp', KeyX: 'mp', KeyR: 'order', KeyT: 'emote', Enter: 'chat',
  Escape: 'menu', KeyC: 'status', KeyK: 'skill', KeyB: 'bag', KeyI: 'bag', KeyN: 'army', KeyM: 'map', KeyJ: 'quest', KeyO: 'friends', KeyH: 'help', KeyL: 'atk',
};
/** ปุ่มจอยมาตรฐาน */
const PAD: (Cmd | null)[] = ['dodge', 'use', 'atk', 's1', 's2', 's3', 's4', 'ult', 'map', 'menu', 'lock', 'lock', 'hp', 'mp', 'order', 'emote'];

export class Input {
  /** เดิน: x ขวา y หน้า (-1..1) */ mx = 0; my = 0;
  touch = typeof matchMedia !== 'undefined' && matchMedia('(pointer: coarse)').matches;
  /** ปิดเมื่อเปิดหน้าต่างหรือพิมพ์อยู่ */ enabled = true; locked = false; wantLock = true;
  /** ปุ่มเมนูกดได้แม้หน้าต่างเปิดอยู่ */ onMenu: (c: Cmd) => boolean = () => false;
  joy = { x: 0, y: 0 };
  private down = new Set<string>(); private hold = new Set<Cmd>(); private press = new Map<Cmd, number>(); private lx = 0; private ly = 0; private wh = 0; private drag = false; private pads: boolean[] = [];
  constructor(private el: HTMLElement) {
    addEventListener('keydown', (e) => {
      if (e.target instanceof HTMLInputElement || e.target instanceof HTMLTextAreaElement) return; if (e.code === 'Tab' || e.code === 'Space' || e.code.startsWith('Arrow')) e.preventDefault(); if (e.repeat || e.ctrlKey || e.metaKey || e.altKey) return;
      this.down.add(e.code); const c = KEYS[e.code]; if (!c) return; if (this.onMenu(c)) { e.preventDefault(); return; } if (this.enabled) this.tap(c, true);
    });
    addEventListener('keyup', (e) => { this.down.delete(e.code); const c = KEYS[e.code]; if (c) this.hold.delete(c); });
    addEventListener('blur', () => this.reset());
    el.addEventListener('mousedown', (e) => {
      if (this.touch) return; if (!this.enabled) return; if (!this.locked && this.wantLock) { this.lock(); if (e.button === 0) return; } if (e.button === 0) this.tap('atk', true); else if (e.button === 2) { if (this.locked) this.tap('dodge', false); else this.drag = true; } else if (e.button === 1) { e.preventDefault(); this.tap('lock', false); }
    });
    addEventListener('mouseup', (e) => { if (e.button === 0) this.hold.delete('atk'); if (e.button === 2) this.drag = false; });
    addEventListener('mousemove', (e) => { if ((this.locked || this.drag) && this.enabled) { this.lx += Math.max(-180, Math.min(180, e.movementX)); this.ly += Math.max(-180, Math.min(180, e.movementY)); } });
    el.addEventListener('contextmenu', (e) => e.preventDefault()); el.addEventListener('wheel', (e) => { this.wh += Math.sign(e.deltaY); }, { passive: true });
    document.addEventListener('pointerlockchange', () => { const was = this.locked; this.locked = document.pointerLockElement === el; if (was && !this.locked) { this.hold.clear(); if (this.enabled) this.onUnlock(); } });
  }
  onUnlock: () => void = () => {};
  lock() { if (this.touch || this.locked) return; try { const p = this.el.requestPointerLock() as unknown as Promise<void> | undefined; p?.catch?.(() => {}); } catch { /* เบราว์เซอร์ไม่อนุญาต */ } }
  unlock() { if (document.pointerLockElement) document.exitPointerLock(); }
  /** วงล้อที่เปิดอยู่ขอรับปุ่มก่อน */ grab: ((c: Cmd) => boolean) | null = null;
  tap(c: Cmd, hold: boolean) { if (this.grab?.(c)) return; this.press.set(c, performance.now()); if (hold) this.hold.add(c); }
  lift(c: Cmd) { this.hold.delete(c); }
  held(c: Cmd) { return this.enabled && this.hold.has(c); }
  /** กดแล้วหรือยัง (ใช้แล้วหมดไป) */
  take(c: Cmd, within = 200) { const t = this.press.get(c); if (t === undefined) return false; this.press.delete(c); return this.enabled && performance.now() - t < within; }
  drop() { this.press.clear(); }
  reset() { this.down.clear(); this.hold.clear(); this.press.clear(); this.drag = false; this.joy.x = this.joy.y = 0; this.lx = this.ly = 0; }
  /** หมุนกล้องจากการลากนิ้ว (เรเดียน) */
  turn(dx: number, dy: number) { this.lx += dx; this.ly += dy; }
  /** คืนค่าการหมุนกล้องตั้งแต่ครั้งก่อน */
  look(): [number, number, number] { const o: [number, number, number] = [this.lx * 0.0023, this.ly * 0.0021, this.wh]; this.lx = this.ly = this.wh = 0; return this.enabled ? o : [0, 0, 0]; }
  poll(dt: number) {
    const d = this.down, k = (a: string, b: string) => (d.has(a) || d.has(b) ? 1 : 0); let x = k('KeyD', 'ArrowRight') - k('KeyA', 'ArrowLeft'), y = k('KeyW', 'ArrowUp') - k('KeyS', 'ArrowDown'); if (this.joy.x || this.joy.y) { x = this.joy.x; y = this.joy.y; }
    const g = navigator.getGamepads?.().find((p) => p?.connected && p.mapping === 'standard'); if (g) {
      const z = (v: number) => (Math.abs(v) < 0.16 ? 0 : v); const ax = z(g.axes[0] ?? 0), ay = z(g.axes[1] ?? 0); if (ax || ay) { x = ax; y = -ay; } this.lx += z(g.axes[2] ?? 0) * dt * 1300; this.ly += z(g.axes[3] ?? 0) * dt * 900;
      g.buttons.forEach((b, i) => { const c = PAD[i], was = this.pads[i]; this.pads[i] = b.pressed; if (!c) return; if (b.pressed && !was) { if (!this.onMenu(c) && this.enabled) this.tap(c, true); } else if (!b.pressed && was) this.hold.delete(c); });
    }
    const m = Math.hypot(x, y); if (m > 1) { x /= m; y /= m; } this.mx = this.enabled ? x : 0; this.my = this.enabled ? y : 0;
  }
}
