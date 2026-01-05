# Tier-Based Review 设计文档

## 概述

Tier-Based Review 是 ADReviewer 的核心审核策略,通过为不同类型的规则使用专门优化的 prompt 模板,显著提高了审核的准确性和质量。

## 设计理念

### 问题背景

在之前的实现中,所有规则(无论是 foundation、content、technical 还是 domain)都使用同一个通用的 prompt 模板进行审核。这导致:

1. **审核不够精准**: Foundation 层的格式检查需要逐字符扫描,而 Technical 层需要理解架构上下文,但它们使用相同的审核指导
2. **规则层级信息丢失**: `tier` 字段在 prompt 构建时被移除,AI 无法理解规则的重要性层次
3. **审核效率低下**: 所有规则混在一起审核,缺乏针对性的策略指导

### 解决方案

**为每个 tier 单独调用 LLM,使用专门优化的 prompt 模板**

核心改进:
1. ✅ 保留规则的 `tier` 字段到 prompt 中
2. ✅ 为每个 tier 设计专门的 prompt 模板,包含针对性的审核策略
3. ✅ 修改审核逻辑,按 tier 分组后依次调用 Gemini API

## 架构设计

### Tier 分类

ADReviewer 将规则分为 4 个 tier:

| Tier | 关注点 | 示例规则 |
|------|-------|---------|
| **Foundation** | 基础格式、语法、一致性 | 代码块语言规范、链接有效性、大小写一致性 |
| **Content** | 内容质量、完整性、清晰度 | 信息完整性、逻辑连贯性、表达清晰度 |
| **Technical** | 技术准确性、架构设计 | 架构合理性、技术选型、实现细节 |
| **Domain** | 领域规范、行业标准 | 领域术语、合规要求、流程规范 |

### Prompt 模板设计

每个 tier 都有专门优化的 prompt 模板,包含:

#### 1. Foundation Tier Prompt

**审核策略**:
- 逐字符扫描格式符号 (`*`, `#`, `-`, `` ` ``)
- 检查每个代码块的语言规范
- 对比全文所有术语的一致性
- 验证每个链接的完整性
- 检查列表格式的统一性

**评分标准**:
- 8-10: 严重问题(链接失效、语法错误)
- 4-7: 中等问题(大小写不一致、缺少语言标识)
- 0-3: 轻微问题(空格、样式偏好)

#### 2. Content Tier Prompt

**审核策略**:
- 整体阅读理解章节内容
- 识别缺失或不完整的信息
- 评估表达的清晰度
- 检查逻辑连贯性
- 评估信息完整性

**评分标准**:
- 8-10: 严重问题(缺少关键信息、严重不清晰)
- 4-7: 中等问题(解释不完整、引用不清)
- 0-3: 轻微问题(措辞改进、可选细节)

#### 3. Technical Tier Prompt

**审核策略**:
- 分析技术决策的合理性
- 评估架构的可扩展性、可维护性、安全性
- 检查技术细节的准确性和完整性
- 评估是否符合行业最佳实践
- 考虑技术权衡的合理性

**评分标准**:
- 8-10: 严重问题(架构缺陷、安全漏洞、不可行方案)
- 4-7: 中等问题(次优设计、缺少技术细节、可维护性问题)
- 0-3: 轻微问题(小优化、替代方案)

**特殊要求**:
- 阅读全文后再判断(检查 Q&A、Deep Dive、附录)
- 避免重复报告已在文档其他部分解决的问题

#### 4. Domain Tier Prompt

**审核策略**:
- 验证领域术语的正确性和一致性
- 检查合规性(行业法规、标准)
- 评估是否遵循领域约定
- 确保所有领域必需元素存在
- 检查流程是否符合规范

**评分标准**:
- 8-10: 严重问题(合规违规、术语错误、缺少必需元素)
- 4-7: 中等问题(术语不一致、领域覆盖不完整)
- 0-3: 轻微问题(风格偏好、可选约定)

## 实现细节

### 代码架构

```
src/adreviewer/
├── prompts/review_prompts.py
│   ├── FOUNDATION_TIER_PROMPT_TEMPLATE  # Foundation 专用模板
│   ├── CONTENT_TIER_PROMPT_TEMPLATE     # Content 专用模板
│   ├── TECHNICAL_TIER_PROMPT_TEMPLATE   # Technical 专用模板
│   ├── DOMAIN_TIER_PROMPT_TEMPLATE      # Domain 专用模板
│   ├── TIER_PROMPT_TEMPLATES            # Tier -> Template 映射
│   └── build_pdf_review_prompt(tier=...)  # 支持 tier 参数
├── core/reviewer.py
│   ├── review_pdf(use_tier_based_review=True)  # 主审核入口
│   ├── _review_pdf_by_tiers()           # Tier-based 审核逻辑
│   ├── _group_rules_by_tier()           # 按 tier 分组规则
│   └── _generate_combined_summary()     # 生成综合摘要
└── commands/check.py
    └── check_pdf(--tier-based)          # CLI 参数
```

### 审核流程

```mermaid
graph TD
    A[开始审核] --> B[解析 PDF 一次]
    B --> C[按 tier 分组规则]
    C --> D{遍历 tier}

    D -->|Foundation| E1[使用 Foundation Prompt]
    D -->|Content| E2[使用 Content Prompt]
    D -->|Technical| E3[使用 Technical Prompt]
    D -->|Domain| E4[使用 Domain Prompt]

    E1 --> F1[调用 Gemini API]
    E2 --> F2[调用 Gemini API]
    E3 --> F3[调用 Gemini API]
    E4 --> F4[调用 Gemini API]

    F1 --> G[匹配坐标]
    F2 --> G
    F3 --> G
    F4 --> G

    G --> H[合并所有 tier 的问题]
    H --> I{是否启用技术审查?}
    I -->|是| J[调用技术审查 API]
    I -->|否| K[生成综合摘要]
    J --> K
    K --> L[返回 ReviewResult]
```

### 核心代码片段

#### 1. Prompt 模板映射

```python
# src/adreviewer/prompts/review_prompts.py

TIER_PROMPT_TEMPLATES = {
    'foundation': FOUNDATION_TIER_PROMPT_TEMPLATE,
    'content': CONTENT_TIER_PROMPT_TEMPLATE,
    'technical': TECHNICAL_TIER_PROMPT_TEMPLATE,
    'domain': DOMAIN_TIER_PROMPT_TEMPLATE,
}

def build_pdf_review_prompt(
    pdf_filename: str,
    total_pages: int,
    pdf_content: str,
    rules: List[Dict[str, Any]],
    max_rules: int = 300,
    tier: str = None  # 新增 tier 参数
) -> str:
    # 选择 tier-specific 模板
    if tier and tier in TIER_PROMPT_TEMPLATES:
        template = TIER_PROMPT_TEMPLATES[tier]
    else:
        template = FOUNDATION_TIER_PROMPT_TEMPLATE

    # ... 构建 prompt
```

#### 2. Tier-Based 审核逻辑

```python
# src/adreviewer/core/reviewer.py

def _review_pdf_by_tiers(self, pdf_path, rules, ...):
    # 按 tier 分组
    rules_by_tier = self._group_rules_by_tier(rules)

    # 解析 PDF 一次
    with PDFParser(str(pdf_path)) as parser:
        parsed_pdf = parser.parse()
        pdf_content = format_pdf_content_for_prompt(parsed_pdf)

        all_issues = []
        tier_order = ['foundation', 'content', 'technical', 'domain']

        # 为每个 tier 单独调用 LLM
        for tier in tier_order:
            if tier not in rules_by_tier:
                continue

            # 构建 tier-specific prompt
            prompt = build_pdf_review_prompt(
                ...,
                tier=tier  # 传入 tier
            )

            # 调用 Gemini
            response = self.gemini_client.generate_text(prompt)

            # 收集问题
            tier_issues = self._match_coordinates_to_issues(...)
            all_issues.extend(tier_issues)

    return ReviewResult(...)
```

#### 3. 保留 tier 字段

```python
# src/adreviewer/prompts/review_prompts.py

def _slim_rules_for_prompt(rules):
    # 保留 tier 字段(之前被移除)
    essential_fields = {
        'id', 'name', 'description', 'category',
        'severity', 'rationale', 'examples',
        'tier'  # ✅ 新增
    }
    return [{k: v for k, v in rule.items() if k in essential_fields}
            for rule in rules]
```

## 使用方式

### CLI 命令

```bash
# 使用 tier-based review(默认启用)
adreviewer check pdf document.pdf

# 禁用 tier-based review(使用旧逻辑)
adreviewer check pdf document.pdf --no-tier-based

# 只审核特定 tier
adreviewer check pdf document.pdf --tier foundation

# 组合使用
adreviewer check pdf document.pdf --tier-based --tech-review
```

### 输出示例

```json
{
  "pdf_filename": "design.pdf",
  "total_issues": 25,
  "summary": "## Tier-based Review Summary\n\n**Foundation Tier**: Found 8 formatting issues including inconsistent capitalization and missing code block languages.\n\n**Content Tier**: Found 5 content issues related to incomplete information and unclear references.\n\n**Technical Tier**: Found 7 technical issues including architectural concerns and missing implementation details.\n\n**Domain Tier**: Found 5 domain issues related to terminology consistency.\n\n## Technical Review Summary\nArchitecture design is sound overall...",
  "issues": [
    {
      "rule_id": "consistent-capitalization",
      "tier": "foundation",
      "page": 3,
      "line": 15,
      "score": 6,
      ...
    }
  ]
}
```

## 性能考虑

### API 调用次数

- **旧方案**: 1 次 API 调用(所有规则)
- **新方案**: 最多 4 次 API 调用(每个 tier 1 次)
- **技术审查**: +1 次(可选)

### 优化策略

1. **并行处理**(未来): 可以并行调用多个 tier 的 API
2. **智能跳过**: 如果某个 tier 没有规则,自动跳过
3. **PDF 复用**: PDF 只解析一次,所有 tier 共享
4. **缓存结果**: 可以缓存每个 tier 的结果

### 成本分析

假设:
- 每个 tier 平均 50 条规则
- PDF 平均 20 页,每页 50 行
- Gemini 1.5 Pro 定价: $0.00025/1K input tokens

**旧方案**:
- 1 次调用,200 条规则
- 预估 input: ~50K tokens
- 成本: ~$0.0125

**新方案**:
- 4 次调用,每次 50 条规则
- 预估 input: 4 × ~15K = ~60K tokens
- 成本: ~$0.015

**成本增加**: 约 20%,但审核质量显著提升

## 优势总结

### 1. 审核准确性提升

- ✅ **Foundation**: 逐字符检查,避免遗漏格式问题
- ✅ **Content**: 理解上下文,准确评估内容质量
- ✅ **Technical**: 深度技术分析,避免架构误判
- ✅ **Domain**: 领域专家视角,确保合规性

### 2. 可维护性提升

- ✅ 每个 tier 的 prompt 独立维护
- ✅ 可以单独优化某个 tier 的审核策略
- ✅ 规则分类更清晰

### 3. 可扩展性提升

- ✅ 未来可以添加新的 tier
- ✅ 可以为特定项目定制 tier
- ✅ 支持 tier 级别的并行处理

## 最佳实践

### 1. 规则设计

- 确保每条规则都有正确的 `tier` 字段
- Foundation 规则应该是客观、可机械检查的
- Technical 规则应该关注架构和实现质量
- Domain 规则应该反映行业标准和合规要求

### 2. Prompt 优化

- 定期根据审核结果优化各 tier 的 prompt
- 收集误报案例,调整审核策略描述
- 平衡召回率和准确率

### 3. 性能优化

- 对于小型文档,可以使用 `--no-tier-based` 减少 API 调用
- 对于大型文档,tier-based 审核质量更重要
- 根据项目需求调整 `max_rules` 参数

## 未来改进方向

1. **并行 tier 审核**: 同时调用多个 tier 的 API
2. **动态 tier 选择**: 根据文档类型自动选择需要的 tier
3. **Tier 优先级**: 支持按优先级顺序审核,可中断
4. **增量审核**: 只审核修改部分相关的 tier
5. **自适应 prompt**: 根据历史审核质量动态调整 prompt

## 参考资料

- [Prompt 工程最佳实践](https://platform.openai.com/docs/guides/prompt-engineering)
- [ADReviewer 规则设计指南](./rule_generation_guide.md)
- [技术审查设计文档](./phase8_technical_review.md)
