"""Confluence REST API客户端 - 直接调用Confluence API"""
import httpx
from typing import Dict, Any, List, Optional
from base64 import b64encode

from ..utils.logger import get_logger
from ..utils.config import get_config

logger = get_logger(__name__)


class ConfluenceClient:
    """Confluence REST API客户端

    使用Confluence REST API v2直接获取页面内容
    """

    def __init__(
        self,
        base_url: Optional[str] = None,
        email: Optional[str] = None,
        api_token: Optional[str] = None,
    ):
        """初始化Confluence客户端

        Args:
            base_url: Confluence基础URL（例如: https://wiki.dentsplysirona.com）
            email: 用户邮箱
            api_token: API token
        """
        import os

        self.base_url = (base_url or os.getenv("CONFLUENCE_URL", "")).rstrip("/")
        self.email = email or os.getenv("CONFLUENCE_USER_EMAIL", "")
        self.api_token = api_token or os.getenv("CONFLUENCE_API_TOKEN", "")

        logger.debug(f"Base URL: {self.base_url}")
        logger.debug(f"Email: {self.email}")
        logger.debug(f"API Token: {'*' * 10 if self.api_token else 'NOT SET'}")

        if not all([self.base_url, self.email, self.api_token]):
            raise ValueError(
                "Missing Confluence credentials. Please set CONFLUENCE_URL, "
                "CONFLUENCE_USER_EMAIL, and CONFLUENCE_API_TOKEN in .env file"
            )

        # Confluence Cloud使用Bearer token认证 (Personal Access Token)
        # Confluence Server/DC可能使用Basic Auth
        # 先尝试Bearer token
        self.headers = {
            "Authorization": f"Bearer {self.api_token}",
            "Accept": "application/json",
            "Content-Type": "application/json",
        }

        self.client = httpx.Client(headers=self.headers, timeout=30.0, follow_redirects=True)
        logger.info(f"Initialized Confluence client for {self.base_url}")

    def __enter__(self):
        """上下文管理器入口"""
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        """上下文管理器退出"""
        self.client.close()
        logger.debug("Confluence client closed")

    def get_page(
        self,
        page_id: Optional[str] = None,
        space_key: Optional[str] = None,
        title: Optional[str] = None,
        expand: Optional[List[str]] = None,
    ) -> Dict[str, Any]:
        """获取Confluence页面

        Args:
            page_id: 页面ID（优先使用）
            space_key: 空间键（与title一起使用）
            title: 页面标题（与space_key一起使用）
            expand: 要展开的字段列表

        Returns:
            页面数据字典
        """
        if not page_id and not (space_key and title):
            raise ValueError("Must provide either page_id or both space_key and title")

        if expand is None:
            expand = ["body.storage", "version", "space", "metadata.labels"]

        expand_str = ",".join(expand)

        if page_id:
            # 使用REST API v1获取页面
            url = f"{self.base_url}/rest/api/content/{page_id}"
            params = {"expand": expand_str}

            logger.debug(f"Fetching page by ID: {page_id}")
            response = self.client.get(url, params=params)
            response.raise_for_status()

            return response.json()
        else:
            # 通过space和title搜索页面
            url = f"{self.base_url}/rest/api/content"
            params = {
                "spaceKey": space_key,
                "title": title,
                "expand": expand_str,
            }

            logger.debug(f"Fetching page by space/title: {space_key}/{title}")
            response = self.client.get(url, params=params)
            response.raise_for_status()

            data = response.json()
            results = data.get("results", [])

            if not results:
                raise ValueError(f"Page not found: {space_key}/{title}")

            if len(results) > 1:
                logger.warning(f"Multiple pages found with title '{title}', using first one")

            return results[0]

    def get_page_children(
        self,
        parent_id: str,
        limit: int = 50,
        expand: Optional[List[str]] = None,
    ) -> List[Dict[str, Any]]:
        """获取子页面列表

        Args:
            parent_id: 父页面ID
            limit: 最大返回数量
            expand: 要展开的字段列表

        Returns:
            子页面列表
        """
        if expand is None:
            expand = ["body.storage", "version"]

        expand_str = ",".join(expand)

        url = f"{self.base_url}/rest/api/content/{parent_id}/child/page"
        params = {
            "limit": limit,
            "expand": expand_str,
        }

        logger.debug(f"Fetching children of page: {parent_id}")
        response = self.client.get(url, params=params)
        response.raise_for_status()

        data = response.json()
        return data.get("results", [])

    def get_comments(self, page_id: str) -> List[Dict[str, Any]]:
        """获取页面评论

        Args:
            page_id: 页面ID

        Returns:
            评论列表
        """
        url = f"{self.base_url}/rest/api/content/{page_id}/child/comment"
        params = {
            "expand": "body.storage,version",
        }

        logger.debug(f"Fetching comments for page: {page_id}")
        response = self.client.get(url, params=params)
        response.raise_for_status()

        data = response.json()
        return data.get("results", [])

    def search_pages(
        self,
        cql: str,
        limit: int = 10,
        expand: Optional[List[str]] = None,
    ) -> List[Dict[str, Any]]:
        """使用CQL搜索页面

        Args:
            cql: CQL查询语句
            limit: 最大返回数量
            expand: 要展开的字段列表

        Returns:
            搜索结果列表
        """
        if expand is None:
            expand = ["body.storage", "version", "space"]

        expand_str = ",".join(expand)

        url = f"{self.base_url}/rest/api/content/search"
        params = {
            "cql": cql,
            "limit": limit,
            "expand": expand_str,
        }

        logger.debug(f"Searching pages: {cql}")
        response = self.client.get(url, params=params)
        response.raise_for_status()

        data = response.json()
        return data.get("results", [])
