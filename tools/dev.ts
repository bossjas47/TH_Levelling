/** โหมดพัฒนา: เซิร์ฟเวอร์เกม (รีสตาร์ตเองเมื่อแก้โค้ด) + Vite */
import { spawn } from 'node:child_process';
const run = (c: string, a: string[]) => spawn(c, a, { stdio: 'inherit' });
const l = [run('npx', ['tsx', 'watch', '--clear-screen=false', 'src/server/node.ts']), run('npx', ['vite'])];
const stop = () => { for (const p of l) p.kill(); process.exit(0); };
process.on('SIGINT', stop);
process.on('SIGTERM', stop);
for (const p of l) p.on('exit', stop);
