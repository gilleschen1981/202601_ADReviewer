"""MCP客户端封装 - 用于连接Atlassian MCP服务器"""
import json
from typing import List, Dict, Any, Optional
from contextlib import AsyncExitStack

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

from ..utils.logger import get_logger
from ..utils.config import get_config

logger = get_logger(__name__)


class ConfluenceMCPClient:
    """Confluence MCP客户端

    使用stdio transport连接到通过npx启动的Atlassian MCP服务器
    """

    def __init__(
        self,
        server_command: Optional[str] = None,
        server_args: Optional[List[str]] = None,
        confluence_url: Optional[str] = None,
        confluence_user: Optional[str] = None,
        confluence_token: Optional[str] = None,
    ):
        """初始化MCP客户端

        Args:
            server_command: MCP服务器命令（默认从配置读取）
            server_args: MCP服务器参数（默认从配置读取）
            confluence_url: Confluence URL（可选）
            confluence_user: Confluence用户邮箱（可选）
            confluence_token: Confluence API token（可选）
        """
        config = get_config()
        self.server_command = server_command or config.mcp_server_command

        # 处理空args的情况
        if server_args is not None:
            self.server_args = server_args
        elif config.mcp_server_args:
            self.server_args = config.mcp_server_args_list
        else:
            self.server_args = []

        # 准备环境变量
        import os
        env = os.environ.copy()

        # 如果提供了Confluence配置，添加到环境变量
        # MCP atlassian服务器使用ATLASSIAN_*前缀
        if confluence_url:
            env["ATLASSIAN_BASE_URL"] = confluence_url
        elif os.getenv("CONFLUENCE_URL"):
            env["ATLASSIAN_BASE_URL"] = os.getenv("CONFLUENCE_URL")

        if confluence_user:
            env["ATLASSIAN_EMAIL"] = confluence_user
        elif os.getenv("CONFLUENCE_USER_EMAIL"):
            env["ATLASSIAN_EMAIL"] = os.getenv("CONFLUENCE_USER_EMAIL")

        if confluence_token:
            env["ATLASSIAN_API_TOKEN"] = confluence_token
        elif os.getenv("CONFLUENCE_API_TOKEN"):
            env["ATLASSIAN_API_TOKEN"] = os.getenv("CONFLUENCE_API_TOKEN")

        self.server_params = StdioServerParameters(
            command=self.server_command,
            args=self.server_args,
            env=env,
        )

        self.exit_stack: Optional[AsyncExitStack] = None
        self.session: Optional[ClientSession] = None

    async def __aenter__(self):
        """异步上下文管理器入口"""
        self.exit_stack = AsyncExitStack()
        await self.exit_stack.__aenter__()

        try:
            # 启动MCP服务器并建立连接
            logger.debug(f"Starting MCP server: {self.server_command} {' '.join(self.server_args)}")
            read, write = await self.exit_stack.enter_async_context(
                stdio_client(self.server_params)
            )

            self.session = await self.exit_stack.enter_async_context(
                ClientSession(read, write)
            )

            await self.session.initialize()
            logger.info("MCP client initialized successfully")

        except Exception as e:
            logger.error(f"Failed to initialize MCP client: {e}")
            await self.exit_stack.__aexit__(None, None, None)
            raise

        return self

    async def __aexit__(self, exc_type, exc_val, exc_tb):
        """异步上下文管理器退出"""
        if self.exit_stack:
            await self.exit_stack.__aexit__(exc_type, exc_val, exc_tb)
        logger.debug("MCP client closed")

    async def get_page(
        self,
        page_id: Optional[str] = None,
        space_key: Optional[str] = None,
        title: Optional[str] = None,
        include_metadata: bool = True,
        convert_to_markdown: bool = True
    ) -> Dict[str, Any]:
        """获取Confluence页面

        Args:
            page_id: 页面ID（可选，如果提供则优先使用）
            space_key: 空间键（与title一起使用）
            title: 页面标题（与space_key一起使用）
            include_metadata: 是否包含元数据（创建日期、版本等）
            convert_to_markdown: 是否转换为Markdown格式

        Returns:
            页面数据字典
        """
        if not self.session:
            raise RuntimeError("MCP client not initialized")

        if not page_id and not (space_key and title):
            raise ValueError("Must provide either page_id or both space_key and title")

        arguments = {
            "format": "markdown" if convert_to_markdown else "storage",
        }

        if page_id:
            logger.debug(f"Fetching page by ID: {page_id}")
            arguments["pageId"] = page_id
        else:
            logger.debug(f"Fetching page by space/title: {space_key}/{title}")
            arguments["spaceKey"] = space_key
            arguments["title"] = title

        result = await self.session.call_tool(
            "read_confluence_page",
            arguments=arguments
        )

        # 检查是否有错误
        if result.isError:
            error_msg = result.content[0].text if result.content else "Unknown error"
            logger.error(f"MCP server returned error: {error_msg}")
            raise ValueError(f"MCP server error: {error_msg}")

        # MCP返回的结果是列表，第一个元素包含实际内容
        if result.content and len(result.content) > 0:
            content = result.content[0]
            if hasattr(content, 'text'):
                text = content.text
                logger.debug(f"Received response: {text[:200] if text else 'empty'}")
                if not text:
                    raise ValueError("Empty response from MCP server")
                try:
                    return json.loads(text)
                except json.JSONDecodeError as e:
                    logger.error(f"Failed to parse JSON response: {e}")
                    logger.error(f"Response content: {text[:500]}")
                    raise

        raise ValueError(f"Invalid response from MCP server")

    async def get_page_children(
        self,
        parent_id: str,
        include_content: bool = True,
        limit: int = 50
    ) -> List[Dict[str, Any]]:
        """获取子页面列表

        Args:
            parent_id: 父页面ID
            include_content: 是否包含页面内容
            limit: 最大返回数量

        Returns:
            子页面列表
        """
        if not self.session:
            raise RuntimeError("MCP client not initialized")

        logger.debug(f"Fetching children of page: {parent_id}")

        result = await self.session.call_tool(
            "list_confluence_page_children",
            arguments={
                "parent_id": parent_id,
                "include_content": include_content,
                "convert_to_markdown": True,
                "limit": limit,
            }
        )

        if result.content and len(result.content) > 0:
            content = result.content[0]
            if hasattr(content, 'text'):
                data = json.loads(content.text)
                # 返回results数组
                return data.get('results', [])

        return []

    async def get_comments(self, page_id: str) -> List[Dict[str, Any]]:
        """获取页面评论

        Args:
            page_id: 页面ID

        Returns:
            评论列表
        """
        if not self.session:
            raise RuntimeError("MCP client not initialized")

        logger.debug(f"Fetching comments for page: {page_id}")

        result = await self.session.call_tool(
            "mcp__atlassian__confluence_get_comments",
            arguments={"page_id": page_id}
        )

        if result.content and len(result.content) > 0:
            content = result.content[0]
            if hasattr(content, 'text'):
                data = json.loads(content.text)
                # 返回results数组
                return data.get('results', [])

        return []

    async def search_pages(
        self,
        query: str,
        limit: int = 10
    ) -> List[Dict[str, Any]]:
        """搜索Confluence页面

        Args:
            query: 搜索查询（CQL或简单文本）
            limit: 最大返回数量

        Returns:
            搜索结果列表
        """
        if not self.session:
            raise RuntimeError("MCP client not initialized")

        logger.debug(f"Searching pages: {query}")

        result = await self.session.call_tool(
            "search_confluence_pages",
            arguments={
                "query": query,
                "limit": limit,
            }
        )

        if result.content and len(result.content) > 0:
            content = result.content[0]
            if hasattr(content, 'text'):
                data = json.loads(content.text)
                return data.get('results', [])

        return []
