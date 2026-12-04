import { useRef } from 'react';
import { SendIcon } from './Icons.jsx';

export default function Composer({
  value,
  onChange,
  onSubmit,
  disabled,
  sources,
  sourceFilter,
  onSourceFilterChange,
}) {
  const taRef = useRef(null);

  const handleKeyDown = (e) => {
    if (e.key === 'Enter' && !e.shiftKey) {
      e.preventDefault();
      onSubmit(e);
    }
  };

  const resize = () => {
    const el = taRef.current;
    if (!el) return;
    el.style.height = 'auto';
    el.style.height = `${Math.min(el.scrollHeight, 160)}px`;
  };

  return (
    <form className="composer" onSubmit={onSubmit}>
      <div className="composer-shell">
        <div className="composer-toolbar">
          <label className="source-picker">
            <span className="sr-only">知识分类</span>
            <select
              value={sourceFilter}
              onChange={(e) => onSourceFilterChange(e.target.value)}
              disabled={disabled}
            >
              <option value="">全部分类</option>
              {sources.map((s) => (
                <option key={s} value={s}>
                  {s}
                </option>
              ))}
            </select>
          </label>
        </div>
        <div className="composer-input-row">
          <textarea
            ref={taRef}
            value={value}
            onChange={(e) => {
              onChange(e.target.value);
              resize();
            }}
            onKeyDown={handleKeyDown}
            placeholder="描述您的问题…"
            rows={1}
            disabled={disabled}
            aria-label="输入问题"
          />
          <button
            type="submit"
            className="send-btn"
            disabled={disabled || !value.trim()}
            aria-label="发送"
          >
            <SendIcon />
          </button>
        </div>
        <p className="composer-hint">Enter 发送 · Shift+Enter 换行</p>
      </div>
    </form>
  );
}