import type { ControlItem } from '../types';

export async function fetchItem(controlNumber: string): Promise<ControlItem> {
  const res = await fetch(`/api/items/${encodeURIComponent(controlNumber)}`);
  if (res.status === 404) {
    throw new Error(`통제번호 '${controlNumber}'를 찾을 수 없습니다.`);
  }
  if (res.status === 503) {
    throw new Error('서버 데이터가 준비되지 않았습니다. 잠시 후 다시 시도하세요.');
  }
  if (!res.ok) {
    throw new Error('서버 오류가 발생했습니다.');
  }
  return res.json() as Promise<ControlItem>;
}

export async function fetchAllNumbers(): Promise<string[]> {
  const res = await fetch('/api/items');
  if (!res.ok) return [];
  return res.json() as Promise<string[]>;
}
