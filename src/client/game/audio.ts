/** เสียงทั้งเกมสังเคราะห์สดด้วย WebAudio: ไม่มีไฟล์เสียง  ดนตรีแต่งเองบนบันไดเสียง 7 เสียงเท่าแบบระนาดไทย */
type Src = OscillatorType | 'noise';
export type Tune = 'none' | 'hub' | 'gate' | 'boss' | 'duel';
const deg = (root: number, k: number) => root * 2 ** (k / 7);
const pick = <T>(l: readonly T[]) => l[Math.floor(Math.random() * l.length)]!;

export class Sound {
  ctx: AudioContext | null = null;
  readonly vol = { all: 0.8, sfx: 0.9, mus: 0.55 };
  /** ตำแหน่งหู */ readonly ear = { x: 0, z: 0, yaw: 0 };
  /** ความดุเดือดของดนตรี 0..1 */ heat = 0; private warm = 0;
  private out!: GainNode; private sfx!: GainNode; private mus!: GainNode; private rev!: GainNode; private white!: AudioBuffer;
  private last = new Map<string, number>(); private live = 0; private tune: Tune = 'none'; private tone = 0; private step = 0; private next = 0; private timer = 0; private motif = 0; private bus!: AudioNode;

  /** ต้องเรียกจากการกดปุ่มครั้งแรก */
  start() {
    if (this.ctx) { if (this.ctx.state === 'suspended') void this.ctx.resume(); return; }
    const C = (window.AudioContext ?? (window as unknown as { webkitAudioContext: typeof AudioContext }).webkitAudioContext); if (!C) return; const c = new C({ latencyHint: 'interactive' }); this.ctx = c;
    const lim = c.createDynamicsCompressor(); lim.threshold.value = -14; lim.ratio.value = 7; lim.attack.value = 0.003; lim.release.value = 0.16; lim.connect(c.destination); this.out = c.createGain(); this.out.connect(lim); this.sfx = c.createGain(); this.mus = c.createGain(); this.sfx.connect(this.out); this.mus.connect(this.out);
    this.white = c.createBuffer(1, c.sampleRate * 2, c.sampleRate); const w = this.white.getChannelData(0); for (let i = 0; i < w.length; i++) w[i] = Math.random() * 2 - 1;
    const ir = c.createBuffer(2, c.sampleRate * 2.2, c.sampleRate); for (let k = 0; k < 2; k++) { const d = ir.getChannelData(k); for (let i = 0; i < d.length; i++) d[i] = (Math.random() * 2 - 1) * (1 - i / d.length) ** 3.4; } const cv = c.createConvolver(); cv.buffer = ir; this.rev = c.createGain(); this.rev.gain.value = 0.34; this.rev.connect(cv); cv.connect(this.out);
    this.levels(); this.timer = window.setInterval(() => this.seq(), 60); document.addEventListener('visibilitychange', () => { if (document.hidden) void c.suspend(); else void c.resume(); });
  }
  levels() { if (!this.ctx) return; const t = this.ctx.currentTime; this.out.gain.setTargetAtTime(this.vol.all, t, 0.05); this.sfx.gain.setTargetAtTime(this.vol.sfx, t, 0.05); this.mus.gain.setTargetAtTime(this.vol.mus * 1.25, t, 0.2); }
  get ids() { return Object.keys(FX); }
  stop() { clearInterval(this.timer); void this.ctx?.close(); this.ctx = null; }

  // ---------------------------------------------------------------- เสียงเอฟเฟกต์
  play(id: string, x?: number, z?: number, v = 1) {
    const c = this.ctx; if (!c || c.state !== 'running') return; const now = performance.now(), f = FX[id]; if (!f) return; if (now - (this.last.get(id) ?? 0) < (GAP[id] ?? 34) || this.live > 46) return;
    let g = v, pan = 0; if (x !== undefined && z !== undefined) { const dx = x - this.ear.x, dz = z - this.ear.z, d = Math.hypot(dx, dz); g *= 1 / (1 + (d / 11) ** 2); if (g < 0.03) return; if (d > 0.8) pan = -Math.sin(Math.atan2(dx, dz) - this.ear.yaw) * Math.min(0.75, d / 14); }
    this.last.set(id, now); const n = c.createGain(); n.gain.value = g; if (pan && c.createStereoPanner) { const p = c.createStereoPanner(); p.pan.value = pan; n.connect(p); p.connect(this.sfx); } else n.connect(this.sfx); if (WET.has(id)) n.connect(this.rev); this.bus = n; f(this, c.currentTime + 0.002);
  }
  /** เสียงหนึ่งก้อน: ความถี่ไล่จาก a ไป b ภายใน s วินาที */
  v(src: Src, t: number, a: number, b: number, s: number, g: number, o: { at?: number; f?: BiquadFilterType; fa?: number; fb?: number; q?: number; vib?: number; to?: AudioNode; hold?: number } = {}) {
    const c = this.ctx!, e = c.createGain(), at = o.at ?? 0.004; let n: OscillatorNode | AudioBufferSourceNode, tail: AudioNode;
    if (src === 'noise') { const b0 = c.createBufferSource(); b0.buffer = this.white; b0.loop = true; const f = c.createBiquadFilter(); f.type = o.f ?? 'bandpass'; f.Q.value = o.q ?? 0.9; f.frequency.setValueAtTime(a, t); f.frequency.exponentialRampToValueAtTime(Math.max(20, b), t + s); b0.connect(f); n = b0; tail = f; }
    else { const q = c.createOscillator(); q.type = src; q.frequency.setValueAtTime(a, t); if (b !== a) q.frequency.exponentialRampToValueAtTime(Math.max(12, b), t + s); n = q; tail = q; if (o.vib) { const l = c.createOscillator(), lg = c.createGain(); l.frequency.value = 5.6; lg.gain.value = a * o.vib; l.connect(lg); lg.connect(q.frequency); l.start(t); l.stop(t + s + 0.05); } if (o.fa) { const f = c.createBiquadFilter(); f.type = o.f ?? 'lowpass'; f.Q.value = o.q ?? 0.8; f.frequency.setValueAtTime(o.fa, t); f.frequency.exponentialRampToValueAtTime(o.fb ?? o.fa, t + s); q.connect(f); tail = f; } }
    e.gain.setValueAtTime(0.0001, t); e.gain.exponentialRampToValueAtTime(Math.max(0.0002, g), t + at); if (o.hold) e.gain.setValueAtTime(g, t + at + o.hold); e.gain.exponentialRampToValueAtTime(0.0001, t + Math.max(at + 0.02, s)); tail.connect(e); e.connect(o.to ?? this.bus);
    if (src === 'noise') (n as AudioBufferSourceNode).start(t, Math.random() * 1.8); else n.start(t); n.stop(t + s + 0.04); this.live++; n.onended = () => { this.live--; e.disconnect(); };
  }
  /** โลหะ: เสียงย่อยไม่ลงคู่ */
  metal(t: number, f: number, s: number, g: number, r: readonly number[] = [1, 1.51, 2.03, 2.74, 3.88], to?: AudioNode) { r.forEach((k, i) => this.v('sine', t, f * k * 1.004, f * k, s * (1 - i * 0.13), g / (1 + i * 0.7), { at: 0.003, to })); }
  mallet(t: number, f: number, g: number, to?: AudioNode) { this.v('sine', t, f, f, 0.34, g, { at: 0.002, to }); this.v('sine', t, f * 3.93, f * 3.93, 0.09, g * 0.36, { at: 0.001, to }); this.v('noise', t, 2600, 1800, 0.025, g * 0.3, { to }); }
  boom(t: number, a: number, b: number, s: number, g: number, to?: AudioNode) { this.v('sine', t, a, b, s, g, { at: 0.003, to }); this.v('noise', t, 420, 70, s * 0.6, g * 0.35, { f: 'lowpass', to }); }

  // ---------------------------------------------------------------- ดนตรี
  music(t: Tune, tone = 0) { if (t === this.tune && tone === this.tone) return; this.tune = t; this.tone = tone; this.step = 0; this.next = 0; this.warm = 0; }
  private seq() {
    const c = this.ctx; if (!c || c.state !== 'running' || this.tune === 'none' || this.vol.mus <= 0.001) return; const T = TUNES[this.tune]; if (this.next < c.currentTime) this.next = c.currentTime + 0.08;
    this.warm += (this.heat - this.warm) * 0.035; const s = 60 / (T.bpm + (this.tune === 'gate' ? this.warm * 14 : 0)) / 4; while (this.next < c.currentTime + 0.26) { T.play(this, this.next, this.step, s, this.warm); this.next += s; this.step++; if (this.step % 64 === 0) this.motif = Math.floor(Math.random() * 4); }
  }
  get bar() { return this.motif; }
  root(base: number) { return deg(base, this.tone); }
  get musicOut(): AudioNode { return this.mus; } get wet(): AudioNode { return this.rev; }
  /** เครื่องดนตรี */
  ranad(t: number, f: number, g: number, wet = true) { this.mallet(t, f, g, this.mus); if (wet) this.v('sine', t, f, f, 0.4, g * 0.3 * this.vol.mus, { to: this.rev }); }
  gong(t: number, f: number, g: number, s = 4.5) { this.metal(t, f, s, g, [1, 1.48, 2.02, 2.39, 3.05], this.mus); this.v('sine', t, f, f * 0.995, s, g * 0.4 * this.vol.mus, { at: 0.02, to: this.rev }); }
  ching(t: number, open: boolean, g: number) { this.metal(t, 2900, open ? 0.7 : 0.07, g, [1, 1.47, 2.09], this.mus); }
  drum(t: number, k: 'lo' | 'mid' | 'hi' | 'big', g: number) { const m = this.mus; if (k === 'big') { this.boom(t, 104, 34, 0.7, g, m); this.v('noise', t, 1600, 200, 0.12, g * 0.4, { f: 'lowpass', to: m }); } else { const f = k === 'lo' ? 118 : k === 'mid' ? 205 : 330; this.v('sine', t, f * 1.35, f * 0.8, k === 'hi' ? 0.11 : 0.24, g, { at: 0.002, to: m }); this.v('noise', t, f * 8, f * 4, 0.035, g * 0.5, { to: m }); } }
  bass(t: number, f: number, s: number, g: number, cut = 420) { this.v('sawtooth', t, f, f, s, g, { fa: cut, fb: 120, q: 3, at: 0.006, to: this.mus }); this.v('sine', t, f, f, s, g * 0.9, { to: this.mus }); }
  pad(t: number, fs: number[], s: number, g: number, cut = 620) { for (const f of fs) for (const d of [0.996, 1.004]) this.v('sawtooth', t, f * d, f * d, s, g, { fa: cut, fb: cut * 0.6, at: s * 0.35, hold: s * 0.25, to: this.mus }); }
  reed(t: number, f: number, s: number, g: number) { this.v('sawtooth', t, f * 0.97, f, s, g, { f: 'bandpass', fa: 1500, fb: 1250, q: 1.6, vib: 0.013, at: 0.03, hold: s * 0.4, to: this.mus }); this.v('square', t, f, f, s, g * 0.35, { f: 'bandpass', fa: 2300, fb: 1900, q: 2, vib: 0.013, at: 0.03, to: this.rev }); }
}

// ================================================================ ทำนองที่แต่งเอง (เลขคือขั้นในบันได 7 เสียงเท่า, _ คือพัก)
const _ = null; type Line = (number | null)[];
const HUB: Line[] = [
  [0, _, _, _, 4, _, _, 3, _, _, 2, _, _, _, _, _], [4, _, _, 5, _, _, 7, _, _, _, 5, _, 4, _, _, _],
  [7, _, _, _, 6, _, 4, _, _, _, 2, _, 3, _, _, _], [2, _, _, 0, _, _, _, _, -3, _, _, -1, 0, _, _, _],
];
const RUN: Line[] = [
  [0, 2, 4, 2, 0, 2, 4, 7, 4, 2, 4, 2, 0, -1, 0, 2], [4, 5, 7, 5, 4, 2, 4, 5, 7, 9, 7, 5, 4, 5, 4, 2],
  [7, 7, 5, 4, 5, 4, 2, 0, 2, 2, 0, -1, 0, 2, 4, 2], [0, _, 0, 4, _, 4, 3, _, 3, 2, _, 2, 0, 2, 3, 4],
];
const REED: Line[] = [[7, _, _, 9, _, 7, 5, _, 4, _, _, 5, 7, _, _, _], [4, _, 5, _, 7, _, _, 11, 9, _, 7, _, 5, _, _, _], [11, _, _, 9, 11, _, 9, 7, _, 5, _, 7, 9, _, _, _], [7, _, 5, 4, _, 2, 4, _, 5, _, 4, _, 0, _, _, _]];
const BASSLINE = [0, 0, -3, 0, 0, 2, -3, -1];
interface TuneDef { bpm: number; play(a: Sound, t: number, i: number, s: number, h: number): void }
const TUNES: Record<Exclude<Tune, 'none'>, TuneDef> = {
  // เมืองกลางคืน: โปร่ง เหงา ระนาดห่าง ๆ ฆ้องไกล
  hub: { bpm: 64, play(a, t, i, s) {
    const R = a.root(146.8), b = i % 16, bar = Math.floor(i / 16), n = HUB[(bar % 4 === 3 ? 3 : (a.bar + bar) % 4)]![b];
    if (n !== null && n !== undefined && bar % 6 !== 5) { a.ranad(t, deg(R, n) * 2, 0.16); if (Math.random() < 0.4) a.ranad(t + s * 0.5, deg(R, n), 0.07); }
    if (b === 0 && bar % 2 === 0) a.pad(t, [deg(R, BASSLINE[(bar / 2) % 8]!) / 2, deg(R, BASSLINE[(bar / 2) % 8]! + 4) / 2], s * 34, 0.028); if (b === 0 && bar % 4 === 0) a.gong(t, R / 2, 0.16, 6); if (b === 8 && bar % 4 === 2) a.ching(t, true, 0.035);
  } },
  // ในเกต: มืด ตึง หนาขึ้นตามการปะทะ
  gate: { bpm: 88, play(a, t, i, s, h) {
    const R = a.root(110), b = i % 16, bar = Math.floor(i / 16);
    if (b === 0 && bar % 4 === 0) { a.gong(t, R / 2, 0.2, 7); a.pad(t, [R / 2, deg(R, 3) / 2, deg(R, 4) / 2], s * 66, 0.024, 420); }
    if (h < 0.3) { if (b === 0 || (b === 3 && bar % 2 === 0)) a.drum(t, 'lo', b ? 0.1 : 0.17); if (Math.random() < 0.035) a.ranad(t, deg(R, pick([0, 1, 3, 4, 6, 7])) * 2, 0.07); return; }
    if (b % 4 === 0) a.drum(t, b === 0 ? 'big' : 'lo', (b ? 0.2 : 0.42) * h + 0.05); if ([3, 6, 10, 11, 14].includes(b)) a.drum(t, b === 14 ? 'hi' : 'mid', 0.15 * h); if (b % 2 === 0) a.bass(t, deg(R, BASSLINE[Math.floor(i / 8) % 8]!) / 2, s * 1.7, 0.13 * h); if (b % 8 === 4) a.ching(t, false, 0.05 * h);
    if (h > 0.6) { const n = RUN[(a.bar + bar) % 4]![b]; if (n !== null && n !== undefined) a.ranad(t, deg(R, n) * 2, 0.1 * h, false); }
  } },
  // บอส: กลองใหญ่ เบสวิ่ง ระนาดรัว ปี่โหยหวน
  boss: { bpm: 134, play(a, t, i, s, h) {
    const R = a.root(98), b = i % 16, bar = Math.floor(i / 16), B = BASSLINE[Math.floor(i / 16) % 8]!;
    if (b === 0 && bar % 4 === 0) a.gong(t, R / 2, 0.24, 5); if (b === 0 || b === 6 || b === 10) a.drum(t, 'big', b ? 0.36 : 0.5); if (b === 4 || b === 12) { a.drum(t, 'mid', 0.3); a.v('noise', t, 2100, 900, 0.16, 0.14, { to: a.musicOut }); } if (b % 2 === 1) a.drum(t, 'hi', 0.05 + h * 0.07);
    if (b % 2 === 0) a.bass(t, deg(R, B + (b === 14 ? 2 : 0)) / 2, s * 1.6, 0.19, 520 + h * 500); a.ching(t, b % 8 === 4, b % 4 === 0 ? 0.05 : 0.012);
    if (b === 0 && bar % 2 === 0) a.pad(t, [deg(R, B), deg(R, B + 2), deg(R, B + 4)], s * 30, 0.02, 1100); const n = RUN[(a.bar + (bar >> 1)) % 4]![b]; if (n !== null && n !== undefined && bar % 8 < 6) a.ranad(t, deg(R, n + B) * 2, 0.085, false);
    if (bar % 8 >= 4) { const m = REED[bar % 4]![b]; if (m !== null && m !== undefined) a.reed(t, deg(R, m) * 2, s * 3.2, 0.075); }
  } },
  // ลานประลอง: กลองแขกกับปี่ แบบเวทีมวย แต่เป็นทำนองของเราเอง
  duel: { bpm: 122, play(a, t, i, s) {
    const R = a.root(130.8), b = i % 16, bar = Math.floor(i / 16); const D: Record<number, 'lo' | 'mid' | 'hi'> = { 0: 'lo', 2: 'hi', 3: 'hi', 5: 'mid', 6: 'lo', 8: 'mid', 10: 'hi', 11: 'mid', 13: 'hi', 14: 'lo' }; const k = D[b]; if (k) a.drum(t, k, 0.24); if (b === 0) a.drum(t, 'big', 0.36); a.ching(t, b % 8 === 0, b % 4 === 0 ? 0.075 : 0);
    if (b % 4 === 0) a.bass(t, deg(R, BASSLINE[bar % 8]!) / 2, s * 3, 0.14); const m = REED[(a.bar + bar) % 4]![b]; if (m !== null && m !== undefined && bar % 6 !== 5) a.reed(t, deg(R, m) * 2, s * 2.8, 0.08); const n = RUN[(a.bar + bar + 1) % 4]![b]; if (n !== null && n !== undefined && bar % 4 > 1) a.ranad(t, deg(R, n) * 2, 0.07, false);
  } },
};

// ================================================================ สูตรเสียง
const N = 'noise' as const;
const run = (a: Sound, t: number, l: number[], f: number, d: number, g: number) => l.forEach((k, i) => a.mallet(t + i * d, deg(f, k), g));
const GAP: Record<string, number> = { step: 90, hitcut: 45, hitblunt: 45, hitmagic: 45, mobswing: 70, die: 60, windup: 200, slam: 60, coin: 80, burst: 60 };
const WET = new Set(['ultcharge', 'ultend', 'level', 'roar', 'bossdie', 'perfect', 'bell', 'thunder', 'void', 'heal', 'carveok', 'domain', 'portal', 'break', 'rare', 'quest', 'win', 'lose', 'seal', 'wake', 'rise', 'phase']);
const FX: Record<string, (a: Sound, t: number) => void> = {
  swing: (a, t) => a.v(N, t, 700, 2900, 0.15, 0.3, { q: 1.3, at: 0.03 }), swing2: (a, t) => a.v(N, t, 1100, 4200, 0.13, 0.26, { q: 1.5, at: 0.025 }),
  heavy: (a, t) => { a.v(N, t, 280, 1700, 0.26, 0.42, { at: 0.05 }); a.v('sine', t, 130, 52, 0.22, 0.32); },
  dash: (a, t) => { a.v(N, t, 340, 3600, 0.3, 0.36, { q: 0.7, at: 0.05 }); a.v('sine', t, 320, 90, 0.24, 0.12); }, throw: (a, t) => { for (let i = 0; i < 3; i++) a.v(N, t + i * 0.022, 2100, 6200, 0.1, 0.42, { q: 2 }); },
  veil: (a, t) => { a.v(N, t, 1500, 130, 0.6, 0.3, { f: 'lowpass' }); a.v('sine', t, 240, 58, 0.5, 0.18); }, punch: (a, t) => { a.v('sine', t, 180, 58, 0.12, 0.55); a.v(N, t, 1500, 480, 0.07, 0.34); },
  ultcharge: (a, t) => { a.metal(t, 98, 2.4, 0.3); a.v('sawtooth', t, 52, 118, 0.85, 0.16, { fa: 300, fb: 1900, at: 0.5 }); a.v(N, t, 300, 4200, 0.8, 0.16, { at: 0.6 }); }, ultend: (a, t) => { a.boom(t, 126, 28, 1.3, 0.95); a.v(N, t, 5200, 240, 0.7, 0.4, { f: 'lowpass' }); a.metal(t, 74, 3.2, 0.34); },
  slam: (a, t) => { a.boom(t, 122, 32, 0.5, 0.8); a.v(N, t, 1700, 200, 0.2, 0.32, { f: 'lowpass' }); }, stance: (a, t) => { a.v('sine', t, 90, 180, 0.5, 0.3, { at: 0.1 }); a.metal(t, 294, 0.9, 0.1); }, clang: (a, t) => { a.metal(t, 540, 0.6, 0.24, [1, 2.63, 4.05, 6.1]); a.v(N, t, 4200, 2600, 0.05, 0.3); },
  guard: (a, t) => { a.metal(t, 392, 0.8, 0.2, [1, 2.4, 3.9]); a.v('sine', t, 140, 70, 0.2, 0.4); }, shout: (a, t) => { a.v('sawtooth', t, 210, 128, 0.6, 0.3, { f: 'bandpass', fa: 900, fb: 520, q: 1.4, at: 0.04 }); a.v(N, t, 900, 420, 0.5, 0.18, { at: 0.05 }); },
  bow: (a, t) => { a.v('triangle', t, 360, 170, 0.1, 0.34); a.v(N, t, 3200, 1300, 0.12, 0.22); }, bowheavy: (a, t) => { a.v('triangle', t, 230, 92, 0.2, 0.5); a.v(N, t, 2400, 700, 0.26, 0.34); a.v('sine', t, 120, 60, 0.2, 0.3); }, mark: (a, t) => run(a, t, [7, 11], 660, 0.07, 0.16),
  ink: (a, t) => { a.v(N, t, 1300, 240, 0.24, 0.26, { f: 'lowpass' }); a.v('sine', t, 420, 130, 0.14, 0.24); }, inkheavy: (a, t) => { a.v(N, t, 1500, 120, 0.42, 0.42, { f: 'lowpass' }); a.v('sine', t, 260, 58, 0.34, 0.42); }, fire: (a, t) => a.v(N, t, 420, 1500, 0.75, 0.34, { q: 0.5, at: 0.06 }),
  chain: (a, t) => { a.v('square', t, 2100, 210, 0.12, 0.1, { fa: 4000 }); a.v(N, t, 5200, 2200, 0.13, 0.26); }, thunder: (a, t) => { a.v(N, t, 5200, 90, 1, 0.75, { f: 'lowpass', at: 0.002 }); a.boom(t, 84, 26, 1, 0.7); }, void: (a, t) => { a.v('sine', t, 82, 40, 1, 0.55, { at: 0.08 }); a.v('sawtooth', t, 61, 57, 0.9, 0.12, { fa: 420 }); },
  whip: (a, t) => { a.v(N, t, 800, 4800, 0.13, 0.55, { q: 1.6, at: 0.07 }); a.v(N, t + 0.11, 5600, 3000, 0.035, 0.42); }, bell: (a, t) => a.metal(t, 880, 1.7, 0.16, [1, 2.0, 2.98, 4.1]), heal: (a, t) => run(a, t, [0, 2, 4, 7], 587, 0.065, 0.14), breath: (a, t) => a.v(N, t, 600, 1900, 0.85, 0.2, { at: 0.2, q: 0.6 }),
  level: (a, t) => { a.metal(t, 147, 3, 0.32); run(a, t + 0.04, [0, 2, 4, 5, 7, 9, 11, 14], 440, 0.062, 0.24); a.v(N, t, 900, 7000, 0.8, 0.12, { at: 0.4 }); },
  hitcut: (a, t) => { a.v(N, t, 5200, 1500, 0.07, 0.42, { q: 0.7, at: 0.001 }); a.v('sine', t, 210, 72, 0.1, 0.4); }, hitblunt: (a, t) => { a.v('sine', t, 170, 46, 0.15, 0.7, { at: 0.001 }); a.v(N, t, 1900, 420, 0.06, 0.45, { at: 0.001 }); }, hitmagic: (a, t) => { a.v('triangle', t, 720, 190, 0.13, 0.26); a.v(N, t, 2600, 700, 0.09, 0.3); },
  dodge: (a, t) => a.v(N, t, 420, 1900, 0.22, 0.28, { at: 0.05 }), perfect: (a, t) => { a.metal(t, 1175, 1.1, 0.15, [1, 1.5, 2.01]); a.v(N, t, 6000, 500, 0.5, 0.2, { f: 'lowpass' }); a.v('sine', t, 90, 60, 0.5, 0.3); }, ready: (a, t) => a.mallet(t, 988, 0.07), lock: (a, t) => { a.mallet(t, 740, 0.1); a.mallet(t + 0.05, 988, 0.1); },
  step: (a, t) => a.v(N, t, 520 + Math.random() * 260, 160, 0.06, 0.24, { f: 'lowpass' }), hurt: (a, t) => { a.v('sine', t, 150, 60, 0.18, 0.55); a.v(N, t, 900, 260, 0.13, 0.34); }, fall: (a, t) => { a.boom(t, 96, 30, 1, 0.7); a.v('sawtooth', t, 220, 55, 0.9, 0.12, { fa: 900, fb: 120 }); }, wake: (a, t) => run(a, t, [0, 4, 7, 11], 440, 0.08, 0.2),
  mobswing: (a, t) => a.v(N, t, 420, 1500, 0.18, 0.24, { at: 0.04 }), mobheavy: (a, t) => { a.v(N, t, 180, 900, 0.32, 0.42, { at: 0.06 }); a.v('sine', t, 100, 44, 0.3, 0.42); }, burst: (a, t) => { a.v('sine', t, 190, 44, 0.32, 0.5); a.v(N, t, 2600, 260, 0.3, 0.34, { f: 'lowpass' }); }, buff: (a, t) => a.v('triangle', t, 160, 340, 0.5, 0.2, { at: 0.12 }),
  spit: (a, t) => { a.v('sine', t, 300, 120, 0.13, 0.28); a.v(N, t, 900, 300, 0.12, 0.22); }, cast: (a, t) => a.v('triangle', t, 300, 760, 0.18, 0.16, { at: 0.04 }), windup: (a, t) => a.v('sawtooth', t, 66, 104, 0.5, 0.12, { fa: 260, fb: 700, at: 0.2 }), charge: (a, t) => { a.v(N, t, 160, 900, 0.6, 0.95, { f: 'lowpass', at: 0.1 }); a.v('sine', t, 58, 96, 0.55, 0.22, { at: 0.12 }); },
  roar: (a, t) => { a.v('sawtooth', t, 118, 52, 1.3, 0.42, { f: 'bandpass', fa: 520, fb: 240, q: 1.1, at: 0.12, vib: 0.04 }); a.v('sawtooth', t, 79, 40, 1.4, 0.3, { fa: 700, fb: 180, at: 0.1 }); a.v(N, t, 760, 240, 1.2, 0.3, { at: 0.15 }); }, phase: (a, t) => { a.metal(t, 82, 3.6, 0.4); a.boom(t, 90, 26, 1.2, 0.8); },
  break: (a, t) => { a.metal(t, 620, 0.9, 0.24, [1, 1.7, 2.9, 4.6]); a.v(N, t, 7000, 900, 0.32, 0.4); a.boom(t, 130, 40, 0.4, 0.5); }, die: (a, t) => { a.v(N, t, 1500, 160, 0.34, 0.24, { f: 'lowpass' }); a.v('sine', t, 260, 62, 0.28, 0.2); }, bossdie: (a, t) => { a.boom(t, 110, 22, 2.2, 1); a.v(N, t, 3000, 90, 2, 0.5, { f: 'lowpass' }); a.metal(t, 65, 5, 0.4); },
  click: (a, t) => a.mallet(t, 784, 0.09), open: (a, t) => { a.mallet(t, 523, 0.1); a.mallet(t + 0.05, 784, 0.08); }, close: (a, t) => a.mallet(t, 440, 0.08), deny: (a, t) => { a.v('triangle', t, 170, 130, 0.13, 0.2); }, up: (a, t) => { a.mallet(t, 660, 0.12); a.mallet(t + 0.04, 990, 0.1); },
  coin: (a, t) => { a.metal(t, 2100, 0.22, 0.07, [1, 1.5]); a.metal(t + 0.05, 2600, 0.28, 0.06, [1, 1.5]); }, item: (a, t) => run(a, t, [0, 4], 660, 0.06, 0.13), rare: (a, t) => { run(a, t, [0, 2, 4, 7, 9, 11], 523, 0.07, 0.2); a.metal(t, 262, 2, 0.16); }, potion: (a, t) => { for (let i = 0; i < 3; i++) a.v('sine', t + i * 0.09, 330 + i * 60, 560 + i * 60, 0.08, 0.18); },
  quest: (a, t) => { a.metal(t, 196, 2.2, 0.2); run(a, t, [0, 4, 7, 9], 523, 0.1, 0.18); }, chest: (a, t) => { a.v(N, t, 300, 900, 0.3, 0.3); run(a, t + 0.18, [0, 2, 4, 7], 587, 0.06, 0.16); }, door: (a, t) => { a.v(N, t, 900, 180, 0.7, 0.34, { f: 'lowpass', at: 0.1 }); a.boom(t + 0.1, 80, 34, 0.6, 0.4); }, seal: (a, t) => { a.metal(t, 220, 1.8, 0.24); a.v('sine', t, 110, 220, 0.5, 0.2, { at: 0.2 }); },
  carvetick: (a, t) => a.v(N, t, 3600, 2400, 0.03, 0.18), carveok: (a, t) => { a.v(N, t, 5200, 700, 0.22, 0.36); a.metal(t + 0.05, 147, 2.8, 0.32); run(a, t + 0.1, [0, 3, 4, 7, 11], 440, 0.07, 0.2); }, carvefail: (a, t) => { a.v(N, t, 1800, 260, 0.25, 0.3); a.v('triangle', t, 220, 98, 0.35, 0.22); }, rise: (a, t) => { a.v('sine', t, 52, 132, 0.8, 0.36, { at: 0.3 }); a.v(N, t, 200, 1500, 0.7, 0.18, { at: 0.4 }); },
  portal: (a, t) => { a.v(N, t, 260, 3000, 1.1, 0.3, { at: 0.5, q: 0.6 }); a.v('sine', t, 82, 220, 1, 0.3, { at: 0.4 }); }, swap: (a, t) => { a.v(N, t, 3600, 300, 0.2, 0.3); a.v('sine', t, 520, 140, 0.2, 0.24); }, domain: (a, t) => { a.metal(t, 82, 4, 0.44); a.v(N, t, 160, 2600, 1.1, 0.3, { at: 0.6 }); a.boom(t + 0.1, 100, 28, 1.4, 0.7); },
  count: (a, t) => a.drum(t, 'mid', 0.6), go: (a, t) => { a.gong(t, 196, 0.4, 2.4); a.drum(t, 'big', 0.7); }, win: (a, t) => { a.metal(t, 147, 3, 0.3); run(a, t, [0, 2, 4, 7, 4, 7, 9, 11, 14], 440, 0.09, 0.24); }, lose: (a, t) => { a.metal(t, 110, 3, 0.28); run(a, t, [7, 5, 4, 2, 0], 294, 0.16, 0.2); }, msg: (a, t) => { a.mallet(t, 880, 0.07); a.mallet(t + 0.06, 1175, 0.06); },
};
