import { useEffect, useRef, useState } from 'react';
import { useChat } from '../hooks/useChat.js';
import AboutModal from './AboutModal.jsx';
import Composer from './Composer.jsx';
import EmptyState from './EmptyState.jsx';
import { LogoMark, PlusIcon } from './Icons.jsx';
import MessageBubble from './MessageBubble.jsx';
import TypingIndicator from './TypingIndicator.jsx';

export default function ChatShell() {
  const {
    sessionId,
    sources,
    sourceFilter,
    setSourceFilter,
    messages,
    loading,
    version,
    sendMessage,
    newSession,
    showThinking,
  } = useChat();

  const [input, setInput] = useState('');
  const [aboutOpen, setAboutOpen] = useState(false);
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

  return (
    <div className="app-shell">
      <header className="app-header">
        <div className="brand">
          <span className="brand-icon">
            <LogoMark />
          </span>
          <div>
            <h1>RAG 知识助手</h1>
            <p className="session-line">
              会话 {sessionId ? `${sessionId.slice(0, 8)}…` : '连接中'}
              {version ? ` · v${version}` : ''}
            </p>
          </div>
        </div>
        <div className="header-actions">
          <button type="button" className="ghost-btn" onClick={newSession} title="新对话">
            <PlusIcon />
            <span>新对话</span>
          </button>
          <button type="button" className="ghost-btn" onClick={() => setAboutOpen(true)}>
            关于
          </button>
        </div>
      </header>

      <main className="chat-main">
        <div className="message-scroll">
          {messages.length === 0 ? (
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
          disabled={loading}
          sources={sources}
          sourceFilter={sourceFilter}
          onSourceFilterChange={setSourceFilter}
        />
      </main>

      <AboutModal open={aboutOpen} onClose={() => setAboutOpen(false)} version={version} />
    </div>
  );
}