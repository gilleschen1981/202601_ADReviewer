"""Typo Correction Scanner - 检查常见打字错误"""

import re
from typing import List, Dict, Any
from .base import BaseScanner, ScannerIssue


class TypoCorrectionScanner(BaseScanner):
    r"""
    扫描常见的打字错误和键盘误触错误

    检测:
    1. 键盘相邻键误触 (如 "teh" -> "the")
    2. 字母顺序错误 (如 "taht" -> "that")
    3. 重复输入错误 (如 "tthe" -> "the")
    4. 常见的中英文混用错误
    """

    # 常见打字错误映射 (重点是键盘误触和顺序错误)
    COMMON_TYPOS = {
        # 键盘相邻键误触
        'teh': 'the',
        'adn': 'and',
        'nad': 'and',
        'hte': 'the',
        'taht': 'that',
        'thta': 'that',
        'wiht': 'with',
        'wtih': 'with',
        'fro': 'for',
        'fo': 'for',
        'ont': 'not',
        'nto': 'not',

        # 字母顺序错误
        'recieve': 'receive',
        'beleive': 'believe',
        'acheive': 'achieve',
        'freind': 'friend',
        'thier': 'their',
        'befor': 'before',
        'agian': 'again',
        'sicne': 'since',

        # 重复字母错误
        'tthe': 'the',
        'annd': 'and',
        'iff': 'if',
        'orr': 'or',
        'butt': 'but',

        # 常见遗漏字母
        'dont': "don't",
        'doesnt': "doesn't",
        'didnt': "didn't",
        'cant': "can't",
        'wont': "won't",
        'shouldnt': "shouldn't",
        'wouldnt': "wouldn't",
        'couldnt': "couldn't",
        'isnt': "isn't",
        'arent': "aren't",
        'wasnt': "wasn't",
        'werent': "weren't",
        'hasnt': "hasn't",
        'havent': "haven't",
        'hadnt': "hadn't",
    }

    def scan(self, parsed_pdf: Dict[str, Any]) -> List[ScannerIssue]:
        """扫描所有页面,查找打字错误"""
        issues = []

        for page_data in parsed_pdf['pages']:
            page_num = page_data['page_num']

            for block in page_data['text_blocks']:
                line_num = block['line_num']
                text = block['text']
                bbox = block.get('bbox')  # 获取 bbox

                # 提取单词 (只考虑字母)
                words = re.findall(r'\b[a-zA-Z]+\b', text.lower())

                for word in words:
                    # 检查常见打字错误
                    if word in self.COMMON_TYPOS:
                        correct_word = self.COMMON_TYPOS[word]

                        issue = self.create_issue(
                            page=page_num,
                            line=line_num,
                            object_content=word,
                            issue_description=(
                                f"Typo detected: '{word}' should be '{correct_word}'. "
                                f"This is a common typing error that affects document quality."
                            ),
                            suggested_modification=(
                                f"Replace '{word}' with '{correct_word}'"
                            ),
                            score=6,  # 中等优先级
                            bbox=list(bbox) if bbox else None,
                            text_snippet=word
                        )
                        issues.append(issue)

                # 检查中英文混用空格问题 (常见打字错误)
                # 如: "这是一个test" 应该是 "这是一个 test"
                mixed_pattern = re.compile(r'[\u4e00-\u9fff][a-zA-Z]|[a-zA-Z][\u4e00-\u9fff]')
                mixed_matches = mixed_pattern.finditer(text)

                for match in mixed_matches:
                    matched_str = match.group(0)

                    issue = self.create_issue(
                        page=page_num,
                        line=line_num,
                        object_content=matched_str,
                        issue_description=(
                            f"Missing space between Chinese and English: '{matched_str}'. "
                            f"Add space for better readability."
                        ),
                        suggested_modification=(
                            f"Add space between Chinese and English characters"
                        ),
                        score=4,  # 较低优先级
                        bbox=list(bbox) if bbox else None,
                        text_snippet=matched_str
                    )
                    issues.append(issue)

        return issues
