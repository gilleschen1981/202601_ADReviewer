"""Markdown Syntax Scanner - 检查 Markdown 语法错误"""

import re
from typing import List, Dict, Any
from .base import BaseScanner, ScannerIssue


class MarkdownSyntaxScanner(BaseScanner):
    r"""
    扫描常见的 Markdown 语法错误

    检查:
    1. ## 后面缺少空格 (##Header 应该是 ## Header)
    2. ** 粗体符号不匹配
    """

    def scan(self, parsed_pdf: Dict[str, Any]) -> List[ScannerIssue]:
        """扫描所有页面,查找 Markdown 语法错误"""
        issues = []

        # Pattern 1: ## 后面缺少空格
        header_pattern = re.compile(r'##[^\s#]')

        # Pattern 2: ** 不匹配 (单独的 ** 不是成对出现)
        # 这个比较复杂,先简化处理: 检查行中 ** 数量是否为偶数
        bold_pattern = re.compile(r'\*\*')

        for page_data in parsed_pdf['pages']:
            page_num = page_data['page_num']

            for block in page_data['text_blocks']:
                line_num = block['line_num']
                text = block['text']
                bbox = block.get('bbox')  # 获取 bbox

                # 检查 header 格式
                header_matches = header_pattern.finditer(text)
                for match in header_matches:
                    matched_str = match.group(0)

                    issue = self.create_issue(
                        page=page_num,
                        line=line_num,
                        object_content=matched_str,
                        issue_description=(
                            f"Markdown header '{matched_str}' is missing space after ##. "
                            f"Proper format requires a space between ## and header text."
                        ),
                        suggested_modification=(
                            f"Add space: {matched_str[0:2]} {matched_str[2:]}"
                        ),
                        score=6,  # 中等优先级,语法错误但通常不影响渲染
                        bbox=list(bbox) if bbox else None,
                        text_snippet=matched_str
                    )
                    issues.append(issue)

                # 检查 ** 匹配
                bold_matches = bold_pattern.findall(text)
                if len(bold_matches) % 2 != 0:
                    # ** 数量为奇数,说明不匹配
                    issue = self.create_issue(
                        page=page_num,
                        line=line_num,
                        object_content=text[:50] + '...' if len(text) > 50 else text,
                        issue_description=(
                            "Unmatched bold markers (**) in line. "
                            "Bold text should be enclosed with paired ** markers."
                        ),
                        suggested_modification=(
                            "Ensure all ** markers are properly paired for bold formatting"
                        ),
                        score=5,  # 中等优先级
                        bbox=list(bbox) if bbox else None,
                        text_snippet=text[:50] + '...' if len(text) > 50 else text
                    )
                    issues.append(issue)

        return issues
