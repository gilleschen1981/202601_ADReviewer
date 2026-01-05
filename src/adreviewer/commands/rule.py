"""rule命令实现"""
import typer
from pathlib import Path
from rich.console import Console
from rich.table import Table
from rich.progress import Progress, SpinnerColumn, TextColumn

from ..utils.storage import load_pages, save_rules
from ..utils.config import get_config
from ..clients.gemini_client import GeminiClient
from ..core.rule_generator import RuleGenerator

app = typer.Typer(help="Manage review rules")
console = Console()


@app.command(name="generate")
def generate_rules(
    pages_file: str = typer.Argument(..., help="Pages JSON file or directory with page files"),
    tier: str = typer.Option("foundation", help="Rule tier (foundation/content/technical/domain)"),
    output: str = typer.Option(None, help="Output path for generated rules"),
    batch_size: int = typer.Option(100, help="Number of comments to process per batch (default: 100)"),
):
    """从收集的页面评论中生成审核规则

    Args:
        pages_file: 包含页面数据的JSON文件或目录
        tier: 规则层级
        output: 规则输出路径
        batch_size: 每批处理的评论数量
    """
    config = get_config()

    # 加载页面数据
    pages_path = Path(pages_file)
    console.print(f"[blue]Loading pages from:[/blue] {pages_path}")

    try:
        if pages_path.is_dir():
            # 如果是目录，加载所有 page_*.json 文件
            from ..models.confluence import ConfluencePage
            import json
            pages = []
            for json_file in pages_path.glob("page_*.json"):
                with open(json_file, 'r', encoding='utf-8') as f:
                    data = json.load(f)
                    pages.append(ConfluencePage(**data))
            console.print(f"[green]Loaded {len(pages)} pages from directory[/green]")
        else:
            # 单个文件
            pages = load_pages(pages_path)
            console.print(f"[green]Loaded {len(pages)} pages[/green]")
    except Exception as e:
        console.print(f"[red]Failed to load pages: {e}[/red]")
        raise typer.Exit(1)

    if not pages:
        console.print("[yellow]No pages found. Exiting.[/yellow]")
        raise typer.Exit(0)

    # 统计评论数
    total_comments = sum(len(page.comments) for page in pages)
    console.print(f"[blue]Total comments:[/blue] {total_comments}")

    if total_comments == 0:
        console.print("[yellow]No comments found in pages. Cannot generate rules.[/yellow]")
        raise typer.Exit(0)

    # 初始化 Gemini 客户端和规则生成器
    console.print("[blue]Initializing Gemini client...[/blue]")
    try:
        gemini_client = GeminiClient()
        rule_generator = RuleGenerator(gemini_client)
    except Exception as e:
        console.print(f"[red]Failed to initialize Gemini client: {e}[/red]")
        raise typer.Exit(1)

    # 生成规则
    console.print(f"[blue]Generating rules from comments (batch size: {batch_size})...[/blue]")
    with Progress(
        SpinnerColumn(),
        TextColumn("[progress.description]{task.description}"),
        console=console,
    ) as progress:
        task = progress.add_task("Analyzing comments with Gemini...", total=None)

        try:
            result = rule_generator.generate_from_pages(pages, batch_size=batch_size)
            progress.update(task, completed=True)
        except Exception as e:
            console.print(f"[red]Failed to generate rules: {e}[/red]")
            raise typer.Exit(1)

    # 显示生成结果
    console.print("\n[green]✓ Rules generated successfully![/green]\n")
    console.print(f"[blue]Summary:[/blue] {result.summary}\n")

    # 创建结果表格
    table = Table(title="Generated Rules Summary")
    table.add_column("Metric", style="cyan")
    table.add_column("Value", style="magenta")

    categories = set(r.category for r in result.rules)
    tiers = set(r.tier for r in result.rules if hasattr(r, 'tier') and r.tier)

    table.add_row("Total Rules", str(result.total_rules))
    table.add_row("Categories", ", ".join(categories) if categories else "-")
    table.add_row("Tiers", ", ".join(tiers) if tiers else "-")

    console.print(table)

    # 保存规则
    if output is None:
        output_path = config.rules_dir / f"{tier}_rules.json"
    else:
        output_path = Path(output)

    console.print(f"\n[blue]Saving rules...[/blue]")

    if result.rules:
        saved_path = save_rules(result.rules, output_path)
        console.print(f"  [green]✓[/green] Rules saved to: {saved_path}")

    console.print(f"\n[green]Done! Generated {result.total_rules} rules from {total_comments} comments.[/green]")


@app.command(name="list")
def list_rules(
    category: str = typer.Option(None, help="Filter by category"),
    tier: str = typer.Option(None, help="Filter by tier (foundation/content/technical/domain)"),
):
    """列出所有可用的审核规则

    Args:
        category: 按类别过滤
        tier: 按层级过滤
    """
    console.print(f"[yellow]TODO: Implement rule list command[/yellow]")


@app.command(name="add")
def add_rule(
    rule_id: str = typer.Argument(..., help="Rule ID"),
    name: str = typer.Option(..., help="Rule name"),
    description: str = typer.Option(..., help="Rule description"),
    category: str = typer.Option(..., help="Rule category"),
    tier: str = typer.Option("foundation", help="Rule tier (foundation/content/technical/domain)"),
    severity: str = typer.Option("warning", help="Severity level"),
):
    """手动添加自定义规则

    Args:
        rule_id: 规则ID
        name: 规则名称
        description: 规则描述
        category: 规则类别
        tier: 规则层级
        severity: 严重级别
    """
    console.print(f"[yellow]TODO: Implement rule add command[/yellow]")
    console.print(f"Adding rule: {rule_id}")
