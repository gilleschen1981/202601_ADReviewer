"""规则生成器 - 从 Confluence 评论中提取并生成审核规则"""
import logging
import json
from typing import List, Dict, Any
from datetime import datetime

from ..models.confluence import ConfluencePage
from ..models.rules import Rule, RuleGenerationResult
from ..clients.gemini_client import GeminiClient

logger = logging.getLogger(__name__)


class RuleGenerator:
    """从 Confluence 评论中提取并生成审核规则"""

    def __init__(self, gemini_client: GeminiClient):
        """
        初始化规则生成器

        Args:
            gemini_client: Gemini 客户端实例
        """
        self.gemini_client = gemini_client
        logger.info("RuleGenerator initialized")

    def generate_from_pages(
        self, pages: List[ConfluencePage], batch_size: int = 100
    ) -> RuleGenerationResult:
        """
        分析所有页面的评论，生成规则

        Args:
            pages: Confluence 页面列表
            batch_size: 每批处理的评论数量，默认100条

        Returns:
            RuleGenerationResult: 包含 common 和 custom 规则的结果

        Raises:
            ValueError: 当页面列表为空或无评论时
        """
        if not pages:
            raise ValueError("Pages list is empty")

        logger.info(f"Generating rules from {len(pages)} pages")

        # 1. 提取所有评论及其上下文
        comments_with_context = self._extract_comments_context(pages)

        if not comments_with_context:
            logger.warning("No comments found in the pages")
            return RuleGenerationResult(
                rules=[],
                summary="未找到任何评论，无法生成规则",
                source_comments_count=0,
            )

        logger.info(f"Extracted {len(comments_with_context)} comments with context")

        # 1.5. 预过滤低质量评论（如果启用）
        from ..utils.config import get_config
        config = get_config()

        if config.enable_comment_filtering:
            from .comment_filter import CommentFilter

            comment_filter = CommentFilter(
                min_length=config.comment_min_length,
                min_words=config.comment_min_words,
                min_score=config.comment_filter_min_score
            )
            filtered_comments, rejected_comments = comment_filter.filter_comments(
                comments_with_context
            )

            logger.info(
                f"Filtered {len(filtered_comments)}/{len(comments_with_context)} comments "
                f"({len(rejected_comments)} rejected, "
                f"{len(rejected_comments)/len(comments_with_context)*100:.1f}%)"
            )

            if rejected_comments and logger.isEnabledFor(logging.DEBUG):
                logger.debug("Sample rejected comments:")
                for i, rej in enumerate(rejected_comments[:5], 1):
                    logger.debug(f"  {i}. {rej['content'][:50]}... (Score: {rej['score']}, Reasons: {rej['reasons']})")

            # 替换为过滤后的评论
            comments_with_context = filtered_comments

        if not comments_with_context:
            logger.warning("No comments passed quality filter")
            return RuleGenerationResult(
                rules=[],
                summary="所有评论都被质量过滤器拒绝",
                source_comments_count=0,
            )

        # 2. 分批处理评论，调用 Gemini 分析评论，提炼规则
        all_rules_data = []
        total_batches = (len(comments_with_context) + batch_size - 1) // batch_size

        logger.info(f"Processing {len(comments_with_context)} comments in {total_batches} batches of {batch_size}")

        for batch_idx in range(0, len(comments_with_context), batch_size):
            batch_end = min(batch_idx + batch_size, len(comments_with_context))
            batch_comments = comments_with_context[batch_idx:batch_end]
            batch_num = batch_idx // batch_size + 1

            logger.info(f"Processing batch {batch_num}/{total_batches} ({len(batch_comments)} comments)")

            try:
                rules_json = self.gemini_client.generate_rules_from_comments(
                    batch_comments
                )
                logger.debug(f"Batch {batch_num}: Received rules JSON: {rules_json[:500]}...")

                # 解析这一批的规则
                batch_data = self.gemini_client.validate_json_response(rules_json)
                batch_rules = batch_data.get("rules", [])

                # 调整 comment_index 以反映全局索引
                for rule in batch_rules:
                    if "sources" in rule:
                        for source in rule["sources"]:
                            if isinstance(source, dict) and "comment_index" in source:
                                source["comment_index"] += batch_idx

                all_rules_data.extend(batch_rules)
                logger.info(f"Batch {batch_num}: Extracted {len(batch_rules)} rules")

            except Exception as e:
                logger.error(f"Failed to generate rules from batch {batch_num}: {e}")
                # 继续处理下一批，而不是完全失败
                continue

        if not all_rules_data:
            logger.error("Failed to generate any rules from all batches")
            raise ValueError("No rules could be generated from comments")

        # 3. 合并所有规则并分类
        try:
            # 创建一个合并的 JSON 结构
            merged_json = json.dumps({
                "rules": all_rules_data,
                "summary": f"从 {len(comments_with_context)} 条评论中提取了 {len(all_rules_data)} 条规则（分 {total_batches} 批处理）"
            })

            result = self._parse_and_categorize_rules(
                merged_json, len(comments_with_context), comments_with_context
            )
            logger.info(
                f"Generated {result.total_rules} rules"
            )

            # 3. 规则整合（如果启用）
            if config.enable_rule_consolidation:
                logger.info("Starting rule consolidation...")
                from .rule_consolidator import RuleConsolidator

                consolidator = RuleConsolidator(
                    gemini_client=self.gemini_client,
                    similarity_threshold=config.rule_similarity_threshold,
                    min_group_size=config.consolidation_min_group_size
                )

                # 整合所有规则
                if result.rules:
                    consolidated_rules, meta = consolidator.consolidate_rules(
                        result.rules
                    )
                    logger.info(
                        f"Rules: {meta['original_count']} → "
                        f"{meta['consolidated_count']} "
                        f"({meta['reduction']} merged)"
                    )
                    result.rules = consolidated_rules
                    total_reduction = meta.get('reduction', 0)
                else:
                    total_reduction = 0
                if total_reduction > 0:
                    result.summary += (
                        f"\n整合: {total_reduction} 条相似规则被合并为更抽象的规则"
                    )

            logger.info(
                f"Final result: {result.total_rules} rules"
            )
            return result
        except Exception as e:
            logger.error(f"Failed to parse rules: {e}")
            raise

    def _extract_comments_context(
        self, pages: List[ConfluencePage]
    ) -> List[Dict[str, Any]]:
        """
        提取评论及其上下文信息

        Args:
            pages: 页面列表

        Returns:
            评论数据列表，每个元素包含：
            - page_title: 页面标题
            - page_id: 页面 ID
            - comment_content: 评论内容
            - comment_author: 评论作者
            - comment_created: 评论创建时间
            - context_snippet: 上下文片段
        """
        comments_data = []

        for page in pages:
            if not page.comments:
                continue

            for comment in page.comments:
                # 提取评论前后的文档内容作为上下文
                context_snippet = self._extract_context_snippet(
                    page.content, comment.content
                )

                comments_data.append({
                    "page_title": page.title,
                    "page_id": page.id,
                    "comment_content": comment.content,
                    "comment_author": comment.author,
                    "comment_created": comment.created.isoformat() if isinstance(comment.created, datetime) else str(comment.created),
                    "context_snippet": context_snippet,
                })

        return comments_data

    def _extract_context_snippet(
        self, page_content: str, comment_content: str, context_length: int = 200
    ) -> str:
        """
        提取评论相关的文档内容片段

        Args:
            page_content: 页面内容
            comment_content: 评论内容
            context_length: 上下文长度（字符数）

        Returns:
            上下文片段
        """
        # 简化实现：尝试在页面中找到评论提到的关键词
        # 提取评论中的关键短语（简单实现：取前几个词）
        comment_words = comment_content.split()[:5]

        # 尝试在页面内容中找到这些词
        for word in comment_words:
            if len(word) < 3:  # 跳过太短的词
                continue

            word_lower = word.lower()
            content_lower = page_content.lower()

            if word_lower in content_lower:
                # 找到关键词，提取上下文
                idx = content_lower.find(word_lower)
                start = max(0, idx - context_length // 2)
                end = min(len(page_content), idx + context_length // 2)

                snippet = page_content[start:end].strip()
                if start > 0:
                    snippet = "..." + snippet
                if end < len(page_content):
                    snippet = snippet + "..."

                return snippet

        # 如果没有找到关键词，返回页面开头
        if len(page_content) > context_length:
            return page_content[:context_length] + "..."
        return page_content

    def _parse_and_categorize_rules(
        self, rules_json: str, source_comments_count: int, comments_with_context: List[Dict[str, Any]]
    ) -> RuleGenerationResult:
        """
        解析 Gemini 返回的 JSON 并分类规则

        Args:
            rules_json: Gemini 返回的 JSON 字符串
            source_comments_count: 源评论数量
            comments_with_context: 评论上下文列表

        Returns:
            RuleGenerationResult: 分类后的规则结果
        """
        # 导入配置（用于置信度过滤）
        from ..utils.config import get_config
        config = get_config()

        # 验证并解析 JSON
        data = self.gemini_client.validate_json_response(rules_json)

        rules: List[Rule] = []

        # 解析规则列表
        rules_data = data.get("rules", [])
        summary = data.get("summary", "")

        for rule_data in rules_data:
            try:
                # 转换 examples 格式
                if "examples" in rule_data:
                    examples = []
                    for ex in rule_data["examples"]:
                        if isinstance(ex, dict):
                            examples.append(ex)
                    rule_data["examples"] = examples

                # 转换 sources 格式: comment_index -> RuleSource
                if "sources" in rule_data:
                    sources = []
                    for src in rule_data["sources"]:
                        if isinstance(src, dict) and "comment_index" in src:
                            # comment_index 从 1 开始，列表索引从 0 开始
                            idx = src["comment_index"] - 1
                            if 0 <= idx < len(comments_with_context):
                                comment = comments_with_context[idx]
                                sources.append({
                                    "page_id": comment.get("page_id", ""),
                                    "comment_content": comment.get("comment_content", "")
                                })
                    rule_data["sources"] = sources

                # 创建 Rule 对象
                rule = Rule.from_dict(rule_data)

                # 分配默认置信度（如果LLM未提供）
                if rule.confidence is None:
                    source_count = len(rule.sources)
                    if source_count >= 3:
                        rule.confidence = 0.8
                    elif source_count == 2:
                        rule.confidence = 0.6
                    else:
                        rule.confidence = 0.4
                    logger.debug(
                        f"Assigned default confidence {rule.confidence} to rule {rule.id} "
                        f"(based on {source_count} sources)"
                    )

                # 过滤低置信度规则
                if rule.confidence < config.rule_min_confidence:
                    logger.debug(
                        f"Filtered low-confidence rule: {rule.id} "
                        f"(confidence={rule.confidence:.2f} < threshold={config.rule_min_confidence})"
                    )
                    continue  # 跳过这条规则

                # 添加到规则列表
                rules.append(rule)

            except Exception as e:
                logger.warning(f"Failed to parse rule: {e}, data: {rule_data}")
                continue

        return RuleGenerationResult(
            rules=rules,
            summary=summary,
            source_comments_count=source_comments_count,
        )

