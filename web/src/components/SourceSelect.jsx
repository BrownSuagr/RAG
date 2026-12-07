import { useEffect, useRef, useState } from 'react';
import { ChevronDownIcon } from './Icons.jsx';

export default function SourceSelect({ value, onChange, sources, disabled }) {
  const [open, setOpen] = useState(false);
  const rootRef = useRef(null);

  const label =
    value && sources.includes(value) ? value : '全部分类';

  useEffect(() => {
    if (!open) return;
    const onDoc = (e) => {
      if (rootRef.current && !rootRef.current.contains(e.target)) {
        setOpen(false);
      }
    };
    const onKey = (e) => {
      if (e.key === 'Escape') setOpen(false);
    };
    document.addEventListener('mousedown', onDoc);
    document.addEventListener('keydown', onKey);
    return () => {
      document.removeEventListener('mousedown', onDoc);
      document.removeEventListener('keydown', onKey);
    };
  }, [open]);

  const pick = (next) => {
    onChange(next);
    setOpen(false);
  };

  return (
    <div
      className={`source-select${open ? ' is-open' : ''}`}
      ref={rootRef}
    >
      <button
        type="button"
        className="source-select-trigger source-picker-kimi"
        disabled={disabled}
        aria-haspopup="listbox"
        aria-expanded={open}
        aria-label="知识分类"
        onClick={() => setOpen((v) => !v)}
      >
        <span className="source-picker-label">{label}</span>
        <ChevronDownIcon />
      </button>
      {open && (
        <ul className="source-select-menu" role="listbox" aria-label="知识分类">
          <li role="presentation">
            <button
              type="button"
              role="option"
              className={`source-select-option${value === '' ? ' is-selected' : ''}`}
              aria-selected={value === ''}
              onClick={() => pick('')}
            >
              全部分类
            </button>
          </li>
          {sources.map((s) => (
            <li key={s} role="presentation">
              <button
                type="button"
                role="option"
                className={`source-select-option${value === s ? ' is-selected' : ''}`}
                aria-selected={value === s}
                onClick={() => pick(s)}
              >
                {s}
              </button>
            </li>
          ))}
        </ul>
      )}
    </div>
  );
}