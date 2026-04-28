import asyncio
import os
import sys
from typing import Optional

# ==========================================
# 0. 环境设置：确保能导入 src 下的代码
# ==========================================
# 获取当前脚本所在目录 (tests/)
current_dir = os.path.dirname(os.path.abspath(__file__))
# 获取项目根目录 (EverMemOS-main/)
project_root = os.path.dirname(current_dir)
# 将 src 目录加入 Python 搜索路径
sys.path.append(os.path.join(project_root, "src"))

from component.mongodb_client_factory import MongoDBClientFactory
from core.oxm.mongo.document_base import DocumentBase
from beanie import init_beanie


# ==========================================
# 1. 定义一个测试模型 (模拟业务代码)
# ==========================================
class DebugUser(DocumentBase):
    """
    一个用于演示的测试模型。
    它继承自 DocumentBase，会自动拥有 create_time, update_time 等字段
    """
    username: str
    level: int = 1
    tags: list[str] = []

    class Settings:
        # 指定 MongoDB 中的集合名为 "debug_users"
        name = "debug_users"
        # 绑定到默认数据库
        bind_database = "default"


# ==========================================
# 2. 模拟 Lifespan 的初始化与业务操作
# ==========================================
async def main():
    print("🚀 [Step 1] 开始模拟 MongoDB 流程...")

    # --- A. 配置模拟的环境变量 ---
    # 实际项目中这些通常在 .env 文件里
    os.environ["MONGODB_HOST"] = "localhost"
    os.environ["MONGODB_PORT"] = "27017"
    os.environ["MONGODB_DATABASE"] = "memsys_debug_db"  # 使用测试库

    # --- B. 初始化工厂 (Infrastructure) ---
    print("🏭 [Step 2] 初始化客户端工厂...")
    factory = MongoDBClientFactory()

    try:
        # --- C. 获取连接 (Connection) ---
        print("🔌 [Step 3] 获取数据库连接...")
        client_wrapper = await factory.get_default_client()
        print(f"   -> 连接成功: {client_wrapper.config.database}")

        # --- D. 初始化 Beanie (Binding - 也就是 Lifespan 做的事) ---
        print("🔗 [Step 4] 执行 Beanie 绑定 (模型 <-> 数据库)...")
        await init_beanie(
            database=client_wrapper.database,
            document_models=[DebugUser]  # 显式注册我们的测试模型
        )
        print("   -> 绑定完成，现在可以使用 DebugUser 类了")

        # --- E. 实际业务操作 (CRUD) ---
        print("\n📝 [Step 5] 开始执行 CRUD 操作...")

        # 1. Create (增)
        user = DebugUser(username="Neo", level=99, tags=["The One", "Hero"])
        await user.insert()
        print(f"   ✅ [Insert] 插入成功，ID: {user.id}")

        # 2. Read (查)
        found_user = await DebugUser.find_one(DebugUser.username == "Neo")
        if found_user:
            print(f"   ✅ [Find] 查找到用户: {found_user.username}, Level: {found_user.level}")

        # 3. Update (改)
        found_user.level = 100
        await found_user.save()
        print(f"   ✅ [Update] 更新等级为: {found_user.level}")

        # 4. Delete (删)
        # await found_user.delete()
        # print(f"   ✅ [Delete] 用户已删除")

    except Exception as e:
        print(f"❌ 发生错误: {e}")
        import traceback
        traceback.print_exc()
    finally:
        # --- F. 清理 ---
        print("\n🛑 [Step 6] 关闭连接...")
        await factory.close_all_clients()
        print("👋 演示结束")


if __name__ == "__main__":
    # Windows 下 asyncio 的特殊处理
    if os.name == 'nt':
        asyncio.set_event_loop_policy(asyncio.WindowsSelectorEventLoopPolicy())

    asyncio.run(main())