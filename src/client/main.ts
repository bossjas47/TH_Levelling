/** จุดเริ่มของเกม: โหลดตัวอักษรก่อนแล้วจึงสร้างฉาก */
import '@fontsource/kanit/thai-400.css'; import '@fontsource/kanit/latin-400.css'; import '@fontsource/kanit/thai-500.css'; import '@fontsource/kanit/latin-500.css'; import '@fontsource/kanit/thai-600.css'; import '@fontsource/kanit/latin-600.css'; import '@fontsource/kanit/thai-700.css'; import '@fontsource/kanit/latin-700.css'; import '@fontsource/kanit/thai-800.css';
import '@fontsource/sarabun/thai-400.css'; import '@fontsource/sarabun/latin-400.css'; import '@fontsource/sarabun/thai-600.css'; import '@fontsource/sarabun/latin-600.css';
import './ui/style.css';
import { DEFAULTS, Game } from './game/game.ts';
import { Pace } from './gfx/pace.ts';
import { store } from './ui/dom.ts';
import { Ui } from './ui/ui.ts';

async function start() {
  // วัดรีเฟรชของจอตั้งแต่ยังไม่มีงานวาด เครื่องที่วาดไม่ทันจะได้รู้ค่าจริงของจอ
  const beat = new Pace(); let last = 0, early = true; const tick = (T: number) => { if (last) beat.vsync((T - last) / 1000); last = T; if (early) requestAnimationFrame(tick); }; requestAnimationFrame(tick);
  const splash = document.getElementById('splash'), say = (t: string) => { const p = splash?.querySelector('p'); if (p) p.textContent = t; };
  const canvas = document.getElementById('view') as HTMLCanvasElement; if (!document.createElement('canvas').getContext('webgl2')) { say('เครื่องหรือเบราว์เซอร์นี้เปิดภาพ 3 มิติไม่ได้ ลองใช้ Chrome, Edge หรือ Safari รุ่นใหม่'); return; }
  await Promise.race([Promise.all(['400', '500', '600', '700'].map((w) => document.fonts.load(`${w} 48px Kanit`, 'กขเงา 0123'))), new Promise((r) => setTimeout(r, 4000))]).catch(() => {});
  const g = new Game(canvas, { ...DEFAULTS, ...store.get('opts', {}) }); g.ui = new Ui(g); early = false; g.view.pace.hz = beat.hz; g.run(); g.ui.login(); splash?.classList.add('out'); setTimeout(() => splash?.remove(), 700);
  if (new URLSearchParams(location.search).has('dev')) (window as unknown as { game: Game }).game = g;
}
start().catch((e: unknown) => { console.error(e); const p = document.querySelector('#splash p'); if (p) p.textContent = `เปิดเกมไม่สำเร็จ: ${String((e as Error)?.message ?? e)}`; });
