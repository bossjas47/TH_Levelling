/** ส่วนที่แกนเกมต้องใช้จากสภาพแวดล้อมภายนอก (Node หรือ Cloudflare) */
import type { Hero } from '../../shared/net.ts';

export interface Conn {
  send(d: string | ArrayBuffer): void;
  close(code?: number, why?: string): void;
}
export interface Account { id: number; name: string; salt: string; hash: string; tokens: string[]; hero: Hero | null; seen: number }
export interface Meta { v: 1; salt: string; hash: string; made: number }
/** ที่เก็บข้อมูลแบบคีย์: 'meta' และ 'acc:1'..'acc:7' */
export interface Store {
  load(): Promise<Record<string, unknown>>;
  put(key: string, value: unknown): Promise<void>;
}
