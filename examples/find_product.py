"""Example: Find a product on a shopping site and extract its price.

Usage:
    python -m examples.find_product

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
        max_steps=30,
        action_delay=1.5,
    )

    result = await agent.run(
        goal=(
            "Go to Amazon and search for 'mechanical keyboard'. "
            "Find the first result and report its name and price."
        ),
        starting_url="https://www.amazon.com",
    )

    print(f"\nSuccess: {result.success}")
    print(f"Result: {result.result}")
    print(f"Steps taken: {result.steps_taken}")
    print(f"Duration: {result.duration_seconds:.1f}s")
    print(f"Report: {result.report_path}")


if __name__ == "__main__":
    asyncio.run(main())
