"""Number Questions Scanner - 检查问题是否编号"""

import re
from typing import List, Dict, Any
from .base import BaseScanner, ScannerIssue


class NumberQuestionsScanner(BaseScanner):
    r"""
    扫描问题,检查是否编号

    正则表达式: ^\s*[?？]|[^0-9]\s*\?
    匹配: 行首直接是问号,或问号前没有数字
    """

    def scan(self, parsed_pdf: Dict[str, Any]) -> List[ScannerIssue]:
        """扫描所有页面,查找未编号的问题"""
        issues = []

        # 检测模式: 问号前没有数字编号
        # 匹配: 行首是问号,或问号前面不是数字
        pattern = r'^\s*[?？]|[^0-9]\s*[?？]'
        regex = re.compile(pattern)

        for page_data in parsed_pdf['pages']:
            page_num = page_data['page_num']
            text_blocks = page_data['text_blocks']

            for idx, block in enumerate(text_blocks):
                line_num = block['line_num']
                text = block['text']
                bbox = block.get('bbox')  # 获取 bbox

                # 检查是否包含问号
                if regex.search(text):
                    # 过滤条件：忽略过短的文本（可能是表格标题、标签等）
                    # 单词数少于3个的简短问题通常不需要编号
                    word_count = len(text.strip().split())
                    if word_count < 3:
                        continue

                    # 检查是否有编号格式 (如 "1. ", "Q1:", "问题1:")
                    has_numbering = bool(re.search(r'^\s*(\d+[.\):]|[Qq]\d+[:.]|问题\s*\d+[:.])', text))

                    if not has_numbering and ('?' in text or '?' in text):
                        # 检查是否是前一行的延续
                        is_continuation = False
                        if idx > 0:
                            prev_block = text_blocks[idx - 1]
                            prev_text = prev_block['text'].rstrip()

                            # 如果前一行以连字符、逗号、分号、冒号、"and"等结尾，或者不是句末标点，
                            # 则认为当前行可能是延续
                            continuation_patterns = [
                                r'[-,;:]\s*$',  # 以连字符、逗号、分号、冒号结尾
                                r'\b(and|or|but|with|for|to)\s*$',  # 以连词结尾
                                r'[^.!?。！？]\s*$'  # 不以句末标点结尾
                            ]

                            if any(re.search(p, prev_text) for p in continuation_patterns):
                                # 检查前一行是否有编号
                                prev_has_numbering = bool(re.search(
                                    r'^\s*(\d+[.\):]|[Qq]\d+[:.]|问题\s*\d+[:.：])',
                                    prev_text
                                ))
                                if prev_has_numbering:
                                    is_continuation = True

                        if not is_continuation:
                            # 创建问题
                            issue = self.create_issue(
                                page=page_num,
                                line=line_num,
                                object_content=text[:60] + '...' if len(text) > 60 else text,
                                issue_description=(
                                    "Question is not numbered. "
                                    "Numbering questions improves document organization and makes it easier to reference specific questions."
                                ),
                                suggested_modification=(
                                    "Add numbering before the question, e.g., '1. ', 'Q1: ', or '问题1: '"
                                ),
                                score=4,  # 中低优先级,影响组织性但不影响理解
                                bbox=list(bbox) if bbox else None,
                                text_snippet=text[:60] + '...' if len(text) > 60 else text
                            )
                            issues.append(issue)

        return issues
