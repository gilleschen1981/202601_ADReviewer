"""Confluence REST API客户端 - 使用atlassian-python-api库"""
from typing import Dict, Any, List, Optional

try:
    from atlassian import Confluence
    ATLASSIAN_AVAILABLE = True
except ImportError:
    ATLASSIAN_AVAILABLE = False

from ..utils.logger import get_logger

logger = get_logger(__name__)


class ConfluenceRestClient:
    """Confluence REST API客户端

    使用atlassian-python-api库提供更可靠的API访问
    """

    def __init__(
        self,
        base_url: Optional[str] = None,
        username: Optional[str] = None,
        api_token: Optional[str] = None,
    ):
        """初始化Confluence客户端

        Args:
            base_url: Confluence基础URL
            username: 用户名或邮箱
            api_token: API token或密码
        """
        if not ATLASSIAN_AVAILABLE:
            raise ImportError(
                "atlassian-python-api not installed. "
                "Install it with: pip install atlassian-python-api"
            )

        import os

        base_url = (base_url or os.getenv("CONFLUENCE_URL", "")).rstrip("/")
        username = username or os.getenv("CONFLUENCE_USER_EMAIL", "")
        api_token = api_token or os.getenv("CONFLUENCE_API_TOKEN", "")

        if not all([base_url, username, api_token]):
            raise ValueError(
                "Missing Confluence credentials. Please set CONFLUENCE_URL, "
                "CONFLUENCE_USER_EMAIL, and CONFLUENCE_API_TOKEN in .env file"
            )

        # 初始化Confluence客户端
        # 根据token格式判断是Cloud还是Server
        # Cloud tokens通常以ATATT开头，Server tokens是Base64格式
        is_cloud = api_token.startswith('ATATT')

        logger.debug(f"Detected Confluence type: {'Cloud' if is_cloud else 'Server/DC'}")

        if is_cloud:
            # Cloud使用username + API token (Basic Auth)
            self.client = Confluence(
                url=base_url,
                username=username,
                password=api_token,
                cloud=True,
            )
        else:
            # Server/DC的Personal Access Token使用Bearer认证
            # 需要直接设置token而不是username/password
            self.client = Confluence(
                url=base_url,
                token=api_token,  # 使用token参数
                cloud=False,
            )

        logger.info(f"Initialized Confluence REST client for {base_url}")

    def __enter__(self):
        """上下文管理器入口"""
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        """上下文管理器退出"""
        logger.debug("Confluence REST client closed")

    def get_page(
        self,
        page_id: Optional[str] = None,
        space_key: Optional[str] = None,
        title: Optional[str] = None,
    ) -> Dict[str, Any]:
        """获取Confluence页面

        Args:
            page_id: 页面ID
            space_key: 空间键
            title: 页面标题

        Returns:
            页面数据字典
        """
        if page_id:
            logger.debug(f"Fetching page by ID: {page_id}")
            return self.client.get_page_by_id(
                page_id=page_id,
                expand="body.storage,version,space,metadata.labels"
            )
        elif space_key and title:
            logger.debug(f"Fetching page by space/title: {space_key}/{title}")
            return self.client.get_page_by_title(
                space=space_key,
                title=title,
                expand="body.storage,version,space,metadata.labels"
            )
        else:
            raise ValueError("Must provide either page_id or both space_key and title")

    def get_page_children(
        self,
        parent_id: str,
        limit: int = 50,
    ) -> List[Dict[str, Any]]:
        """获取子页面列表

        Args:
            parent_id: 父页面ID
            limit: 最大返回数量

        Returns:
            子页面列表
        """
        logger.debug(f"Fetching children of page: {parent_id}")

        children = self.client.get_page_child_by_type(
            page_id=parent_id,
            type="page",
            start=0,
            limit=limit,
            expand="body.storage,version"
        )

        return children if isinstance(children, list) else children.get("results", [])

    def get_comments(self, page_id: str) -> List[Dict[str, Any]]:
        """获取页面评论

        Args:
            page_id: 页面ID

        Returns:
            评论列表
        """
        logger.debug(f"Fetching comments for page: {page_id}")

        comments = self.client.get_page_child_by_type(
            page_id=page_id,
            type="comment",
            start=0,
            limit=100,
            expand="body.storage,version"
        )

        return comments if isinstance(comments, list) else comments.get("results", [])

    def search_pages(
        self,
        cql: str,
        limit: int = 10,
    ) -> List[Dict[str, Any]]:
        """使用CQL搜索页面

        Args:
            cql: CQL查询语句
            limit: 最大返回数量

        Returns:
            搜索结果列表
        """
        logger.debug(f"Searching pages: {cql}")

        results = self.client.cql(
            cql=cql,
            limit=limit,
            expand="body.storage,version,space"
        )

        return results.get("results", [])
