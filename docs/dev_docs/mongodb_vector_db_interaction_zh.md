# MongoDB 与向量数据库数据交互流程说明

## 概览

EverMemOS 采用 **"MongoDB 作为主存储，向量数据库（Milvus/Elasticsearch）作为检索索引"** 的架构模式：

- **MongoDB**：存储完整的原始文档（包含所有字段、向量、元数据）
- **Milvus**：存储向量索引，用于语义相似度检索
- **Elasticsearch**：存储文本索引，用于关键词（BM25）检索

数据流向：
1. **写入流程**：MongoDB → 向量化 → Milvus/ES（同步写入）
2. **检索流程**：Milvus/ES 检索 → 获取 ID → 回查 MongoDB 获取完整数据

---

## 一、数据写入流程（MongoDB → 向量数据库）

### 1.1 核心写入入口

数据写入的入口在 `biz_layer/mem_memorize.py` 的 `save_memory_docs()` 函数：

```python
async def save_memory_docs(
    doc_payloads: List[MemoryDocPayload], version: Optional[str] = None
) -> Dict[MemoryType, List[Any]]:
    """通用 Doc 保存函数，按 MemoryType 枚举自动保存并同步"""
```

### 1.2 情景记忆（EpisodicMemory）写入流程

**步骤 1：保存到 MongoDB**
```python
# 1. 保存到 MongoDB（主存储）
saved_doc = await episodic_repo.append_episodic_memory(doc)
```

**步骤 2：同步到 Elasticsearch（关键词检索）**
```python
# 2. 转换为 ES 文档格式并保存
es_doc = EpisodicMemoryConverter.from_mongo(saved_doc)
await es_doc.save()
```

**步骤 3：同步到 Milvus（向量检索）**
```python
# 3. 转换为 Milvus 实体格式并插入
milvus_entity = EpisodicMemoryMilvusConverter.from_mongo(saved_doc)
if vector and len(vector) > 0:
    await episodic_milvus_repo.insert(milvus_entity, flush=False)
```

**关键点**：
- MongoDB 文档已包含 `vector` 字段（在写入前已通过 `VectorizeService` 生成）
- ES 同步会进行 jieba 分词，生成 `search_content` 字段用于 BM25 检索
- Milvus 同步会提取向量、元数据等字段，转换为 Milvus Collection 格式

### 1.3 语义记忆（SemanticMemory）和事件日志（EventLog）写入流程

使用统一的同步服务 `MemorySyncService`：

```python
# 1. 批量保存到 MongoDB
saved_semantic = await semantic_repo.create_batch(semantic_docs)

# 2. 调用同步服务批量同步到 Milvus/ES
sync_service = get_bean_by_type(MemorySyncService)
await sync_service.sync_batch_semantic_memories(
    saved_semantic, sync_to_es=True, sync_to_milvus=True
)
```

**同步服务内部逻辑**（`biz_layer/mem_sync.py`）：

```python
async def sync_semantic_memory(
    self, 
    semantic_memory: SemanticMemoryRecord,
    sync_to_es: bool = True,
    sync_to_milvus: bool = True
) -> Dict[str, int]:
    # 1. 检查是否有向量（没有则跳过）
    if not semantic_memory.vector:
        logger.warning(f"语义记忆 {semantic_memory.id} 没有 embedding，跳过同步")
        return stats
    
    # 2. 同步到 Milvus
    if sync_to_milvus:
        milvus_entity = SemanticMemoryMilvusConverter.from_mongo(semantic_memory)
        await self.semantic_milvus_repo.insert(milvus_entity, flush=False)
    
    # 3. 同步到 ES
    if sync_to_es:
        es_doc = SemanticMemoryConverter.from_mongo(semantic_memory)
        await es_doc.save()
```

---

## 二、数据转换器（Converter）

### 2.1 Milvus 转换器

**位置**：`infra_layer/adapters/out/search/milvus/converter/`

**基类**：`BaseMilvusConverter[T]`

**实现类**：
- `EpisodicMemoryMilvusConverter`：情景记忆转换
- `SemanticMemoryMilvusConverter`：语义记忆转换
- `EventLogMilvusConverter`：事件日志转换

**转换示例**（`EpisodicMemoryMilvusConverter.from_mongo()`）：

```python
@classmethod
def from_mongo(cls, source_doc: MongoEpisodicMemory) -> Dict[str, Any]:
    """从 MongoDB 文档转换为 Milvus 实体"""
    milvus_entity = {
        "id": str(source_doc.id),  # MongoDB _id → Milvus id
        "vector": source_doc.vector,  # 向量字段
        "user_id": source_doc.user_id or "",
        "group_id": getattr(source_doc, 'group_id', ""),
        "timestamp": int(source_doc.timestamp.timestamp()),  # 时间戳转整数
        "episode": source_doc.episode,  # 核心内容
        "search_content": cls._build_search_content(source_doc),  # JSON 字符串
        "metadata": json.dumps(cls._build_detail(source_doc), ensure_ascii=False),  # 元数据 JSON
        # ... 其他字段
    }
    return milvus_entity
```

**关键转换逻辑**：
- **ID 映射**：MongoDB `_id` → Milvus `id`（字符串格式）
- **时间戳**：`datetime` → Unix 时间戳（整数）
- **元数据**：复杂字段（如 `subject`, `summary`, `keywords`）打包到 `metadata` JSON 字段
- **搜索内容**：文本内容组合为 `search_content` JSON 数组（用于后续可能的文本检索）

### 2.2 Elasticsearch 转换器

**位置**：`infra_layer/adapters/out/search/elasticsearch/converter/`

**基类**：`BaseEsConverter[T]`

**实现类**：
- `EpisodicMemoryConverter`：情景记忆转换
- `SemanticMemoryConverter`：语义记忆转换
- `EventLogConverter`：事件日志转换

**转换示例**（`EpisodicMemoryConverter.from_mongo()`）：

```python
@classmethod
def from_mongo(cls, source_doc: MongoEpisodicMemory) -> EpisodicMemoryDoc:
    """从 MongoDB 文档转换为 ES 文档"""
    # 构建搜索内容（jieba 分词）
    search_content = cls._build_search_content(source_doc)
    
    es_doc = EpisodicMemoryDoc(
        meta={'id': str(source_doc.id)},  # ES _id = MongoDB _id（幂等性）
        event_id=str(source_doc.id),
        user_id=source_doc.user_id,
        timestamp=source_doc.timestamp,
        episode=source_doc.episode,
        search_content=search_content,  # 分词后的搜索内容
        # ... 其他字段
    )
    return es_doc
```

**关键转换逻辑**：
- **ID 映射**：MongoDB `_id` → ES `_id`（通过 `meta={'id': ...}` 设置，确保幂等性）
- **搜索内容**：使用 jieba 分词生成 `search_content` 列表，用于 BM25 检索
- **字段映射**：MongoDB 的 `subject` → ES 的 `title`

---

## 三、数据检索流程（向量数据库 → MongoDB）

### 3.1 检索流程概览

```
用户查询
  ↓
向量化查询文本（VectorizeService）
  ↓
Milvus 向量检索 / ES 关键词检索
  ↓
获取候选结果（包含 ID、分数、部分字段）
  ↓
提取 ID 列表（event_id / memcell_event_id_list）
  ↓
批量回查 MongoDB 获取完整文档
  ↓
组装最终结果（Memory 对象 + original_data）
```

### 3.2 向量检索（Milvus）流程

**入口**：`agentic_layer/memory_manager.py` → `retrieve_mem_vector()`

**步骤 1：向量化查询**
```python
vectorize_service = get_vectorize_service()
query_vector = await vectorize_service.get_embedding(query)
```

**步骤 2：Milvus 向量搜索**
```python
milvus_repo = get_bean_by_type(EpisodicMemoryMilvusRepository)
search_results = await milvus_repo.vector_search(
    query_vector=query_vector_list,
    user_id=user_id,
    limit=top_k,
    radius=radius,  # 相似度阈值
)
```

**Milvus 返回格式**：
```python
[
    {
        "id": "507f1f77bcf86cd799439011",  # MongoDB _id
        "score": 0.92,  # 相似度分数
        "user_id": "user_123",
        "group_id": "group_456",
        "timestamp": datetime(...),
        "episode": "记忆内容...",
        "metadata": {...},  # 包含 subject, summary 等
    },
    # ...
]
```

**步骤 3：分组与回查 MongoDB**
```python
# 在 group_by_groupid_stratagy() 中：
# 1. 提取 memcell_event_id_list
memcell_event_id_list = metadata.get('memcell_event_id_list', [])

# 2. 批量获取 MemCells（从 MongoDB）
memcells_cache = await self._batch_get_memcells(all_memcell_event_ids)

# 3. 组装结果，包含 original_data
for memcell in memcells:
    original_data_by_group[group_id].append(memcell.original_data)
```

### 3.3 关键词检索（Elasticsearch）流程

**入口**：`agentic_layer/memory_manager.py` → `retrieve_mem_keyword()`

**步骤 1：分词与查询**
```python
# jieba 分词 + 停用词过滤
raw_words = list(jieba.cut_for_search(query))
query_words = filter_stopwords(raw_words, min_length=2)

# ES 多字段搜索
es_repo = get_bean_by_type(EpisodicMemoryEsRepository)
search_results = await es_repo.multi_search(
    query=query_words,
    user_id=user_id,
    size=top_k,
)
```

**ES 返回格式**：
```python
[
    {
        "_id": "507f1f77bcf86cd799439011",  # MongoDB _id
        "_score": 8.5,  # BM25 分数
        "_source": {
            "event_id": "507f1f77bcf86cd799439011",
            "user_id": "user_123",
            "episode": "记忆内容...",
            "memcell_event_id_list": ["id1", "id2", ...],
            # ...
        }
    },
    # ...
]
```

**步骤 2：分组与回查 MongoDB**
```python
# 提取 memcell_event_id_list
memcell_event_id_list = source.get('memcell_event_id_list', [])

# 批量回查 MongoDB
memcells_cache = await self._batch_get_memcells(memcell_event_id_list)
```

### 3.4 混合检索（Hybrid）流程

**入口**：`agentic_layer/memory_manager.py` → `retrieve_mem_hybrid()`

**流程**：
1. 并行执行关键词检索和向量检索
2. 合并结果并标记来源（`_search_source: 'keyword'` 或 `'vector'`）
3. 使用 Rerank 服务重排序
4. 分组并回查 MongoDB

---

## 四、批量同步脚本（运维场景）

### 4.1 Milvus 批量同步

**脚本**：`devops_scripts/data_fix/milvus_sync_episodic_memory_docs.py`

**功能**：从 MongoDB 批量读取文档，转换后批量插入到 Milvus

**使用场景**：
- 索引重建
- 数据修复
- 增量同步（基于 `days` 参数）

**示例**：
```python
async def sync_episodic_memory_docs(
    batch_size: int, limit: Optional[int], days: Optional[int]
) -> None:
    # 1. 从 MongoDB 批量获取
    mongo_docs = await mongo_repo.model.find(query_filter).skip(skip).limit(batch_size).to_list()
    
    # 2. 批量转换
    milvus_entities = []
    for mongo_doc in mongo_docs:
        milvus_entity = EpisodicMemoryMilvusConverter.from_mongo(mongo_doc)
        milvus_entities.append(milvus_entity)
    
    # 3. 批量插入 Milvus
    await collection.insert(milvus_entities)
```

### 4.2 Elasticsearch 批量同步

**脚本**：`devops_scripts/data_fix/es_sync_episodic_memory_docs.py`

**功能**：使用 ES 的 `async_streaming_bulk` 批量同步

**示例**：
```python
async def generate_actions() -> AsyncIterator[Dict[str, Any]]:
    # 从 MongoDB 读取
    mongo_docs = await query.skip(skip).limit(batch_size).to_list()
    
    for mongo_doc in mongo_docs:
        # 转换为 ES 文档
        es_doc = EpisodicMemoryConverter.from_mongo(mongo_doc)
        yield es_doc.to_dict(include_meta=True)

# 批量写入 ES
async for ok, result in async_streaming_bulk(async_client, generate_actions()):
    # 处理结果
```

---

## 五、数据一致性保证

### 5.1 写入一致性

- **同步写入**：MongoDB 写入成功后，立即同步到 Milvus/ES（同一事务或紧接执行）
- **幂等性**：ES 使用 MongoDB `_id` 作为 ES `_id`，支持重复同步（upsert 语义）
- **向量检查**：同步前检查是否有 `vector` 字段，没有则跳过（避免空向量污染索引）

### 5.2 检索一致性

- **ID 映射**：Milvus/ES 的 `id` 字段 = MongoDB 的 `_id`，确保能正确回查
- **批量回查**：使用 `_batch_get_memcells()` 批量查询，减少 MongoDB 查询次数
- **容错处理**：如果 MongoDB 中找不到对应文档，记录警告但继续处理其他结果

### 5.3 数据修复

**场景**：MongoDB 中有数据，但 Milvus/ES 中缺失

**解决方案**：
1. 使用批量同步脚本重新同步
2. 检查 MongoDB 文档是否有 `vector` 字段（没有则需要重新向量化）
3. 使用 `MemorySyncService` 手动同步单条记录

---

## 六、关键数据结构映射

### 6.1 MongoDB → Milvus 字段映射

| MongoDB 字段 | Milvus 字段 | 转换说明 |
|-------------|------------|---------|
| `_id` | `id` | 字符串格式 |
| `vector` | `vector` | 直接复制 |
| `timestamp` | `timestamp` | `datetime` → Unix 时间戳（整数） |
| `episode` | `episode` | 直接复制 |
| `subject`, `summary`, `keywords` | `metadata` | 打包为 JSON 字符串 |
| `created_at` | `created_at` | `datetime` → Unix 时间戳 |

### 6.2 MongoDB → Elasticsearch 字段映射

| MongoDB 字段 | ES 字段 | 转换说明 |
|-------------|---------|---------|
| `_id` | `_id` | 通过 `meta={'id': ...}` 设置 |
| `subject` | `title` | 字段名映射 |
| `episode` | `episode` | 直接复制 |
| `episode` + `subject` + `summary` | `search_content` | jieba 分词后组合 |
| `timestamp` | `timestamp` | 直接复制（ES 支持 datetime） |

---

## 七、性能优化策略

### 7.1 写入优化

- **批量插入**：Milvus 使用 `flush=False`，批量插入后统一 flush
- **异步同步**：MongoDB 写入成功后，异步同步到向量数据库（不阻塞主流程）
- **向量预计算**：在写入 MongoDB 前就生成向量，避免同步时重复计算

### 7.2 检索优化

- **批量回查**：使用 `_batch_get_memcells()` 批量查询 MongoDB，减少查询次数
- **字段投影**：Milvus/ES 返回的 `metadata` 已包含常用字段，减少回查需求
- **缓存策略**：对频繁查询的 MemCell 进行缓存

### 7.3 同步优化

- **增量同步**：支持基于 `days` 参数的增量同步，只同步最近的数据
- **并发控制**：批量同步时使用 `batch_size` 控制并发度，避免过载

---

## 八、常见问题与解决方案

### Q1: Milvus/ES 中数据与 MongoDB 不一致？

**原因**：
- 同步失败但未重试
- 数据修复后未重新同步

**解决**：
```bash
# 使用批量同步脚本重新同步
python -m devops_scripts.data_fix.milvus_sync_docs episodic_memory --batch-size 500
python -m devops_scripts.data_fix.es_sync_episodic_memory_docs --batch-size 500
```

### Q2: MongoDB 文档有 vector，但 Milvus 中没有？

**原因**：
- 同步时 vector 为空或格式错误
- 同步服务异常中断

**解决**：
1. 检查 MongoDB 文档的 `vector` 字段是否有效
2. 使用 `MemorySyncService.sync_semantic_memory()` 手动同步

### Q3: 检索结果中缺少 original_data？

**原因**：
- `memcell_event_id_list` 为空或 MongoDB 中找不到对应 MemCell

**解决**：
1. 检查 MongoDB 中是否存在对应的 MemCell
2. 检查 `memcell_event_id_list` 是否正确填充

### Q4: ES 搜索返回空结果，但 MongoDB 中有数据？

**原因**：
- ES 索引未同步
- `search_content` 分词问题

**解决**：
1. 重新同步 ES 索引
2. 检查 ES 文档的 `search_content` 字段是否正确分词

---

## 九、扩展点

### 9.1 新增记忆类型

如果要新增一种记忆类型，需要：

1. **创建 MongoDB 文档模型**（继承 `DocumentBase`）
2. **创建 Milvus 转换器**（继承 `BaseMilvusConverter`）
3. **创建 ES 转换器**（继承 `BaseEsConverter`）
4. **在 `save_memory_docs()` 中添加同步逻辑**
5. **创建批量同步脚本**（可选，用于运维）

### 9.2 修改同步策略

- **异步同步**：可以改为消息队列异步同步，提高写入性能
- **延迟同步**：可以延迟同步到向量数据库，减少写入压力
- **条件同步**：可以根据条件决定是否同步（如只同步重要数据）

---

## 十、总结

EverMemOS 的数据交互架构遵循 **"主从分离"** 原则：

- **MongoDB**：主存储，存储完整数据
- **Milvus/ES**：索引存储，用于快速检索

**写入流程**：MongoDB → 转换器 → Milvus/ES（同步写入）

**检索流程**：Milvus/ES 检索 → 提取 ID → 回查 MongoDB → 组装结果

这种架构的优势：
- **数据完整性**：MongoDB 作为单一数据源，保证数据完整性
- **检索性能**：向量数据库专门优化检索性能
- **灵活性**：可以独立扩展 MongoDB 和向量数据库
- **可维护性**：数据修复只需修复 MongoDB，然后重新同步索引
