"""Claude Code MCP客户端 - 使用Claude Code的MCP工具"""
from typing import Dict, Any, List, Optional
import json

from ..utils.logger import get_logger

logger = get_logger(__name__)


class ClaudeMCPClient:
    """Claude Code MCP客户端

    注意：这个客户端只能在Claude Code环境中使用
    它调用Claude Code内置的MCP工具
    """

    def __init__(self):
        """初始化Claude MCP客户端"""
        logger.info("Initialized Claude MCP client")

    async def __aenter__(self):
        """异步上下文管理器入口"""
        return self

    async def __aexit__(self, exc_type, exc_val, exc_tb):
        """异步上下文管理器退出"""
        logger.debug("Claude MCP client closed")

    def __enter__(self):
        """同步上下文管理器入口"""
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        """同步上下文管理器退出"""
        logger.debug("Claude MCP client closed")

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

        Raises:
            NotImplementedError: 此方法需要在Claude Code环境中运行
        """
        raise NotImplementedError(
            "This client requires Claude Code environment. "
            "Please use ConfluenceRestClient for standalone execution."
        )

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

        Raises:
            NotImplementedError: 此方法需要在Claude Code环境中运行
        """
        raise NotImplementedError(
            "This client requires Claude Code environment. "
            "Please use ConfluenceRestClient for standalone execution."
        )

    def get_comments(self, page_id: str) -> List[Dict[str, Any]]:
        """获取页面评论

        Args:
            page_id: 页面ID

        Returns:
            评论列表

        Raises:
            NotImplementedError: 此方法需要在Claude Code环境中运行
        """
        raise NotImplementedError(
            "This client requires Claude Code environment. "
            "Please use ConfluenceRestClient for standalone execution."
        )

    def search_pages(
        self,
        query: str,
        limit: int = 10,
    ) -> List[Dict[str, Any]]:
        """搜索Confluence页面

        Args:
            query: 搜索查询
            limit: 最大返回数量

        Returns:
            搜索结果列表

        Raises:
            NotImplementedError: 此方法需要在Claude Code环境中运行
        """
        raise NotImplementedError(
            "This client requires Claude Code environment. "
            "Please use ConfluenceRestClient for standalone execution."
        )
