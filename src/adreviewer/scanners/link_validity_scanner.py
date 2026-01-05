"""Link Validity Scanner - 检查空链接"""

import re
from typing import List, Dict, Any
from .base import BaseScanner, ScannerIssue


class LinkValidityScanner(BaseScanner):
    r"""
    扫描 Markdown 格式的空链接

    正则表达式: \[([^\]]+)\]\(\s*\)
    匹配: [text]() 或 [text]( )
    """

    def scan(self, parsed_pdf: Dict[str, Any]) -> List[ScannerIssue]:
        """扫描所有页面,查找空链接"""
        issues = []

        # 使用规则中定义的 pattern,或使用默认 pattern
        pattern = self.pattern or r'\[([^\]]+)\]\(\s*\)'
        regex = re.compile(pattern)

        for page_data in parsed_pdf['pages']:
            page_num = page_data['page_num']

            for block in page_data['text_blocks']:
                line_num = block['line_num']
                text = block['text']
                bbox = block.get('bbox')  # 获取文本块的 bbox

                # 查找所有匹配
                matches = regex.finditer(text)

                for match in matches:
                    link_text = match.group(1)  # 链接文本
                    matched_str = match.group(0)  # 完整匹配

                    # 创建问题,传递 bbox 信息
                    issue = self.create_issue(
                        page=page_num,
                        line=line_num,
                        object_content=matched_str,
                        issue_description=(
                            f"Link '{link_text}' has empty URL. "
                            f"This prevents users from accessing related resources."
                        ),
                        suggested_modification=(
                            f"Provide a valid URL: [{link_text}](https://example.com)"
                        ),
                        score=9,  # 高优先级,因为链接完全不可用
                        bbox=list(bbox) if bbox else None,  # 传递 bbox
                        text_snippet=matched_str
                    )
                    issues.append(issue)

        return issues
