"""配置管理模块"""
from pathlib import Path
from typing import Optional
from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Config(BaseSettings):
    """应用配置"""

    # 项目路径
    project_root: Path = Path(__file__).parent.parent.parent.parent
    data_dir: Path = project_root / "data"
    rules_dir: Path = data_dir / "rules"
    pages_dir: Path = data_dir / "pages"
    reviews_dir: Path = data_dir / "reviews"
    node_modules_bin: Path = project_root / "node_modules" / ".bin"

    # GCP配置
    google_cloud_project: str = ""
    google_cloud_location: str = "us-central1"
    gemini_model: str = "gemini-2.0-flash-exp"

    # 规则生成配置
    rule_generation_batch_size: int = 100
    rule_min_confidence: float = 0.5
    enable_comment_filtering: bool = True
    enable_rule_consolidation: bool = True

    # 评论过滤阈值
    comment_min_length: int = 20
    comment_min_words: int = 5
    comment_filter_min_score: float = 0.6

    # 规则整合设置
    rule_similarity_threshold: float = 0.7
    consolidation_min_group_size: int = 2

    # MCP配置（使用本地node_modules）
    @property
    def mcp_server_command(self) -> str:
        """返回本地mcp-atlassian路径"""
        local_bin = self.node_modules_bin / "mcp-atlassian"
        if local_bin.exists():
            return str(local_bin)
        return "mcp-atlassian"  # 回退到全局

    mcp_server_args: str = ""

    # Confluence配置（可选，如果环境变量中没有）
    confluence_url: str = ""
    confluence_user_email: str = ""
    confluence_api_token: str = ""

    # 日志配置
    log_level: str = "INFO"
    log_file: Path = project_root / "adreviewer.log"

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    @property
    def mcp_server_args_list(self) -> list[str]:
        """将MCP server参数字符串转换为列表"""
        return self.mcp_server_args.split(",")

    def ensure_directories(self) -> None:
        """确保所有必要的目录存在"""
        self.data_dir.mkdir(parents=True, exist_ok=True)
        self.rules_dir.mkdir(parents=True, exist_ok=True)
        self.pages_dir.mkdir(parents=True, exist_ok=True)
        self.reviews_dir.mkdir(parents=True, exist_ok=True)


@lru_cache()
def get_config() -> Config:
    """获取缓存的配置实例"""
    config = Config()
    config.ensure_directories()
    return config
