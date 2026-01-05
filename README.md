# ADReviewer

AI驱动的PDF文档审核工具，使用Gemini AI从Confluence评论中提取规则并自动审核PDF文档，支持Web界面可视化查看审核结果。

## ✨ 功能特性

- 🔍 **collect**: 递归爬取Confluence页面和评论
- 🤖 **rule generate**: 使用Gemini AI从评论中智能生成审核规则
- 📋 **rule list**: 查看和管理审核规则
- ✅ **check pdf**: 使用规则自动审核PDF文档，提取精确坐标
- 🏗️ **技术审查**: 可选的架构师视角技术评估 (--tech-review) ⭐新增
- 🌐 **serve**: 启动Web UI，可视化查看PDF审核结果并高亮问题区域
- 📊 支持问题优先级分级（0-10分）和坐标定位
- 🔄 **双重审查机制**: 规则审查 + 技术架构审查 ⭐新增

## 🚀 快速开始

### 1. 安装依赖

```bash
# 创建虚拟环境
python -m venv venv
source venv/bin/activate  # Windows: venv\Scripts\activate

# 安装依赖
pip install -r requirements.txt

# 开发模式安装
pip install -e .
```

### 2. 配置环境变量

编辑 `.env` 文件：

```env
# GCP配置
GOOGLE_CLOUD_PROJECT=your-project-id
GOOGLE_CLOUD_LOCATION=us-central1
GEMINI_MODEL=gemini-2.0-flash-exp

# Confluence配置（可选，仅用于收集评论）
CONFLUENCE_URL=https://wiki.example.com
CONFLUENCE_USER_EMAIL=your-email@example.com
CONFLUENCE_API_TOKEN=your-api-token

# 应用配置
LOG_LEVEL=INFO
```

### 3. 配置 Google Cloud 认证

ADReviewer 使用 Gemini AI 进行规则生成和文档审核，需要配置 Google Cloud 认证：

```bash
# 安装 gcloud CLI (如果未安装)
# macOS:
brew install --cask google-cloud-sdk

# 配置应用默认凭据 (ADC)
gcloud auth application-default login

# 设置默认项目
gcloud config set project your-project-id
```

确保你的 GCP 项目已启用 Vertex AI API 并有 Gemini 模型的访问权限。

## 📖 使用方法

### 完整工作流

```bash
# 步骤1: 收集Confluence评论（可选）
adreviewer collect "https://wiki.example.com/pages/123456789"

# 步骤2: 生成审核规则
adreviewer rule generate data/pages

# 步骤3: 审核PDF文档
adreviewer check pdf document.pdf --output review.json --visualize

# 步骤4: 启动Web UI查看结果
adreviewer serve
# 访问 http://127.0.0.1:8000
```

### 命令详解

#### 1. 收集Confluence页面

从Confluence页面收集评论，用于生成审核规则。

```bash
# 使用URL收集页面及所有子页面（支持多种格式）
adreviewer collect "https://wiki.example.com/pages/123456789/Page+Title"

# 使用 /display/ 格式URL（会自动查询页面ID）
adreviewer collect "https://wiki.example.com/display/SPACE/Page+Title"

# 或直接使用页面ID
adreviewer collect 123456789

# 指定最大深度
adreviewer collect "https://wiki.example.com/pages/123456789" --max-depth 5

# 保存为单个集合文件
adreviewer collect "https://wiki.example.com/pages/123456789" --save-collection
```

收集的页面保存在 `data/pages/` 目录。

#### 2. 生成审核规则

使用Gemini AI从收集的评论中提炼审核规则。

```bash
# 从收集的页面目录生成规则（推荐）
adreviewer rule generate data/pages

# 从单个集合文件生成规则
adreviewer rule generate data/pages/collection_123456_20251230.json

# 自定义输出路径
adreviewer rule generate data/pages \
  --output-common my_common_rules.json \
  --output-custom my_custom_rules.json
```

规则生成功能会：
- 分析所有页面的评论
- 使用 Gemini AI 提炼共性规则
- 按照规则类型分类保存到规则文件中

#### 3. 管理审核规则

```bash
# 列出所有规则
adreviewer rule list

# 按类别过滤
adreviewer rule list --category terminology

# 按严重程度过滤
adreviewer rule list --severity error
```

#### 4. 审核PDF文档

使用规则自动审核PDF文档，提取问题并定位精确坐标。

```bash
# 基本审核（仅规则审查）
adreviewer check pdf document.pdf

# 指定规则目录
adreviewer check pdf document.pdf --rules-dir data/rules

# 自定义输出路径
adreviewer check pdf document.pdf --output review_result.json

# 生成可视化图片（高亮问题区域）
adreviewer check pdf document.pdf --visualize

# 启用技术架构审查 ⭐新增
adreviewer check pdf architecture-design.pdf --tech-review

# 同时使用规则审查和技术审查（推荐用于架构文档）
adreviewer check pdf architecture-design.pdf --tech-review --output full_review.json

# 禁用技术审查（如果只想进行规则审查）
adreviewer check pdf document.pdf --no-tech-review
```

**技术审查功能** ⭐新增：

技术审查提供专业的架构师视角评估，关注以下维度：
- **架构设计质量**: 服务拆分、可扩展性、高可用性、性能优化
- **技术选型评估**: Go/C++/Flutter 适配性、LLM 集成、PostgreSQL、GCP 服务
- **工程实践**: 代码质量、CI/CD、Skaffold、监控可观测性
- **安全与合规**: 认证授权、数据安全、网络安全
- **成本优化**: 资源利用、LLM 成本、数据库成本

详见 [TECHNICAL_REVIEW.md](TECHNICAL_REVIEW.md)

**输出示例**（启用技术审查）：

```json
{
  "pdf_filename": "architecture-design.pdf",
  "reviewed_at": "2025-12-30T19:28:00",
  "total_issues": 8,
  "total_pages": 10,
  "technical_review_enabled": true,
  "issues_by_score": {
    "high": 2,
    "medium": 4,
    "low": 2
  },
  "issues_by_source": {
    "rule": 5,
    "technical": 3
  },
  "technical_strengths": [
    "微服务边界划分清晰，符合单一职责原则",
    "采用了合适的缓存策略提升性能"
  ],
  "issues": [
    {
      "rule_id": "terminology-consistency",
      "rule_name": "术语一致性",
      "page": 3,
      "line": 15,
      "object_content": "部署方式应该改为部署模式",
      "issue_description": "文档中使用了'部署方式'，但规则建议统一使用'部署模式'",
      "suggested_modification": "将'部署方式'统一修改为'部署模式'",
      "score": 5,
      "review_source": "rule",
      "bbox": [50.0, 178.0, 242.0, 192.4]
    },
    {
      "rule_id": "tech-architecture",
      "rule_name": "技术审查 - architecture",
      "page": 5,
      "line": 20,
      "object_content": "采用同步调用方式处理订单",
      "issue_description": "缺少明确的服务降级策略",
      "suggested_modification": "建议实现熔断器模式",
      "score": 8,
      "review_source": "technical",
      "category": "architecture",
      "severity": "high",
      "impact": "在高负载情况下可能导致级联故障"
    }
  ],
  "summary": "规则审查发现5个问题...",
  "technical_summary": "架构设计整体合理，建议重点关注服务降级和容错机制..."
}
```

**坐标说明**：
- `bbox`: `[x0, y0, x1, y1]` - PDF坐标系中的矩形边界框
- 可用于在PDF上精确高亮显示问题区域

#### 5. 启动Web UI

在浏览器中可视化查看PDF审核结果，支持高亮显示问题区域。

```bash
# 基本启动
adreviewer serve

# 指定端口
adreviewer serve --port 8080

# 允许外网访问
adreviewer serve --host 0.0.0.0 --port 8080

# 开发模式（自动重载）
adreviewer serve --reload
```

启动后访问：http://127.0.0.1:8000

**Web UI 功能**：
- 📤 拖拽上传PDF文件，自动进行AI审核
- 📂 查看所有历史审核记录
- 📄 使用PDF.js在浏览器中渲染PDF
- 🎯 使用SVG overlay精确高亮问题区域（红色半透明矩形）
- 📋 侧边栏显示所有问题详情，按优先级分类
- 🔗 点击问题卡片自动跳转到对应页面并高亮
- 🎨 优先级颜色标识：
  - 🔴 高优先级（8-10分）
  - 🟡 中优先级（4-7分）
  - 🟢 低优先级（0-3分）

详细使用说明请查看：[document/webui-usage.md](document/webui-usage.md)

## 📁 项目结构

```
ADReviewer/
├── src/adreviewer/          # 源代码
│   ├── cli.py              # CLI入口
│   ├── commands/           # 命令实现
│   │   ├── collect.py      # Confluence收集命令
│   │   ├── rule.py         # 规则管理命令
│   │   ├── check.py        # 文档审核命令
│   │   └── serve.py        # Web UI启动命令
│   ├── clients/            # 外部服务客户端
│   │   └── gemini_client.py  # Gemini AI客户端
│   ├── core/               # 核心业务逻辑
│   │   ├── pdf_parser.py   # PDF解析和坐标提取
│   │   └── reviewer.py     # PDF审核和坐标匹配
│   ├── models/             # 数据模型
│   │   └── review.py       # 审核结果数据模型
│   ├── utils/              # 工具函数
│   └── prompts/            # LLM提示模板
│       ├── rule_prompts.py # 规则生成提示
│       └── review_prompts.py # 文档审核提示
├── web/                     # Web UI
│   ├── app.py              # FastAPI应用
│   ├── static/             # 静态资源
│   │   ├── css/style.css   # 自定义样式
│   │   └── js/pdf-viewer.js # PDF查看器逻辑
│   └── templates/          # HTML模板
│       └── index.html      # 主页面
├── data/                   # 数据目录
│   ├── rules/              # 审核规则
│   │   ├── common/         # 通用规则
│   │   └── custom/         # 自定义规则
│   ├── pages/              # 收集的Confluence页面
│   └── reviews/            # 审核结果和上传的PDF
├── document/               # 文档
│   ├── plan.md            # 项目设计文档
│   ├── web-ui-design.md   # Web UI设计文档
│   └── webui-usage.md     # Web UI使用指南
├── tests/                  # 测试
├── requirements.txt        # 依赖列表
└── pyproject.toml         # 项目配置
```

## 🛠️ 技术栈

### 核心技术
- **Python**: >= 3.9
- **Typer**: CLI框架
- **Rich**: 终端美化
- **Pydantic**: 数据验证
- **Google Cloud AI Platform**: Gemini API (Vertex AI)

### PDF处理
- **PyMuPDF (fitz)**: PDF解析和坐标提取
- **Pillow**: 图像处理和可视化

### Web UI
- **FastAPI**: 现代异步Web框架
- **Uvicorn**: ASGI服务器
- **Jinja2**: 模板引擎
- **PDF.js**: Mozilla的PDF渲染库
- **Tailwind CSS**: 实用优先的CSS框架

### Confluence集成（可选）
- **MCP (Model Context Protocol)**: Atlassian MCP服务器
- **atlassian-python-api**: Confluence API客户端

## 🧪 开发

### 运行测试

```bash
pytest
```

### 代码格式化

```bash
black src/
ruff check src/
```

### 类型检查

```bash
mypy src/
```

## 📊 使用示例

### 示例1: 审核技术文档

```bash
# 1. 从技术文档的Confluence页面收集评论
adreviewer collect "https://wiki.example.com/display/TECH/API+Design+Guide"

# 2. 生成审核规则
adreviewer rule generate data/pages

# 3. 审核API设计文档PDF
adreviewer check pdf api_design_v2.pdf --visualize

# 4. 在Web UI中查看结果
adreviewer serve
```

### 示例2: 仅使用现有规则审核

如果已经有规则文件，可以直接审核PDF：

```bash
# 审核PDF并生成可视化
adreviewer check pdf report.pdf --visualize --output review.json

# 查看结果
cat review.json | jq '.issues[] | {page, line, issue_description, score}'
```

### 示例3: 批量审核多个PDF

```bash
#!/bin/bash
for pdf in *.pdf; do
    echo "Reviewing $pdf..."
    adreviewer check pdf "$pdf" --output "review_${pdf%.pdf}.json"
done

# 启动Web UI查看所有结果
adreviewer serve
```

## 🎯 核心特性详解

### 精确坐标定位

ADReviewer 使用 PyMuPDF 提取PDF文本块的精确坐标（bbox），结合Gemini AI识别的问题位置，实现：

1. **两阶段坐标匹配**：
   - 方法1: 使用Gemini返回的页码+行号直接查找
   - 方法2: 文本搜索回退（当精确匹配失败时）

2. **坐标格式**：`[x0, y0, x1, y1]`
   - PDF坐标系：左下角为原点，Y轴向上
   - 单位：点（1点 = 1/72英寸）

3. **Web UI可视化**：
   - 自动转换PDF坐标到Canvas坐标
   - 使用SVG绘制半透明矩形高亮
   - 支持点击高亮区域查看问题详情

### 优先级评分系统

每个问题都有0-10分的紧急程度评分：
- **8-10分（高）**：严重错误，需立即修复
- **4-7分（中）**：中等问题，建议尽快修复
- **0-3分（低）**：轻微问题，可延后修复

## 🤝 贡献

欢迎贡献！请提交Issue或Pull Request。

### 贡献指南

1. Fork本仓库
2. 创建功能分支 (`git checkout -b feature/amazing-feature`)
3. 提交更改 (`git commit -m 'Add some amazing feature'`)
4. 推送到分支 (`git push origin feature/amazing-feature`)
5. 开启Pull Request

## 📄 许可证

MIT License

## 🔗 相关资源

- [Gemini API 文档](https://cloud.google.com/vertex-ai/docs/generative-ai/model-reference/gemini)
- [PyMuPDF 文档](https://pymupdf.readthedocs.io/)
- [FastAPI 文档](https://fastapi.tiangolo.com/)
- [PDF.js 文档](https://mozilla.github.io/pdf.js/)

## 📞 支持

如有问题或建议，请提交Issue或联系维护者。
