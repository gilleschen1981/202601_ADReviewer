"""Sentence Punctuation Scanner - 检查句子结尾标点"""

import re
from typing import List, Dict, Any
from .base import BaseScanner, ScannerIssue


class SentencePunctuationScanner(BaseScanner):
    r"""
    扫描句子,检查结尾标点

    正则表达式: [^.!?]\s*$
    匹配: 行尾没有句号、问号或感叹号

    注意: 需要识别多行句子,避免误报
    """

    def scan(self, parsed_pdf: Dict[str, Any]) -> List[ScannerIssue]:
        """扫描所有页面,查找缺少结尾标点的句子"""
        issues = []

        # 检测模式: 行尾没有标点
        pattern = r'[^.!?。!?)\]}\s]\s*$'
        regex = re.compile(pattern)

        # 忽略的模式 (这些情况不需要句尾标点)
        ignore_patterns = [
            r'^\s*#',           # Markdown 标题
            r'^\s*[-*\d.]+\s',  # 列表项
            r'^\s*```',         # 代码块
            r'^\s*\|',          # 表格行
            r'^\s*>',           # 引用
            r'^\s*$',           # 空行
            r':\s*$',           # 冒号结尾 (通常是列表或定义的开始)
            r'^\.{3,}',         # 目录中的点状引导线 (Table of Contents dotted leaders)
            r'\.{5,}\s*\d+\s*$',  # 目录行,以点状引导线和页码结尾 (至少5个点)
            # 标题模式
            r'^(Option|Chapter|Section|Step|Phase|Stage)\s*\d+:',  # Option1:, Chapter 1:, etc.
            r'^\d+\.\s+[A-Z]',  # 1. Title, 2. Another
        ]

        for page_data in parsed_pdf['pages']:
            page_num = page_data['page_num']
            text_blocks = page_data['text_blocks']

            for i, block in enumerate(text_blocks):
                line_num = block['line_num']
                text = block['text'].strip()
                bbox = block.get('bbox')  # 获取 bbox

                # 跳过短行 (少于 10 个字符)
                if len(text) < 10:
                    continue

                # 检测可能的表格单元格内容
                # 特征: 较大缩进 + 较窄宽度 + 短文本
                is_likely_table_cell = False
                is_likely_heading = False

                if bbox:
                    x0, y0, x1, y1 = bbox
                    indent = x0 - 36.85  # 从标准左边距计算缩进
                    width = x1 - x0
                    height = y1 - y0

                    # 表格单元格: 明显缩进 + 较窄宽度 + 短文本
                    if indent > 70 and width < 250 and len(text) < 50:
                        is_likely_table_cell = True

                    # 标题: 较大字体(height > 12) + 从左边距开始 + 不太长
                    # 或者包含典型标题模式
                    if (height > 12 and abs(indent) < 10 and len(text) < 80):
                        is_likely_heading = True

                if is_likely_table_cell or is_likely_heading:
                    continue

                # 检查是否应该忽略
                # 注意: 有些模式需要匹配字符串开头(用match),有些需要匹配任意位置(用search)
                should_ignore = False
                for pattern in ignore_patterns:
                    # 如果模式包含 $ (匹配结尾),使用 search
                    if '$' in pattern:
                        if re.search(pattern, text):
                            should_ignore = True
                            break
                    else:
                        # 否则使用 match (匹配开头)
                        if re.match(pattern, text):
                            should_ignore = True
                            break

                if should_ignore:
                    continue

                # 检查当前行是否是某个句子的中间部分 (通过检查下一行是否继续)
                has_continuation = False
                if i + 1 < len(text_blocks):
                    next_text = text_blocks[i + 1]['text'].strip()
                    # 如果下一行以小写字母或连接词开头,说明当前行有延续
                    if next_text and (next_text[0].islower() or next_text.startswith(('and ', 'or ', 'but ', 'the ', 'to ', 'of ', 'in ', 'on ', 'at ', 'for '))):
                        has_continuation = True
                    # 如果当前行以介词或连接词结尾,很可能有延续(即使下一行大写开头)
                    elif text.split() and next_text:
                        last_word = text.split()[-1].lower().rstrip('.,!?;:')
                        if last_word in ('in', 'on', 'at', 'to', 'of', 'for', 'with', 'by', 'from', 'and', 'or', 'but', 'the', 'a', 'an'):
                            has_continuation = True
                    # 如果当前行看起来是不完整的短语(少于8个单词且没有标点),也可能有延续
                    elif len(text.split()) < 8 and not text[-1] in '.!?。!?)]}':
                        # 检查下一行是否在合理的位置继续(bbox横坐标接近)
                        if next_text and len(next_text.split()) >= 3:
                            has_continuation = True

                # 检查是否缺少句尾标点
                if regex.search(text) and not has_continuation:
                    # 检查是否是真正的句子 (包含动词或至少 5 个单词)
                    word_count = len(text.split())
                    if word_count >= 5:
                        issue = self.create_issue(
                            page=page_num,
                            line=line_num,
                            object_content=text[-50:] if len(text) > 50 else text,
                            issue_description=(
                                "Sentence appears to be missing ending punctuation. "
                                "Proper sentences should end with period (.), question mark (?), or exclamation mark (!)."
                            ),
                            suggested_modification=(
                                "Add appropriate ending punctuation: '.', '?', or '!'"
                            ),
                            score=5,  # 中等优先级
                            bbox=list(bbox) if bbox else None,
                            text_snippet=text[-50:] if len(text) > 50 else text
                        )
                        issues.append(issue)

        return issues
