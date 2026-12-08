import { useEffect, useRef, useState, useSyncExternalStore } from 'react';
import { useChat } from '../hooks/useChat.js';
import { useTheme } from '../hooks/useTheme.js';
import AboutModal from './AboutModal.jsx';
import Composer from './Composer.jsx';
import EmptyState from './EmptyState.jsx';
import HeaderThemeToggle from './HeaderThemeToggle.jsx';
import AssistantAvatar from './AssistantAvatar.jsx';
import { PanelLeftCloseIcon, PanelLeftIcon, PlusIcon } from './Icons.jsx';
import MessageBubble from './MessageBubble.jsx';
import Sidebar from './Sidebar.jsx';
import TypingIndicator from './TypingIndicator.jsx';

const MOBILE_MQ = '(max-width: 860px)';

function subscribeMobileMq(cb) {
  const mq = window.matchMedia(MOBILE_MQ);
  mq.addEventListener('change', cb);
  return () => mq.removeEventListener('change', cb);
}

function getMobileMq() {
  return window.matchMedia(MOBILE_MQ).matches;
}

function getMobileMqServer() {
  return false;
}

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
  const { resolved, toggleResolvedTheme } = useTheme();

  const [input, setInput] = useState('');
  const [aboutOpen, setAboutOpen] = useState(false);
  const [sidebarPinned, setSidebarPinned] = useState(false);
  const [sidebarHover, setSidebarHover] = useState(false);
  const [hoverSuppressed, setHoverSuppressed] = useState(false);
  const bottomRef = useRef(null);

  const isMobile = useSyncExternalStore(subscribeMobileMq, getMobileMq, getMobileMqServer);
  const sidebarVisible = sidebarPinned || (!isMobile && sidebarHover);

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

  const pickSession = (id) => {
    selectSession(id);
    setSidebarPinned(false);
    setSidebarHover(false);
  };

  const openSidebarFromHover = () => {
    if (!hoverSuppressed) setSidebarHover(true);
  };

  const toggleSidebar = () => {
    if (sidebarPinned) {
      setSidebarPinned(false);
      setHoverSuppressed(true);
      return;
    }
    if (sidebarHover) {
      setSidebarHover(false);
      setHoverSuppressed(true);
      return;
    }
    setSidebarPinned(true);
    setHoverSuppressed(false);
  };

  const leaveSidebarRail = () => {
    setSidebarHover(false);
    setHoverSuppressed(false);
  };

  const closeSidebar = () => {
    setSidebarPinned(false);
    setSidebarHover(false);
    setHoverSuppressed(true);
  };

  return (
    <div className="app-shell">
      {sidebarVisible && sidebarPinned && !isMobile && (
        <button
          type="button"
          className="sidebar-scrim"
          aria-label="关闭侧栏"
          onClick={closeSidebar}
        />
      )}

      <div
        className={`sidebar-zone ${sidebarVisible ? 'is-open' : ''}`}
        onMouseEnter={isMobile ? undefined : openSidebarFromHover}
        onMouseLeave={isMobile ? undefined : leaveSidebarRail}
      >
        {!sidebarVisible && !isMobile && (
          <div className="sidebar-hover-strip" aria-hidden />
        )}
        <div
          className={`sidebar-rail ${sidebarVisible ? 'is-open' : ''}`}
          aria-hidden={!sidebarVisible}
        >
          <div className="sidebar-rail-inner">
            <Sidebar
              sessions={sessions}
              activeId={sessionId}
              disabled={loading}
              version={version}
              onSelect={pickSession}
              onDelete={removeSession}
              onAbout={() => setAboutOpen(true)}
            />
          </div>
        </div>
      </div>

      <div className="chat-column">
        {isMobile && sidebarVisible && (
          <button
            type="button"
            className="mobile-chat-scrim"
            aria-label="关闭侧栏"
            onClick={closeSidebar}
          />
        )}
        <header className="app-header">
          <button
            type="button"
            className="topbar-icon-btn"
            onClick={toggleSidebar}
            aria-label={sidebarVisible ? '收起侧栏' : '展开侧栏'}
            aria-expanded={sidebarVisible}
          >
            {sidebarVisible ? <PanelLeftCloseIcon /> : <PanelLeftIcon />}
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
              className="topbar-icon-btn header-new-chat-btn"
              onClick={newSession}
              disabled={loading}
              aria-label="新对话"
            >
              <PlusIcon />
            </button>
            <HeaderThemeToggle
              resolved={resolved}
              onToggle={toggleResolvedTheme}
              disabled={loading}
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
                    <AssistantAvatar />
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