"""Base Scanner class and issue data structure"""

from typing import List, Dict, Any, Optional
from dataclasses import dataclass
from abc import ABC, abstractmethod


@dataclass
class ScannerIssue:
    """
    Scanner 发现的问题

    格式与 LLM 返回的 issue 完全一致,便于合并
    """
    rule_id: str
    rule_name: str
    page: int
    line: int
    object_content: str
    issue_description: str
    suggested_modification: str
    score: int
    bbox: Optional[List[float]] = None  # 矩形坐标 [x0, y0, x1, y1]
    text_snippet: Optional[str] = None  # 备用文本片段

    def to_dict(self) -> Dict[str, Any]:
        """转换为字典格式,与 LLM 返回格式一致"""
        result = {
            'rule_id': self.rule_id,
            'rule_name': self.rule_name,
            'page': self.page,
            'line': self.line,
            'object_content': self.object_content,
            'issue_description': self.issue_description,
            'suggested_modification': self.suggested_modification,
            'score': self.score
        }

        # 添加 bbox 和 text_snippet (如果存在)
        if self.bbox is not None:
            result['bbox'] = self.bbox
        if self.text_snippet is not None:
            result['text_snippet'] = self.text_snippet

        return result


class BaseScanner(ABC):
    """
    Scanner 基类

    所有 Pure Scanner 都应该继承这个类并实现 scan() 方法
    """

    def __init__(self, rule: Dict[str, Any]):
        """
        初始化 Scanner

        Args:
            rule: 规则字典,包含 id, name, description 等信息
        """
        self.rule = rule
        self.rule_id = rule['id']
        self.rule_name = rule['name']

        # 从规则中获取 scanner 元数据
        scanner_meta = rule.get('scanner', {})
        self.pattern = scanner_meta.get('pattern')
        self.confidence = scanner_meta.get('confidence', 1.0)
        self.scanner_description = scanner_meta.get('description', '')

    @abstractmethod
    def scan(self, parsed_pdf: Dict[str, Any]) -> List[ScannerIssue]:
        """
        扫描 PDF,返回发现的问题列表

        Args:
            parsed_pdf: 解析后的 PDF 数据,格式为:
                {
                    'total_pages': int,
                    'pages': [
                        {
                            'page_num': int,
                            'text_blocks': [
                                {
                                    'line_num': int,
                                    'text': str,
                                    'bbox': [x0, y0, x1, y1]
                                }
                            ]
                        }
                    ]
                }

        Returns:
            发现的问题列表
        """
        pass

    def create_issue(
        self,
        page: int,
        line: int,
        object_content: str,
        issue_description: str,
        suggested_modification: str,
        score: int,
        bbox: Optional[List[float]] = None,
        text_snippet: Optional[str] = None
    ) -> ScannerIssue:
        """
        创建一个问题实例

        便捷方法,自动填充 rule_id 和 rule_name

        Args:
            page: 页码
            line: 行号
            object_content: 问题文本片段
            issue_description: 问题描述
            suggested_modification: 建议修改
            score: 紧急程度评分
            bbox: 可选,矩形坐标 [x0, y0, x1, y1]
            text_snippet: 可选,备用文本片段(默认使用object_content)
        """
        return ScannerIssue(
            rule_id=self.rule_id,
            rule_name=self.rule_name,
            page=page,
            line=line,
            object_content=object_content,
            issue_description=issue_description,
            suggested_modification=suggested_modification,
            score=score,
            bbox=bbox,
            text_snippet=text_snippet or object_content
        )
