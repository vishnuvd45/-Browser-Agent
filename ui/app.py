"""Streamlit interface for the browser agent with live view."""

from __future__ import annotations

import asyncio
import os
import sys
from pathlib import Path

import streamlit as st

# Ensure project root is on path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))


st.set_page_config(
    page_title="Browser Agent",
    page_icon="globe",
    layout="wide",
)


def main():
    st.title("Browser Agent")
    st.markdown("Autonomous goal-driven web navigation powered by LLM decision-making.")

    # Sidebar configuration
    with st.sidebar:
        st.header("Configuration")
        api_key = st.text_input(
            "OpenAI API Key",
            value=os.getenv("OPENAI_API_KEY", ""),
            type="password",
        )
        model = st.selectbox("Model", ["gpt-4o", "gpt-4o-mini", "gpt-4-turbo"], index=0)
        max_steps = st.slider("Max Steps", 5, 100, 50)
        headless = st.checkbox("Headless Mode", value=True)
        delay = st.slider("Action Delay (seconds)", 0.5, 5.0, 1.0, 0.5)

        st.divider()
        st.header("Safety")
        blocked = st.text_area("Blocked Domains (one per line)", "")
        allowed = st.text_area("Allowed Domains (one per line, empty = all)", "")

    # Main content
    col1, col2 = st.columns([2, 1])

    with col1:
        goal = st.text_area(
            "Goal",
            placeholder="e.g., Go to Wikipedia and find the population of Tokyo",
            height=80,
        )
        starting_url = st.text_input("Starting URL", value="https://www.google.com")

    with col2:
        st.markdown("### Quick Examples")
        examples = [
            "Find the population of Tokyo on Wikipedia",
            "Search for the latest Python release on python.org",
            "Find the weather in New York on weather.gov",
        ]
        for example in examples:
            if st.button(example, key=example, use_container_width=True):
                st.session_state["goal"] = example

    if "goal" in st.session_state and not goal:
        goal = st.session_state["goal"]

    # Run button
    if st.button("Run Agent", type="primary", use_container_width=True, disabled=not goal):
        if not api_key:
            st.error("Please set your OpenAI API key in the sidebar.")
            return

        blocked_list = [d.strip() for d in blocked.strip().split("\n") if d.strip()]
        allowed_list = [d.strip() for d in allowed.strip().split("\n") if d.strip()]

        # Progress containers
        status_container = st.empty()
        progress_bar = st.progress(0)
        screenshot_container = st.empty()
        log_container = st.container()
        result_container = st.empty()

        status_container.info(f"Starting agent with goal: {goal}")

        from src.agent import BrowserAgent

        agent = BrowserAgent(
            model=model,
            headless=headless,
            max_steps=max_steps,
            action_delay=delay,
            openai_api_key=api_key,
            blocked_domains=blocked_list if blocked_list else None,
            allowed_domains=allowed_list if allowed_list else None,
        )

        # Step callback for live updates
        step_logs = []

        def on_step(data):
            step_logs.append(data)
            progress = data.get("progress", 0) / 100
            progress_bar.progress(min(progress, 1.0))
            status_container.info(
                f"Step {data['step']}: {data['action']} | Progress: {data['progress']:.0f}%"
            )
            if data.get("screenshot_path") and Path(data["screenshot_path"]).exists():
                screenshot_container.image(data["screenshot_path"], caption=f"Step {data['step']}")
            with log_container:
                icon = "white_check_mark" if data["success"] else "x"
                st.markdown(
                    f"**Step {data['step']}** | {data['action']}  \n"
                    f"*{data.get('reasoning', '')[:150]}*"
                )

        agent.on_step(on_step)

        # Run the agent
        result = asyncio.run(agent.run(goal=goal, starting_url=starting_url))

        progress_bar.progress(1.0 if result.success else min(result.steps_taken / max_steps, 1.0))

        if result.success:
            status_container.success("Goal achieved!")
            result_container.markdown(f"""
### Result
- **Status:** Completed
- **Result:** {result.result}
- **Steps Taken:** {result.steps_taken}
- **Duration:** {result.duration_seconds:.1f}s
- **Report:** `{result.report_path}`
            """)
        else:
            status_container.error(f"Goal failed: {result.failure_reason}")
            result_container.markdown(f"""
### Result
- **Status:** Failed
- **Reason:** {result.failure_reason}
- **Steps Taken:** {result.steps_taken}
- **Duration:** {result.duration_seconds:.1f}s
- **Report:** `{result.report_path}`
            """)

        # Show extracted data
        if result.extracted_data:
            st.subheader("Extracted Data")
            st.json(result.extracted_data)

    # Footer
    st.divider()
    st.caption("Browser Agent v1.0.0 | Powered by Playwright + OpenAI")


if __name__ == "__main__":
    main()
