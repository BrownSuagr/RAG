import { useCallback, useEffect, useState } from 'react';

export const THEME_MODES = ['light', 'dark', 'system'];

export const ACCENTS = [
  { id: 'auto', label: '默认', swatch: 'linear-gradient(135deg, #d97706 50%, #34d399 50%)' },
  { id: 'amber', label: '琥珀', swatch: '#d97706' },
  { id: 'emerald', label: '翡翠', swatch: '#10b981' },
  { id: 'blue', label: '海蓝', swatch: '#2563eb' },
  { id: 'violet', label: '堇紫', swatch: '#7c3aed' },
  { id: 'rose', label: '玫红', swatch: '#e11d48' },
];

const MODE_KEY = 'theme';
const ACCENT_KEY = 'accent';

function readStored(key, allowed, fallback) {
  try {
    const v = localStorage.getItem(key);
    return allowed.includes(v) ? v : fallback;
  } catch {
    return fallback;
  }
}

function systemPrefersDark() {
  return window.matchMedia?.('(prefers-color-scheme: dark)').matches ?? false;
}

function applyTheme(mode, accent) {
  const root = document.documentElement;
  const resolved = mode === 'system' ? (systemPrefersDark() ? 'dark' : 'light') : mode;
  root.setAttribute('data-theme', resolved);
  root.setAttribute('data-accent', accent);
  root.style.colorScheme = resolved;
}

export function useTheme() {
  const [mode, setModeState] = useState(() => readStored(MODE_KEY, THEME_MODES, 'system'));
  const [accent, setAccentState] = useState(() =>
    readStored(ACCENT_KEY, ACCENTS.map((a) => a.id), 'auto')
  );

  useEffect(() => {
    applyTheme(mode, accent);
    if (mode !== 'system') return undefined;
    const mq = window.matchMedia?.('(prefers-color-scheme: dark)');
    if (!mq) return undefined;
    const onChange = () => applyTheme(mode, accent);
    mq.addEventListener('change', onChange);
    return () => mq.removeEventListener('change', onChange);
  }, [mode, accent]);

  const setMode = useCallback((m) => {
    setModeState(m);
    try {
      localStorage.setItem(MODE_KEY, m);
    } catch {
      /* storage unavailable */
    }
  }, []);

  const setAccent = useCallback((a) => {
    setAccentState(a);
    try {
      localStorage.setItem(ACCENT_KEY, a);
    } catch {
      /* storage unavailable */
    }
  }, []);

  return { mode, setMode, accent, setAccent };
}
