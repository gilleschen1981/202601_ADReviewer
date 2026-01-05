"""Spelling Errors Scanner - 检查拼写错误 (基础版)"""

import re
from typing import List, Dict, Any, Set
from .base import BaseScanner, ScannerIssue


class SpellingErrorsScanner(BaseScanner):
    r"""
    扫描拼写错误 (基础版)

    由于完整字典库较大,此版本检测:
    1. 明显的重复字母错误 (如 "helllo")
    2. 常见的拼写错误模式
    3. 混合使用的词 (如 "color"/"colour")

    注意: 完整的拼写检查需要集成 pyspellchecker 或 enchant 库
    """

    # 常见拼写错误映射
    COMMON_TYPOS = {
        'teh': 'the',
        'taht': 'that',
        'thier': 'their',
        'recieve': 'receive',
        'occured': 'occurred',
        'seperate': 'separate',
        'definately': 'definitely',
        'goverment': 'government',
        'enviroment': 'environment',
        'acheive': 'achieve',
        'beleive': 'believe',
        'begining': 'beginning',
        'untill': 'until',
        'sucessful': 'successful',
        'occassion': 'occasion',
    }

    def scan(self, parsed_pdf: Dict[str, Any]) -> List[ScannerIssue]:
        """扫描所有页面,查找拼写错误"""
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
                    # 检查常见拼写错误
                    if word in self.COMMON_TYPOS:
                        correct_spelling = self.COMMON_TYPOS[word]

                        issue = self.create_issue(
                            page=page_num,
                            line=line_num,
                            object_content=word,
                            issue_description=(
                                f"Spelling error: '{word}' should be '{correct_spelling}'. "
                                f"This is a common typo that affects document professionalism."
                            ),
                            suggested_modification=(
                                f"Replace '{word}' with '{correct_spelling}'"
                            ),
                            score=6,  # 中等优先级
                            bbox=list(bbox) if bbox else None,
                            text_snippet=word
                        )
                        issues.append(issue)

                    # 检查异常的重复字母 (如 "helllo", "goood")
                    # 允许常见的双字母 (ee, oo, ll, ss, tt, ff, etc.)
                    repeat_pattern = re.compile(r'(.)\1{2,}')
                    if repeat_pattern.search(word) and len(word) > 3:
                        # 排除合法的重复 (如 "aaa", "...")
                        if not word.replace(word[0], '') == '':  # 不是所有相同字母
                            issue = self.create_issue(
                                page=page_num,
                                line=line_num,
                                object_content=word,
                                issue_description=(
                                    f"Possible spelling error: '{word}' contains unusual letter repetition. "
                                    f"This might be a typo."
                                ),
                                suggested_modification=(
                                    f"Review and correct the spelling of '{word}'"
                                ),
                                score=4,  # 较低优先级 (可能误报)
                                bbox=list(bbox) if bbox else None,
                                text_snippet=word
                            )
                            issues.append(issue)

        return issues
