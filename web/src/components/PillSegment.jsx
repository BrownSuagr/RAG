import { useLayoutEffect, useRef, useState } from 'react';

/**
 * 与 bs-admin PillSegment 一致的胶囊分段控件（滑动拇指指示器）
 */
export default function PillSegment({ label, value, options, onValueChange, className = '' }) {
  const containerRef = useRef(null);
  const [indicator, setIndicator] = useState({ width: 0, left: 0 });

  const selectedIndex = Math.max(
    0,
    options.findIndex((o) => o.value === value)
  );

  useLayoutEffect(() => {
    const container = containerRef.current;
    if (!container) return undefined;

    const update = () => {
      const buttons = container.querySelectorAll('[data-segment-item]');
      const active = buttons[selectedIndex];
      if (!active) return;
      setIndicator({ width: active.offsetWidth, left: active.offsetLeft });
    };

    update();
    const ro = new ResizeObserver(update);
    ro.observe(container);
    return () => ro.disconnect();
  }, [selectedIndex, options]);

  return (
    <div className={`pill-segment-wrap ${className}`.trim()}>
      {label ? <p className="theme-label">{label}</p> : null}
      <div
        ref={containerRef}
        className="pill-segment"
        role="tablist"
        aria-label={label || '选项'}
      >
        <span
          className="pill-segment-thumb"
          aria-hidden
          style={{ width: indicator.width, left: indicator.left }}
        />
        {options.map((option) => {
          const selected = option.value === value;
          const Icon = option.Icon;
          return (
            <button
              key={option.value}
              type="button"
              role="tab"
              data-segment-item
              aria-selected={selected}
              className={`pill-segment-item ${selected ? 'is-active' : ''}`}
              onClick={() => onValueChange(option.value)}
            >
              {Icon ? <Icon /> : null}
              <span>{option.label}</span>
            </button>
          );
        })}
      </div>
    </div>
  );
}