const API = '';

export async function createSession() {
  const res = await fetch(`${API}/api/create_session`, { method: 'POST' });
  if (!res.ok) throw new Error('无法创建会话');
  const data = await res.json();
  return data.session_id;
}

export async function fetchSources() {
  const res = await fetch(`${API}/api/sources`);
  if (!res.ok) return [];
  const data = await res.json();
  return data.sources || [];
}

export async function fetchHealth() {
  const res = await fetch(`${API}/health`);
  if (!res.ok) return { version: '' };
  return res.json();
}

export async function fetchHistory(sessionId) {
  const res = await fetch(`${API}/api/history/${encodeURIComponent(sessionId)}`);
  if (!res.ok) throw new Error('获取历史记录失败');
  const data = await res.json();
  return data.history || [];
}

export async function deleteHistory(sessionId) {
  const res = await fetch(`${API}/api/history/${encodeURIComponent(sessionId)}`, {
    method: 'DELETE',
  });
  if (!res.ok) throw new Error('删除历史记录失败');
}

export async function postQuery({ query, sourceFilter, sessionId }) {
  const res = await fetch(`${API}/api/query`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({
      query,
      source_filter: sourceFilter || null,
      session_id: sessionId,
    }),
  });
  if (!res.ok) throw new Error('查询请求失败');
  return res.json();
}

export function openStream({ query, sourceFilter, sessionId, onToken, onEnd, onError }) {
  const proto = window.location.protocol === 'https:' ? 'wss:' : 'ws:';
  const wsUrl = `${proto}//${window.location.host}${API}/api/stream`;
  const ws = new WebSocket(wsUrl);
  let acc = '';

  ws.onopen = () => {
    ws.send(
      JSON.stringify({
        query,
        source_filter: sourceFilter || null,
        session_id: sessionId,
      })
    );
  };

  ws.onmessage = (ev) => {
    const msg = JSON.parse(ev.data);
    if (msg.type === 'token' && msg.token) {
      acc += msg.token;
      onToken(acc);
    }
    if (msg.type === 'end') {
      onEnd(acc);
      ws.close();
    }
    if (msg.type === 'error') {
      onError(msg.error || '未知错误');
      ws.close();
    }
  };

  ws.onerror = () => onError('WebSocket 连接失败');
  return ws;
}