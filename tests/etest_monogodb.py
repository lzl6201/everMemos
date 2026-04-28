from typing import Optional, List, Dict, Any
from core.oxm.mongo.document_base import DocumentBase
from core.oxm.mongo.audit_base import AuditBase
from pydantic import Field, ConfigDict
from pymongo import IndexModel, ASCENDING, DESCENDING


class MyDocument(DocumentBase,AuditBase):
    """
        我的文档模型

        继承 DocumentBase 获得基础功能
        继承 AuditBase 获得 created_at 和 updated_at 字段
        """

    # 必需字段
    name: str = Field(..., description="名称")
    # 可选字段
    description: Optional[str] = Field(default=None, description="描述")
    tags: Optional[List[str]] = Field(default=None, description="标签列表")
    metadata: Optional[Dict[str, Any]] = Field(default=None, description="元数据")
    model_config = ConfigDict(
        collection="lzl_documents",  # MongoDB 集合名称
        validate_assignment=True,  # 赋值时验证
    )

    class Settings:
        """Beanie 设置"""
        name = "lzl_documents"
        indexes = [
            IndexModel([("name", ASCENDING)], name="idx_name"),
            IndexModel([("created_at", DESCENDING)], name="idx_created_at"),
        ]
        validate_on_save = True
        use_state_management = True


