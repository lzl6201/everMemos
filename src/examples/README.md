# 项目核心模块示例代码

本目录包含了项目核心模块的完整示例代码，帮助你理解和使用各个核心模块。

## 目录结构

```
examples/
├── modules/              # 核心模块拆解示例（推荐从这里开始）
│   ├── 01_fastapi_routing.py      # FastAPI路由注册
│   ├── 02_dependency_injection.py # 依赖注入实现
│   ├── 03_configuration.py        # 配置管理
│   ├── 04_lifespan.py             # 生命周期管理
│   ├── 05_integration.py          # 模块整合示例
│   └── README.md                   # 模块详解文档
├── di_simple_example.py            # 依赖注入入门示例
├── di_core_concept.py              # 依赖注入核心概念
├── dependency_injection_demo.py    # 依赖注入完整演示
└── README.md                       # 本文件
```

## 推荐学习路径

### 🎯 快速入门（推荐）

如果你想快速理解整个项目的架构，建议从 **`modules/`** 目录开始：

1. **先看总览**：阅读 `modules/README.md` 了解各模块的关系
2. **逐个学习**：
   - `01_fastapi_routing.py` - 路由注册机制
   - `02_dependency_injection.py` - 依赖注入机制
   - `03_configuration.py` - 配置管理机制
   - `04_lifespan.py` - 生命周期管理机制
3. **整合理解**：`05_integration.py` 查看所有模块如何协同工作

### 📚 深入学习依赖注入

如果你想深入理解依赖注入，可以按以下顺序学习：

1. `di_simple_example.py` - 最简单的入门示例
2. `di_core_concept.py` - 核心概念演示
3. `dependency_injection_demo.py` - 完整功能演示
4. `modules/02_dependency_injection.py` - 在实际项目中的应用

## 文件说明

### 核心模块拆解（modules/）

**推荐从这里开始学习！** 每个模块都是独立的，展示项目的核心功能。

详见：`modules/README.md`

### 1. `di_simple_example.py` - 入门示例
最简单的依赖注入示例，适合初学者快速理解核心概念。

**运行方式：**
```bash
cd src
python examples/di_simple_example.py
```

**内容：**
- 定义接口和实现
- 使用装饰器注册组件
- 自动依赖注入
- 从容器获取服务

### 2. `dependency_injection_demo.py` - 完整示例
完整的依赖注入演示，包含所有高级特性。

**运行方式：**
```bash
cd src
python examples/dependency_injection_demo.py
```

**内容：**
- 传统方式 vs 依赖注入方式对比
- 接口与多实现（Primary Bean）
- 列表注入（获取所有实现）
- Mock模式（测试友好）
- 按名称获取Bean

## 依赖注入核心概念

### 什么是依赖注入？

依赖注入（Dependency Injection, DI）是一种设计模式，通过将对象的依赖关系从内部创建转为外部注入，实现了控制反转（Inversion of Control, IoC）。

**传统方式（紧耦合）：**
```python
class UserService:
    def __init__(self):
        # 自己创建依赖，导致紧耦合
        self.repository = UserRepository()
```

**依赖注入方式（松耦合）：**
```python
class UserService:
    def __init__(self, repository: UserRepository):
        # 依赖由外部注入，松耦合
        self.repository = repository
```

### 优势

1. **松耦合**：类不直接创建依赖，而是通过接口接收
2. **可测试**：可以轻松替换为Mock实现进行测试
3. **可维护**：依赖关系清晰，易于修改和扩展
4. **可扩展**：新增实现只需注册到容器，无需修改使用方代码

## 使用流程

### 1. 定义接口（抽象类）

```python
from abc import ABC, abstractmethod

class UserRepository(ABC):
    @abstractmethod
    def find_by_id(self, user_id: int) -> dict:
        pass
```

### 2. 实现接口（使用装饰器注册）

```python
from core.di.decorators import repository

@repository(name="user_repository", primary=True)
class MySQLUserRepository(UserRepository):
    def find_by_id(self, user_id: int) -> dict:
        # 实现代码
        return {"id": user_id, "name": "User"}
```

### 3. 创建服务类（通过构造函数注入依赖）

```python
from core.di.decorators import service

@service(name="user_service")
class UserService:
    def __init__(self, repository: UserRepository):
        # 容器会自动注入 UserRepository 的实现
        self.repository = repository
```

### 4. 从容器获取服务

```python
from core.di.utils import get_bean_by_type

# 获取服务，容器会自动创建并注入所有依赖
service = get_bean_by_type(UserService)
user = service.repository.find_by_id(1)
```

## 装饰器说明

### @component
通用组件装饰器，适用于任何需要被容器管理的类。

```python
@component(name="my_component")
class MyComponent:
    pass
```

### @service
服务组件装饰器，用于业务服务层。

```python
@service(name="user_service")
class UserService:
    pass
```

### @repository
存储库组件装饰器，用于数据访问层。

```python
@repository(name="user_repository")
class UserRepository:
    pass
```

### @controller
控制器组件装饰器，用于API控制器。

```python
@controller(name="user_controller")
class UserController:
    pass
```

## 高级特性

### Primary Bean（主要实现）

当有多个实现时，使用 `primary=True` 标记主要实现：

```python
@repository(name="mysql_repo", primary=True)
class MySQLRepository(Repository):
    pass

@repository(name="postgres_repo")
class PostgresRepository(Repository):
    pass
```

容器会自动选择Primary实现。

### 列表注入（获取所有实现）

使用 `List[Interface]` 类型注解可以注入所有实现：

```python
@service(name="payment_service")
class PaymentService:
    def __init__(self, processors: List[PaymentProcessor]):
        # processors 包含所有 PaymentProcessor 的实现
        self.processors = processors
```

### Mock模式

使用 `@mock_impl` 装饰器创建Mock实现，用于测试：

```python
@mock_impl(name="mock_database")
class MockDatabase(Database):
    pass
```

在测试中启用Mock模式：

```python
from core.di.utils import enable_mock_mode

enable_mock_mode()  # 容器会优先选择Mock实现
```

## 核心模块拆解（推荐）

如果你想深入了解项目的各个核心模块，强烈推荐查看 `modules/` 目录：

### 模块列表

1. **`modules/01_fastapi_routing.py`** - FastAPI路由注册机制
   - BaseController 的使用
   - 路由装饰器的自动注册
   - 控制器注册流程

2. **`modules/02_dependency_injection.py`** - 依赖注入实现机制
   - DI容器的工作原理
   - Bean注册和依赖解析
   - 多层次依赖注入

3. **`modules/03_configuration.py`** - 配置管理机制
   - ConfigProvider 的使用
   - 配置文件和环境变量管理
   - 配置缓存机制

4. **`modules/04_lifespan.py`** - 生命周期管理机制
   - LifespanProvider 接口
   - 启动和关闭顺序控制
   - 生命周期工厂

5. **`modules/05_integration.py`** - 模块整合示例
   - 所有模块如何协同工作
   - 完整的应用启动流程
   - 模块关系图

**详细说明请查看：`modules/README.md`**

## 更多信息

### 文档
- 完整的API文档：`src/core/di/introduction.md`
- 模块详解：`src/examples/modules/README.md`

### 核心实现
- 路由注册：`src/core/interface/controller/base_controller.py`
- 依赖注入容器：`src/core/di/container.py`
- 工具函数：`src/core/di/utils.py`
- 生命周期：`src/core/lifespan/lifespan_factory.py`
- 配置管理：`src/component/config_provider.py`

### 应用入口
- 应用创建：`src/app.py`
- 基础应用：`src/base_app.py`
- 启动脚本：`src/run.py`

