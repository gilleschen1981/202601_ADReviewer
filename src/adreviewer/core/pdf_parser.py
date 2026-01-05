"""PDF文档解析器，提取文本内容和坐标信息"""
import fitz  # PyMuPDF
from pathlib import Path
from typing import List, Dict, Tuple, Optional, Any
import logging

logger = logging.getLogger(__name__)


class TextBlock:
    """文本块（带坐标）"""
    def __init__(self, text: str, bbox: Tuple[float, float, float, float], line_num: int, page_num: int):
        self.text = text
        self.bbox = bbox  # (x0, y0, x1, y1)
        self.line_num = line_num
        self.page_num = page_num

    def __repr__(self):
        return f"TextBlock(page={self.page_num}, line={self.line_num}, text='{self.text[:30]}...', bbox={self.bbox})"


class PDFParser:
    """PDF文档解析器，提取文本内容（按页、按行）和坐标信息"""

    def __init__(self, pdf_path: str):
        self.pdf_path = Path(pdf_path)
        self.doc: Optional[fitz.Document] = None
        self.total_pages = 0
        self.text_blocks: List[TextBlock] = []  # 所有文本块

    def open(self):
        """打开 PDF 文件"""
        if not self.pdf_path.exists():
            raise FileNotFoundError(f"PDF file not found: {self.pdf_path}")

        self.doc = fitz.open(self.pdf_path)
        self.total_pages = len(self.doc)
        logger.info(f"Opened PDF: {self.pdf_path.name}, {self.total_pages} pages")

    def close(self):
        """关闭 PDF 文件"""
        if self.doc:
            self.doc.close()
            self.doc = None

    def __enter__(self):
        self.open()
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        self.close()

    def parse(self) -> Dict[str, Any]:
        """
        解析PDF，返回结构化数据（文本+坐标）

        返回格式：
        {
            "filename": "document.pdf",
            "total_pages": 10,
            "pages": [
                {
                    "page_num": 1,
                    "width": 612.0,
                    "height": 792.0,
                    "text_blocks": [
                        {
                            "text": "文本内容",
                            "bbox": [x0, y0, x1, y1],
                            "line_num": 1
                        },
                        ...
                    ]
                },
                ...
            ]
        }
        """
        if not self.doc:
            raise RuntimeError("PDF not opened. Call open() first.")

        result = {
            "filename": self.pdf_path.name,
            "total_pages": self.total_pages,
            "pages": []
        }

        self.text_blocks = []  # 重置

        for page_num in range(self.total_pages):
            page = self.doc[page_num]
            page_data = self._parse_page(page, page_num + 1)
            result["pages"].append(page_data)

        logger.info(f"Parsed {self.total_pages} pages, extracted {len(self.text_blocks)} text blocks")
        return result

    def _parse_page(self, page: fitz.Page, page_num: int) -> Dict[str, Any]:
        """
        解析单个页面

        Args:
            page: PyMuPDF Page 对象
            page_num: 页码（从1开始）

        Returns:
            页面数据字典
        """
        # 获取页面尺寸
        page_rect = page.rect

        # 使用 get_text("dict") 获取结构化文本和坐标
        text_dict = page.get_text("dict")
        text_blocks_data = []
        line_counter = 1

        # 提取文本块
        for block in text_dict["blocks"]:
            if block["type"] == 0:  # 文本块（非图片）
                for line in block["lines"]:
                    # 合并行中的所有 spans
                    line_text = ""
                    for span in line["spans"]:
                        line_text += span["text"]

                    # 跳过空行
                    if not line_text.strip():
                        continue

                    # 获取行的边界框
                    bbox = line["bbox"]  # (x0, y0, x1, y1)

                    # 创建 TextBlock 对象
                    text_block = TextBlock(
                        text=line_text.strip(),
                        bbox=(bbox[0], bbox[1], bbox[2], bbox[3]),
                        line_num=line_counter,
                        page_num=page_num
                    )
                    self.text_blocks.append(text_block)

                    # 添加到页面数据
                    text_blocks_data.append({
                        "text": line_text.strip(),
                        "bbox": [bbox[0], bbox[1], bbox[2], bbox[3]],
                        "line_num": line_counter
                    })
                    line_counter += 1

        page_data = {
            "page_num": page_num,
            "width": page_rect.width,
            "height": page_rect.height,
            "text_blocks": text_blocks_data
        }

        return page_data

    def find_text_bbox(
        self,
        search_text: str,
        page_num: Optional[int] = None,
        line_num: Optional[int] = None
    ) -> List[Tuple[int, int, Tuple[float, float, float, float]]]:
        """
        搜索文本并返回其坐标

        Args:
            search_text: 要搜索的文本
            page_num: 可选，限制在特定页面搜索
            line_num: 可选，限制在特定行号搜索

        Returns:
            匹配结果列表：[(page_num, line_num, bbox), ...]
        """
        results = []

        # 防御性检查：如果search_text为None或空，直接返回空列表
        if not search_text:
            return results

        for block in self.text_blocks:
            # 过滤条件
            if page_num and block.page_num != page_num:
                continue
            if line_num and block.line_num != line_num:
                continue

            # 检查文本是否匹配（支持部分匹配）
            if search_text.lower() in block.text.lower():
                results.append((block.page_num, block.line_num, block.bbox))

        return results

    def get_text_at_location(
        self,
        page_num: int,
        line_num: Optional[int] = None
    ) -> List[TextBlock]:
        """
        获取指定位置的文本块

        Args:
            page_num: 页码（从1开始）
            line_num: 可选，行号（从1开始）

        Returns:
            匹配的文本块列表
        """
        results = []
        for block in self.text_blocks:
            if block.page_num != page_num:
                continue
            if line_num and block.line_num != line_num:
                continue
            results.append(block)

        return results

    def get_context(
        self,
        page_num: int,
        line_num: int,
        context_lines: int = 2
    ) -> str:
        """
        获取指定位置的上下文文本

        Args:
            page_num: 页码
            line_num: 行号
            context_lines: 上下文行数

        Returns:
            上下文文本
        """
        # 获取当前页的所有文本块
        page_blocks = [b for b in self.text_blocks if b.page_num == page_num]

        # 按行号排序
        page_blocks.sort(key=lambda b: b.line_num)

        # 找到目标行的索引
        target_idx = None
        for i, block in enumerate(page_blocks):
            if block.line_num == line_num:
                target_idx = i
                break

        if target_idx is None:
            return ""

        # 提取上下文
        start_idx = max(0, target_idx - context_lines)
        end_idx = min(len(page_blocks), target_idx + context_lines + 1)

        context_blocks = page_blocks[start_idx:end_idx]
        return "\n".join(block.text for block in context_blocks)

    def get_page_text(self, page_num: int) -> str:
        """
        获取整页文本

        Args:
            page_num: 页码（从1开始）

        Returns:
            页面文本
        """
        page_blocks = [b for b in self.text_blocks if b.page_num == page_num]
        page_blocks.sort(key=lambda b: b.line_num)
        return "\n".join(block.text for block in page_blocks)

    def get_all_text(self) -> str:
        """获取所有文本（按页按行排序）"""
        # 按页码和行号排序
        sorted_blocks = sorted(self.text_blocks, key=lambda b: (b.page_num, b.line_num))
        return "\n".join(block.text for block in sorted_blocks)

    def get_pdf_metadata(self) -> Dict[str, Any]:
        """
        获取 PDF 元数据

        Returns:
            元数据字典，包含页面尺寸等信息
        """
        if not self.doc:
            raise RuntimeError("PDF not opened")

        page_sizes = []
        for page_num in range(self.total_pages):
            page = self.doc[page_num]
            page_rect = page.rect
            page_sizes.append([page_rect.width, page_rect.height])

        return {
            "page_sizes": page_sizes,
            "total_pages": self.total_pages,
            "filename": self.pdf_path.name
        }

    def visualize_bbox(
        self,
        page_num: int,
        output_path: str,
        highlight_text: Optional[str] = None
    ):
        """
        可视化页面的文本框（用于调试）

        Args:
            page_num: 页码（从1开始）
            output_path: 输出图片路径
            highlight_text: 可选，高亮特定文本
        """
        if not self.doc:
            raise RuntimeError("PDF not opened")

        page = self.doc[page_num - 1]

        # 获取页面的文本块
        page_blocks = [b for b in self.text_blocks if b.page_num == page_num]

        # 创建绘图
        from PIL import Image, ImageDraw
        import io

        # 将 PDF 页面渲染为图片
        pix = page.get_pixmap(matrix=fitz.Matrix(2, 2))  # 2倍分辨率
        img_data = pix.tobytes("png")
        img = Image.open(io.BytesIO(img_data))

        draw = ImageDraw.Draw(img, "RGBA")

        # 绘制所有文本框
        for block in page_blocks:
            x0, y0, x1, y1 = block.bbox
            # 坐标需要乘以缩放因子
            rect = [x0 * 2, y0 * 2, x1 * 2, y1 * 2]

            # 判断是否需要高亮
            if highlight_text and highlight_text.lower() in block.text.lower():
                # 高亮：红色半透明
                draw.rectangle(rect, outline="red", width=2, fill=(255, 0, 0, 50))
            else:
                # 普通：蓝色边框
                draw.rectangle(rect, outline="blue", width=1)

        # 保存图片
        img.save(output_path)
        logger.info(f"Saved visualization to: {output_path}")


def create_simple_test_pdf(output_path: str = "test.pdf"):
    """创建一个简单的测试 PDF 文件"""
    import fitz

    doc = fitz.open()
    page = doc.new_page(width=595, height=842)  # A4 size

    # 添加一些测试文本
    text_content = [
        ("第一行：这是一个测试文档", 50, 100),
        ("第二行：用于验证坐标提取功能", 50, 130),
        ("第三行：包含一些术语不一致的问题", 50, 160),
        ("第四行：部署方式应该改为部署模式", 50, 190),
        ("第五行：API接口设计需要改进", 50, 220),
    ]

    for text, x, y in text_content:
        page.insert_text((x, y), text, fontsize=12, fontname="china-s")

    doc.save(output_path)
    doc.close()
    print(f"Created test PDF: {output_path}")


if __name__ == "__main__":
    # 测试代码
    logging.basicConfig(level=logging.INFO)

    # 创建测试 PDF
    create_simple_test_pdf("test.pdf")

    # 解析 PDF
    with PDFParser("test.pdf") as parser:
        result = parser.parse()

        print(f"\n=== PDF 解析结果 ===")
        print(f"文件名: {result['filename']}")
        print(f"总页数: {result['total_pages']}")

        for page in result['pages']:
            print(f"\n--- 第 {page['page_num']} 页 ---")
            print(f"尺寸: {page['width']} x {page['height']}")
            print(f"文本块数量: {len(page['text_blocks'])}")

            for block in page['text_blocks']:
                print(f"  行 {block['line_num']}: {block['text']}")
                print(f"    坐标: {block['bbox']}")

        # 测试文本搜索
        print(f"\n=== 搜索测试 ===")
        search_results = parser.find_text_bbox("部署方式")
        print(f"搜索 '部署方式': {len(search_results)} 个结果")
        for page_num, line_num, bbox in search_results:
            print(f"  页 {page_num}, 行 {line_num}, 坐标 {bbox}")

        # 可视化（需要 Pillow）
        try:
            parser.visualize_bbox(1, "test_visualization.png", highlight_text="部署方式")
            print(f"\n可视化已保存: test_visualization.png")
        except ImportError:
            print(f"\n跳过可视化（需要安装 Pillow）")
