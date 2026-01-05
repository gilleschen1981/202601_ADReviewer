"""FastAPI Web应用 - PDF审核结果查看器"""
import json
from pathlib import Path
from typing import List, Optional
from datetime import datetime
import logging

from fastapi import FastAPI, UploadFile, File, HTTPException, Request
from fastapi.responses import HTMLResponse, FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
import uvicorn

import sys
from pathlib import Path

# 添加项目根目录到Python路径
project_root = Path(__file__).parent.parent
if str(project_root) not in sys.path:
    sys.path.insert(0, str(project_root))

from src.adreviewer.core.reviewer import PDFReviewer, load_rules_from_files
from src.adreviewer.clients.gemini_client import GeminiClient
from src.adreviewer.utils.config import get_config

logger = logging.getLogger(__name__)

# 初始化FastAPI应用
app = FastAPI(
    title="ADReviewer Web UI",
    description="PDF文档审核结果查看器",
    version="0.1.0"
)

# 配置静态文件和模板
BASE_DIR = Path(__file__).parent
app.mount("/static", StaticFiles(directory=str(BASE_DIR / "static")), name="static")
templates = Jinja2Templates(directory=str(BASE_DIR / "templates"))

# 获取配置
config = get_config()


@app.get("/", response_class=HTMLResponse)
async def index(request: Request):
    """主页面"""
    return templates.TemplateResponse("index.html", {"request": request})


@app.post("/api/upload")
async def upload_pdf(file: UploadFile = File(...)):
    """
    上传PDF文件并进行审核

    Returns:
        {
            "review_id": "20231230_120000_document",
            "filename": "document.pdf",
            "message": "Review completed"
        }
    """
    if not file.filename.endswith('.pdf'):
        raise HTTPException(status_code=400, detail="Only PDF files are allowed")

    # 保存上传的文件
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    upload_dir = config.reviews_dir / "uploads"
    upload_dir.mkdir(parents=True, exist_ok=True)

    pdf_path = upload_dir / f"{timestamp}_{file.filename}"

    try:
        # 写入文件
        content = await file.read()
        pdf_path.write_bytes(content)
        logger.info(f"Saved uploaded PDF: {pdf_path}")

        # 加载规则
        rules = load_rules_from_files(config.rules_dir)
        if not rules:
            raise HTTPException(status_code=500, detail="No rules found")

        # 初始化Gemini客户端并进行审核
        gemini_client = GeminiClient()
        reviewer = PDFReviewer(gemini_client)

        # 审核结果保存路径
        review_id = f"{timestamp}_{Path(file.filename).stem}"
        output_path = config.reviews_dir / f"review_{review_id}.json"

        # 执行审核
        result = reviewer.review_pdf(
            pdf_path=str(pdf_path),
            rules=rules,
            output_path=str(output_path)
        )

        logger.info(f"Review completed: {output_path}")

        return JSONResponse({
            "review_id": review_id,
            "filename": file.filename,
            "total_issues": result.total_issues,
            "message": "Review completed successfully"
        })

    except Exception as e:
        logger.error(f"Failed to process PDF: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/reviews")
async def list_reviews():
    """
    列出所有审核记录

    Returns:
        [
            {
                "review_id": "20231230_120000_document",
                "filename": "document.pdf",
                "reviewed_at": "2023-12-30T12:00:00",
                "total_issues": 10,
                "total_pages": 5
            }
        ]
    """
    reviews = []

    try:
        for review_file in config.reviews_dir.glob("review_*.json"):
            try:
                with review_file.open('r', encoding='utf-8') as f:
                    data = json.load(f)

                reviews.append({
                    "review_id": review_file.stem.replace("review_", ""),
                    "filename": data.get("pdf_filename", "Unknown"),
                    "reviewed_at": data.get("reviewed_at", ""),
                    "total_issues": data.get("total_issues", 0),
                    "total_pages": data.get("total_pages", 0)
                })
            except Exception as e:
                logger.warning(f"Failed to load review file {review_file}: {e}")
                continue

        # 按时间倒序排序
        reviews.sort(key=lambda x: x['reviewed_at'], reverse=True)

        return JSONResponse(reviews)

    except Exception as e:
        logger.error(f"Failed to list reviews: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/reviews/{review_id}")
async def get_review(review_id: str):
    """
    获取特定审核结果的详细信息

    Returns:
        {
            "pdf_filename": "document.pdf",
            "reviewed_at": "2023-12-30T12:00:00",
            "total_issues": 10,
            "total_pages": 5,
            "issues": [...],
            "summary": "...",
            "pdf_metadata": {...}
        }
    """
    review_path = config.reviews_dir / f"review_{review_id}.json"

    if not review_path.exists():
        raise HTTPException(status_code=404, detail="Review not found")

    try:
        with review_path.open('r', encoding='utf-8') as f:
            data = json.load(f)
        return JSONResponse(data)
    except Exception as e:
        logger.error(f"Failed to load review {review_id}: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/reviews/{review_id}/pdf")
async def get_pdf(review_id: str):
    """
    获取审核对应的PDF文件
    """
    # 首先从review JSON文件中获取原始PDF路径
    review_path = config.reviews_dir / f"review_{review_id}.json"

    if not review_path.exists():
        raise HTTPException(status_code=404, detail="Review not found")

    try:
        with review_path.open('r', encoding='utf-8') as f:
            review_data = json.load(f)

        # 尝试从review数据中获取PDF路径
        pdf_path_str = review_data.get("pdf_path")
        if pdf_path_str:
            pdf_path = Path(pdf_path_str)
            if pdf_path.exists():
                logger.info(f"Found PDF from saved path: {pdf_path}")
                return FileResponse(pdf_path, media_type="application/pdf")

        # 如果没有路径或文件不存在，尝试从uploads目录查找
        upload_dir = config.reviews_dir / "uploads"
        pdf_filename = review_data.get("pdf_filename", "")

        # 尝试多种方式查找PDF文件
        pdf_files = []

        # 方法1：从 review_id 中提取时间戳，然后查找 timestamp_pdf_filename 格式的文件
        import re
        timestamp_match = re.search(r'(\d{8}_\d{6})', review_id)
        if timestamp_match and pdf_filename:
            timestamp = timestamp_match.group(1)
            # 尝试匹配 timestamp_pdf_filename 格式
            pdf_files = list(upload_dir.glob(f"{timestamp}_{pdf_filename}"))
            if pdf_files:
                logger.info(f"Found PDF using timestamp+filename pattern: {pdf_files[0]}")

        # 方法2：直接使用 pdf_filename 查找（模糊匹配）
        if not pdf_files and pdf_filename:
            all_matches = list(upload_dir.glob(f"*{pdf_filename}"))
            # 如果找到多个匹配，尝试选择时间戳最接近的
            if all_matches:
                if timestamp_match and len(all_matches) > 1:
                    timestamp = timestamp_match.group(1)
                    # 优先选择包含相同时间戳的文件
                    for match in all_matches:
                        if timestamp in match.name:
                            pdf_files = [match]
                            logger.info(f"Found PDF using filename+timestamp match: {match}")
                            break
                if not pdf_files:
                    # 如果没有找到完全匹配的时间戳，使用最新的文件
                    pdf_files = [sorted(all_matches, key=lambda x: x.stat().st_mtime, reverse=True)[0]]
                    logger.info(f"Found PDF using filename pattern (latest): {pdf_files[0]}")

        # 方法3：使用完整的 review_id 作为前缀
        if not pdf_files:
            pdf_files = list(upload_dir.glob(f"{review_id}.pdf"))
            if pdf_files:
                logger.info(f"Found PDF using review_id: {pdf_files[0]}")

        if pdf_files:
            logger.info(f"Found PDF file: {pdf_files[0]}")
            return FileResponse(pdf_files[0], media_type="application/pdf")

        logger.error(f"PDF file not found for review {review_id}, pdf_filename: {pdf_filename}, upload_dir: {upload_dir}")
        raise HTTPException(status_code=404, detail=f"PDF file not found for review {review_id}")

    except json.JSONDecodeError:
        logger.error(f"Invalid JSON in review file: {review_path}")
        raise HTTPException(status_code=500, detail="Invalid review data")
    except Exception as e:
        logger.error(f"Failed to get PDF for review {review_id}: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=str(e))


def start_server(host: str = "127.0.0.1", port: int = 8000, reload: bool = False):
    """启动Web服务器"""
    logger.info(f"Starting ADReviewer Web UI on http://{host}:{port}")
    uvicorn.run(
        "web.app:app",
        host=host,
        port=port,
        reload=reload,
        log_level="info"
    )


if __name__ == "__main__":
    import logging
    logging.basicConfig(level=logging.INFO)
    start_server(reload=True)
