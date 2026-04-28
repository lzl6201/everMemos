from core.di.decorators import component, service, repository, factory
from core.di.container import get_container, DIContainer
from core.di.scanner import ComponentScanner

from abc import ABC, abstractmethod


# 定义接口
class MessageSender(ABC):
    @abstractmethod
    def send(self, to: str, content: str) -> bool:
        pass


# 实现1: 邮件发送
@service("email_sender")
class EmailSender(MessageSender):
    def send(self, to: str, content: str) -> bool:
        print(f"Sending email to {to}: {content}")
        return True


# 实现2: 短信发送
@service("sms_sender")
class SmsSender(MessageSender):
    def send(self, to: str, content: str) -> bool:
        print(f"Sending SMS to {to}: {content}")
        return True


# 实现3: 推送通知（Primary）
@service("push_sender", primary=True)
class PushSender(MessageSender):
    def send(self, to: str, content: str) -> bool:
        print(f"Sending push notification to {to}: {content}")
        return True


# 策略模式应用
@service("notification_service")
class NotificationService:
    def __init__(self):
        # 获取所有消息发送实现
        self.senders = get_container().get_beans_by_type(MessageSender)

    def notify_all(self, user: str, message: str):
        """使用所有渠道发送通知"""
        results = []
        for sender in self.senders:
            result = sender.send(user, message)
            results.append((type(sender).__name__, result))
        return results

    def notify_by_preference(self, user: str, message: str, channel: str):
        """根据用户偏好选择渠道"""
        sender_map = {
            "email": "email_sender",
            "sms": "sms_sender",
            "push": "push_sender"
        }
        sender_name = sender_map.get(channel)
        if sender_name:
            sender = get_container().get_bean(sender_name)
            return sender.send(user, message)
        return False


container = get_container()

# 获取Primary实现（PushSender）
sender = container.get_bean_by_type(MessageSender)
sender.send("user123", "Hello")

# 获取所有实现
all_senders = container.get_beans_by_type(MessageSender)
for sender in all_senders:
    sender.send("user123", "Broadcast message")

# 按名称获取特定实现
email_sender = container.get_bean("email_sender")
sms_sender = container.get_bean("sms_sender")

# 1. 从IOC容器中获取NotificationService的实例
notification_service = container.get_bean("notification_service")
# 2. 调用notify_all方法：使用所有渠道发送通知
print("===== 调用notify_all方法 =====")
all_results = notification_service.notify_all("张三", "您有一条新的系统通知")
print(f"所有渠道发送结果：{all_results}")

# 3. 调用notify_by_preference方法：根据用户偏好选择渠道（如短信）
print("\n===== 调用notify_by_preference方法（短信渠道） =====")
sms_result = notification_service.notify_by_preference("李四", "您的订单已发货", "sms")
print(f"短信渠道发送结果：{sms_result}")

# 4. 调用notify_by_preference方法：传入不存在的渠道（返回False）
print("\n===== 调用notify_by_preference方法（不存在的渠道） =====")
invalid_result = notification_service.notify_by_preference("王五", "测试消息", "wechat")
print(f"无效渠道发送结果：{invalid_result}")
