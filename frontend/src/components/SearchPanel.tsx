import { useState, useEffect, useRef, useMemo, type KeyboardEvent } from 'react';

const MAX_SUGGESTIONS = 10;

interface SearchPanelProps {
  allNumbers: string[];
  loading: boolean;
  onSearch: (controlNumber: string) => void;
}

export default function SearchPanel({ allNumbers, loading, onSearch }: SearchPanelProps) {
  const [input, setInput] = useState('');
  const [showDropdown, setShowDropdown] = useState(false);
  const [highlighted, setHighlighted] = useState(-1);
  const containerRef = useRef<HTMLDivElement>(null);

  const candidates = useMemo(() => {
    const q = input.trim().toLowerCase();
    if (!q) return [];
    return allNumbers.filter((n) => n.toLowerCase().startsWith(q)).slice(0, MAX_SUGGESTIONS);
  }, [input, allNumbers]);

  const handleChange = (value: string) => {
    setInput(value);
    setShowDropdown(true);
    setHighlighted(-1);
  };

  useEffect(() => {
    function handleClickOutside(e: MouseEvent) {
      if (containerRef.current && !containerRef.current.contains(e.target as Node)) {
        setShowDropdown(false);
      }
    }
    document.addEventListener('mousedown', handleClickOutside);
    return () => document.removeEventListener('mousedown', handleClickOutside);
  }, []);

  const submit = (value: string) => {
    const trimmed = value.trim();
    if (!trimmed) return;
    setInput(trimmed);
    setShowDropdown(false);
    onSearch(trimmed);
  };

  const handleKeyDown = (e: KeyboardEvent<HTMLInputElement>) => {
    if (e.key === 'Enter') {
      e.preventDefault();
      submit(highlighted >= 0 ? candidates[highlighted] : input);
    } else if (e.key === 'ArrowDown') {
      e.preventDefault();
      setHighlighted((h) => Math.min(h + 1, candidates.length - 1));
    } else if (e.key === 'ArrowUp') {
      e.preventDefault();
      setHighlighted((h) => Math.max(h - 1, -1));
    } else if (e.key === 'Escape') {
      setShowDropdown(false);
    }
  };

  return (
    <div className="border-b border-border pb-8">
      <label className="block text-[11px] font-semibold tracking-wider text-faint uppercase mb-2">
        통제번호
      </label>
      <div className="flex gap-3 items-start" ref={containerRef}>
        <div className="relative flex-1">
          <input
            type="text"
            value={input}
            onChange={(e) => handleChange(e.target.value)}
            onKeyDown={handleKeyDown}
            onFocus={() => setShowDropdown(true)}
            placeholder="예) 1A002, 1A002.a"
            className="w-full h-[44px] px-3 border border-border bg-surface text-sm font-mono font-semibold text-ink placeholder:text-faint/50 focus:border-ink outline-none transition-colors"
          />
          {showDropdown && candidates.length > 0 && (
            <div className="absolute top-full left-0 right-0 z-10 bg-surface border border-border border-t-0 shadow-sm max-h-60 overflow-y-auto">
              {candidates.map((cn, i) => (
                <button
                  key={cn}
                  type="button"
                  onMouseDown={(e) => { e.preventDefault(); submit(cn); }}
                  className={`w-full text-left px-3 py-2 text-sm font-mono font-semibold transition-colors ${
                    i === highlighted
                      ? 'bg-paper text-ink'
                      : 'text-ink-light hover:bg-paper'
                  }`}
                >
                  {cn}
                </button>
              ))}
            </div>
          )}
        </div>
        <button
          type="button"
          onClick={() => submit(input)}
          disabled={loading || !input.trim()}
          className="h-[44px] px-7 text-sm font-bold text-white bg-ink hover:bg-ink-light disabled:opacity-30 disabled:cursor-not-allowed transition-colors active:scale-[0.98]"
        >
          {loading ? (
            <span className="flex items-center gap-2">
              <svg className="animate-spin w-4 h-4" viewBox="0 0 24 24" fill="none">
                <circle cx="12" cy="12" r="10" stroke="currentColor" strokeWidth="3" className="opacity-25" />
                <path d="M4 12a8 8 0 018-8" stroke="currentColor" strokeWidth="3" strokeLinecap="round" className="opacity-75" />
              </svg>
              조회 중
            </span>
          ) : (
            '조회'
          )}
        </button>
      </div>
      <p className="mt-1.5 text-xs text-faint">
        Enter 또는 조회 버튼 · 방향키로 자동완성 선택
      </p>
    </div>
  );
}
