# ADReviewer Web UI 使用指南

## 概述

ADReviewer Web UI 提供了一个直观的网页界面来查看PDF审核结果，并通过可视化高亮显示问题区域。

## 功能特性

- **PDF上传与审核**：通过拖拽或点击上传PDF文件，自动进行AI审核
- **历史记录管理**：查看所有历史审核记录，快速切换不同文档
- **PDF可视化查看**：使用PDF.js在浏览器中直接渲染PDF
- **问题高亮显示**：使用SVG overlay在PDF上精确高亮问题区域
- **问题详情侧边栏**：显示所有问题的详细信息，按优先级分类
- **交互式导航**：点击问题卡片自动跳转到对应页面并高亮

## 启动Web UI

### 1. 确保依赖已安装

```bash
pip install -r requirements.txt
```

### 2. 启动服务器

```bash
# 基本启动
adreviewer serve

# 指定端口和主机
adreviewer serve --host 0.0.0.0 --port 8080

# 开发模式（自动重载）
adreviewer serve --reload
```

### 3. 访问界面

打开浏览器访问：http://127.0.0.1:8000

## 使用流程

### 方式一：上传新PDF进行审核

1. 在左侧面板点击"上传PDF文档"区域
2. 选择PDF文件或直接拖拽文件到上传区域
3. 等待审核完成（会显示加载动画）
4. 审核完成后自动显示结果

### 方式二：查看历史审核记录

1. 在左侧"历史审核记录"列表中点击任意记录
2. 右侧会显示该审核的完整结果
3. 可以浏览PDF页面和查看问题详情

## 界面说明

### 左侧面板

- **上传区域**：拖拽或点击上传PDF文件
- **历史记录列表**：显示所有审核记录，包含：
  - 文件名
  - 审核时间
  - 页数和问题数量

### 右侧主区域

#### 顶部信息栏
- PDF文件名
- 审核时间
- 总页数
- 总问题数

#### PDF查看器
- **翻页控制**：上一页/下一页按钮
- **页码显示**：当前页/总页数
- **PDF画布**：显示PDF内容
- **高亮层**：红色半透明矩形标记问题位置

#### 问题列表侧边栏
- **问题卡片**：每个问题显示为一个卡片，包含：
  - 规则名称
  - 紧急程度分数（带颜色标识）
    - 红色：高优先级（8-10分）
    - 黄色：中优先级（4-7分）
    - 绿色：低优先级（0-3分）
  - 位置信息（页码、行号）
  - 问题内容摘录
  - 问题描述

## 交互功能

### 点击问题卡片
- 自动跳转到问题所在页面
- 高亮显示该问题（蓝色边框）
- 问题卡片显示为激活状态

### 点击PDF上的高亮区域
- 反向高亮对应的问题卡片
- 显示问题详情

### 翻页
- 使用翻页按钮浏览不同页面
- 每页自动显示该页的所有问题高亮

## API端点

Web UI提供以下REST API端点：

### GET /
主页面HTML

### POST /api/upload
上传PDF文件并进行审核

**请求**：multipart/form-data，包含PDF文件

**响应**：
```json
{
  "review_id": "20231230_120000_document",
  "filename": "document.pdf",
  "total_issues": 10,
  "message": "Review completed successfully"
}
```

### GET /api/reviews
列出所有审核记录

**响应**：
```json
[
  {
    "review_id": "20231230_120000_document",
    "filename": "document.pdf",
    "reviewed_at": "2023-12-30T12:00:00",
    "total_issues": 10,
    "total_pages": 5
  }
]
```

### GET /api/reviews/{review_id}
获取特定审核结果详情

**响应**：完整的审核结果JSON（与check pdf命令输出相同）

### GET /api/reviews/{review_id}/pdf
获取审核对应的PDF文件

**响应**：PDF文件（application/pdf）

## 技术架构

### 后端
- **FastAPI**：现代Python Web框架
- **Uvicorn**：ASGI服务器
- **Jinja2**：模板引擎

### 前端
- **Vanilla JavaScript**：无框架，轻量级
- **PDF.js**：Mozilla的PDF渲染库
- **Tailwind CSS**：实用优先的CSS框架
- **SVG Overlay**：使用SVG绘制精确的高亮矩形

### 坐标系统
- PDF坐标：左下角为原点(0,0)，Y轴向上
- Canvas坐标：左上角为原点(0,0)，Y轴向下
- 转换公式：`canvas_y = viewport_height - pdf_y`

## 文件组织

```
data/
└── reviews/
    ├── uploads/               # 上传的PDF文件
    │   └── {timestamp}_{filename}.pdf
    └── review_{review_id}.json  # 审核结果JSON

web/
├── app.py                     # FastAPI应用主文件
├── static/
│   ├── css/
│   │   └── style.css          # 自定义样式
│   └── js/
│       └── pdf-viewer.js      # PDF查看器逻辑
└── templates/
    └── index.html             # 主页面模板
```

## 故障排查

### 服务器无法启动
- 检查端口是否被占用：`lsof -i :8000`
- 检查是否安装了所有依赖：`pip install -r requirements.txt`

### PDF无法显示
- 检查浏览器控制台是否有错误
- 确认PDF文件在uploads目录中
- 检查review_id是否正确

### 高亮位置不准确
- 确认PDF解析时bbox坐标正确提取
- 检查坐标系转换逻辑
- 验证pageScale缩放因子

### 上传失败
- 确认文件格式为PDF
- 检查Gemini API配置正确
- 查看服务器日志获取详细错误信息

## 开发建议

### 启用开发模式
```bash
adreviewer serve --reload
```
修改代码后会自动重载服务器。

### 查看日志
服务器日志会显示所有请求和错误信息，便于调试。

### 自定义样式
编辑 `web/static/css/style.css` 修改界面样式。

### 修改前端逻辑
编辑 `web/static/js/pdf-viewer.js` 修改PDF查看器行为。

## 未来改进方向

- [ ] 支持批量上传和审核
- [ ] 添加审核结果导出（PDF标注版）
- [ ] 支持问题筛选和搜索
- [ ] 添加审核规则配置界面
- [ ] 支持多用户和权限管理
- [ ] 添加审核统计和报表功能
