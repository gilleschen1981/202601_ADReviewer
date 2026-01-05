"""Gemini AI 客户端封装"""
import json
import logging
from typing import Any, Optional, Dict, List
from tenacity import (
    retry,
    stop_after_attempt,
    wait_exponential,
    retry_if_exception_type,
)

import vertexai
from vertexai.generative_models import GenerativeModel, GenerationConfig
from google.api_core import exceptions as google_exceptions

from ..utils.config import get_config

logger = logging.getLogger(__name__)


class GeminiClient:
    """使用 gcloud ADC 认证的 Gemini 客户端"""

    def __init__(
        self,
        project_id: Optional[str] = None,
        location: Optional[str] = None,
        model_name: Optional[str] = None,
    ):
        """
        初始化 Gemini 客户端

        Args:
            project_id: GCP 项目 ID，默认从配置读取
            location: GCP 区域，默认从配置读取
            model_name: 模型名称，默认从配置读取
        """
        config = get_config()

        self.project_id = project_id or config.google_cloud_project
        self.location = location or config.google_cloud_location
        self.model_name = model_name or config.gemini_model

        if not self.project_id:
            raise ValueError(
                "Google Cloud project ID is required. "
                "Set GOOGLE_CLOUD_PROJECT environment variable or pass project_id parameter."
            )

        # 初始化 Vertex AI
        logger.info(f"Initializing Vertex AI with project={self.project_id}, location={self.location}")
        vertexai.init(project=self.project_id, location=self.location)

        # 创建模型实例
        self.model = GenerativeModel(self.model_name)
        logger.info(f"Gemini client initialized with model: {self.model_name}")

    @retry(
        retry=retry_if_exception_type((
            google_exceptions.ServiceUnavailable,
            google_exceptions.TooManyRequests,
            google_exceptions.DeadlineExceeded,
            google_exceptions.ResourceExhausted,
        )),
        wait=wait_exponential(multiplier=3, min=10, max=180),
        stop=stop_after_attempt(6),
    )
    def _generate_with_retry(self, prompt: str, config: GenerationConfig) -> str:
        """
        带重试的生成内容

        Args:
            prompt: 提示词
            config: 生成配置

        Returns:
            生成的文本内容

        Raises:
            Exception: 当所有重试都失败时
        """
        prompt_size_kb = len(prompt) / 1024
        logger.info(f"Calling Gemini API with prompt: {prompt_size_kb:.1f} KB ({len(prompt)} chars)")

        response = self.model.generate_content(
            prompt,
            generation_config=config,
        )

        if not response.text:
            raise ValueError("Empty response from Gemini API")

        logger.debug(f"Received response length: {len(response.text)} chars")
        return response.text

    def generate_rules_from_comments(
        self, comments_data: List[Dict[str, Any]], temperature: float = 0.3
    ) -> str:
        """
        从 Confluence 评论生成审核规则

        Args:
            comments_data: 评论数据列表，每个元素包含评论内容和上下文
            temperature: 生成温度，0.0-1.0，值越低越确定性

        Returns:
            JSON 格式的规则列表字符串

        Raises:
            ValueError: 当评论数据为空或格式错误时
            Exception: 当 API 调用失败时
        """
        if not comments_data:
            raise ValueError("Comments data is empty")

        logger.info(f"Generating rules from {len(comments_data)} comments")

        # 构建提示词（实际的 prompt 将在 prompts/rule_prompts.py 中定义）
        from ..prompts.rule_prompts import build_rule_generation_prompt

        prompt = build_rule_generation_prompt(comments_data)

        # 配置生成参数
        config = GenerationConfig(
            temperature=temperature,
            top_p=0.95,
            top_k=40,
            max_output_tokens=8192,
            response_mime_type="application/json",  # 请求 JSON 响应
        )

        try:
            response_text = self._generate_with_retry(prompt, config)
            logger.info("Successfully generated rules from comments")
            return response_text
        except Exception as e:
            logger.error(f"Failed to generate rules from comments: {e}")
            raise

    def review_document(
        self,
        content: str,
        rules: List[Dict[str, Any]],
        temperature: float = 0.0,
    ) -> str:
        """
        使用规则审核文档

        Args:
            content: 文档内容（Markdown 格式）
            rules: 审核规则列表
            temperature: 生成温度，0.0-1.0，值越低越确定性

        Returns:
            JSON 格式的审核结果字符串

        Raises:
            ValueError: 当文档内容或规则为空时
            Exception: 当 API 调用失败时
        """
        if not content:
            raise ValueError("Document content is empty")
        if not rules:
            raise ValueError("Rules list is empty")

        logger.info(f"Reviewing document (length: {len(content)} chars) with {len(rules)} rules")

        # 构建提示词（实际的 prompt 将在 prompts/review_prompts.py 中定义）
        from ..prompts.review_prompts import build_review_prompt

        prompt = build_review_prompt(content, rules)

        # 配置生成参数 - 审核需要更低的温度以保证一致性
        config = GenerationConfig(
            temperature=temperature,
            top_p=0.95,
            top_k=40,
            max_output_tokens=8192,
            response_mime_type="application/json",  # 请求 JSON 响应
        )

        try:
            response_text = self._generate_with_retry(prompt, config)
            logger.info("Successfully reviewed document")
            return response_text
        except Exception as e:
            logger.error(f"Failed to review document: {e}")
            raise

    def generate_text(
        self,
        prompt: str,
        temperature: float = 0.7,
        max_output_tokens: int = 2048,
        response_format: Optional[str] = None,
    ) -> str:
        """
        通用文本生成方法

        Args:
            prompt: 提示词
            temperature: 生成温度，0.0-1.0
            max_output_tokens: 最大输出 token 数
            response_format: 响应格式，如 "application/json"

        Returns:
            生成的文本内容

        Raises:
            Exception: 当 API 调用失败时
        """
        logger.info(f"Generating text with temperature={temperature}, max_tokens={max_output_tokens}")

        config_params = {
            "temperature": temperature,
            "top_p": 0.95,
            "top_k": 40,
            "max_output_tokens": max_output_tokens,
        }

        if response_format:
            config_params["response_mime_type"] = response_format

        config = GenerationConfig(**config_params)

        try:
            response_text = self._generate_with_retry(prompt, config)
            logger.info("Successfully generated text")
            return response_text
        except Exception as e:
            logger.error(f"Failed to generate text: {e}")
            raise

    def validate_json_response(self, response: str) -> Dict[str, Any]:
        """
        验证并解析 JSON 响应

        Args:
            response: JSON 格式的响应字符串

        Returns:
            解析后的 JSON 对象

        Raises:
            ValueError: 当响应不是有效的 JSON 时
        """
        try:
            # 去除可能的 markdown 代码块标记
            cleaned = response.strip()
            if cleaned.startswith("```json"):
                cleaned = cleaned[7:]
            if cleaned.startswith("```"):
                cleaned = cleaned[3:]
            if cleaned.endswith("```"):
                cleaned = cleaned[:-3]

            return json.loads(cleaned.strip())
        except json.JSONDecodeError as e:
            logger.error(f"Failed to parse JSON response: {e}")
            logger.debug(f"Response content: {response[:500]}...")
            raise ValueError(f"Invalid JSON response from Gemini: {e}")
