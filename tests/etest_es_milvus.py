import asyncio
import os
import sys
import random
from datetime import datetime

# ==========================================
# 0. 环境与路径设置
# ==========================================
current_dir = os.path.dirname(os.path.abspath(__file__))
project_root = os.path.dirname(current_dir)
sys.path.append(os.path.join(project_root, "src"))

from component.milvus_client_factory import MilvusClientFactory
from component.elasticsearch_client_factory import ElasticsearchClientFactory

# 模拟配置 (通常来自 .env)
# 请确保你的 Docker 容器已启动，并且端口映射正确
os.environ["MILVUS_HOST"] = "localhost"
os.environ["MILVUS_PORT"] = "19530"
os.environ["ES_HOSTS"] = "http://localhost:19200"  # 注意 docker-compose 里映射的是 19200
os.environ["ES_USER"] = ""
os.environ["ES_PASSWORD"] = ""


async def debug_milvus():
    print("\n🟣 [Milvus] 开始测试向量数据库...")
    factory = MilvusClientFactory()

    # 1. 获取客户端
    client = factory.get_default_client()
    collection_name = "debug_demo_collection"

    try:
        # 2. 准备数据
        # 假设我们有一个 4 维的向量 (实际项目中通常是 768 或 1536 维)
        dim = 4
        if client.has_collection(collection_name):
            client.drop_collection(collection_name)

        # 3. 创建集合 (Collection)
        print(f"   -> 创建集合: {collection_name} (dim={dim})")
        client.create_collection(
            collection_name=collection_name,
            dimension=dim,
            metric_type="COSINE",  # 余弦相似度
            auto_id=False
        )

        # 4. 插入数据 (Insert)
        # 模拟两条数据：一条代表"苹果"，一条代表"香蕉"
        data = [
            {"id": 1, "vector": [0.9, 0.1, 0.0, 0.0], "text": "Apple - Red Fruit"},
            {"id": 2, "vector": [0.1, 0.9, 0.0, 0.0], "text": "Banana - Yellow Fruit"},
        ]
        res = client.insert(collection_name=collection_name, data=data)
        print(f"   -> 插入成功: {res}")

        # 5. 向量搜索 (Vector Search)
        # 搜一个接近"苹果"的向量
        query_vector = [[0.8, 0.2, 0.0, 0.0]]
        print("   -> 执行向量搜索...")
        results = client.search(
            collection_name=collection_name,
            data=query_vector,
            limit=1,
            output_fields=["text"]
        )

        for hits in results:
            for hit in hits:
                print(f"   ✅ 命中结果: id={hit['id']}, dist={hit['distance']:.4f}, content={hit['entity']['text']}")

    except Exception as e:
        print(f"❌ Milvus 错误: {e}")
    finally:
        # 清理
        if client.has_collection(collection_name):
            client.drop_collection(collection_name)
        factory.close_all_clients()


async def debug_es():
    print("\n🟢 [Elasticsearch] 开始测试全文检索引擎...")
    factory = ElasticsearchClientFactory()

    # 1. 获取客户端 (Async)
    client_wrapper = await factory.get_default_client()
    es = client_wrapper.async_client
    index_name = "debug_demo_index"

    try:
        # 2. 检查并删除旧索引
        if await es.indices.exists(index=index_name):
            await es.indices.delete(index=index_name)

        # 3. 插入文档 (Index)
        print(f"   -> 索引文档到: {index_name}")
        doc1 = {"title": "EverMemOS Guide", "content": "Memory system based on Python."}
        doc2 = {"title": "Docker Guide", "content": "Containerization technology."}

        await es.index(index=index_name, id="1", document=doc1, refresh="true")  # refresh=true 确保立即查到
        await es.index(index=index_name, id="2", document=doc2, refresh="true")

        # 4. 关键词搜索 (Keyword Search)
        keyword = "Memory"
        print(f"   -> 搜索关键词: '{keyword}'")
        resp = await es.search(index=index_name, query={"match": {"content": keyword}})

        hits = resp['hits']['hits']
        print(f"   -> 找到 {len(hits)} 条结果")
        for hit in hits:
            print(f"   ✅ 命中结果: id={hit['_id']}, score={hit['_score']:.4f}, title={hit['_source']['title']}")

    except Exception as e:
        print(f"❌ ES 错误: {e}")
    finally:
        # 清理
        if await es.indices.exists(index=index_name):
            await es.indices.delete(index=index_name)
        await factory.close_all_clients()


async def main():
    # 两个数据库演示并行或串行执行均可
    await debug_milvus()
    await debug_es()


if __name__ == "__main__":
    if os.name == 'nt':
        asyncio.set_event_loop_policy(asyncio.WindowsSelectorEventLoopPolicy())
    asyncio.run(main())