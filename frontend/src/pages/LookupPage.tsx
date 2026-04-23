import { useState, useEffect, useCallback } from 'react';
import type { ControlItem } from '../types';
import { fetchItem, fetchAllNumbers } from '../api/client';
import SearchPanel from '../components/SearchPanel';
import ResultTree from '../components/ResultTree';

export default function LookupPage() {
  const [allNumbers, setAllNumbers] = useState<string[]>([]);
  const [loading, setLoading] = useState(false);
  const [result, setResult] = useState<ControlItem | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    fetchAllNumbers().then(setAllNumbers);
  }, []);

  const handleSearch = useCallback(async (controlNumber: string) => {
    setLoading(true);
    setError(null);
    setResult(null);
    try {
      const data = await fetchItem(controlNumber);
      setResult(data);
    } catch (err) {
      setError(err instanceof Error ? err.message : '조회에 실패했습니다.');
    } finally {
      setLoading(false);
    }
  }, []);

  return (
    <div className="min-h-screen bg-[var(--color-paper)]">
      <div className="h-[3px] bg-[var(--color-accent)]" />

      <header className="border-b border-[var(--color-border)]">
        <div className="max-w-4xl mx-auto px-6 py-5 flex items-baseline justify-between">
          <div>
            <h1 className="text-2xl font-extrabold tracking-tight font-display text-[var(--color-ink)]">
              수출통제 품목 조회
            </h1>
            <p className="text-xs text-[var(--color-faint)] font-medium mt-0.5 tracking-wide uppercase">
              Export Control Item Lookup
            </p>
          </div>
          <p className="text-xs text-[var(--color-faint)] font-mono hidden sm:block">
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
              <div className="w-5 h-5 border-2 border-[var(--color-border)] border-t-[var(--color-ink)] rounded-full animate-spin" />
              <p className="text-sm text-[var(--color-muted)]">조회 중입니다</p>
            </div>
          </div>
        )}

        {error && !loading && (
          <div className="border-l-[3px] border-[var(--color-accent)] bg-red-50/50 px-5 py-4">
            <p className="text-sm font-semibold text-[var(--color-accent)]">조회 실패</p>
            <p className="text-sm text-[var(--color-muted)] mt-0.5">{error}</p>
          </div>
        )}

        {result && !loading && (
          <ResultTree item={result} />
        )}

        {!result && !loading && !error && (
          <div className="flex flex-col items-center justify-center py-24 text-center">
            <p className="text-lg font-bold text-[var(--color-faint)] font-display">
              통제번호를 입력하고 조회하세요
            </p>
            <p className="text-sm text-[var(--color-faint)]/60 mt-2">
              예: 1A002 (복합재료), 1A004 (보호장비), 2B001 (공작기계)
            </p>
          </div>
        )}
      </main>

      <footer className="border-t border-[var(--color-border)] mt-4">
        <div className="max-w-4xl mx-auto px-6 py-4">
          <span className="text-xs text-[var(--color-faint)] font-medium">
            수출통제 품목 조회 서비스
          </span>
        </div>
      </footer>
    </div>
  );
}
