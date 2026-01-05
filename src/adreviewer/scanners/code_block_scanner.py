"""Code Block Language Scanner - 检查代码块是否指定语言"""

import re
from typing import List, Dict, Any
from .base import BaseScanner, ScannerIssue


class CodeBlockLanguageScanner(BaseScanner):
    r"""
    扫描代码块,检查是否指定了编程语言

    正则表达式: ```\s*\n
    匹配: ``` 后面直接换行(没有语言标识)
    """

    def scan(self, parsed_pdf: Dict[str, Any]) -> List[ScannerIssue]:
        """扫描所有页面,查找未指定语言的代码块"""
        issues = []

        # 检测模式: ``` 开头,后面只有空白或直接结束(没有语言标识)
        # 注意: PDF 按行解析,每行不包含 \n,所以我们检查行是否匹配 ^```\s*$
        pattern = r'^\s*```\s*$'
        regex = re.compile(pattern)

        for page_data in parsed_pdf['pages']:
            page_num = page_data['page_num']

            for block in page_data['text_blocks']:
                line_num = block['line_num']
                text = block['text']
                bbox = block.get('bbox')  # 获取 bbox

                # 检查该行是否只包含 ``` 而没有语言标识
                if regex.match(text):
                    # 创建问题
                    issue = self.create_issue(
                        page=page_num,
                        line=line_num,
                        object_content=text.strip(),
                        issue_description=(
                            "Code block does not specify programming language. "
                            "This prevents syntax highlighting and reduces readability."
                        ),
                        suggested_modification=(
                            "Add language identifier after ```, e.g., ```python, ```javascript, ```bash"
                        ),
                        score=5,  # 中等优先级,影响可读性但不影响功能
                        bbox=list(bbox) if bbox else None,
                        text_snippet=text.strip()
                    )
                    issues.append(issue)

        return issues
