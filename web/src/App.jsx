import { useEffect, useRef, useState } from 'react';
import { marked } from 'marked';

const API = '';

async function createSession() {
  const res = await fetch(`${API}/api/create_session`, { method: 'POST' });
  const data = await res.json();
  return data.session_id;
}

export default function App() {
  const [view, setView] = useState('chat');
  const [sessionId, setSessionId] = useState(null);
  const [sources, setSources] = useState([]);
  const [sourceFilter, setSourceFilter] = useState('');
  const [input, setInput] = useState('');
  const [messages, setMessages] = useState([]);
  const [loading, setLoading] = useState(false);
  const [version, setVersion] = useState('');
  const bottomRef = useRef(null);

  useEffect(() => {
    createSession().then(setSessionId).catch(console.error);
    fetch(`${API}/api/sources`)
      .then((r) => r.json())
      .then((d) => setSources(d.sources || []))
      .catch(console.error);
    fetch(`${API}/health`)
      .then((r) => r.json())
      .then((d) => setVersion(d.version || ''))
      .catch(() => {});
  }, []);

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: 'smooth' });
  }, [messages, loading]);

  const appendAssistant = (text) => {
    setMessages((m) => [...m, { role: 'assistant', content: text }]);
  };

  const handleSubmit = async (e) => {
    e.preventDefault();
    const q = input.trim();
    if (!q || loading) return;
    setInput('');
    setMessages((m) => [...m, { role: 'user', content: q }]);
    setLoading(true);

    try {
      const rest = await fetch(`${API}/api/query`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          query: q,
          source_filter: sourceFilter || null,
          session_id: sessionId,
        }),
      });
      const data = await rest.json();
      if (sessionId !== data.session_id) setSessionId(data.session_id);

      if (!data.is_streaming) {
        appendAssistant(data.answer);
        setLoading(false);
        return;
      }

      const proto = window.location.protocol === 'https:' ? 'wss:' : 'ws:';
      const wsUrl = `${proto}//${window.location.host}${API}/api/stream`;
      const ws = new WebSocket(wsUrl);
      let acc = '';

      ws.onopen = () => {
        ws.send(
          JSON.stringify({
            query: q,
            source_filter: sourceFilter || null,
            session_id: data.session_id,
          })
        );
      };
      ws.onmessage = (ev) => {
        const msg = JSON.parse(ev.data);
        if (msg.type === 'token' && msg.token) {
          acc += msg.token;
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
        }
        if (msg.type === 'end') {
          setMessages((m) => {
            const copy = [...m];
            const last = copy[copy.length - 1];
            if (last?.role === 'assistant') {
              copy[copy.length - 1] = { role: 'assistant', content: acc || last.content };
            }
            return copy;
          });
          ws.close();
          setLoading(false);
        }
        if (msg.type === 'error') {
          appendAssistant(`错误: ${msg.error}`);
          setLoading(false);
        }
      };
      ws.onerror = () => {
        appendAssistant('WebSocket 连接失败');
        setLoading(false);
      };
    } catch (err) {
      appendAssistant(`请求失败: ${err.message}`);
      setLoading(false);
    }
  };

  if (view === 'about') {
    return (
      <div className="layout">
        <header>
          <h1>关于</h1>
          <p>泛化 RAG 知识库问答平台 {version && `(v${version})`}</p>
        </header>
        <section className="panel">
          <p>将文档按分类放入服务端挂载目录 <code>data/knowledge/&lt;分类&gt;/</code>，执行索引后即可按 channel 检索问答。</p>
          <details open>
            <summary>能力</summary>
            <ul>
              <li>FAQ：MySQL + BM25 快路径</li>
              <li>RAG：Milvus 向量检索 + LLM 生成</li>
              <li>流式：WebSocket</li>
            </ul>
          </details>
        </section>
        <nav>
          <a href="#" onClick={(e) => { e.preventDefault(); setView('chat'); }}>返回问答</a>
        </nav>
      </div>
    );
  }

  return (
    <div className="layout">
      <header>
        <h1>Integrated RAG Platform</h1>
        <p>会话 {sessionId || '…'} {version && `· v${version}`}</p>
      </header>
      <nav>
        <a href="#" onClick={(e) => { e.preventDefault(); setView('about'); }}>关于</a>
      </nav>
      <div className="chat">
        <div className="messages">
          {messages.length === 0 && (
            <p style={{ color: 'var(--muted)' }}>请输入问题。专业问题将走 RAG 流式回答。</p>
          )}
          {messages.map((m, i) => (
            <div key={i} className={`msg ${m.role}`}>
              {m.role === 'assistant' ? (
                <div dangerouslySetInnerHTML={{ __html: marked.parse(m.content || '') }} />
              ) : (
                m.content
              )}
            </div>
          ))}
          {loading && <p className="msg assistant">思考中…</p>}
          <div ref={bottomRef} />
        </div>
        <form className="panel" onSubmit={handleSubmit}>
          <div className="row" style={{ marginBottom: '0.5rem' }}>
            <label>分类过滤</label>
            <select value={sourceFilter} onChange={(e) => setSourceFilter(e.target.value)}>
              <option value="">全部</option>
              {sources.map((s) => (
                <option key={s} value={s}>{s}</option>
              ))}
            </select>
          </div>
          <textarea
            value={input}
            onChange={(e) => setInput(e.target.value)}
            placeholder="输入问题…"
          />
          <div className="row" style={{ marginTop: '0.5rem' }}>
            <button type="submit" disabled={loading}>发送</button>
          </div>
        </form>
      </div>
    </div>
  );
}