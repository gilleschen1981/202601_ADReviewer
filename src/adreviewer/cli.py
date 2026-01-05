"""ADReviewer CLI主入口"""
import typer
from rich.console import Console
from dotenv import load_dotenv

# 加载.env文件
load_dotenv()

from .utils.logger import setup_logging, get_logger
from .utils.config import get_config

# 导入子命令
from .commands import collect, rule, check, serve

app = typer.Typer(
    name="adreviewer",
    help="Document review tool for Confluence pages using Gemini AI",
    add_completion=True,
    no_args_is_help=True,
)

console = Console()
logger = get_logger(__name__)


@app.callback()
def main(
    verbose: bool = typer.Option(
        False,
        "--verbose",
        "-v",
        help="Enable verbose logging (DEBUG level)",
    ),
):
    """ADReviewer - Confluence文档审核工具

    使用Gemini AI自动审核Confluence文档，从评论中生成审核规则。
    """
    config = get_config()
    setup_logging(verbose=verbose, log_file=config.log_file)
    logger.debug(f"Configuration loaded from: {config.project_root}")


# 注册子命令
app.command(name="collect", help="Collect Confluence pages and comments")(collect.collect_command)
app.add_typer(rule.app, name="rule", help="Manage review rules")
app.add_typer(check.app, name="check", help="Review documents against rules")
app.command(name="serve", help="Start web UI server")(serve.serve_command)


@app.command()
def version():
    """显示版本信息"""
    console.print("[bold blue]ADReviewer[/bold blue] version [green]0.1.0[/green]")


if __name__ == "__main__":
    app()
