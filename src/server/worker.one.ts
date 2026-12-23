/** จุดเข้าบน Cloudflare แบบชิ้นเดียว: ไฟล์เกมรวมอยู่ในตัวแอป (npm run cf:deploy:one) ใช้เมื่อเครื่องที่สั่งขึ้นอัปไฟล์แยกไม่ได้ */
import pack from '../../.pack/files.bin';
import { toCity, type Env } from './city.ts';
import { fromPack } from './files.ts';

export { City } from './city.ts';
export default { fetch: (req, env) => toCity(req, env) ?? fromPack(pack, req) } satisfies ExportedHandler<Env>;
