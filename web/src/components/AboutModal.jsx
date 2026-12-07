export default function AboutModal({ open, onClose, version }) {
  if (!open) return null;

  return (
    <div className="modal-backdrop" onClick={onClose} role="presentation">
      <div
        className="modal-card"
        onClick={(e) => e.stopPropagation()}
        role="dialog"
        aria-labelledby="about-title"
      >
        <header className="modal-header">
          <h2 id="about-title">关于本平台</h2>
          <button type="button" className="ghost-btn" onClick={onClose} aria-label="关闭">
            ✕
          </button>
        </header>
        <div className="modal-body">
          <p>
            泛化 RAG + FAQ 问答平台
            {version ? ` · v${version}` : ''}
          </p>
          <p>
            将文档放入服务端 <code>data/knowledge/&lt;分类&gt;/</code>，执行索引后即可按分类检索。
          </p>
          <ul>
            <li>
              <strong>FAQ</strong>：MySQL + Redis + BM25 快路径
            </li>
            <li>
              <strong>RAG</strong>：Milvus 检索 + 重排序 + LLM
            </li>
            <li>
              <strong>对话</strong>：REST 判定 + WebSocket 流式输出
            </li>
            <li>
              <strong>历史</strong>：会话列表保存在本浏览器，内容存于服务端 MySQL
            </li>
          </ul>
        </div>
      </div>
    </div>
  );
}