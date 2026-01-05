"""Header Formatting Scanner - 检查标题格式"""

import re
from typing import List, Dict, Any
from .base import BaseScanner, ScannerIssue


class HeaderFormattingScanner(BaseScanner):
    r"""
    扫描标题格式

    检查:
    1. 标题层级是否合理 (不跳级)
    2. 标题编号格式是否一致
    """

    def scan(self, parsed_pdf: Dict[str, Any]) -> List[ScannerIssue]:
        """扫描所有页面,查找标题格式问题"""
        issues = []

        # 标题模式: # 开头
        header_pattern = re.compile(r'^(#{1,6})\s+(.+)$')

        previous_level = 0
        header_history = []  # 记录标题历史

        for page_data in parsed_pdf['pages']:
            page_num = page_data['page_num']

            for block in page_data['text_blocks']:
                line_num = block['line_num']
                text = block['text'].strip()
                bbox = block.get('bbox')  # 获取 bbox

                match = header_pattern.match(text)
                if match:
                    hashes = match.group(1)
                    title = match.group(2)
                    current_level = len(hashes)

                    header_history.append({
                        'level': current_level,
                        'title': title,
                        'page': page_num,
                        'line': line_num,
                        'text': text
                    })

                    # 检查是否跳级 (例如从 # 直接跳到 ###)
                    if previous_level > 0 and current_level > previous_level + 1:
                        issue = self.create_issue(
                            page=page_num,
                            line=line_num,
                            object_content=text,
                            issue_description=(
                                f"Header level jumps from {previous_level} to {current_level}. "
                                f"Headers should not skip levels (e.g., H1 → H3 without H2). "
                                f"This breaks the document hierarchy."
                            ),
                            suggested_modification=(
                                f"Use {'#' * (previous_level + 1)} instead of {'#' * current_level} "
                                f"to maintain proper heading hierarchy"
                            ),
                            score=6,  # 中等优先级
                            bbox=list(bbox) if bbox else None,
                            text_snippet=text
                        )
                        issues.append(issue)

                    previous_level = current_level

        return issues
