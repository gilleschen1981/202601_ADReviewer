"""评论质量过滤器 - 预过滤低质量评论"""
import re
import logging
from typing import List, Dict, Any, Tuple
from bs4 import BeautifulSoup

logger = logging.getLogger(__name__)


class CommentFilter:
    """基于多维度评分的评论质量过滤器"""

    def __init__(
        self,
        min_length: int = 20,
        min_words: int = 5,
        min_score: float = 0.6
    ):
        """
        初始化评论过滤器

        Args:
            min_length: 最小字符数（HTML剥离后）
            min_words: 最小单词/词语数
            min_score: 最小总分（0.0-1.0），低于此分数的评论将被过滤
        """
        self.min_length = min_length
        self.min_words = min_words
        self.min_score = min_score

        # 技术关键词列表（可扩展）
        self.technical_keywords = {
            'api': ['API', 'api', '接口', 'endpoint', 'REST', 'GraphQL', 'HTTP', 'HTTPS'],
            'architecture': ['架构', 'architecture', 'microservice', '微服务', '系统设计', 'design', '模块', 'module'],
            'code': ['代码', 'code', 'function', '函数', 'class', '类', 'method', '方法', '实现', 'implement'],
            'testing': ['测试', 'test', '验证', 'validation', 'verify', 'QA', '质量保证'],
            'security': ['安全', 'security', '权限', 'permission', 'auth', '认证', '授权', 'authorization'],
            'business': ['业务', 'business', '流程', 'process', '需求', 'requirement', '场景', 'scenario'],
            'database': ['数据库', 'database', 'SQL', 'table', '表', 'query', '查询', '索引', 'index'],
            'documentation': ['文档', 'document', 'doc', '说明', 'description', '注释', 'comment'],
            'performance': ['性能', 'performance', '优化', 'optimization', '缓存', 'cache', '并发', 'concurrent'],
            'framework': ['框架', 'framework', 'library', '库', '组件', 'component']
        }

        # 可执行性关键词（表明评论包含建议、问题或批评）
        self.actionable_patterns = {
            'suggestion': ['建议', '应该', '需要', '推荐', 'suggest', 'should', 'recommend', 'propose', '最好', 'better'],
            'question': ['?', '?', '为什么', '如何', '怎么', 'why', 'how', '是否', 'whether', '能否', 'can'],
            'critique': ['缺少', '不一致', '错误', '问题', 'missing', 'error', 'inconsistent', '没有', 'lack', '不完整', 'incomplete']
        }

        # 拒绝模式（纯粹的确认性评论）
        self.rejection_patterns = [
            r'^(ok|OK|好的|收到|LGTM|👍|赞|Thanks|谢谢)\s*$',
            r'^(同意|agree|understood|明白|了解|got it)\s*$',
            r'^(done|完成|已修改|已更新|updated)\s*$'
        ]

        logger.info(
            f"CommentFilter initialized: min_length={min_length}, "
            f"min_words={min_words}, min_score={min_score}"
        )

    def filter_comments(
        self,
        comments_with_context: List[Dict[str, Any]]
    ) -> Tuple[List[Dict[str, Any]], List[Dict[str, str]]]:
        """
        过滤评论，返回高质量评论和被拒绝评论信息

        Args:
            comments_with_context: 评论数据列表

        Returns:
            (filtered_comments, rejected_info)
            - filtered_comments: 通过过滤的评论列表
            - rejected_info: 被拒绝的评论信息（包含原因）
        """
        filtered = []
        rejected = []

        for comment_data in comments_with_context:
            content = comment_data.get('comment_content', '')
            score_result = self._score_comment(content)

            if score_result['passes']:
                filtered.append(comment_data)
            else:
                rejected.append({
                    'content': content[:100],  # 只保留前100字符用于日志
                    'reasons': ', '.join(score_result['reasons']),
                    'score': f"{score_result['total_score']:.2f}"
                })

        logger.info(
            f"Comment filtering: {len(filtered)}/{len(comments_with_context)} passed "
            f"({len(rejected)} rejected, {len(rejected)/len(comments_with_context)*100:.1f}%)"
        )

        return filtered, rejected

    def _score_comment(self, content: str) -> Dict[str, Any]:
        """
        对评论进行多维度评分

        Returns:
            {
                "passes": bool,  # 是否通过过滤
                "scores": {
                    "length": float,
                    "technical": float,
                    "actionable": float,
                    "structural": float
                },
                "total_score": float,  # 总分 0.0-1.0
                "reasons": List[str]  # 失败原因列表
            }
        """
        reasons = []

        # 清理HTML标签
        clean_content = self._strip_html(content)

        # 1. 内容长度/深度检查（25%权重）
        length_score = self._check_length(clean_content)
        if length_score < 0.5:
            reasons.append(f"内容太短({len(clean_content)}字符)")

        # 2. 技术相关性检查（25%权重）
        technical_score = self._check_technical_relevance(content)
        if technical_score < 0.3:
            reasons.append("缺乏技术相关性")

        # 3. 可执行性检查（30%权重）
        actionable_score = self._check_actionability(content)
        if actionable_score < 0.3:
            reasons.append("不包含可执行建议或问题")

        # 4. 结构质量检查（20%权重）
        structural_score = self._check_structural_quality(clean_content, content)
        if structural_score < 0.5:
            reasons.append("结构质量差")

        # 计算总分
        total_score = (
            0.25 * length_score +
            0.25 * technical_score +
            0.30 * actionable_score +
            0.20 * structural_score
        )

        passes = total_score >= self.min_score

        return {
            'passes': passes,
            'scores': {
                'length': length_score,
                'technical': technical_score,
                'actionable': actionable_score,
                'structural': structural_score
            },
            'total_score': total_score,
            'reasons': reasons
        }

    def _check_length(self, clean_content: str) -> float:
        """
        检查内容长度

        Returns:
            评分 0.0-1.0
        """
        char_count = len(clean_content)
        word_count = len(clean_content.split())

        # 字符数评分
        char_score = min(char_count / self.min_length, 1.0)

        # 单词数评分
        word_score = min(word_count / self.min_words, 1.0)

        # 两者的平均值
        return (char_score + word_score) / 2

    def _check_technical_relevance(self, content: str) -> float:
        """
        检查技术相关性

        Returns:
            评分 0.0-1.0
        """
        content_lower = content.lower()

        # 检查每个类别的关键词
        matched_categories = []
        for category, keywords in self.technical_keywords.items():
            for keyword in keywords:
                if keyword.lower() in content_lower:
                    matched_categories.append(category)
                    break  # 每个类别只需匹配一次

        # 根据匹配的类别数量评分
        if len(matched_categories) == 0:
            return 0.0
        elif len(matched_categories) == 1:
            return 0.5
        elif len(matched_categories) == 2:
            return 0.7
        else:  # 3+类别
            return 1.0

    def _check_actionability(self, content: str) -> float:
        """
        检查可执行性（是否包含建议、问题或批评）

        Returns:
            评分 0.0-1.0
        """
        content_lower = content.lower()

        # 首先检查拒绝模式（纯致谢、确认）
        for pattern in self.rejection_patterns:
            if re.search(pattern, content_lower):
                return 0.0  # 立即拒绝

        # 检查每种可执行性模式
        matched_types = []
        for action_type, patterns in self.actionable_patterns.items():
            for pattern in patterns:
                if pattern.lower() in content_lower:
                    matched_types.append(action_type)
                    break

        # 根据匹配的类型数量评分
        if len(matched_types) == 0:
            return 0.0
        elif len(matched_types) == 1:
            return 0.6
        else:  # 2+类型
            return 1.0

    def _check_structural_quality(
        self,
        clean_content: str,
        original_content: str
    ) -> float:
        """
        检查结构质量

        Args:
            clean_content: 清理后的内容
            original_content: 原始内容

        Returns:
            评分 0.0-1.0
        """
        score = 1.0

        # 1. 检查是否主要是HTML（HTML占比过高）
        html_ratio = len(original_content) / max(len(clean_content), 1)
        if html_ratio > 3:  # HTML长度是文本的3倍以上
            score -= 0.3

        # 2. 检查是否有完整句子（包含标点符号）
        has_punctuation = bool(re.search(r'[.!?。!?]', clean_content))
        if not has_punctuation:
            score -= 0.3

        # 3. 检查是否主要是字母/汉字（排除纯符号或数字）
        alpha_chars = re.findall(r'[a-zA-Z\u4e00-\u9fff]', clean_content)
        if len(alpha_chars) < 5:
            score -= 0.4

        return max(score, 0.0)

    def _strip_html(self, content: str) -> str:
        """
        移除HTML标签，返回纯文本

        Args:
            content: HTML内容

        Returns:
            纯文本内容
        """
        try:
            soup = BeautifulSoup(content, 'html.parser')
            text = soup.get_text(separator=' ', strip=True)
            return text
        except Exception as e:
            logger.warning(f"Failed to parse HTML: {e}, using regex fallback")
            # 备用方案：简单的正则替换
            return re.sub(r'<[^>]+>', ' ', content).strip()
