# 技术架构审查功能

## 概述

除了基于规则的文档审查外,ADReviewer 现在支持由 LLM 提供的技术架构审查功能。技术审查从架构师和技术专家的角度,对架构设计文档进行全面的技术评估。

## 功能特点

### 技术审查维度

1. **架构设计质量**
   - 服务拆分合理性
   - 可扩展性分析
   - 高可用性检查
   - 性能优化建议

2. **技术选型评估**
   - 技术栈适配性 (Go/C++/Flutter)
   - LLM 集成方案审查
   - 数据库设计 (PostgreSQL)
   - GCP 服务选择评估

3. **工程实践**
   - 代码质量评估
   - CI/CD 流程检查
   - Skaffold 配置评估
   - 监控可观测性设计

4. **安全与合规**
   - 认证授权机制
   - 数据安全措施
   - 网络安全策略

5. **成本优化**
   - 资源利用分析
   - LLM 成本优化
   - 数据库成本评估

### 专家能力

技术审查 LLM 被配置为具备以下专业能力:
- 微服务架构设计
- 大语言模型应用架构
- Go、C++、Flutter 开发最佳实践
- PostgreSQL 性能优化
- GCP 云服务架构
- Jenkins、Skaffold CI/CD 工作流

## 使用方法

### 基本用法

启用技术审查功能,在运行 `check pdf` 命令时添加 `--tech-review` 参数:

```bash
python -m adreviewer check pdf document.pdf --tech-review
```

### 完整示例

结合规则审查和技术审查:

```bash
python -m adreviewer check pdf architecture-design.pdf \
  --rules-dir data/rules \
  --tech-review \
  --output reviews/full-review.json \
  --visualize
```

### 仅技术审查

如果只想进行技术审查而不使用规则(可通过使用空规则目录实现):

```bash
mkdir -p data/rules/empty
python -m adreviewer check pdf document.pdf \
  --rules-dir data/rules/empty \
  --tech-review
```

### 禁用技术审查

如果需要禁用技术审查（只使用规则审查）：

```bash
adreviewer check pdf document.pdf --no-tech-review
```

注意：由于技术审查默认启用，如果不需要技术架构评估，可以使用 `--no-tech-review` 参数禁用。

## 输出格式

### 审查结果分类

审查结果会明确标识问题来源:

- **Rule-based Issues**: 基于预定义规则发现的问题
- **Technical Architecture Issues**: 技术审查发现的问题

### 技术问题字段

每个技术审查问题包含:

- `category`: 问题类别 (architecture/技术选型/工程实践/安全/成本优化)
- `severity`: 严重程度 (high/medium/low)
- `impact`: 问题的影响范围和风险
- `issue_description`: 详细的技术问题描述
- `suggested_modification`: 具体的技术改进建议
- `score`: 紧急程度分数 (0-10)

### JSON 输出示例

```json
{
  "pdf_filename": "architecture-design.pdf",
  "total_issues": 15,
  "technical_review_enabled": true,
  "issues_by_source": {
    "rule": 10,
    "technical": 5
  },
  "technical_strengths": [
    "微服务边界划分清晰,符合单一职责原则",
    "采用了合适的缓存策略提升性能"
  ],
  "technical_summary": "整体架构设计合理,主要关注点在于...",
  "issues": [
    {
      "review_source": "technical",
      "category": "architecture",
      "severity": "high",
      "score": 8,
      "issue_description": "缺少明确的服务降级策略...",
      "impact": "在高负载情况下可能导致级联故障",
      "suggested_modification": "建议实现熔断器模式..."
    }
  ]
}
```

### 终端输出

运行命令后,终端会显示:

1. **Review Summary**: 统计信息
   - Total Issues
   - Rule-based Issues / Technical Issues
   - 按优先级分组

2. **📋 Rule-based Issues**: 规则审查发现的问题
   - 显示规则名称、分数、位置、问题描述

3. **🔧 Technical Architecture Issues**: 技术审查问题
   - 显示类别、严重程度图标、影响范围
   - 🔴 High / 🟡 Medium / 🟢 Low

4. **✅ Technical Strengths**: 架构优点
   - 列出设计中值得肯定的技术决策

5. **🔍 Technical Review Summary**: 技术审查总结
   - 整体评价和关键建议

## 最佳实践

### 何时使用技术审查

- 审查架构设计文档
- 评估技术选型方案
- 进行技术债务评估
- 准备架构评审会议

### 组合使用建议

1. **初稿阶段**: 仅使用技术审查,快速获得架构层面的反馈
2. **细化阶段**: 组合规则审查和技术审查,全面检查文档质量
3. **最终审查**: 重点关注高优先级问题

### 注意事项

- 技术审查会额外调用一次 LLM API,增加审查时间和成本
- 建议在重要的架构设计文档上使用此功能
- 技术审查的建议应结合实际业务场景判断

## 自定义技术审查

如需调整技术审查的专家能力或审查维度,可修改:

```
src/adreviewer/prompts/review_prompts.py
```

中的 `TECHNICAL_REVIEW_PROMPT_TEMPLATE` 模板。

## 示例场景

### 场景 1: 微服务架构设计审查

```bash
python -m adreviewer check pdf microservices-design.pdf --tech-review
```

技术审查会关注:
- 服务边界划分
- API 设计
- 数据一致性策略
- 服务间通信方式

### 场景 2: LLM 应用架构审查

```bash
python -m adreviewer check pdf llm-app-architecture.pdf --tech-review
```

技术审查会关注:
- Prompt 管理策略
- Token 优化方案
- 向量数据库选型
- RAG 系统设计

### 场景 3: 云原生部署架构审查

```bash
python -m adreviewer check pdf gcp-deployment.pdf --tech-review
```

技术审查会关注:
- GCP 服务选型
- CI/CD 流程设计
- 容器化策略
- 监控告警配置

## 技术支持

如有问题或建议,请提交 issue 到项目仓库。
