/** รหัสห้องและ PIN: เก็บเป็นแฮช PBKDF2 ใช้ Web Crypto ได้ทั้ง Node และ Workers */
const enc = new TextEncoder();
const hex = (b: ArrayBuffer | Uint8Array) => [...new Uint8Array(b as ArrayBuffer)].map((x) => x.toString(16).padStart(2, '0')).join('');

export function randomHex(n = 16): string {
  return hex(crypto.getRandomValues(new Uint8Array(n)));
}
export async function hashSecret(secret: string, salt: string): Promise<string> {
  const k = await crypto.subtle.importKey('raw', enc.encode(secret), 'PBKDF2', false, ['deriveBits']);
  return hex(await crypto.subtle.deriveBits({ name: 'PBKDF2', hash: 'SHA-256', salt: enc.encode(salt), iterations: 60000 }, k, 256));
}
export async function sha(s: string): Promise<string> {
  return hex(await crypto.subtle.digest('SHA-256', enc.encode(s)));
}
/** เทียบแบบใช้เวลาเท่ากันทุกกรณี */
export function same(a: string, b: string): boolean {
  if (a.length !== b.length) return false;
  let d = 0;
  for (let i = 0; i < a.length; i++) d |= a.charCodeAt(i) ^ b.charCodeAt(i);
  return d === 0;
}

const BAD = ['admin', 'server', 'ระบบ', 'ควย', 'หี', 'เย็ด', 'สัส', 'เหี้ย', 'fuck', 'shit', 'nigg', 'cunt', 'กษัตริย์', 'ราชินี', 'พระเจ้าอยู่หัว', 'ในหลวง'];
/** ชื่อที่ใช้ได้: ไทย อังกฤษ ตัวเลข 2-14 ตัว */
export function cleanName(v: unknown): string | null {
  if (typeof v !== 'string') return null;
  const s = v.normalize('NFC').replace(/\s+/g, ' ').trim();
  if ([...s].length < 2 || [...s].length > 14) return null;
  if (!/^[\u0E00-\u0E7Fa-zA-Z0-9 _.-]+$/.test(s)) return null;
  const l = s.toLowerCase().replace(/[\s_.-]/g, '');
  if (!l || BAD.some((b) => l.includes(b))) return null;
  return s;
}
