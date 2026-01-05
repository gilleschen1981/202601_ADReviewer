"""check命令实现"""
import typer
from pathlib import Path
from rich.console import Console
from rich.table import Table
from rich.progress import Progress, SpinnerColumn, TextColumn
from datetime import datetime

from ..utils.config import get_config
from ..clients.gemini_client import GeminiClient
from ..core.reviewer import PDFReviewer, load_rules_from_files

app = typer.Typer(help="Review documents against rules")
console = Console()


@app.command(name="pdf")
def check_pdf(
    pdf_file: str = typer.Argument(..., help="PDF file to review"),
    rules_dir: str = typer.Option(None, help="Rules directory (default: data/rules)"),
    output: str = typer.Option(None, help="Output JSON file path"),
    visualize: bool = typer.Option(False, help="Generate visualization image"),
    max_rules: int = typer.Option(300, help="Maximum number of rules to use (avoid prompt overflow)"),
    enable_tech_review: bool = typer.Option(True, "--tech-review/--no-tech-review", help="Enable technical architecture review"),
    batch_size: int = typer.Option(None, "--batch-size", help="Batch size for rule processing (e.g., 50). Use this to avoid API quota limits"),
    rule_id: str = typer.Option(None, "--rule-id", help="Test with a specific rule ID only"),
    tier: str = typer.Option(None, "--tier", help="Use rules from a specific tier (foundation/content/technical/domain)"),
):
    """审核PDF文档

    Args:
        pdf_file: PDF文件路径
        rules_dir: 规则目录（可选，默认使用 data/rules）
        output: 输出JSON文件路径（可选）
        visualize: 是否生成可视化图片
        max_rules: 最大规则数量（避免prompt过大）
        enable_tech_review: 是否启用技术架构审查
        batch_size: 批次大小（可选，用于分批处理规则以避免API配额限制）
        rule_id: 指定单个规则ID进行测试
        tier: 指定tier类别（foundation/content/technical/domain）
    """
    config = get_config()
    pdf_path = Path(pdf_file)

    # 验证PDF文件存在
    if not pdf_path.exists():
        console.print(f"[red]Error: PDF file not found: {pdf_file}[/red]")
        raise typer.Exit(1)

    # 确定规则目录
    if rules_dir:
        rules_path = Path(rules_dir)
    else:
        rules_path = config.rules_dir

    console.print(f"[blue]PDF文件:[/blue] {pdf_path.name}")
    console.print(f"[blue]规则目录:[/blue] {rules_path}")
    if enable_tech_review:
        console.print(f"[blue]技术审查:[/blue] 已启用")
    if batch_size:
        console.print(f"[blue]批处理模式:[/blue] 每批 {batch_size} 条规则")
    if tier:
        console.print(f"[blue]规则分层:[/blue] {tier} tier")

    # 加载规则
    console.print("\n[blue]Loading rules...[/blue]")
    try:
        # 如果指定了tier，只加载该tier的规则
        rules = load_rules_from_files(rules_path, tier=tier)
        if not rules:
            if tier:
                console.print(f"[red]Error: No rules found for tier '{tier}'[/red]")
            else:
                console.print("[red]Error: No rules found in rules directory[/red]")
            raise typer.Exit(1)

        # 如果指定了 rule_id，进一步过滤到该规则
        if rule_id:
            rules = [r for r in rules if r.id == rule_id]
            if not rules:
                console.print(f"[red]Error: Rule with ID '{rule_id}' not found[/red]")
                raise typer.Exit(1)
            console.print(f"[yellow]Testing with single rule:[/yellow] {rules[0].name} (ID: {rule_id})")
        elif tier:
            console.print(f"[green]✓[/green] Loaded {len(rules)} rules from tier: {tier}")
        else:
            console.print(f"[green]✓[/green] Loaded {len(rules)} rules")
    except Exception as e:
        console.print(f"[red]Failed to load rules: {e}[/red]")
        raise typer.Exit(1)

    # 初始化 Gemini 客户端
    console.print("\n[blue]Initializing Gemini client...[/blue]")
    try:
        gemini_client = GeminiClient()
        console.print("[green]✓[/green] Gemini client ready")
    except Exception as e:
        console.print(f"[red]Failed to initialize Gemini client: {e}[/red]")
        raise typer.Exit(1)

    # 审核PDF
    console.print("\n[blue]Reviewing PDF...[/blue]")
    with Progress(
        SpinnerColumn(),
        TextColumn("[progress.description]{task.description}"),
        console=console,
    ) as progress:
        task = progress.add_task("Analyzing PDF with Gemini...", total=None)

        try:
            reviewer = PDFReviewer(gemini_client)

            # 确定输出路径
            if not output:
                timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
                output_path = config.reviews_dir / f"review_{pdf_path.stem}_{timestamp}.json"
            else:
                output_path = Path(output)

            result = reviewer.review_pdf(
                pdf_path=str(pdf_path),
                rules=rules,
                output_path=str(output_path),
                max_rules=max_rules,
                enable_technical_review=enable_tech_review,
                batch_size=batch_size
            )

            progress.update(task, completed=True)
        except Exception as e:
            console.print(f"\n[red]Review failed: {e}[/red]")
            raise typer.Exit(1)

    # 显示审核结果
    console.print("\n[green]✓ Review completed![/green]\n")

    # 创建统计表格
    table = Table(title="Review Summary")
    table.add_column("Metric", style="cyan")
    table.add_column("Value", style="magenta")

    table.add_row("PDF File", result.pdf_filename)
    table.add_row("Total Pages", str(result.total_pages))
    table.add_row("Total Issues", str(result.total_issues))
    table.add_row("High Priority (8-10)", str(result.issues_by_score.get('high', 0)))
    table.add_row("Medium Priority (4-7)", str(result.issues_by_score.get('medium', 0)))
    table.add_row("Low Priority (0-3)", str(result.issues_by_score.get('low', 0)))
    table.add_row("Rules Applied", str(len(result.rules_applied)))

    # 显示审查来源统计
    if result.technical_review_enabled:
        table.add_row("Rule-based Issues", str(result.issues_by_source.get('rule', 0)))
        table.add_row("Technical Issues", str(result.issues_by_source.get('technical', 0)))

    console.print(table)

    # 显示问题列表
    if result.issues:
        # 分别显示规则审查和技术审查的问题
        rule_issues = [i for i in result.issues if i.review_source == 'rule']
        tech_issues = [i for i in result.issues if i.review_source == 'technical']

        # 显示规则审查问题
        if rule_issues:
            console.print("\n[bold]📋 Rule-based Issues:[/bold]\n")
            for idx, issue in enumerate(rule_issues[:10], 1):
                score_color = "red" if issue.score >= 8 else "yellow" if issue.score >= 4 else "green"
                console.print(f"{idx}. [bold]{issue.rule_name}[/bold] (Score: [{score_color}]{issue.score}[/{score_color}])")
                console.print(f"   Location: Page {issue.page}, Line {issue.line}")
                console.print(f"   Content: [dim]{issue.object_content[:60]}...[/dim]")
                console.print(f"   Issue: {issue.issue_description[:80]}...")
                if issue.bbox:
                    console.print(f"   Coords: {issue.bbox}")
                console.print()

            if len(rule_issues) > 10:
                console.print(f"[dim]... and {len(rule_issues) - 10} more rule-based issues[/dim]\n")

        # 显示技术审查问题
        if tech_issues:
            console.print("\n[bold]🔧 Technical Architecture Issues:[/bold]\n")
            for idx, issue in enumerate(tech_issues[:10], 1):
                score_color = "red" if issue.score >= 8 else "yellow" if issue.score >= 4 else "green"
                severity_icon = "🔴" if issue.severity == "high" else "🟡" if issue.severity == "medium" else "🟢"
                console.print(
                    f"{idx}. {severity_icon} [bold]{issue.category}[/bold] "
                    f"(Score: [{score_color}]{issue.score}[/{score_color}])"
                )
                console.print(f"   Location: Page {issue.page}, Line {issue.line}")
                console.print(f"   Content: [dim]{issue.object_content[:60]}...[/dim]")
                console.print(f"   Issue: {issue.issue_description[:80]}...")
                if issue.impact:
                    console.print(f"   Impact: [yellow]{issue.impact[:60]}...[/yellow]")
                console.print()

            if len(tech_issues) > 10:
                console.print(f"[dim]... and {len(tech_issues) - 10} more technical issues[/dim]\n")

    # 显示摘要
    if result.summary:
        console.print(f"[bold]📝 Rule-based Review Summary:[/bold]")
        console.print(f"{result.summary}\n")

    # 显示技术审查摘要和优点
    if result.technical_review_enabled:
        if result.technical_strengths:
            console.print(f"[bold]✅ Technical Strengths:[/bold]")
            for strength in result.technical_strengths:
                console.print(f"  • {strength}")
            console.print()

        if result.technical_summary:
            console.print(f"[bold]🔍 Technical Review Summary:[/bold]")
            console.print(f"{result.technical_summary}\n")

    # 显示输出文件路径
    console.print(f"[green]Results saved to:[/green] {output_path}")

    # 可视化（可选）
    if visualize and result.issues:
        console.print("\n[blue]Generating visualization...[/blue]")
        try:
            from ..core.pdf_parser import PDFParser

            with PDFParser(str(pdf_path)) as parser:
                parser.parse()

                # 为每个有问题的页面生成可视化
                pages_with_issues = set(issue.page for issue in result.issues)
                for page_num in sorted(pages_with_issues)[:3]:  # 只可视化前3页
                    viz_path = output_path.parent / f"viz_page_{page_num}.png"

                    # 高亮第一个问题的文本
                    page_issues = [i for i in result.issues if i.page == page_num]
                    if page_issues:
                        parser.visualize_bbox(
                            page_num,
                            str(viz_path),
                            highlight_text=page_issues[0].object_content
                        )
                        console.print(f"[green]✓[/green] Saved visualization: {viz_path.name}")

        except ImportError:
            console.print("[yellow]Visualization requires Pillow. Skipping.[/yellow]")
        except Exception as e:
            console.print(f"[yellow]Visualization failed: {e}[/yellow]")


@app.command(name="pages")
def check_pages(
    pages_file: str = typer.Argument(..., help="Pages JSON file"),
    tier: str = typer.Option(None, help="Use specific tier (foundation/content/technical/domain), or all if not specified"),
    output_dir: str = typer.Option(None, help="Output directory for results"),
):
    """审核收集的Confluence页面（未实现）

    Args:
        pages_file: 包含页面数据的JSON文件
        tier: 使用的规则层级
        output_dir: 结果输出目录
    """
    console.print(f"[yellow]TODO: Implement check pages command[/yellow]")
    console.print(f"This feature is not yet implemented. Use 'check pdf' instead.")
