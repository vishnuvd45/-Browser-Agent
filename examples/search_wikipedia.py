"""Example: Search Wikipedia for a topic and extract information.

Usage:
    python -m examples.search_wikipedia

Requires OPENAI_API_KEY environment variable.
"""

import asyncio
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from src.agent import BrowserAgent


async def main():
    agent = BrowserAgent(
        model="gpt-4o",
        headless=True,
        max_steps=20,
        action_delay=1.0,
    )

    result = await agent.run(
        goal="Go to Wikipedia and find the population of Tokyo. Report the population number.",
        starting_url="https://en.wikipedia.org",
    )

    print(f"\nSuccess: {result.success}")
    print(f"Result: {result.result}")
    print(f"Steps taken: {result.steps_taken}")
    print(f"Duration: {result.duration_seconds:.1f}s")
    print(f"Report: {result.report_path}")

    if result.extracted_data:
        print(f"Extracted data: {result.extracted_data}")


if __name__ == "__main__":
    asyncio.run(main())
