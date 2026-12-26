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
    """Run a full multi-step demo using Playwright — no API key needed.

    Uses Wikipedia instead of Google to avoid CAPTCHA issues.
    Performs: navigate → search → click article → read content →
    click internal links → extract data → take screenshots.
    """
    import time as _time
    from pathlib import Path
    from playwright.async_api import async_playwright

    steps: list[dict] = []
    start = _time.monotonic()
    reports_dir = Path("reports")
    reports_dir.mkdir(exist_ok=True)

    # Extract search query from goal
    query = goal
    for prefix in ("search for ", "find ", "look up ", "google ", "search "):
        if goal.lower().startswith(prefix):
            query = goal[len(prefix):]
            break

    console.print(Panel(
        f"[bold]Goal:[/bold] {goal}\n"
        f"[bold]Search Query:[/bold] {query}\n"
        f"[bold]Strategy:[/bold] Wikipedia multi-page navigation demo",
        title="Demo Plan",
        border_style="yellow",
    ))

    async with async_playwright() as pw:
        browser = await pw.chromium.launch(headless=headless)
        context = await browser.new_context(
            viewport={"width": 1280, "height": 800},
            user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36",
        )
        page = await context.new_page()

        step_num = 0

        async def log_step(description: str, detail: str = "", success: bool = True) -> None:
            nonlocal step_num
            step_num += 1
            icon = "[green]✓[/green]" if success else "[red]✗[/red]"
            console.print(f"\n[bold cyan]Step {step_num}:[/bold cyan] {description}")
            if detail:
                console.print(f"  {icon} {detail}")
            steps.append({"step": step_num, "action": description, "detail": detail, "success": success})

        async def take_screenshot(name: str) -> str:
            path = reports_dir / f"demo_{name}.png"
            try:
                await asyncio.sleep(1)
                await page.screenshot(path=str(path), full_page=False, timeout=10000)
            except Exception:
                console.print(f"  [yellow]⚠[/yellow]  Screenshot skipped (page still loading)")
                return "(skipped)"
            return str(path)

        # ── Step 1: Open Wikipedia ──
        wiki_url = "https://en.wikipedia.org/wiki/Main_Page"
        await log_step("Launching browser and navigating to Wikipedia")
        await page.goto(wiki_url, wait_until="domcontentloaded", timeout=15000)
        title = await page.title()
        console.print(f"  [green]✓[/green] Page loaded: [bold]{title}[/bold]")
        ss = await take_screenshot("01_wikipedia_home")
        console.print(f"  📸 Screenshot: {ss}")
        await asyncio.sleep(delay + 1)

        # ── Step 2: Find and click search box ──
        await log_step("Finding search box on Wikipedia")
        search_input = page.locator('input#searchInput, input[name="search"]').first
        await search_input.click()
        console.print(f"  [green]✓[/green] Search box focused")
        await asyncio.sleep(delay)

        # ── Step 3: Type search query character by character ──
        await log_step(f"Typing search query: '{query}'")
        await search_input.fill("")
        for i, char in enumerate(query):
            await search_input.type(char, delay=80)
            if i % 5 == 4:
                console.print(f"  ⌨  Typed: '{query[:i+1]}'")
        console.print(f"  [green]✓[/green] Full query typed: [bold]{query}[/bold]")
        ss = await take_screenshot("02_search_typed")
        console.print(f"  📸 Screenshot: {ss}")
        await asyncio.sleep(delay + 1)

        # ── Step 4: Submit search ──
        await log_step("Submitting search")
        await page.keyboard.press("Enter")
        try:
            await page.wait_for_load_state("networkidle", timeout=15000)
        except Exception:
            await page.wait_for_load_state("domcontentloaded", timeout=10000)
        await asyncio.sleep(2)  # Extra wait for page to fully render
        result_title = await page.title()
        result_url = page.url
        console.print(f"  [green]✓[/green] Navigated to: [bold]{result_title}[/bold]")
        console.print(f"  🔗 URL: {result_url}")
        ss = await take_screenshot("03_search_results")
        console.print(f"  📸 Screenshot: {ss}")
        await asyncio.sleep(delay + 1)

        # ── Step 5: Check if we landed on article or search results ──
        on_article = "/wiki/" in page.url and "Special:Search" not in page.url
        if not on_article:
            await log_step("Scanning search results for best match")
            # Click first result link
            try:
                first_result = page.locator(".mw-search-result-heading a").first
                link_text = await first_result.inner_text()
                console.print(f"  [green]✓[/green] Found result: [bold]{link_text}[/bold]")
                await asyncio.sleep(delay)

                await log_step(f"Clicking on article: '{link_text}'")
                await first_result.click()
                await page.wait_for_load_state("domcontentloaded", timeout=10000)
                article_title = await page.title()
                console.print(f"  [green]✓[/green] Article loaded: [bold]{article_title}[/bold]")
                ss = await take_screenshot("04_article_page")
                console.print(f"  📸 Screenshot: {ss}")
                await asyncio.sleep(delay + 1)
            except Exception:
                console.print(f"  [yellow]⚠[/yellow]  No search results found, staying on current page")
        else:
            await log_step("Direct article match found — already on article page")
            console.print(f"  [green]✓[/green] Article: [bold]{result_title}[/bold]")

        # ── Step 6: Extract article content ──
        await log_step("Extracting article content")
        try:
            # Get first few paragraphs
            paragraphs = page.locator("#mw-content-text p")
            count = await paragraphs.count()
            extracted_text = []
            for i in range(min(count, 5)):
                text = await paragraphs.nth(i).inner_text()
                text = text.strip()
                if len(text) > 50:
                    extracted_text.append(text)
            article_content = "\n\n".join(extracted_text)
            console.print(f"  [green]✓[/green] Extracted [bold]{len(article_content)}[/bold] characters from {len(extracted_text)} paragraphs")
            # Show preview
            preview = article_content[:300].replace("\n", " ")
            console.print(f"\n  [dim]Preview:[/dim] {preview}...")
        except Exception as e:
            article_content = ""
            console.print(f"  [red]✗[/red] Extraction failed: {e}")
        await asyncio.sleep(delay + 1)

        # ── Step 7: Find and click an internal link ──
        await log_step("Looking for related internal links to explore")
        try:
            # Find content links (not navigation/footer)
            content_links = page.locator("#mw-content-text p a[href^='/wiki/']")
            link_count = await content_links.count()
            console.print(f"  [green]✓[/green] Found [bold]{link_count}[/bold] internal links")

            if link_count > 0:
                # Pick a meaningful link (skip very short ones)
                chosen_link = None
                for i in range(min(link_count, 10)):
                    link = content_links.nth(i)
                    text = await link.inner_text()
                    href = await link.get_attribute("href")
                    if len(text) > 3 and href and ":" not in href.split("/wiki/")[-1]:
                        chosen_link = link
                        chosen_text = text
                        break

                if chosen_link:
                    await asyncio.sleep(delay)
                    await log_step(f"Clicking related link: '{chosen_text}'")
                    await chosen_link.click()
                    await page.wait_for_load_state("domcontentloaded", timeout=10000)
                    new_title = await page.title()
                    console.print(f"  [green]✓[/green] Navigated to: [bold]{new_title}[/bold]")
                    console.print(f"  🔗 URL: {page.url}")
                    ss = await take_screenshot("05_related_article")
                    console.print(f"  📸 Screenshot: {ss}")
                    await asyncio.sleep(delay + 1)

                    # Extract from second article
                    await log_step("Extracting content from related article")
                    paragraphs2 = page.locator("#mw-content-text p")
                    count2 = await paragraphs2.count()
                    for i in range(min(count2, 3)):
                        text = (await paragraphs2.nth(i).inner_text()).strip()
                        if len(text) > 50:
                            preview2 = text[:200].replace("\n", " ")
                            console.print(f"  [dim]Preview:[/dim] {preview2}...")
                            break
                    console.print(f"  [green]✓[/green] Content extracted from second article")
                    await asyncio.sleep(delay)
        except Exception as e:
            console.print(f"  [yellow]⚠[/yellow]  Link exploration skipped: {e}")

        # ── Step 8: Go back to previous page ──
        await log_step("Navigating back to original article")
        await page.go_back()
        await page.wait_for_load_state("domcontentloaded", timeout=10000)
        back_title = await page.title()
        console.print(f"  [green]✓[/green] Back on: [bold]{back_title}[/bold]")
        await asyncio.sleep(delay)

        # ── Step 9: Extract table of contents ──
        await log_step("Extracting table of contents / section headings")
        try:
            headings = page.locator("#mw-content-text h2 .mw-headline, #mw-content-text h2")
            heading_count = await headings.count()
            sections = []
            for i in range(min(heading_count, 8)):
                h = (await headings.nth(i).inner_text()).strip()
                if h and h not in ("", "Contents"):
                    sections.append(h)
            if sections:
                console.print(f"  [green]✓[/green] Found [bold]{len(sections)}[/bold] sections:")
                for s in sections:
                    console.print(f"      • {s}")
            else:
                console.print(f"  [yellow]⚠[/yellow]  No section headings found")
        except Exception as e:
            console.print(f"  [yellow]⚠[/yellow]  TOC extraction skipped: {e}")
        await asyncio.sleep(delay)

        # ── Step 10: Scroll down and take final screenshot ──
        await log_step("Scrolling down the page")
        for i in range(3):
            await page.mouse.wheel(0, 400)
            await asyncio.sleep(0.5)
        console.print(f"  [green]✓[/green] Scrolled down 3 times")
        ss = await take_screenshot("06_scrolled")
        console.print(f"  📸 Screenshot: {ss}")
        await asyncio.sleep(delay)

        # ── Step 11: Final summary ──
        await log_step("Compiling results and generating report")
        final_url = page.url
        final_title = await page.title()

        # Keep browser open a moment so user can see it
        console.print(f"\n  [bold yellow]Browser stays open for 5 seconds so you can see it...[/bold yellow]")
        await asyncio.sleep(5)

        await browser.close()

    duration = _time.monotonic() - start
    successful = sum(1 for s in steps if s.get("success"))
    total = len(steps)

    console.print()
    console.print(Panel(
        f"[bold green]✅ Demo Complete![/bold green]\n\n"
        f"[bold]Goal:[/bold] {goal}\n"
        f"[bold]Pages Visited:[/bold] 3+ (Wikipedia home → article → related article → back)\n"
        f"[bold]Final URL:[/bold] {final_url}\n"
        f"[bold]Steps:[/bold] {successful}/{total} succeeded\n"
        f"[bold]Duration:[/bold] {duration:.1f}s\n"
        f"[bold]Screenshots:[/bold] {len(list(reports_dir.glob('demo_*.png')))} saved in reports/\n\n"
        f"[bold]Content Extracted:[/bold]\n{article_content[:400]}...\n\n"
        f"[dim](Demo mode — scripted multi-page navigation.\n"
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
