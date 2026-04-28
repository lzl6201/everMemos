# 应用运行逻辑说明

本文档详细说明 `src/app.py` 的运行逻辑和加载的代码流程。

## 目录

1. [整体运行流程](#整体运行流程)
2. [启动入口](#启动入口)
3. [依赖注入初始化](#依赖注入初始化)
4. [应用创建流程](#应用创建流程)
5. [生命周期管理](#生命周期管理)
6. [业务组件注册](#业务组件注册)
7. [中间件注册](#中间件注册)
8. [代码加载顺序](#代码加载顺序)

---

## 整体运行流程

```
启动入口 (run.py/bootstrap.py)
    ↓
环境设置 (加载.env、设置Python路径)
    ↓
依赖注入初始化 (application_startup.py)
    ↓
应用创建 (app.py -> create_business_app)
    ↓
基础应用创建 (base_app.py -> create_base_app)
    ↓
生命周期管理器创建 (LifespanFactory)
    ↓
FastAPI应用实例化
    ↓
中间件注册
    ↓
生命周期启动 (LifespanProvider.startup)
    ↓
业务组件注册 (控制器、能力、图结构)
    ↓
服务器启动 (uvicorn.run)
```

---

## 启动入口

### 1. run.py (主应用启动)

**文件路径**: `src/run.py`

**主要功能**:
- 解析命令行参数（host、port、env-file、mock、longjob）
- 设置环境变量
- 初始化依赖注入系统
- 创建FastAPI应用
- 启动uvicorn服务器

**关键代码**:
```python
# 1. 环境设置
setup_environment(load_env_file_name=args.env_file, ...)

# 2. Mock模式检查
if args.mock or os.getenv("MOCK_MODE"):
    enable_mock_mode()

# 3. 依赖注入初始化
from application_startup import setup_all
setup_all()

# 4. 导入应用实例
from app import app

# 5. 启动服务器
uvicorn.run(app, host=args.host, port=args.port)
```

### 2. bootstrap.py (脚本运行器)

**文件路径**: `src/bootstrap.py`

**主要功能**:
- 为测试脚本提供完整的应用上下文
- 自动处理环境设置和依赖注入
- 支持手动启动应用生命周期

**关键代码**:
```python
# 设置项目上下文
await setup_project_context(env_file=args.env_file, mock_mode=args.mock)

# 手动启动应用生命周期（用于脚本运行）
from app import app
await app.start_lifespan()
```

---

## 依赖注入初始化

### application_startup.py

**文件路径**: `src/application_startup.py`

**主要功能**:
- 加载 addons entry points
- 设置依赖注入容器
- 扫描并注册所有组件

**执行流程**:
```python
def setup_all(load_entrypoints: bool = True):
    # 1. 加载 addons entry points
    if load_entrypoints:
        ADDONS_REGISTRY.load_entrypoints()
    
    # 2. 获取所有 addons
    all_addons = ADDONS_REGISTRY.get_all()
    
    # 3. 设置依赖注入
    scanner = setup_dependency_injection(all_addons)
    
    return scanner
```

### 组件扫描和注册

**文件路径**: `src/core/addons/contrib/di_setup.py`

**执行流程**:
1. 从所有 addons 中收集 DI 扫描路径
2. 创建 `ComponentScanner` 实例
3. 为每个扫描路径注册 `scan_context`
4. 执行扫描，自动注册所有带 `@component` 装饰器的类

**注册的组件类型**:
- `@component` - 通用组件
- `@service` - 服务组件
- `@controller` - 控制器组件
- `@repository` - 仓储组件
- `LifespanProvider` - 生命周期提供者
- `ApplicationCapability` - 应用能力

---

## 应用创建流程

### app.py -> create_business_app()

**文件路径**: `src/app.py`

**主要功能**: 创建包含业务逻辑的完整应用

**执行流程**:
```python
def create_business_app(...):
    # 1. 获取生命周期工厂
    lifespan_factory = get_bean_by_type(LifespanFactory)
    
    # 2. 自动创建包含所有提供者的生命周期
    combined_lifespan = lifespan_factory.create_auto_lifespan()
    
    # 3. 创建基础应用，传入组合的生命周期管理器
    fastapi_app = create_base_app(
        lifespan_context=combined_lifespan,
        ...
    )
    
    # 4. 添加业务相关的中间件
    fastapi_app.user_middleware.append(Middleware(AppContextMiddleware))
    
    return fastapi_app
```

**注意**: 
- `app.py` 中定义的 `register_controllers()`、`register_capabilities()`、`register_graphs()` 函数**目前未被直接调用**
- 这些功能已迁移到 `BusinessLifespanProvider` 中，在生命周期启动时自动执行

### base_app.py -> create_base_app()

**文件路径**: `src/base_app.py`

**主要功能**: 创建基础FastAPI应用，配置CORS、中间件、异常处理器等

**执行流程**:
```python
def create_base_app(lifespan_context=None, ...):
    # 1. 如果没有传入生命周期，使用默认的数据库生命周期
    if lifespan_context is None:
        lifespan_factory = get_bean_by_type(LifespanFactory)
        lifespan_context = lifespan_factory.create_lifespan_with_names(
            ["database_lifespan_provider"]
        )
    
    # 2. 根据环境变量控制文档显示
    env = os.environ.get('ENV', 'prod').upper()
    enable_docs = env == 'DEV'
    
    # 3. 创建FastAPI应用
    app = FastAPI(
        lifespan=lifespan_context,
        docs_url="/docs" if enable_docs else None,
        redoc_url="/redoc" if enable_docs else None,
        openapi_url="/openapi.json" if enable_docs else None,
    )
    
    # 4. 添加异常处理器
    app.add_exception_handler(HTTPException, global_exception_handler)
    app.add_exception_handler(Exception, global_exception_handler)
    
    # 5. 添加CORS中间件
    app.add_middleware(CORSMiddleware, ...)
    
    # 6. 添加性能分析中间件
    app.add_middleware(ProfileMiddleware)
    
    # 7. 挂载lifespan管理方法
    _mount_lifespan_methods(app)
    
    return app
```

---

## 生命周期管理

### LifespanFactory

**文件路径**: `src/core/lifespan/lifespan_factory.py`

**主要功能**: 创建和管理应用生命周期

**关键方法**:
```python
class LifespanFactory:
    def create_auto_lifespan(self):
        """自动创建包含所有已注册提供者的生命周期"""
        providers = get_beans_by_type(LifespanProvider)
        sorted_providers = sorted(providers, key=lambda x: x.order)
        return create_lifespan_with_providers(sorted_providers)
```

### LifespanProvider 实现

系统中有以下生命周期提供者（按 order 排序）:

1. **DatabaseLifespanProvider** (order=10)
   - 文件: `src/core/lifespan/database_lifespan.py`
   - 功能: 初始化数据库连接

2. **MongoDBLifespanProvider** (order=15)
   - 文件: `src/core/lifespan/mongodb_lifespan.py`
   - 功能: 初始化MongoDB连接

3. **ElasticsearchLifespanProvider** (order=15)
   - 文件: `src/core/lifespan/elasticsearch_lifespan.py`
   - 功能: 初始化Elasticsearch连接

4. **MilvusLifespanProvider** (order=15)
   - 文件: `src/core/lifespan/milvus_lifespan.py`
   - 功能: 初始化Milvus连接

5. **BusinessLifespanProvider** (order=20)
   - 文件: `src/core/lifespan/business_lifespan.py`
   - 功能: 注册业务组件（控制器、能力、图结构）

### 生命周期执行流程

```python
@asynccontextmanager
async def lifespan(app: FastAPI):
    lifespan_data = {}
    
    try:
        # 启动阶段：按 order 从小到大执行
        for provider in sorted_providers:
            result = await provider.startup(app)
            if result is not None:
                lifespan_data[provider.name] = result
        
        app.state.lifespan_data = lifespan_data
        yield  # 应用运行期间
        
    finally:
        # 关闭阶段：按 order 从大到小执行
        for provider in reversed(sorted_providers):
            await provider.shutdown(app)
```

---

## 业务组件注册

### BusinessLifespanProvider

**文件路径**: `src/core/lifespan/business_lifespan.py`

**主要功能**: 在应用启动时注册所有业务组件

**执行流程**:
```python
async def startup(self, app: FastAPI):
    # 1. 创建业务图结构
    graphs = self._register_graphs(app)
    
    # 2. 注册控制器
    controllers = self._register_controllers(app)
    
    # 3. 注册能力
    capabilities = self._register_capabilities(app)
    
    return {
        'graphs': graphs,
        'controllers': controllers,
        'capabilities': capabilities,
    }
```

### 1. 控制器注册

**执行代码**:
```python
def _register_controllers(self, app: FastAPI):
    # 通过DI获取所有BaseController实例
    all_controllers = get_beans_by_type(BaseController)
    
    # 注册每个控制器到FastAPI应用
    for controller in all_controllers:
        controller.register_to_app(app)
    
    return all_controllers
```

**控制器注册机制**:
- 所有继承 `BaseController` 并使用 `@controller` 装饰器的类会被自动扫描
- `BaseController.register_to_app()` 方法会将控制器的路由注册到FastAPI应用
- 支持通过 `@get`、`@post`、`@put`、`@delete` 等装饰器定义路由

### 2. 能力注册

**执行代码**:
```python
def _register_capabilities(self, app: FastAPI):
    # 通过DI获取所有ApplicationCapability实例
    capability_beans = get_beans_by_type(ApplicationCapability)
    
    # 启用每个能力
    for capability in capability_beans:
        capability.enable(app)
    
    return capability_beans
```

**能力注册机制**:
- 所有实现 `ApplicationCapability` 接口并使用 `@component` 装饰器的类会被自动扫描
- `ApplicationCapability.enable()` 方法会在FastAPI应用上注册能力相关的功能

### 3. 图结构注册

**执行代码**:
```python
def _register_graphs(self, app: FastAPI):
    # 从app.state获取checkpointer
    checkpointer = getattr(app.state, 'checkpointer', None)
    
    if not checkpointer:
        logger.warning("未找到checkpointer，跳过图结构创建")
        return {}
    
    # 创建图结构
    graphs = self._create_graphs(checkpointer)
    
    # 存储到app.state
    app.state.graphs = graphs
    
    return graphs
```

**注意**: 目前 `_create_graphs()` 方法返回空字典，需要根据具体业务需求实现

---

## 中间件注册

### 基础中间件（base_app.py）

1. **CORSMiddleware** (FastAPI内置)
   - 处理跨域请求
   - 配置: allow_origins, allow_credentials, allow_methods, allow_headers

2. **ProfileMiddleware**
   - 文件: `src/core/middleware/profile_middleware.py`
   - 功能: 性能分析和请求追踪

3. **全局异常处理器**
   - 文件: `src/core/middleware/global_exception_handler.py`
   - 处理: HTTPException 和 Exception

### 业务中间件（app.py）

1. **AppContextMiddleware**
   - 文件: `src/core/middleware/app_context_middleware.py`
   - 功能: 提取和设置应用级别的上下文信息（如 task_id）
   - 注册: `fastapi_app.user_middleware.append(Middleware(AppContextMiddleware))`

2. **UserContextMiddleware** (已注释)
   - 文件: `src/core/middleware/user_context_middleware.py`
   - 功能: 提取和设置用户上下文信息
   - 状态: 当前被注释，不直接对接用户

---

## 代码加载顺序

### 模块导入顺序

当执行 `from app import app` 时，会按以下顺序加载代码:

1. **app.py 模块加载**
   ```python
   from fastapi import FastAPI
   from core.di.utils import get_beans_by_type, get_bean_by_type
   from core.capability.app_capability import ApplicationCapability
   from core.observation.logger import get_logger
   from core.interface.controller.base_controller import BaseController
   from core.middleware.user_context_middleware import UserContextMiddleware
   from core.middleware.app_context_middleware import AppContextMiddleware
   from fastapi.middleware import Middleware
   from base_app import create_base_app
   from core.lifespan.lifespan_factory import LifespanFactory
   ```

2. **base_app.py 模块加载**
   ```python
   from fastapi import FastAPI, HTTPException
   from fastapi.middleware.cors import CORSMiddleware
   from core.observation.logger import get_logger
   from core.middleware.database_session_middleware import DatabaseSessionMiddleware
   from core.middleware.global_exception_handler import global_exception_handler
   from core.middleware.profile_middleware import ProfileMiddleware
   from core.di.utils import get_bean_by_type
   from component.database_connection_provider import DatabaseConnectionProvider
   from core.lifespan.lifespan_factory import LifespanFactory
   ```

3. **create_business_app() 执行**
   - 获取 `LifespanFactory` 实例（通过DI）
   - 创建组合的生命周期管理器
   - 调用 `create_base_app()` 创建基础应用
   - 添加业务中间件

4. **app 实例创建**
   ```python
   app = create_business_app()
   ```

### 运行时执行顺序

当 uvicorn 启动应用时:

1. **FastAPI 应用初始化**
   - 创建 FastAPI 实例
   - 注册中间件（按添加顺序的逆序执行）

2. **生命周期启动** (lifespan startup)
   - 按 order 从小到大执行所有 `LifespanProvider.startup()`
   - DatabaseLifespanProvider (order=10)
   - MongoDBLifespanProvider (order=15)
   - ElasticsearchLifespanProvider (order=15)
   - MilvusLifespanProvider (order=15)
   - BusinessLifespanProvider (order=20)
     - 注册图结构
     - 注册控制器
     - 注册能力

3. **应用运行**
   - 处理HTTP请求
   - 中间件链执行
   - 路由处理

4. **生命周期关闭** (lifespan shutdown)
   - 按 order 从大到小执行所有 `LifespanProvider.shutdown()`
   - BusinessLifespanProvider (order=20)
   - MilvusLifespanProvider (order=15)
   - ElasticsearchLifespanProvider (order=15)
   - MongoDBLifespanProvider (order=15)
   - DatabaseLifespanProvider (order=10)

---

## 关键文件清单

### 启动相关
- `src/run.py` - 主应用启动脚本
- `src/bootstrap.py` - 脚本运行器
- `src/application_startup.py` - 应用启动初始化

### 应用创建
- `src/app.py` - 业务应用创建
- `src/base_app.py` - 基础应用创建

### 生命周期管理
- `src/core/lifespan/lifespan_factory.py` - 生命周期工厂
- `src/core/lifespan/lifespan_interface.py` - 生命周期接口
- `src/core/lifespan/business_lifespan.py` - 业务生命周期提供者
- `src/core/lifespan/database_lifespan.py` - 数据库生命周期提供者
- `src/core/lifespan/mongodb_lifespan.py` - MongoDB生命周期提供者
- `src/core/lifespan/elasticsearch_lifespan.py` - Elasticsearch生命周期提供者
- `src/core/lifespan/milvus_lifespan.py` - Milvus生命周期提供者

### 依赖注入
- `src/core/di/container.py` - DI容器
- `src/core/di/decorators.py` - 组件装饰器
- `src/core/di/scanner.py` - 组件扫描器
- `src/core/addons/contrib/di_setup.py` - DI设置

### 控制器
- `src/core/interface/controller/base_controller.py` - 控制器基类

### 能力
- `src/core/capability/app_capability.py` - 应用能力接口

### 中间件
- `src/core/middleware/app_context_middleware.py` - 应用上下文中间件
- `src/core/middleware/user_context_middleware.py` - 用户上下文中间件
- `src/core/middleware/profile_middleware.py` - 性能分析中间件
- `src/core/middleware/global_exception_handler.py` - 全局异常处理器

---

## 总结

`src/app.py` 的运行逻辑可以概括为:

1. **模块加载时**: 执行 `app = create_business_app()`，创建应用实例
2. **应用创建时**: 
   - 通过DI获取 `LifespanFactory`
   - 创建组合的生命周期管理器
   - 创建基础FastAPI应用
   - 注册中间件
3. **应用启动时**: 
   - FastAPI的lifespan机制自动执行
   - 按顺序启动所有生命周期提供者
   - `BusinessLifespanProvider` 负责注册业务组件
4. **应用运行时**: 处理HTTP请求，执行中间件链和路由处理
5. **应用关闭时**: 按逆序关闭所有生命周期提供者

整个系统采用**依赖注入**和**生命周期管理**的设计模式，实现了松耦合、可扩展的架构。

