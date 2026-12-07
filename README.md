# 企业级集成 RAG 平台

[![Version](https://img.shields.io/badge/version-2.7.0-blue)](VERSION)  
**一体化 FAQ + RAG**：先走结构化问答快路径（MySQL + BM25 + Redis），未命中再走向量检索（Milvus）与大模型生成。按业务**分类目录**组织知识库（`biology`、`finance`、`law` 等），不绑定特定行业。

> 当前版本号见根目录 [`VERSION`](VERSION)。

---

## 目录

- [特性概览](#特性概览)
- [架构图与流程](#架构图与流程)
- [效果展示](#效果展示)
- [API 文档](#api-文档)
- [目录结构](#目录结构)
- [快速开始](#快速开始)
- [配置说明](#配置说明)
- [知识库与模型](#知识库与模型)
- [FAQ / 常见问题](#faq--常见问题)
- [Roadmap](#roadmap)
- [Contributing](#contributing)
- [License](#license)
- [致谢](#致谢)

---

## 特性概览

| 能力 | 说明 |
|------|------|
| **FAQ 快路径** | MySQL `jpkb` + BM25（默认阈值 ≥ 0.85）+ Redis 缓存分词与答案 |
| **RAG 路径** | 查询分类 → Milvus 检索（本地 BGE-M3 混合 / API 仅稠密）→ 重排序 → DeepSeek 等 OpenAI 兼容 LLM 流式输出 |
| **Web** | REST + WebSocket 流式对话，会话历史写入 MySQL |
| **知识入库** | 按分类文件夹上传，Docker 卷挂载，`scripts/milvus_reindex.py` / `deploy.sh --reindex` |
| **模型管理** | 权重不入 Git；`scripts/download_models.py` + `deploy.sh --pull-models` |

---

## 架构图与流程

### 部署拓扑

```mermaid
flowchart LR
  subgraph Client["客户端"]
    B[浏览器 / 调用方]
  end

  subgraph Deploy["Docker Compose"]
    WEB["rag-web<br/>Nginx + React"]
    API["rag-api<br/>FastAPI"]
    MY["rag-mysql"]
    RD["rag-redis"]
    MV["rag-milvus"]
  end

  subgraph External["外部服务（方案甲）"]
    LLM["DeepSeek / OpenAI 兼容 LLM"]
    EMB["Embedding API（可选）"]
  end

  B --> WEB
  WEB -->|/api/* 反向代理| API
  API --> MY
  API --> RD
  API --> MV
  API --> LLM
  API -.->|embedding.mode=api| EMB
```

### 问答决策流程

```mermaid
flowchart TD
  Q[用户问题] --> G{寒暄/意图?}
  G -->|命中规则| R1[固定问候语]
  G -->|否| F[BM25 + Redis/MySQL]
  F -->|相似度 ≥ 0.85| R2[返回 FAQ 答案]
  F -->|未命中| C[查询分类器]
  C --> S[检索策略<br/>默认 direct]
  S --> M[Milvus 检索 + Rerank]
  M --> L[LLM 流式生成]
  L --> H[写入会话历史]
  R1 --> END[响应客户端]
  R2 --> END
  H --> END
```

### 文本版（无 Mermaid 渲染时）

```text
浏览器 → rag-web (Nginx) → rag-api (FastAPI)
              ├─ FAQ：Redis 缓存 + MySQL (BM25)
              └─ RAG：Milvus 检索 → Rerank → LLM (DeepSeek)
```

---

## 效果展示

将演示 **PNG / GIF** 放入 [`docs/assets/`](docs/assets/) 后，下方图片会自动在 GitHub / 文档站中展示（当前为占位路径，可自行替换文件）。

| 对话主界面 | 流式回答（GIF） |
| :---: | :---: |
| ![对话界面](docs/assets/screenshot-chat.png) | ![流式回答](docs/assets/demo-stream.gif) |

**建议素材**

- `docs/assets/screenshot-chat.png`：分类筛选 + 多轮对话  
- `docs/assets/demo-stream.gif`：WebSocket `/api/stream` 逐字输出  
- `docs/assets/screenshot-faq.png`（可选）：BM25 命中 FAQ 的瞬时回复  

本地快速预览：启动服务后访问 `http://localhost`（生产 `rag-web`）或 `http://localhost:8080`（仅 API，`/docs` 调试）。

---

## API 文档

| 文档 | 地址 | 说明 |
|------|------|------|
| **Swagger UI** | 服务根路径 [`/docs`](http://localhost:8080/docs) | FastAPI 自动生成，推荐联调时使用 |
| **ReDoc** | [`/redoc`](http://localhost:8080/redoc) | 只读、适合打印式阅读 |
| **OpenAPI JSON** | [`/openapi.json`](http://localhost:8080/openapi.json) | 可导入 Postman / Apifox |

生产环境请将 `localhost:8080` 换为你的域名；经 Nginx 时一般为 `https://<域名>/docs`（需确认 `deploy/docker/nginx/default.conf` 是否转发 `/docs`）。

### 接口速览

| 方法 | 路径 | 说明 |
|------|------|------|
| `GET` | `/health` | 健康检查，含 `version`、`app` |
| `GET` | `/api/sources` | 有效知识分类列表 |
| `POST` | `/api/create_session` | 创建会话 ID |
| `POST` | `/api/query` | FAQ 同步问答；需 RAG 时 `is_streaming: true` |
| `WebSocket` | `/api/stream` | 流式问答（FAQ / RAG 统一入口） |
| `GET` | `/api/history/{session_id}` | 查询会话历史 |
| `DELETE` | `/api/history/{session_id}` | 清空会话历史 |

**`POST /api/query` 请求体示例**

```json
{
  "query": "什么是向量检索？",
  "source_filter": "finance",
  "session_id": "可选-uuid"
}
```

**WebSocket `/api/stream` 消息**

- 客户端发送：`{"query":"...", "source_filter": null, "session_id": "..."}`  
- 服务端：`type` 为 `start` | `token` | `end` | `error`

更多迁移与发布说明见 [`docs/MIGRATION_v2.5.1.md`](docs/MIGRATION_v2.5.1.md)、[`docs/MIGRATION_v2.5.0.md`](docs/MIGRATION_v2.5.0.md)、[`docs/RELEASE.md`](docs/RELEASE.md)。

---

## 目录结构

```text
RAG/
├── apps/
│   ├── api/                 # FastAPI 入口（apps.api.main:app）
│   └── cli/                 # 集成问答 CLI 封装（IntegratedQASystem）
├── domain/
│   ├── faq/                 # FAQ 领域：MySQL、Redis、BM25
│   └── knowledge/           # 知识入库、data 说明
├── integrations/            # LLM / Embedding / Rerank / OCR / 分类器客户端
├── domain/rag/              # RAG：pipeline、loaders、splitters
├── shared/                  # 配置、日志、版本
├── samples/                 # 仓库内 FAQ / 知识库样例（复制到 data/ 后索引）
├── tools/rag-lab/           # 离线评测与分类实验（非生产）
├── web/                     # React + Vite 前端（生产由 Dockerfile.web 构建）
├── deploy/
│   ├── docker-compose.yml   # rag-mysql / redis / milvus / api / web
│   ├── deploy.sh            # 拉代码、构建、--seed / --reindex / --pull-models
│   └── docker/              # Dockerfile、Nginx 配置
├── config/
│   ├── config.ini.example   # 本地配置模板（config.ini 已 gitignore）
│   ├── models.manifest.json # 可下载模型清单
│   └── profiles/            # 如 type-a.ini（API 方案）
├── scripts/
│   ├── download_models.py
│   ├── milvus_reindex.py
│   └── seed_faq.py          # FAQ CSV 导入
├── data/                    # 运行时数据（gitignore，Docker 卷挂载）
│   ├── knowledge/<分类>/    # 宿主机上传 PDF、MD、DOCX 等
│   ├── faq/                 # faq.csv 种子数据
│   └── models/              # 模型缓存（可选）
├── docs/
│   ├── assets/              # README 截图 / GIF
│   ├── MIGRATION_v2.5.0.md
│   └── RELEASE.md
├── app.py                   # 薄封装 → apps.api.main
├── apps/cli/integrated.py   # IntegratedQASystem 实现
├── VERSION
├── requirements.txt
└── README.md
```

---

## 快速开始

### 环境要求

- Python 3.10+  
- Docker & Docker Compose（生产推荐）  
- DeepSeek（或其它 OpenAI 兼容）**LLM API Key**  
- 本地全量模型约需数 GB 磁盘（`embedding.mode=api` 时可减少本地 Embedding 依赖）

### 本地开发

```bash
pip install -r requirements.txt
copy config\config.ini.example config.ini   # Windows
# 或 cp config/config.ini.example config.ini
# 配置 LLM_API_KEY 等，见 .env.example

uvicorn apps.api.main:app --host 0.0.0.0 --port 8080
# 兼容入口：uvicorn app:app --host 0.0.0.0 --port 8080

# 可选：可编辑安装，便于导入 apps/domain/shared
pip install -e .
```

React 前端：

```bash
在仓库根目录：`npm run install:web` 后 `npm run dev`；或进入 `web/`：`npm install && npm run dev`
```

开发时 Vite 将 `/api` 代理到 `8080`；生产由 `rag-web` 多阶段构建。

### 生产部署（Linux）

```bash
# 可直接 bash 运行（不依赖可执行位；git pull 后若 Permission denied 请用此方式）
cp .env.production.example .env.production
# 编辑 LLM_API_KEY、数据库密码等

bash deploy/deploy.sh --init-data-dirs
bash deploy/deploy.sh --pull-models
bash deploy/deploy.sh all --seed
# 将文件上传到 data/knowledge/<分类>/
bash deploy/deploy.sh --reindex
```

| 服务 | 默认端口 |
|------|----------|
| `rag-web` | 18080（宿主机已有 Nginx 占 80 时，见下） |
| `rag-api` | 8080 |
| `rag-mysql` | 3306 |
| `rag-redis` | 6379 |
| `rag-milvus` | 19530 |

**宿主机 Nginx 反代**（与 `srgs.conf` 等并存）：

```bash
# .env.production
RAG_HTTP_PORT=18080

# 配置文件复制到服务器
cp deploy/nginx/conf.d/rag.conf /etc/nginx/conf.d/rag.conf
# 修改 server_name，可选启用 HTTPS 段
nginx -t && systemctl reload nginx
```

公网访问走宿主机 Nginx → `127.0.0.1:18080`（`rag-web` 容器）。勿把 `rag-web` 直接绑到 80，否则会与系统 Nginx 冲突。

`deploy.sh` 默认 `git pull origin main`（可通过 `DEPLOY_GIT_BRANCH` 修改）。

---

## 配置说明

1. 复制 [`.env.example`](.env.example) → `.env`（本地）；生产复制 [`.env.production.example`](.env.production.example) → `.env.production`。根目录 `config.ini` 已弃用。可选参考 `config/config.ini.example` 了解 INI 分段含义。  
2. 知识分类与目录名一致，例如：

```bash
VALID_SOURCES=biology,finance,law,general
RAG_KNOWLEDGE_DATA_DIR=domain/knowledge/data
```

3. 常用环境变量：

| 变量 | 说明 |
|------|------|
| `LLM_API_KEY` / `DEEPSEEK_API_KEY` | 大模型（必填） |
| `LLM_BASE_URL` | 默认 `https://api.deepseek.com` |
| `RAG_KNOWLEDGE_DATA_HOST` | 宿主机知识库挂载路径 |
| `MODELS_CACHE_DIR` / `RAG_MODELS_HOST` | 模型缓存目录 |
| `MILVUS_COLLECTION_NAME` | 默认 `rag_kb_v1` |
| `EMBEDDING_MODE` | `local` / `api` / `auto` |

详见 [`.env.example`](.env.example)、[`config/profiles/type-a.ini`](config/profiles/type-a.ini)。

---

## 知识库与模型

**宿主机按分类上传**

```text
data/knowledge/
├── biology/
├── finance/
└── law/
```

**索引**

```bash
python scripts/milvus_reindex.py --all-sources
# 或 ./deploy/deploy.sh --reindex
```

**FAQ 种子**：运行时 `data/faq/faq.csv`；仓库样例 `samples/faq/JP学科知识问答.csv` → `python scripts/seed_faq.py --csv samples/faq/JP学科知识问答.csv` 或 `./deploy/deploy.sh --seed`。

**知识样例**：`samples/knowledge/general/` → 复制到 `data/knowledge/general/` 后执行 reindex。

**模型下载（不入 Git）**

```bash
pip install huggingface_hub tqdm
python scripts/download_models.py --cache var/models
```

清单见 [`config/models.manifest.json`](config/models.manifest.json)。

---

## 日志与分支监控

日志目录为 `data/logs/`（容器内 `/app/logs`），按 20MB 轮转：

| 文件 | 内容 |
|------|------|
| `app.log` | 全量运行日志，每行带 `[trace=xxxxxxxx]`，同一次提问的日志共享一个 trace |
| `route.log` | 每次提问一行 JSON：最终分支 `route`、各步骤 `steps`、Milvus 命中文件 `docs`、耗时 |

分支 `route` 取值：`greeting`（问候语短路）、`faq_redis`（Redis 缓存）、`faq_mysql`（MySQL BM25 命中）、`llm_direct`（通用知识直接调用外部大模型）、`rag_milvus`（Milvus 检索 + 大模型）、`rag_empty`（Milvus 无结果，无上下文调用大模型）、`no_answer`。

```bash
tail -f data/logs/route.log                      # 实时看每个问题走了哪个分支
docker logs -f rag-api 2>&1 | grep ROUTE         # 实时看分支决策过程
grep 'trace=5c7d63f6' data/logs/app.log          # 追某一次提问的完整日志
```

**Milvus 中已向量化的文档**：rag-api 启动时与每次 `--reindex` 结束后都会打印「Milvus 知识库清单」（每个文件的块数）；也可单独查看：

```bash
docker compose -f deploy/docker-compose.yml --project-directory . --env-file .env.production \
  run --rm rag-api python scripts/milvus_reindex.py --list
```

> 文件名以 Milvus 动态字段 `file_path` 存储，加入该字段前索引的数据显示为 `unknown`，重新 `--reindex` 后即可看到文件名。

---

## FAQ / 常见问题

**Q：BM25 一直不命中，全部走 RAG？**  
A：检查 MySQL `jpkb` 是否有数据、`scripts/seed_faq.py` 是否执行成功；阈值默认 0.85，可在调用 `BM25Search.search` 时调整。清空 Redis 中 `qa_*` 键可强制从 MySQL 重建分词缓存。

**Q：切换 `embedding.mode=api` 后检索为空？**  
A：API 模式使用**仅稠密向量**的集合 schema，需使用匹配的 `MILVUS_COLLECTION_NAME` 并**重新执行 reindex**，勿与本地 BGE-M3 混合集合混用。

**Q：Windows 下 `python` 找不到？**  
A：使用 `py -3`；生产部署建议在 Linux + Docker 环境执行 `deploy.sh`。

**Q：模型太大不想提交 Git？**  
A：权重不入 Git；使用 `MODELS_CACHE_DIR`（`var/models` 或 `data/models`）。若权重仍在旧目录 `rag_qa/models/`，请复制到 `MODELS_CACHE_DIR`，或在 `.env` 中**显式**设置 `LEGACY_MODELS_DIR`（v2.8.0 起不再自动回退）。

**Q：`/api/query` 返回「请使用 WebSocket」？**  
A：表示 FAQ 未命中，需连接 `ws://<host>/api/stream` 获取流式 RAG 答案。

**Q：前端连不上 API？**  
A：开发环境确认 Vite 代理目标端口与 `uvicorn` 一致；生产检查 Nginx `default.conf` 中 `/api` 与 WebSocket 升级头。

**Q：旧目录名 `ai_data` / `*_data` 还能用吗？**  
A：**v2.7.0 起不再自动映射**。知识目录名须与 `VALID_SOURCES` 一致（如 `general`）；若仍使用 `*_data` 仅会打日志警告，请重命名目录。

---

## Roadmap

| 阶段 | 内容 | 状态 |
|------|------|------|
| v2.5.0 M0–M2 | 目录重组、Docker、`deploy.sh`、配置与 README | ✅ 基本完成 |
| v2.5.0 M3 | `integrations/*`、Embedding API、FAQ 迁至 `domain/faq` | ✅ 基本完成 |
| v2.5.1 | 删 `mysql_qa`、env 对齐 `rag_kb_v1` + 四类知识源、清理旧 CLI/示例 | ✅ 见 [MIGRATION_v2.5.1.md](docs/MIGRATION_v2.5.1.md) |
| v2.6.0 | `rag_qa` → `domain/rag`（无兼容包） | ✅ [MIGRATION_v2.6.0.md](docs/MIGRATION_v2.6.0.md) |
| v2.6.1 | 去 `base/`、LLM 统一 `llm_client` | ✅ [MIGRATION_v2.6.1.md](docs/MIGRATION_v2.6.1.md) |
| v2.7.0 | 去 `edu_*` 通用命名 | ✅ [MIGRATION_v2.7.0.md](docs/MIGRATION_v2.7.0.md) |
| v2.8.0 | 模型路径统一、`chat_stream`、去掉默认 `rag_qa/models` 回退 | ✅ [MIGRATION_v2.8.0.md](docs/MIGRATION_v2.8.0.md) |
| v2.8.1 M4 | React 对话 UI 重构（Manus 式全屏对话、组件化） | ✅ `web/` |
| 后续 | 可选：HyDE / 子查询 / 回溯检索（默认关闭，配置开启） | 📋 计划中 |

版本与打 tag 流程见 [`docs/RELEASE.md`](docs/RELEASE.md)；变更记录见 [`CHANGELOG.md`](CHANGELOG.md)。

---

## Contributing

欢迎通过 Issue / Pull Request 参与改进。

1. Fork 本仓库，从 `main` 拉取最新代码并创建特性分支。  
2. 修改范围尽量聚焦；配置与密钥不要提交（`config.ini`、`.env*` 已忽略）。  
3. 涉及 API 行为变更时，请同步更新本 README 的「API 文档」一节或 OpenAPI 可读的接口说明。  
4. 本地自测建议：`py -3 -m py_compile` 关键模块、`uvicorn apps.api.main:app` + `/health`。  
5. 提交信息请用中文或英文完整句子，说明**为什么**改动。

大文件、模型权重请使用 `download_models.py`，不要直接进入 Git 历史。

---

## License

本项目采用 **[Apache License 2.0](LICENSE)**。

您可以在遵守许可证的前提下使用、修改与分发；详见许可证全文中的责任限制与专利授权条款。

---

## 致谢

本项目站在众多优秀开源项目与服务之上，包括但不限于：

- **[Milvus](https://milvus.io/)** — 向量数据库  
- **[BGE / FlagEmbedding](https://github.com/FlagOpen/FlagEmbedding)** — 嵌入与重排序模型（`bge-m3`、`bge-reranker-large`）  
- **[FastAPI](https://fastapi.tiangolo.com/)**、**[Uvicorn](https://www.uvicorn.org/)** — API 与服务运行时  
- **[LangChain](https://www.langchain.com/)** — 文档抽象与生态组件  
- **[Rank-BM25](https://github.com/dorianbrown/rank_bm25)**、**[jieba](https://github.com/fxsjy/jieba)** — FAQ 检索与中文分词  
- **[DeepSeek](https://www.deepseek.com/)** 及 OpenAI 兼容生态 — 默认 LLM 接入方案  

感谢所有贡献者与内部方案讨论中形成的 v2.5 架构约定（FAQ 优先、分类知识库、`rag-*` 服务命名、模型外置等）。

---

如有部署或二次开发问题，请先查阅本节 [FAQ](#faq--常见问题) 与 [`docs/MIGRATION_v2.5.0.md`](docs/MIGRATION_v2.5.0.md)。