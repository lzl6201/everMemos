#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
模块1：FastAPI路由注册机制

展示如何使用 BaseController 和装饰器自动注册路由到 FastAPI 应用

核心概念：
1. BaseController：控制器基类，支持装饰器自动注册路由
2. 路由装饰器：@get, @post, @put, @delete 等
3. 自动路由收集：控制器初始化时自动收集所有被装饰的路由方法
4. 注册到应用：通过 register_to_app() 将路由注册到 FastAPI 应用
"""

from fastapi import FastAPI, HTTPException
from typing import Dict, List, Any
from core.interface.controller.base_controller import BaseController, get, post, put, delete
from core.di.decorators import controller
from core.di.utils import get_beans_by_type


# ============================================================================
# 示例1：基本的控制器定义
# ============================================================================

@controller(name="user_controller")
class UserController(BaseController):
    """用户控制器示例"""
    
    def __init__(self):
        # 调用父类初始化，设置路由前缀和标签
        super().__init__(
            prefix="/api/users",      # 所有路由的前缀
            tags=["Users"],           # OpenAPI文档中的标签
            default_auth="none"       # 默认授权策略（这里不需要认证）
        )
    
    @get("/", summary="获取用户列表", description="返回所有用户的列表")
    def list_users(self) -> List[Dict[str, Any]]:
        """
        GET /api/users/
        
        路由装饰器会自动将这个方法注册为 GET 路由
        """
        return [
            {"id": 1, "name": "Alice", "email": "alice@example.com"},
            {"id": 2, "name": "Bob", "email": "bob@example.com"},
        ]
    
    @get("/{user_id}", summary="获取单个用户", description="根据ID获取用户信息")
    def get_user(self, user_id: int) -> Dict[str, Any]:
        """
        GET /api/users/{user_id}
        
        路径参数会自动解析为函数参数
        """
        if user_id == 1:
            return {"id": 1, "name": "Alice", "email": "alice@example.com"}
        elif user_id == 2:
            return {"id": 2, "name": "Bob", "email": "bob@example.com"}
        else:
            raise HTTPException(status_code=404, detail="用户不存在")
    
    @post("/", summary="创建用户", description="创建新用户")
    def create_user(self, name: str, email: str) -> Dict[str, Any]:
        """
        POST /api/users/
        
        请求体参数会自动解析为函数参数（FastAPI的自动参数解析）
        """
        return {
            "id": 3,
            "name": name,
            "email": email,
            "message": "用户创建成功"
        }
    
    @put("/{user_id}", summary="更新用户", description="更新用户信息")
    def update_user(self, user_id: int, name: str = None, email: str = None) -> Dict[str, Any]:
        """
        PUT /api/users/{user_id}
        
        可以混合使用路径参数和请求体参数
        """
        return {
            "id": user_id,
            "name": name or "Updated Name",
            "email": email or "updated@example.com",
            "message": "用户更新成功"
        }
    
    @delete("/{user_id}", summary="删除用户", description="删除指定用户")
    def delete_user(self, user_id: int) -> Dict[str, str]:
        """
        DELETE /api/users/{user_id}
        """
        return {"message": f"用户 {user_id} 已删除"}


# ============================================================================
# 示例2：多个控制器
# ============================================================================

@controller(name="product_controller")
class ProductController(BaseController):
    """商品控制器示例"""
    
    def __init__(self):
        super().__init__(
            prefix="/api/products",
            tags=["Products"],
            default_auth="none"
        )
    
    @get("/", summary="获取商品列表")
    def list_products(self) -> List[Dict[str, Any]]:
        return [
            {"id": 1, "name": "商品A", "price": 99.99},
            {"id": 2, "name": "商品B", "price": 199.99},
        ]
    
    @get("/{product_id}", summary="获取单个商品")
    def get_product(self, product_id: int) -> Dict[str, Any]:
        if product_id == 1:
            return {"id": 1, "name": "商品A", "price": 99.99}
        else:
            raise HTTPException(status_code=404, detail="商品不存在")


# ============================================================================
# 路由注册机制演示
# ============================================================================

def demonstrate_routing():
    """演示路由注册机制"""
    
    print("=" * 80)
    print("FastAPI 路由注册机制演示")
    print("=" * 80)
    
    # 1. 创建 FastAPI 应用
    print("\n【步骤1】创建 FastAPI 应用")
    app = FastAPI(title="路由注册示例", version="1.0.0")
    
    # 2. 通过依赖注入获取所有控制器
    print("\n【步骤2】通过依赖注入获取所有控制器")
    print("  使用 get_beans_by_type(BaseController) 获取所有已注册的控制器")
    all_controllers = get_beans_by_type(BaseController)
    print(f"  找到 {len(all_controllers)} 个控制器:")
    for controller in all_controllers:
        print(f"    - {controller.__class__.__name__}: {controller.router.prefix}")
    
    # 3. 注册所有控制器到应用
    print("\n【步骤3】注册所有控制器到 FastAPI 应用")
    print("  调用 controller.register_to_app(app) 注册路由")
    for controller in all_controllers:
        controller.register_to_app(app)
        print(f"  ✓ {controller.__class__.__name__} 已注册")
    
    # 4. 显示已注册的路由
    print("\n【步骤4】显示已注册的路由")
    routes = []
    for route in app.routes:
        if hasattr(route, 'path') and hasattr(route, 'methods'):
            methods = list(route.methods)
            routes.append((methods, route.path))
    
    print(f"  共注册 {len(routes)} 个路由:")
    for methods, path in sorted(routes):
        method_str = ', '.join(sorted([m for m in methods if m != 'HEAD']))
        print(f"    {method_str:15} {path}")
    
    print("\n" + "=" * 80)
    print("路由注册机制说明")
    print("=" * 80)
    print("""
    核心机制：
    
    1. BaseController 基类
       - 继承 BaseController 并实现 __init__ 方法
       - 设置路由前缀（prefix）和标签（tags）
    
    2. 路由装饰器
       - @get(path): 注册 GET 路由
       - @post(path): 注册 POST 路由
       - @put(path): 注册 PUT 路由
       - @delete(path): 注册 DELETE 路由
       - 装饰器会将路由信息存储在方法的 __route_info__ 属性中
    
    3. 自动路由收集
       - BaseController.__init__ 中调用 _collect_routes()
       - 扫描类的所有方法，查找带有 __route_info__ 属性的方法
       - 自动将这些方法注册到内部的 APIRouter
    
    4. 注册到应用
       - 使用 @controller 装饰器将控制器注册到依赖注入容器
       - 通过 get_beans_by_type(BaseController) 获取所有控制器
       - 调用 controller.register_to_app(app) 将路由添加到 FastAPI 应用
    
    优势：
    ✅ 自动路由注册：无需手动调用 app.include_router()
    ✅ 代码组织清晰：每个控制器是一个独立的类
    ✅ 类型安全：利用 FastAPI 的自动参数解析
    ✅ OpenAPI 文档：自动生成 API 文档
    """)
    
    return app


def main():
    """主函数"""
    app = demonstrate_routing()
    
    print("\n" + "=" * 80)
    print("可以使用以下命令启动服务器查看效果：")
    print("=" * 80)
    print("""
    from examples.modules.module_01_fastapi_routing import demonstrate_routing
    import uvicorn
    
    app = demonstrate_routing()
    uvicorn.run(app, host="127.0.0.1", port=8000)
    
    然后访问：
    - http://127.0.0.1:8000/docs (Swagger UI)
    - http://127.0.0.1:8000/api/users/
    - http://127.0.0.1:8000/api/products/
    """)


if __name__ == "__main__":
    main()

