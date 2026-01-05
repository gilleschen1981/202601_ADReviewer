"""日志系统配置"""
import logging
from pathlib import Path
from typing import Optional

from rich.logging import RichHandler


def get_logger(name: str) -> logging.Logger:
    """获取配置好的logger实例

    Args:
        name: Logger名称，通常使用 __name__

    Returns:
        配置好的Logger实例
    """
    return logging.getLogger(name)


def setup_logging(verbose: bool = False, log_file: Optional[Path] = None) -> None:
    """设置应用级日志

    Args:
        verbose: 是否启用详细日志（DEBUG级别）
        log_file: 日志文件路径
    """
    level = logging.DEBUG if verbose else logging.INFO

    # Rich handler用于终端输出
    rich_handler = RichHandler(
        rich_tracebacks=True,
        show_time=True,
        show_path=False,
        markup=True,
    )
    rich_handler.setLevel(level)

    handlers = [rich_handler]

    # 文件handler（如果指定）
    if log_file:
        log_file.parent.mkdir(parents=True, exist_ok=True)
        file_handler = logging.FileHandler(log_file, encoding="utf-8")
        file_handler.setLevel(logging.DEBUG)  # 文件总是记录DEBUG级别
        file_handler.setFormatter(
            logging.Formatter(
                "%(asctime)s - %(name)s - %(levelname)s - %(message)s",
                datefmt="%Y-%m-%d %H:%M:%S",
            )
        )
        handlers.append(file_handler)

    # 配置root logger
    logging.basicConfig(
        level=level,
        handlers=handlers,
        format="%(message)s",
        datefmt="[%X]",
    )

    # 降低第三方库的日志级别
    logging.getLogger("httpx").setLevel(logging.WARNING)
    logging.getLogger("httpcore").setLevel(logging.WARNING)
    logging.getLogger("google").setLevel(logging.WARNING)
