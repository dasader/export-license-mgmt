import { useState } from 'react';
import type { ControlItem } from '../types';

function TreeNode({ item, depth = 0 }: { item: ControlItem; depth?: number }) {
  const [open, setOpen] = useState(true);
  const hasChildren = item.children.length > 0;

  return (
    <div className={depth > 0 ? 'ml-5 border-l border-[var(--color-border)] pl-4' : ''}>
      <div className="py-3">
        <div className="flex items-start gap-2">
          {hasChildren ? (
            <button
              onClick={() => setOpen((o) => !o)}
              className="mt-0.5 w-4 h-4 flex-shrink-0 flex items-center justify-center text-[var(--color-faint)] hover:text-[var(--color-ink)] transition-colors"
              aria-label={open ? '접기' : '펼치기'}
            >
              <svg
                className={`w-3 h-3 transition-transform ${open ? 'rotate-90' : ''}`}
                viewBox="0 0 12 12"
                fill="none"
                stroke="currentColor"
                strokeWidth="1.5"
                strokeLinecap="round"
                strokeLinejoin="round"
              >
                <path d="M4 2l4 4-4 4" />
              </svg>
            </button>
          ) : (
            <span className="w-4 flex-shrink-0" />
          )}
          <div className="flex-1 min-w-0">
            <span className="font-mono font-bold text-sm text-[var(--color-ink)] tracking-tight">
              {item.control_number}
            </span>
            {item.description && (
              <p className="mt-1 text-sm text-[var(--color-ink-light)] leading-relaxed">
                {item.description}
              </p>
            )}
          </div>
        </div>
      </div>
      {hasChildren && open && (
        <div>
          {item.children.map((child) => (
            <TreeNode key={child.control_number} item={child} depth={depth + 1} />
          ))}
        </div>
      )}
    </div>
  );
}

export default function ResultTree({ item }: { item: ControlItem }) {
  return (
    <div className="bg-[var(--color-surface)] border border-[var(--color-border)] px-5 py-2 animate-fade-up">
      <TreeNode item={item} depth={0} />
    </div>
  );
}
