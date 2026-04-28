#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
模块3：配置管理机制

展示如何统一管理应用配置

核心概念：
1. ConfigProvider：配置提供者，统一管理配置文件
2. 环境变量加载：通过 load_env 模块加载环境变量
3. 配置缓存：配置加载后缓存，避免重复读取
4. 配置文件支持：支持 YAML、JSON 格式
"""

import os
from pathlib import Path
from typing import Dict, Any
from core.di.decorators import component
from core.di.utils import get_bean_by_type


# ============================================================================
# 示例：配置提供者实现
# ============================================================================

@component(name="config_provider")
class ConfigProvider:
    """配置提供者：统一管理配置文件"""
    
    def __init__(self):
        """初始化配置提供者"""
        # 配置文件目录
        self.config_dir = Path(__file__).parent.parent.parent / "config"
        self._cache: Dict[str, Any] = {}
        print(f"  → ConfigProvider 初始化，配置目录: {self.config_dir}")
    
    def get_config(self, config_name: str) -> Dict[str, Any]:
        """
        获取配置
        
        Args:
            config_name: 配置文件名（不含扩展名）
        
        Returns:
            Dict[str, Any]: 配置数据
        """
        # 检查缓存
        if config_name in self._cache:
            return self._cache[config_name]
        
        # 尝试不同的文件扩展名
        for ext in ['.yaml', '.yml', '.json']:
            config_file = self.config_dir / f"{config_name}{ext}"
            if config_file.exists():
                config_data = self._load_file(config_file)
                self._cache[config_name] = config_data
                return config_data
        
        raise FileNotFoundError(f"配置文件不存在: {config_name}")
    
    def _load_file(self, file_path: Path) -> Dict[str, Any]:
        """加载配置文件"""
        suffix = file_path.suffix.lower()
        
        if suffix in ['.yaml', '.yml']:
            try:
                import yaml
                with open(file_path, 'r', encoding='utf-8') as f:
                    return yaml.safe_load(f) or {}
            except ImportError:
                raise RuntimeError("需要安装 PyYAML: pip install pyyaml")
        
        elif suffix == '.json':
            import json
            with open(file_path, 'r', encoding='utf-8') as f:
                return json.load(f)
        
        else:
            raise ValueError(f"不支持的配置文件格式: {suffix}")
    
    def get_env_var(self, key: str, default: Any = None) -> Any:
        """
        获取环境变量
        
        Args:
            key: 环境变量名
            default: 默认值
        
        Returns:
            环境变量值或默认值
        """
        return os.getenv(key, default)
    
    def get_all_env_vars(self, prefix: str = None) -> Dict[str, str]:
        """
        获取所有环境变量（可选的过滤前缀）
        
        Args:
            prefix: 过滤前缀（只返回以该前缀开头的环境变量）
        
        Returns:
            环境变量字典
        """
        if prefix:
            return {
                k: v for k, v in os.environ.items()
                if k.startswith(prefix)
            }
        return dict(os.environ)


# ============================================================================
# 示例：使用配置的服务
# ============================================================================

@component(name="app_config_service")
class AppConfigService:
    """应用配置服务：使用配置提供者"""
    
    def __init__(self, config_provider: ConfigProvider):
        """
        依赖注入配置提供者
        
        Args:
            config_provider: 配置提供者，由容器自动注入
        """
        self.config_provider = config_provider
        self._load_configs()
    
    def _load_configs(self):
        """加载配置"""
        # 尝试加载配置（如果配置文件存在）
        try:
            # 这里只是示例，实际使用时确保配置文件存在
            # self.app_config = self.config_provider.get_config("app")
            pass
        except FileNotFoundError:
            pass
        
        # 从环境变量获取配置
        self.db_host = self.config_provider.get_env_var("DB_HOST", "localhost")
        self.db_port = self.config_provider.get_env_var("DB_PORT", "5432")
        self.debug = self.config_provider.get_env_var("DEBUG", "False").lower() == "true"
    
    def get_database_url(self) -> str:
        """获取数据库连接URL"""
        return f"postgresql://{self.db_host}:{self.db_port}/mydb"
    
    def is_debug_mode(self) -> bool:
        """检查是否为调试模式"""
        return self.debug


# ============================================================================
# 配置管理机制演示
# ============================================================================

def demonstrate_configuration():
    """演示配置管理机制"""
    
    print("=" * 80)
    print("配置管理机制演示")
    print("=" * 80)
    
    # 1. 获取配置提供者
    print("\n【步骤1】获取配置提供者")
    print("-" * 80)
    config_provider = get_bean_by_type(ConfigProvider)
    
    # 2. 环境变量管理
    print("\n【步骤2】环境变量管理")
    print("-" * 80)
    
    # 设置一些示例环境变量
    os.environ["DB_HOST"] = "localhost"
    os.environ["DB_PORT"] = "5432"
    os.environ["DEBUG"] = "True"
    os.environ["APP_NAME"] = "MyApp"
    
    db_host = config_provider.get_env_var("DB_HOST")
    db_port = config_provider.get_env_var("DB_PORT")
    debug = config_provider.get_env_var("DEBUG")
    
    print(f"  数据库主机: {db_host}")
    print(f"  数据库端口: {db_port}")
    print(f"  调试模式: {debug}")
    
    # 3. 获取所有以特定前缀开头的环境变量
    print("\n【步骤3】获取特定前缀的环境变量")
    print("-" * 80)
    db_env_vars = config_provider.get_all_env_vars("DB_")
    print(f"  以 'DB_' 开头的环境变量:")
    for key, value in db_env_vars.items():
        print(f"    {key} = {value}")
    
    # 4. 使用配置的服务
    print("\n【步骤4】使用配置的服务")
    print("-" * 80)
    app_config_service = get_bean_by_type(AppConfigService)
    print(f"  数据库URL: {app_config_service.get_database_url()}")
    print(f"  调试模式: {app_config_service.is_debug_mode()}")
    
    print("\n" + "=" * 80)
    print("配置管理最佳实践")
    print("=" * 80)
    print("""
    1. 配置文件组织
       - 将配置文件放在 config/ 目录下
       - 支持 YAML 和 JSON 格式
       - 使用有意义的文件名
    
    2. 环境变量管理
       - 敏感信息（密码、密钥）使用环境变量
       - 使用 .env 文件管理环境变量
       - 在项目根目录提供 .env.example 作为模板
    
    3. 配置加载策略
       - 启动时加载配置并缓存
       - 支持配置热重载（可选）
       - 提供默认值和配置验证
    
    4. 配置提供者
       - 统一通过 ConfigProvider 获取配置
       - 支持依赖注入，便于测试
       - 提供类型安全的配置访问
    
    5. 多环境支持
       - 开发环境：dev.yaml
       - 测试环境：test.yaml
       - 生产环境：prod.yaml
       - 通过环境变量 ENV 切换环境
    """)


def main():
    """主函数"""
    demonstrate_configuration()


if __name__ == "__main__":
    main()

