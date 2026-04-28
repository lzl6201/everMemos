#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
依赖注入 - 最简单的入门示例

这个示例展示了依赖注入的核心概念，用最简单的代码演示：
1. 如何定义接口和实现
2. 如何使用装饰器注册组件
3. 如何自动注入依赖
"""

from abc import ABC, abstractmethod
from core.di.decorators import service, component
from core.di.utils import get_bean_by_type


# ============================================================================
# 步骤1: 定义接口（抽象类）
# ============================================================================
class MessageSender(ABC):
    """消息发送器接口"""
    
    @abstractmethod
    def send(self, message: str) -> bool:
        """发送消息"""
        pass


# ============================================================================
# 步骤2: 实现接口（使用装饰器注册到容器）
# ============================================================================
@component(name="email_sender", primary=True)
class EmailSender(MessageSender):
    """邮件发送器实现（标记为Primary，优先选择）"""
    
    def send(self, message: str) -> bool:
        print(f"📧 通过邮件发送: {message}")
        return True


@component(name="sms_sender")
class SMSSender(MessageSender):
    """短信发送器实现"""
    
    def send(self, message: str) -> bool:
        print(f"💬 通过短信发送: {message}")
        return True


# ============================================================================
# 步骤3: 创建服务类（通过构造函数注入依赖）
# ============================================================================
@service(name="notification_service")
class NotificationService:
    """通知服务：依赖消息发送器"""
    
    def __init__(self, message_sender: MessageSender):
        """
        依赖注入：容器会自动找到 MessageSender 的实现并注入
        
        Args:
            message_sender: 消息发送器，由容器自动注入
        """
        self.message_sender = message_sender
        print(f"✓ NotificationService 创建成功，已注入: {type(message_sender).__name__}")
    
    def notify(self, message: str):
        """发送通知"""
        return self.message_sender.send(message)


# ============================================================================
# 步骤4: 使用服务（从容器获取）
# ============================================================================
def main():
    """主函数：演示依赖注入的使用"""
    
    print("=" * 60)
    print("依赖注入简单示例")
    print("=" * 60)
    
    # 从容器获取通知服务
    # 容器会自动：
    # 1. 创建 MessageSender 的实现（EmailSender）
    # 2. 创建 NotificationService
    # 3. 将 MessageSender 注入到 NotificationService
    service = get_bean_by_type(NotificationService)
    
    # 使用服务
    service.notify("Hello, 依赖注入!")
    
    print("\n" + "=" * 60)
    print("完成！")
    print("=" * 60)
    print("""
核心要点：
1. 使用 @component 或 @service 装饰器注册组件
2. 在构造函数中声明需要的依赖类型
3. 容器会自动创建对象并注入依赖
4. 不需要手动 new 对象，一切都由容器管理
    """)


if __name__ == "__main__":
    main()

