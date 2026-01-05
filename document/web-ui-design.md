# ADReviewer Web UI 设计文档

## 项目概述

ADReviewer Web UI 是一个独立的 Web 应用，用于可视化查看 PDF 审核结果。用户可以上传审核结果 JSON 文件和对应的 PDF 文件，在浏览器中查看 PDF 并高亮显示所有问题位置。

## 核心功能

### 1. 审核结果查看器
- 加载 CLI 生成的审核结果 JSON 文件
- 加载对应的 PDF 文件
- 在 PDF 上精确高亮标注所有问题位置（基于文字坐标）
- 显示问题列表，点击可跳转到对应位置
- 按紧急程度（score）分组展示问题

### 2. 交互功能
- PDF 页面导航（上一页/下一页，跳转到指定页）
- 缩放控制（放大/缩小，适应页面）
- 侧边栏问题列表（可折叠，按 score 分类）
- 高亮颜色区分（高/中/低优先级使用不同颜色）
- 点击高亮区域显示问题详情弹窗

## 技术架构

### 技术栈选择

#### 后端：FastAPI
**选择理由**：
- 轻量级，易于集成到现有 Python 项目
- 自动生成 OpenAPI 文档
- 异步支持，性能优秀
- 与 Pydantic 无缝集成（已用于数据模型）

#### 前端：HTML + Vanilla JavaScript + PDF.js
**选择理由**：
- **PDF.js**: Mozilla 官方 PDF 渲染库，支持文字层提取
- **Vanilla JS**: 避免额外构建工具，快速开发
- **Tailwind CSS (CDN)**: 简单的样式框架，无需构建

#### PDF 高亮方案：Canvas + SVG Overlay
- 使用 PDF.js 渲染 PDF 到 Canvas
- 使用 SVG overlay 绘制半透明矩形高亮
- 根据审核结果中的坐标信息（bbox）定位高亮区域

### 项目结构

```
ADReviewer/
├── src/adreviewer/
│   ├── web/                          # Web 应用模块 ⭐新增
│   │   ├── __init__.py
│   │   ├── app.py                    # FastAPI 应用主入口
│   │   ├── api/                      # API 路由
│   │   │   ├── __init__.py
│   │   │   ├── reviews.py            # 审核结果相关 API
│   │   │   └── files.py              # 文件上传/访问 API
│   │   ├── static/                   # 静态资源
│   │   │   ├── css/
│   │   │   │   └── styles.css
│   │   │   ├── js/
│   │   │   │   ├── pdf-viewer.js     # PDF 渲染和高亮逻辑
│   │   │   │   ├── issue-panel.js    # 问题列表面板
│   │   │   │   └── main.js           # 主应用逻辑
│   │   │   └── lib/
│   │   │       └── pdf.js            # PDF.js 库（或 CDN 引用）
│   │   └── templates/                # HTML 模板
│   │       └── index.html            # 主页面
│   ├── core/
│   │   ├── pdf_parser.py             # 需要增强：提取文字坐标 ⭐修改
│   │   └── ...
│   ├── models/
│   │   ├── review.py                 # 需要增强：添加 bbox 字段 ⭐修改
│   │   └── ...
│   └── ...
├── data/
│   ├── uploads/                      # 用户上传的文件 ⭐新增
│   │   ├── pdfs/
│   │   └── reviews/
│   └── ...
└── ...
```

## 核心实现细节

### 1. PDF 坐标提取（pdf_parser.py 增强）

**关键修改**：使用 PyMuPDF 的 `get_text("dict")` 提取文字块的坐标信息。

```python
import fitz  # PyMuPDF
from typing import List, Dict, Tuple

class PDFParser:
    """PDF文档解析器，提取文本内容和坐标信息"""

    def parse_with_coordinates(self) -> Dict:
        """
        解析PDF，返回带坐标的结构化数据

        返回格式：
        {
            "filename": "document.pdf",
            "total_pages": 10,
            "pages": [
                {
                    "page_num": 1,
                    "width": 612.0,      # 页面宽度（点）
                    "height": 792.0,     # 页面高度（点）
                    "text_blocks": [
                        {
                            "text": "文本内容",
                            "bbox": [x0, y0, x1, y1],  # 矩形坐标（左下右上）
                            "line_num": 1
                        },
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

            # 获取页面尺寸
            page_rect = page.rect

            # 提取文字块及其坐标
            text_dict = page.get_text("dict")
            text_blocks = []
            line_counter = 1

            for block in text_dict["blocks"]:
                if block["type"] == 0:  # 文本块（非图片）
                    for line in block["lines"]:
                        # 提取行文本
                        line_text = ""
                        for span in line["spans"]:
                            line_text += span["text"]

                        if line_text.strip():
                            text_blocks.append({
                                "text": line_text.strip(),
                                "bbox": line["bbox"],  # [x0, y0, x1, y1]
                                "line_num": line_counter
                            })
                            line_counter += 1

            page_data = {
                "page_num": page_num + 1,
                "width": page_rect.width,
                "height": page_rect.height,
                "text_blocks": text_blocks
            }
            result["pages"].append(page_data)

        return result

    def find_text_coordinates(self, page_num: int, search_text: str) -> List[Tuple[float, float, float, float]]:
        """
        在指定页面搜索文本，返回所有匹配的坐标

        Args:
            page_num: 页码（从1开始）
            search_text: 要搜索的文本

        Returns:
            坐标列表，每个坐标为 (x0, y0, x1, y1) 元组
        """
        page = self.doc[page_num - 1]
        text_instances = page.search_for(search_text)
        return [tuple(rect) for rect in text_instances]
```

### 2. Review 数据模型增强（models/review.py）

**关键修改**：在 `Issue` 模型中添加 `bbox` 字段。

```python
from typing import Optional, List

class Issue(BaseModel):
    rule_id: str
    rule_name: str
    page: int                        # PDF页码（从1开始）
    line: int                        # 行号（从1开始）
    object_content: str              # 问题文本片段
    issue_description: str           # 问题描述
    suggested_modification: str      # 建议修改
    score: int                       # 紧急程度 0-10

    # 坐标信息（用于高亮）⭐新增
    bbox: Optional[List[float]] = None  # [x0, y0, x1, y1] 矩形坐标

    # 备用定位方案（如果坐标提取失败）
    text_snippet: Optional[str] = None  # 用于文本搜索的片段

class ReviewResult(BaseModel):
    pdf_filename: str
    reviewed_at: datetime
    rules_applied: List[str]
    total_issues: int
    total_pages: int
    issues_by_score: Dict[str, int]
    issues: List[Issue]
    summary: Optional[str] = None

    # PDF 元数据（用于前端渲染）⭐新增
    pdf_metadata: Optional[Dict[str, Any]] = None  # 包含页面尺寸等信息
```

### 3. FastAPI 后端实现（web/app.py）

```python
from fastapi import FastAPI, UploadFile, File, HTTPException
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse, JSONResponse
from pathlib import Path
import json
import shutil
from typing import Optional

from ..models.review import ReviewResult
from ..utils.config import get_config

app = FastAPI(
    title="ADReviewer Web UI",
    description="PDF审核结果可视化查看器",
    version="0.1.0"
)

config = get_config()
UPLOAD_DIR = config.data_dir / "uploads"
UPLOAD_DIR.mkdir(parents=True, exist_ok=True)

# 挂载静态文件
app.mount("/static", StaticFiles(directory="src/adreviewer/web/static"), name="static")

@app.get("/")
async def index():
    """返回主页面"""
    return FileResponse("src/adreviewer/web/templates/index.html")

@app.post("/api/upload/review")
async def upload_review(file: UploadFile = File(...)):
    """上传审核结果 JSON 文件"""
    if not file.filename.endswith(".json"):
        raise HTTPException(400, "只支持 JSON 文件")

    # 保存文件
    file_path = UPLOAD_DIR / "reviews" / file.filename
    file_path.parent.mkdir(parents=True, exist_ok=True)

    with file_path.open("wb") as buffer:
        shutil.copyfileobj(file.file, buffer)

    # 验证 JSON 格式
    try:
        with file_path.open("r", encoding="utf-8") as f:
            data = json.load(f)
            review = ReviewResult.model_validate(data)
    except Exception as e:
        file_path.unlink()  # 删除无效文件
        raise HTTPException(400, f"无效的审核结果文件: {str(e)}")

    return {"filename": file.filename, "pdf_filename": review.pdf_filename}

@app.post("/api/upload/pdf")
async def upload_pdf(file: UploadFile = File(...)):
    """上传 PDF 文件"""
    if not file.filename.endswith(".pdf"):
        raise HTTPException(400, "只支持 PDF 文件")

    # 保存文件
    file_path = UPLOAD_DIR / "pdfs" / file.filename
    file_path.parent.mkdir(parents=True, exist_ok=True)

    with file_path.open("wb") as buffer:
        shutil.copyfileobj(file.file, buffer)

    return {"filename": file.filename, "size": file_path.stat().st_size}

@app.get("/api/review/{filename}")
async def get_review(filename: str):
    """获取审核结果"""
    file_path = UPLOAD_DIR / "reviews" / filename
    if not file_path.exists():
        raise HTTPException(404, "审核结果文件不存在")

    with file_path.open("r", encoding="utf-8") as f:
        data = json.load(f)

    return JSONResponse(content=data)

@app.get("/api/pdf/{filename}")
async def get_pdf(filename: str):
    """获取 PDF 文件"""
    file_path = UPLOAD_DIR / "pdfs" / filename
    if not file_path.exists():
        raise HTTPException(404, "PDF 文件不存在")

    return FileResponse(
        file_path,
        media_type="application/pdf",
        filename=filename
    )

@app.get("/api/reviews")
async def list_reviews():
    """列出所有审核结果"""
    reviews_dir = UPLOAD_DIR / "reviews"
    if not reviews_dir.exists():
        return {"reviews": []}

    reviews = []
    for file_path in reviews_dir.glob("*.json"):
        try:
            with file_path.open("r", encoding="utf-8") as f:
                data = json.load(f)
                reviews.append({
                    "filename": file_path.name,
                    "pdf_filename": data.get("pdf_filename"),
                    "reviewed_at": data.get("reviewed_at"),
                    "total_issues": data.get("total_issues", 0)
                })
        except:
            continue

    return {"reviews": sorted(reviews, key=lambda x: x["reviewed_at"], reverse=True)}
```

### 4. 前端实现（static/js/pdf-viewer.js）

```javascript
// PDF 渲染和高亮核心逻辑

class PDFViewer {
    constructor(containerId, overlayId) {
        this.container = document.getElementById(containerId);
        this.overlay = document.getElementById(overlayId);
        this.pdfDoc = null;
        this.pageNum = 1;
        this.scale = 1.0;
        this.issues = [];
    }

    async loadPDF(url) {
        const pdfjsLib = window['pdfjs-dist/build/pdf'];
        pdfjsLib.GlobalWorkerOptions.workerSrc =
            'https://cdnjs.cloudflare.com/ajax/libs/pdf.js/3.11.174/pdf.worker.min.js';

        this.pdfDoc = await pdfjsLib.getDocument(url).promise;
        await this.renderPage(this.pageNum);
    }

    async renderPage(num) {
        const page = await this.pdfDoc.getPage(num);
        const viewport = page.getViewport({ scale: this.scale });

        // 渲染 PDF 到 Canvas
        const canvas = document.createElement('canvas');
        const context = canvas.getContext('2d');
        canvas.width = viewport.width;
        canvas.height = viewport.height;

        await page.render({
            canvasContext: context,
            viewport: viewport
        }).promise;

        this.container.innerHTML = '';
        this.container.appendChild(canvas);

        // 渲染高亮
        this.renderHighlights(num, viewport);
    }

    renderHighlights(pageNum, viewport) {
        // 清空之前的高亮
        this.overlay.innerHTML = '';

        // 创建 SVG
        const svg = document.createElementNS('http://www.w3.org/2000/svg', 'svg');
        svg.setAttribute('width', viewport.width);
        svg.setAttribute('height', viewport.height);
        svg.style.position = 'absolute';
        svg.style.top = '0';
        svg.style.left = '0';
        svg.style.pointerEvents = 'none';

        // 渲染当前页的问题高亮
        const pageIssues = this.issues.filter(issue => issue.page === pageNum);

        pageIssues.forEach((issue, index) => {
            if (!issue.bbox) return;

            const [x0, y0, x1, y1] = issue.bbox;

            // PDF 坐标系转换到 Canvas 坐标系
            const rect = viewport.convertToViewportRectangle([x0, y0, x1, y1]);

            // 创建矩形高亮
            const highlight = document.createElementNS('http://www.w3.org/2000/svg', 'rect');
            highlight.setAttribute('x', Math.min(rect[0], rect[2]));
            highlight.setAttribute('y', Math.min(rect[1], rect[3]));
            highlight.setAttribute('width', Math.abs(rect[2] - rect[0]));
            highlight.setAttribute('height', Math.abs(rect[3] - rect[1]));

            // 根据 score 设置颜色
            const color = this.getScoreColor(issue.score);
            highlight.setAttribute('fill', color);
            highlight.setAttribute('opacity', '0.3');
            highlight.setAttribute('stroke', color);
            highlight.setAttribute('stroke-width', '2');

            // 点击事件
            highlight.style.pointerEvents = 'auto';
            highlight.style.cursor = 'pointer';
            highlight.onclick = () => this.showIssueDetails(issue);

            svg.appendChild(highlight);
        });

        this.overlay.appendChild(svg);
    }

    getScoreColor(score) {
        if (score >= 8) return '#ef4444';  // 红色 - 高优先级
        if (score >= 4) return '#f97316';  // 橙色 - 中优先级
        return '#eab308';                   // 黄色 - 低优先级
    }

    showIssueDetails(issue) {
        // 显示问题详情弹窗
        const modal = document.getElementById('issue-modal');
        document.getElementById('modal-rule-name').textContent = issue.rule_name;
        document.getElementById('modal-content').textContent = issue.object_content;
        document.getElementById('modal-description').textContent = issue.issue_description;
        document.getElementById('modal-suggestion').textContent = issue.suggested_modification;
        document.getElementById('modal-score').textContent = issue.score;

        modal.classList.remove('hidden');
    }

    loadIssues(reviewData) {
        this.issues = reviewData.issues;
    }

    nextPage() {
        if (this.pageNum >= this.pdfDoc.numPages) return;
        this.pageNum++;
        this.renderPage(this.pageNum);
    }

    prevPage() {
        if (this.pageNum <= 1) return;
        this.pageNum--;
        this.renderPage(this.pageNum);
    }

    zoomIn() {
        this.scale *= 1.2;
        this.renderPage(this.pageNum);
    }

    zoomOut() {
        this.scale /= 1.2;
        this.renderPage(this.pageNum);
    }

    goToPage(pageNum) {
        if (pageNum < 1 || pageNum > this.pdfDoc.numPages) return;
        this.pageNum = pageNum;
        this.renderPage(this.pageNum);
    }
}
```

### 5. 前端主页面（templates/index.html）

```html
<!DOCTYPE html>
<html lang="zh-CN">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>ADReviewer - PDF 审核结果查看器</title>
    <script src="https://cdn.tailwindcss.com"></script>
    <script src="https://cdnjs.cloudflare.com/ajax/libs/pdf.js/3.11.174/pdf.min.js"></script>
</head>
<body class="bg-gray-100">
    <div class="flex h-screen">
        <!-- 侧边栏：问题列表 -->
        <div class="w-80 bg-white border-r border-gray-200 overflow-y-auto">
            <div class="p-4 border-b border-gray-200">
                <h1 class="text-xl font-bold text-gray-800">审核结果</h1>
                <div class="mt-4">
                    <label class="block text-sm font-medium text-gray-700 mb-2">
                        上传审核结果 (JSON)
                    </label>
                    <input type="file" id="review-upload" accept=".json"
                           class="block w-full text-sm text-gray-500 file:mr-4 file:py-2 file:px-4 file:rounded-md file:border-0 file:text-sm file:font-semibold file:bg-blue-50 file:text-blue-700 hover:file:bg-blue-100">
                </div>
                <div class="mt-4">
                    <label class="block text-sm font-medium text-gray-700 mb-2">
                        上传 PDF 文件
                    </label>
                    <input type="file" id="pdf-upload" accept=".pdf"
                           class="block w-full text-sm text-gray-500 file:mr-4 file:py-2 file:px-4 file:rounded-md file:border-0 file:text-sm file:font-semibold file:bg-blue-50 file:text-blue-700 hover:file:bg-blue-100">
                </div>
            </div>

            <!-- 问题统计 -->
            <div id="issue-stats" class="p-4 bg-gray-50 hidden">
                <div class="grid grid-cols-3 gap-2 text-center">
                    <div class="bg-red-100 p-2 rounded">
                        <div class="text-2xl font-bold text-red-600" id="high-count">0</div>
                        <div class="text-xs text-red-600">高优先级</div>
                    </div>
                    <div class="bg-orange-100 p-2 rounded">
                        <div class="text-2xl font-bold text-orange-600" id="medium-count">0</div>
                        <div class="text-xs text-orange-600">中优先级</div>
                    </div>
                    <div class="bg-yellow-100 p-2 rounded">
                        <div class="text-2xl font-bold text-yellow-600" id="low-count">0</div>
                        <div class="text-xs text-yellow-600">低优先级</div>
                    </div>
                </div>
            </div>

            <!-- 问题列表 -->
            <div id="issue-list" class="p-4">
                <!-- 动态生成 -->
            </div>
        </div>

        <!-- 主区域：PDF 查看器 -->
        <div class="flex-1 flex flex-col">
            <!-- 工具栏 -->
            <div class="bg-white border-b border-gray-200 p-4 flex items-center justify-between">
                <div class="flex items-center space-x-2">
                    <button id="prev-page" class="px-3 py-1 bg-gray-200 rounded hover:bg-gray-300">
                        &larr; 上一页
                    </button>
                    <span id="page-info" class="text-sm text-gray-600">页 1 / 1</span>
                    <button id="next-page" class="px-3 py-1 bg-gray-200 rounded hover:bg-gray-300">
                        下一页 &rarr;
                    </button>
                </div>

                <div class="flex items-center space-x-2">
                    <button id="zoom-out" class="px-3 py-1 bg-gray-200 rounded hover:bg-gray-300">
                        -
                    </button>
                    <span id="zoom-level" class="text-sm text-gray-600 w-12 text-center">100%</span>
                    <button id="zoom-in" class="px-3 py-1 bg-gray-200 rounded hover:bg-gray-300">
                        +
                    </button>
                </div>
            </div>

            <!-- PDF 渲染区域 -->
            <div class="flex-1 bg-gray-50 overflow-auto p-8">
                <div class="relative inline-block">
                    <div id="pdf-container" class="bg-white shadow-lg"></div>
                    <div id="highlight-overlay" class="absolute top-0 left-0"></div>
                </div>
            </div>
        </div>
    </div>

    <!-- 问题详情弹窗 -->
    <div id="issue-modal" class="hidden fixed inset-0 bg-black bg-opacity-50 flex items-center justify-center z-50">
        <div class="bg-white rounded-lg p-6 max-w-2xl w-full mx-4">
            <h2 class="text-xl font-bold mb-4" id="modal-rule-name"></h2>
            <div class="space-y-3">
                <div>
                    <span class="font-semibold">问题内容：</span>
                    <p class="text-gray-700 mt-1" id="modal-content"></p>
                </div>
                <div>
                    <span class="font-semibold">问题描述：</span>
                    <p class="text-gray-700 mt-1" id="modal-description"></p>
                </div>
                <div>
                    <span class="font-semibold">修改建议：</span>
                    <p class="text-gray-700 mt-1" id="modal-suggestion"></p>
                </div>
                <div>
                    <span class="font-semibold">紧急程度：</span>
                    <span class="font-bold text-lg" id="modal-score"></span> / 10
                </div>
            </div>
            <button onclick="document.getElementById('issue-modal').classList.add('hidden')"
                    class="mt-6 px-4 py-2 bg-blue-600 text-white rounded hover:bg-blue-700">
                关闭
            </button>
        </div>
    </div>

    <script src="/static/js/pdf-viewer.js"></script>
    <script src="/static/js/main.js"></script>
</body>
</html>
```

## CLI 集成

### 启动 Web 服务器命令

在 `commands/` 下创建 `serve.py`：

```bash
# 启动 Web UI
adreviewer serve [--host 0.0.0.0] [--port 8000]

# 示例
adreviewer serve --port 3000
```

实现：
```python
import typer
import uvicorn
from rich.console import Console

app = typer.Typer(help="Start Web UI server")
console = Console()

@app.command()
def serve(
    host: str = typer.Option("127.0.0.1", help="服务器主机地址"),
    port: int = typer.Option(8000, help="服务器端口"),
    reload: bool = typer.Option(False, help="开发模式（自动重载）"),
):
    """启动 Web UI 服务器"""
    console.print(f"[green]Starting ADReviewer Web UI...[/green]")
    console.print(f"[blue]Server: http://{host}:{port}[/blue]")

    uvicorn.run(
        "adreviewer.web.app:app",
        host=host,
        port=port,
        reload=reload
    )
```

## 数据流设计

```
CLI 审核流程:
PDF文件 → PDFParser (提取文本+坐标) → Gemini审核 → ReviewResult JSON
                                                        ↓
                                                    包含 bbox 坐标

Web UI 查看流程:
用户上传 ReviewResult JSON + PDF文件
        ↓
FastAPI 后端存储文件
        ↓
前端加载 JSON 和 PDF
        ↓
PDF.js 渲染 PDF 到 Canvas
        ↓
根据 bbox 坐标在 SVG overlay 绘制高亮
        ↓
用户点击高亮区域 → 显示问题详情
```

## 实施步骤

### Phase 1: 数据模型和解析器增强
1. 修改 `models/review.py`，添加 `bbox` 和 `pdf_metadata` 字段
2. 修改 `core/pdf_parser.py`，实现 `parse_with_coordinates()` 方法
3. 更新审核流程，在生成 `Issue` 时填充 `bbox` 信息

### Phase 2: FastAPI 后端实现
1. 创建 `web/` 目录结构
2. 实现 `web/app.py` - 主应用和路由
3. 实现文件上传和管理 API
4. 测试 API 端点

### Phase 3: 前端实现
1. 创建 `templates/index.html` - 主页面
2. 实现 `static/js/pdf-viewer.js` - PDF 渲染和高亮
3. 实现 `static/js/main.js` - 主应用逻辑
4. 实现问题列表面板和交互

### Phase 4: CLI 集成
1. 创建 `commands/serve.py` - Web 服务器启动命令
2. 在 `cli.py` 中注册 `serve` 命令
3. 添加依赖：`uvicorn`、`python-multipart`

### Phase 5: 测试和优化
1. 端到端测试（上传 → 查看 → 交互）
2. 性能优化（大文件处理）
3. UI/UX 改进
4. 错误处理和用户提示

## 依赖清单

新增依赖：
```txt
# Web 框架
fastapi>=0.109.0
uvicorn[standard]>=0.27.0
python-multipart>=0.0.6  # 文件上传支持
```

前端库（通过 CDN）：
- PDF.js: https://cdnjs.cloudflare.com/ajax/libs/pdf.js/3.11.174/
- Tailwind CSS: https://cdn.tailwindcss.com

## 关键设计决策

### 1. 为什么使用坐标高亮而非文本搜索？
- **精确性**: 坐标定位最准确，即使文本重复也能精确标注
- **性能**: 直接使用坐标绘制，无需每次搜索文本
- **可靠性**: 不受 PDF 文本提取顺序影响

### 2. 为什么选择 SVG Overlay 而非 Canvas 绘制？
- **交互性**: SVG 元素可以直接绑定点击事件
- **分层**: 不影响原始 PDF 渲染
- **清晰度**: 矢量图形，缩放不失真

### 3. 为什么使用 Vanilla JavaScript？
- **轻量级**: 无需构建工具和打包
- **快速开发**: 功能相对简单，不需要复杂状态管理
- **易维护**: 代码量少，易于理解和修改

### 4. 为什么独立部署而非集成到 CLI？
- **关注点分离**: Web UI 和 CLI 功能独立
- **灵活部署**: 可以部署到服务器供多人使用
- **易于扩展**: 未来可以添加更多 Web 功能（规则管理、批量审核等）

## 后续扩展方向

1. **编辑功能**: 在 Web UI 中修改、删除、添加问题标注
2. **导出功能**: 导出带标注的 PDF、生成审核报告
3. **规则管理**: Web 界面管理审核规则
4. **批量审核**: 在 Web UI 中上传 PDF 并触发审核
5. **用户系统**: 多用户支持，审核结果权限管理
6. **实时审核**: WebSocket 推送审核进度
7. **对比功能**: 对比不同版本的审核结果
8. **审核历史**: 记录和查看历史审核记录
