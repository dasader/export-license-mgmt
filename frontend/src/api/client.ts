import type { ControlItem } from '../types';

const ITEMS_URL = '/api/items';

async function errorMessage(res: Response, fallback: string): Promise<string> {
  const body = await res.json().catch(() => null);
  return typeof body?.detail === 'string' ? body.detail : fallback;
}

export async function fetchItem(controlNumber: string, signal?: AbortSignal): Promise<ControlItem> {
  const res = await fetch(`${ITEMS_URL}/${encodeURIComponent(controlNumber)}`, { signal });
  if (!res.ok) {
    throw new Error(await errorMessage(res, '서버 오류가 발생했습니다.'));
  }
  return res.json() as Promise<ControlItem>;
}

export async function fetchAllNumbers(signal?: AbortSignal): Promise<string[]> {
  const res = await fetch(ITEMS_URL, { signal });
  if (!res.ok) return [];
  return res.json() as Promise<string[]>;
}
