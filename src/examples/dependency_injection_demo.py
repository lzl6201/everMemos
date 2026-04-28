#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
依赖注入 (Dependency Injection) 概念与实现演示

本文件展示如何在这个项目中使用依赖注入系统。
依赖注入是一种设计模式，通过将对象的依赖关系从内部创建转为外部注入，
实现了控制反转（IoC），提高了代码的可测试性和可维护性。

核心概念：
1. 依赖：一个类需要另一个类的实例来完成工作
2. 注入：由容器自动创建并提供依赖对象，而不是由类自己创建
3. 容器：管理所有组件（Bean）的生命周期和依赖关系
"""

from abc import ABC, abstractmethod
from typing import List, Dict, Optional
from core.di.decorators import component, service, repository, mock_impl
from core.di.utils import (
    get_bean,
    get_bean_by_type,
    get_beans_by_type,
    enable_mock_mode,
    disable_mock_mode,
    print_container_info,
)
from core.di.container import get_container


# ============================================================================
# 第一部分：传统方式 vs 依赖注入方式
# ============================================================================

print("=" * 80)
print("第一部分：传统方式 vs 依赖注入方式")
print("=" * 80)


# ----------------------------------------------------------------------------
# 传统方式：紧耦合，难以测试
# ----------------------------------------------------------------------------
class TraditionalEmailService:
    """传统方式：类自己创建依赖"""
    
    def __init__(self):
        # 直接创建依赖，导致紧耦合
        self.smtp_client = SMTPClient()
    
    def send_email(self, to: str, message: str):
        return self.smtp_client.send(to, message)


class SMTPClient:
    """模拟SMTP客户端"""
    def send(self, to: str, message: str):
        print(f"[SMTP] 发送邮件到 {to}: {message}")
        return True


# 问题：难以测试，无法替换SMTPClient


# ----------------------------------------------------------------------------
# 依赖注入方式：松耦合，易于测试
# ----------------------------------------------------------------------------
class EmailServiceInterface(ABC):
    """邮件服务接口（抽象）"""
    
    @abstractmethod
    def send_email(self, to: str, message: str) -> bool:
        pass


@service(name="email_service")
class EmailService(EmailServiceInterface):
    """邮件服务实现（通过构造函数注入依赖）"""
    
    def __init__(self, smtp_client: 'SMTPClientInterface'):
        """
        依赖注入：通过构造函数参数接收依赖
        
        Args:
            smtp_client: SMTP客户端，由容器自动注入
        """
        # 不需要自己创建，由容器注入
        self.smtp_client = smtp_client
        print(f"✓ EmailService 已创建，SMTP客户端已注入: {type(smtp_client).__name__}")
    
    def send_email(self, to: str, message: str) -> bool:
        """发送邮件"""
        return self.smtp_client.send(to, message)


class SMTPClientInterface(ABC):
    """SMTP客户端接口"""
    
    @abstractmethod
    def send(self, to: str, message: str) -> bool:
        pass


@component(name="smtp_client")
class SMTPClient(SMTPClientInterface):
    """SMTP客户端实现"""
    
    def send(self, to: str, message: str) -> bool:
        print(f"[SMTP] 发送邮件到 {to}: {message}")
        return True


# ============================================================================
# 第二部分：接口与多实现
# ============================================================================

print("\n" + "=" * 80)
print("第二部分：接口与多实现（Primary Bean 机制）")
print("=" * 80)


class NotificationServiceInterface(ABC):
    """通知服务接口"""
    
    @abstractmethod
    def notify(self, user: str, message: str) -> bool:
        pass


@component(name="email_notification", primary=True)
class EmailNotificationService(NotificationServiceInterface):
    """邮件通知服务（标记为Primary）"""
    
    def notify(self, user: str, message: str) -> bool:
        print(f"[Email通知] 发送给 {user}: {message}")
        return True


@component(name="sms_notification")
class SMSNotificationService(NotificationServiceInterface):
    """短信通知服务"""
    
    def notify(self, user: str, message: str) -> bool:
        print(f"[SMS通知] 发送给 {user}: {message}")
        return True


@service(name="user_service")
class UserService:
    """用户服务（依赖通知服务）"""
    
    def __init__(self, notification_service: NotificationServiceInterface):
        """
        当有多个实现时，容器会自动选择Primary实现
        
        Args:
            notification_service: 通知服务，自动注入Primary实现
        """
        self.notification_service = notification_service
        print(f"✓ UserService 已创建，通知服务已注入: {type(notification_service).__name__}")
    
    def create_user(self, username: str, email: str) -> Dict:
        """创建用户并发送通知"""
        user = {"username": username, "email": email}
        self.notification_service.notify(username, f"欢迎注册，{username}！")
        return user


# ============================================================================
# 第三部分：列表注入（获取所有实现）
# ============================================================================

print("\n" + "=" * 80)
print("第三部分：列表注入（获取所有实现）")
print("=" * 80)


class PaymentProcessorInterface(ABC):
    """支付处理器接口"""
    
    @abstractmethod
    def process(self, amount: float) -> bool:
        pass


@component(name="alipay_processor")
class AlipayProcessor(PaymentProcessorInterface):
    """支付宝支付处理器"""
    
    def process(self, amount: float) -> bool:
        print(f"[支付宝] 处理支付: ¥{amount}")
        return True


@component(name="wechat_processor")
class WeChatProcessor(PaymentProcessorInterface):
    """微信支付处理器"""
    
    def process(self, amount: float) -> bool:
        print(f"[微信支付] 处理支付: ¥{amount}")
        return True


@component(name="credit_card_processor")
class CreditCardProcessor(PaymentProcessorInterface):
    """信用卡支付处理器"""
    
    def process(self, amount: float) -> bool:
        print(f"[信用卡] 处理支付: ¥{amount}")
        return True


@service(name="payment_service")
class PaymentService:
    """支付服务（注入所有支付处理器）"""
    
    def __init__(self, processors: List[PaymentProcessorInterface]):
        """
        通过类型注解 List[PaymentProcessorInterface] 注入所有实现
        
        Args:
            processors: 所有支付处理器实现的列表
        """
        self.processors = processors
        processor_names = [p.__class__.__name__ for p in processors]
        print(f"✓ PaymentService 已创建，注入 {len(processors)} 个处理器: {', '.join(processor_names)}")
    
    def process_payment(self, amount: float, method: str = "alipay") -> bool:
        """处理支付"""
        # 根据方法选择对应的处理器
        processor_map = {
            "alipay": "AlipayProcessor",
            "wechat": "WeChatProcessor",
            "credit_card": "CreditCardProcessor",
        }
        
        target_class = processor_map.get(method)
        for processor in self.processors:
            if processor.__class__.__name__ == target_class:
                return processor.process(amount)
        
        return False


# ============================================================================
# 第四部分：Mock模式（测试友好）
# ============================================================================

print("\n" + "=" * 80)
print("第四部分：Mock模式（用于测试）")
print("=" * 80)


class DatabaseInterface(ABC):
    """数据库接口"""
    
    @abstractmethod
    def save(self, data: Dict) -> bool:
        pass
    
    @abstractmethod
    def find(self, id: int) -> Optional[Dict]:
        pass


@repository(name="mysql_database", primary=True)
class MySQLDatabase(DatabaseInterface):
    """MySQL数据库实现（生产环境）"""
    
    def save(self, data: Dict) -> bool:
        print(f"[MySQL] 保存数据: {data}")
        return True
    
    def find(self, id: int) -> Optional[Dict]:
        print(f"[MySQL] 查找数据 ID: {id}")
        return {"id": id, "name": "Test User"}


@mock_impl(name="mock_database")
class MockDatabase(DatabaseInterface):
    """Mock数据库实现（测试环境）"""
    
    def __init__(self):
        self._data = {}
        print("✓ MockDatabase 已创建（用于测试）")
    
    def save(self, data: Dict) -> bool:
        print(f"[Mock] 保存数据: {data}")
        self._data[data.get("id")] = data
        return True
    
    def find(self, id: int) -> Optional[Dict]:
        print(f"[Mock] 查找数据 ID: {id}")
        return self._data.get(id)


@service(name="data_service")
class DataService:
    """数据服务"""
    
    def __init__(self, database: DatabaseInterface):
        self.database = database
        print(f"✓ DataService 已创建，数据库已注入: {type(database).__name__}")
    
    def save_user(self, user: Dict) -> bool:
        return self.database.save(user)
    
    def get_user(self, user_id: int) -> Optional[Dict]:
        return self.database.find(user_id)


# ============================================================================
# 演示运行
# ============================================================================

def main():
    """主演示函数"""
    
    print("\n" + "=" * 80)
    print("开始演示依赖注入系统")
    print("=" * 80)
    
    # 显示容器信息
    print("\n📦 容器状态（所有已注册的Bean）:")
    print_container_info()
    
    # ========================================================================
    # 演示1：基本依赖注入
    # ========================================================================
    print("\n" + "-" * 80)
    print("演示1：基本依赖注入")
    print("-" * 80)
    
    # 获取邮件服务，容器会自动注入SMTP客户端
    email_service = get_bean_by_type(EmailServiceInterface)
    email_service.send_email("user@example.com", "Hello from DI!")
    
    # ========================================================================
    # 演示2：Primary Bean选择
    # ========================================================================
    print("\n" + "-" * 80)
    print("演示2：Primary Bean选择（自动选择主要实现）")
    print("-" * 80)
    
    user_service = get_bean("user_service")
    user_service.create_user("Alice", "alice@example.com")
    
    # 也可以手动获取所有实现
    all_notifications = get_beans_by_type(NotificationServiceInterface)
    print(f"\n所有通知服务实现数量: {len(all_notifications)}")
    for notification in all_notifications:
        notification.notify("Bob", "测试消息")
    
    # ========================================================================
    # 演示3：列表注入
    # ========================================================================
    print("\n" + "-" * 80)
    print("演示3：列表注入（获取所有支付处理器）")
    print("-" * 80)
    
    payment_service = get_bean("payment_service")
    payment_service.process_payment(100.0, "alipay")
    payment_service.process_payment(200.0, "wechat")
    payment_service.process_payment(300.0, "credit_card")
    
    # ========================================================================
    # 演示4：Mock模式切换
    # ========================================================================
    print("\n" + "-" * 80)
    print("演示4：Mock模式切换（测试环境）")
    print("-" * 80)
    
    print("\n【正常模式】使用生产数据库:")
    data_service = get_bean("data_service")
    data_service.save_user({"id": 1, "name": "Test User"})
    data_service.get_user(1)
    
    print("\n【启用Mock模式】切换到测试数据库:")
    enable_mock_mode()
    
    # 清空容器缓存，重新获取（在实际项目中，Mock模式应该在启动时设置）
    container = get_container()
    container._invalidate_cache()
    
    # 注意：在Mock模式下，容器会优先选择Mock实现
    # 这里需要重新获取，因为单例已经创建
    print("(注意：已创建的Bean不会改变，这里仅演示概念)")
    
    print("\n【禁用Mock模式】恢复生产环境:")
    disable_mock_mode()
    
    # ========================================================================
    # 演示5：按名称获取Bean
    # ========================================================================
    print("\n" + "-" * 80)
    print("演示5：按名称获取Bean")
    print("-" * 80)
    
    email_service_by_name = get_bean("email_service")
    print(f"通过名称获取的邮件服务类型: {type(email_service_by_name).__name__}")
    
    # ========================================================================
    # 总结
    # ========================================================================
    print("\n" + "=" * 80)
    print("依赖注入的优势总结")
    print("=" * 80)
    print("""
    1. ✅ 松耦合：类不直接创建依赖，而是通过接口接收
    2. ✅ 可测试：可以轻松替换为Mock实现进行测试
    3. ✅ 可维护：依赖关系清晰，易于修改和扩展
    4. ✅ 可扩展：新增实现只需注册到容器，无需修改使用方代码
    5. ✅ 控制反转：由容器管理对象的创建和生命周期
    6. ✅ 单一职责：每个类只关注自己的核心功能
    """)
    
    print("\n📚 依赖注入使用流程：")
    print("""
    1. 定义接口（抽象类）：明确依赖的契约
    2. 实现接口：创建具体的实现类
    3. 使用装饰器注册：@component, @service, @repository 等
    4. 构造函数注入：在构造函数中声明需要的依赖类型
    5. 从容器获取：使用 get_bean() 或 get_bean_by_type() 获取实例
    
    容器会自动：
    - 分析依赖关系
    - 按正确的顺序创建对象
    - 注入所有依赖
    - 管理对象生命周期（单例/原型）
    """)


if __name__ == "__main__":
    main()

