import { useCallback, useEffect, useState } from 'react';
import { createSession, fetchHealth, fetchSources, openStream, postQuery } from '../api/chat.js';

export function useChat() {
  const [sessionId, setSessionId] = useState(null);
  const [sources, setSources] = useState([]);
  const [sourceFilter, setSourceFilter] = useState('');
  const [messages, setMessages] = useState([]);
  const [loading, setLoading] = useState(false);
  const [version, setVersion] = useState('');

  useEffect(() => {
    createSession().then(setSessionId).catch(console.error);
    fetchSources().then(setSources).catch(console.error);
    fetchHealth()
      .then((d) => setVersion(d.version || ''))
      .catch(() => {});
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
      if (!q || loading) return;
      setMessages((m) => [...m, { role: 'user', content: q }]);
      setLoading(true);

      try {
        const data = await postQuery({
          query: q,
          sourceFilter,
          sessionId,
        });
        if (sessionId !== data.session_id) setSessionId(data.session_id);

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
      sourceFilter,
      sessionId,
      appendAssistant,
      updateStreamingAssistant,
      finalizeStreamingAssistant,
    ]
  );

  const newSession = useCallback(() => {
    createSession()
      .then((id) => {
        setSessionId(id);
        setMessages([]);
      })
      .catch(console.error);
  }, []);

  const hasStreamingBubble = messages.some((m) => m.role === 'assistant' && m.streaming);

  return {
    sessionId,
    sources,
    sourceFilter,
    setSourceFilter,
    messages,
    loading,
    version,
    sendMessage,
    newSession,
    showThinking: loading && !hasStreamingBubble,
  };
}