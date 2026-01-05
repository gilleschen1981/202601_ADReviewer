"""规则相关的数据模型"""
from datetime import datetime
from typing import List, Dict, Any, Optional, Literal
from pydantic import BaseModel, Field


class RuleSource(BaseModel):
    """规则来源"""
    page_id: str = Field(..., description="页面ID")
    comment_content: str = Field(..., description="评论内容")


class RuleExample(BaseModel):
    """规则示例"""
    violation: str = Field(..., description="错误示例")
    fix: str = Field(..., description="正确示例")


class ScannerMetadata(BaseModel):
    """Scanner 元数据"""
    type: Literal["pure", "hybrid", "llm"] = Field(..., description="Scanner 类型")
    confidence: float = Field(..., ge=0.0, le=1.0, description="Scanner 置信度 (0.0-1.0)")
    pattern: Optional[str] = Field(None, description="正则表达式模式 (如果适用)")
    description: str = Field(..., description="Scanner 功能描述")


class Rule(BaseModel):
    """单个审核规则"""
    id: str = Field(..., description="规则唯一标识 (kebab-case)")
    name: str = Field(..., description="规则名称")
    description: str = Field(..., description="详细描述")
    category: Literal[
        "grammar_spelling",
        "consistency",
        "structure",
        "clarity",
        "formatting",
        "api_design",
        "architecture",
        "security",
        "engineering",
        "business",
        "process",
        "testing",
        "documentation"
    ] = Field(..., description="规则类别")
    severity: Literal["error", "warning", "info"] = Field(
        ..., description="严重程度"
    )
    rationale: Optional[str] = Field(
        None, description="规则来源/原因（基于评论分析）"
    )
    examples: List[RuleExample] = Field(
        default_factory=list, description="示例列表"
    )
    sources: List[RuleSource] = Field(
        default_factory=list, description="规则来源评论列表"
    )
    confidence: Optional[float] = Field(
        default=None,
        ge=0.0,
        le=1.0,
        description="规则置信度 (0.0-1.0)，基于来源数量和模式强度"
    )
    metadata: Optional[Dict[str, Any]] = Field(
        default=None,
        description="额外元数据，如合并信息、来源统计等"
    )
    scanner: Optional[ScannerMetadata] = Field(
        default=None,
        description="Scanner 元数据 (用于 Pure Scanner 和 Hybrid 规则)"
    )
    tier: Optional[str] = Field(
        default=None,
        description="规则层级 (foundation/content/technical/domain)"
    )
    enabled: bool = Field(default=True, description="是否启用")
    created_at: datetime = Field(
        default_factory=datetime.now, description="创建时间"
    )
    updated_at: datetime = Field(
        default_factory=datetime.now, description="更新时间"
    )

    class Config:
        json_schema_extra = {
            "example": {
                "id": "consistent-terminology",
                "name": "术语一致性",
                "description": "文档中相同概念应使用一致的术语",
                "category": "terminology",
                "severity": "warning",
                "rationale": "基于多条评论发现术语使用不一致的问题",
                "examples": [
                    {
                        "violation": "前面用'用户认证'，后面用'登录验证'",
                        "fix": "统一使用'用户认证'"
                    }
                ],
                "enabled": True
            }
        }

    def to_dict(self) -> Dict[str, Any]:
        """转换为字典格式"""
        return self.model_dump(mode="json")

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "Rule":
        """从字典创建规则"""
        return cls.model_validate(data)


class RuleSet(BaseModel):
    """规则集合"""
    name: str = Field(..., description="规则集名称")
    description: Optional[str] = Field(None, description="规则集描述")
    rules: List[Rule] = Field(default_factory=list, description="规则列表")
    created_at: datetime = Field(
        default_factory=datetime.now, description="创建时间"
    )
    updated_at: datetime = Field(
        default_factory=datetime.now, description="更新时间"
    )

    def add_rule(self, rule: Rule) -> None:
        """添加规则"""
        self.rules.append(rule)
        self.updated_at = datetime.now()

    def remove_rule(self, rule_id: str) -> bool:
        """删除规则"""
        original_count = len(self.rules)
        self.rules = [r for r in self.rules if r.id != rule_id]
        if len(self.rules) < original_count:
            self.updated_at = datetime.now()
            return True
        return False

    def get_rule(self, rule_id: str) -> Optional[Rule]:
        """获取指定规则"""
        for rule in self.rules:
            if rule.id == rule_id:
                return rule
        return None

    def get_rules_by_category(
        self, category: str
    ) -> List[Rule]:
        """按类别获取规则"""
        return [r for r in self.rules if r.category == category]

    def get_enabled_rules(self) -> List[Rule]:
        """获取所有启用的规则"""
        return [r for r in self.rules if r.enabled]

    def to_dict(self) -> Dict[str, Any]:
        """转换为字典格式"""
        return self.model_dump(mode="json")

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "RuleSet":
        """从字典创建规则集"""
        return cls.model_validate(data)


class RuleGenerationResult(BaseModel):
    """规则生成结果"""
    rules: List[Rule] = Field(
        default_factory=list, description="生成的规则列表"
    )
    summary: Optional[str] = Field(None, description="生成总结")
    source_comments_count: int = Field(
        0, description="源评论数量"
    )
    generated_at: datetime = Field(
        default_factory=datetime.now, description="生成时间"
    )

    @property
    def total_rules(self) -> int:
        """总规则数"""
        return len(self.rules)

    def get_all_rules(self) -> List[Rule]:
        """获取所有规则"""
        return self.rules

    def to_dict(self) -> Dict[str, Any]:
        """转换为字典格式"""
        return self.model_dump(mode="json")
