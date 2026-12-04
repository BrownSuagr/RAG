# 执行方案 v2.5.1 → v2.7.0

**基准版本：** `2.8.0`（v2.5–v2.8 路线图已交付；后续 M4 UI / 可选检索增强）  
**已锁定决策（2025-12）：**

| # | 决策 | 你的选择 |
|---|------|----------|
| D1 | Docker / 服务前缀 | **A** — 保持 `rag-api`、`rag-web`、`rag-mysql` 等 |
| D2 | Milvus 集合 | **B** — 使用 **`rag_kb_v1`**，**全量 reindex**（不延续 `edurag_final` 向量） |
| D3 | 知识分类 | **B** — **`VALID_SOURCES=biology,finance,law,general`**，目录与索引按新分类迁移 |
| D4 | `rag_qa` 兼容层 | **B** — **v2.6.0 一次性迁移，不保留** `rag_qa` re-export |

**目标：** 单一领域层（`domain/`）、单一配置（`.env`）、无 `mysql_qa` / 无 `rag_qa` 包名、无 `base/` 双轨、Compose 仍为 `rag-*`。

---

## 版本路线图

```mermaid
flowchart LR
  V251[v2.5.1 瘦身] --> V260[v2.6.0 domain/rag]
  V260 --> V261[v2.6.1 shared 统一]
  V261 --> V270[v2.7.0 通用命名]
```

| 版本 | Git tag | VERSION 文件 | 核心交付 |
|------|---------|--------------|----------|
| **v2.5.1** | `v2.5.1` | `2.5.1` | 删并行壳、env/分类/集合默认值对齐 D2+D3 |
| **v2.6.0** | `v2.6.0` | `2.6.0` | `rag_qa` → `domain/rag`，**删除 `rag_qa/`**（D4） |
| **v2.6.1** | `v2.6.1` | `2.6.1` | 删 `base/`，LLM 调用统一，可选 `pyproject.toml` |
| **v2.7.0** | `v2.7.0` | `2.7.0` | `edu_*` → `loaders`/`splitters`，文档与示例数据终版 |

---

## v2.5.1 — 并行清理 + 配置与数据对齐（D2、D3 前置）

### 1.1 代码与目录

| 任务 | 动作 | 验收 |
|------|------|------|
| T1 | 删除整个 **`mysql_qa/`** | 无 `mysql_qa` import；`JP学科知识问答.csv` → `data/faq/samples/` 或并入 `faq.csv` 说明 |
| T2 | 删除 **`rag_qa/main.py`** | 仅保留 `scripts/milvus_reindex.py`、`apps/cli/integrated.py`、API |
| T3 | 处理 **`rag_qa/data/ai_data`** | 文件迁至 `data/knowledge/general/`（或删除示例，由你仓库内容定） |
| T4 | 可选：`classify_data/`、`rag_assessment/` → **`tools/rag-lab/`** | 主 `requirements` 不强制依赖评测栈 |

### 1.2 环境变量（与 D2、D3 一致）

**`.env.example` / `.env.production.example` 统一为：**

```bash
MILVUS_DATABASE_NAME=rag
MILVUS_COLLECTION_NAME=rag_kb_v1

VALID_SOURCES=biology,finance,law,general
```

- 本地：用户更新 **`.env`** / **`.env.production`**（gitignore），勿再使用 `itcast` / `edurag_final` / `ai,java,...`。
- **`config/data-sources.example.json`** 已与 D3 一致，保持不动。
- **`config/config.ini.example`**：顶部标注 **deprecated**，字段与 `.env` 对照表即可。

### 1.3 知识库宿主机目录（D3）

```text
data/knowledge/
├── biology/
├── finance/
├── law/
└── general/          # 由原 ai_data 等迁入的通用文档放这里
```

`deploy.sh --init-data-dirs` 创建的子目录与 `VALID_SOURCES` 一致（已支持 json 配置）。

### 1.4 Milvus 切换（D2）— 运维步骤（随 v2.5.1 发布说明执行）

1. 备份（可选）：导出旧集合 `edurag_final` 或 mysqldump FAQ，仅备查。  
2. 更新 env 为 **`rag_kb_v1`**。  
3. 若旧集合存在：在 Milvus 中 **drop `edurag_final`** 或保留不用（避免应用误连）。  
4. 执行全量索引：

```bash
python scripts/milvus_reindex.py --all-sources
# 或 ./deploy/deploy.sh --reindex
```

5. 验证：`curl /health` + 抽样 WS 问答命中 `biology` 等 filter。

### 1.5 Redis / MySQL（FAQ）

- BM25 缓存键与 **`jpkb` 表内容**仍有效；若 FAQ CSV 学科列仍为旧「学科名称」，seed 脚本列映射与 **`general`** 等对齐。  
- 切换分类后建议：**清空 Redis** 中 `qa_*`、`answer:*` 或重启 Redis，避免旧分词缓存与新品类混用。

### 1.6 文档与版本

- 更新 `README.md`（目录树、FAQ、配置表、Roadmap 已完成项）。  
- `CHANGELOG.md` v2.5.1 节。  
- `VERSION` → `2.5.1`，tag `v2.5.1`。

**v2.5.1 完成标准：** 仓库无 `mysql_qa`；env 默认 D2+D3；reindex 脚本对新四类目录可跑通；Docker 服务名仍为 `rag-*`（D1）。

---

## v2.6.0 — `rag_qa` 并入 `domain`（D4：无兼容包）

### 2.1 目标包结构

```text
domain/
├── faq/                    # 已有
├── knowledge/
│   ├── ingest.py
│   └── data/README.md
└── rag/
    ├── __init__.py         # VectorStore, RAGSystem, RAGPrompts
    ├── pipeline/
    │   ├── document_processor.py
    │   ├── vector_store.py
    │   ├── rag_service.py  # 原 rag_system.py（类名可仍 RAGSystem）
    │   ├── prompts.py
    │   ├── strategy_selector.py
    │   └── query_classifier.py
    ├── loaders/              # 原 edu_document_loaders/*
    └── splitters/            # 原 edu_text_spliter/*
```

**注意：** 本版本 **不保留** `rag_qa/` 目录（D4）；所有 import 在同一 PR/发布内改完。

### 2.2 Import 迁移表（必须一次性改完）

| 原 import | 新 import |
|-----------|-----------|
| `from rag_qa import VectorStore, RAGSystem` | `from domain.rag import VectorStore, RAGSystem` |
| `from rag_qa.core.vector_store import VectorStore` | `from domain.rag.pipeline.vector_store import VectorStore` |
| `from rag_qa.core.document_processor import process_documents` | `from domain.rag.pipeline.document_processor import process_documents` |
| `from rag_qa.core.query_classifier import QueryClassifier` | `from domain.rag.pipeline.query_classifier import QueryClassifier` |
| `from rag_qa.edu_document_loaders...` | `from domain.rag.loaders...` |
| `integrations/embedding_provider` 中 `rag_qa/models` | 仅 **`MODELS_CACHE_DIR`** + 单版本 fallback 日志 |

涉及文件（非穷举）：  
`apps/cli/integrated.py`、`domain/knowledge/ingest.py`、`scripts/milvus_reindex.py`、`integrations/classifier_client.py`、`integrations/ocr_client.py`、`integrations/embedding_provider.py`、`shared/config.py`（`DOCUMENT_LOADERS_DIR` → `domain/rag/loaders`）。

### 2.3 模型路径

- 权重目录：**`MODELS_CACHE_DIR`**（默认 `var/models` 或 Docker `data/models`）。  
- 删除代码中对 **`PROJECT_ROOT/rag_qa/models`** 的硬编码（或保留 **一个 release** 的 warning fallback，v2.7.0 去掉）。  
- `rag_qa/models/` 目录从仓库删除（仅 README 说明下载位置）；本地磁盘权重可留在 `data/models`。

### 2.4 删除项

- 整个 **`rag_qa/`** 包（含 `__init__.py` 的 `sys.path` hack）。  
- README / MIGRATION 中所有 `rag_qa` 路径改为 `domain/rag`。

### 2.5 文档与版本

- 新增 **`docs/MIGRATION_v2.6.0.md`**（import 对照 + reindex 提醒）。  
- `VERSION` → `2.6.0`，tag `v2.6.0`。

**v2.6.0 完成标准：** `grep -r rag_qa` 仅出现在 CHANGELOG/MIGRATION 历史；`py_compile` + Docker build + reindex + API smoke 通过。

---

## v2.6.1 — 配置与基础设施统一

| 任务 | 动作 |
|------|------|
| T1 | 全库 `from base` → `from shared`；删除 **`base/`** |
| T2 | `StrategySelector` 等内部 **`call_dashscope`** 改为 `integrations.llm_client` |
| T3 | 去掉 `domain/rag` 内 `sys.path.insert` |
| T4 | 可选：根目录 **`pyproject.toml`**，`pip install -e .`，包名例：`integrated_rag` |
| T5 | `apps/cli/integrated.py` 可作为 `python -m apps.cli.integrated` 唯一 CLI 文档入口 |

`VERSION` → `2.6.1`，tag `v2.6.1`。

---

## v2.7.0 — 对外通用命名（去教育遗留）

| 任务 | 动作 |
|------|------|
| T1 | `domain/rag/loaders/edu_*.py` → 中性名（如 `pdf_loader.py`），类名去掉 Edu 前缀（可选保留别名 1 个 minor） |
| T2 | `splitters` 同理；`document_processor` 注释去「教育」 |
| T3 | README / 架构图 / `.env.example` 与 **biology/finance/law/general** 示例一致 |
| T4 | 移除 `*_data` 目录 legacy 映射（`document_processor` 中 `ai_data` → `ai`）或仅保留日志 warning 至 v2.8 |

`VERSION` → `2.7.0`，tag `v2.7.0`。

---

## D1 确认：Compose 服务名（保持不变）

`deploy/docker-compose.yml` 继续使用：

- `rag-mysql`、`rag-redis`、`rag-milvus`、`rag-api`、`rag-web`、`rag-indexer`（profile）

无需改名；仅 Python 包与领域目录按上表演进。

---

## 发布与回滚

| 版本 | 发布前检查 | 回滚要点 |
|------|------------|----------|
| v2.5.1 | env 已改；reindex 完成；Redis FAQ 缓存已清 | 恢复 env 中 `edurag_final` + 旧集合（若未 drop） |
| v2.6.0 | 无 `rag_qa` import | 回滚 tag；reindex 一般不必重做 |
| v2.6.1 | 无 `base` import | 同 v2.6.0 |
| v2.7.0 | 文档与 loader 名一致 | 纯命名，逻辑回滚风险低 |

详见 `docs/RELEASE.md`（每版本补充一节）。

---

## 与「为什么还像没整理完」的对照

| 现象 | 在本方案中何时消失 |
|------|-------------------|
| `mysql_qa` 与 `domain/faq` 双轨 | **v2.5.1** 删除 `mysql_qa` |
| `rag_qa` 大包 | **v2.6.0** → `domain/rag`，**无 re-export（D4）** |
| `edurag_final` / `ai,java,...` env | **v2.5.1** 随 D2+B3 改 env + reindex |
| `base` vs `shared` | **v2.6.1** |
| `edu_*` 命名 | **v2.7.0** |
| 服务名还带 `rag` | **D1 保留**，属产品前缀，不是遗留 |

---

## 建议实施顺序（单线程）

1. **v2.5.1** 开发合并 → 更新本机 `.env` → **reindex `rag_kb_v1`** → tag。  
2. **v2.6.0** 大块迁移（建议单独分支，CI 跑 compile + compose build）→ tag。  
3. **v2.6.1**、**v2.7.0** 按上表递进。

当前 **`VERSION`** 建议在开始 v2.5.1 时改为 `2.5.1-dev`，发布时改 `2.5.1`。