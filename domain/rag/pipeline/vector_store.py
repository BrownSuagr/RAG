# 该脚本用于: 向量存储和检索.
# 核心流程: 文档向量生成(BGE-M3) -> 向量入库(Milvus) -> 混合检索(稠密 + 稀疏向量) -> 结果去重 -> 重排序 -> 返回精准文档.
# 常用的检索策略介绍:
#   1. 密集检索: 语义级匹配 -> '苹果关机'匹配'IPhone重启'
#   2. 稀疏检索: 关键词级过滤 -> 去合同中找'违约责任'
#   3. 多向量检索: 逐词细节对比 -> 区分'人工智能'和'AI'
# 好处: 覆盖'语义理解-快速过滤-细节对比'全场景, 适用于: 智能客服,法律文档定位,论文对比分析...

# BGE-M3模型介绍: 是一款超全能的文本'翻译器' + '搜索引擎', 能把文字转成词向量, 帮计算机快速理解和检索信息.


# 模型设备相关: 判断GPU是否可用, 为模型选择运行设备.
import torch.cuda
# 导入 Milvus 相关类，用于操作向量数据库, 例如: 客户端, 数据类型, 检索请求, 排序器
from pymilvus import MilvusClient, DataType, AnnSearchRequest, WeightedRanker
# 导入 Document 类，用于创建文档对象, 即: 统一文档数据格式(含内容 + 元数据)
from langchain_core.documents import Document
# 导入 CrossEncoder，用于重排序和 NLI 判断 -> 优化检索结果的相关性排序.
from sentence_transformers import CrossEncoder
# 导入 hashlib 模块，用于生成唯一 ID 的哈希值 -> 作为Milvus的主键.
import hashlib
import os

from shared.config import config as conf
from shared.logger import logger
from shared.model_paths import resolve_model_subdirectory
from integrations.embedding_provider import (
    create_embedding_backend,
    sparse_vector_from_row,
)


# todo 3.定义VectorStore类: 封装向量库的核心操作 -> 集合管理, 文档入库, 混合检索, 结果处理.
class VectorStore:
    # todo 3.1 初始化方法 -> 配置向量库连接, 加载模型, 初始化客户端.
    def __init__(
        self,
        collection_name=conf.MILVUS_COLLECTION_NAME,
        host=conf.MILVUS_HOST,                              # Milvus主机地址
        port=conf.MILVUS_PORT,                              # Milvus端口
        database=conf.MILVUS_DATABASE_NAME                  # Milvus数据库名
    ):
        # 1. 存储Milvus的核心设置.
        self.collection_name = collection_name
        self.host = host
        self.port = port
        self.database = database

        # 2. 初始化日志实例.
        self.logger = logger

        # 3. (扩展)选择模型运行设备 -> 优先使用GPU, 无GPU则用CPU
        self.device = 'cuda' if torch.cuda.is_available() else 'cpu'
        self.logger.info(f'使用设备: {self.device}')

        # 4. 初始化BGE-Reranker重排序模型 -> 优化检索结果相关性排序.
        # 4.1 拼接重排序模型的本地路径 (MODELS_CACHE_DIR / LEGACY_MODELS_DIR)
        reranker_path = None
        for reranker_name in ('bge-reranker-large', 'bge-reranker-v2-m3'):
            candidate = resolve_model_subdirectory(reranker_name)
            if os.path.isdir(candidate):
                reranker_path = candidate
                break
        if reranker_path is None:
            reranker_path = resolve_model_subdirectory("bge-reranker-large")
        # print(f'reranker_path: {reranker_path}')

        self.reranker = None
        if conf.RERANK_MODE not in ("off", "api"):
            self.reranker = CrossEncoder(reranker_path, device=self.device)

        # 5. Embedding backend (local BGE-M3 hybrid or API dense-only).
        self.embedder = create_embedding_backend()
        self.hybrid_sparse = bool(self.embedder.supports_sparse and conf.EMBEDDING_SUPPORTS_SPARSE)
        self.dense_dim = self.embedder.dense_dim
        self.logger.info(
            "Embedding: hybrid_sparse=%s, dense_dim=%s",
            self.hybrid_sparse,
            self.dense_dim,
        )
        # print(f'稠密向量的维度: {self.dense_dim}')  # 结果: 1024

        # 7. 初始化Milvus客户端, 建立: Milvus向量库连接.
        # uri格式: http://主机地址:端口号, db_name 指定要连接的数据库.
        uri = f"http://{self.host}:{self.port}"
        # Milvus 拒绝连接到不存在的 db_name, 新实例需先在 default 库下创建.
        if self.database and self.database != "default":
            admin = MilvusClient(uri=uri)
            if self.database not in admin.list_databases():
                admin.create_database(self.database)
                self.logger.info(f"已创建 Milvus 数据库: {self.database}")
            admin.close()
        self.client = MilvusClient(uri=uri, db_name=self.database)

        # 8. 调用'私有'方法 -> 创建新集合(若不存在) 或 加载已有集合(若存在)
        self._create_or_load_collection()


    # todo 3.2 私有方法: 创建新集合(若不存在) 或 加载已有集合(若存在)
    def _create_or_load_collection(self):
        # 1. 检查指定集合是否已存在(避免重复创建)
        if not self.client.has_collection(self.collection_name):
            # 走这里, 说明集合不存在, 需要创建集合.
            # 2. 创建集合 Schema，禁用自动 ID(手动用文档哈希作为主键)，启用动态字段
            schema = self.client.create_schema(auto_id=False, enable_dynamic_field=True)
            # 添加 ID 字段，作为主键，VARCHAR 类型，最大长度 100
            schema.add_field(field_name="id", datatype=DataType.VARCHAR, is_primary=True, max_length=100)
            # 添加文本字段，VARCHAR 类型，最大长度 65535
            schema.add_field(field_name="text", datatype=DataType.VARCHAR, max_length=65535)
            # 添加稠密向量字段，FLOAT_VECTOR 类型，维度由嵌入函数指定
            schema.add_field(field_name="dense_vector", datatype=DataType.FLOAT_VECTOR, dim=self.dense_dim)
            if self.hybrid_sparse:
                schema.add_field(field_name="sparse_vector", datatype=DataType.SPARSE_FLOAT_VECTOR)
            # 添加父块 ID 字段，VARCHAR 类型，最大长度 100
            schema.add_field(field_name="parent_id", datatype=DataType.VARCHAR, max_length=100)
            # 添加父块内容字段，VARCHAR 类型，最大长度 65535
            schema.add_field(field_name="parent_content", datatype=DataType.VARCHAR, max_length=65535)
            # 添加学科类别字段，VARCHAR 类型，最大长度 50
            schema.add_field(field_name="source", datatype=DataType.VARCHAR, max_length=50)
            # 添加时间戳字段，VARCHAR 类型，最大长度 50
            schema.add_field(field_name="timestamp", datatype=DataType.VARCHAR, max_length=50)

            # 3.创建索引参数对象
            index_params = self.client.prepare_index_params()
            # 为稠密向量字段添加 IVF_FLAT 索引，度量类型为内积 (IP)
            index_params.add_index(
                field_name="dense_vector",
                index_name="dense_index",
                index_type="IVF_FLAT",
                metric_type="IP",
                params={"nlist": 128}
            )
            if self.hybrid_sparse:
                index_params.add_index(
                    field_name="sparse_vector",
                    index_name="sparse_index",
                    index_type="SPARSE_INVERTED_INDEX",
                    metric_type="IP",
                    params={"drop_ratio_build": 0.2},
                )

            # 4. 创建 Milvus 集合，应用定义的 Schema 和索引参数
            self.client.create_collection(collection_name=self.collection_name, schema=schema,
                                          index_params=index_params)
            # 5.记录创建集合的日志
            logger.info(f"已创建集合 {self.collection_name}")

        # 6.如果集合已存在
        else:
            # 记录加载集合的日志
            logger.info(f"已加载集合 {self.collection_name}")
        # 7. 将集合加载到内存，确保可立即查询
        self.client.load_collection(self.collection_name)


    # todo 3.3 定义函数 -> 将文档(子块) 转换为 向量并插入Milvus
    def add_documents(self, documents):
        # 1. 提取所有文档内容列表.
        texts = [doc.page_content for doc in documents]     # 格式: ['文档1内容', '文档2内容', '文档3内容']

        # 2. 使用BGE-M3模型生成文档向量.
        # 输入: 文本列表(texts)
        # 输出: 字典, 含'dense'(稠密向量) 和 'sparse'(稀疏向量)
        embeddings = self.embedder.encode(texts)

        # 3. 初始化空列表.
        data = []

        # 4. 遍历每个文档, 组装插入数据(i -> 文档索引, doc是当前的Document对象)
        for i, doc in enumerate(documents):
            # 4.1 生成文档唯一的ID -> 文档哈希值
            # encode('utf-8'):  将字符串转成字节流 -> 因为MD5哈希需要字节.
            # hexdigest():      将哈希结果转为16进制字符串(32位, 适合作为ID)
            text_hash = hashlib.md5(doc.page_content.encode('utf-8')).hexdigest()
            row = {
                "id": text_hash,
                "text": doc.page_content,
                "dense_vector": embeddings["dense"][i],
                "parent_id": doc.metadata["parent_id"],
                "parent_content": doc.metadata["parent_content"],
                "source": doc.metadata.get("source", "unknown"),
                "timestamp": doc.metadata.get("timestamp", "unknown"),
                # 动态字段 (enable_dynamic_field=True), 无需变更已有集合 schema.
                "file_path": doc.metadata.get("file_path", ""),
            }
            if self.hybrid_sparse:
                row["sparse_vector"] = sparse_vector_from_row(embeddings, i)
            data.append(row)

        # 5. 插入数据到Milvus -> 仅当data非空时执行.
        if data:
            # 使用upsert操作: 相同ID则更新, 不存在则插入(避免重复)
            self.client.upsert(collection_name=self.collection_name, data=data)
            # 立即 flush, 否则同进程内紧随其后的 query(清单统计)可能读到 0 条
            self.client.flush(self.collection_name)
            logger.info(f'已插入/更新 {len(data)} 条数据到集合 {self.collection_name}')


    # todo 3.4 定义函数 -> 混合检索(稠密 + 稀疏)  + 重排序, 返回精准父文档.
    def hybrid_search_with_rerank(self, query, k=conf.RETRIEVAL_K, source_filter=None):
        """
        该函数用于执行: 混合检索(稠密 + 稀疏向量) + 结果重排序, 返回精准父文档
        :param query: 用户查询文本, 例如: 'AI学科的课程内容是什么'
        :param k: 混合检索返回的TopK子块数量
        :param source_filter: 学科过滤条件, 例如: ai, 仅检索该学科的文档, 默认None不过滤.
        :return: 重排序后的Top-M个父文档列表(M是从conf中获取的)
        """
        query_embeddings = self.embedder.encode([query])
        dense_query_vector = query_embeddings["dense"][0]
        filter_expr = f"source == '{source_filter}'" if source_filter else ""
        output_fields = ["text", "parent_id", "parent_content", "source", "timestamp", "file_path"]

        if self.hybrid_sparse:
            sparse_query_vector = sparse_vector_from_row(query_embeddings, 0)
            dense_request = AnnSearchRequest(
                data=[dense_query_vector],
                anns_field="dense_vector",
                param={"metric_type": "IP", "params": {"nprobe": 10}},
                limit=k,
                expr=filter_expr,
            )
            sparse_request = AnnSearchRequest(
                data=[sparse_query_vector],
                anns_field="sparse_vector",
                param={"metric_type": "IP", "params": {}},
                limit=k,
                expr=filter_expr,
            )
            ranker = WeightedRanker(1.0, 0.7)
            results = self.client.hybrid_search(
                collection_name=self.collection_name,
                reqs=[dense_request, sparse_request],
                ranker=ranker,
                limit=k,
                output_fields=output_fields,
            )[0]
            sub_chunks = [self._doc_from_hit(hit["entity"]) for hit in results]
        else:
            hits = self.client.search(
                collection_name=self.collection_name,
                data=[dense_query_vector],
                anns_field="dense_vector",
                search_params={"metric_type": "IP", "params": {"nprobe": 10}},
                limit=k,
                filter=filter_expr,
                output_fields=output_fields,
            )[0]
            sub_chunks = [self._doc_from_hit(hit["entity"]) for hit in hits]
        # print(f'子块列表: {sub_chunks}, 数据量: {len(sub_chunks)}')      # [Document对象, Document对象, ...]

        # 10. 从子块中提取去重的父文档 -> 避免同一父块的多个子块重复返回.
        parent_docs = self._get_unique_parent_docs(sub_chunks)
        # print(f'(去重后)父文档列表: {parent_docs}, 数据量: {len(parent_docs)}')  # 数据量: 1

        # 11. 重排序逻辑: 父文档数量<2时跳过排序(无需优化) -> 直接返回.
        if len(parent_docs) < 2 and conf.RERANK_MODE != "api":
            return parent_docs[:conf.CANDIDATE_M]

        if conf.RERANK_MODE == "off":
            ranked_parent_docs = parent_docs
        elif conf.RERANK_MODE == "api" and parent_docs:
            ranked_parent_docs = self._rerank_via_api(query, parent_docs)
        elif parent_docs and self.reranker is not None:
            pairs = [[query, doc.page_content] for doc in parent_docs]
            scores = self.reranker.predict(pairs)
            ranked_parent_docs = [doc for _, doc in sorted(zip(scores, parent_docs), reverse=True)]
        else:
            ranked_parent_docs = parent_docs

        # 13. 返回重排序后的父文档列表 -> Top-M个父文档
        return ranked_parent_docs[:conf.CANDIDATE_M]



    def _rerank_via_api(self, query, parent_docs):
        from integrations.rerank_client import rerank_api

        texts = [doc.page_content for doc in parent_docs]
        top_n = min(conf.RERANK_CANDIDATES_TOP_N, len(texts))
        try:
            ranked = rerank_api(query, texts, top_n)
            ordered = []
            for idx, _score in ranked:
                if 0 <= idx < len(parent_docs):
                    ordered.append(parent_docs[idx])
            return ordered or parent_docs
        except Exception as e:
            self.logger.error("Rerank API failed: %s", e)
            return parent_docs

    # todo 3.5 定义函数 -> 从子块列表中提取去重的父文档.
    def _get_unique_parent_docs(self, sub_chunks):
        # 初始化集合，用于存储已处理的父块内容（去重）
        parent_contents = set()
        # 初始化列表，用于存储唯一父文档
        unique_docs = []
        # 遍历所有子块
        for chunk in sub_chunks:
            # 获取子块的父块内容，默认为子块内容
            parent_content = chunk.metadata.get("parent_content", chunk.page_content)
            # 检查父块内容是否非空且未重复
            if parent_content and parent_content not in parent_contents:
                # 创建新的 Document 对象，包含父块内容和元数据
                unique_docs.append(Document(page_content=parent_content, metadata=chunk.metadata))
                # 将父块内容添加到去重集合
                parent_contents.add(parent_content)
        # 返回去重后的父文档列表
        return unique_docs



    # todo 3.6 定义函数 -> 将Milvus结果(hit) 转换为 LangChain Document对象.
    def _doc_from_hit(self, hit):
        # 创建并返回 Document 对象，填充内容和元数据
        return Document(
            page_content=hit.get("text"),
            metadata={
                "parent_id": hit.get("parent_id"),
                "parent_content": hit.get("parent_content"),
                "source": hit.get("source"),
                "timestamp": hit.get("timestamp"),
                "file_path": hit.get("file_path"),
            }
        )

    def inventory(self, limit=16384):
        """Return {(source, file_name): chunk_count} for vectors currently in the collection."""
        counts = {}
        rows = self.client.query(
            collection_name=self.collection_name,
            filter="",
            output_fields=["source", "file_path"],
            limit=limit,
        )
        for row in rows:
            file_path = row.get("file_path") or ""
            key = (row.get("source") or "unknown", os.path.basename(file_path) or "unknown(旧索引无文件名)")
            counts[key] = counts.get(key, 0) + 1
        return counts

    def log_inventory(self, limit=16384):
        try:
            counts = self.inventory(limit=limit)
        except Exception as e:
            self.logger.warning("Milvus 知识库清单统计失败: %s", e)
            return
        total = sum(counts.values())
        suffix = f" (仅统计前 {limit} 条)" if total >= limit else ""
        self.logger.info(
            "Milvus 知识库清单: 集合 %s 共 %d 个向量块, %d 个文件%s",
            self.collection_name, total, len(counts), suffix,
        )
        for (source, file_name), n in sorted(counts.items()):
            self.logger.info("  · [%s] %s — %d 块", source, file_name, n)



# todo 4.测试代码.
if __name__ == '__main__':
    # 1. 实例化VectorStore对象 -> 自动连接Milvus, 创建/加载集合.
    vector_store = VectorStore()

    # 2.向量入库动作
    # # 2.1 定义遍历, 记录: 文档目录.
    # directory_path = '../data/ai_data'
    # # 密集向量dense -> 抓整体语义, 避免'关键词不同但是意思相近'的文本被漏掉.
    # # COLBERT -> 抓词级上下文, 解决'同词异义'的匹配问题.
    # # 稀疏向量sparse -> 抓关键词权重, 确保'特定术语'能精准命中.
    # # embedding_function.dim -> {'dense': 1024, 'colbert_vecs': 1024, 'sparse': 250002}
    # # print(f'embedding_function.dim -> {vector_store.embedding_function.dim}')
    #
    # # 2.2 获取所有的处理后的文档.
    # documents = process_documents(directory_path)       # 79个块
    # # 2.3 添加文档到Milvus中.
    # vector_store.add_documents(documents)

    # 3.混合检索 + 结果重拍, 例如: 查询'AI学科的课程内容是什么', 过滤AI学科文档.
    # query = 'LLM是什么'
    query = 'AI学科的课程内容是什么'
    # query = '你认识夯哥吗?'
    results = vector_store.hybrid_search_with_rerank(query, source_filter='ai')

    # 打印检索将诶过, 查看结果数量 和 具体内容.
    print(f'results: {results}')            # 结果列表: Document对象
    print(f'results数量: {len(results)}')    # 结果数量: 0 ~ 2区间