#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
依赖注入核心概念演示

这个文件展示了依赖注入系统的核心机制，用最少的代码说明：
1. 容器如何管理对象
2. 依赖如何自动解析和注入
3. 对象生命周期管理
"""

from abc import ABC, abstractmethod
from core.di.container import get_container
from core.di.decorators import component, service
from core.di.utils import get_bean_by_type, print_container_info


# ============================================================================
# 概念演示：依赖注入如何工作
# ============================================================================

print("=" * 80)
print("依赖注入核心概念演示")
print("=" * 80)


# ----------------------------------------------------------------------------
# 1. 定义接口（抽象类）
# ----------------------------------------------------------------------------
print("\n【步骤1】定义接口（抽象类）")
print("-" * 80)

class LoggerInterface(ABC):
    """日志记录器接口"""
    
    @abstractmethod
    def log(self, message: str):
        pass


# ----------------------------------------------------------------------------
# 2. 实现接口并注册到容器
# ----------------------------------------------------------------------------
print("\n【步骤2】实现接口并注册到容器（使用 @component 装饰器）")
print("-" * 80)

@component(name="console_logger", primary=True)
class ConsoleLogger(LoggerInterface):
    """控制台日志记录器"""
    
    def __init__(self):
        print("  → ConsoleLogger 实例被创建")
    
    def log(self, message: str):
        print(f"  [LOG] {message}")


# ----------------------------------------------------------------------------
# 3. 创建依赖该接口的服务
# ----------------------------------------------------------------------------
print("\n【步骤3】创建依赖该接口的服务（通过构造函数注入）")
print("-" * 80)

@service(name="user_service")
class UserService:
    """用户服务：依赖日志记录器"""
    
    def __init__(self, logger: LoggerInterface):
        """
        依赖注入：容器会自动解析 LoggerInterface 并注入其实现
        
        过程：
        1. 容器发现需要 LoggerInterface 类型的参数
        2. 查找所有实现了 LoggerInterface 的Bean
        3. 选择 Primary 实现（ConsoleLogger）
        4. 创建 ConsoleLogger 实例（如果还没有）
        5. 注入到 UserService 的构造函数
        """
        print("  → UserService 构造函数被调用")
        print(f"  → 容器自动注入了: {type(logger).__name__}")
        self.logger = logger
    
    def create_user(self, name: str):
        """创建用户"""
        self.logger.log(f"创建用户: {name}")
        return {"name": name}


# ----------------------------------------------------------------------------
# 4. 从容器获取服务（自动完成依赖注入）
# ----------------------------------------------------------------------------
print("\n【步骤4】从容器获取服务（容器自动完成所有依赖注入）")
print("-" * 80)

def main():
    """演示依赖注入的完整流程"""
    
    print("\n容器当前状态:")
    print_container_info()
    
    print("\n开始获取 UserService:")
    print("容器会自动：")
    print("  1. 检查 UserService 是否需要依赖")
    print("  2. 查找 LoggerInterface 的实现")
    print("  3. 创建 LoggerInterface 的实例（ConsoleLogger）")
    print("  4. 创建 UserService 实例，并注入 LoggerInterface")
    print("  5. 返回 UserService 实例\n")
    
    # 从容器获取服务
    # 这一步会触发完整的依赖注入流程
    user_service = get_bean_by_type(UserService)
    
    print("\n使用服务:")
    user_service.create_user("Alice")
    user_service.create_user("Bob")
    
    # 再次获取，容器会返回同一个实例（单例模式）
    print("\n再次获取 UserService（单例模式，返回同一个实例）:")
    user_service2 = get_bean_by_type(UserService)
    print(f"  两次获取的是同一个实例: {user_service is user_service2}")
    
    print("\n" + "=" * 80)
    print("依赖注入的核心优势")
    print("=" * 80)
    print("""
    ✅ 自动依赖解析：容器自动找到并注入依赖
    ✅ 生命周期管理：容器管理对象的创建和销毁
    ✅ 单例模式：默认情况下，每个Bean只有一个实例
    ✅ 松耦合：类不需要知道如何创建依赖，只需要声明需要什么
    ✅ 易于测试：可以轻松替换为Mock实现
    """)


if __name__ == "__main__":
    main()

