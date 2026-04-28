# Agentic Layer（`src/agentic_layer/`）模块说明

## 概览

`agentic_layer` 是 EverMemOS 后端里 **“面向 API 的记忆能力聚合层”**：它把多种记忆相关能力（存储、KV 拉取、检索、轻量检索、LLM 引导的 Agentic 多轮检索）封装成可复用的服务/工具，并通过 DI（依赖注入）接入外部基础设施（Mongo/Repository、Elasticsearch、Milvus、Embedding API、Rerank API、LLM Provider）。

在代码结构上，它主要由三类组件组成：

- **统一入口**：`MemoryManager`（`agentic_layer/memory_manager.py`）
- **能力服务**：`VectorizeService`（向量化）、`RerankService`（重排序）
- **数据获取服务**：`FetchMemoryService`（对接多种 Repository，将 DB 文档转换为 API DTO）
- **算法/工具函数**：`agentic_utils.py`（LLM 判断/多查询生成）、`retrieval_utils.py`（RRF/BM25/多查询融合等）

> 真实对外入口在 API Controller 中：`infra_layer/adapters/input/api/memory/memory_controller.py` 与 `infra_layer/adapters/input/api/v3/agentic_v3_controller.py` 会实例化并调用 `agentic_layer.memory_manager.MemoryManager`。

## 目录结构与职责

```
src/agentic_layer/
├── __init__.py                 # 空文件（仅作为包标识）
├── memory_manager.py           # 统一入口：memorize/fetch/retrieve/lightweight/agentic
├── fetch_mem_service.py        # 多类型记忆查询与 DTO 组装（依赖多种 Repository）
├── vectorize_service.py        # Embedding 向量化服务（DeepInfra / vLLM / OpenAI兼容）
├── rerank_service.py           # Rerank 重排序服务（DeepInfra / vLLM）
├── agentic_utils.py            # Agentic 检索的 LLM 工具：充分性判断、多查询生成、JSON解析
└── retrieval_utils.py          # 通用检索工具：BM25、RRF、多查询融合、rerank候选封装等
```

## 对外使用入口与调用链

### 1) 从 API 进入

- **V1**：`/api/v1/memories/*`
  - `MemoryController`：调用 `MemoryManager.memorize()` / `fetch_mem()` / `retrieve_mem()`
- **V3**：`/api/v3/agentic/*`
  - `AgenticV3Controller`：调用 `MemoryManager.memorize()` / `retrieve_lightweight()` / `retrieve_agentic()`

建议结合 API 文档阅读：

- `docs/api_docs/memory_api_zh.md`
- `docs/api_docs/agentic_v3_api_zh.md`

### 2) DI 扫描与 Bean 注册

`src/addon.py` 将 `agentic_layer` 纳入 DI 扫描路径（`paths_registry.add_scan_path(..., "agentic_layer")`），从而允许通过 DI 获取：

- `vectorize_service` / `vectorize_config`
- `rerank_service` / `rerank_config`
- `fetch_memory_service`

如果你在“纯脚本/测试”中直接 new `MemoryManager()`，但 **没有执行应用启动/DI 扫描初始化**，可能会在运行时遇到 `get_bean(...)` 失败。

## 核心概念与数据结构

### MemoryManager 的职责边界

`MemoryManager` 提供两条主链路：

- **写链路（Write Path）**：原始消息 → `memorize()` → 业务层提取/落库
- **读链路（Read Path）**：
  - **KV 拉取**：`fetch_mem()`（按 user_id + memory_type）
  - **检索**：
    - `retrieve_mem()`：关键词/向量/混合检索，返回 `RetrieveMemResponse`（按 group 分组）
    - `retrieve_lightweight()`：轻量级检索（Embedding/BM25/RRF），返回更“扁平”的 `dict`
    - `retrieve_agentic()`：LLM 引导的多轮检索（Round1→判断→Round2→融合→rerank）

### 记忆类型（`MemoryType`）与 fetch 服务映射

`FetchMemoryServiceImpl.find_by_user_id()` 根据 `MemoryType` 分发到不同仓储（Repository），并将 DB 文档转换为 `api_specs.memory_models.*Model`：

- **MULTIPLE**：核心记忆（CoreMemory）并转换成 `CoreMemoryModel`（支持按 version_range）
- **SEMANTIC_MEMORY**：每用户一个语义记忆文档 → `SemanticMemoryModel`
- **EPISODIC_MEMORY**：情景记忆列表 → `EpisodicMemoryModel[]`
- **BASE_MEMORY / PROFILE / PREFERENCE**：从 CoreMemory 中派生并组装对应 DTO
- **ENTITY / RELATION / BEHAVIOR_HISTORY**：从实体/关系/行为历史仓储读取 → DTO
- **PERSONAL_EVENT_LOG / PERSONAL_SEMANTIC_MEMORY**：从对应仓储读取 Projection（可减少 vector 字段传输）

同时会构造 `Metadata`：优先从 `conversation-meta` 的 `user_details` 中补充 `full_name/email/phone`（如果调用方提供了 `group_id`）。

### RetrieveMemResponse 的“分组返回”结构

`retrieve_mem_*` 最终会通过 `group_by_groupid_stratagy()` 把“hit 列表”组装为：

- `memories`: `List[Dict[group_id, List[Memory]]]`
- `scores`: `List[Dict[group_id, List[float]]]`（与 `memories` 结构对应）
- `original_data`: `List[Dict[group_id, List[dict]]]`（从 MemCell 的 `original_data` 拼回）
- `importance_scores`: `List[float]`（每个 group 的重要性）

其中 **group 的排序** 不是按检索分数，而是按 `group_importance_evidence` 计算的“重要性得分”排序：

\[
\text{importance}=\frac{\sum speak\_count + \sum refer\_count}{\sum conversation\_count}
\]

### Lightweight 检索返回结构（dict）

`retrieve_lightweight()` 返回：

- `memories`: `List[dict]`（每条包含 `score/event_id/user_id/group_id/timestamp/episode/...`）
- `count`: `int`
- `metadata`: `dict`（统计与耗时）

它和 `retrieve_mem()` 的主要区别是：

- 更偏“检索结果列表”，不做 group-by（也不拼 MemCell 原始数据）
- 数据源可选：`episode` / `event_log` / `semantic_memory` / `profile`

## 核心流程（按功能）

### A. memorize：存储链路

链路：Controller → `MemoryManager.memorize()` → `biz_layer.mem_memorize.memorize()` → 下游提取器/仓储

特点：

- 入口已经在 Controller 中做了“简单消息格式 → 内部格式”的转换（`handle_conversation_format()`）。
- `agentic_layer` 侧主要扮演“统一入口”，不直接做复杂提取逻辑。

### B. fetch_mem：KV 拉取

链路：Controller → `MemoryManager.fetch_mem()` → `FetchMemoryServiceImpl.find_by_user_id()`

特点：

- 通过 DI 获取各类 `*RawRepository`，针对 `MemoryType` 做分发。
- 对 core/semantic/episodic 等记忆做“DB 文档 → API DTO”转换。
- 会尽力在 metadata 中补齐用户信息（来自 conversation-meta）。

### C. retrieve_mem：关键词/向量/混合检索（分组返回）

#### C1. keyword（ES）

- `jieba.cut_for_search(query)` 分词 + 停用词过滤（`core.nlp.stopwords_utils.filter_stopwords`）
- 调用 `EpisodicMemoryEsRepository.multi_search(...)`
- `group_by_groupid_stratagy(source_type="es")` 组装结果

#### C2. vector（Milvus）

- 调用 `VectorizeService.get_embedding(query)` 得到 query 向量
- 按 `memory_types` 选择 Milvus repository（episodic / semantic / event_log）
- 支持时间过滤与 `radius` 阈值（相似度门槛）
- `group_by_groupid_stratagy(source_type="milvus")` 组装结果

#### C3. hybrid（ES + Milvus → rerank）

- 并行拿到 keyword_hits 与 vector_hits
- 合并为 `all_hits` 并标记 `_search_source`
- 调用 `RerankService` 对“hit 文本”进行重排序（失败则回退到简单分数排序）
- `group_by_groupid_stratagy(source_type="hybrid")` 组装结果

### D. retrieve_lightweight：轻量检索（Embedding/BM25/RRF）

该方法用于“速度优先”的场景。它直接面向 ES/Milvus 做候选召回与融合：

- **Embedding**：Milvus 向量检索（会把 limit 放大以保证候选数，最大 16384）
- **BM25**：ES 检索（jieba + 停用词过滤）
- **RRF**：融合两路结果（`agentic_layer.retrieval_utils.reciprocal_rank_fusion`）
- **语义记忆有效期过滤**：当 `data_source=semantic_memory` 且传入 `current_time`，会按 `start_time/end_time` 过滤不在有效期内的条目

### E. retrieve_agentic：LLM 引导的多轮检索

这是 agentic_layer 的“高阶检索”能力：

1. **Round 1**：`retrieve_lightweight(rrf)` 召回 Top 20
2. **Rerank**：把 Top 20 rerank 到 Top 5（用于判断）
3. **LLM 充分性判断**：`agentic_utils.check_sufficiency()`，输出 `is_sufficient / reasoning / missing_information`
4. 如果充分：直接返回 Round1
5. 如果不充分：
   - **LLM 生成多查询**：`agentic_utils.generate_multi_queries()`（2-3 个）
   - **Round 2**：并行对每个查询执行 `retrieve_lightweight(rrf)`，汇总/去重
   - 合并 Round1 + Round2（最多 40）
   - **Final Rerank**：最终 rerank 回 Top 20
6. 任意环节失败会降级回 lightweight（`agentic_fallback`）

你可以结合：

- `docs/dev_docs/agentic_retrieval_guide_zh.md`
- `docs/dev_docs/agentic_retrieve_testing_zh.md`

## 外部依赖与环境变量配置

### 1) 向量化（`vectorize_service.py`）

`VectorizeService` 使用 OpenAI 兼容 Embedding API（默认 DeepInfra，也可切 vLLM）。

常用环境变量（`VectorizeConfig.__post_init__`）：

- `VECTORIZE_PROVIDER`: `deepinfra` / `vllm`
- `VECTORIZE_API_KEY`（或 `DEEPINFRA_API_KEY`）
- `VECTORIZE_BASE_URL`（DeepInfra 默认 `https://api.deepinfra.com/v1/openai`；vLLM 默认 `http://localhost:8000/v1`）
- `VECTORIZE_MODEL`（默认 `Qwen/Qwen3-Embedding-4B`）
- `VECTORIZE_TIMEOUT` / `VECTORIZE_MAX_RETRIES`
- `VECTORIZE_BATCH_SIZE` / `VECTORIZE_MAX_CONCURRENT`
- `VECTORIZE_DIMENSIONS`（vLLM 不一定支持 `dimensions` 参数，代码里做了 client-side truncate）

### 2) 重排序（`rerank_service.py`）

`RerankService` 支持 DeepInfra 与 vLLM 两种 provider。

常用环境变量（`RerankConfig.__post_init__`）：

- `RERANK_PROVIDER`: `deepinfra` / `vllm`
- `RERANK_API_KEY`（vLLM 可用 `"EMPTY"`）
- `RERANK_BASE_URL`（DeepInfra 默认 `https://api.deepinfra.com/v1/inference`；vLLM 默认 `http://localhost:12000/score`）
- `RERANK_MODEL`（默认 `Qwen/Qwen3-Reranker-4B`）
- `RERANK_TIMEOUT` / `RERANK_MAX_RETRIES`
- `RERANK_BATCH_SIZE` / `RERANK_MAX_CONCURRENT`

### 3) LLM（Agentic 检索）

`AgenticV3Controller` 在 `/retrieve_agentic` 中创建 `memory_layer.llm.llm_provider.LLMProvider`（OpenAI 兼容接口）。

它从请求或环境变量读取：

- `LLM_API_KEY`
- `LLM_BASE_URL`
- `LLM_MODEL`

### 4) 存储与检索基础设施

`MemoryManager` 通过 DI 访问：

- Elasticsearch repositories（关键词检索）
- Milvus repositories（向量检索）
- Mongo repositories（MemCell、ConversationMeta、各类 RawRepository 等）

具体连接配置不在 `agentic_layer` 内部定义，属于 infra/component/config 范畴。

## 扩展点（如何演进这个模块）

### 扩展 1：新增一种可 fetch 的记忆类型

推荐路径：

- 在 `api_specs.memory_models` 增加 DTO/枚举项（如需）
- 在 `fetch_mem_service.py`：
  - 增加 repository 注入（或在 `_get_repositories()` 中取 bean）
  - 增加 `_convert_xxx()` 转换函数
  - 在 `find_by_user_id()` 与 `find_by_id()` 的 `match memory_type` 中加入分支

### 扩展 2：新增 lightweight 的 data_source

- 在 `_retrieve_from_vector_stores()` 中补齐：
  - Milvus/ES repository 选择
  - 字段映射（内容字段、时间过滤字段等）

### 扩展 3：替换 Embedding / Rerank 模型或接入新 provider

- 通过环境变量切换（最小改动）
- 或在 `VectorizeProvider` / `RerankProvider` 中新增枚举与解析逻辑

### 扩展 4：调整 group 重要性排序策略

- 修改 `MemoryManager._calculate_importance_score()`（注意保持返回结构不变）
- 如果希望“相关性 + 重要性”共同排序，可在 `group_by_groupid_stratagy()` 的最终排序处融合两种信号

## 常见问题与注意事项（实践层面）

- **DI 初始化依赖**：`get_vectorize_service()` / `get_rerank_service()` / `get_fetch_memory_service()` 都依赖 DI bean。脚本直接调用时要确保应用启动流程已完成扫描注册。
- **候选数上限**：Milvus 检索为了“召回足够候选”会把 limit 放大，最大 16384；线上要关注延迟与资源占用。
- **BM25 的依赖是可选的**：`retrieval_utils.build_bm25_index()` 在缺少 `nltk/rank_bm25` 时会降级为“无 BM25 结果”，融合策略会自然退化到纯 embedding。
- **RRF 去重标识差异**：
  - `retrieval_utils.reciprocal_rank_fusion()` 使用 `id(doc)` 作为唯一标识，更适合“同一进程内同一对象引用”的融合。
  - `MemoryManager.retrieve_agentic()` 的去重使用 `event_id`，更稳定（跨序列化/跨进程更安全）。
- **时间处理一致性**：项目规范建议使用 `common_utils.datetime_utils`（如 `get_now_with_timezone()` / `from_iso_format()`）。当前 `agentic_layer` 内仍有 `datetime` 直用与 `strptime`，做二次改造时建议逐步收敛到统一工具。
- **fetch_mem_service 的 stdout 打印**：`fetch_mem_service.py` 内存在 `print(...)`（非 logger），生产环境可能需要清理或替换为日志（如果你后续打算做代码整洁性治理）。

