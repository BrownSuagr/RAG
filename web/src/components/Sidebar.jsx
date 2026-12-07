import { ChatIcon, LogoMark, PlusIcon, TrashIcon } from './Icons.jsx';

const DAY = 24 * 60 * 60 * 1000;

function groupSessions(sessions) {
  const startOfToday = new Date().setHours(0, 0, 0, 0);
  const groups = [
    { label: '今天', items: [] },
    { label: '近 7 天', items: [] },
    { label: '更早', items: [] },
  ];
  for (const s of sessions) {
    if (s.updatedAt >= startOfToday) groups[0].items.push(s);
    else if (s.updatedAt >= startOfToday - 6 * DAY) groups[1].items.push(s);
    else groups[2].items.push(s);
  }
  return groups.filter((g) => g.items.length > 0);
}

export default function Sidebar({
  open,
  sessions,
  activeId,
  disabled,
  version,
  onNew,
  onSelect,
  onDelete,
  onAbout,
  onClose,
}) {
  const groups = groupSessions(sessions);

  return (
    <>
      <aside className={`sidebar ${open ? 'is-open' : ''}`} aria-label="聊天历史">
        <div className="sidebar-brand">
          <span className="brand-icon">
            <LogoMark />
          </span>
          <span className="sidebar-title">RAG 知识助手</span>
        </div>

        <button type="button" className="new-chat-btn" onClick={onNew} disabled={disabled}>
          <PlusIcon />
          <span>新对话</span>
        </button>

        <nav className="history">
          {groups.length === 0 ? (
            <p className="history-empty">暂无聊天记录，开始提问后会显示在这里。</p>
          ) : (
            groups.map((g) => (
              <section key={g.label} className="history-group">
                <h3>{g.label}</h3>
                <ul>
                  {g.items.map((s) => (
                    <li key={s.id}>
                      <div className={`history-item ${s.id === activeId ? 'is-active' : ''}`}>
                        <button
                          type="button"
                          className="history-open"
                          onClick={() => onSelect(s.id)}
                          disabled={disabled}
                          title={s.title}
                        >
                          <ChatIcon />
                          <span>{s.title || '未命名对话'}</span>
                        </button>
                        <button
                          type="button"
                          className="history-delete"
                          onClick={() => {
                            if (window.confirm('删除这条对话记录？服务端历史也会一并清除。')) onDelete(s.id);
                          }}
                          disabled={disabled}
                          aria-label="删除对话"
                        >
                          <TrashIcon />
                        </button>
                      </div>
                    </li>
                  ))}
                </ul>
              </section>
            ))
          )}
        </nav>

        <footer className="sidebar-footer">
          <button type="button" className="link-btn" onClick={onAbout}>
            关于本平台
          </button>
          {version && <span className="version-tag">v{version}</span>}
        </footer>
      </aside>
      {open && <div className="sidebar-scrim" onClick={onClose} role="presentation" />}
    </>
  );
}
