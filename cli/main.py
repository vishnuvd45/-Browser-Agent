"""CLI tool for the browser agent."""

from __future__ import annotations

import asyncio
import sys

import click
from rich.console import Console
from rich.panel import Panel

console = Console()


@click.group()
@click.version_option(version="1.0.0")
def cli():
    """Browser Agent — Autonomous Goal-Driven Web Navigation."""
    pass


@cli.command()
@click.argument("goal")
@click.option("--url", "-u", default="https://www.google.com", help="Starting URL")
@click.option("--model", "-m", default="gpt-4o", help="LLM model to use")
@click.option("--max-steps", "-s", default=50, help="Maximum number of steps")
@click.option("--headless/--headed", default=True, help="Run in headless/headed mode")
@click.option("--delay", "-d", default=1.0, help="Delay between actions (seconds)")
@click.option("--api-key", envvar="OPENAI_API_KEY", help="OpenAI API key")
def run(goal: str, url: str, model: str, max_steps: int, headless: bool, delay: float, api_key: str):
    """Run the browser agent with a goal.

    Example:
        browser-agent run "Find the population of Tokyo on Wikipedia"
    """
    if not api_key:
        console.print("[red]Error:[/red] OPENAI_API_KEY not set. Use --api-key or set the env var.")
        sys.exit(1)

    console.print(Panel(
        f"[bold]Goal:[/bold] {goal}\n"
        f"[bold]Starting URL:[/bold] {url}\n"
        f"[bold]Model:[/bold] {model}\n"
        f"[bold]Max Steps:[/bold] {max_steps}\n"
        f"[bold]Mode:[/bold] {'Headless' if headless else 'Headed'}",
        title="Browser Agent",
        border_style="blue",
    ))

    from src.agent import BrowserAgent

    agent = BrowserAgent(
        model=model,
        headless=headless,
        max_steps=max_steps,
        action_delay=delay,
        openai_api_key=api_key,
    )

    result = asyncio.run(agent.run(goal=goal, starting_url=url))

    console.print()
    if result.success:
        console.print(Panel(
            f"[bold green]Goal Achieved![/bold green]\n\n"
            f"[bold]Result:[/bold] {result.result}\n"
            f"[bold]Steps:[/bold] {result.steps_taken}\n"
            f"[bold]Duration:[/bold] {result.duration_seconds:.1f}s\n"
            f"[bold]Report:[/bold] {result.report_path}",
            border_style="green",
        ))
    else:
        console.print(Panel(
            f"[bold red]Goal Failed[/bold red]\n\n"
            f"[bold]Reason:[/bold] {result.failure_reason}\n"
            f"[bold]Steps:[/bold] {result.steps_taken}\n"
            f"[bold]Duration:[/bold] {result.duration_seconds:.1f}s\n"
            f"[bold]Report:[/bold] {result.report_path}",
            border_style="red",
        ))
        sys.exit(1)


@cli.command()
@click.option("--host", default="0.0.0.0", help="Host to bind to")
@click.option("--port", "-p", default=8000, help="Port to listen on")
def serve(host: str, port: int):
    """Start the API server."""
    console.print(f"Starting API server on {host}:{port}")
    from src.api.server import start_server
    start_server(host=host, port=port)


@cli.command()
def info():
    """Show configuration and system info."""
    from src.config import load_config
    config = load_config()

    console.print(Panel(
        f"[bold]Model:[/bold] {config.llm.model}\n"
        f"[bold]API Key:[/bold] {'***' + config.llm.openai_api_key[-4:] if config.llm.openai_api_key else 'NOT SET'}\n"
        f"[bold]Headless:[/bold] {config.browser.headless}\n"
        f"[bold]Max Steps:[/bold] {config.safety.max_steps}\n"
        f"[bold]Reports Dir:[/bold] {config.reports_dir}\n"
        f"[bold]Blocked Domains:[/bold] {config.safety.blocked_domains or 'None'}\n"
        f"[bold]Allowed Domains:[/bold] {config.safety.allowed_domains or 'All'}",
        title="Configuration",
        border_style="blue",
    ))


if __name__ == "__main__":
    cli()
