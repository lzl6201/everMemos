# 从0到1搭建项目 - 完整指南

本指南将帮助你从零开始搭建这个项目的核心架构。我们会按照依赖关系，逐步构建各个模块。

## 📋 搭建路线图

```
阶段1: 基础设施层 (Foundation)
  ├─ 1.1 项目结构和环境配置
  ├─ 1.2 日志系统
  └─ 1.3 工具函数

阶段2: 核心框架层 (Core Framework)
  ├─ 2.1 依赖注入容器 (DI Container)
  ├─ 2.2 Bean定义和注册机制
  └─ 2.3 组件扫描器

阶段3: Web框架层 (Web Framework)
  ├─ 3.1 FastAPI基础应用
  ├─ 3.2 路由控制器系统
  └─ 3.3 中间件系统

阶段4: 生命周期管理 (Lifecycle)
  ├─ 4.1 Lifespan接口定义
  ├─ 4.2 Lifespan工厂
  └─ 4.3 生命周期提供者

阶段5: 配置管理 (Configuration)
  ├─ 5.1 配置提供者
  ├─ 5.2 环境变量加载
  └─ 5.3 配置文件管理

阶段6: 整合与应用 (Integration)
  ├─ 6.1 应用启动流程
  ├─ 6.2 模块整合
  └─ 6.3 运行应用
```

---

## 阶段1: 基础设施层

### 1.1 项目结构和环境配置

#### 创建项目目录结构

```bash
my_project/
├── src/
│   ├── core/
│   │   ├── di/           # 依赖注入
│   │   ├── observation/  # 日志系统
│   │   └── ...
│   ├── common_utils/     # 通用工具
│   └── ...
├── config/               # 配置文件
├── .env                  # 环境变量
├── pyproject.toml        # 项目配置
└── README.md
```

#### 初始化Python项目

```bash
# 创建项目目录
mkdir my_project && cd my_project

# 创建虚拟环境
python -m venv venv
source venv/bin/activate  # Windows: venv\Scripts\activate

# 创建基础目录结构
mkdir -p src/core/{di,observation,interface/controller}
mkdir -p src/common_utils config
```

#### 安装基础依赖

创建 `pyproject.toml`:

```toml
[project]
name = "my-project"
version = "0.1.0"
requires-python = ">=3.10"

dependencies = [
    "fastapi>=0.104.0",
    "uvicorn[standard]>=0.24.0",
    "pydantic>=2.7.1",
    "python-dotenv>=1.0.1",
]
```

```bash
pip install -e .
```

---

### 1.2 日志系统

这是最基础的模块，其他模块都会依赖它。

创建 `src/core/observation/logger.py`:

```python
"""
日志系统 - 最基础的模块
"""
import logging
import sys
from typing import Optional

_loggers: dict[str, logging.Logger] = {}


def get_logger(name: str, level: Optional[int] = None) -> logging.Logger:
    """
    获取日志记录器（单例模式）
    
    Args:
        name: 日志记录器名称（通常是模块名）
        level: 日志级别，默认使用 INFO
    
    Returns:
        logging.Logger: 日志记录器实例
    """
    if name not in _loggers:
        logger = logging.getLogger(name)
        
        if not logger.handlers:
            # 创建控制台处理器
            handler = logging.StreamHandler(sys.stdout)
            handler.setFormatter(
                logging.Formatter(
                    '%(asctime)s - %(name)s - %(levelname)s - %(message)s'
                )
            )
            logger.addHandler(handler)
            logger.setLevel(level or logging.INFO)
            logger.propagate = False
        
        _loggers[name] = logger
    
    return _loggers[name]
```

**为什么先做日志？**
- 所有其他模块都需要日志
- 不需要依赖其他模块
- 简单但重要

---

### 1.3 工具函数

创建 `src/common_utils/project_path.py`:

```python
"""
项目路径工具
"""
from pathlib import Path

# 获取项目根目录（src的父目录）
PROJECT_ROOT = Path(__file__).parent.parent.parent
CURRENT_DIR = Path(__file__).parent.parent  # src目录
```

创建 `src/common_utils/load_env.py`:

```python
"""
环境变量加载工具
"""
import os
from pathlib import Path
from dotenv import load_dotenv
from core.observation.logger import get_logger

logger = get_logger(__name__)


def load_env_file(env_file_name: str = ".env") -> bool:
    """
    加载环境变量文件
    
    Args:
        env_file_name: 环境变量文件名
    
    Returns:
        bool: 是否成功加载
    """
    env_file = Path(env_file_name)
    
    if env_file.exists():
        load_dotenv(env_file)
        logger.info(f"已加载环境变量文件: {env_file}")
        return True
    else:
        logger.warning(f"环境变量文件不存在: {env_file}")
        return False
```

创建 `src/common_utils/__init__.py` (空文件)

创建 `src/core/observation/__init__.py`:

```python
from core.observation.logger import get_logger

__all__ = ['get_logger']
```

---

## 阶段2: 核心框架层 - 依赖注入

### 2.1 Bean定义和基础容器

这是最核心的模块！

#### 步骤1: 创建Bean定义

创建 `src/core/di/bean_definition.py`:

```python
"""
Bean定义模块
"""
from enum import Enum
from typing import Type, Callable, Any, Set, Dict, Optional


class BeanScope(str, Enum):
    """Bean作用域枚举"""
    SINGLETON = "singleton"  # 单例模式
    PROTOTYPE = "prototype"  # 每次创建新实例


class BeanDefinition:
    """Bean定义类"""
    
    def __init__(
        self,
        bean_type: Type,
        bean_name: str = None,
        scope: BeanScope = BeanScope.SINGLETON,
        is_primary: bool = False,
        instance: Any = None,
    ):
        self.bean_type = bean_type
        self.bean_name = bean_name or bean_type.__name__.lower()
        self.scope = scope
        self.is_primary = is_primary
        self.instance = instance
        self.dependencies: Set[Type] = set()
```

#### 步骤2: 创建简单的依赖注入容器

创建 `src/core/di/container.py`:

```python
"""
依赖注入容器核心实现
"""
import inspect
from typing import Dict, Type, TypeVar, List, Optional
from threading import RLock
from core.di.bean_definition import BeanDefinition, BeanScope
from core.observation.logger import get_logger

logger = get_logger(__name__)
T = TypeVar('T')


class DIContainer:
    """依赖注入容器"""
    
    def __init__(self):
        self._lock = RLock()
        # 按类型存储Bean定义 {Type: [BeanDefinition]}
        self._bean_definitions: Dict[Type, List[BeanDefinition]] = {}
        # 按名称存储Bean定义 {name: BeanDefinition}
        self._named_beans: Dict[str, BeanDefinition] = {}
        # 单例实例缓存
        self._singleton_instances: Dict[BeanDefinition, Any] = {}
    
    def register_bean(
        self,
        bean_type: Type[T],
        bean_name: str = None,
        scope: BeanScope = BeanScope.SINGLETON,
        is_primary: bool = False,
        instance: T = None,
    ) -> 'DIContainer':
        """注册Bean"""
        with self._lock:
            bean_def = BeanDefinition(
                bean_type=bean_type,
                bean_name=bean_name,
                scope=scope,
                is_primary=is_primary,
                instance=instance,
            )
            
            # 注册到容器
            if bean_type not in self._bean_definitions:
                self._bean_definitions[bean_type] = []
            self._bean_definitions[bean_type].append(bean_def)
            self._named_beans[bean_def.bean_name] = bean_def
            
            if instance is not None:
                self._singleton_instances[bean_def] = instance
            
            logger.debug(f"注册Bean: {bean_def.bean_name} ({bean_type.__name__})")
            return self
    
    def get_bean(self, bean_name: str) -> Any:
        """根据名称获取Bean"""
        with self._lock:
            if bean_name not in self._named_beans:
                raise ValueError(f"Bean不存在: {bean_name}")
            bean_def = self._named_beans[bean_name]
            return self._create_instance(bean_def)
    
    def get_bean_by_type(self, bean_type: Type[T]) -> T:
        """根据类型获取Bean"""
        with self._lock:
            if bean_type not in self._bean_definitions:
                raise ValueError(f"Bean类型不存在: {bean_type}")
            
            beans = self._bean_definitions[bean_type]
            
            # 选择Primary或第一个
            for bean_def in beans:
                if bean_def.is_primary:
                    return self._create_instance(bean_def)
            return self._create_instance(beans[0])
    
    def _create_instance(self, bean_def: BeanDefinition) -> Any:
        """创建Bean实例"""
        # 单例模式：检查缓存
        if bean_def.scope == BeanScope.SINGLETON:
            if bean_def in self._singleton_instances:
                return self._singleton_instances[bean_def]
        
        # 如果有预设实例，直接返回
        if bean_def.instance is not None:
            return bean_def.instance
        
        # 创建新实例
        instance = self._instantiate_with_dependencies(bean_def)
        
        # 缓存单例
        if bean_def.scope == BeanScope.SINGLETON:
            self._singleton_instances[bean_def] = instance
        
        return instance
    
    def _instantiate_with_dependencies(self, bean_def: BeanDefinition) -> Any:
        """实例化Bean并注入依赖"""
        bean_type = bean_def.bean_type
        
        try:
            signature = inspect.signature(bean_type.__init__)
        except Exception:
            return bean_type()
        
        # 准备构造函数参数
        init_params = {}
        for param_name, param in signature.parameters.items():
            if param_name == 'self':
                continue
            
            # 根据类型注入依赖
            if param.annotation != inspect.Parameter.empty:
                try:
                    dependency = self.get_bean_by_type(param.annotation)
                    init_params[param_name] = dependency
                except (ValueError, KeyError):
                    if param.default == inspect.Parameter.empty:
                        raise ValueError(
                            f"无法解析依赖: {bean_type.__name__}.{param_name}: {param.annotation}"
                        )
        
        return bean_type(**init_params)


# 全局容器实例
_global_container: Optional[DIContainer] = None
_container_lock = RLock()


def get_container() -> DIContainer:
    """获取全局容器实例（单例）"""
    global _global_container
    if _global_container is None:
        with _container_lock:
            if _global_container is None:
                _global_container = DIContainer()
    return _global_container
```

创建 `src/core/di/exceptions.py`:

```python
"""
依赖注入异常定义
"""


class BeanNotFoundError(Exception):
    """Bean未找到异常"""
    pass


class CircularDependencyError(Exception):
    """循环依赖异常"""
    pass
```

#### 步骤3: 创建装饰器

创建 `src/core/di/decorators.py`:

```python
"""
依赖注入装饰器
"""
from typing import Type, TypeVar
from core.di.container import get_container
from core.di.bean_definition import BeanScope

T = TypeVar('T')


def component(
    name: str = None,
    scope: BeanScope = BeanScope.SINGLETON,
    primary: bool = False,
):
    """
    组件装饰器
    
    Args:
        name: Bean名称
        scope: Bean作用域
        primary: 是否为主Bean
    """
    def decorator(cls: Type[T]) -> Type[T]:
        container = get_container()
        container.register_bean(
            bean_type=cls,
            bean_name=name,
            scope=scope,
            is_primary=primary,
        )
        return cls
    
    return decorator


def service(name: str = None, primary: bool = False):
    """服务组件装饰器"""
    return component(name=name, scope=BeanScope.SINGLETON, primary=primary)
```

创建 `src/core/di/utils.py`:

```python
"""
依赖注入工具函数
"""
from typing import Type, TypeVar
from core.di.container import get_container

T = TypeVar('T')


def get_bean(name: str) -> Any:
    """根据名称获取Bean"""
    return get_container().get_bean(name)


def get_bean_by_type(bean_type: Type[T]) -> T:
    """根据类型获取Bean"""
    return get_container().get_bean_by_type(bean_type)
```

创建 `src/core/di/__init__.py`:

```python
from core.di.container import get_container
from core.di.decorators import component, service
from core.di.utils import get_bean, get_bean_by_type

__all__ = [
    'get_container',
    'component',
    'service',
    'get_bean',
    'get_bean_by_type',
]
```

---

### 2.2 测试依赖注入

创建 `test_di.py`:

```python
"""测试依赖注入"""
from abc import ABC, abstractmethod
from core.di.decorators import component, service
from core.di.utils import get_bean_by_type


class LoggerInterface(ABC):
    @abstractmethod
    def log(self, message: str):
        pass


@component(name="console_logger", primary=True)
class ConsoleLogger(LoggerInterface):
    def log(self, message: str):
        print(f"[LOG] {message}")


@service(name="user_service")
class UserService:
    def __init__(self, logger: LoggerInterface):
        self.logger = logger
    
    def create_user(self, name: str):
        self.logger.log(f"创建用户: {name}")
        return {"name": name}


# 测试
if __name__ == "__main__":
    service = get_bean_by_type(UserService)
    service.create_user("Alice")
```

运行测试：

```bash
python test_di.py
# 输出: [LOG] 创建用户: Alice
```

**✅ 阶段2完成！** 现在你已经有了一个可用的依赖注入系统！

---

## 阶段3: Web框架层

### 3.1 FastAPI基础应用

创建 `src/base_app.py`:

```python
"""
基础应用模块
"""
import os
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from core.observation.logger import get_logger

logger = get_logger(__name__)


def create_base_app(
    cors_origins=None,
    cors_allow_credentials=True,
    cors_allow_methods=None,
    cors_allow_headers=None,
):
    """
    创建基础FastAPI应用
    """
    # 根据环境变量控制docs
    env = os.environ.get('ENV', 'prod').upper()
    enable_docs = env == 'DEV'
    
    # 创建FastAPI应用
    app = FastAPI(
        docs_url="/docs" if enable_docs else None,
        redoc_url="/redoc" if enable_docs else None,
    )
    
    # 设置CORS
    if cors_origins is None:
        cors_origins = ["*"]
    if cors_allow_methods is None:
        cors_allow_methods = ["*"]
    if cors_allow_headers is None:
        cors_allow_headers = ["*"]
    
    app.add_middleware(
        CORSMiddleware,
        allow_origins=cors_origins,
        allow_credentials=cors_allow_credentials,
        allow_methods=cors_allow_methods,
        allow_headers=cors_allow_headers,
    )
    
    logger.info("基础应用已创建")
    return app
```

### 3.2 路由控制器系统（简化版）

创建 `src/core/interface/controller/base_controller.py`:

```python
"""
控制器基类 - 简化版
"""
import inspect
from abc import ABC
from typing import Callable, Any, Optional, List
from fastapi import APIRouter, FastAPI
from core.observation.logger import get_logger

logger = get_logger(__name__)


def _create_route_decorator(http_method: str) -> Callable:
    """创建路由装饰器"""
    def decorator(path: str, **kwargs: Any) -> Callable:
        def wrapper(func: Callable) -> Callable:
            # 存储路由信息
            setattr(func, "__route_info__", (path, [http_method], kwargs))
            return func
        return wrapper
    return decorator


get = _create_route_decorator("GET")
post = _create_route_decorator("POST")
put = _create_route_decorator("PUT")
delete = _create_route_decorator("DELETE")


class BaseController(ABC):
    """控制器基类"""
    
    def __init__(
        self,
        prefix: str = "",
        tags: Optional[List[str]] = None,
    ):
        self.router = APIRouter(prefix=prefix, tags=tags or [])
        self._collect_routes()
    
    def _collect_routes(self):
        """收集路由"""
        for name, member in inspect.getmembers(self):
            if callable(member) and hasattr(member, "__route_info__"):
                path, methods, kwargs = getattr(member, "__route_info__")
                self.router.add_api_route(
                    path, endpoint=member, methods=methods, **kwargs
                )
    
    def register_to_app(self, app: FastAPI):
        """注册到FastAPI应用"""
        app.include_router(self.router)
        logger.info(f"控制器已注册: {self.router.prefix}")
```

### 3.3 创建控制器示例

创建 `src/controllers/health_controller.py`:

```python
"""
健康检查控制器
"""
from core.interface.controller.base_controller import BaseController, get
from core.di.decorators import component
from typing import Dict, Any

@component(name="health_controller")
class HealthController(BaseController):
    def __init__(self):
        super().__init__(prefix="/api", tags=["Health"])
    
    @get("/health")
    def health_check(self) -> Dict[str, Any]:
        return {"status": "healthy"}
```

---

## 阶段4: 生命周期管理

### 4.1 Lifespan接口

创建 `src/core/lifespan/lifespan_interface.py`:

```python
"""
生命周期接口
"""
from abc import ABC, abstractmethod
from fastapi import FastAPI
from typing import Any


class LifespanProvider(ABC):
    """生命周期提供者接口"""
    
    def __init__(self, name: str, order: int = 0):
        self.name = name
        self.order = order
    
    @abstractmethod
    async def startup(self, app: FastAPI) -> Any:
        """启动逻辑"""
        pass
    
    @abstractmethod
    async def shutdown(self, app: FastAPI) -> None:
        """关闭逻辑"""
        pass
```

### 4.2 Lifespan工厂（简化版）

创建 `src/core/lifespan/lifespan_factory.py`:

```python
"""
生命周期工厂
"""
from contextlib import asynccontextmanager
from typing import List
from fastapi import FastAPI
from core.lifespan.lifespan_interface import LifespanProvider
from core.di.utils import get_beans_by_type
from core.observation.logger import get_logger

logger = get_logger(__name__)


def create_lifespan_with_providers(providers: List[LifespanProvider]):
    """创建生命周期管理器"""
    sorted_providers = sorted(providers, key=lambda x: x.order)
    
    @asynccontextmanager
    async def lifespan(app: FastAPI):
        try:
            # 启动
            for provider in sorted_providers:
                logger.info(f"启动: {provider.name} (order={provider.order})")
                await provider.startup(app)
            
            yield  # 应用运行
            
        finally:
            # 关闭
            for provider in reversed(sorted_providers):
                logger.info(f"关闭: {provider.name}")
                await provider.shutdown(app)
    
    return lifespan
```

---

## 阶段5: 整合应用

### 5.1 创建应用启动文件

创建 `src/app.py`:

```python
"""
应用模块
"""
from fastapi import FastAPI
from core.di.utils import get_beans_by_type, get_bean_by_type
from core.interface.controller.base_controller import BaseController
from base_app import create_base_app
from core.observation.logger import get_logger

logger = get_logger(__name__)


def create_business_app():
    """创建业务应用"""
    # 创建基础应用
    app = create_base_app()
    
    # 注册所有控制器
    controllers = get_beans_by_type(BaseController)
    for controller in controllers:
        controller.register_to_app(app)
    
    logger.info(f"应用已创建，注册了 {len(controllers)} 个控制器")
    return app


# 创建应用实例
app = create_business_app()
```

### 5.2 创建启动脚本

创建 `src/run.py`:

```python
"""
启动脚本
"""
import uvicorn
from app import app

if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=8000)
```

### 5.3 运行应用

```bash
# 设置环境变量
export ENV=dev

# 运行应用
python src/run.py

# 访问
# http://localhost:8000/docs
# http://localhost:8000/api/health
```

---

## 📊 搭建进度检查清单

### ✅ 阶段1: 基础设施
- [ ] 项目结构创建
- [ ] 日志系统实现
- [ ] 工具函数创建
- [ ] 环境变量加载

### ✅ 阶段2: 依赖注入
- [ ] Bean定义实现
- [ ] 容器实现
- [ ] 装饰器实现
- [ ] 测试通过

### ✅ 阶段3: Web框架
- [ ] FastAPI基础应用
- [ ] 路由控制器系统
- [ ] 控制器示例

### ✅ 阶段4: 生命周期
- [ ] Lifespan接口
- [ ] Lifespan工厂
- [ ] 生命周期提供者

### ✅ 阶段5: 整合
- [ ] 应用创建
- [ ] 启动脚本
- [ ] 应用运行成功

---

## 🎯 下一步扩展

完成基础搭建后，你可以：

1. **添加数据库支持** - 创建数据库连接提供者
2. **添加中间件** - 异常处理、请求日志等
3. **添加配置管理** - ConfigProvider
4. **添加组件扫描** - 自动发现和注册组件
5. **添加更多功能** - 缓存、队列、任务等

---

## 📚 参考资源

- 完整实现：查看 `src/core/` 目录
- 示例代码：查看 `src/examples/modules/` 目录
- 项目文档：查看 `docs/` 目录

---

**恭喜！你已经搭建了一个基础的项目框架！** 🎉

