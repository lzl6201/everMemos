# MongoDB 操作指南

本文档介绍如何在 EverMemOS 项目中使用 MongoDB 进行数据操作。

## 目录

1. [快速开始](#快速开始)
2. [定义文档模型](#定义文档模型)
3. [创建仓库类](#创建仓库类)
4. [基础 CRUD 操作](#基础-crud-操作)
5. [事务操作](#事务操作)
6. [高级查询](#高级查询)
7. [批量操作](#批量操作)
8. [数据库迁移](#数据库迁移)

---

## 快速开始

### 1. 配置环境变量

在 `.env` 文件中配置 MongoDB 连接信息：

```ini
# MongoDB Configuration
MONGODB_HOST=127.0.0.1
MONGODB_PORT=27017
MONGODB_USERNAME=
MONGODB_PASSWORD=
MONGODB_DATABASE=memsys
MONGODB_URI_PARAMS=
```

### 2. MongoDB 会自动初始化

应用启动时，`MongoDBLifespanProvider` 会自动：
- 连接 MongoDB
- 扫描所有 `DocumentBase` 的子类
- 初始化 Beanie ODM
- 创建索引

---

## 定义文档模型

### 基本文档模型

```python
from typing import Optional, List, Dict, Any
from core.oxm.mongo.document_base import DocumentBase
from core.oxm.mongo.audit_base import AuditBase
from pydantic import Field, ConfigDict
from pymongo import IndexModel, ASCENDING, DESCENDING

class MyDocument(DocumentBase, AuditBase):
    """
    我的文档模型
    
    继承 DocumentBase 获得基础功能
    继承 AuditBase 获得 created_at 和 updated_at 字段
    """
    
    # 必需字段
    name: str = Field(..., description="名称")
    
    # 可选字段
    description: Optional[str] = Field(default=None, description="描述")
    tags: Optional[List[str]] = Field(default=None, description="标签列表")
    metadata: Optional[Dict[str, Any]] = Field(default=None, description="元数据")
    
    # Pydantic 配置
    model_config = ConfigDict(
        collection="my_documents",  # MongoDB 集合名称
        validate_assignment=True,   # 赋值时验证
    )
    
    class Settings:
        """Beanie 设置"""
        name = "my_documents"
        indexes = [
            IndexModel([("name", ASCENDING)], name="idx_name"),
            IndexModel([("created_at", DESCENDING)], name="idx_created_at"),
        ]
        validate_on_save = True
        use_state_management = True
```

### 绑定到特定数据库

```python
class MyDocument(DocumentBase, AuditBase):
    # ... 字段定义 ...
    
    class Settings:
        bind_database = "my_custom_db"  # 绑定到特定数据库
        name = "my_documents"
```

### 只读文档模型

```python
from core.oxm.mongo.constant.annotations import ClassAnnotationKey, Toggle
from core.class_annotations.decorators import class_annotation

@class_annotation(ClassAnnotationKey.READONLY, Toggle.ENABLED)
class ReadOnlyDocument(DocumentBase):
    """只读文档，不会创建索引"""
    # ... 字段定义 ...
```

---

## 创建仓库类

### 基础仓库

```python
from core.oxm.mongo.base_repository import BaseRepository
from core.di.decorators import repository
from typing import Optional, List
from motor.motor_asyncio import AsyncIOMotorClientSession

@repository("my_document_repository", primary=True)
class MyDocumentRepository(BaseRepository[MyDocument]):
    """
    我的文档仓库
    
    继承 BaseRepository[MyDocument] 获得：
    - 基础 CRUD 操作
    - 事务管理
    - 会话管理
    """
    
    def __init__(self):
        super().__init__(MyDocument)
    
    # 可以添加自定义查询方法
    async def find_by_name(
        self, 
        name: str, 
        session: Optional[AsyncIOMotorClientSession] = None
    ) -> Optional[MyDocument]:
        """根据名称查找文档"""
        return await self.model.find_one({"name": name}, session=session)
    
    async def find_by_tags(
        self, 
        tags: List[str], 
        session: Optional[AsyncIOMotorClientSession] = None
    ) -> List[MyDocument]:
        """根据标签查找文档"""
        return await self.model.find(
            {"tags": {"$in": tags}}, 
            session=session
        ).to_list()
```

---

## 基础 CRUD 操作

### 创建（Create）

```python
# 方式 1: 使用仓库的 create 方法
repo = MyDocumentRepository()
document = MyDocument(name="测试文档", description="这是一个测试")
created = await repo.create(document)

# 方式 2: 直接使用 Beanie
document = MyDocument(name="测试文档")
await document.insert()
```

### 读取（Read）

```python
repo = MyDocumentRepository()

# 根据 ID 获取
document = await repo.get_by_id("507f1f77bcf86cd799439011")

# 使用字符串 ID（自动转换）
document = await repo.get_by_id("507f1f77bcf86cd799439011")

# 检查是否存在
exists = await repo.exists_by_id("507f1f77bcf86cd799439011")

# 自定义查询
document = await repo.find_by_name("测试文档")
documents = await repo.find_by_tags(["tag1", "tag2"])
```

### 更新（Update）

```python
repo = MyDocumentRepository()

# 方式 1: 使用仓库的 update 方法
document = await repo.get_by_id("507f1f77bcf86cd799439011")
if document:
    document.description = "更新后的描述"
    updated = await repo.update(document)

# 方式 2: 直接使用 Beanie
document.description = "更新后的描述"
await document.save()

# 方式 3: 使用 find_one_and_update
updated = await repo.model.find_one_and_update(
    {"name": "测试文档"},
    {"$set": {"description": "新描述"}}
)
```

### 删除（Delete）

```python
repo = MyDocumentRepository()

# 方式 1: 根据 ID 删除
success = await repo.delete_by_id("507f1f77bcf86cd799439011")

# 方式 2: 删除文档实例
document = await repo.get_by_id("507f1f77bcf86cd799439011")
if document:
    success = await repo.delete(document)

# 方式 3: 直接使用 Beanie
await document.delete()
```

---

## 事务操作

### 使用事务上下文管理器

```python
repo = MyDocumentRepository()

async with repo.transaction() as session:
    # 在事务中创建
    doc1 = MyDocument(name="文档1")
    await repo.create(doc1, session=session)
    
    # 在事务中更新
    doc2 = await repo.get_by_id("...", session=session)
    if doc2:
        doc2.description = "更新"
        await repo.update(doc2, session=session)
    
    # 在事务中删除
    await repo.delete_by_id("...", session=session)
    
    # 如果出现异常，事务会自动回滚
    # 如果没有异常，事务会自动提交
```

### 手动管理会话

```python
repo = MyDocumentRepository()

# 创建会话（不开启事务）
session = await repo.start_session()

try:
    # 使用会话进行操作
    doc = MyDocument(name="测试")
    await repo.create(doc, session=session)
    
    # 更多操作...
finally:
    # 手动关闭会话
    await session.end_session()
```

---

## 高级查询

### 使用 Beanie 查询构建器

```python
repo = MyDocumentRepository()

# 查找所有
all_docs = await repo.model.find_all().to_list()

# 条件查询
docs = await repo.model.find(
    {"name": {"$regex": "测试"}}
).to_list()

# 排序
docs = await repo.model.find().sort("-created_at").to_list()

# 分页
docs = await repo.model.find().skip(10).limit(20).to_list()

# 投影（只返回指定字段）
docs = await repo.model.find(
    {}, 
    projection={"name": 1, "created_at": 1}
).to_list()

# 聚合查询
pipeline = [
    {"$match": {"name": {"$regex": "测试"}}},
    {"$group": {"_id": "$type", "count": {"$sum": 1}}}
]
results = await repo.model.aggregate(pipeline).to_list()
```

### 复杂查询示例

```python
# 多条件查询
docs = await repo.model.find(
    {
        "$and": [
            {"name": {"$regex": "测试"}},
            {"tags": {"$in": ["tag1", "tag2"]}},
            {"created_at": {"$gte": datetime(2024, 1, 1)}}
        ]
    }
).sort("-created_at").limit(10).to_list()

# 文本搜索（需要创建文本索引）
docs = await repo.model.find(
    {"$text": {"$search": "关键词"}}
).to_list()
```

---

## 批量操作

### 批量创建

```python
repo = MyDocumentRepository()

documents = [
    MyDocument(name=f"文档{i}")
    for i in range(10)
]

# 批量插入
created_docs = await repo.create_batch(documents)

# 在事务中批量插入
async with repo.transaction() as session:
    created_docs = await repo.create_batch(documents, session=session)
```

### 批量更新

```python
# 使用 update_many
result = await repo.model.update_many(
    {"name": {"$regex": "旧"}},
    {"$set": {"name": "新名称"}}
)
print(f"更新了 {result.modified_count} 条记录")
```

### 批量删除

```python
# 使用 delete_many
result = await repo.model.delete_many({"tags": {"$exists": False}})
print(f"删除了 {result.deleted_count} 条记录")
```

---

## 数据库迁移

### 创建迁移文件

```bash
# 使用 CLI 工具创建迁移
python -m core.oxm.mongo.migration.cli new-migration -n add_user_index
```

### 编写迁移逻辑

编辑生成的迁移文件：

```python
from beanie import iterative_migration, free_fall_migration
from pymongo import IndexModel, ASCENDING

class Forward:
    """向前迁移"""
    
    @iterative_migration()
    async def add_new_field(self, input_document: OldModel, output_document: NewModel):
        """为每个文档添加新字段"""
        output_document.new_field = "default_value"
    
    @free_fall_migration(document_models=[MyDocument])
    async def create_indexes(self, session):
        """创建索引"""
        collection = MyDocument.get_motor_collection()
        indexes = [
            IndexModel([("new_field", ASCENDING)], name="idx_new_field")
        ]
        await collection.create_indexes(indexes)

class Backward:
    """回滚迁移"""
    
    @iterative_migration()
    async def remove_field(self, input_document: NewModel, output_document: OldModel):
        """移除新字段"""
        pass
```

### 执行迁移

```bash
# 执行所有待迁移
python -m core.oxm.mongo.migration.cli migrate

# 执行指定数量的迁移
python -m core.oxm.mongo.migration.cli migrate --distance 1

# 回滚迁移
python -m core.oxm.mongo.migration.cli migrate --backward --distance 1

# 不使用事务（适用于非副本集）
python -m core.oxm.mongo.migration.cli migrate --no-use-transaction
```

### 自动迁移

在 `.env` 中配置：

```ini
# 启动时自动执行迁移
MONGODB_RUN_MIGRATIONS_ON_STARTUP=true

# 执行迁移的数量（可选）
MONGODB_MIGRATIONS_DISTANCE=1

# 是否回滚（可选）
MONGODB_MIGRATIONS_BACKWARD=false

# 是否不使用事务（可选）
MONGODB_MIGRATIONS_NO_USE_TRANSACTION=false
```

---

## 完整示例

### 示例：用户管理

```python
# 1. 定义文档模型
class User(DocumentBase, AuditBase):
    username: str = Field(..., description="用户名")
    email: str = Field(..., description="邮箱")
    age: Optional[int] = Field(default=None, description="年龄")
    
    model_config = ConfigDict(collection="users")
    
    class Settings:
        name = "users"
        indexes = [
            IndexModel([("username", ASCENDING)], name="idx_username", unique=True),
            IndexModel([("email", ASCENDING)], name="idx_email", unique=True),
        ]

# 2. 创建仓库
@repository("user_repository", primary=True)
class UserRepository(BaseRepository[User]):
    def __init__(self):
        super().__init__(User)
    
    async def find_by_username(self, username: str) -> Optional[User]:
        return await self.model.find_one({"username": username})
    
    async def find_by_email(self, email: str) -> Optional[User]:
        return await self.model.find_one({"email": email})

# 3. 使用仓库
async def main():
    repo = UserRepository()
    
    # 创建用户
    user = User(username="john", email="john@example.com", age=25)
    created = await repo.create(user)
    print(f"创建用户: {created.id}")
    
    # 查询用户
    user = await repo.find_by_username("john")
    if user:
        print(f"找到用户: {user.email}")
    
    # 更新用户
    user.age = 26
    await repo.update(user)
    
    # 事务操作
    async with repo.transaction() as session:
        user1 = User(username="alice", email="alice@example.com")
        await repo.create(user1, session=session)
        
        user2 = User(username="bob", email="bob@example.com")
        await repo.create(user2, session=session)
        # 如果任何操作失败，两个用户都不会被创建
```

---

## 最佳实践

1. **总是使用仓库类**：通过仓库类进行数据操作，而不是直接使用 Beanie
2. **使用事务**：对于多个相关操作，使用事务确保数据一致性
3. **合理使用索引**：为常用查询字段创建索引
4. **类型安全**：利用泛型 `BaseRepository[T]` 获得类型提示
5. **错误处理**：仓库方法已经包含错误处理和日志，但业务层仍需处理异常
6. **批量操作**：对于大量数据，使用批量操作提高性能
7. **迁移管理**：使用迁移工具管理数据库结构变更

---

## 常见问题

### Q: 如何获取 MongoDB 客户端？

```python
from core.di.utils import get_bean

# 获取客户端工厂
factory = get_bean("mongodb_client_factory")

# 获取默认客户端
client_wrapper = await factory.get_default_client()
client = client_wrapper.client
```

### Q: 如何直接使用 Motor 客户端？

```python
# 从文档模型获取客户端
client = MyDocument.get_motor_client()
collection = MyDocument.get_motor_collection()

# 直接使用 Motor API
result = await collection.find_one({"name": "test"})
```

### Q: 如何处理时区？

`DocumentBase` 会自动处理时区转换，所有 `datetime` 对象都会被转换为上海时区。

### Q: 审计字段如何工作？

- 单条插入/更新：`AuditBase` 的 `@before_event` 钩子自动设置时间
- 批量插入：`DocumentBase.insert_many` 会调用 `AuditBase.prepare_for_insert_many`

---

## 参考

- [Beanie 文档](https://beanie-odm.dev/)
- [Motor 文档](https://motor.readthedocs.io/)
- [MongoDB 官方文档](https://www.mongodb.com/docs/)
