# 核心模块详解

本目录包含了项目核心模块的详细示例，每个模块都是独立的，可以单独学习和理解。

## 模块列表

### 1. FastAPI路由注册 (`01_fastapi_routing.py`)

展示如何使用 `BaseController` 和装饰器自动注册路由。

**核心内容：**
- `BaseController` 基类的使用
- 路由装饰器：`@get`, `@post`, `@put`, `@delete`
- 自动路由收集机制
- 控制器注册到FastAPI应用

**运行方式：**
```bash
cd src
python examples/modules/01_fastapi_routing.py
```

**关键代码：**
```python
@controller(name="user_controller")
class UserController(BaseController):
    def __init__(self):
        super().__init__(prefix="/api/users", tags=["Users"])
    
    @get("/")
    def list_users(self):
        return [{"id": 1, "name": "Alice"}]
```

---

### 2. 依赖注入实现 (`02_dependency_injection.py`)

展示依赖注入容器的核心实现和工作原理。

**核心内容：**
- DI容器的工作机制
- Bean注册和获取
- 依赖自动解析和注入
- 多层次依赖注入
- 列表注入（获取所有实现）
- 作用域管理（单例、原型）

**运行方式：**
```bash
cd src
python examples/modules/02_dependency_injection.py
```

**关键代码：**
```python
@service(name="user_service")
class UserService:
    def __init__(self, logger: LoggerInterface):
        # 容器自动注入 LoggerInterface 的实现
        self.logger = logger
```

---

### 3. 配置管理 (`03_configuration.py`)

展示如何统一管理应用配置。

**核心内容：**
- `ConfigProvider` 配置提供者
- 配置文件加载（YAML、JSON）
- 环境变量管理
- 配置缓存机制

**运行方式：**
```bash
cd src
python examples/modules/03_configuration.py
```

**关键代码：**
```python
@component(name="config_provider")
class ConfigProvider:
    def get_config(self, config_name: str) -> Dict[str, Any]:
        # 加载并缓存配置
        return config_data
```

---

### 4. Lifespan注册 (`04_lifespan.py`)

展示如何使用 `LifespanProvider` 管理应用的生命周期。

**核心内容：**
- `LifespanProvider` 接口
- 启动和关闭逻辑
- 执行顺序控制（order）
- `LifespanFactory` 工厂方法
- 生命周期组合

**运行方式：**
```bash
cd src
python examples/modules/04_lifespan.py
```

**关键代码：**
```python
@component(name="database_lifespan_provider")
class DatabaseLifespanProvider(LifespanProvider):
    def __init__(self):
        super().__init__(name="database", order=10)
    
    async def startup(self, app: FastAPI):
        # 启动逻辑
        pass
    
    async def shutdown(self, app: FastAPI):
        # 关闭逻辑
        pass
```

---

### 5. 模块整合 (`05_integration.py`)

展示所有核心模块如何协同工作。

**核心内容：**
- 配置管理 → 加载配置
- Lifespan → 管理应用生命周期
- 依赖注入 → 管理组件依赖关系
- 路由注册 → 注册API路由
- 完整的应用启动流程

**运行方式：**
```bash
cd src
python examples/modules/05_integration.py
```

---

## 模块关系图

```
┌─────────────────────────────────────────────────────────────┐
│                     应用启动流程                              │
└─────────────────────────────────────────────────────────────┘
                            │
                            ▼
┌─────────────────────────────────────────────────────────────┐
│  1. 配置管理 (ConfigProvider)                                │
│     - 加载配置文件                                           │
│     - 读取环境变量                                           │
└─────────────────────────────────────────────────────────────┘
                            │
                            ▼
┌─────────────────────────────────────────────────────────────┐
│  2. 依赖注入容器 (DI Container)                              │
│     - 注册所有组件                                           │
│     - 分析依赖关系                                           │
│     - 创建Bean实例                                           │
└─────────────────────────────────────────────────────────────┘
                            │
                            ▼
┌─────────────────────────────────────────────────────────────┐
│  3. Lifespan管理 (LifespanProvider)                          │
│     - 按order顺序启动                                        │
│     - 初始化数据库、缓存等                                   │
│     - 注册业务组件                                           │
└─────────────────────────────────────────────────────────────┘
                            │
                            ▼
┌─────────────────────────────────────────────────────────────┐
│  4. 路由注册 (BaseController)                                │
│     - 扫描所有控制器                                         │
│     - 注册到FastAPI应用                                      │
└─────────────────────────────────────────────────────────────┘
                            │
                            ▼
┌─────────────────────────────────────────────────────────────┐
│                    应用运行                                  │
│     - 处理HTTP请求                                           │
│     - 依赖注入自动解析                                       │
└─────────────────────────────────────────────────────────────┘
```

## 学习路径

### 初学者路径
1. 先学习 **依赖注入** (`02_dependency_injection.py`)
   - 理解依赖注入的核心概念
   - 了解如何注册和使用组件

2. 再学习 **路由注册** (`01_fastapi_routing.py`)
   - 理解如何创建API端点
   - 了解控制器模式

3. 然后学习 **配置管理** (`03_configuration.py`)
   - 了解如何管理应用配置

4. 最后学习 **Lifespan** (`04_lifespan.py`)
   - 理解应用生命周期管理

### 进阶路径
1. 深入学习 **模块整合** (`05_integration.py`)
   - 理解各模块如何协同工作
   - 掌握完整的应用架构

2. 查看实际项目代码
   - `src/app.py` - 应用创建
   - `src/base_app.py` - 基础应用
   - `src/core/lifespan/business_lifespan.py` - 业务生命周期

## 相关文件

### 核心实现文件
- 路由注册：`src/core/interface/controller/base_controller.py`
- 依赖注入：`src/core/di/container.py`
- 配置管理：`src/component/config_provider.py`
- 生命周期：`src/core/lifespan/lifespan_factory.py`

### 应用入口
- 应用创建：`src/app.py`
- 基础应用：`src/base_app.py`
- 启动脚本：`src/run.py`

## 常见问题

### Q: 为什么要使用依赖注入？
A: 依赖注入实现了松耦合、提高了可测试性和可维护性。详见 `02_dependency_injection.py`。

### Q: 如何控制组件的启动顺序？
A: 使用 LifespanProvider 的 `order` 参数。详见 `04_lifespan.py`。

### Q: 如何添加新的API路由？
A: 创建继承 `BaseController` 的类，使用路由装饰器。详见 `01_fastapi_routing.py`。

### Q: 如何管理配置？
A: 使用 `ConfigProvider` 统一管理配置文件和环境变量。详见 `03_configuration.py`。

## 下一步

学习完这些模块后，建议：

1. 阅读项目文档：`src/core/di/introduction.md`
2. 查看实际项目代码
3. 尝试创建自己的组件和服务
4. 理解项目的完整架构

