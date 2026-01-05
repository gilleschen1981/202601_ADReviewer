"""collect命令实现"""
from pathlib import Path
import typer
from rich.console import Console
from rich.progress import Progress, SpinnerColumn, TextColumn

from ..clients.confluence_rest_client import ConfluenceRestClient
from ..core.rest_collector import RestPageCollector
from ..utils.storage import save_page_collection
from ..utils.logger import get_logger
from ..utils.url_parser import extract_page_info_from_url
from ..utils.config import get_config

console = Console()
logger = get_logger(__name__)


def collect_command(
    url: str = typer.Argument(..., help="Confluence page URL or page ID"),
    max_depth: int = typer.Option(10, help="Maximum recursion depth"),
    include_comments: bool = typer.Option(True, help="Include page comments"),
    output: str = typer.Option("data", help="Output directory or JSON file path"),
    save_collection: bool = typer.Option(False, help="Save a collection JSON file with all pages"),
):
    """递归收集Confluence页面及所有子页面

    Args:
        url: Confluence页面URL或页面ID
        max_depth: 最大递归深度
        include_comments: 是否包含评论
        output: 输出文件路径
    """

    # 从URL中提取页面信息
    try:
        page_info = extract_page_info_from_url(url)
        logger.info(f"Extracted page info from URL: {page_info}")
    except ValueError as e:
        console.print(f"[red]Error:[/red] {e}")
        raise typer.Exit(1)

    console.print(f"[bold blue]Collecting Confluence pages[/bold blue]")
    console.print(f"Page URL/ID: [cyan]{url}[/cyan]")

    # 如果没有page_id，需要通过space+title查询
    page_id = page_info.get("page_id")
    space_key = page_info.get("space_key")
    title = page_info.get("title")

    if not page_id and space_key and title:
        console.print(f"Space: [cyan]{space_key}[/cyan]")
        console.print(f"Title: [cyan]{title}[/cyan]")
        console.print(f"[yellow]Looking up page ID...[/yellow]")

        # 通过REST API查询页面ID
        try:
            with ConfluenceRestClient() as client:
                page_data = client.get_page(space_key=space_key, title=title)
                page_id = page_data.get("id")
                if not page_id:
                    console.print(f"[red]Error:[/red] Could not find page with space={space_key} and title={title}")
                    raise typer.Exit(1)
                console.print(f"[green]Found page ID:[/green] [cyan]{page_id}[/cyan]")
        except Exception as e:
            console.print(f"[red]Error looking up page:[/red] {e}")
            raise typer.Exit(1)

    if not page_id:
        console.print(f"[red]Error:[/red] Could not determine page ID from URL")
        raise typer.Exit(1)

    console.print(f"Page ID: [cyan]{page_id}[/cyan]")
    console.print(f"Max depth: [cyan]{max_depth}[/cyan]")
    console.print(f"Include comments: [cyan]{include_comments}[/cyan]")
    console.print()

    # 运行收集
    try:
        pages = _run_collection(
            page_id=page_id,
            max_depth=max_depth,
            include_comments=include_comments
        )

        # 显示结果
        console.print()
        console.print(f"[green]✓[/green] Collection complete!")
        console.print(f"[green]✓[/green] Collected [bold]{len(pages)}[/bold] pages")

        # 统计评论数
        total_comments = sum(len(page.comments) for page in pages)
        console.print(f"[green]✓[/green] Collected [bold]{total_comments}[/bold] comments")

        # 只在需要时保存集合文件
        if save_collection:
            # 如果output是目录名（不是.json文件），使用默认文件名
            if output and not output.endswith('.json'):
                output_path = None  # 使用默认位置和文件名
            elif output:
                output_path = Path(output)
            else:
                output_path = None

            saved_path = save_page_collection(pages, page_id, output_path)
            console.print(f"[green]✓[/green] Collection file saved to: [cyan]{saved_path}[/cyan]")

        # 显示单个页面保存信息
        config = get_config()
        console.print(f"[green]✓[/green] Individual pages saved to: [cyan]{config.pages_dir}[/cyan]")

    except KeyboardInterrupt:
        console.print("\n[yellow]Collection interrupted by user[/yellow]")
        raise typer.Abort()
    except Exception as e:
        console.print(f"\n[red]Error: {e}[/red]")
        logger.exception("Collection failed")
        raise typer.Exit(1)


def _run_collection(
    page_id: str,
    max_depth: int,
    include_comments: bool
):
    """运行收集（内部函数）"""
    with Progress(
        SpinnerColumn(),
        TextColumn("[progress.description]{task.description}"),
        console=console,
    ) as progress:
        task = progress.add_task("Connecting to Confluence...", total=None)

        with ConfluenceRestClient() as rest_client:
            progress.update(task, description="Collecting pages...")

            collector = RestPageCollector(rest_client)
            pages = collector.collect_recursive(
                root_page_id=page_id,
                max_depth=max_depth,
                include_comments=include_comments,
                save_individual=True
            )

        progress.update(task, description="Collection complete", completed=True)

    return pages
