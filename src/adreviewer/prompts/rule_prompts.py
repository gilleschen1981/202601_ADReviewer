"""规则生成相关的 Prompt 模板"""
import json
from typing import List, Dict, Any


RULE_GENERATION_PROMPT_TEMPLATE = """你是一个技术文档和软件设计规则分析专家。分析以下来自 Confluence 的评论数据,提炼出全面的文档审核规则。

这些评论来自软件开发团队的技术讨论,包含对 API 设计、系统架构、代码质量、业务逻辑等方面的审查意见。

评论数据结构:
- 评论索引: 用于引用评论的唯一标识（comment_index）
- 页面ID: 评论所属页面的ID（page_id）
- 评论内容: 对文档的质疑、建议或技术问题
- 上下文: 评论相关的文档片段

任务:
1. 深度分析每条评论背后的技术原因和最佳实践
2. 识别有价值的审核标准,包括：
   - 技术设计规则 (API 设计、架构设计、接口设计)
   - 代码质量规则 (可维护性、可扩展性、性能)
   - 业务逻辑规则 (合规性、安全性、业务流程)
   - 文档规范规则 (格式、术语、完整性)
3. 跨评论模式识别 (识别多条评论中的相似模式和共同主题)
4. 对于每个识别出的模式:
   - 如果多条评论体现相同问题,提炼为一条抽象规则
   - 评估规则的抽象层次,避免技术栈特定的表述
   - 分配置信度分数,反映规则基于的证据强度

**重要**: 优先识别多条评论中体现的共性问题。相同或相似的技术问题如果在多个评论中出现,
说明这是一个系统性问题,应该提炼为更抽象、更通用的规则。对于仅出现一次的特定技术点,
只有在其代表了关键的架构原则或安全风险时才提取为规则。

关键原则:
- **抽象层次**: 规则应该是原则性的,而非针对特定技术栈
  * 好: "使用第三方框架前需要验证其是否满足业务需求"
  * 差: "验证 GIN 框架是否满足需求"
- **普适性**: 规则应该适用于多个场景,而非单一评论的具体情况
  * 好: "API 响应格式应包含完整的字段说明和示例"
  * 差: "GET /api/users 接口应该返回用户列表的 JSON 格式"
- **可重复性**: 如果一个模式在多条评论中出现,合并为一条高层规则
  * 示例: 3条关于命名不一致的评论 → 1条"保持命名规范一致性"规则

评论数据:
{comments_data}

输出要求:
返回 JSON 格式的规则列表,每条规则包含:
{{
  "rules": [
    {{
      "id": "kebab-case-id",
      "name": "规则名称",
      "description": "详细描述,说明为什么这是重要的",
      "category": "选择最合适的类别",
      "severity": "error|warning|info",
      "confidence": 规则置信度分数（0.0-1.0）,表示规则的可靠性:
        - 0.8-1.0: 基于多条评论(3+)的共性模式,高度确信
        - 0.5-0.7: 基于少数评论(1-2)但代表重要原则
        - 0.0-0.4: 不确定或可能过于具体,建议人工审核,
      "rationale": "基于评论分析,说明这条规则的技术原因和影响",
      "examples": [
        {{
          "violation": "错误示例或不推荐的做法",
          "fix": "正确示例或推荐的做法"
        }}
      ],
      "sources": [
        {{
          "comment_index": 评论索引号（整数）,
          "relevance": "该评论与规则的相关性说明（简短）"
        }}
      ]
    }}
  ],
  "summary": "规则生成总结,包括规则数量和主要覆盖领域"
}}

规则类别说明:
- **grammar**: 语法错误、拼写错误
- **syntax**: 标记语言语法(Markdown, HTML等)
- **formatting**: 格式规范、排版一致性
- **api_design**: API 设计原则、接口设计、版本管理
- **architecture**: 系统架构、组件设计、模块化
- **code_quality**: 代码质量、可维护性、可扩展性、性能
- **security**: 安全性、权限控制、数据保护
- **business_logic**: 业务逻辑、流程规范、合规性
- **terminology**: 术语一致性、命名规范
- **process**: 流程规范、文档完整性、评审要求
- **testing**: 测试要求、验证标准
- **documentation**: 文档内容、参考链接、说明完整性

注意事项:
- **跨评论分析**: 积极寻找多条评论中的共同模式,将其提炼为抽象规则
- **技术抽象**: 避免在规则中使用具体的技术栈名称,使用通用概念
- **具体可执行**: 每条规则必须有明确的检查标准,能够在文档审核时实际应用
- **实例清晰**: 提供具体的错误示例和修正示例,最好直接引用评论中的内容
- **来源追溯**: 每条规则必须包含 sources 数组,列出所有相关评论的 comment_index。这对规则的可追溯性和后续审核至关重要
- **置信度评估**: 根据规则基于的评论数量和模式强度,为每条规则分配合理的置信度分数
- **严重程度**:
  * error - 违反会导致严重问题(安全、合规、功能性错误)
  * warning - 违反会影响质量或可维护性
  * info - 建议性的最佳实践

**目标**: 质量优先于数量。提取真正有价值、可重复应用的规则。宁可生成 5 条高质量的
抽象规则,也不要生成 30 条针对特定场景的低价值规则。每条规则都应该能够在未来的
文档审核中被多次应用。规则数量取决于评论中发现的真实模式数量,没有最低或最高限制。
"""


def build_rule_generation_prompt(comments_data: List[Dict[str, Any]]) -> str:
    """
    构建规则生成的 prompt

    Args:
        comments_data: 评论数据列表,每个元素包含:
            - page_title: 页面标题
            - page_id: 页面 ID
            - comment_content: 评论内容
            - comment_author: 评论作者
            - comment_created: 评论创建时间
            - context_snippet: 上下文片段(可选)

    Returns:
        完整的 prompt 字符串
    """
    # 格式化评论数据为易读的文本
    formatted_comments = []
    for i, comment in enumerate(comments_data, 1):
        formatted_comment = f"""
评论索引: {i}
- 页面ID: {comment.get('page_id', 'Unknown')}
- 页面标题: {comment.get('page_title', 'Unknown')}
- 作者: {comment.get('comment_author', 'Unknown')}
- 时间: {comment.get('comment_created', 'Unknown')}
- 内容: {comment.get('comment_content', '')}
"""
        if comment.get('context_snippet'):
            formatted_comment += f"- 上下文: {comment['context_snippet']}\n"

        formatted_comments.append(formatted_comment)

    comments_text = "\n".join(formatted_comments)

    return RULE_GENERATION_PROMPT_TEMPLATE.format(comments_data=comments_text)
