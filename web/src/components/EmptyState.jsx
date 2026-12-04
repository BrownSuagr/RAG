const SUGGESTIONS = [
  '平台支持哪些知识分类？',
  '如何接入新的文档并建立索引？',
  'FAQ 与 RAG 分别什么时候触发？',
];

export default function EmptyState({ onPick, sources }) {
  const sourceHint =
    sources.length > 0
      ? `当前可选分类：${sources.join('、')}`
      : '可在下方选择分类过滤，或直接向全库提问';

  return (
    <div className="empty-state">
      <h2>有什么可以帮您？</h2>
      <p className="empty-lead">
        企业 FAQ 快答与 Milvus 知识库 RAG 统一在一个对话里；专业问题将流式生成回答。
      </p>
      <p className="empty-meta">{sourceHint}</p>
      <div className="suggestions">
        {SUGGESTIONS.map((s) => (
          <button key={s} type="button" className="chip" onClick={() => onPick(s)}>
            {s}
          </button>
        ))}
      </div>
    </div>
  );
}