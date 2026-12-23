/** จุดเข้าบน Cloudflare แบบปกติ: ไฟล์เกมอยู่ใน Static Assets (npm run cf:deploy) */
import { toCity, type Env } from './city.ts';

export { City } from './city.ts';
export default { fetch: (req, env) => toCity(req, env) ?? env.ASSETS.fetch(req) } satisfies ExportedHandler<Env & { ASSETS: Fetcher }>;
