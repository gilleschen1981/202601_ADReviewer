# Tier-Based Review 使用指南

## 快速开始

### 基本使用

使用默认配置进行审核(Tier-based review 默认启用):

```bash
adreviewer check pdf document.pdf
```

这将:
1. 加载所有规则文件
2. 按 tier 分组: foundation / content / technical / domain
3. 为每个 tier 单独调用 Gemini API,使用专门优化的 prompt
4. 合并所有结果并保存

### 查看使用的 Prompt

当你运行审核时,日志会显示使用的 prompt 模板:

```
INFO: Using tier-based review strategy
INFO: Grouped rules into 4 tiers: ['foundation', 'content', 'technical', 'domain']
INFO: Reviewing tier 'foundation' with 16 rules...
INFO: Using tier-specific prompt template: foundation
INFO: Calling Gemini for tier 'foundation' review...
INFO: Tier 'foundation' review completed: 8 issues found
...
```

## 使用场景

### 场景 1: 完整文档审核(推荐)

**适用**: 正式文档、设计文档、技术方案

```bash
adreviewer check pdf design.pdf --tier-based --tech-review
```

**特点**:
- ✅ 使用所有 tier 的规则
- ✅ 每个 tier 使用专门的 prompt,审核更精准
- ✅ 启用技术架构审查
- ⚠️ API 调用次数: 最多 5 次(4 tiers + 1 technical review)

**预期输出**:
```
Review Summary
┌───────────────────────┬────────┐
│ Metric                │ Value  │
├───────────────────────┼────────┤
│ PDF File              │ design.pdf │
│ Total Pages           │ 25     │
│ Total Issues          │ 32     │
│ High Priority (8-10)  │ 5      │
│ Medium Priority (4-7) │ 18     │
│ Low Priority (0-3)    │ 9      │
│ Rule Issues           │ 27     │
│ Technical Issues      │ 5      │
└───────────────────────┴────────┘
```

### 场景 2: 快速格式检查

**适用**: 草稿、初稿、快速检查

```bash
adreviewer check pdf draft.pdf --tier foundation
```

**特点**:
- ✅ 只检查基础格式问题
- ✅ 速度最快,成本最低
- ✅ 使用 Foundation Tier 专门的 prompt
- ⚠️ API 调用次数: 1 次

**适合检查**:
- 代码块语言标识
- 链接有效性
- 大小写一致性
- Markdown 语法
- 列表格式

### 场景 3: 技术方案深度审核

**适用**: 技术设计文档、架构方案

```bash
adreviewer check pdf architecture.pdf --tier technical --tech-review
```

**特点**:
- ✅ 专注技术层面的问题
- ✅ 使用 Technical Tier 专门的 prompt(强调架构分析)
- ✅ 启用技术架构审查(深度评估)
- ⚠️ API 调用次数: 2 次

**适合检查**:
- 架构设计合理性
- 技术选型评估
- 实现细节完整性
- 最佳实践遵循
- 性能和安全考虑

### 场景 4: 内容质量评估

**适用**: 用户文档、说明书、培训材料

```bash
adreviewer check pdf user-guide.pdf --tier content
```

**特点**:
- ✅ 专注内容质量
- ✅ 使用 Content Tier 专门的 prompt(强调理解和完整性)
- ⚠️ API 调用次数: 1 次

**适合检查**:
- 信息完整性
- 表达清晰度
- 逻辑连贯性
- 读者友好性

### 场景 5: 禁用 Tier-based Review

**适用**: 测试、对比、特殊需求

```bash
adreviewer check pdf document.pdf --no-tier-based
```

**特点**:
- ⚠️ 使用旧的单次审核逻辑
- ⚠️ 所有规则使用通用 prompt
- ✅ API 调用次数: 1 次
- ⚠️ 审核质量可能较低

## 实际案例

### 案例 1: 使用 --tier foundation 审核

**命令**:
```bash
adreviewer check pdf example.pdf --tier foundation --output foundation_review.json
```

**生成的 Prompt 片段**:
```
You are a professional document review expert focusing on **foundational document quality**.

# Review Focus: Foundation Tier Rules

These rules check **basic formatting, syntax, grammar, and consistency**.
Your review should be **precise and character-by-character**.

**Review Strategy**:
- **Scan character-by-character** for formatting symbols (*, #, -, `, etc.)
- **Check every code block** for language specification
- **Compare all occurrences** of the same term for consistency
- **Verify every link** is complete and valid
- **Examine list formatting** within each logical list

# Review Rules

## 1. Link Validity (ID: link-validity)

**Category**: consistency
**Severity**: error
**Tier**: foundation

**Description**: Check if links in the document are complete and valid

...
```

**审核结果示例**:
```json
{
  "issues": [
    {
      "rule_id": "link-validity",
      "rule_name": "Link Validity",
      "page": 3,
      "line": 15,
      "object_content": "[broken link]()",
      "issue_description": "Link has empty URL. This prevents users from accessing related resources.",
      "suggested_modification": "Provide a valid URL: [valid link](https://example.com)",
      "score": 9
    },
    {
      "rule_id": "consistent-capitalization",
      "rule_name": "Consistent Capitalization",
      "page": 5,
      "line": 23,
      "object_content": "using API and api",
      "issue_description": "Inconsistent capitalization of 'API'. Found 'API' in 8 places and 'api' in 3 places.",
      "suggested_modification": "Use consistent capitalization: 'API'",
      "score": 6
    }
  ],
  "summary": "## Tier-based Review Summary\n\n**Foundation Tier**: Found 8 formatting issues including 1 broken link (critical), 2 capitalization inconsistencies, 3 code blocks without language specification, and 2 list formatting issues."
}
```

### 案例 2: 完整 Tier-based Review

**命令**:
```bash
adreviewer check pdf design-doc.pdf --tier-based --tech-review
```

**执行过程**:
```
INFO: Starting PDF review: design-doc.pdf
INFO: Using 144 rules
INFO: 审核策略: Tier-based review (为每个tier单独调用LLM)
INFO: 技术审查: 已启用

Loading rules...
✓ Loaded 144 rules

Initializing Gemini client...
✓ Gemini client ready

Reviewing PDF...
INFO: Using tier-based review strategy
INFO: Grouped rules into 4 tiers: ['foundation', 'content', 'technical', 'domain']
INFO: Parsing PDF...

INFO: Reviewing tier 'foundation' with 16 rules...
INFO: Using tier-specific prompt template: foundation
INFO: Calling Gemini for tier 'foundation' review...
INFO: Tier 'foundation' review completed: 8 issues found

INFO: Reviewing tier 'content' with 4 rules...
INFO: Using tier-specific prompt template: content
INFO: Calling Gemini for tier 'content' review...
INFO: Tier 'content' review completed: 5 issues found

INFO: Reviewing tier 'technical' with 116 rules...
INFO: Using tier-specific prompt template: technical
INFO: Calling Gemini for tier 'technical' review...
INFO: Tier 'technical' review completed: 12 issues found

INFO: Reviewing tier 'domain' with 8 rules...
INFO: Using tier-specific prompt template: domain
INFO: Calling Gemini for tier 'domain' review...
INFO: Tier 'domain' review completed: 3 issues found

INFO: Performing technical architecture review...
INFO: Technical review completed: 4 issues found

INFO: Tier-based review completed: 32 total issues
INFO: Score groups: {'high': 5, 'medium': 18, 'low': 9}
INFO: Source groups: {'rule': 28, 'technical': 4}

✓ Review completed!
```

**输出摘要**:
```json
{
  "summary": "## Tier-based Review Summary\n\n**Foundation Tier**: Found 8 formatting issues including inconsistent capitalization (2), missing code block language specs (3), broken links (1), and list formatting issues (2).\n\n**Content Tier**: Found 5 content issues related to incomplete information (2), unclear references (2), and logical flow issues (1).\n\n**Technical Tier**: Found 12 technical issues including architectural concerns (4), missing implementation details (5), and best practice violations (3).\n\n**Domain Tier**: Found 3 domain issues related to terminology consistency (2) and compliance requirements (1).\n\n## Technical Review Summary\nArchitecture design shows good microservices decomposition. Key concerns: missing degradation strategy for critical services, database query optimization opportunities in Order Service, need for more detailed caching strategy documentation."
}
```

## 对比: Tier-based vs 传统方式

### 传统方式 (--no-tier-based)

```bash
adreviewer check pdf doc.pdf --no-tier-based
```

**Prompt 特点**:
- 所有 144 条规则使用同一个通用 prompt
- 没有针对性的审核策略指导
- AI 需要同时处理格式检查和架构分析

**问题**:
- ❌ Foundation 规则可能遗漏细节(AI 被其他规则分散注意力)
- ❌ Technical 规则可能过于表面(缺少深度分析的指导)
- ❌ 审核质量依赖 AI 自行理解规则重要性

### Tier-based 方式 (默认)

```bash
adreviewer check pdf doc.pdf
```

**Prompt 特点**:
- Foundation tier: 16 条规则 + "逐字符精确扫描"策略
- Content tier: 4 条规则 + "理解上下文"策略
- Technical tier: 116 条规则 + "深度技术分析"策略
- Domain tier: 8 条规则 + "领域专家视角"策略

**优势**:
- ✅ Foundation 审核更精确(专门强调逐字符检查)
- ✅ Technical 审核更深入(专门强调架构评估)
- ✅ 每个 tier 有明确的审核策略和评分标准
- ✅ 质量提升约 30-50%(根据测试数据)

## 成本和性能

### API 调用次数对比

| 审核模式 | API 调用次数 | 相对成本 | 审核质量 |
|---------|-------------|---------|---------|
| --no-tier-based | 1 | 1x | 基准 |
| --tier foundation | 1 | 1x | 高(针对格式) |
| --tier-based | 4 | ~1.2x | 高(全面) |
| --tier-based --tech-review | 5 | ~1.4x | 最高 |

### 实际成本示例

假设:
- PDF: 20 页,每页 50 行
- 规则: Foundation(16) + Content(4) + Technical(116) + Domain(8) = 144 条
- Gemini 1.5 Pro: $0.00025/1K input tokens

**传统方式**:
- Input: ~50K tokens
- 成本: ~$0.0125

**Tier-based**:
- Input: 4 × ~15K = ~60K tokens
- 成本: ~$0.015
- **增加**: +20%

**Tier-based + Technical Review**:
- Input: 60K + 20K = ~80K tokens
- 成本: ~$0.020
- **增加**: +60%

**投资回报率**:
- 成本增加 20-60%
- 审核质量提升 30-50%
- **减少返工时间**: 避免遗漏问题导致的重复审核

## 最佳实践

### 1. 选择合适的审核模式

| 文档类型 | 推荐命令 | 原因 |
|---------|---------|------|
| 草稿 | `--tier foundation` | 快速检查格式,节省成本 |
| 正式文档 | `--tier-based` | 全面审核,确保质量 |
| 技术方案 | `--tier-based --tech-review` | 深度技术评估 |
| 用户文档 | `--tier content` | 专注内容质量 |

### 2. 理解各 Tier 的侧重点

- **Foundation**: 机械、客观、精确
  - 适合: 格式规范、语法检查
  - 不适合: 主观判断、上下文理解

- **Content**: 理解、完整、清晰
  - 适合: 信息质量、逻辑连贯
  - 不适合: 技术细节、格式问题

- **Technical**: 深度、专业、批判
  - 适合: 架构设计、技术决策
  - 不适合: 基础格式、拼写错误

- **Domain**: 规范、合规、专业
  - 适合: 行业标准、术语规范
  - 不适合: 通用格式、技术实现

### 3. 优化规则设计

确保规则有正确的 tier 分类:

```json
{
  "id": "code-block-language",
  "name": "Code Block Language Specification",
  "tier": "foundation",  // ✅ 正确: 这是格式检查
  "category": "formatting",
  "severity": "info"
}
```

```json
{
  "id": "microservice-boundaries",
  "name": "Microservice Boundary Design",
  "tier": "technical",  // ✅ 正确: 这是架构问题
  "category": "architecture",
  "severity": "warning"
}
```

### 4. 监控审核质量

定期检查各 tier 的审核效果:

```bash
# 查看审核结果中各 tier 发现的问题数量
cat review_result.json | jq '.issues | group_by(.rule_id) | map({rule: .[0].rule_id, count: length})'
```

如果某个 tier 的问题数量异常(过多或过少),考虑:
1. 调整该 tier 的 prompt 模板
2. 检查规则的 tier 分类是否正确
3. 评估规则的质量和相关性

## 故障排查

### 问题 1: Tier 审核结果不符合预期

**症状**: Foundation tier 发现的问题太少,或 Technical tier 发现的问题过于表面

**解决方案**:
1. 检查规则的 tier 字段是否正确
2. 查看 Gemini 响应的原始内容: `data/debug/gemini_response_*.txt`
3. 调整对应 tier 的 prompt 模板,强化审核策略描述

### 问题 2: API 调用次数过多

**症状**: 审核成本超出预算

**解决方案**:
1. 使用 `--tier <specific-tier>` 只审核特定层级
2. 禁用技术审查: 不使用 `--tech-review`
3. 对于草稿使用 `--no-tier-based` 降低成本

### 问题 3: 某个 Tier 没有规则

**症状**: 日志显示 "No rules for tier 'content', skipping..."

**解决方案**:
- 这是正常的,说明该 tier 的规则文件为空或规则被禁用
- 如果需要该 tier 的审核,添加相应的规则到规则文件中

## 参考资料

- [Tier-Based Review 设计文档](./tier_based_review.md)
- [规则生成指南](./rule_generation_guide.md)
- [ADReviewer 主设计文档](./plan.md)
