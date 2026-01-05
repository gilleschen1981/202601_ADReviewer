"""存储工具 - JSON文件读写"""
import json
from pathlib import Path
from typing import List, Optional
from datetime import datetime

from ..models.confluence import ConfluencePage, PageCollection
from ..utils.logger import get_logger
from ..utils.config import get_config

logger = get_logger(__name__)


def save_page(page: ConfluencePage, directory: Optional[Path] = None) -> Path:
    """保存单个页面到JSON文件

    Args:
        page: Confluence页面对象
        directory: 保存目录（默认使用配置中的pages_dir）

    Returns:
        保存的文件路径
    """
    config = get_config()
    target_dir = directory or config.pages_dir
    target_dir.mkdir(parents=True, exist_ok=True)

    file_path = target_dir / f"page_{page.id}.json"

    with open(file_path, 'w', encoding='utf-8') as f:
        json.dump(page.model_dump(), f, indent=2, default=str, ensure_ascii=False)

    logger.debug(f"Saved page {page.id} to {file_path}")
    return file_path


def save_page_collection(
    pages: List[ConfluencePage],
    root_page_id: str,
    output_path: Optional[Path] = None
) -> Path:
    """保存页面集合到JSON文件

    Args:
        pages: 页面列表
        root_page_id: 根页面ID
        output_path: 输出文件路径（如果为None，自动生成）

    Returns:
        保存的文件路径
    """
    config = get_config()

    if output_path is None:
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        output_path = config.pages_dir / f"collection_{root_page_id}_{timestamp}.json"

    output_path = Path(output_path)
    output_path.parent.mkdir(parents=True, exist_ok=True)

    collection = PageCollection(
        root_page_id=root_page_id,
        total_pages=len(pages),
        pages=pages
    )

    with open(output_path, 'w', encoding='utf-8') as f:
        json.dump(collection.model_dump(), f, indent=2, default=str, ensure_ascii=False)

    logger.info(f"Saved {len(pages)} pages to {output_path}")
    return output_path


def load_page_collection(input_path: Path) -> PageCollection:
    """从JSON文件加载页面集合

    Args:
        input_path: 输入文件路径

    Returns:
        页面集合对象
    """
    input_path = Path(input_path)

    if not input_path.exists():
        raise FileNotFoundError(f"File not found: {input_path}")

    with open(input_path, 'r', encoding='utf-8') as f:
        data = json.load(f)

    collection = PageCollection(**data)
    logger.info(f"Loaded {collection.total_pages} pages from {input_path}")
    return collection


def load_pages(input_path: Path) -> List[ConfluencePage]:
    """从JSON文件加载页面列表

    Args:
        input_path: 输入文件路径

    Returns:
        页面列表
    """
    collection = load_page_collection(input_path)
    return collection.pages


def save_rules(rules: List, output_path: Path) -> Path:
    """保存规则列表到JSON文件

    Args:
        rules: 规则列表
        output_path: 输出文件路径

    Returns:
        保存的文件路径
    """
    output_path = Path(output_path)
    output_path.parent.mkdir(parents=True, exist_ok=True)

    # 转换规则为字典列表
    from ..models.rules import Rule
    rules_data = []
    for rule in rules:
        if isinstance(rule, Rule):
            rules_data.append(rule.to_dict())
        elif isinstance(rule, dict):
            rules_data.append(rule)

    with open(output_path, 'w', encoding='utf-8') as f:
        json.dump(rules_data, f, indent=2, default=str, ensure_ascii=False)

    logger.info(f"Saved {len(rules)} rules to {output_path}")
    return output_path


def load_rules(input_path: Path) -> List:
    """从JSON文件加载规则列表

    Args:
        input_path: 输入文件路径

    Returns:
        规则列表
    """
    from ..models.rules import Rule

    input_path = Path(input_path)
    if not input_path.exists():
        raise FileNotFoundError(f"File not found: {input_path}")

    with open(input_path, 'r', encoding='utf-8') as f:
        data = json.load(f)

    rules = []
    if isinstance(data, list):
        for rule_data in data:
            try:
                rules.append(Rule.from_dict(rule_data))
            except Exception as e:
                logger.warning(f"Failed to load rule: {e}")
                continue

    logger.info(f"Loaded {len(rules)} rules from {input_path}")
    return rules
