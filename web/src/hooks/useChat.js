import { useCallback, useEffect, useRef, useState } from 'react';
import {
  createSession,
  deleteHistory,
  fetchHealth,
  fetchHistory,
  fetchSources,
  openStream,
  postQuery,
} from '../api/chat.js';

// 会话列表只存于本浏览器 (无登录体系, 不在服务端暴露全量会话); 消息内容从 /api/history 拉取.
const SESSIONS_KEY = 'rag.sessions';
const ACTIVE_KEY = 'rag.activeSession';
const MAX_SESSIONS = 100;

function readSessions() {
  try {
    const list = JSON.parse(localStorage.getItem(SESSIONS_KEY) || '[]');
    return Array.isArray(list) ? list : [];
  } catch {
    return [];
  }
}

function writeStorage(key, value) {
  try {
    if (value == null) localStorage.removeItem(key);
    else localStorage.setItem(key, typeof value === 'string' ? value : JSON.stringify(value));
  } catch {
    /* storage unavailable */
  }
}

function historyToMessages(history) {
  return history.flatMap((h) => [
    { role: 'user', content: h.question },
    { role: 'assistant', content: h.answer, streaming: false },
  ]);
}

export function useChat() {
  const [sessionId, setSessionId] = useState(null);
  const [sessions, setSessions] = useState(readSessions);
  const [sources, setSources] = useState([]);
  const [sourceFilter, setSourceFilter] = useState('');
  const [messages, setMessages] = useState([]);
  const [loading, setLoading] = useState(false);
  const [historyLoading, setHistoryLoading] = useState(false);
  const [version, setVersion] = useState('');
  const openToken = useRef(0);

  useEffect(() => {
    writeStorage(SESSIONS_KEY, sessions);
  }, [sessions]);

  useEffect(() => {
    if (sessionId) writeStorage(ACTIVE_KEY, sessionId);
  }, [sessionId]);

  const startNewSession = useCallback(() => {
    openToken.current += 1;
    setMessages([]);
    setHistoryLoading(false);
    return createSession()
      .then((id) => {
        setSessionId(id);
        return id;
      })
      .catch((err) => {
        console.error(err);
        return null;
      });
  }, []);

  const openSession = useCallback((id) => {
    const token = ++openToken.current;
    setSessionId(id);
    setMessages([]);
    setHistoryLoading(true);
    fetchHistory(id)
      .then((history) => {
        if (token === openToken.current) setMessages(historyToMessages(history));
      })
      .catch((err) => {
        if (token === openToken.current) {
          setMessages([{ role: 'assistant', content: `加载历史失败: ${err.message}` }]);
        }
      })
      .finally(() => {
        if (token === openToken.current) setHistoryLoading(false);
      });
  }, []);

  useEffect(() => {
    fetchSources().then(setSources).catch(console.error);
    fetchHealth()
      .then((d) => setVersion(d.version || ''))
      .catch(() => {});
    const active = localStorage.getItem(ACTIVE_KEY);
    if (active && readSessions().some((s) => s.id === active)) openSession(active);
    else startNewSession();
  }, [openSession, startNewSession]);

  const touchSession = useCallback((id, question) => {
    setSessions((list) => {
      const existing = list.find((s) => s.id === id);
      const entry = existing
        ? { ...existing, updatedAt: Date.now() }
        : { id, title: question.slice(0, 40), updatedAt: Date.now() };
      return [entry, ...list.filter((s) => s.id !== id)].slice(0, MAX_SESSIONS);
    });
  }, []);

  const appendAssistant = useCallback((text, streaming = false) => {
    setMessages((m) => [...m, { role: 'assistant', content: text, streaming }]);
  }, []);

  const updateStreamingAssistant = useCallback((acc) => {
    setMessages((m) => {
      const copy = [...m];
      const last = copy[copy.length - 1];
      if (last?.role === 'assistant' && last.streaming) {
        copy[copy.length - 1] = { role: 'assistant', content: acc, streaming: true };
      } else {
        copy.push({ role: 'assistant', content: acc, streaming: true });
      }
      return copy;
    });
  }, []);

  const finalizeStreamingAssistant = useCallback((acc) => {
    setMessages((m) => {
      const copy = [...m];
      const last = copy[copy.length - 1];
      if (last?.role === 'assistant') {
        copy[copy.length - 1] = {
          role: 'assistant',
          content: acc || last.content,
          streaming: false,
        };
      }
      return copy;
    });
  }, []);

  const sendMessage = useCallback(
    async (text) => {
      const q = text.trim();
      if (!q || loading || historyLoading) return;
      setMessages((m) => [...m, { role: 'user', content: q }]);
      setLoading(true);

      try {
        const sid = sessionId || (await startNewSession());
        const data = await postQuery({ query: q, sourceFilter, sessionId: sid });
        if (sid !== data.session_id) setSessionId(data.session_id);
        touchSession(data.session_id, q);

        if (!data.is_streaming) {
          appendAssistant(data.answer);
          setLoading(false);
          return;
        }

        openStream({
          query: q,
          sourceFilter,
          sessionId: data.session_id,
          onToken: updateStreamingAssistant,
          onEnd: (acc) => {
            finalizeStreamingAssistant(acc);
            setLoading(false);
          },
          onError: (err) => {
            appendAssistant(`错误: ${err}`);
            setLoading(false);
          },
        });
      } catch (err) {
        appendAssistant(`请求失败: ${err.message}`);
        setLoading(false);
      }
    },
    [
      loading,
      historyLoading,
      sourceFilter,
      sessionId,
      startNewSession,
      touchSession,
      appendAssistant,
      updateStreamingAssistant,
      finalizeStreamingAssistant,
    ]
  );

  const selectSession = useCallback(
    (id) => {
      if (loading || id === sessionId) return;
      openSession(id);
    },
    [loading, sessionId, openSession]
  );

  const newSession = useCallback(() => {
    if (loading) return;
    startNewSession();
  }, [loading, startNewSession]);

  const removeSession = useCallback(
    async (id) => {
      if (loading) return;
      try {
        await deleteHistory(id);
      } catch (err) {
        console.error(err);
      }
      setSessions((list) => list.filter((s) => s.id !== id));
      if (id === sessionId) startNewSession();
    },
    [loading, sessionId, startNewSession]
  );

  const hasStreamingBubble = messages.some((m) => m.role === 'assistant' && m.streaming);

  return {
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
    showThinking: loading && !hasStreamingBubble,
  };
}
