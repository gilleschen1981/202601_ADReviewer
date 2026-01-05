"""规则整合器 - 识别并合并相似规则"""
import logging
from typing import List, Dict, Any, Tuple
from difflib import SequenceMatcher
from collections import defaultdict

from ..models.rules import Rule

logger = logging.getLogger(__name__)


class RuleConsolidator:
    """后处理规则整合器，识别并合并相似规则"""

    def __init__(
        self,
        gemini_client,
        similarity_threshold: float = 0.7,
        min_group_size: int = 2
    ):
        """
        初始化规则整合器

        Args:
            gemini_client: Gemini客户端用于LLM合并
            similarity_threshold: 相似度阈值 (0.0-1.0)
            min_group_size: 触发整合的最小规则组大小
        """
        self.gemini_client = gemini_client
        self.similarity_threshold = similarity_threshold
        self.min_group_size = min_group_size

    def consolidate_rules(
        self,
        rules: List[Rule]
    ) -> Tuple[List[Rule], Dict[str, Any]]:
        """
        整合相似规则为抽象规则

        Args:
            rules: 规则列表

        Returns:
            (consolidated_rules, metadata)
            - consolidated_rules: 整合后的规则列表
            - metadata: 整合统计信息
        """
        if len(rules) < self.min_group_size:
            logger.info(f"Skipping consolidation: only {len(rules)} rules")
            return rules, {
                'original_count': len(rules),
                'consolidated_count': len(rules),
                'merged_groups': []
            }

        logger.info(f"Starting consolidation of {len(rules)} rules")

        # 步骤1：按相似度分组
        rule_groups = self._group_by_similarity(rules)

        # 步骤2：合并每个组
        consolidated_rules = []
        merged_groups_info = []

        for group in rule_groups:
            if len(group) >= self.min_group_size:
                # 合并这个组
                logger.info(f"Merging group of {len(group)} similar rules")
                try:
                    merged_rule = self._merge_rule_group(group)
                    consolidated_rules.append(merged_rule)
                    merged_groups_info.append({
                        'original_ids': [r.id for r in group],
                        'merged_id': merged_rule.id,
                        'count': len(group)
                    })
                except Exception as e:
                    logger.error(f"Failed to merge rule group: {e}")
                    # 如果合并失败，保留原始规则
                    consolidated_rules.extend(group)
            else:
                # 组太小，保持原样
                consolidated_rules.extend(group)

        metadata = {
            'original_count': len(rules),
            'consolidated_count': len(consolidated_rules),
            'merged_groups': merged_groups_info,
            'reduction': len(rules) - len(consolidated_rules)
        }

        logger.info(
            f"Consolidation complete: {len(rules)} → {len(consolidated_rules)} rules "
            f"({metadata['reduction']} merged)"
        )

        return consolidated_rules, metadata

    def _group_by_similarity(
        self,
        rules: List[Rule]
    ) -> List[List[Rule]]:
        """
        按相似度对规则分组

        Returns:
            规则组列表，每组包含相似的规则
        """
        if not rules:
            return []

        # 首先按类别分组（不同类别的规则不合并）
        by_category = defaultdict(list)
        for rule in rules:
            by_category[rule.category].append(rule)

        # 在每个类别内找相似规则
        all_groups = []

        for category, category_rules in by_category.items():
            if len(category_rules) < self.min_group_size:
                # 规则太少，无法整合
                all_groups.extend([[r] for r in category_rules])
                continue

            # 构建相似度矩阵
            n = len(category_rules)
            similarity_matrix = [[0.0] * n for _ in range(n)]

            for i in range(n):
                for j in range(i + 1, n):
                    sim = self._compute_similarity(
                        category_rules[i],
                        category_rules[j]
                    )
                    similarity_matrix[i][j] = sim
                    similarity_matrix[j][i] = sim

            # 简单贪心聚类
            grouped = [False] * n
            groups = []

            for i in range(n):
                if grouped[i]:
                    continue

                # 以规则i开始新组
                group = [category_rules[i]]
                grouped[i] = True

                # 查找相似规则
                for j in range(i + 1, n):
                    if grouped[j]:
                        continue

                    # 检查规则j是否与当前组中的任意规则相似
                    is_similar = any(
                        similarity_matrix[k][j] >= self.similarity_threshold
                        for k in range(n) if grouped[k]
                    )

                    if is_similar:
                        group.append(category_rules[j])
                        grouped[j] = True

                groups.append(group)

            all_groups.extend(groups)

        logger.debug(f"Grouped {len(rules)} rules into {len(all_groups)} groups")
        return all_groups

    def _compute_similarity(
        self,
        rule1: Rule,
        rule2: Rule
    ) -> float:
        """
        计算两条规则的相似度

        使用加权组合：
        - 名称相似度 (30%)
        - 描述相似度 (50%)
        - 示例相似度 (20%)

        Returns:
            相似度分数 0.0-1.0
        """
        # 类别必须匹配（已在分组时过滤，这里双重检查）
        if rule1.category != rule2.category:
            return 0.0

        # 1. 名称相似度 (30%权重)
        name_sim = SequenceMatcher(
            None,
            rule1.name.lower(),
            rule2.name.lower()
        ).ratio()

        # 2. 描述相似度 (50%权重)
        desc_sim = self._keyword_overlap(
            rule1.description.lower(),
            rule2.description.lower()
        )

        # 3. 示例相似度 (20%权重)
        example_sim = self._example_similarity(
            rule1.examples,
            rule2.examples
        )

        total = 0.3 * name_sim + 0.5 * desc_sim + 0.2 * example_sim
        return total

    def _keyword_overlap(self, text1: str, text2: str) -> float:
        """
        计算关键词重叠相似度（Jaccard相似度）

        Returns:
            相似度分数 0.0-1.0
        """
        # 分词
        words1 = set(text1.split())
        words2 = set(text2.split())

        # 移除常见停用词
        stopwords = {
            '的', '是', '在', '和', '或', '与', '中', '对', '为', '有', '要', '应',
            'the', 'is', 'in', 'and', 'or', 'of', 'to', 'a', 'an', 'that', 'this'
        }
        words1 = words1 - stopwords
        words2 = words2 - stopwords

        if not words1 or not words2:
            return 0.0

        # Jaccard相似度
        intersection = len(words1 & words2)
        union = len(words1 | words2)

        return intersection / union if union > 0 else 0.0

    def _example_similarity(
        self,
        examples1: List,
        examples2: List
    ) -> float:
        """
        计算示例列表的相似度

        Returns:
            相似度分数 0.0-1.0
        """
        if not examples1 or not examples2:
            return 0.0

        # 比较每对示例
        max_sims = []
        for ex1 in examples1:
            ex1_text = f"{ex1.violation} {ex1.fix}".lower()

            best_sim = 0.0
            for ex2 in examples2:
                ex2_text = f"{ex2.violation} {ex2.fix}".lower()
                sim = SequenceMatcher(None, ex1_text, ex2_text).ratio()
                best_sim = max(best_sim, sim)

            max_sims.append(best_sim)

        return sum(max_sims) / len(max_sims) if max_sims else 0.0

    def _merge_rule_group(
        self,
        rule_group: List[Rule]
    ) -> Rule:
        """
        使用LLM合并一组相似规则为抽象规则

        Args:
            rule_group: 相似规则列表

        Returns:
            合并后的抽象规则
        """
        from ..prompts.consolidation_prompts import build_merge_prompt

        # 构建合并prompt
        prompt = build_merge_prompt(rule_group)

        # 调用Gemini
        try:
            response = self.gemini_client.generate_text(
                prompt=prompt,
                temperature=0.3,  # 低温度保证一致性
                response_format="application/json"
            )

            # 解析响应
            merged_data = self.gemini_client.validate_json_response(response)

            # 创建合并规则
            merged_rule = Rule.from_dict(merged_data)

            # 保留所有来源的可追溯性
            merged_rule = self._preserve_traceability(merged_rule, rule_group)

            # 确保置信度较高（合并自多条规则）
            if merged_rule.confidence is None or merged_rule.confidence < 0.8:
                merged_rule.confidence = 0.9

            return merged_rule

        except Exception as e:
            logger.error(f"LLM merge failed: {e}, keeping first rule from group")
            # 回退：返回第一条规则，但合并所有来源
            first_rule = rule_group[0]
            return self._preserve_traceability(first_rule, rule_group)

    def _preserve_traceability(
        self,
        merged_rule: Rule,
        original_rules: List[Rule]
    ) -> Rule:
        """
        确保所有来源引用从原始规则中保留

        Args:
            merged_rule: 新合并的规则
            original_rules: 被合并的原始规则列表

        Returns:
            包含所有来源的规则
        """
        # 收集所有唯一来源
        all_sources = []
        seen = set()

        for rule in original_rules:
            for source in rule.sources:
                # 使用 (page_id, comment_content) 作为唯一键
                key = (source.page_id, source.comment_content)
                if key not in seen:
                    all_sources.append(source)
                    seen.add(key)

        # 更新合并规则的来源
        merged_rule.sources = all_sources

        # 更新元数据以跟踪合并
        if merged_rule.metadata is None:
            merged_rule.metadata = {}

        merged_rule.metadata['merged_from'] = [r.id for r in original_rules]
        merged_rule.metadata['source_count'] = len(all_sources)
        merged_rule.metadata['unique_pages'] = len(set(s.page_id for s in all_sources))

        return merged_rule
