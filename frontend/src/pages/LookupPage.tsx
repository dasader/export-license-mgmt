import { useState, useEffect, useRef, useCallback } from 'react';
import type { ControlItem } from '../types';
import { fetchItem, fetchAllNumbers } from '../api/client';
import SearchPanel from '../components/SearchPanel';
import ResultTree from '../components/ResultTree';

export default function LookupPage() {
  const [allNumbers, setAllNumbers] = useState<string[]>([]);
  const [loading, setLoading] = useState(false);
  const [result, setResult] = useState<ControlItem | null>(null);
  const [error, setError] = useState<string | null>(null);
  const searchController = useRef<AbortController | null>(null);

  useEffect(() => {
    const controller = new AbortController();
    fetchAllNumbers(controller.signal)
      .then(setAllNumbers)
      .catch(() => {});
    return () => controller.abort();
  }, []);

  const handleSearch = useCallback(async (controlNumber: string) => {
    // Cancel any in-flight lookup so a slower earlier response can't overwrite a newer one.
    searchController.current?.abort();
    const controller = new AbortController();
    searchController.current = controller;

    setLoading(true);
    setError(null);
    setResult(null);
    try {
      const data = await fetchItem(controlNumber, controller.signal);
      setResult(data);
    } catch (err) {
      if (controller.signal.aborted) return; // superseded by a newer search
      setError(err instanceof Error ? err.message : '조회에 실패했습니다.');
    } finally {
      if (!controller.signal.aborted) setLoading(false);
    }
  }, []);

  return (
    <div className="min-h-screen bg-paper">
      <div className="h-[3px] bg-accent" />

      <header className="border-b border-border">
        <div className="max-w-4xl mx-auto px-6 py-5 flex items-baseline justify-between">
          <div>
            <h1 className="text-2xl font-extrabold tracking-tight font-display text-ink">
              수출통제 품목 조회
            </h1>
            <p className="text-xs text-faint font-medium mt-0.5 tracking-wide uppercase">
              Export Control Item Lookup
            </p>
          </div>
          <p className="text-xs text-faint font-mono hidden sm:block">
            이중용도품목표
          </p>
        </div>
      </header>

      <main className="max-w-4xl mx-auto px-6 py-8 space-y-6">
        <SearchPanel
          allNumbers={allNumbers}
          loading={loading}
          onSearch={handleSearch}
        />

        {loading && (
          <div className="flex items-center justify-center py-16">
            <div className="flex items-center gap-3">
              <div className="w-5 h-5 border-2 border-border border-t-ink rounded-full animate-spin" />
              <p className="text-sm text-muted">조회 중입니다</p>
            </div>
          </div>
        )}

        {error && !loading && (
          <div className="border-l-[3px] border-accent bg-red-50/50 px-5 py-4">
            <p className="text-sm font-semibold text-accent">조회 실패</p>
            <p className="text-sm text-muted mt-0.5">{error}</p>
          </div>
        )}

        {result && !loading && (
          <ResultTree item={result} />
        )}

        {!result && !loading && !error && (
          <div className="flex flex-col items-center justify-center py-24 text-center">
            <p className="text-lg font-bold text-faint font-display">
              통제번호를 입력하고 조회하세요
            </p>
            <p className="text-sm text-faint/60 mt-2">
              예: 1A002 (복합재료), 1A004 (보호장비), 2B001 (공작기계)
            </p>
          </div>
        )}
      </main>

      <footer className="border-t border-border mt-4">
        <div className="max-w-4xl mx-auto px-6 py-4">
          <span className="text-xs text-faint font-medium">
            수출통제 품목 조회 서비스
          </span>
        </div>
      </footer>
    </div>
  );
}
