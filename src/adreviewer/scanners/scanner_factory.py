"""Scanner Factory - 根据规则创建对应的 Scanner"""

from typing import Dict, Any, Optional
from .base import BaseScanner
from .link_validity_scanner import LinkValidityScanner
from .code_block_scanner import CodeBlockLanguageScanner
from .markdown_syntax_scanner import MarkdownSyntaxScanner
from .header_formatting_scanner import HeaderFormattingScanner
from .number_questions_scanner import NumberQuestionsScanner
from .sentence_punctuation_scanner import SentencePunctuationScanner
from .spelling_errors_scanner import SpellingErrorsScanner
from .typo_correction_scanner import TypoCorrectionScanner


# Scanner 映射表: rule_id -> Scanner 类
SCANNER_REGISTRY = {
    'link-validity': LinkValidityScanner,
    'code-block-language': CodeBlockLanguageScanner,
    'markdown-syntax': MarkdownSyntaxScanner,
    'header-formatting': HeaderFormattingScanner,
    'number-questions': NumberQuestionsScanner,
    'sentence-punctuation': SentencePunctuationScanner,
    'spelling-errors': SpellingErrorsScanner,
    'typo-correction': TypoCorrectionScanner,
}


def create_scanner(rule: Dict[str, Any]) -> Optional[BaseScanner]:
    """
    根据规则创建对应的 Scanner

    Args:
        rule: 规则字典,必须包含 'id' 字段

    Returns:
        Scanner 实例,如果规则不支持 Scanner 则返回 None
    """
    rule_id = rule.get('id')

    if not rule_id:
        return None

    scanner_class = SCANNER_REGISTRY.get(rule_id)

    if not scanner_class:
        return None

    return scanner_class(rule)


def get_supported_scanner_rule_ids() -> list:
    """获取所有已实现 Scanner 的规则 ID 列表"""
    return list(SCANNER_REGISTRY.keys())
