"""serve命令实现 - 启动Web UI服务器"""
import typer
from rich.console import Console

console = Console()


def serve_command(
    host: str = typer.Option("127.0.0.1", help="Host to bind to"),
    port: int = typer.Option(8000, help="Port to bind to"),
    reload: bool = typer.Option(False, help="Enable auto-reload for development"),
):
    """启动ADReviewer Web UI服务器

    Args:
        host: 绑定的主机地址（默认：127.0.0.1）
        port: 绑定的端口号（默认：8000）
        reload: 是否启用自动重载（开发模式）
    """
    console.print(f"[green]Starting ADReviewer Web UI...[/green]")
    console.print(f"[blue]Server will be available at:[/blue] http://{host}:{port}")
    console.print(f"[dim]Press Ctrl+C to stop[/dim]\n")

    try:
        import uvicorn
        from pathlib import Path
        import sys

        # 添加项目根目录到Python路径
        project_root = Path(__file__).parent.parent.parent.parent
        if str(project_root) not in sys.path:
            sys.path.insert(0, str(project_root))

        # 启动服务器
        uvicorn.run(
            "web.app:app",
            host=host,
            port=port,
            reload=reload,
            log_level="info",
        )
    except ImportError:
        console.print(
            "[red]Error: uvicorn is not installed.[/red]\n"
            "Install it with: pip install 'fastapi[all]' uvicorn"
        )
        raise typer.Exit(1)
    except Exception as e:
        console.print(f"[red]Failed to start server: {e}[/red]")
        raise typer.Exit(1)
