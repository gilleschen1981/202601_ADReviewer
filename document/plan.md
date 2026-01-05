# ADReviewer 实现计划

## 项目概述

ADReviewer 是一个 Python 命令行工具，用于从 Confluence 抓取文档评论、分析评论生成审核规则，并使用 Gemini AI 对 PDF 文档进行自动化审核。

**核心工作流**：
1. 从 Confluence 收集页面评论（用于生成规则）
2. 使用 Gemini AI 分析评论，提炼出审核规则
3. 使用生成的规则对 PDF 文档进行审核，输出问题清单

## 核心功能

### 1. collect - 收集 Confluence 页面
- 指定根页面ID，递归爬取所有子页面
- 收集每个页面的完整内容（Markdown格式）和所有评论
- 保存为结构化JSON文件供后续分析

### 2. rule - 规则管理
- **generate**: 分析收集的comments，让LLM提炼出共性规则
- **list**: 查看所有规则
- **add**: 手动添加自定义规则
- 规则以JSON格式存储在本地（按tier分类：foundation/content/technical/domain）

### 3. check - PDF文档审核
- 加载规则（按tier分类加载）
- 解析PDF文件，提取文本内容（按页、按行）+ **文字坐标** ⭐
- 使用 Gemini 对PDF文档进行审核
- **分层审查机制** ⭐新增:
  - **Tier-based Review**: 为每个 tier (foundation/content/technical/domain) 单独调用 LLM,使用专门优化的 prompt 模板
  - **规则审查**: 基于预定义规则检查文档合规性
  - **技术审查**: 可选的架构师视角技术评估 (--tech-review)
- 输出结构化JSON，包含：
  - **页码** (page): 问题所在的页码
  - **行号** (line): 问题所在的行号
  - **坐标** (bbox): 文字矩形坐标 [x0, y0, x1, y1] ⭐
  - **问题内容** (object_content): 问题文本片段
  - **问题描述** (issue_description): 详细描述问题
  - **修改建议** (suggested_modification): 如何修改
  - **紧急程度** (score): 0-10分，数值越高越紧急
  - **审查来源** (review_source): 'rule' 或 'technical' ⭐新增
  - **技术问题特有字段**: category, severity, impact ⭐新增

### 4. serve - Web UI 可视化查看器 ⭐新增
- 独立的 Web 应用（前后端分离）
- 上传审核结果 JSON 和 PDF 文件
- 在浏览器中渲染 PDF（基于 PDF.js）
- 根据 bbox 坐标精确高亮问题位置
- 交互功能：
  - 页面导航、缩放控制
  - 侧边栏问题列表（按 score 分组）
  - 点击高亮显示问题详情
  - 按优先级颜色区分（红/橙/黄）

## 技术架构

### 核心依赖
- **CLI框架**: Typer - 现代化CLI，支持类型提示
- **LLM**: Google Cloud Gemini (通过 gcloud auth ADC)
- **Confluence**: Atlassian MCP (通过 npx 启动独立服务器进程) - 仅用于收集评论
- **PDF处理**: PyMuPDF (fitz) - 高性能PDF解析，支持按页提取文本和坐标
- **Web框架**: FastAPI + Uvicorn - 轻量级异步 Web 框架 ⭐
- **PDF渲染**: PDF.js (前端) - Mozilla官方PDF渲染库 ⭐
- **数据验证**: Pydantic
- **终端输出**: Rich

### 项目结构

```
ADReviewer/
├── src/adreviewer/
│   ├── cli.py                      # CLI入口
│   ├── commands/
│   │   ├── collect.py              # collect命令
│   │   ├── rule.py                 # rule命令（含generate子命令）
│   │   ├── check.py                # check命令
│   │   └── serve.py                # serve命令（Web UI） ⭐新增
│   ├── clients/
│   │   ├── mcp_client.py           # MCP客户端封装
│   │   └── gemini_client.py        # Gemini API封装
│   ├── core/
│   │   ├── collector.py            # 递归页面爬取逻辑
│   │   ├── rule_generator.py       # 从comments生成rules
│   │   ├── rule_engine.py          # 规则加载和管理
│   │   ├── pdf_parser.py           # PDF解析，提取文本+坐标 ⭐修改
│   │   └── reviewer.py             # PDF文档审核编排
│   ├── models/
│   │   ├── confluence.py           # Page, Comment数据模型
│   │   ├── rules.py                # Rule, RuleSet数据模型
│   │   └── review.py               # ReviewResult, Issue数据模型（含bbox） ⭐修改
│   ├── web/                        # Web UI 模块 ⭐新增
│   │   ├── __init__.py
│   │   ├── app.py                  # FastAPI 应用
│   │   ├── api/                    # API 路由
│   │   │   ├── reviews.py
│   │   │   └── files.py
│   │   ├── static/                 # 静态资源
│   │   │   ├── css/
│   │   │   │   └── styles.css
│   │   │   └── js/
│   │   │       ├── pdf-viewer.js   # PDF渲染和高亮
│   │   │       └── main.js         # 主应用逻辑
│   │   └── templates/              # HTML模板
│   │       └── index.html          # 主页面
│   ├── utils/
│   │   ├── config.py               # 配置管理
│   │   ├── logger.py               # 日志配置
│   │   └── storage.py              # JSON读写工具
│   └── prompts/
│       ├── review_prompts.py       # 文档审核prompt模板
│       └── rule_prompts.py         # 规则生成prompt模板
├── data/
│   ├── rules/
│   │   ├── foundation_rules.json   # 基础格式规则
│   │   ├── content_rules.json      # 内容质量规则
│   │   ├── technical_rules.json    # 技术审查规则
│   │   └── domain_rules.json       # 领域特定规则
│   ├── pages/                      # 收集的页面数据
│   ├── reviews/                    # 审核结果
│   └── uploads/                    # Web UI 上传的文件 ⭐新增
│       ├── pdfs/
│       └── reviews/
├── tests/
├── document/
│   ├── plan.md                     # 主设计文档
│   └── web-ui-design.md            # Web UI详细设计 ⭐新增
├── pyproject.toml
├── requirements.txt
└── README.md
```

## 关键实现细节

### MCP客户端集成 (clients/mcp_client.py)

```python
from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

class ConfluenceMCPClient:
    """使用stdio transport连接到npx启动的MCP server"""

    def __init__(self):
        self.server_params = StdioServerParameters(
            command="npx",
            args=["-y", "@modelcontextprotocol/server-atlassian"]
        )

    async def get_page(self, page_id: str) -> dict:
        """获取页面（转换为Markdown）"""
        return await self.session.call_tool(
            "mcp__atlassian__confluence_get_page",
            arguments={
                "page_id": page_id,
                "convert_to_markdown": True,
                "include_metadata": True
            }
        )

    async def get_page_children(self, parent_id: str) -> list:
        """获取子页面列表"""
        return await self.session.call_tool(
            "mcp__atlassian__confluence_get_page_children",
            arguments={"parent_id": parent_id, "include_content": True}
        )

    async def get_comments(self, page_id: str) -> list:
        """获取页面所有评论 ⭐核心功能"""
        return await self.session.call_tool(
            "mcp__atlassian__confluence_get_comments",
            arguments={"page_id": page_id}
        )
```

### Gemini客户端 (clients/gemini_client.py)

```python
import vertexai
from vertexai.generative_models import GenerativeModel

class GeminiClient:
    """使用gcloud ADC认证的Gemini客户端"""

    def __init__(self, project_id: str, location: str = "us-central1"):
        vertexai.init(project=project_id, location=location)
        self.model = GenerativeModel("gemini-1.5-pro")

    def generate_rules_from_comments(self, comments_data: list) -> str:
        """从comments生成规则（返回JSON）⭐核心功能"""
        prompt = build_rule_generation_prompt(comments_data)
        response = self.model.generate_content(
            prompt,
            generation_config={"temperature": 0.3}  # 中等创造性
        )
        return response.text

    def review_document(self, content: str, rules: list) -> str:
        """审核文档（返回JSON）"""
        prompt = build_review_prompt(content, rules)
        response = self.model.generate_content(
            prompt,
            generation_config={"temperature": 0.2}  # 低温度保证一致性
        )
        return response.text
```

### PDF解析器 ⭐新增核心组件 (core/pdf_parser.py)

```python
import fitz  # PyMuPDF
from typing import List, Dict
from pathlib import Path

class PDFParser:
    """PDF文档解析器，提取文本内容（按页、按行）"""

    def __init__(self, pdf_path: str):
        self.pdf_path = Path(pdf_path)
        self.doc = None
        self.total_pages = 0

    def parse(self) -> Dict[str, any]:
        """
        解析PDF，返回结构化数据

        返回格式：
        {
            "filename": "document.pdf",
            "total_pages": 10,
            "pages": [
                {
                    "page_num": 1,
                    "lines": [
                        {"line_num": 1, "text": "第一行文本"},
                        {"line_num": 2, "text": "第二行文本"},
                        ...
                    ]
                },
                ...
            ]
        }
        """
        self.doc = fitz.open(self.pdf_path)
        self.total_pages = len(self.doc)

        result = {
            "filename": self.pdf_path.name,
            "total_pages": self.total_pages,
            "pages": []
        }

        for page_num in range(self.total_pages):
            page = self.doc[page_num]
            text = page.get_text("text")  # 提取纯文本

            # 按行分割
            lines = text.split('\n')
            page_data = {
                "page_num": page_num + 1,  # 从1开始
                "lines": [
                    {"line_num": i + 1, "text": line}
                    for i, line in enumerate(lines)
                    if line.strip()  # 过滤空行
                ]
            }
            result["pages"].append(page_data)

        return result

    def get_context(self, page: int, line: int, context_lines: int = 2) -> str:
        """获取指定位置的上下文（用于问题定位）"""
        # 实现获取前后N行的逻辑
        pass

    def close(self):
        if self.doc:
            self.doc.close()
```

### 规则生成器 (core/rule_generator.py)

```python
from typing import List, Dict
from ..models.confluence import ConfluencePage
from ..models.rules import Rule
from ..clients.gemini_client import GeminiClient

class RuleGenerator:
    """从Confluence评论中提取并生成审核规则"""

    def __init__(self, gemini_client: GeminiClient):
        self.gemini_client = gemini_client

    def generate_from_pages(self, pages: List[ConfluencePage]) -> RuleGenerationResult:
        """
        分析所有页面的评论，生成规则

        返回: RuleGenerationResult对象，包含生成的规则列表
        """
        # 1. 提取所有评论及其上下文
        comments_with_context = self._extract_comments_context(pages)

        # 2. 调用Gemini分析评论，提炼规则
        rules_json = self.gemini_client.generate_rules_from_comments(
            comments_with_context
        )

        # 3. 解析规则
        result = self._parse_rules(rules_json)

        return result

    def _extract_comments_context(self, pages: List[ConfluencePage]) -> List[Dict]:
        """
        提取评论及其上下文信息：
        - 评论内容
        - 评论所在页面标题
        - 相关的文档内容片段
        - 评论是否已解决
        - 评论线程（原始评论+后续讨论）
        """
        comments_data = []
        for page in pages:
            for comment in page.comments:
                comments_data.append({
                    "page_title": page.title,
                    "page_id": page.id,
                    "comment_content": comment.content,
                    "comment_author": comment.author,
                    "comment_created": comment.created,
                    # 提取评论前后的文档内容作为上下文
                    "context_snippet": self._extract_context_snippet(
                        page.content, comment.content
                    )
                })
        return comments_data

    def _parse_rules(self, rules_json: str) -> RuleGenerationResult:
        """
        解析Gemini返回的JSON，创建规则生成结果

        返回的规则会根据tier字段进行分类
        """
        import json
        data = json.loads(rules_json)

        rules = []

        for rule_data in data.get("rules", []):
            rule = Rule(**rule_data)
            rules.append(rule)

        return RuleGenerationResult(
            rules=rules,
            summary=data.get("summary", ""),
            source_comments_count=len(comments_with_context),
        )
```

### Prompt模板 ⭐关键设计 (prompts/rule_prompts.py)

```python
RULE_GENERATION_PROMPT = """你是一个文档规则分析专家。分析以下来自Confluence的评论数据，提炼出文档审核规则。

评论数据结构：
- 评论内容：对文档的质疑、建议或问题
- 后续讨论：可能包含问题的解决方案
- 上下文：评论相关的文档片段

任务：
1. 分析每条评论背后的深层原因（为什么提出这个问题？）
2. 识别多个评论中的共性问题
3. 提炼出可复用的审核规则

评论数据：
{comments_data}

输出要求：
返回JSON格式的规则列表，每条规则包含：
{{
  "rules": [
    {{
      "id": "kebab-case-id",
      "name": "规则名称",
      "description": "详细描述，包含示例",
      "category": "grammar|syntax|formatting|business_logic|terminology|process",
      "severity": "error|warning|info",
      "rationale": "为什么需要这条规则（基于评论分析）",
      "examples": [
        {{
          "violation": "错误示例",
          "fix": "正确示例"
        }}
      ]
    }}
  ],
  "summary": "规则生成总结"
}}

注意事项：
- 只提炼真正有共性的规则，不要为单一个案创建规则
- grammar/syntax/formatting类别的规则应该是简单通用的
- business_logic/terminology/process类别的规则可以更复杂和具体
- 每条规则必须可执行（明确的检查标准）
- 提供具体的错误示例和修正示例
"""
```

### 数据模型 (models/)

```python
# models/confluence.py
from pydantic import BaseModel
from datetime import datetime

class ConfluenceComment(BaseModel):
    id: str
    author: str
    created: datetime
    content: str  # Markdown格式

class ConfluencePage(BaseModel):
    id: str
    title: str
    content: str  # Markdown格式
    space_key: str
    created: datetime
    updated: datetime
    version: int
    comments: List[ConfluenceComment] = []
    parent_id: Optional[str] = None
    children_ids: List[str] = []

# models/rules.py
class Rule(BaseModel):
    id: str
    name: str
    description: str
    category: Literal["grammar", "syntax", "formatting", "business_logic", "terminology", "process"]
    severity: Literal["error", "warning", "info"]
    rationale: Optional[str] = None  # 规则来源/原因
    examples: List[Dict[str, str]] = []  # [{"violation": "...", "fix": "..."}]
    enabled: bool = True
    created_at: datetime
    updated_at: datetime

# models/review.py
class Issue(BaseModel):
    rule_id: str
    rule_name: str
    page: int                        # PDF页码（从1开始）
    line: int                        # 行号（从1开始）
    object_content: str              # 问题文本片段
    issue_description: str           # 问题描述
    suggested_modification: str      # 建议修改
    score: int                       # 紧急程度 0-10，数值越高越紧急

    # Web UI 支持字段 ⭐新增
    bbox: Optional[List[float]] = None  # 矩形坐标 [x0, y0, x1, y1]（用于精确高亮）
    text_snippet: Optional[str] = None  # 备用文本片段（坐标提取失败时用于搜索）

class ReviewResult(BaseModel):
    pdf_filename: str                # PDF文件名
    reviewed_at: datetime
    rules_applied: List[str]         # 应用的规则ID列表
    total_issues: int
    total_pages: int                 # PDF总页数
    issues_by_score: Dict[str, int]  # 按score分组统计（如 "high": 5, "medium": 3, "low": 2）
    issues: List[Issue]
    summary: Optional[str] = None

    # Web UI 支持字段 ⭐新增
    pdf_metadata: Optional[Dict[str, Any]] = None  # PDF元数据（页面尺寸等）
```

## CLI命令设计

### 1. collect命令

```bash
# 收集指定页面及所有子页面
adreviewer collect pages <page_id> [--max-depth 10] [--output pages.json]

# 示例
adreviewer collect pages 123456789 --max-depth 5 --output my_docs.json
```

**执行流程**：
1. 连接MCP服务器（npx启动）
2. 获取根页面信息和评论
3. 递归获取所有子页面和评论
4. 保存为JSON文件到 data/pages/

### 2. rule命令

```bash
# 从收集的pages生成规则 ⭐核心功能
adreviewer rule generate <pages_file> [--tier foundation|content|technical|domain]

# 列出所有规则
adreviewer rule list [--category grammar] [--tier foundation]

# 手动添加规则
adreviewer rule add --id my-rule --name "My Rule" --description "..." --tier foundation

# 示例
adreviewer rule generate data/pages/my_docs.json --tier foundation
adreviewer rule list --tier technical
```

**generate执行流程**：
1. 加载pages JSON文件
2. 提取所有评论及上下文
3. 调用Gemini分析评论，生成规则
4. 保存到指定tier的规则文件（如 data/rules/foundation_rules.json）
5. 输出规则摘要供人工review

### 3. check命令

```bash
# 审核PDF文档（使用 tier-based review）
adreviewer check pdf <pdf_file> [--rules-dir data/rules] [--output result.json]

# 只审核特定 tier
adreviewer check pdf <pdf_file> --tier foundation  # 只检查基础格式
adreviewer check pdf <pdf_file> --tier technical  # 只检查技术规则

# 启用批处理模式（避免API配额限制）⭐
adreviewer check pdf <pdf_file> --batch-size 50  # 每个tier内部每批处理50条规则

# 启用技术架构审查 ⭐
adreviewer check pdf <pdf_file> --tech-review [--output result.json]

# 组合使用（推荐用于架构设计文档）
adreviewer check pdf architecture.pdf --tech-review --batch-size 50 --output full_review.json

# 示例
adreviewer check pdf document.pdf --output review_result.json
adreviewer check pdf report.pdf --rules-dir data/rules/
adreviewer check pdf arch-design.pdf --tech-review  # 技术架构审查
adreviewer check pdf large-doc.pdf --batch-size 30  # 使用批处理模式
```

**执行流程**：
1. 加载规则（从各tier规则文件：foundation_rules.json、content_rules.json、technical_rules.json、domain_rules.json）
2. 解析PDF文件一次，提取文本内容（按页、按行）
3. **按 tier 分组规则**: foundation / content / technical / domain
4. **为每个 tier 单独调用 Gemini**:
   - 使用该 tier 专门优化的 prompt 模板
   - **如果启用批处理（--batch-size）**: 每个tier内部将规则分批处理，分批调用LLM，然后合并结果
   - Foundation tier 使用三层架构：
     - Layer 1: Pure Scanner（确定性规则，0 LLM成本）
     - Layer 2+3: Hybrid + LLM（支持批处理）
   - 其他tier直接使用LLM审核（支持批处理）
5. **可选**: 如果启用 --tech-review，调用 Gemini 进行技术架构审查 ⭐
6. 合并所有 tier 的审查结果和技术审查结果
7. 生成综合摘要（包含各 tier 的摘要）
8. 保存JSON结果到指定路径（默认：data/reviews/review_<timestamp>.json）
9. 终端显示审核摘要表格（按 score 分组统计，按来源分类显示）

**输出JSON格式示例**（启用技术审查）：
```json
{
  "pdf_filename": "document.pdf",
  "reviewed_at": "2025-12-30T10:30:00",
  "rules_applied": ["rule-1", "rule-2", "rule-3"],
  "total_issues": 20,
  "total_pages": 25,
  "technical_review_enabled": true,
  "issues_by_score": {
    "high": 7,    // score 8-10
    "medium": 10,  // score 4-7
    "low": 3      // score 0-3
  },
  "issues_by_source": {
    "rule": 15,      // 规则审查发现的问题
    "technical": 5   // 技术审查发现的问题
  },
  "technical_strengths": [
    "微服务边界划分清晰，符合单一职责原则",
    "采用了合适的缓存策略提升性能"
  ],
  "technical_summary": "整体架构设计合理，主要关注点在于...",
  "issues": [
    {
      "rule_id": "inconsistent-terminology",
      "rule_name": "术语一致性检查",
      "page": 3,
      "line": 15,
      "object_content": "该产品支持多种部署方式",
      "issue_description": "使用了'部署方式'，但文档其他部分使用'部署模式'",
      "suggested_modification": "将'部署方式'改为'部署模式'以保持术语一致",
      "score": 6,
      "review_source": "rule"
    },
    {
      "rule_id": "tech-architecture",
      "rule_name": "技术审查 - architecture",
      "page": 5,
      "line": 20,
      "object_content": "采用同步调用方式处理订单",
      "issue_description": "缺少明确的服务降级策略，在高负载情况下可能导致级联故障",
      "suggested_modification": "建议实现熔断器模式，使用 Circuit Breaker 保护关键服务",
      "score": 8,
      "review_source": "technical",
      "category": "architecture",
      "severity": "high",
      "impact": "在高负载情况下可能导致级联故障，影响整个系统可用性"
    }
  ],
  "summary": "规则审查发现15个问题，主要涉及术语一致性和格式问题...",
  "technical_summary": "架构设计整体合理，建议重点关注服务降级和容错机制..."
}
```

## 实施步骤

### Phase 1: 基础设施 (优先级：高)
**关键文件**：
- `pyproject.toml` - 项目配置和依赖
- `src/adreviewer/utils/config.py` - 配置管理
- `src/adreviewer/utils/logger.py` - 日志系统
- `src/adreviewer/cli.py` - CLI框架骨架

**任务**：
1. 创建项目目录结构
2. 配置pyproject.toml（依赖：typer, pydantic, mcp, google-cloud-aiplatform, rich）
3. 实现配置管理（读取.env文件）
4. 设置日志系统

### Phase 2: MCP集成 (优先级：高)
**关键文件**：
- `src/adreviewer/clients/mcp_client.py`
- `src/adreviewer/core/collector.py`
- `src/adreviewer/models/confluence.py`

**任务**：
1. 实现MCP客户端封装（async/await模式）
2. 测试连接到Atlassian MCP server
3. 实现递归页面爬取逻辑
4. 实现评论收集逻辑 ⭐关键
5. 实现collect命令
6. 测试完整的数据收集流程

### Phase 3: Gemini集成 (优先级：高)
**关键文件**：
- `src/adreviewer/clients/gemini_client.py`
- `src/adreviewer/utils/config.py` (添加GCP配置)

**任务**：
1. 配置gcloud ADC认证
2. 实现Gemini客户端封装
3. 测试API调用和响应解析
4. 实现错误处理和重试逻辑

### Phase 4: 规则生成 ⭐核心功能 (优先级：高)
**关键文件**：
- `src/adreviewer/core/rule_generator.py`
- `src/adreviewer/prompts/rule_prompts.py`
- `src/adreviewer/models/rules.py`
- `src/adreviewer/commands/rule.py` (generate子命令)

**任务**：
1. 设计规则生成prompt模板
2. 实现评论上下文提取逻辑
3. 实现RuleGenerator类
4. 实现rule generate命令（支持tier分类）
5. 实现批处理规则生成（batch_size参数）
6. 测试规则生成质量

### Phase 5: 规则管理 (优先级：中)
**关键文件**：
- `src/adreviewer/core/rule_engine.py`
- `src/adreviewer/utils/storage.py`
- `src/adreviewer/commands/rule.py` (list, add子命令)

**任务**：
1. 实现规则加载逻辑（从JSON）
2. 实现规则保存逻辑
3. 实现rule list命令
4. 实现rule add命令
5. 添加规则验证逻辑

### Phase 6: PDF文档审核 ⭐核心功能 (优先级：高)
**关键文件**：
- `src/adreviewer/core/pdf_parser.py` - PDF解析器 ⭐新增
- `src/adreviewer/core/reviewer.py` - PDF审核编排
- `src/adreviewer/prompts/review_prompts.py` - 审核prompt模板
- `src/adreviewer/models/review.py` - 审核结果数据模型
- `src/adreviewer/commands/check.py` - check命令

**任务**：
1. 实现PDFParser类（提取文本，按页按行组织）+ **坐标提取** ⭐
2. 设计PDF审核prompt模板（输入：PDF文本+规则，输出：JSON问题清单）
3. 实现PDFReviewer类（编排审核流程，填充bbox字段）⭐
4. 更新Review数据模型（page, line, score, bbox字段）⭐
5. 实现check pdf命令
6. 添加进度显示（Rich progress bar）
7. 实现结果保存和展示（按score分组统计）
8. 测试完整审核流程

### Phase 7: Web UI 实现 ⭐新增核心功能 (优先级：高)
**关键文件**：
- `src/adreviewer/web/app.py` - FastAPI 应用
- `src/adreviewer/web/api/` - API 路由
- `src/adreviewer/web/templates/index.html` - 主页面
- `src/adreviewer/web/static/js/pdf-viewer.js` - PDF 渲染和高亮
- `src/adreviewer/commands/serve.py` - serve 命令

**任务**：
1. 创建 Web UI 目录结构（web/）
2. 实现 FastAPI 后端应用
   - 文件上传 API（review JSON + PDF）
   - 文件访问 API（获取 PDF 和 review 数据）
   - 审核结果列表 API
3. 实现前端页面
   - PDF.js 集成（PDF 渲染到 Canvas）
   - SVG Overlay 高亮层（根据 bbox 绘制矩形）
   - 问题列表侧边栏（按 score 分组）
   - 交互功能（导航、缩放、点击高亮）
4. 实现 serve 命令（启动 Web 服务器）
5. 添加 Web 相关依赖（fastapi, uvicorn）
6. 端到端测试（上传 → 渲染 → 高亮 → 交互）

**详细设计参考**: `document/web-ui-design.md`

### Phase 8: 技术架构审查功能 ⭐新增核心功能 (优先级：高)
**关键文件**：
- `src/adreviewer/prompts/review_prompts.py` - 技术审查 prompt 模板
- `src/adreviewer/models/review.py` - 扩展 Issue 和 ReviewResult 模型
- `src/adreviewer/core/reviewer.py` - 添加技术审查逻辑
- `src/adreviewer/commands/check.py` - 添加 --tech-review 参数
- `document/TECHNICAL_REVIEW.md` - 技术审查功能文档

**任务**：
1. 设计技术架构审查 prompt 模板
   - 定义架构师专家能力（微服务、LLM、Go/C++/Flutter、PostgreSQL、GCP、CI/CD）
   - 设计审查维度（架构设计、技术选型、工程实践、安全、成本）
   - 定义输出格式（technical_issues、strengths、summary）
2. 扩展数据模型
   - Issue 模型添加 review_source 字段
   - Issue 模型添加技术审查专用字段（category、severity、impact）
   - ReviewResult 模型添加技术审查相关字段
3. 实现技术审查逻辑
   - 在 reviewer.py 中添加技术审查方法
   - 实现技术问题坐标匹配
   - 合并规则审查和技术审查结果
4. 更新 check 命令
   - 添加 --tech-review 参数
   - 更新输出显示，区分规则和技术问题
   - 显示技术优点和技术总结
5. 编写技术审查使用文档
6. 测试技术审查功能

**实施状态**: ✅ 已完成

### Phase 9: 优化和完善 (优先级：中)
**任务**：
1. 错误处理和重试机制
2. 单元测试和集成测试
3. 性能优化（并发处理）
4. 文档编写（README、使用指南）
5. 添加示例规则文件

## 依赖清单 (requirements.txt)

```txt
# CLI and UI
typer[all]==0.12.3
rich==13.7.1

# Data validation
pydantic==2.7.1
pydantic-settings==2.2.1

# MCP client
mcp==1.7.1

# Google Cloud
google-cloud-aiplatform==1.50.0
google-auth==2.29.0

# PDF processing
PyMuPDF==1.24.0

# Web framework (for Web UI) ⭐新增
fastapi>=0.109.0
uvicorn[standard]>=0.27.0
python-multipart>=0.0.6  # 文件上传支持

# Utilities
python-dotenv==1.0.1

# Development
pytest==8.2.0
pytest-asyncio==0.23.6
black==24.4.2
mypy==1.10.0
```

## 环境配置 (.env)

```bash
# GCP配置
GOOGLE_CLOUD_PROJECT=your-project-id
GOOGLE_CLOUD_LOCATION=us-central1
GEMINI_MODEL=gemini-1.5-pro

# Confluence MCP配置（继承自Claude Code环境）
# CONFLUENCE_URL, CONFLUENCE_USER, CONFLUENCE_TOKEN

# 应用配置
LOG_LEVEL=INFO
DATA_DIR=./data
```

## 关键设计决策

### 1. 为什么使用npx启动MCP server？
- MCP官方推荐方式
- 隔离Node.js依赖
- 通过stdio通信简单可靠

### 2. 为什么使用Gemini而非Claude？
- 用户已有GCP项目配置
- 支持gcloud ADC认证
- 成本和延迟考虑

### 3. 规则生成的核心逻辑
- **输入**: 页面评论（challenge + 讨论 + 解决方案）
- **分析**: LLM识别共性问题模式，支持批处理大量评论
- **输出**: 结构化规则（可执行 + 可理解）
- **分类**: 按tier分类（foundation/content/technical/domain），支持人工review和编辑

### 4. 为什么选择PyMuPDF处理PDF？
- **性能**: C库实现，提取速度快
- **文本质量**: 支持按页提取纯文本，保留原始行结构
- **简单**: API简洁，易于按行分割
- **局限性**: 复杂排版（表格、多栏）可能影响行号准确性
  - 策略: 记录提取限制，prompt中提示LLM页码行号可能存在偏差

### 5. 数据流设计
```
阶段1: 规则生成（基于Confluence评论）
Confluence → MCP → collect → pages/*.json (含评论)
                                 ↓
                          rule generate → rules/foundation_rules.json
                                       → rules/content_rules.json
                                       → rules/technical_rules.json
                                       → rules/domain_rules.json

阶段2: PDF文档审核（使用生成的规则）
PDF文件 → PDFParser → 结构化文本（按页按行）
                          ↓
                   + rules/*_rules.json (按tier加载)
                          ↓
                   Tier-based Review (分层审核，支持批处理)
                          ↓
                   Gemini审核 → reviews/*.json
                                 ↓
                              输出问题清单
                              (page, line, score, bbox, issue, suggestion)
```

## 成功标准

1. ✅ 能够递归爬取Confluence页面和评论
2. ✅ 能够从评论中自动生成高质量规则
3. ✅ 规则能够正确分类到对应tier（foundation/content/technical/domain）
4. ✅ 能够解析PDF文件，准确提取文本（按页、按行）和坐标信息（bbox）
5. ✅ PDF审核能够识别问题并给出建议（带页码、行号、坐标）
6. ✅ 输出JSON包含准确的位置信息（page, line, bbox）和紧急程度（score 0-10）
7. ✅ Tier-based review支持批处理，避免API配额限制
8. ✅ CLI界面友好，有清晰的进度提示

## 风险和注意事项

1. **评论质量**: 如果评论质量低或数量少，生成的规则可能不够准确
   - 缓解: 支持人工编辑规则文件，可手动添加/修改规则

2. **LLM输出稳定性**: Gemini返回格式可能不一致
   - 缓解: 严格的prompt设计 + JSON schema验证

3. **PDF文本提取准确性**:
   - 复杂排版（多栏、表格）可能导致行号不准确
   - 图片、公式中的文字无法提取
   - 缓解: 使用PyMuPDF的text模式，记录提取限制

4. **API配额**: 大量PDF审核可能触发Gemini限流
   - 缓解: 添加重试逻辑 + 批处理优化

5. **MCP连接稳定性**: stdio通信可能中断（仅影响collect阶段）
   - 缓解: 实现自动重连 + 状态保存

6. **Web UI 坐标高亮准确性**:
   - 依赖 PyMuPDF 提取的坐标，复杂排版可能不准确
   - 备用方案：文本搜索高亮
   - 缓解: 实现文本匹配回退机制

## 后续扩展方向

### CLI 扩展
1. 支持增量更新（只处理新增/修改的评论）
2. 规则有效性反馈机制（标记误报规则）
3. 批量PDF审核（目录扫描）
4. 支持更多文档格式（Word、Markdown、HTML）

### Web UI 扩展 ⭐
5. **编辑功能**: 在 Web UI 中修改、删除、添加问题标注
6. **导出功能**: 导出带标注的 PDF、生成审核报告（HTML/PDF）
7. **规则管理**: Web 界面查看、编辑、启用/禁用规则
8. **在线审核**: 在 Web UI 中直接上传 PDF 并触发审核
9. **用户系统**: 多用户支持，审核结果权限管理
10. **实时审核**: WebSocket 推送审核进度
11. **对比功能**: 对比不同版本的审核结果
12. **审核历史**: 记录和查看历史审核记录
13. **多语言支持**: 国际化界面
