import { useRef } from 'react';
import { SendIcon } from './Icons.jsx';
import SourceSelect from './SourceSelect.jsx';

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
        <textarea
          ref={taRef}
          className="composer-input"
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
        <div className="composer-footer">
          <SourceSelect
            value={sourceFilter}
            onChange={onSourceFilterChange}
            sources={sources}
            disabled={disabled}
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
      </div>
    </form>
  );
}