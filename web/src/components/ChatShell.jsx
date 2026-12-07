import { useEffect, useRef, useState } from 'react';
import { useChat } from '../hooks/useChat.js';
import { useTheme } from '../hooks/useTheme.js';
import AboutModal from './AboutModal.jsx';
import Composer from './Composer.jsx';
import EmptyState from './EmptyState.jsx';
import { MenuIcon, PlusIcon } from './Icons.jsx';
import MessageBubble from './MessageBubble.jsx';
import Sidebar from './Sidebar.jsx';
import ThemePanel from './ThemePanel.jsx';
import TypingIndicator from './TypingIndicator.jsx';

export default function ChatShell() {
  const {
    sessionId,
    sessions,
    sources,
    sourceFilter,
    setSourceFilter,
    messages,
    loading,
    historyLoading,
    version,
    sendMessage,
    newSession,
    selectSession,
    removeSession,
    showThinking,
  } = useChat();
  const { mode, setMode, accent, setAccent } = useTheme();

  const [input, setInput] = useState('');
  const [aboutOpen, setAboutOpen] = useState(false);
  const [sidebarOpen, setSidebarOpen] = useState(false);
  const bottomRef = useRef(null);

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: 'smooth' });
  }, [messages, showThinking]);

  const handleSubmit = async (e) => {
    e.preventDefault();
    const q = input;
    setInput('');
    await sendMessage(q);
  };

  const activeTitle = sessions.find((s) => s.id === sessionId)?.title || '新对话';
  const closeSidebarThen = (fn) => (...args) => {
    setSidebarOpen(false);
    fn(...args);
  };

  return (
    <div className="app-shell">
      <Sidebar
        open={sidebarOpen}
        sessions={sessions}
        activeId={sessionId}
        disabled={loading}
        version={version}
        onNew={closeSidebarThen(newSession)}
        onSelect={closeSidebarThen(selectSession)}
        onDelete={removeSession}
        onAbout={closeSidebarThen(() => setAboutOpen(true))}
        onClose={() => setSidebarOpen(false)}
      />

      <div className="chat-column">
        <header className="app-header">
          <button
            type="button"
            className="icon-btn only-mobile"
            onClick={() => setSidebarOpen(true)}
            aria-label="打开聊天历史"
          >
            <MenuIcon />
          </button>
          <div className="header-title">
            <h1 title={activeTitle}>{activeTitle}</h1>
            <p className="session-line">
              会话 {sessionId ? `${sessionId.slice(0, 8)}…` : '连接中'}
              {sourceFilter ? ` · 分类 ${sourceFilter}` : ''}
            </p>
          </div>
          <div className="header-actions">
            <button
              type="button"
              className="icon-btn only-mobile"
              onClick={newSession}
              disabled={loading}
              aria-label="新对话"
            >
              <PlusIcon />
            </button>
            <ThemePanel
              mode={mode}
              onModeChange={setMode}
              accent={accent}
              onAccentChange={setAccent}
            />
          </div>
        </header>

        <main className="chat-main">
          <div className="message-scroll">
            {historyLoading ? (
              <div className="history-loading">
                <TypingIndicator />
                <span>正在加载聊天记录…</span>
              </div>
            ) : messages.length === 0 ? (
              <EmptyState sources={sources} onPick={(s) => sendMessage(s)} />
            ) : (
              <div className="message-list">
                {messages.map((m, i) => (
                  <MessageBubble key={i} message={m} />
                ))}
                {showThinking && (
                  <div className="message-row is-assistant">
                    <div className="avatar" aria-hidden>
                      R
                    </div>
                    <div className="bubble bubble-assistant bubble-typing">
                      <TypingIndicator />
                    </div>
                  </div>
                )}
              </div>
            )}
            <div ref={bottomRef} />
          </div>

          <Composer
            value={input}
            onChange={setInput}
            onSubmit={handleSubmit}
            disabled={loading || historyLoading}
            sources={sources}
            sourceFilter={sourceFilter}
            onSourceFilterChange={setSourceFilter}
          />
        </main>
      </div>

      <AboutModal open={aboutOpen} onClose={() => setAboutOpen(false)} version={version} />
    </div>
  );
}
