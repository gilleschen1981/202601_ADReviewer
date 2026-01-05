"""PDF文档审核器 - 核心审核逻辑"""
from pathlib import Path
from datetime import datetime
from typing import List, Dict, Any, Optional
import json
import logging

from ..models.review import Issue, ReviewResult
from ..models.rules import Rule
from ..clients.gemini_client import GeminiClient
from ..prompts.review_prompts import (
    build_pdf_review_prompt,
    build_technical_review_prompt,
    format_pdf_content_for_prompt
)
from .pdf_parser import PDFParser

logger = logging.getLogger(__name__)


class PDFReviewer:
    """PDF文档审核器"""

    def __init__(self, gemini_client: GeminiClient):
        self.gemini_client = gemini_client

    def review_pdf(
        self,
        pdf_path: str,
        rules: List[Rule],
        output_path: Optional[str] = None,
        max_rules: int = 300,
        enable_technical_review: bool = True,
        batch_size: Optional[int] = None
    ) -> ReviewResult:
        """
        审核PDF文档（使用tier-based review策略）

        Args:
            pdf_path: PDF文件路径
            rules: 审核规则列表
            output_path: 可选，审核结果输出路径
            max_rules: 每个tier的最大规则数量，默认300
            enable_technical_review: 是否启用技术架构审查，默认True
            batch_size: 批次大小（如果设置，每个tier内部将分批处理规则），默认None表示不分批

        Returns:
            ReviewResult对象
        """
        pdf_path = Path(pdf_path)
        logger.info(f"Starting PDF review: {pdf_path.name}")
        logger.info(f"Using {len(rules)} rules")
        if batch_size:
            logger.info(f"Batch size: {batch_size}")

        return self._review_pdf_by_tiers(
            pdf_path=pdf_path,
            rules=rules,
            output_path=output_path,
            max_rules=max_rules,
            enable_technical_review=enable_technical_review,
            batch_size=batch_size
        )

    def _parse_gemini_response(self, response: str) -> Dict[str, Any]:
        """
        解析Gemini返回的JSON响应

        Args:
            response: Gemini返回的原始文本

        Returns:
            解析后的字典
        """
        # 保存原始响应到文件以便调试
        try:
            debug_dir = Path("data/debug")
            debug_dir.mkdir(parents=True, exist_ok=True)
            debug_file = debug_dir / f"gemini_response_{datetime.now().strftime('%Y%m%d_%H%M%S')}.txt"
            with debug_file.open('w', encoding='utf-8') as f:
                f.write(response)
            logger.debug(f"Saved raw response to: {debug_file}")
        except Exception as e:
            logger.warning(f"Failed to save debug response: {e}")

        try:
            # 尝试提取JSON（可能被包裹在markdown代码块中）
            json_str = response.strip()

            # 移除可能的markdown代码块标记
            if json_str.startswith("```json"):
                json_str = json_str[7:]
            if json_str.startswith("```"):
                json_str = json_str[3:]
            if json_str.endswith("```"):
                json_str = json_str[:-3]

            json_str = json_str.strip()

            # 策略1: 直接解析
            try:
                data = json.loads(json_str)
                logger.info("Successfully parsed JSON response (direct parsing)")
                return data
            except json.JSONDecodeError as e:
                logger.warning(f"Direct JSON parsing failed: {e}")

                # 策略2: 尝试修复常见的JSON错误
                logger.info("Attempting to repair JSON...")
                repaired_json = self._repair_json(json_str, e)

                if repaired_json:
                    try:
                        data = json.loads(repaired_json)
                        logger.info("Successfully parsed JSON response (after repair)")
                        return data
                    except json.JSONDecodeError as e2:
                        logger.warning(f"Repaired JSON still invalid: {e2}")

                # 策略3: 使用json.JSONDecoder的更宽松模式
                logger.info("Attempting strict=False parsing...")
                try:
                    from json import JSONDecoder
                    decoder = JSONDecoder(strict=False)
                    data = decoder.decode(json_str)
                    logger.info("Successfully parsed JSON response (strict=False)")
                    return data
                except Exception as e3:
                    logger.warning(f"Strict=False parsing also failed: {e3}")

                raise e  # 重新抛出原始错误

        except json.JSONDecodeError as e:
            logger.error(f"Failed to parse Gemini response as JSON: {e}")
            logger.error(f"Error at position {e.pos}: line {e.lineno}, column {e.colno}")

            # 显示错误上下文
            if hasattr(e, 'pos') and e.pos:
                start = max(0, e.pos - 100)
                end = min(len(json_str), e.pos + 100)
                context = json_str[start:end]
                logger.error(f"Context around error: ...{context}...")

            logger.debug(f"First 1000 chars of response: {response[:1000]}")
            logger.debug(f"Last 1000 chars of response: {response[-1000:]}")

            # 返回空结果
            return {"issues": [], "summary": "JSON解析失败 - 请检查data/debug目录中的原始响应"}

    def _repair_json(self, json_str: str, error: json.JSONDecodeError) -> Optional[str]:
        """
        尝试修复常见的JSON错误

        Args:
            json_str: 原始JSON字符串
            error: JSONDecodeError异常

        Returns:
            修复后的JSON字符串，如果无法修复则返回None
        """
        try:
            # 如果是未终止字符串错误，尝试找到并修复
            if "Unterminated string" in str(error):
                logger.info("Detected unterminated string error, attempting to fix...")

                # 尝试在错误位置附近找到问题
                if hasattr(error, 'pos') and error.pos:
                    pos = error.pos

                    # 查找最近的未闭合引号
                    # 策略: 从错误位置往回找，寻找未配对的引号
                    substring = json_str[:pos]

                    # 统计引号数量（简单方法）
                    quote_count = substring.count('"') - substring.count('\\"')

                    # 如果引号数量是奇数，说明有未闭合的引号
                    if quote_count % 2 != 0:
                        logger.info(f"Found unclosed quote before position {pos}")
                        # 尝试在当前行末尾添加闭合引号
                        lines = json_str.split('\n')
                        current_line = json_str[:pos].count('\n')

                        if current_line < len(lines):
                            # 在当前行末尾添加引号
                            line = lines[current_line]
                            # 移除行尾可能的逗号或其他字符，添加引号和逗号
                            line = line.rstrip().rstrip(',') + '",'
                            lines[current_line] = line
                            repaired = '\n'.join(lines)
                            logger.info("Applied quote repair")
                            return repaired

                # 通用策略: 尝试找到所有未闭合的字符串并修复
                # 这个比较复杂，暂时先返回None

            # 其他类型的错误暂不处理
            return None

        except Exception as e:
            logger.warning(f"Failed to repair JSON: {e}")
            return None

    def _match_coordinates_to_issues(
        self,
        issues_data: List[Dict[str, Any]],
        parser: PDFParser,
        review_source: str = 'rule'
    ) -> List[Issue]:
        """
        将审核问题与PDF文本块坐标进行匹配

        Args:
            issues_data: Gemini返回的问题列表
            parser: PDFParser实例（已解析）

        Returns:
            包含坐标信息的Issue列表
        """
        issues = []

        for issue_data in issues_data:
            try:
                # 基本信息
                page = issue_data.get('page', 1)
                line = issue_data.get('line', 1)
                object_content = issue_data.get('object_content', '')

                # 尝试匹配坐标
                bbox = None
                text_snippet = object_content

                # 方法1: 使用页码和行号直接查找
                text_blocks = parser.get_text_at_location(page, line)
                if text_blocks:
                    # 使用第一个匹配的文本块
                    bbox = list(text_blocks[0].bbox)
                    logger.debug(f"Found bbox by page/line: {bbox}")
                else:
                    # 方法2: 使用文本搜索
                    logger.debug(f"No exact match for page={page}, line={line}, trying text search...")
                    search_results = parser.find_text_bbox(object_content, page_num=page)

                    if search_results:
                        # 使用第一个搜索结果
                        _, _, found_bbox = search_results[0]
                        bbox = list(found_bbox)
                        logger.debug(f"Found bbox by text search: {bbox}")
                    else:
                        logger.warning(
                            f"Could not find bbox for issue: page={page}, line={line}, "
                            f"text='{object_content[:30]}...'"
                        )

                # 创建Issue对象
                issue = Issue(
                    rule_id=issue_data.get('rule_id', 'unknown'),
                    rule_name=issue_data.get('rule_name', 'Unknown Rule'),
                    page=page,
                    line=line,
                    object_content=object_content,
                    issue_description=issue_data.get('issue_description', ''),
                    suggested_modification=issue_data.get('suggested_modification', ''),
                    score=issue_data.get('score', 5),
                    bbox=bbox,
                    text_snippet=text_snippet,
                    review_source=review_source
                )

                issues.append(issue)

            except Exception as e:
                logger.error(f"Failed to process issue: {e}, data: {issue_data}")
                continue

        return issues

    def _match_coordinates_to_technical_issues(
        self,
        issues_data: List[Dict[str, Any]],
        parser: PDFParser
    ) -> List[Issue]:
        """
        将技术审查问题与PDF文本块坐标进行匹配

        Args:
            issues_data: Gemini返回的技术问题列表
            parser: PDFParser实例（已解析）

        Returns:
            包含坐标信息的Issue列表
        """
        issues = []

        for issue_data in issues_data:
            try:
                # 基本信息
                page = issue_data.get('page', 1)
                line = issue_data.get('line', 1)
                object_content = issue_data.get('object_content', '')
                category = issue_data.get('category', 'architecture')
                severity = issue_data.get('severity', 'medium')

                # 尝试匹配坐标
                bbox = None
                text_snippet = object_content

                # 方法1: 使用页码和行号直接查找
                text_blocks = parser.get_text_at_location(page, line)
                if text_blocks:
                    bbox = list(text_blocks[0].bbox)
                    logger.debug(f"Found bbox by page/line: {bbox}")
                else:
                    # 方法2: 使用文本搜索
                    logger.debug(f"No exact match for page={page}, line={line}, trying text search...")
                    search_results = parser.find_text_bbox(object_content, page_num=page)

                    if search_results:
                        _, _, found_bbox = search_results[0]
                        bbox = list(found_bbox)
                        logger.debug(f"Found bbox by text search: {bbox}")
                    else:
                        logger.warning(
                            f"Could not find bbox for technical issue: page={page}, line={line}, "
                            f"text='{object_content[:30]}...'"
                        )

                # 创建Issue对象 (技术审查问题)
                issue = Issue(
                    rule_id=f"tech-{category}",
                    rule_name=f"技术审查 - {category}",
                    page=page,
                    line=line,
                    object_content=object_content,
                    issue_description=issue_data.get('issue_description', ''),
                    suggested_modification=issue_data.get('suggested_modification', ''),
                    score=issue_data.get('score', 5),
                    bbox=bbox,
                    text_snippet=text_snippet,
                    review_source='technical',
                    category=category,
                    severity=severity,
                    impact=issue_data.get('impact', '')
                )

                issues.append(issue)

            except Exception as e:
                logger.error(f"Failed to process technical issue: {e}, data: {issue_data}")
                continue

        return issues

    def _save_result(self, result: ReviewResult, output_path: str):
        """
        保存审核结果到JSON文件

        Args:
            result: ReviewResult对象
            output_path: 输出文件路径
        """
        output_path = Path(output_path)
        output_path.parent.mkdir(parents=True, exist_ok=True)

        with output_path.open('w', encoding='utf-8') as f:
            json.dump(result.to_dict(), f, ensure_ascii=False, indent=2, default=str)

        logger.info(f"Saved review result to: {output_path}")


    def _review_pdf_by_tiers(
        self,
        pdf_path: Path,
        rules: List[Rule],
        output_path: Optional[str],
        max_rules: int,
        enable_technical_review: bool,
        batch_size: Optional[int] = None
    ) -> ReviewResult:
        """
        使用基于tier的分层审核策略
        为每个tier单独调用LLM,使用专门的prompt模板

        Args:
            pdf_path: PDF文件路径
            rules: 所有规则列表
            output_path: 输出路径
            max_rules: 每个tier的最大规则数
            enable_technical_review: 是否启用技术审查
            batch_size: 批次大小（每个tier内部分批处理规则），默认None表示不分批

        Returns:
            ReviewResult对象
        """
        logger.info("Using tier-based review strategy")

        # 按tier分组规则
        rules_by_tier = self._group_rules_by_tier(rules)
        logger.info(f"Grouped rules into {len(rules_by_tier)} tiers: {list(rules_by_tier.keys())}")

        # 解析PDF一次,供所有tier复用
        logger.info("Parsing PDF...")
        with PDFParser(str(pdf_path)) as parser:
            parsed_pdf = parser.parse()
            pdf_metadata = parser.get_pdf_metadata()
            pdf_content = format_pdf_content_for_prompt(parsed_pdf)

            all_issues = []
            tier_summaries = {}

            # 按tier顺序审核: foundation -> content -> technical -> domain
            tier_order = ['foundation', 'content', 'technical', 'domain']
            for tier in tier_order:
                if tier not in rules_by_tier:
                    logger.info(f"No rules for tier '{tier}', skipping...")
                    continue

                tier_rules = rules_by_tier[tier]
                logger.info(f"Reviewing tier '{tier}' with {len(tier_rules)} rules...")

                # Foundation tier 使用三层架构
                if tier == 'foundation':
                    tier_issues, tier_summary = self._review_foundation_tier(
                        tier_rules, pdf_path, parsed_pdf, pdf_content, parser, max_rules, batch_size
                    )
                    all_issues.extend(tier_issues)
                    tier_summaries[tier] = tier_summary
                else:
                    # 其他tier使用标准LLM审核
                    tier_issues, tier_summary = self._review_tier_with_llm(
                        tier, tier_rules, pdf_path, parsed_pdf, pdf_content, parser, max_rules, batch_size
                    )
                    all_issues.extend(tier_issues)
                    tier_summaries[tier] = tier_summary

            # 技术架构审查(可选)
            technical_issues = []
            technical_summary = None
            technical_strengths = []

            if enable_technical_review:
                logger.info("Performing technical architecture review...")
                tech_prompt = build_technical_review_prompt(
                    pdf_filename=pdf_path.name,
                    total_pages=parsed_pdf['total_pages'],
                    pdf_content=pdf_content
                )

                tech_response = self.gemini_client.generate_text(
                    prompt=tech_prompt,
                    temperature=0,
                    max_output_tokens=8192,
                    response_format="application/json"
                )

                tech_data = self._parse_gemini_response(tech_response)
                technical_issues = self._match_coordinates_to_technical_issues(
                    tech_data.get('technical_issues', []),
                    parser
                )
                technical_summary = tech_data.get('summary', '')
                technical_strengths = tech_data.get('strengths', [])
                logger.info(f"Technical review completed: {len(technical_issues)} issues found")

            # 合并所有问题
            all_issues.extend(technical_issues)

            # 生成综合summary
            combined_summary = self._generate_combined_summary(tier_summaries, technical_summary)

            # 生成ReviewResult
            result = ReviewResult(
                pdf_filename=pdf_path.name,
                pdf_path=str(pdf_path.absolute()),
                reviewed_at=datetime.now(),
                rules_applied=[rule.id for rule in rules],
                total_issues=len(all_issues),
                total_pages=parsed_pdf['total_pages'],
                issues=all_issues,
                summary=combined_summary,
                pdf_metadata=pdf_metadata,
                technical_review_enabled=enable_technical_review,
                technical_summary=technical_summary,
                technical_strengths=technical_strengths
            )

            result.calculate_score_groups()
            result.calculate_source_groups()

            logger.info(f"Tier-based review completed: {result.total_issues} total issues")
            logger.info(f"Score groups: {result.issues_by_score}")
            logger.info(f"Source groups: {result.issues_by_source}")

        # 保存结果
        if output_path:
            self._save_result(result, output_path)

        return result

    def _group_rules_by_tier(self, rules: List[Rule]) -> Dict[str, List[Rule]]:
        """
        按tier分组规则

        Args:
            rules: 规则列表

        Returns:
            按tier分组的规则字典 {tier: [rules]}
        """
        rules_by_tier = {}
        for rule in rules:
            tier = rule.tier if hasattr(rule, 'tier') and rule.tier else 'foundation'
            if tier not in rules_by_tier:
                rules_by_tier[tier] = []
            rules_by_tier[tier].append(rule)
        return rules_by_tier

    def _run_scanners(
        self,
        scanner_rules: List[Rule],
        parsed_pdf: Dict
    ) -> List[Dict]:
        """
        运行 Pure Scanner 规则

        Args:
            scanner_rules: 需要使用 Scanner 检查的规则列表
            parsed_pdf: 解析后的 PDF 数据

        Returns:
            Scanner 发现的问题列表 (已转换为字典格式)
        """
        from adreviewer.scanners.scanner_factory import create_scanner

        all_scanner_issues = []

        for rule in scanner_rules:
            rule_dict = rule.to_dict()

            # 创建对应的 Scanner
            scanner = create_scanner(rule_dict)

            if scanner:
                logger.debug(f"Running scanner for rule: {rule.id}")
                try:
                    issues = scanner.scan(parsed_pdf)
                    # 转换为字典格式
                    issue_dicts = [issue.to_dict() for issue in issues]
                    all_scanner_issues.extend(issue_dicts)
                    logger.debug(f"  Found {len(issues)} issues for rule {rule.id}")
                except Exception as e:
                    logger.error(f"Scanner error for rule {rule.id}: {e}")
            else:
                # Scanner 未实现,记录警告
                logger.warning(f"Scanner not implemented for rule: {rule.id} (marked as pure scanner)")

        return all_scanner_issues

    def _review_tier_with_llm(
        self,
        tier: str,
        tier_rules: List[Rule],
        pdf_path: Path,
        parsed_pdf: Dict,
        pdf_content: str,
        parser,
        max_rules: int,
        batch_size: Optional[int] = None
    ) -> tuple[List[Dict], str]:
        """
        使用LLM审核单个tier(非foundation)

        Args:
            tier: tier名称
            tier_rules: 该tier的规则列表
            pdf_path: PDF路径
            parsed_pdf: 解析后的PDF数据
            pdf_content: PDF内容
            parser: PDF解析器
            max_rules: 最大规则数
            batch_size: 批次大小，如果设置则分批处理规则

        Returns:
            (issues列表, summary字符串)
        """
        # 如果不需要分批或规则数量不超过batch_size，使用原有逻辑
        if not batch_size or len(tier_rules) <= batch_size:
            return self._review_tier_single_batch(
                tier, tier_rules, pdf_path, parsed_pdf, pdf_content, parser, max_rules
            )

        # 分批处理规则
        logger.info(f"Tier '{tier}': Splitting {len(tier_rules)} rules into batches of {batch_size}")
        rule_batches = []
        for i in range(0, len(tier_rules), batch_size):
            batch = tier_rules[i:i + batch_size]
            rule_batches.append(batch)

        logger.info(f"Tier '{tier}': Processing {len(rule_batches)} batches")

        all_issues = []
        all_summaries = []

        # 遍历每个批次
        for batch_idx, rule_batch in enumerate(rule_batches, 1):
            logger.info(f"Tier '{tier}': Processing batch {batch_idx}/{len(rule_batches)} ({len(rule_batch)} rules)...")

            try:
                batch_issues, batch_summary = self._review_tier_single_batch(
                    tier, rule_batch, pdf_path, parsed_pdf, pdf_content, parser, len(rule_batch)
                )

                all_issues.extend(batch_issues)

                if batch_summary:
                    all_summaries.append(f"Batch {batch_idx}: {batch_summary}")

                logger.info(f"Tier '{tier}' batch {batch_idx} completed: {len(batch_issues)} issues found")

            except Exception as e:
                logger.error(f"Tier '{tier}' batch {batch_idx} failed: {e}")
                all_summaries.append(f"Batch {batch_idx}: Failed - {str(e)}")
                continue

        # 合并摘要
        combined_summary = "\n\n".join(all_summaries) if all_summaries else f"Tier '{tier}' batched review completed"

        logger.info(f"Tier '{tier}' review completed: {len(all_issues)} total issues found")
        return all_issues, combined_summary

    def _review_tier_single_batch(
        self,
        tier: str,
        tier_rules: List[Rule],
        pdf_path: Path,
        parsed_pdf: Dict,
        pdf_content: str,
        parser,
        max_rules: int
    ) -> tuple[List[Dict], str]:
        """
        使用LLM审核单个批次的tier规则（内部辅助方法）

        Args:
            tier: tier名称
            tier_rules: 该批次的规则列表
            pdf_path: PDF路径
            parsed_pdf: 解析后的PDF数据
            pdf_content: PDF内容
            parser: PDF解析器
            max_rules: 最大规则数

        Returns:
            (issues列表, summary字符串)
        """
        # 构建tier-specific prompt
        rules_dicts = [rule.to_dict() for rule in tier_rules]
        prompt = build_pdf_review_prompt(
            pdf_filename=pdf_path.name,
            total_pages=parsed_pdf['total_pages'],
            pdf_content=pdf_content,
            rules=rules_dicts,
            max_rules=max_rules,
            tier=tier  # 传入tier参数使用专门的模板
        )

        # 调用Gemini进行该tier的审核
        logger.info(f"Using tier-specific prompt template: {tier}")
        logger.info(f"Calling Gemini for tier '{tier}' review...")
        gemini_response = self.gemini_client.generate_text(
            prompt=prompt,
            temperature=0,
            max_output_tokens=8192,
            response_format="application/json"
        )

        # 解析响应
        review_data = self._parse_gemini_response(gemini_response)

        # 匹配坐标
        tier_issues = self._match_coordinates_to_issues(
            review_data.get('issues', []),
            parser,
            review_source='rule'
        )

        return tier_issues, review_data.get('summary', '')

    def _review_foundation_tier(
        self,
        tier_rules: List[Rule],
        pdf_path: Path,
        parsed_pdf: Dict,
        pdf_content: str,
        parser,
        max_rules: int,
        batch_size: Optional[int] = None
    ) -> tuple[List[Dict], str]:
        """
        使用三层架构审核Foundation tier

        Layer 1: Pure Scanner - 确定性规则,0 LLM成本
        Layer 2: Hybrid - Scanner找候选 + LLM裁决
        Layer 3: Pure LLM - 只有语义规则

        Args:
            tier_rules: foundation tier的规则列表
            pdf_path: PDF路径
            parsed_pdf: 解析后的PDF数据
            pdf_content: PDF内容
            parser: PDF解析器
            max_rules: 最大规则数
            batch_size: 批次大小，如果设置则在Layer 2+3中分批处理规则

        Returns:
            (issues列表, summary字符串)
        """
        logger.info("Foundation tier: Using three-layer architecture")

        # 按scanner_type分组规则
        pure_scanner_rules = []
        hybrid_rules = []
        llm_rules = []

        for rule in tier_rules:
            rule_dict = rule.to_dict()
            scanner_type = rule_dict.get('scanner', {}).get('type', 'llm')

            if scanner_type == 'pure':
                pure_scanner_rules.append(rule)
            elif scanner_type == 'hybrid':
                hybrid_rules.append(rule)
            else:  # 'llm' or missing
                llm_rules.append(rule)

        logger.info(f"  - Pure Scanner rules: {len(pure_scanner_rules)}")
        logger.info(f"  - Hybrid rules: {len(hybrid_rules)}")
        logger.info(f"  - Pure LLM rules: {len(llm_rules)}")

        all_issues = []
        layer_summaries = []

        # Layer 1: Pure Scanner (使用确定性 Scanner 检查)
        if pure_scanner_rules:
            logger.info(f"Layer 1 (Pure Scanner): Scanning with {len(pure_scanner_rules)} scanner rules")
            scanner_issues = self._run_scanners(pure_scanner_rules, parsed_pdf)
            all_issues.extend(scanner_issues)
            logger.info(f"Scanner completed: {len(scanner_issues)} issues found")

            if scanner_issues:
                scanner_summary = f"Scanner detected {len(scanner_issues)} issues across {len(pure_scanner_rules)} deterministic rules."
                layer_summaries.append(scanner_summary)

        # Layer 2 & 3: Hybrid + LLM (合并调用,使用foundation tier prompt)
        llm_reviewable_rules = hybrid_rules + llm_rules

        if llm_reviewable_rules:
            logger.info(f"Layer 2+3 (Hybrid + LLM): Reviewing {len(llm_reviewable_rules)} rules with LLM")

            # 如果不需要分批或规则数量不超过batch_size，使用原有逻辑
            if not batch_size or len(llm_reviewable_rules) <= batch_size:
                rules_dicts = [rule.to_dict() for rule in llm_reviewable_rules]
                prompt = build_pdf_review_prompt(
                    pdf_filename=pdf_path.name,
                    total_pages=parsed_pdf['total_pages'],
                    pdf_content=pdf_content,
                    rules=rules_dicts,
                    max_rules=max_rules,
                    tier='foundation'
                )

                logger.info("Using tier-specific prompt template: foundation")
                logger.info(f"Calling Gemini for foundation tier (Hybrid + LLM rules)...")
                gemini_response = self.gemini_client.generate_text(
                    prompt=prompt,
                    temperature=0,
                    max_output_tokens=8192,
                    response_format="application/json"
                )

                review_data = self._parse_gemini_response(gemini_response)

                llm_issues = self._match_coordinates_to_issues(
                    review_data.get('issues', []),
                    parser,
                    review_source='rule'
                )

                all_issues.extend(llm_issues)
                logger.info(f"Foundation LLM review completed: {len(llm_issues)} issues found")
                layer_summaries.append(review_data.get('summary', ''))

            else:
                # 分批处理LLM规则
                logger.info(f"Foundation Layer 2+3: Splitting {len(llm_reviewable_rules)} rules into batches of {batch_size}")
                rule_batches = []
                for i in range(0, len(llm_reviewable_rules), batch_size):
                    batch = llm_reviewable_rules[i:i + batch_size]
                    rule_batches.append(batch)

                logger.info(f"Foundation Layer 2+3: Processing {len(rule_batches)} batches")

                batch_summaries = []

                # 遍历每个批次
                for batch_idx, rule_batch in enumerate(rule_batches, 1):
                    logger.info(f"Foundation Layer 2+3: Processing batch {batch_idx}/{len(rule_batches)} ({len(rule_batch)} rules)...")

                    try:
                        rules_dicts = [rule.to_dict() for rule in rule_batch]
                        prompt = build_pdf_review_prompt(
                            pdf_filename=pdf_path.name,
                            total_pages=parsed_pdf['total_pages'],
                            pdf_content=pdf_content,
                            rules=rules_dicts,
                            max_rules=len(rule_batch),
                            tier='foundation'
                        )

                        gemini_response = self.gemini_client.generate_text(
                            prompt=prompt,
                            temperature=0,
                            max_output_tokens=8192,
                            response_format="application/json"
                        )

                        review_data = self._parse_gemini_response(gemini_response)

                        batch_issues = self._match_coordinates_to_issues(
                            review_data.get('issues', []),
                            parser,
                            review_source='rule'
                        )

                        all_issues.extend(batch_issues)

                        if review_data.get('summary'):
                            batch_summaries.append(f"Batch {batch_idx}: {review_data['summary']}")

                        logger.info(f"Foundation Layer 2+3 batch {batch_idx} completed: {len(batch_issues)} issues found")

                    except Exception as e:
                        logger.error(f"Foundation Layer 2+3 batch {batch_idx} failed: {e}")
                        batch_summaries.append(f"Batch {batch_idx}: Failed - {str(e)}")
                        continue

                # 合并批次摘要
                if batch_summaries:
                    layer_summaries.append("\n\n".join(batch_summaries))

        # 生成综合摘要
        summary = " ".join(layer_summaries) if layer_summaries else "Foundation tier review completed."

        logger.info(f"Foundation tier review completed: {len(all_issues)} total issues")
        return all_issues, summary

    def _generate_combined_summary(
        self,
        tier_summaries: Dict[str, str],
        technical_summary: Optional[str]
    ) -> str:
        """
        生成综合审核摘要

        Args:
            tier_summaries: 各tier的摘要
            technical_summary: 技术审查摘要

        Returns:
            综合摘要字符串
        """
        parts = []

        if tier_summaries:
            parts.append("## Tier-based Review Summary\n")
            for tier, summary in tier_summaries.items():
                if summary:
                    parts.append(f"**{tier.capitalize()} Tier**: {summary}\n")

        if technical_summary:
            parts.append(f"\n## Technical Review Summary\n{technical_summary}")

        return "\n".join(parts) if parts else "Review completed."


def load_rules_from_files(rules_dir: Path, tier: Optional[str] = None) -> List[Rule]:
    """
    从规则目录加载规则

    Args:
        rules_dir: 规则目录路径（包含tier规则文件：foundation_rules.json, content_rules.json等）
        tier: 可选，指定tier（foundation/content/technical/domain）

    Returns:
        规则列表
    """
    rules = []

    # Tier文件映射
    tier_files = {
        'foundation': 'foundation_rules.json',
        'content': 'content_rules.json',
        'technical': 'technical_rules.json',
        'domain': 'domain_rules.json'
    }

    if tier:
        # 只加载指定tier的规则
        if tier not in tier_files:
            logger.warning(f"Unknown tier: {tier}. Available tiers: {', '.join(tier_files.keys())}")
            return rules

        tier_file = rules_dir / tier_files[tier]
        if tier_file.exists():
            try:
                with tier_file.open('r', encoding='utf-8') as f:
                    data = json.load(f)
                    if isinstance(data, list):
                        rules.extend([Rule.from_dict(r) for r in data])
                    else:
                        rules.append(Rule.from_dict(data))
                logger.info(f"Loaded {len(rules)} rules from tier: {tier}")
            except Exception as e:
                logger.warning(f"Failed to load tier file {tier_file}: {e}")
        else:
            logger.warning(f"Tier file not found: {tier_file}")
    else:
        # 加载所有tier规则
        for tier_name, filename in tier_files.items():
            tier_file = rules_dir / filename
            if tier_file.exists():
                try:
                    with tier_file.open('r', encoding='utf-8') as f:
                        data = json.load(f)
                        if isinstance(data, list):
                            tier_rules = [Rule.from_dict(r) for r in data]
                            rules.extend(tier_rules)
                            logger.debug(f"Loaded {len(tier_rules)} rules from {filename}")
                        else:
                            rules.append(Rule.from_dict(data))
                except Exception as e:
                    logger.warning(f"Failed to load tier file {tier_file}: {e}")

    logger.info(f"Loaded {len(rules)} rules total")
    return rules


if __name__ == "__main__":
    # 测试代码
    logging.basicConfig(level=logging.INFO)

    # 需要先有测试PDF和规则文件
    print("Reviewer module loaded successfully")
