import { useEffect, useRef, useState } from 'react';
import { ACCENTS } from '../hooks/useTheme.js';
import { MonitorIcon, MoonIcon, PaletteIcon, SunIcon } from './Icons.jsx';
import PillSegment from './PillSegment.jsx';

const MODE_OPTIONS = [
  { value: 'light', label: '浅色', Icon: SunIcon },
  { value: 'dark', label: '深色', Icon: MoonIcon },
  { value: 'system', label: '系统', Icon: MonitorIcon },
];

export default function ThemePanel({ mode, onModeChange, accent, onAccentChange }) {
  const [open, setOpen] = useState(false);
  const rootRef = useRef(null);

  useEffect(() => {
    if (!open) return undefined;
    const onPointer = (e) => {
      if (!rootRef.current?.contains(e.target)) setOpen(false);
    };
    const onKey = (e) => e.key === 'Escape' && setOpen(false);
    document.addEventListener('pointerdown', onPointer);
    document.addEventListener('keydown', onKey);
    return () => {
      document.removeEventListener('pointerdown', onPointer);
      document.removeEventListener('keydown', onKey);
    };
  }, [open]);

  return (
    <div className="theme-panel" ref={rootRef}>
      <button
        type="button"
        className="topbar-icon-btn"
        onClick={() => setOpen((v) => !v)}
        aria-expanded={open}
        aria-label="主题与配色"
        title="主题与配色"
      >
        <PaletteIcon />
      </button>
      {open && (
        <div className="theme-popover" role="dialog" aria-label="主题与配色">
          <PillSegment
            label="外观"
            value={mode}
            options={MODE_OPTIONS}
            onValueChange={onModeChange}
          />
          <p className="theme-label theme-label-accent">强调色</p>
          <div className="swatches" role="radiogroup" aria-label="强调色">
            {ACCENTS.map((a) => (
              <button
                key={a.id}
                type="button"
                role="radio"
                aria-checked={accent === a.id}
                className={`swatch ${accent === a.id ? 'is-active' : ''}`}
                onClick={() => onAccentChange(a.id)}
                title={a.label}
              >
                <span className="swatch-dot" style={{ background: a.swatch }} />
                <span className="swatch-name">{a.label}</span>
              </button>
            ))}
          </div>
        </div>
      )}
    </div>
  );
}