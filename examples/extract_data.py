"""Example: Extract structured data from multiple pages.

Usage:
    python -m examples.extract_data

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
        max_steps=25,
        action_delay=1.0,
    )

    result = await agent.run(
        goal=(
            "Go to Hacker News (news.ycombinator.com) and extract the titles "
            "and point counts of the top 5 stories on the front page. "
            "Report them as a list."
        ),
        starting_url="https://news.ycombinator.com",
    )

    print(f"\nSuccess: {result.success}")
    print(f"Result: {result.result}")
    print(f"Steps taken: {result.steps_taken}")
    print(f"Duration: {result.duration_seconds:.1f}s")
    print(f"Report: {result.report_path}")

    if result.extracted_data:
        print(f"\nExtracted data:")
        for key, value in result.extracted_data.items():
            print(f"  {key}: {value}")


if __name__ == "__main__":
    asyncio.run(main())
