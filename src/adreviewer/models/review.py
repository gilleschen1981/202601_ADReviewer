"""审核结果相关的数据模型"""
from datetime import datetime
from typing import List, Dict, Any, Optional
from pydantic import BaseModel, Field


class Issue(BaseModel):
    """单个审核问题"""
    rule_id: str = Field(..., description="规则ID")
    rule_name: str = Field(..., description="规则名称")
    page: int = Field(..., description="PDF页码（从1开始）", ge=1)
    line: int = Field(..., description="行号（从1开始）", ge=1)
    object_content: str = Field(..., description="问题文本片段")
    issue_description: str = Field(..., description="问题描述")
    suggested_modification: str = Field(..., description="建议修改")
    score: int = Field(..., description="紧急程度 0-10，数值越高越紧急", ge=0, le=10)

    # 审查来源标识
    review_source: str = Field(
        default="rule",
        description="审查来源：'rule'（基于规则）或 'technical'（技术架构审查）"
    )

    # 技术审查专用字段
    category: Optional[str] = Field(
        None,
        description="技术问题类别（仅technical来源）：architecture/技术选型/工程实践/安全/成本优化"
    )
    severity: Optional[str] = Field(
        None,
        description="严重程度（仅technical来源）：high/medium/low"
    )
    impact: Optional[str] = Field(
        None,
        description="问题的影响范围和风险（仅technical来源）"
    )

    # Web UI 支持字段
    bbox: Optional[List[float]] = Field(
        None,
        description="矩形坐标 [x0, y0, x1, y1]（用于精确高亮）",
        min_length=4,
        max_length=4
    )
    text_snippet: Optional[str] = Field(
        None,
        description="备用文本片段（坐标提取失败时用于搜索）"
    )

    class Config:
        json_schema_extra = {
            "example": {
                "rule_id": "inconsistent-terminology",
                "rule_name": "术语一致性检查",
                "page": 3,
                "line": 15,
                "object_content": "该产品支持多种部署方式",
                "issue_description": "使用了'部署方式'，但文档其他部分使用'部署模式'",
                "suggested_modification": "将'部署方式'改为'部署模式'以保持术语一致",
                "score": 6,
                "bbox": [100.5, 200.3, 350.2, 220.8],
                "text_snippet": "该产品支持多种部署方式"
            }
        }

    def to_dict(self) -> Dict[str, Any]:
        """转换为字典格式"""
        return self.model_dump(mode="json")

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "Issue":
        """从字典创建 Issue"""
        return cls.model_validate(data)


class ReviewResult(BaseModel):
    """审核结果"""
    pdf_filename: str = Field(..., description="PDF文件名")
    pdf_path: Optional[str] = Field(None, description="PDF文件路径")
    reviewed_at: datetime = Field(
        default_factory=datetime.now,
        description="审核时间"
    )
    rules_applied: List[str] = Field(
        default_factory=list,
        description="应用的规则ID列表"
    )
    total_issues: int = Field(default=0, description="问题总数", ge=0)
    total_pages: int = Field(..., description="PDF总页数", ge=1)
    issues_by_score: Dict[str, int] = Field(
        default_factory=dict,
        description="按score分组统计（如 'high': 5, 'medium': 3, 'low': 2）"
    )
    issues: List[Issue] = Field(default_factory=list, description="问题列表")
    summary: Optional[str] = Field(None, description="审核摘要")

    # 技术审查相关字段
    technical_review_enabled: bool = Field(
        default=False,
        description="是否启用了技术架构审查"
    )
    technical_summary: Optional[str] = Field(
        None,
        description="技术审查总结"
    )
    technical_strengths: List[str] = Field(
        default_factory=list,
        description="技术架构优点"
    )
    issues_by_source: Dict[str, int] = Field(
        default_factory=dict,
        description="按审查来源分组统计（如 'rule': 10, 'technical': 5）"
    )

    # Web UI 支持字段
    pdf_metadata: Optional[Dict[str, Any]] = Field(
        None,
        description="PDF元数据（页面尺寸等信息）"
    )

    class Config:
        json_schema_extra = {
            "example": {
                "pdf_filename": "document.pdf",
                "reviewed_at": "2025-12-30T10:30:00",
                "rules_applied": ["rule-1", "rule-2", "rule-3"],
                "total_issues": 15,
                "total_pages": 25,
                "issues_by_score": {
                    "high": 5,
                    "medium": 7,
                    "low": 3
                },
                "issues": [],
                "summary": "共发现15个问题，其中5个高优先级...",
                "pdf_metadata": {
                    "page_sizes": [[612.0, 792.0], [612.0, 792.0]]
                }
            }
        }

    def calculate_score_groups(self) -> None:
        """计算按 score 分组的统计"""
        high_count = sum(1 for issue in self.issues if issue.score >= 8)
        medium_count = sum(1 for issue in self.issues if 4 <= issue.score < 8)
        low_count = sum(1 for issue in self.issues if issue.score < 4)

        self.issues_by_score = {
            "high": high_count,
            "medium": medium_count,
            "low": low_count
        }

    def calculate_source_groups(self) -> None:
        """计算按审查来源分组的统计"""
        rule_count = sum(1 for issue in self.issues if issue.review_source == "rule")
        technical_count = sum(1 for issue in self.issues if issue.review_source == "technical")

        self.issues_by_source = {
            "rule": rule_count,
            "technical": technical_count
        }

    def to_dict(self) -> Dict[str, Any]:
        """转换为字典格式"""
        return self.model_dump(mode="json")

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "ReviewResult":
        """从字典创建 ReviewResult"""
        return cls.model_validate(data)
