"""规则整合相关的 Prompt 模板"""
import json
from typing import List

from ..models.rules import Rule


RULE_MERGE_PROMPT_TEMPLATE = """你是一个规则抽象和整合专家。以下是一组相似的文档审核规则,
它们针对的是同一类问题,但表述具体程度不同。

请将这些规则合并为一条更抽象、更通用的规则,要求:
1. 提取共同的核心原则,而非具体技术细节
2. 规则应该适用于多种场景,不限于特定技术栈
3. 保留所有原始规则的示例(合并到 examples 数组,去重)
4. 置信度设为 0.9(因为基于多条规则的共性)
5. 严重程度取最高级别(error > warning > info)

原始规则:
{rules_json}

输出一条合并后的规则,JSON 格式:
{{
  "id": "merged-rule-id (使用 kebab-case)",
  "name": "抽象规则名称(通用,不涉及具体技术)",
  "description": "通用描述,说明核心原则",
  "category": "{category}",
  "severity": "{max_severity}",
  "confidence": 0.9,
  "rationale": "说明这条规则覆盖了哪些具体场景,以及为什么这些场景体现同一原则",
  "examples": [
    {{
      "violation": "错误示例(从原规则中提取或重新表述)",
      "fix": "正确示例"
    }}
  ]
}}

注意:
- 规则名称和描述应该是抽象的、原则性的
- 避免使用具体的技术栈名称(如 GIN, Spring, React)
- 使用通用概念(如 "框架", "库", "API", "数据库")
- examples 应该覆盖原规则的各种具体情况
"""


def build_merge_prompt(rule_group: List[Rule]) -> str:
    """
    构建规则合并的 prompt

    Args:
        rule_group: 需要合并的规则列表

    Returns:
        完整的 prompt 字符串
    """
    if not rule_group:
        raise ValueError("Rule group is empty")

    # 提取类别和最高严重程度
    category = rule_group[0].category
    severities = ['info', 'warning', 'error']
    max_severity = max(
        (r.severity for r in rule_group),
        key=lambda s: severities.index(s) if s in severities else -1
    )

    # 格式化规则为JSON
    rules_data = []
    for i, rule in enumerate(rule_group, 1):
        rules_data.append({
            'index': i,
            'id': rule.id,
            'name': rule.name,
            'description': rule.description,
            'severity': rule.severity,
            'examples': [
                {
                    'violation': ex.violation,
                    'fix': ex.fix
                }
                for ex in rule.examples
            ],
            'source_count': len(rule.sources)
        })

    rules_json = json.dumps(rules_data, ensure_ascii=False, indent=2)

    return RULE_MERGE_PROMPT_TEMPLATE.format(
        rules_json=rules_json,
        category=category,
        max_severity=max_severity
    )
