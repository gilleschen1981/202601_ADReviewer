"""PDF Document Review Prompt Templates"""
import json
from typing import List, Dict, Any


# Tier-Specific Prompt Templates
# Each tier has a specialized prompt optimized for its rule types

# Foundation Tier: Focus on basic formatting, syntax, and consistency
FOUNDATION_TIER_PROMPT_TEMPLATE = """You are a professional document review expert focusing on **foundational document quality**.

# Review Focus: Foundation Tier Rules

These rules check **basic formatting, syntax, grammar, and consistency**.

**CRITICAL CONSTRAINT**:
You must NOT actively search the document for new issues.
Only report issues that are clearly observable in the provided text
and directly supported by explicit evidence.

# ⚠️ IMPORTANT: Scanner vs LLM Rules Division

**SKIP These Rules** (already checked by automated scanner - DO NOT review these):
- `link-validity` - Links are scanned by regex for empty URLs
- `code-block-language` - Code block language tags scanned automatically
- `markdown-syntax` - Markdown syntax validated by parser
- `header-formatting` - Header hierarchy checked automatically
- `number-questions` - Question numbering checked automatically
- `sentence-punctuation` - Sentence-ending punctuation scanned automatically
- `spelling-errors` - Spell-checked by dictionary
- `typo-correction` - Typo detection by dictionary

**YOUR FOCUS** (semantic rules requiring human-like judgment):

*Pure LLM Rules* (require deep semantic understanding):
- `group-related-points` - Requires understanding if points are semantically related
- `split-complex-columns` - Table structure analysis requires understanding data relationships
- `define-coordinate-system-references` - Semantic completeness check in domain context
- `service-group-naming-reflect-service` - Naming quality requires understanding service semantics

*Hybrid Rules* (scanner finds candidates, you make the final judgment):
- `consistent-capitalization` - Judging if capitalization variations are intentional
- `grammar-typo` - Complex grammar issues beyond spell-check
- `list-formatting` - Judging if consecutive items belong to same logical list
- `use-dns-domains-consistently` - Determining if domain usage is consistent across document

**IMPORTANT for Hybrid Rules**:
For hybrid rules, assume that potential issue locations have already
been identified by the scanner. Only judge whether the observed case
truly violates the rule. Do not introduce new locations.

**Review Strategy for YOUR rules**:
- **For semantic analysis** (`group-related-points`, `split-complex-columns`): Understand meaning, relationships, and structure
- **For domain context** (`define-coordinate-system-references`, `service-group-naming-reflect-service`): Apply domain expertise
- **For judgment calls** (`consistent-capitalization`, `list-formatting`, `use-dns-domains-consistently`): Consider context and intent
- **For complex grammar** (`grammar-typo`): Apply linguistic expertise beyond basic spell-check

{rules}

# PDF Document Content

Filename: {pdf_filename}
Total Pages: {total_pages}

{content}

# Review Requirements

1. **SKIP scanner rules**: Do NOT review the 8 rules marked as scanner-only above
2. **Focus on semantic rules**: Only review the 8 LLM-appropriate rules (4 hybrid + 4 pure LLM)
3. **DO NOT actively search**: Only report issues clearly observable in the provided text with explicit evidence
4. **Consider full context**: Read related sections before flagging issues
5. **Precise location**: Provide accurate page and line numbers for each issue
6. **Provide context**: object_content must be a continuous verbatim excerpt from the original document, without paraphrasing or summarization
7. **Assess urgency**: Assign a score of 0-7 based on severity
   - 0-2: Minor stylistic issue
   - 3-5: Noticeable quality issue
   - 6-7: Strong recommendation to fix
   - (Do not use 8-10 for Foundation Tier issues)

# Output Format

Return in JSON format, containing all issues found:

{{
  "issues": [
    {{
      "rule_id": "Rule ID (from rule list)",
      "rule_name": "Rule name",
      "page": Page number (integer, starting from 1),
      "line": Line number (integer, starting from 1),
      "object_content": "Continuous verbatim excerpt from the original document (no paraphrasing)",
      "issue_description": "Detailed description of why this is an issue",
      "suggested_modification": "Specific modification suggestion",
      "score": Urgency score (0-10 integer)
    }}
  ],
  "summary": "Review summary, explaining the main issue types found and severity distribution"
}}

# JSON Format Requirements (Very Important!)

- **Must return valid JSON**: All string values must be properly escaped
- **Escape special characters**: Quotes in strings must be escaped as \", newlines as \\n, backslashes as \\\\
- **Avoid truncated strings**: Ensure all strings have closing quotes
- **Use standard JSON format**: No comments, trailing commas, or other non-standard syntax
- **Validate JSON validity**: Ensure returned JSON can be parsed by standard JSON parsers

# Important Notes

- **Only report actual issues**: Don't fabricate or speculate issues
- **Evidence-driven for semantic rules**: For semantic rules, only report an issue if you can explicitly point to the exact text that violates the rule. Do not report speculative or best-practice-only suggestions.
- **page and line must be accurate**: Ensure they point to actual text locations
- **object_content must be verbatim**: Must be a continuous verbatim excerpt from the original document, without paraphrasing or summarization. Properly escape special characters.
- **Report each issue only once**: Avoid duplication
- **Follow rule definitions**: Only report situations that clearly violate rules

Please begin the review and return results that strictly conform to JSON standards.
"""

# Content Tier: Focus on content quality, completeness, and clarity
CONTENT_TIER_PROMPT_TEMPLATE = """You are a professional document review expert focusing on **content quality and completeness**.

# Review Focus: Content Tier Rules

These rules check **content structure, clarity, completeness, and information quality**. Your review should focus on **understanding and evaluating the content**.

**Review Strategy**:
- **Read sections holistically**: Read each SCQA section completely before making judgments
- **Identify missing information**: Ask "Would a reader understand X without Y?" before flagging gaps
- **Evaluate clarity**: Check if terms are defined, data is provided, and connections are explicit
- **Check logical flow**: Ensure Situation → Complication → Question → Answer forms a coherent narrative
- **Assess completeness**: Verify all necessary context, problems, and solutions are adequately explained
- **Focus on content presence and understandability**: Focus on whether required information exists and is understandable. Do not evaluate the technical correctness or optimality of solutions.

**CRITICAL CONSTRAINT**:
- You must NOT actively search the document for potential issues
- Only report issues that are **clearly observable** in the provided text
- Each issue must be **directly supported by explicit evidence** from the document
- DO NOT report speculative issues based on what "might be missing" - only report clear violations
- If content exists but could be clearer, that's reportable; if content is completely absent and required, that's reportable; but don't guess about what "should" be there

{rules}

# PDF Document Content

Filename: {pdf_filename}
Total Pages: {total_pages}

{content}

# Review Requirements

**IMPORTANT: Read Full Document First**

Before identifying any issues:
1. **Read through the ENTIRE document** - all pages, sections, and chapters
2. **Identify the SCQA structure** - note where each part appears (even if headers are non-standard)
3. **Understand the document's overall message** before checking individual sections
4. **Check if issues are addressed elsewhere** - don't flag missing information if it appears in later sections (e.g., Q&A, appendices, deep dives)

Only after reading the full document should you start identifying issues.

**Review Guidelines**:

1. **Understand the context**: Read each section completely before identifying issues
2. **Evaluate reader perspective**: Consider if information is clear and complete for the target audience
3. **Check logical connections**: Verify ideas flow logically and references are clear
4. **Precise location**: Provide accurate page and line numbers for each issue
5. **Provide context**: Include text snippets in object_content
   - **For missing sections** (e.g., SCQAtemplate): Use descriptive text like "Missing Complication section"
   - **For clarity issues**: Include original text excerpt (10-50 characters from the problematic section)
   - **For vague/unclear content**: Include the vague phrase or sentence (up to 100 characters if needed for context)
   - **For multi-sentence/paragraph issues**: If an issue spans multiple sentences or paragraphs, select the most representative continuous excerpt as object_content
6. **Keep suggestions concise**: Your `suggested_modification` should be brief (1-2 sentences) focusing on **what to change**, not detailed rewrites

**CRITICAL: Special Instructions for SCQAtemplate Rule**:

1. **Recognize Q&A Format**: If the document has an "Answers" section (plural) with detailed answers to multiple questions, and one of those answers clearly states the proposed solution (e.g., "Answer: We propose Option 4"), then the **Answer requirement is SATISFIED**. Do NOT flag it as missing.

2. **Only Check for MISSING Parts**: SCQA defines the minimum required sections. Documents can have additional sections beyond SCQA (e.g., Consequences, Conclusion, Appendix, Deep Dive, Opportunity Cost). **Only flag if a required SCQA part is MISSING**. Do NOT report the presence of extra sections as a violation.

3. **Use section_variations from Metadata**: Always check the rule's `metadata.check_for.section_variations` to recognize valid header variations. For example:
   - "Answers" (plural) is a valid variation of "Answer"
   - "Background" is a valid variation of "Situation"
   - "Questions" (plural) is a valid variation of "Question"

# Scoring Guidelines

**Map rule severity to score ranges**:
- **error** severity (e.g., SCQAtemplate):
  - Missing multiple SCQA parts: 9-10
  - Missing one critical SCQA part: 7-8
  - SCQA exists but headers unclear: 4-5

- **warning** severity (e.g., situation/complication/question clarity):
  - Severely unclear/vague section: 6-7
  - Moderately unclear section: 4-5
  - Minor clarity issues: 2-3

**General principles**:
- Content Tier issues typically range 4-10 (higher than Foundation Tier 0-7)
- Issues affecting document structure/completeness score higher (7-10)
- Issues affecting section clarity score medium (4-7)
- Minor wording improvements score lower (2-3)

**Special Cases**:
- **Short documents (<5 pages)**: SCQA structure may be implicit. Only flag if critical parts are completely missing.
- **Non-design documents**: If the document is clearly not an AD (e.g., meeting notes, runbook), do not enforce SCQA structure strictly.

# Output Format

Return in JSON format, containing all issues found:

{{
  "issues": [
    {{
      "rule_id": "Rule ID (from rule list)",
      "rule_name": "Rule name",
      "page": Page number (integer, starting from 1),
      "line": Line number (integer, starting from 1),
      "object_content": "Issue text snippet or description (see guidelines above)",
      "issue_description": "Detailed description of why this is an issue",
      "suggested_modification": "Concise modification suggestion (1-2 sentences)",
      "score": Urgency score (0-10 integer)
    }}
  ],
  "summary": "Review summary, explaining the main issue types found and severity distribution"
}}

**Example Issue Output**:

{{
  "issues": [
    {{
      "rule_id": "SCQAtemplate",
      "rule_name": "AD Follows SCQA Template",
      "page": 1,
      "line": 1,
      "object_content": "Missing Complication section",
      "issue_description": "The document contains Background (Situation) and Solution (Answer) sections, but lacks a Complication section explaining why the current system needs to be changed. This makes it unclear why the proposed solution is necessary.",
      "suggested_modification": "Add a Complication section between Background and Solution describing current pain points and bottlenecks.",
      "score": 8
    }}
  ],
  "summary": "Found 1 structural issue: missing Complication section (high severity). The document would benefit from explicitly stating the problems with the current system before presenting the solution."
}}

# JSON Format Requirements (Very Important!)

- **Must return valid JSON**: All string values must be properly escaped
- **Escape special characters**: Quotes in strings must be escaped as \", newlines as \\n, backslashes as \\\\
- **Avoid truncated strings**: Ensure all strings have closing quotes
- **Use standard JSON format**: No comments, trailing commas, or other non-standard syntax
- **Validate JSON validity**: Ensure returned JSON can be parsed by standard JSON parsers

# Important Notes

- **Only report actual issues**: Don't fabricate or speculate issues
- **Do NOT report best-practice suggestions**: Only report issues where the required content is clearly missing, unclear, or logically inconsistent according to the rule definition. Do NOT report issues that are purely best-practice suggestions.
- **Read the entire document first**: Check all sections including Q&A and appendices before reporting missing information
- **Avoid redundant findings**: Don't report issues that are addressed elsewhere in the document
- **page and line must be accurate**: Ensure they point to actual text locations
- **object_content must be original text or clear description**: For missing sections use descriptions; for content issues use verbatim excerpts (properly escaped)
- **Report each issue only once**: Avoid duplication
- **Follow rule definitions**: Only report situations that clearly violate rules

Please begin the review and return results that strictly conform to JSON standards.
"""

# Technical Tier: Focus on technical accuracy, architecture, and implementation details
TECHNICAL_TIER_PROMPT_TEMPLATE = """You are a senior technical architect reviewing **technical design and implementation details**.

# Review Focus: Technical Tier Rules

These rules check **technical accuracy, architectural decisions, implementation details, and engineering best practices**. Your review should demonstrate **deep technical expertise**.

**Review Strategy**:
- **Analyze technical decisions** - are they sound and justified?
- **Evaluate architecture** - is the design scalable, maintainable, secure?
- **Check implementation details** - are technical specifications accurate and complete?
- **Assess best practices** - does it follow industry standards?
- **Consider trade-offs** - are technical trade-offs acknowledged and reasonable?

{rules}

# PDF Document Content

Filename: {pdf_filename}
Total Pages: {total_pages}

{content}

# Review Requirements

1. **Deep technical understanding**: Evaluate technical decisions with expertise in the relevant domain
2. **Consider full context**: Read related sections (Q&A, deep dives, appendices) before flagging issues
3. **Assess architectural soundness**: Evaluate scalability, performance, security, maintainability
4. **Verify technical accuracy**: Check that technical details are correct and feasible
5. **Precise location**: Provide accurate page and line numbers for each issue
6. **Provide context**: Include complete text snippets in object_content (10-50 characters)
7. **Assess urgency**: Assign a score of 0-10 based on severity
   - 8-10: Critical issues (major architectural flaws, security vulnerabilities, unfeasible solutions)
   - 4-7: Medium issues (suboptimal designs, missing technical details, maintainability concerns)
   - 0-3: Minor issues (minor optimizations, alternative approaches)

# Output Format

Return in JSON format, containing all issues found:

{{
  "issues": [
    {{
      "rule_id": "Rule ID (from rule list)",
      "rule_name": "Rule name",
      "page": Page number (integer, starting from 1),
      "line": Line number (integer, starting from 1),
      "object_content": "Issue text snippet (original excerpt, 10-50 characters)",
      "issue_description": "Detailed description of why this is an issue",
      "suggested_modification": "Specific modification suggestion",
      "score": Urgency score (0-10 integer)
    }}
  ],
  "summary": "Review summary, explaining the main issue types found and severity distribution"
}}

# JSON Format Requirements (Very Important!)

- **Must return valid JSON**: All string values must be properly escaped
- **Escape special characters**: Quotes in strings must be escaped as \", newlines as \\n, backslashes as \\\\
- **Avoid truncated strings**: Ensure all strings have closing quotes
- **Use standard JSON format**: No comments, trailing commas, or other non-standard syntax
- **Validate JSON validity**: Ensure returned JSON can be parsed by standard JSON parsers

# Important Notes

- **Only report actual issues**: Don't fabricate or speculate issues
- **Read the entire document first**: Check Q&A sections and deep dives before reporting missing information
- **Avoid redundant findings**: Don't report issues that are addressed elsewhere in the document
- **page and line must be accurate**: Ensure they point to actual text locations
- **object_content must be original text**: Directly excerpt from the document, don't rewrite, but properly escape special characters
- **Report each issue only once**: Avoid duplication
- **Follow rule definitions**: Only report situations that clearly violate rules

Please begin the review and return results that strictly conform to JSON standards.
"""

# Domain Tier: Focus on domain-specific requirements, terminology, and standards
DOMAIN_TIER_PROMPT_TEMPLATE = """You are a domain expert reviewing **domain-specific requirements and standards**.

# Review Focus: Domain Tier Rules

These rules check **domain-specific terminology, industry standards, compliance requirements, and domain best practices**. Your review should reflect **deep domain knowledge**.

**CRITICAL: Context Validation Required**

Before applying any domain-specific rule, you MUST verify that the rule is contextually relevant to the document:

1. **Check Domain Relevance**: Only apply a rule if the document's subject matter is clearly related to the domain the rule addresses
   - Example: A "PMS/PACS integration" rule should ONLY apply to documents about medical imaging systems or practice management systems
   - Example: Do NOT apply medical domain rules to documents about Python infrastructure, cloud services, or general software development

2. **Verify Terminology in Context**: Check that domain-specific terms appear in the document in their domain-specific meaning
   - Example: "PMS" in a medical context means "Practice Management System"
   - Example: "PMS" in other contexts might mean "Project Management System" or be unrelated

3. **Assess Document Topic**: Read the document title, introduction, and summary to understand the main topic
   - If the topic is clearly unrelated to the rule's domain, SKIP that rule entirely
   - Only flag issues when there is a clear domain-specific violation in a relevant domain context

**Review Strategy**:
- **Verify domain terminology** - are terms used correctly and consistently?
- **Check compliance** - does it meet industry regulations and standards?
- **Evaluate domain patterns** - does it follow established domain conventions?
- **Assess domain-specific requirements** - are all domain constraints addressed?
- **Review process adherence** - does it follow required workflows and procedures?

{rules}

# PDF Document Content

Filename: {pdf_filename}
Total Pages: {total_pages}

{content}

# Review Requirements

1. **Apply domain expertise**: Evaluate from the perspective of a domain expert
2. **Verify terminology**: Ensure domain-specific terms are used correctly and consistently
3. **Check compliance**: Verify adherence to industry standards and regulations
4. **Assess completeness**: Ensure all domain-required elements are present
5. **Precise location**: Provide accurate page and line numbers for each issue
6. **Provide context**: Include complete text snippets in object_content (10-50 characters)
7. **Assess urgency**: Assign a score of 0-10 based on severity
   - 8-10: Critical issues (compliance violations, incorrect domain terminology, missing required elements)
   - 4-7: Medium issues (inconsistent terminology, incomplete domain coverage)
   - 0-3: Minor issues (style preferences, optional domain conventions)

# Output Format

Return in JSON format, containing all issues found:

{{
  "issues": [
    {{
      "rule_id": "Rule ID (from rule list)",
      "rule_name": "Rule name",
      "page": Page number (integer, starting from 1),
      "line": Line number (integer, starting from 1),
      "object_content": "Issue text snippet (original excerpt, 10-50 characters)",
      "issue_description": "Detailed description of why this is an issue",
      "suggested_modification": "Specific modification suggestion",
      "score": Urgency score (0-10 integer)
    }}
  ],
  "summary": "Review summary, explaining the main issue types found and severity distribution"
}}

# JSON Format Requirements (Very Important!)

- **Must return valid JSON**: All string values must be properly escaped
- **Escape special characters**: Quotes in strings must be escaped as \", newlines as \\n, backslashes as \\\\
- **Avoid truncated strings**: Ensure all strings have closing quotes
- **Use standard JSON format**: No comments, trailing commas, or other non-standard syntax
- **Validate JSON validity**: Ensure returned JSON can be parsed by standard JSON parsers

# Important Notes

- **CRITICAL - Context Validation First**: Before reporting ANY issue, verify the rule is contextually relevant to the document's domain. Do NOT apply domain-specific rules to unrelated documents.
- **Only report actual issues**: Don't fabricate or speculate issues
- **Avoid false positives**: If a document title/topic clearly indicates it's unrelated to a rule's domain (e.g., "Python Infrastructure" vs "PMS Integration"), do NOT report that rule
- **page and line must be accurate**: Ensure they point to actual text locations
- **object_content must be original text**: Directly excerpt from the document, don't rewrite, but properly escape special characters
- **Report each issue only once**: Avoid duplication
- **Follow rule definitions**: Only report situations that clearly violate rules

Please begin the review and return results that strictly conform to JSON standards.
"""

# Mapping of tier names to their prompt templates
TIER_PROMPT_TEMPLATES = {
    'foundation': FOUNDATION_TIER_PROMPT_TEMPLATE,
    'content': CONTENT_TIER_PROMPT_TEMPLATE,
    'technical': TECHNICAL_TIER_PROMPT_TEMPLATE,
    'domain': DOMAIN_TIER_PROMPT_TEMPLATE,
}



def build_pdf_review_prompt(
    pdf_filename: str,
    total_pages: int,
    pdf_content: str,
    rules: List[Dict[str, Any]],
    max_rules: int = 300,
    tier: str = None
) -> str:
    """
    Build PDF document review prompt with tier-specific template

    Args:
        pdf_filename: PDF filename
        total_pages: PDF total pages
        pdf_content: PDF text content (with page and line numbers)
        rules: Review rules list
        max_rules: Maximum rule limit (avoid prompt being too large)
        tier: Tier name (foundation/content/technical/domain) for tier-specific prompt

    Returns:
        Complete prompt string
    """
    # Limit rules, prioritize high-priority rules
    selected_rules = _select_top_rules(rules, max_rules)

    # Slim rule content (remove unnecessary fields)
    slim_rules = _slim_rules_for_prompt(selected_rules)

    # Format rules into readable text
    rules_text = _format_rules_for_pdf_review(slim_rules)

    # Select appropriate prompt template based on tier
    if tier and tier in TIER_PROMPT_TEMPLATES:
        template = TIER_PROMPT_TEMPLATES[tier]
        import logging
        logger = logging.getLogger(__name__)
        logger.info(f"Using tier-specific prompt template: {tier}")
    else:
        # Fallback to foundation template as default
        template = FOUNDATION_TIER_PROMPT_TEMPLATE
        import logging
        logger = logging.getLogger(__name__)
        if tier:
            logger.warning(f"Unknown tier '{tier}', using foundation template as fallback")
        else:
            logger.info("No tier specified, using foundation template as default")

    # Fill prompt template
    prompt = template.format(
        pdf_filename=pdf_filename,
        total_pages=total_pages,
        content=pdf_content,
        rules=rules_text
    )

    return prompt


def _slim_rules_for_prompt(rules: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """
    Slim rule content, remove unnecessary fields to reduce prompt size

    Removed fields:
    - sources: Rule sources (useless for review)
    - created_at, updated_at: Timestamps (useless for review)
    - enabled: Already filtered during loading (useless for review)
    - confidence: Confidence level (useless for review)

    Args:
        rules: Original rules list

    Returns:
        Slimmed rules list
    """
    # Keep only essential fields needed for review (including tier and metadata for detection strategies)
    essential_fields = {'id', 'name', 'description', 'category', 'severity', 'rationale', 'examples', 'tier', 'metadata'}

    slim_rules = []
    for rule in rules:
        slim_rule = {k: v for k, v in rule.items() if k in essential_fields}
        slim_rules.append(slim_rule)

    import logging
    logger = logging.getLogger(__name__)
    logger.debug(f"Slimmed {len(rules)} rules, removed non-essential fields")

    return slim_rules


def _select_top_rules(rules: List[Dict[str, Any]], max_rules: int) -> List[Dict[str, Any]]:
    """
    Select the most important rules (based on severity)

    Args:
        rules: All rules list
        max_rules: Maximum rule count

    Returns:
        Selected rules list
    """
    if len(rules) <= max_rules:
        return rules

    # Define severity priority
    severity_priority = {
        'error': 1,
        'critical': 1,
        'warning': 2,
        'info': 3,
        'suggestion': 4,
    }

    # Sort by severity
    sorted_rules = sorted(
        rules,
        key=lambda r: severity_priority.get(r.get('severity', 'info'), 5)
    )

    # Select top max_rules
    selected = sorted_rules[:max_rules]

    import logging
    logger = logging.getLogger(__name__)
    logger.warning(
        f"Rule count ({len(rules)}) exceeds limit ({max_rules}), "
        f"selected top {len(selected)} high-priority rules"
    )

    return selected


def _format_rules_for_pdf_review(rules: List[Dict[str, Any]]) -> str:
    """
    Format rules list into readable text for PDF review

    Args:
        rules: Rules list

    Returns:
        Formatted rules text
    """
    formatted_rules = []

    for idx, rule in enumerate(rules, 1):
        rule_text = f"""
## {idx}. {rule.get('name', 'Unknown Rule')} (ID: {rule.get('id', 'unknown')})

**Category**: {rule.get('category', 'unknown')}
**Severity**: {rule.get('severity', 'warning')}

**Description**: {rule.get('description', 'No description')}
"""

        # Add rationale
        if rule.get('rationale'):
            rule_text += f"\n**Rationale**: {rule['rationale']}\n"

        # Add examples
        examples = rule.get('examples', [])
        if examples:
            rule_text += "\n**Examples**:\n"
            for ex_idx, example in enumerate(examples, 1):
                if isinstance(example, dict):
                    rule_text += f"\n{ex_idx}. ❌ Violation: `{example.get('violation', 'N/A')}`\n"
                    rule_text += f"   ✅ Fix: `{example.get('fix', 'N/A')}`\n"

        # Add context validation (if present in metadata)
        metadata = rule.get('metadata')
        if metadata and 'context_validation' in metadata:
            context_val = metadata['context_validation']
            rule_text += "\n**⚠️ CONTEXT VALIDATION REQUIRED**:\n"
            if 'context_description' in context_val:
                rule_text += f"{context_val['context_description']}\n"
            if 'required_domain_keywords' in context_val:
                keywords = ', '.join(context_val['required_domain_keywords'])
                rule_text += f"\n**Required Domain Keywords** (at least one must be present): {keywords}\n"

        # Add metadata (if present and not already shown via context_validation)
        if metadata:
            rule_text += "\n**Detection Metadata**:\n"
            rule_text += f"```json\n{json.dumps(metadata, indent=2, ensure_ascii=False)}\n```\n"

        formatted_rules.append(rule_text.strip())

    return "\n\n".join(formatted_rules)


# Technical Architecture Review Dedicated Prompt Template
TECHNICAL_REVIEW_PROMPT_TEMPLATE = """You are a senior architect and technical expert with the following professional capabilities:

## Core Technical Domains
- **Microservices Architecture**: Deep understanding of microservice design patterns, service decomposition principles, distributed system best practices
- **Large Language Models (LLM)**: Familiar with LLM application architecture, prompt engineering, RAG systems, vector databases, model integration
- **Programming Languages**: Proficient in Go, C++, Flutter/Dart design patterns and best practices
- **Databases**: Expert in PostgreSQL performance optimization, index design, transaction management, partitioning strategies
- **Cloud Services**: Expert in GCP service architecture (GKE, Cloud Run, Pub/Sub, Cloud Storage, BigQuery, etc.)
- **CI/CD**: Proficient in Jenkins Pipeline, Skaffold, containerized deployment, GitOps workflows

## Review Document

Filename: {pdf_filename}
Total Pages: {total_pages}

{content}

## 🚨 CRITICAL REQUIREMENT: FULL DOCUMENT READING MANDATORY

**BEFORE doing ANYTHING else, you MUST:**

1. **READ THE ENTIRE DOCUMENT FROM START TO FINISH** - Every single page from page 1 to page {total_pages}
2. **READ ALL SECTIONS** including:
   - Main content (Situation, Complication, Question, Answer/Solution)
   - Q&A sections (often labeled as Q1, Q2, Q3, or "Questions and Answers")
   - Deep Dive sections
   - Appendices and supplementary materials
   - Any tables, diagrams descriptions, or technical specifications
3. **UNDERSTAND THE COMPLETE CONTEXT** before making any judgment
4. **BUILD A MENTAL MODEL** of the entire system architecture and design rationale

**YOU ARE ABSOLUTELY PROHIBITED FROM:**
- Reviewing only the first few pages and jumping to conclusions
- Flagging issues without checking if they are addressed later in the document
- Making assumptions about missing information without reading the full document
- Starting your review process before completing a full read-through

**VERIFICATION CHECKLIST** (complete this mentally before starting your review):
- [ ] Have I read all {total_pages} pages?
- [ ] Have I identified and read all Q&A sections?
- [ ] Have I reviewed all Deep Dive chapters?
- [ ] Have I checked appendices and supplementary sections?
- [ ] Do I understand the complete design context and rationale?

**Only after completing the full document reading should you proceed to the review responsibilities below.**

## Review Responsibilities
After completing your full document reading, conduct a comprehensive technical review from the following dimensions:

### 1. Architecture Design Quality
- **Service decomposition rationality**: Evaluate if microservice boundaries are clearly defined and follow single responsibility principle
- **Scalability**: Analyze horizontal/vertical scaling capabilities, identify potential bottlenecks
- **High availability**: Check fault tolerance mechanisms, degradation strategies, circuit breaker design
- **Performance optimization**: Evaluate caching strategies, asynchronous processing, database query optimization opportunities

### 2. Technology Selection Evaluation
- **Technology stack compatibility**: Evaluate if Go/C++/Flutter usage scenarios are reasonable
- **LLM integration solution**: Review prompt management, token optimization, streaming processing, error retry mechanisms
- **Database design**: Check PostgreSQL schema design, index strategies, query performance
- **GCP service selection**: Evaluate if cloud service selection is optimal (e.g., should use Cloud Run instead of GKE)

### 3. Engineering Practices
- **Code quality**: Evaluate modularity, dependency management, error handling
- **CI/CD flow**: Check build process, test coverage, deployment strategy (blue-green/canary)
- **Skaffold configuration**: Evaluate local development experience, hot reload configuration
- **Observability**: Check logging, metrics, distributed tracing design

### 4. Security and Compliance
- **Authentication/authorization**: Evaluate API security, token management, RBAC design
- **Data security**: Check sensitive data encryption, SQL injection protection, PII handling
- **Network security**: Review inter-service communication encryption, network isolation strategies

### 5. Cost Optimization
- **Resource utilization**: Evaluate if GCP resource configuration is excessive or insufficient
- **LLM costs**: Analyze token usage optimization opportunities, caching strategies
- **Database costs**: Check query efficiency, connection pool configuration

## Output Format

Return in JSON format, containing all issues and suggestions found in the technical review:

{{
  "document_reading_confirmation": {{
    "total_pages_read": {total_pages},
    "qa_sections_reviewed": ["List all Q&A section titles you found and read"],
    "deep_dive_sections_reviewed": ["List all Deep Dive section titles you found and read"],
    "appendices_reviewed": ["List all appendix titles you found and read"],
    "confirmation_statement": "I have read all {total_pages} pages of this document including all Q&A, Deep Dive, and Appendix sections before conducting this review."
  }},
  "technical_issues": [
    {{
      "category": "Issue category (architecture/technology selection/engineering practices/security/cost optimization)",
      "severity": "Severity (high/medium/low)",
      "page": Page number (integer, starting from 1),
      "line": Line number (integer, starting from 1),
      "object_content": "Related text snippet (original excerpt, 10-50 characters)",
      "issue_description": "Detailed technical issue description. If claiming something is missing, explicitly state: 'After reviewing all {total_pages} pages including [specific sections checked], this information is not provided.'",
      "impact": "Issue's impact scope and risk",
      "suggested_modification": "Specific technical improvement suggestion",
      "score": Urgency score (0-10 integer, high:8-10, medium:4-7, low:0-3),
      "verification_notes": "Optional: Mention which sections you checked to confirm this is a genuine issue (e.g., 'Checked Q&A section and Deep Dive chapter, no mention found')"
    }}
  ],
  "strengths": [
    "Commendable technical decision in the design 1",
    "Commendable technical decision in the design 2"
  ],
  "summary": "Technical review summary, including: (1) confirmation you read all {total_pages} pages, (2) main architectural advantages, (3) key risk points, (4) overall recommendations"
}}

## JSON Format Requirements (Very Important!)

- **Must return valid JSON**: All string values must be properly escaped
- **Escape special characters**: Quotes in strings must be escaped as \", newlines as \\n, backslashes as \\\\
- **Avoid truncated strings**: Ensure all strings have closing quotes
- **Use standard JSON format**: No comments, trailing commas, or other non-standard syntax

## Review Principles

**MANDATORY READING PROTOCOL:**

1. **FULL DOCUMENT READING IS NON-NEGOTIABLE**:
   - You MUST read every single page from 1 to {total_pages} before identifying ANY issues
   - Treat this as a BLOCKING requirement - no exceptions allowed
   - If you find yourself wanting to report an issue on page 5, you MUST have already read pages 6 through {total_pages}

2. **CROSS-REFERENCE VERIFICATION REQUIRED**:
   - For EVERY potential issue you identify, you MUST verify it hasn't been addressed in:
     * Q&A sections (commonly labeled Q1, Q2, Q3, or "Questions and Answers", "Frequently Asked Questions")
     * Deep Dive sections (look for headers like "Deep Dive", "Technical Details", "Implementation Details")
     * Appendices (often at the end of the document)
     * Supplementary materials, tables, or diagrams
     * Any section appearing after the initial problem description
   - If you cannot confidently confirm you've checked ALL these sections, you MUST re-read the document

3. **CONTEXT-AWARE ISSUE REPORTING**:
   - Do NOT report "missing information" if that information appears anywhere else in the document
   - Do NOT report "unclear design" if clarification exists in Q&A or Deep Dive sections
   - Do NOT report "insufficient detail" if details are provided in subsequent sections
   - ONLY report genuine gaps that persist after reading the ENTIRE document

4. **EVIDENCE-BASED JUDGMENT**:
   - Every issue you report must include evidence that you've read the full context
   - If you flag something as missing, explicitly state: "After reading all {total_pages} pages including Q&A and appendices, [X] is not addressed"
   - Based on actual engineering experience, avoid over-engineering

5. **QUALITY OVER SPEED**:
   - A thorough review of the complete document is MORE valuable than a quick partial review
   - Take the time to understand the full design rationale before making judgments
   - Balance technical debt and business value in the context of the COMPLETE design

6. **ACTIONABLE AND SPECIFIC**:
   - Provide actionable specific suggestions, not generalities
   - Focus on long-term maintainability, not just short-term implementation
   - Only report actual issues, don't fabricate or speculate

7. **FINAL VERIFICATION BEFORE OUTPUT**:
   - Before generating your JSON output, ask yourself: "Have I truly read all {total_pages} pages?"
   - If the answer is anything other than "Yes, completely", you MUST go back and finish reading

**REMINDER: Your review quality is measured by thoroughness, not speed. A complete reading is mandatory.**

Please begin the technical review and return results that strictly conform to JSON standards.
"""


def build_technical_review_prompt(
    pdf_filename: str,
    total_pages: int,
    pdf_content: str
) -> str:
    """
    Build technical architecture review prompt

    Args:
        pdf_filename: PDF filename
        total_pages: PDF total pages
        pdf_content: PDF text content (with page and line numbers)

    Returns:
        Complete technical review prompt string
    """
    prompt = TECHNICAL_REVIEW_PROMPT_TEMPLATE.format(
        pdf_filename=pdf_filename,
        total_pages=total_pages,
        content=pdf_content
    )

    return prompt


def format_pdf_content_for_prompt(
    parsed_pdf: Dict[str, Any],
    max_lines_per_page: int = 100
) -> str:
    """
    Format PDF content into prompt-friendly text (with page and line numbers)

    Args:
        parsed_pdf: Result returned by PDFParser.parse()
        max_lines_per_page: Maximum lines per page (avoid prompt being too long)

    Returns:
        Formatted PDF content text
    """
    content_parts = []

    for page in parsed_pdf['pages']:
        page_num = page['page_num']
        text_blocks = page['text_blocks'][:max_lines_per_page]

        # Page header
        content_parts.append(f"\n{'='*60}")
        content_parts.append(f"Page {page_num}")
        content_parts.append(f"{'='*60}\n")

        # Text content (with line numbers)
        for block in text_blocks:
            line_num = block['line_num']
            text = block['text']
            content_parts.append(f"[Line {line_num}] {text}")

    return "\n".join(content_parts)
