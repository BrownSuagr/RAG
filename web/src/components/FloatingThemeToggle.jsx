import { useEffect, useState } from 'react';
import { MoonIcon, SunIcon } from './Icons.jsx';

/** 对齐 bs-admin FloatingThemeToggle：右下角圆形快捷切换浅/深 */
export default function FloatingThemeToggle({ resolved, onToggle }) {
  const [mounted, setMounted] = useState(false);

  useEffect(() => {
    setMounted(true);
  }, []);

  if (!mounted) return null;

  const isDark = resolved === 'dark';

  return (
    <button
      type="button"
      className="floating-theme-toggle"
      onClick={onToggle}
      aria-label={isDark ? '切换为浅色' : '切换为深色'}
      title={isDark ? '浅色模式' : '深色模式'}
    >
      {isDark ? <SunIcon /> : <MoonIcon />}
    </button>
  );
}