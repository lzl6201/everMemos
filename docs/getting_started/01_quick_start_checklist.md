# 从0到1搭建项目 - 快速检查清单

这是一个简化的快速开始指南，帮助你按步骤搭建项目。

## 🎯 核心架构理解

项目的核心架构分为5个层次：

```
┌─────────────────────────────────────────┐
│  5. 应用层 (Application)                │
│     - 业务逻辑整合                       │
│     - 应用启动                          │
└─────────────────────────────────────────┘
                  ↓
┌─────────────────────────────────────────┐
│  4. 生命周期层 (Lifecycle)              │
│     - LifespanProvider                  │
│     - 启动/关闭顺序管理                  │
└─────────────────────────────────────────┘
                  ↓
┌─────────────────────────────────────────┐
│  3. Web框架层 (Web Framework)           │
│     - FastAPI应用                        │
│     - 路由控制器                        │
│     - 中间件                           │
└─────────────────────────────────────────┘
                  ↓
┌─────────────────────────────────────────┐
│  2. 依赖注入层 (DI Container)           │
│     - Bean注册和获取                    │
│     - 依赖自动解析                      │
│     - 组件扫描                          │
└─────────────────────────────────────────┘
                  ↓
┌─────────────────────────────────────────┐
│  1. 基础设施层 (Foundation)             │
│     - 日志系统                          │
│     - 工具函数                          │
│     - 环境变量                          │
└─────────────────────────────────────────┘
```

## ✅ 搭建步骤清单

### 阶段1: 基础设施层 (30分钟)

#### 1.1 创建项目结构
- [ ] 创建项目目录
- [ ] 创建虚拟环境
- [ ] 创建基础目录结构
- [ ] 安装基础依赖 (fastapi, uvicorn, python-dotenv)

```bash
mkdir my_project && cd my_project
python -m venv venv
source venv/bin/activate  # Windows: venv\Scripts\activate
mkdir -p src/core/{di,observation,interface/controller,lifespan}
mkdir -p src/common_utils config
```

#### 1.2 实现日志系统
- [ ] 创建 `src/core/observation/logger.py`
- [ ] 实现简单的日志记录器
- [ ] 创建 `__init__.py` 文件

**关键点：** 这是最基础的模块，其他所有模块都会依赖它

#### 1.3 创建工具函数
- [ ] 创建 `src/common_utils/project_path.py`
- [ ] 创建 `src/common_utils/load_env.py`
- [ ] 创建所有必要的 `__init__.py` 文件

**验证：** 能够导入 `get_logger` 并输出日志

---

### 阶段2: 依赖注入层 (1-2小时)

#### 2.1 实现Bean定义
- [ ] 创建 `src/core/di/bean_definition.py`
- [ ] 定义 `BeanScope` 枚举
- [ ] 定义 `BeanDefinition` 类

#### 2.2 实现容器核心
- [ ] 创建 `src/core/di/container.py`
- [ ] 实现 `DIContainer` 类
- [ ] 实现 `register_bean()` 方法
- [ ] 实现 `get_bean_by_type()` 方法
- [ ] 实现依赖自动注入逻辑

**关键点：** 这是最核心的模块，需要理解：
- 如何分析构造函数的参数类型
- 如何自动创建和注入依赖
- 单例模式如何缓存实例

#### 2.3 实现装饰器
- [ ] 创建 `src/core/di/decorators.py`
- [ ] 实现 `@component` 装饰器
- [ ] 实现 `@service` 装饰器

#### 2.4 创建工具函数
- [ ] 创建 `src/core/di/utils.py`
- [ ] 实现 `get_bean()` 和 `get_bean_by_type()`
- [ ] 创建 `__init__.py` 导出所有接口

**验证：** 编写测试代码，能够注册Bean并自动注入依赖

```python
# test_di.py
from abc import ABC, abstractmethod
from core.di.decorators import component, service
from core.di.utils import get_bean_by_type

class Logger(ABC):
    @abstractmethod
    def log(self, msg: str): pass

@component(name="console_logger", primary=True)
class ConsoleLogger(Logger):
    def log(self, msg: str): print(f"[LOG] {msg}")

@service(name="user_service")
class UserService:
    def __init__(self, logger: Logger):
        self.logger = logger
    
    def create_user(self, name: str):
        self.logger.log(f"创建用户: {name}")

# 测试
service = get_bean_by_type(UserService)
service.create_user("Alice")  # 应该输出: [LOG] 创建用户: Alice
```

---

### 阶段3: Web框架层 (1小时)

#### 3.1 创建基础FastAPI应用
- [ ] 创建 `src/base_app.py`
- [ ] 实现 `create_base_app()` 函数
- [ ] 配置CORS中间件
- [ ] 配置API文档（根据环境变量）

#### 3.2 实现路由控制器系统
- [ ] 创建 `src/core/interface/controller/base_controller.py`
- [ ] 实现路由装饰器 (`@get`, `@post`, `@put`, `@delete`)
- [ ] 实现 `BaseController` 基类
- [ ] 实现 `register_to_app()` 方法

**关键点：** 理解路由装饰器如何存储信息，控制器如何自动收集路由

#### 3.3 创建控制器示例
- [ ] 创建 `src/controllers/health_controller.py`
- [ ] 实现健康检查接口
- [ ] 使用 `@component` 注册控制器

**验证：** 能够启动应用并访问健康检查接口

---

### 阶段4: 生命周期层 (30分钟)

#### 4.1 定义Lifespan接口
- [ ] 创建 `src/core/lifespan/lifespan_interface.py`
- [ ] 定义 `LifespanProvider` 抽象类
- [ ] 定义 `startup()` 和 `shutdown()` 方法

#### 4.2 实现Lifespan工厂
- [ ] 创建 `src/core/lifespan/lifespan_factory.py`
- [ ] 实现生命周期组合函数
- [ ] 实现按order排序的逻辑

#### 4.3 创建示例Lifespan提供者
- [ ] 创建一个简单的Lifespan提供者
- [ ] 测试启动和关闭流程

**验证：** 能够在应用启动时执行Lifespan逻辑

---

### 阶段5: 整合应用 (30分钟)

#### 5.1 创建应用模块
- [ ] 创建 `src/app.py`
- [ ] 实现 `create_business_app()` 函数
- [ ] 整合所有模块
- [ ] 注册控制器

#### 5.2 创建启动脚本
- [ ] 创建 `src/run.py`
- [ ] 实现命令行参数解析
- [ ] 加载环境变量
- [ ] 启动FastAPI服务器

#### 5.3 测试完整应用
- [ ] 设置环境变量
- [ ] 启动应用
- [ ] 访问API文档
- [ ] 测试各个接口

**验证：** 应用能够正常启动并响应请求

---

## 📊 进度跟踪

使用这个表格跟踪你的进度：

| 阶段 | 模块 | 状态 | 耗时 | 备注 |
|------|------|------|------|------|
| 1 | 基础设施层 | ⬜ | 30分钟 | |
| 1.1 | 项目结构 | ⬜ | 5分钟 | |
| 1.2 | 日志系统 | ⬜ | 15分钟 | |
| 1.3 | 工具函数 | ⬜ | 10分钟 | |
| 2 | 依赖注入层 | ⬜ | 1-2小时 | 核心模块 |
| 2.1 | Bean定义 | ⬜ | 15分钟 | |
| 2.2 | 容器核心 | ⬜ | 1小时 | 最复杂 |
| 2.3 | 装饰器 | ⬜ | 20分钟 | |
| 2.4 | 工具函数 | ⬜ | 10分钟 | |
| 3 | Web框架层 | ⬜ | 1小时 | |
| 3.1 | 基础应用 | ⬜ | 20分钟 | |
| 3.2 | 路由控制器 | ⬜ | 30分钟 | |
| 3.3 | 控制器示例 | ⬜ | 10分钟 | |
| 4 | 生命周期层 | ⬜ | 30分钟 | |
| 4.1 | Lifespan接口 | ⬜ | 10分钟 | |
| 4.2 | Lifespan工厂 | ⬜ | 15分钟 | |
| 4.3 | 示例提供者 | ⬜ | 5分钟 | |
| 5 | 整合应用 | ⬜ | 30分钟 | |
| 5.1 | 应用模块 | ⬜ | 15分钟 | |
| 5.2 | 启动脚本 | ⬜ | 10分钟 | |
| 5.3 | 测试应用 | ⬜ | 5分钟 | |

**总预计时间：** 3-4小时（如果熟悉Python和FastAPI）

---

## 🚀 快速开始命令

### 第一次搭建

```bash
# 1. 创建项目
mkdir my_project && cd my_project
python -m venv venv
source venv/bin/activate

# 2. 创建目录结构
mkdir -p src/core/{di,observation,interface/controller,lifespan}
mkdir -p src/common_utils config

# 3. 安装依赖
pip install fastapi uvicorn python-dotenv pydantic

# 4. 开始实现（按照清单逐步完成）
```

### 验证步骤

```bash
# 阶段2完成后，测试依赖注入
python test_di.py

# 阶段5完成后，启动应用
export ENV=dev
python src/run.py

# 访问
# http://localhost:8000/docs
# http://localhost:8000/api/health
```

---

## 💡 关键提示

1. **先理解再实现** - 每个模块都有示例代码在 `src/examples/modules/` 目录
2. **逐步验证** - 每完成一个阶段就测试，不要等到最后
3. **参考完整实现** - 查看 `src/core/` 目录下的完整实现作为参考
4. **遇到问题** - 查看 `docs/getting_started/00_build_from_scratch.md` 详细文档

---

## 📚 学习资源

1. **详细指南**：`docs/getting_started/00_build_from_scratch.md`
2. **模块示例**：`src/examples/modules/` 目录
3. **完整实现**：`src/core/` 目录

---

## ✅ 完成标志

当你能完成以下操作时，说明基础搭建成功：

1. ✅ 能够注册Bean并自动注入依赖
2. ✅ 能够创建控制器并注册路由
3. ✅ 能够启动应用并访问API文档
4. ✅ 能够添加新的控制器和服务
5. ✅ 理解整个应用的启动流程

**恭喜！你已经掌握了项目的核心架构！** 🎉

