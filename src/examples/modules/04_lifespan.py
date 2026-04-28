#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
模块4：Lifespan（生命周期）注册机制

展示如何使用 LifespanProvider 管理应用的生命周期

核心概念：
1. LifespanProvider：生命周期提供者接口
2. 启动顺序：通过 order 参数控制启动顺序
3. 生命周期管理：startup（启动）和 shutdown（关闭）
4. LifespanFactory：自动组合所有生命周期提供者
"""

from fastapi import FastAPI
from typing import Dict, Any
from core.lifespan.lifespan_interface import LifespanProvider
from core.lifespan.lifespan_factory import LifespanFactory
from core.di.decorators import component
from core.di.utils import get_bean_by_type
from core.observation.logger import get_logger

logger = get_logger(__name__)


# ============================================================================
# 示例1：数据库生命周期提供者
# ============================================================================

@component(name="database_lifespan_provider")
class DatabaseLifespanProvider(LifespanProvider):
    """数据库生命周期提供者（order=10，最先启动）"""
    
    def __init__(self):
        super().__init__(name="database", order=10)
        self.connection_pool = None
    
    async def startup(self, app: FastAPI) -> Dict[str, Any]:
        """
        启动数据库连接
        
        Args:
            app: FastAPI应用实例
        
        Returns:
            Dict: 启动信息
        """
        logger.info("  → [数据库] 正在初始化连接池...")
        
        # 模拟数据库连接初始化
        self.connection_pool = {"status": "connected", "host": "localhost"}
        app.state.database_pool = self.connection_pool
        
        logger.info("  → [数据库] 连接池初始化完成")
        
        return {
            "status": "ready",
            "pool_size": 10
        }
    
    async def shutdown(self, app: FastAPI) -> None:
        """
        关闭数据库连接
        
        Args:
            app: FastAPI应用实例
        """
        logger.info("  → [数据库] 正在关闭连接池...")
        self.connection_pool = None
        if hasattr(app.state, 'database_pool'):
            delattr(app.state, 'database_pool')
        logger.info("  → [数据库] 连接池已关闭")


# ============================================================================
# 示例2：缓存生命周期提供者
# ============================================================================

@component(name="cache_lifespan_provider")
class CacheLifespanProvider(LifespanProvider):
    """缓存生命周期提供者（order=15，在数据库之后）"""
    
    def __init__(self):
        super().__init__(name="cache", order=15)
        self.redis_client = None
    
    async def startup(self, app: FastAPI) -> Dict[str, Any]:
        """
        启动缓存服务
        
        Args:
            app: FastAPI应用实例
        
        Returns:
            Dict: 启动信息
        """
        logger.info("  → [缓存] 正在初始化Redis连接...")
        
        # 模拟Redis连接初始化
        self.redis_client = {"status": "connected", "host": "localhost:6379"}
        app.state.redis_client = self.redis_client
        
        logger.info("  → [缓存] Redis连接初始化完成")
        
        return {
            "status": "ready",
            "max_connections": 100
        }
    
    async def shutdown(self, app: FastAPI) -> None:
        """
        关闭缓存服务
        
        Args:
            app: FastAPI应用实例
        """
        logger.info("  → [缓存] 正在关闭Redis连接...")
        self.redis_client = None
        if hasattr(app.state, 'redis_client'):
            delattr(app.state, 'redis_client')
        logger.info("  → [缓存] Redis连接已关闭")


# ============================================================================
# 示例3：业务逻辑生命周期提供者
# ============================================================================

@component(name="business_lifespan_provider")
class BusinessLifespanProvider(LifespanProvider):
    """业务逻辑生命周期提供者（order=20，最后启动）"""
    
    def __init__(self):
        super().__init__(name="business", order=20)
    
    async def startup(self, app: FastAPI) -> Dict[str, Any]:
        """
        启动业务逻辑
        
        Args:
            app: FastAPI应用实例
        
        Returns:
            Dict: 启动信息
        """
        logger.info("  → [业务] 正在初始化业务逻辑...")
        
        # 确保数据库和缓存已经初始化
        assert hasattr(app.state, 'database_pool'), "数据库未初始化"
        assert hasattr(app.state, 'redis_client'), "缓存未初始化"
        
        # 初始化业务组件
        app.state.business_ready = True
        
        logger.info("  → [业务] 业务逻辑初始化完成")
        
        return {
            "status": "ready",
            "components": ["users", "orders", "payments"]
        }
    
    async def shutdown(self, app: FastAPI) -> None:
        """
        关闭业务逻辑
        
        Args:
            app: FastAPI应用实例
        """
        logger.info("  → [业务] 正在关闭业务逻辑...")
        if hasattr(app.state, 'business_ready'):
            delattr(app.state, 'business_ready')
        logger.info("  → [业务] 业务逻辑已关闭")


# ============================================================================
# Lifespan机制演示
# ============================================================================

def demonstrate_lifespan():
    """演示Lifespan机制"""
    
    print("=" * 80)
    print("Lifespan（生命周期）注册机制演示")
    print("=" * 80)
    
    # 1. 获取生命周期工厂
    print("\n【步骤1】获取生命周期工厂")
    print("-" * 80)
    lifespan_factory = get_bean_by_type(LifespanFactory)
    
    # 2. 列出所有可用的生命周期提供者
    print("\n【步骤2】列出所有可用的生命周期提供者")
    print("-" * 80)
    providers = lifespan_factory.list_available_providers()
    print(f"  找到 {len(providers)} 个生命周期提供者:")
    for provider in providers:
        print(f"    - {provider.name} (order={provider.order})")
    
    # 3. 创建组合的生命周期管理器
    print("\n【步骤3】创建组合的生命周期管理器")
    print("-" * 80)
    print("  使用 create_auto_lifespan() 自动组合所有提供者")
    combined_lifespan = lifespan_factory.create_auto_lifespan()
    print("  ✓ 生命周期管理器已创建")
    
    # 4. 创建FastAPI应用并演示生命周期
    print("\n【步骤4】创建FastAPI应用并演示生命周期")
    print("-" * 80)
    print("  创建FastAPI应用，传入生命周期管理器")
    app = FastAPI(lifespan=combined_lifespan, title="Lifespan示例")
    
    print("\n  生命周期启动顺序（按order从小到大）:")
    print("    1. database (order=10)  - 数据库连接")
    print("    2. cache (order=15)     - 缓存服务")
    print("    3. business (order=20)  - 业务逻辑")
    print("\n  关闭顺序（按order从大到小）:")
    print("    1. business (order=20)  - 业务逻辑")
    print("    2. cache (order=15)     - 缓存服务")
    print("    3. database (order=10)  - 数据库连接")
    
    print("\n" + "=" * 80)
    print("Lifespan机制说明")
    print("=" * 80)
    print("""
    核心概念：
    
    1. LifespanProvider 接口
       - startup(app): 启动逻辑，在应用启动时执行
       - shutdown(app): 关闭逻辑，在应用关闭时执行
       - order: 执行顺序，数字越小越先执行
    
    2. 启动顺序
       - 所有提供者按 order 从小到大依次启动
       - 可以依赖之前启动的提供者
       - 启动信息存储在 app.state 中
    
    3. 关闭顺序
       - 所有提供者按 order 从大到小依次关闭
       - 确保依赖关系正确清理
       - 即使某个提供者关闭失败，其他提供者仍会继续关闭
    
    4. LifespanFactory
       - create_auto_lifespan(): 自动组合所有已注册的提供者
       - create_lifespan_with_names(): 根据名称创建生命周期
       - create_lifespan_with_orders(): 根据order值创建生命周期
    
    使用场景：
    ✅ 数据库连接初始化
    ✅ 缓存服务初始化
    ✅ 业务组件初始化
    ✅ 后台任务启动
    ✅ 资源清理
    """)


def main():
    """主函数"""
    demonstrate_lifespan()


if __name__ == "__main__":
    main()

