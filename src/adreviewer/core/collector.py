"""页面收集器 - 递归爬取Confluence页面"""
from typing import List, Set
from datetime import datetime

from ..clients.mcp_client import ConfluenceMCPClient
from ..models.confluence import ConfluencePage, ConfluenceComment
from ..utils.logger import get_logger
from ..utils.storage import save_page

logger = get_logger(__name__)


class PageCollector:
    """Confluence页面收集器

    递归收集指定页面及其所有子页面，包括评论
    """

    def __init__(self, mcp_client: ConfluenceMCPClient):
        """初始化收集器

        Args:
            mcp_client: MCP客户端实例
        """
        self.mcp_client = mcp_client
        self.visited_pages: Set[str] = set()

    async def collect_recursive(
        self,
        root_page_id: str,
        max_depth: int = 10,
        include_comments: bool = True,
        save_individual: bool = True
    ) -> List[ConfluencePage]:
        """递归收集页面

        Args:
            root_page_id: 根页面ID
            max_depth: 最大递归深度
            include_comments: 是否包含评论
            save_individual: 是否保存单个页面文件（用于容错）

        Returns:
            收集的页面列表
        """
        logger.info(f"Starting collection from page {root_page_id}")
        logger.info(f"Max depth: {max_depth}, Include comments: {include_comments}")

        pages: List[ConfluencePage] = []
        self.visited_pages.clear()

        await self._collect_page_tree(
            page_id=root_page_id,
            pages=pages,
            depth=0,
            max_depth=max_depth,
            include_comments=include_comments,
            save_individual=save_individual
        )

        logger.info(f"Collection complete: {len(pages)} pages collected")
        return pages

    async def _collect_page_tree(
        self,
        page_id: str,
        pages: List[ConfluencePage],
        depth: int,
        max_depth: int,
        include_comments: bool,
        save_individual: bool
    ):
        """递归收集页面树（内部方法）

        Args:
            page_id: 当前页面ID
            pages: 页面列表（累积结果）
            depth: 当前深度
            max_depth: 最大深度
            include_comments: 是否包含评论
            save_individual: 是否保存单个页面
        """
        # 检查是否已访问或超过最大深度
        if page_id in self.visited_pages:
            logger.debug(f"Page {page_id} already visited, skipping")
            return

        if depth > max_depth:
            logger.debug(f"Max depth {max_depth} reached, stopping at page {page_id}")
            return

        self.visited_pages.add(page_id)
        indent = "  " * depth
        logger.info(f"{indent}[{depth}] Collecting page: {page_id}")

        try:
            # 获取页面内容
            page_data = await self.mcp_client.get_page(
                page_id=page_id,
                include_metadata=True,
                convert_to_markdown=True
            )

            # 解析页面数据
            page = self._parse_page_data(page_data)

            # 获取评论
            if include_comments:
                logger.debug(f"{indent}  Fetching comments...")
                comments_data = await self.mcp_client.get_comments(page_id)
                page.comments = self._parse_comments(comments_data)
                logger.debug(f"{indent}  Found {len(page.comments)} comments")

            # 添加到结果列表
            pages.append(page)

            # 保存单个页面（容错）
            if save_individual:
                save_page(page)

            # 获取子页面
            logger.debug(f"{indent}  Fetching children...")
            children_data = await self.mcp_client.get_page_children(
                parent_id=page_id,
                include_content=False
            )

            # 提取子页面ID
            children_ids = [child.get('id') for child in children_data if child.get('id')]
            page.children_ids = children_ids

            if children_ids:
                logger.info(f"{indent}  Found {len(children_ids)} children")

                # 递归收集子页面
                for child_id in children_ids:
                    await self._collect_page_tree(
                        page_id=child_id,
                        pages=pages,
                        depth=depth + 1,
                        max_depth=max_depth,
                        include_comments=include_comments,
                        save_individual=save_individual
                    )
            else:
                logger.debug(f"{indent}  No children found")

        except Exception as e:
            logger.error(f"{indent}  Failed to collect page {page_id}: {e}")
            # 继续处理其他页面，不中断整个流程

    def _parse_page_data(self, data: dict) -> ConfluencePage:
        """解析页面数据

        Args:
            data: MCP返回的页面数据

        Returns:
            ConfluencePage对象
        """
        # 提取必要字段
        page = ConfluencePage(
            id=data.get('id', ''),
            title=data.get('title', ''),
            content=data.get('body', {}).get('storage', {}).get('value', '') if 'body' in data else data.get('content', ''),
            space_key=data.get('space', {}).get('key', '') if 'space' in data else '',
            author=data.get('version', {}).get('by', {}).get('displayName', 'Unknown') if 'version' in data else data.get('author', 'Unknown'),
            created=self._parse_datetime(data.get('history', {}).get('createdDate')) if 'history' in data else datetime.now(),
            updated=self._parse_datetime(data.get('version', {}).get('when')) if 'version' in data else datetime.now(),
            version=data.get('version', {}).get('number', 1) if 'version' in data else 1,
            url=data.get('_links', {}).get('webui', '') if '_links' in data else None,
            parent_id=data.get('ancestors', [{}])[-1].get('id') if data.get('ancestors') else None,
        )

        # 提取标签
        if 'metadata' in data and 'labels' in data['metadata']:
            page.labels = [label.get('name', '') for label in data['metadata']['labels'].get('results', [])]

        return page

    def _parse_comments(self, comments_data: list) -> List[ConfluenceComment]:
        """解析评论数据

        Args:
            comments_data: MCP返回的评论数据列表

        Returns:
            ConfluenceComment对象列表
        """
        comments = []
        for comment_data in comments_data:
            try:
                comment = ConfluenceComment(
                    id=comment_data.get('id', ''),
                    author=comment_data.get('version', {}).get('by', {}).get('displayName', 'Unknown'),
                    created=self._parse_datetime(comment_data.get('version', {}).get('when')),
                    content=comment_data.get('body', {}).get('storage', {}).get('value', '')
                )
                comments.append(comment)
            except Exception as e:
                logger.warning(f"Failed to parse comment: {e}")
                continue

        return comments

    def _parse_datetime(self, date_str) -> datetime:
        """解析日期时间字符串

        Args:
            date_str: 日期时间字符串

        Returns:
            datetime对象
        """
        if not date_str:
            return datetime.now()

        try:
            # 尝试ISO格式
            if isinstance(date_str, str):
                # 移除毫秒和时区信息以简化解析
                date_str = date_str.split('.')[0].replace('Z', '').replace('+00:00', '')
                return datetime.fromisoformat(date_str)
            return datetime.now()
        except Exception as e:
            logger.warning(f"Failed to parse datetime '{date_str}': {e}")
            return datetime.now()
