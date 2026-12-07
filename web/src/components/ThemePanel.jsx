import { useEffect, useRef, useState } from 'react';
import { ACCENTS } from '../hooks/useTheme.js';
import { MonitorIcon, MoonIcon, PaletteIcon, SunIcon } from './Icons.jsx';

const MODES = [
  { id: 'light', label: '浅色', Icon: SunIcon },
  { id: 'dark', label: '深色', Icon: MoonIcon },
  { id: 'system', label: '跟随系统', Icon: MonitorIcon },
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
        className="icon-btn"
        onClick={() => setOpen((v) => !v)}
        aria-expanded={open}
        aria-label="主题配色"
        title="主题配色"
      >
        <PaletteIcon />
      </button>
      {open && (
        <div className="theme-popover" role="dialog" aria-label="主题配色">
          <p className="theme-label">外观</p>
          <div className="segment" role="radiogroup">
            {MODES.map(({ id, label, Icon }) => (
              <button
                key={id}
                type="button"
                role="radio"
                aria-checked={mode === id}
                className={`segment-item ${mode === id ? 'is-active' : ''}`}
                onClick={() => onModeChange(id)}
              >
                <Icon />
                <span>{label}</span>
              </button>
            ))}
          </div>
          <p className="theme-label">强调色</p>
          <div className="swatches" role="radiogroup">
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
