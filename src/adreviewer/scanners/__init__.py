"""
Scanner modules for deterministic rule checking

Scanners perform 100% deterministic checks (regex, pattern matching, dictionary lookup)
without requiring LLM involvement, providing:
- Zero LLM cost
- 100% consistency
- Instant results
- Precise line/page location
"""

from .base import BaseScanner, ScannerIssue
from .link_validity_scanner import LinkValidityScanner
from .code_block_scanner import CodeBlockLanguageScanner
from .markdown_syntax_scanner import MarkdownSyntaxScanner
from .header_formatting_scanner import HeaderFormattingScanner
from .number_questions_scanner import NumberQuestionsScanner
from .sentence_punctuation_scanner import SentencePunctuationScanner
from .spelling_errors_scanner import SpellingErrorsScanner
from .typo_correction_scanner import TypoCorrectionScanner
from .scanner_factory import create_scanner, get_supported_scanner_rule_ids

__all__ = [
    'BaseScanner',
    'ScannerIssue',
    'LinkValidityScanner',
    'CodeBlockLanguageScanner',
    'MarkdownSyntaxScanner',
    'HeaderFormattingScanner',
    'NumberQuestionsScanner',
    'SentencePunctuationScanner',
    'SpellingErrorsScanner',
    'TypoCorrectionScanner',
    'create_scanner',
    'get_supported_scanner_rule_ids',
]
