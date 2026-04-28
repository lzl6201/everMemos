#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
模块2：依赖注入实现机制

展示依赖注入容器的核心实现和工作原理

核心概念：
1. DI容器：管理所有Bean（组件）的生命周期和依赖关系
2. Bean注册：使用装饰器将类注册到容器
3. 依赖解析：容器自动分析构造函数参数并注入依赖
4. 作用域管理：单例模式、原型模式、工厂模式
"""

from abc import ABC, abstractmethod
from typing import List
from core.di.decorators import component, service, repository
from core.di.utils import (
    get_bean,
    get_bean_by_type,
    get_beans_by_type,
    print_container_info
)
from core.di.container import get_container


# ============================================================================
# 示例1：基本依赖注入
# ============================================================================

class LoggerInterface(ABC):
    """日志记录器接口"""
    
    @abstractmethod
    def log(self, message: str):
        pass


@component(name="console_logger", primary=True)
class ConsoleLogger(LoggerInterface):
    """控制台日志记录器"""
    
    def log(self, message: str):
        print(f"[LOG] {message}")


@component(name="file_logger")
class FileLogger(LoggerInterface):
    """文件日志记录器"""
    
    def log(self, message: str):
        print(f"[FILE] {message}")


@service(name="user_service")
class UserService:
    """用户服务：依赖日志记录器"""
    
    def __init__(self, logger: LoggerInterface):
        """
        依赖注入：容器会自动注入 LoggerInterface 的实现
        当有多个实现时，会选择 Primary 实现
        """
        self.logger = logger
        print(f"  → UserService 已创建，注入: {type(logger).__name__}")
    
    def create_user(self, name: str):
        self.logger.log(f"创建用户: {name}")
        return {"name": name}


# ============================================================================
# 示例2：多层次依赖注入
# ============================================================================

class DatabaseInterface(ABC):
    """数据库接口"""
    
    @abstractmethod
    def save(self, data: dict) -> bool:
        pass


@repository(name="mysql_database", primary=True)
class MySQLDatabase(DatabaseInterface):
    """MySQL数据库实现"""
    
    def save(self, data: dict) -> bool:
        print(f"[MySQL] 保存: {data}")
        return True


@service(name="order_service")
class OrderService:
    """订单服务：依赖数据库和日志"""
    
    def __init__(self, database: DatabaseInterface, logger: LoggerInterface):
        """
        注入多个依赖：容器会自动解析所有依赖并注入
        """
        self.database = database
        self.logger = logger
        print(f"  → OrderService 已创建")
        print(f"     - 数据库: {type(database).__name__}")
        print(f"     - 日志: {type(logger).__name__}")
    
    def create_order(self, order_data: dict):
        self.logger.log(f"创建订单: {order_data}")
        self.database.save(order_data)
        return order_data


# ============================================================================
# 示例3：列表注入（获取所有实现）
# ============================================================================

class PaymentProcessor(ABC):
    """支付处理器接口"""
    
    @abstractmethod
    def process(self, amount: float) -> bool:
        pass


@component(name="alipay_processor")
class AlipayProcessor(PaymentProcessor):
    """支付宝处理器"""
    
    def process(self, amount: float) -> bool:
        print(f"[支付宝] 处理支付: ¥{amount}")
        return True


@component(name="wechat_processor")
class WeChatProcessor(PaymentProcessor):
    """微信支付处理器"""
    
    def process(self, amount: float) -> bool:
        print(f"[微信] 处理支付: ¥{amount}")
        return True


@service(name="payment_service")
class PaymentService:
    """支付服务：注入所有支付处理器"""
    
    def __init__(self, processors: List[PaymentProcessor]):
        """
        列表注入：使用 List[Interface] 类型注解注入所有实现
        """
        self.processors = processors
        processor_names = [p.__class__.__name__ for p in processors]
        print(f"  → PaymentService 已创建，注入 {len(processors)} 个处理器:")
        for name in processor_names:
            print(f"     - {name}")
    
    def process_payment(self, amount: float, method: str = "alipay"):
        """处理支付"""
        for processor in self.processors:
            if method.lower() in processor.__class__.__name__.lower():
                return processor.process(amount)
        return False


# ============================================================================
# 依赖注入机制演示
# ============================================================================

def demonstrate_dependency_injection():
    """演示依赖注入机制"""
    
    print("=" * 80)
    print("依赖注入实现机制演示")
    print("=" * 80)
    
    # 1. 显示容器状态
    print("\n【步骤1】容器当前状态")
    print_container_info()
    
    # 2. 基本依赖注入
    print("\n【步骤2】基本依赖注入（单个依赖）")
    print("-" * 80)
    print("  获取 UserService，容器会自动注入 LoggerInterface")
    user_service = get_bean_by_type(UserService)
    user_service.create_user("Alice")
    
    # 3. 多层次依赖注入
    print("\n【步骤3】多层次依赖注入（多个依赖）")
    print("-" * 80)
    print("  获取 OrderService，容器会自动注入 Database 和 Logger")
    order_service = get_bean_by_type(OrderService)
    order_service.create_order({"id": 1, "product": "商品A"})
    
    # 4. 列表注入
    print("\n【步骤4】列表注入（获取所有实现）")
    print("-" * 80)
    print("  获取 PaymentService，容器会注入所有 PaymentProcessor 实现")
    payment_service = get_bean_by_type(PaymentService)
    payment_service.process_payment(100.0, "alipay")
    payment_service.process_payment(200.0, "wechat")
    
    # 5. 按名称获取Bean
    print("\n【步骤5】按名称获取Bean")
    print("-" * 80)
    user_service_by_name = get_bean("user_service")
    print(f"  通过名称获取: {type(user_service_by_name).__name__}")
    
    # 6. 获取所有实现
    print("\n【步骤6】获取接口的所有实现")
    print("-" * 80)
    all_loggers = get_beans_by_type(LoggerInterface)
    print(f"  LoggerInterface 的所有实现 ({len(all_loggers)} 个):")
    for logger in all_loggers:
        print(f"    - {logger.__class__.__name__}")
    
    # 7. 容器内部机制说明
    print("\n【步骤7】容器内部机制说明")
    print("-" * 80)
    container = get_container()
    
    print("  容器的工作流程：")
    print("    1. 扫描所有被 @component/@service/@repository 装饰的类")
    print("    2. 分析构造函数的参数类型注解")
    print("    3. 建立依赖关系图")
    print("    4. 按依赖顺序创建Bean实例")
    print("    5. 将依赖注入到构造函数")
    print("    6. 缓存单例实例（SINGLETON作用域）")
    
    print("\n  依赖解析策略：")
    print("    - 单个依赖：查找该类型的所有实现，选择Primary或唯一实现")
    print("    - List[Interface]：注入该接口的所有实现")
    print("    - 循环依赖检测：如果发现循环依赖会抛出异常")
    print("    - 作用域管理：SINGLETON（单例）、PROTOTYPE（每次创建新实例）")
    
    print("\n" + "=" * 80)
    print("依赖注入的优势")
    print("=" * 80)
    print("""
    ✅ 松耦合：类不需要知道如何创建依赖，只需要声明需要什么
    ✅ 可测试：可以轻松替换为Mock实现
    ✅ 可维护：依赖关系清晰，易于修改和扩展
    ✅ 可扩展：新增实现只需注册到容器，无需修改使用方代码
    ✅ 生命周期管理：容器管理对象的创建和销毁
    ✅ 自动依赖解析：容器自动分析并注入所有依赖
    """)


def main():
    """主函数"""
    demonstrate_dependency_injection()


if __name__ == "__main__":
    main()

