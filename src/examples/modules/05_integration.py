#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
模块5：模块整合示例

展示所有核心模块如何协同工作：
1. 配置管理 → 加载配置
2. Lifespan → 管理应用生命周期
3. 依赖注入 → 管理组件依赖关系
4. 路由注册 → 注册API路由
"""

from fastapi import FastAPI
from typing import Dict, Any
from core.di.decorators import component, controller, service
from core.di.utils import get_beans_by_type, get_bean_by_type
from core.interface.controller.base_controller import BaseController, get, post
from core.lifespan.lifespan_factory import LifespanFactory
from base_app import create_base_app
from core.observation.logger import get_logger

logger = get_logger(__name__)


# ============================================================================
# 步骤1：配置管理
# ============================================================================

@component(name="app_config")
class AppConfig:
    """应用配置"""
    
    def __init__(self):
        self.app_name = "整合示例应用"
        self.version = "1.0.0"
        self.debug = True


# ============================================================================
# 步骤2：业务服务（依赖注入）
# ============================================================================

@service(name="user_business_service")
class UserBusinessService:
    """用户业务服务"""
    
    def __init__(self, config: AppConfig):
        """依赖注入：配置"""
        self.config = config
        logger.info(f"  → UserBusinessService 已创建，应用名称: {config.app_name}")
    
    def get_user_info(self, user_id: int) -> Dict[str, Any]:
        """获取用户信息"""
        return {
            "id": user_id,
            "name": f"User {user_id}",
            "app_name": self.config.app_name
        }
    
    def create_user(self, name: str) -> Dict[str, Any]:
        """创建用户"""
        return {
            "id": 1,
            "name": name,
            "status": "created"
        }


# ============================================================================
# 步骤3：控制器（路由注册）
# ============================================================================

@controller(name="user_api_controller")
class UserAPIController(BaseController):
    """用户API控制器"""
    
    def __init__(self, user_service: UserBusinessService):
        """依赖注入：业务服务"""
        super().__init__(prefix="/api/users", tags=["Users"], default_auth="none")
        self.user_service = user_service
        logger.info("  → UserAPIController 已创建")
    
    @get("/{user_id}", summary="获取用户信息")
    def get_user(self, user_id: int) -> Dict[str, Any]:
        """获取用户信息"""
        return self.user_service.get_user_info(user_id)
    
    @post("/", summary="创建用户")
    def create_user(self, name: str) -> Dict[str, Any]:
        """创建用户"""
        return self.user_service.create_user(name)


# ============================================================================
# 步骤4：Lifespan提供者
# ============================================================================

from core.lifespan.lifespan_interface import LifespanProvider

@component(name="demo_lifespan_provider")
class DemoLifespanProvider(LifespanProvider):
    """演示生命周期提供者"""
    
    def __init__(self):
        super().__init__(name="demo", order=30)
    
    async def startup(self, app: FastAPI) -> Dict[str, Any]:
        """启动逻辑：注册控制器"""
        logger.info("  → [Lifespan] 正在注册控制器...")
        
        # 通过依赖注入获取所有控制器并注册
        controllers = get_beans_by_type(BaseController)
        for controller in controllers:
            controller.register_to_app(app)
            logger.info(f"    ✓ {controller.__class__.__name__} 已注册")
        
        logger.info(f"  → [Lifespan] 控制器注册完成，共 {len(controllers)} 个")
        
        return {
            "controllers_count": len(controllers)
        }
    
    async def shutdown(self, app: FastAPI) -> None:
        """关闭逻辑"""
        logger.info("  → [Lifespan] 正在关闭...")


# ============================================================================
# 模块整合演示
# ============================================================================

def demonstrate_integration():
    """演示模块整合"""
    
    print("=" * 80)
    print("模块整合示例：所有核心模块协同工作")
    print("=" * 80)
    
    # 步骤1：创建基础应用（包含Lifespan）
    print("\n【步骤1】创建基础应用")
    print("-" * 80)
    print("  1.1 获取Lifespan工厂")
    lifespan_factory = get_bean_by_type(LifespanFactory)
    
    print("  1.2 创建自动Lifespan（包含所有提供者）")
    combined_lifespan = lifespan_factory.create_auto_lifespan()
    
    print("  1.3 创建FastAPI基础应用")
    app = create_base_app(lifespan_context=combined_lifespan)
    print("  ✓ 基础应用已创建（包含CORS、异常处理、中间件等）")
    
    # 步骤2：显示依赖注入容器状态
    print("\n【步骤2】依赖注入容器状态")
    print("-" * 80)
    from core.di.utils import print_container_info
    print_container_info()
    
    print("\n【步骤3】应用启动流程说明")
    print("-" * 80)
    print("""
    当应用启动时，会按以下顺序执行：
    
    1. 依赖注入容器初始化
       - 扫描所有被装饰的类（@component, @service, @controller等）
       - 建立依赖关系图
       - 准备Bean定义
    
    2. Lifespan启动（按order顺序）
       - Database Lifespan (order=10)
       - Cache Lifespan (order=15)
       - Business Lifespan (order=20)
       - Demo Lifespan (order=30) ← 在这里注册控制器
    
    3. 控制器自动注册
       - 通过 get_beans_by_type(BaseController) 获取所有控制器
       - 调用 controller.register_to_app(app) 注册路由
    
    4. 应用就绪
       - 所有路由已注册
       - 所有服务已初始化
       - 可以开始处理HTTP请求
    """)
    
    print("\n" + "=" * 80)
    print("模块协作流程图")
    print("=" * 80)
    print("""
    ┌─────────────────────────────────────────────────────────────┐
    │                     应用启动流程                              │
    └─────────────────────────────────────────────────────────────┘
                            │
                            ▼
    ┌─────────────────────────────────────────────────────────────┐
    │  1. 配置管理 (ConfigProvider)                                │
    │     - 加载配置文件                                           │
    │     - 读取环境变量                                           │
    │     - 缓存配置数据                                           │
    └─────────────────────────────────────────────────────────────┘
                            │
                            ▼
    ┌─────────────────────────────────────────────────────────────┐
    │  2. 依赖注入容器 (DI Container)                              │
    │     - 注册所有组件 (@component, @service等)                  │
    │     - 分析依赖关系                                           │
    │     - 创建Bean实例                                           │
    └─────────────────────────────────────────────────────────────┘
                            │
                            ▼
    ┌─────────────────────────────────────────────────────────────┐
    │  3. Lifespan管理 (LifespanProvider)                          │
    │     - 按order顺序启动                                        │
    │     - 初始化数据库连接                                       │
    │     - 初始化缓存服务                                         │
    │     - 注册业务组件                                           │
    └─────────────────────────────────────────────────────────────┘
                            │
                            ▼
    ┌─────────────────────────────────────────────────────────────┐
    │  4. 路由注册 (BaseController)                                │
    │     - 扫描所有控制器                                         │
    │     - 收集路由装饰器标记的方法                               │
    │     - 注册到FastAPI应用                                      │
    └─────────────────────────────────────────────────────────────┘
                            │
                            ▼
    ┌─────────────────────────────────────────────────────────────┐
    │                    应用运行                                  │
    │     - 处理HTTP请求                                           │
    │     - 依赖注入自动解析                                       │
    │     - 执行业务逻辑                                           │
    └─────────────────────────────────────────────────────────────┘
                            │
                            ▼
    ┌─────────────────────────────────────────────────────────────┐
    │                    应用关闭                                  │
    │     - Lifespan按逆序关闭                                     │
    │     - 清理资源                                               │
    │     - 关闭连接                                               │
    └─────────────────────────────────────────────────────────────┘
    """)
    
    return app


def main():
    """主函数"""
    app = demonstrate_integration()
    
    print("\n" + "=" * 80)
    print("如何使用")
    print("=" * 80)
    print("""
    在实际项目中，这些模块的工作流程是：
    
    1. 应用启动 (run.py)
       - 加载环境变量
       - 初始化依赖注入
       - 创建FastAPI应用
       - 启动HTTP服务器
    
    2. 请求处理
       - FastAPI接收HTTP请求
       - 路由匹配到对应的控制器方法
       - 依赖注入自动解析控制器依赖
       - 执行业务逻辑
       - 返回响应
    
    3. 应用关闭
       - 接收关闭信号
       - Lifespan按逆序关闭所有提供者
       - 清理资源
    """)


if __name__ == "__main__":
    main()

