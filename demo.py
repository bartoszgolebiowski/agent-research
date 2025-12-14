"""End-to-end demo that runs the high-level ResearchAgent."""

from __future__ import annotations

import os
from pathlib import Path

from dotenv import load_dotenv

from agent_research import ResearchAgent


def ensure_env_loaded() -> None:
    """Load .env from repo root if available."""

    env_path = Path(__file__).resolve().parents[1] / ".env"
    if env_path.exists():
        load_dotenv(env_path)
    else:
        load_dotenv()


def main() -> None:
    ensure_env_loaded()

    topic = os.getenv(
        "DEMO_TOPIC",
        "What are the prices for plasters and finishing coats at home 150m2? in poland in świętokrzyskie region. 2025 year.",
    )
    max_depth = int(os.getenv("DEMO_MAX_DEPTH", "2"))
    max_steps = int(os.getenv("DEMO_MAX_STEPS", "64"))
    max_child_tasks = int(os.getenv("DEMO_MAX_CHILD_TASKS", "3"))
    max_total_tasks = int(os.getenv("DEMO_MAX_TOTAL_TASKS", "20"))

    agent = ResearchAgent.from_env(
        max_depth=max_depth,
        max_steps=max_steps,
        max_child_tasks_per_node=max_child_tasks,
        max_total_tasks=max_total_tasks,
    )
    result = agent.run(topic)

    output_path = Path("research_result.json")
    output_path.write_text(result.state.model_dump_json(indent=2), encoding="utf-8")
    print(f"Research state saved to {output_path.resolve()}")

    report_path = Path("research_report.md")
    report_path.write_text(result.build_markdown_report(), encoding="utf-8")

    print(f"Markdown report saved to {report_path.resolve()}")
    print("\n=== Research Complete ===")
    print(f"Steps executed: {result.steps_executed}")
    print(f"All tasks complete: {result.completed}")

    summary = result.root_summary
    if summary:
        print("\n=== Root Task Summary ===\n")
        print(summary)
    else:
        print("\nRoot task has not produced a final summary yet.")


if __name__ == "__main__":
    main()
