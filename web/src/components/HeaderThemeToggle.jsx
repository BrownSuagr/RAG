import { MoonIcon, SunIcon } from './Icons.jsx';

/** 顶栏主题切换：与 bs-admin 一致，浅色/深色二选一（显示即将切换到的模式图标） */
export default function HeaderThemeToggle({ resolved, onToggle, disabled }) {
  const isDark = resolved === 'dark';
  return (
    <button
      type="button"
      className="topbar-icon-btn"
      onClick={onToggle}
      disabled={disabled}
      aria-label={isDark ? '切换为浅色模式' : '切换为深色模式'}
      title={isDark ? '浅色模式' : '深色模式'}
    >
      {isDark ? <SunIcon /> : <MoonIcon />}
    </button>
  );
}