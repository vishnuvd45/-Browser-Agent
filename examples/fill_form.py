"""Example: Fill out a form on a test website.

Usage:
    python -m examples.fill_form

Uses httpbin.org/forms/post as a safe test form.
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
        allowed_domains=["httpbin.org"],
    )

    result = await agent.run(
        goal=(
            "Fill out the form at httpbin.org/forms/post. "
            "Enter 'John Doe' as the customer name, select a medium pizza with cheese topping, "
            "and submit the form. Report what the response page shows."
        ),
        starting_url="https://httpbin.org/forms/post",
    )

    print(f"\nSuccess: {result.success}")
    print(f"Result: {result.result}")
    print(f"Steps taken: {result.steps_taken}")
    print(f"Duration: {result.duration_seconds:.1f}s")
    print(f"Report: {result.report_path}")


if __name__ == "__main__":
    asyncio.run(main())
