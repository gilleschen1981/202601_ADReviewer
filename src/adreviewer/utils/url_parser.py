"""Confluence URL解析工具"""
import re
from typing import Optional, Tuple, Dict
from urllib.parse import urlparse, unquote


def extract_page_info_from_url(url: str) -> Dict[str, Optional[str]]:
    """从Confluence URL中提取页面信息（页面ID或space key + title）

    支持的URL格式：
    - https://wiki.example.com/display/SPACE/Page+Title?pageId=123456789
    - https://wiki.example.com/display/SPACE/Page+Title (仅space+title)
    - https://wiki.example.com/spaces/SPACE/pages/123456789/Page+Title
    - https://wiki.example.com/pages/viewpage.action?pageId=123456789
    - https://example.atlassian.net/wiki/spaces/SPACE/pages/123456789/Page+Title
    - 123456789 (纯数字页面ID)

    Args:
        url: Confluence页面URL或页面ID

    Returns:
        包含以下键的字典:
        - page_id: 页面ID（如果能直接提取）
        - space_key: 空间键（从/display/路径提取）
        - title: 页面标题（从/display/路径提取，已URL解码）

    Raises:
        ValueError: 如果URL格式无效或无法提取任何信息
    """
    if not url:
        raise ValueError("URL cannot be empty")

    # 如果输入的已经是纯数字ID，直接返回
    if url.isdigit():
        return {"page_id": url, "space_key": None, "title": None}

    # 确保URL包含协议
    if not url.startswith(('http://', 'https://')):
        url = 'https://' + url

    try:
        parsed = urlparse(url)
    except Exception as e:
        raise ValueError(f"Invalid URL format: {e}")

    path = parsed.path

    # 方法1: 从查询参数中提取pageId
    # 例如: ?pageId=123456789
    if 'pageId=' in url:
        match = re.search(r'pageId=(\d+)', url)
        if match:
            return {"page_id": match.group(1), "space_key": None, "title": None}

    # 方法2: 从路径中提取页面ID
    # 例如: /spaces/SPACE/pages/123456789/Page+Title
    # 或: /wiki/spaces/SPACE/pages/123456789/Page+Title
    patterns = [
        r'/pages/(\d+)/',      # /pages/123456789/
        r'/pages/(\d+)$',      # /pages/123456789
        r'/pages/(\d+)\?',     # /pages/123456789?param=value
    ]

    for pattern in patterns:
        match = re.search(pattern, path)
        if match:
            return {"page_id": match.group(1), "space_key": None, "title": None}

    # 方法3: 从/display/路径提取space key和title
    # 例如: /display/SPACE/Page+Title 或 /display/SPACE/Page%20Title
    display_match = re.search(r'/display/([^/]+)/(.+?)(?:\?|$)', path)
    if display_match:
        space_key = display_match.group(1)
        title = unquote(display_match.group(2).replace('+', ' '))
        return {"page_id": None, "space_key": space_key, "title": title}

    # 如果都无法提取，抛出错误
    raise ValueError(
        f"Cannot extract page information from URL: {url}\n"
        "Supported formats:\n"
        "  - https://wiki.example.com/pages/123456789/Page+Title\n"
        "  - https://wiki.example.com/display/SPACE/Page+Title\n"
        "  - https://wiki.example.com/viewpage.action?pageId=123456789\n"
        "  - Or just provide the page ID directly: 123456789"
    )


def extract_page_id_from_url(url: str) -> Optional[str]:
    """从Confluence URL中提取页面ID（向后兼容函数）

    注意：此函数仅返回page_id，无法处理仅有space+title的URL
    建议使用 extract_page_info_from_url() 以获得完整信息

    Args:
        url: Confluence页面URL

    Returns:
        页面ID，如果无法提取则返回None

    Raises:
        ValueError: 如果URL格式无效或无法提取页面ID
    """
    info = extract_page_info_from_url(url)
    if info["page_id"]:
        return info["page_id"]
    else:
        raise ValueError(
            f"Cannot extract page ID from URL: {url}\n"
            "This URL requires space key and title lookup.\n"
            "Use extract_page_info_from_url() instead."
        )


def validate_confluence_url(url: str) -> bool:
    """验证是否为有效的Confluence URL

    Args:
        url: 待验证的URL

    Returns:
        True if valid, False otherwise
    """
    if not url:
        return False

    # 如果是纯数字ID，也认为是有效的
    if url.isdigit():
        return True

    try:
        # 确保URL包含协议
        if not url.startswith(('http://', 'https://')):
            url = 'https://' + url

        parsed = urlparse(url)

        # 检查是否包含域名
        if not parsed.netloc:
            return False

        # 检查路径是否包含典型的Confluence路径模式
        path = parsed.path.lower()
        confluence_indicators = [
            '/wiki/',
            '/display/',
            '/pages/',
            'viewpage.action',
            'pageid=',
        ]

        return any(indicator in path.lower() or indicator in url.lower()
                  for indicator in confluence_indicators)
    except Exception:
        return False
