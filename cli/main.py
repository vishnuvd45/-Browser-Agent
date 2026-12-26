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
@click.option("--demo", is_flag=True, default=False, help="Run in demo mode (no API key needed)")
def run(goal: str, url: str, model: str, max_steps: int, headless: bool, delay: float, api_key: str, demo: bool):
    """Run the browser agent with a goal.

    Example:
        browser-agent run "Find the population of Tokyo on Wikipedia"
        browser-agent run --demo "Search for AI news on Google"
    """
    if demo:
        console.print(Panel(
            f"[bold]Goal:[/bold] {goal}\n"
            f"[bold]Starting URL:[/bold] {url}\n"
            f"[bold]Mode:[/bold] DEMO (deterministic, no API key needed)",
            title="Browser Agent — Demo Mode",
            border_style="yellow",
        ))
        asyncio.run(_run_demo(goal, url, headless, delay))
        return

    if not api_key:
        console.print("[red]Error:[/red] OPENAI_API_KEY not set. Use --api-key, set the env var, or use --demo flag.")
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


async def _run_demo(goal: str, starting_url: str, headless: bool, delay: float) -> None:
    """Run a demo session using Playwright directly with scripted actions."""
    import time as _time
    from playwright.async_api import async_playwright

    steps: list[dict] = []
    start = _time.monotonic()

    console.print("\n[bold cyan]Step 1:[/bold cyan] Launching browser...")

    async with async_playwright() as pw:
        browser = await pw.chromium.launch(headless=headless)
        page = await browser.new_page()

        # Step 1: Navigate
        console.print(f"[bold cyan]Step 2:[/bold cyan] Navigating to {starting_url}")
        await page.goto(starting_url, wait_until="domcontentloaded", timeout=15000)
        title = await page.title()
        steps.append({"action": "navigate", "url": starting_url, "title": title, "success": True})
        console.print(f"  → Page loaded: [green]{title}[/green]")
        await asyncio.sleep(delay)

        # Step 2: Extract search query from goal
        query = goal  # Use the goal text as the search query
        for prefix in ("search for ", "find ", "look up ", "google "):
            if goal.lower().startswith(prefix):
                query = goal[len(prefix):]
                break

        # Step 3: Type into search box
        console.print(f"[bold cyan]Step 3:[/bold cyan] Typing search query: '{query}'")
        search_selectors = [
            'textarea[name="q"]', 'input[name="q"]', 'input[type="search"]',
            'input[name="search"]', '#search-input', '.search-input',
        ]
        typed = False
        for sel in search_selectors:
            try:
                el = page.locator(sel).first
                if await el.is_visible(timeout=3000):
                    await el.click()
                    await el.fill(query)
                    typed = True
                    steps.append({"action": "type", "selector": sel, "text": query, "success": True})
                    console.print(f"  → Typed into [green]{sel}[/green]")
                    break
            except Exception:
                continue

        if not typed:
            console.print("  → [yellow]No search box found, trying generic input[/yellow]")
            try:
                el = page.locator("input[type='text']").first
                await el.click()
                await el.fill(query)
                typed = True
                steps.append({"action": "type", "selector": "input[type=text]", "text": query, "success": True})
            except Exception:
                steps.append({"action": "type", "text": query, "success": False, "error": "No input found"})
                console.print("  → [red]Could not find any input field[/red]")

        await asyncio.sleep(delay)

        # Step 4: Submit search
        console.print("[bold cyan]Step 4:[/bold cyan] Submitting search...")
        try:
            await page.keyboard.press("Enter")
            await page.wait_for_load_state("domcontentloaded", timeout=10000)
            new_title = await page.title()
            new_url = page.url
            steps.append({"action": "press_enter", "success": True, "title": new_title, "url": new_url})
            console.print(f"  → Results page: [green]{new_title}[/green]")
        except Exception as e:
            steps.append({"action": "press_enter", "success": False, "error": str(e)})
            console.print(f"  → [red]Submit failed: {e}[/red]")

        await asyncio.sleep(delay)

        # Step 5: Extract results
        console.print("[bold cyan]Step 5:[/bold cyan] Extracting page content...")
        try:
            page_text = await page.inner_text("body")
            snippet = page_text[:500].replace("\n", " ").strip()
            final_url = page.url
            final_title = await page.title()
            steps.append({
                "action": "extract",
                "success": True,
                "url": final_url,
                "title": final_title,
                "content_length": len(page_text),
            })
            console.print(f"  → Extracted [green]{len(page_text)}[/green] characters")
        except Exception as e:
            snippet = ""
            final_url = page.url
            final_title = ""
            steps.append({"action": "extract", "success": False, "error": str(e)})

        # Step 6: Take screenshot
        console.print("[bold cyan]Step 6:[/bold cyan] Taking screenshot...")
        from pathlib import Path
        reports_dir = Path("reports")
        reports_dir.mkdir(exist_ok=True)
        screenshot_path = reports_dir / "demo_screenshot.png"
        try:
            await page.screenshot(path=str(screenshot_path), full_page=False)
            steps.append({"action": "screenshot", "path": str(screenshot_path), "success": True})
            console.print(f"  → Screenshot saved: [green]{screenshot_path}[/green]")
        except Exception as e:
            steps.append({"action": "screenshot", "success": False, "error": str(e)})

        await browser.close()

    duration = _time.monotonic() - start
    successful = sum(1 for s in steps if s.get("success"))
    total = len(steps)

    console.print()
    console.print(Panel(
        f"[bold green]Demo Complete![/bold green]\n\n"
        f"[bold]Goal:[/bold] {goal}\n"
        f"[bold]Final URL:[/bold] {final_url}\n"
        f"[bold]Final Title:[/bold] {final_title}\n"
        f"[bold]Steps:[/bold] {successful}/{total} succeeded\n"
        f"[bold]Duration:[/bold] {duration:.1f}s\n"
        f"[bold]Content Preview:[/bold]\n{snippet[:300]}...\n\n"
        f"[dim](Demo mode — deterministic scripted actions.\n"
        f"Set OPENAI_API_KEY for full LLM-powered autonomous navigation)[/dim]",
        border_style="green",
    ))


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
