from __future__ import annotations

import logging
import os
from dataclasses import dataclass
from typing import Dict, List, Optional, Tuple

import requests

from .actions import ActionType
from .domain import SkillName
from .engine import LLMExecutor, ResearchCoordinator
from .llm import LLMCallError
from .logger import get_agent_logger
from .memory import (
    ResearchState,
    create_initial_state,
    ingest_search_results,
    update_state_from_skill,
)
from .tools.search import TavilySearchClient

logger = logging.getLogger(__name__)


@dataclass(slots=True)
class ResearchAgentConfig:
    """Runtime configuration for the research agent."""

    max_depth: int = 3
    max_steps: int = 12
    max_data_collection_cycles: int = 3
    max_analysis_cycles: int = 2
    max_task_iterations: int = 6
    max_child_tasks_per_node: int = 3
    max_total_tasks: int = 20


@dataclass(slots=True)
class ResearchAgentResult:
    """Return value from a full agent run."""

    state: ResearchState
    steps_executed: int
    completed: bool

    @property
    def root_summary(self) -> Optional[str]:
        if self.state.final_report and self.state.final_report.ai_response:
            return self.state.final_report.ai_response
        root_id = self.state.workflow.root_task_id
        if not root_id:
            return None
        return self.state.working.tasks[root_id].synthesized_report

    def build_markdown_report(self) -> str:
        """Return the Markdown deliverable, preferring the final-report skill output."""

        final_report = self.state.final_report
        if final_report and final_report.markdown_report:
            return final_report.markdown_report.rstrip()

        raise RuntimeError("Final report is not available")


class ResearchAgent:
    """High-level entry point that hides coordinator/LLM/tool orchestration."""

    def __init__(
        self,
        *,
        llm_executor: LLMExecutor,
        tavily_client: TavilySearchClient,
        config: Optional[ResearchAgentConfig] = None,
        coordinator: Optional[ResearchCoordinator] = None,
    ) -> None:
        self._llm_executor = llm_executor
        self._tavily_client = tavily_client
        self._config = config or ResearchAgentConfig()
        self._coordinator = coordinator or ResearchCoordinator()
        self._logger = get_agent_logger()

    @classmethod
    def from_env(
        cls,
        *,
        max_depth: int = 3,
        max_steps: int = 12,
        max_data_collection_cycles: int = 2,
        max_analysis_cycles: int = 2,
        max_task_iterations: int = 4,
        max_child_tasks_per_node: int = 3,
        max_total_tasks: int = 20,
    ) -> "ResearchAgent":
        """Create an agent wired to environment-configured dependencies."""

        llm_executor = LLMExecutor.from_env()
        tavily_key = os.getenv("TAVILY_API_KEY")
        if not tavily_key:
            raise RuntimeError("TAVILY_API_KEY is required to perform web research")
        tavily_client = TavilySearchClient(
            api_key=tavily_key,
        )
        return cls(
            llm_executor=llm_executor,
            tavily_client=tavily_client,
            config=ResearchAgentConfig(
                max_depth=max_depth,
                max_steps=max_steps,
                max_data_collection_cycles=max_data_collection_cycles,
                max_analysis_cycles=max_analysis_cycles,
                max_task_iterations=max_task_iterations,
                max_child_tasks_per_node=max_child_tasks_per_node,
                max_total_tasks=max_total_tasks,
            ),
        )

    def run(
        self,
        topic: str,
        *,
        max_depth: Optional[int] = None,
        max_steps: Optional[int] = None,
    ) -> ResearchAgentResult:
        """Execute the research workflow for the given topic."""

        depth = max_depth if max_depth is not None else self._config.max_depth
        step_limit = max_steps if max_steps is not None else self._config.max_steps

        state = create_initial_state(
            topic=topic,
            max_depth=depth,
            max_data_collection_cycles=self._config.max_data_collection_cycles,
            max_analysis_cycles=self._config.max_analysis_cycles,
            max_task_iterations=self._config.max_task_iterations,
            max_child_tasks_per_node=self._config.max_child_tasks_per_node,
            max_total_tasks=self._config.max_total_tasks,
        )
        steps_executed = 0
        for step in range(step_limit):
            steps_executed = step + 1
            decision = self._coordinator.next_action(state)

            if decision.action_type == ActionType.COMPLETE:
                break
            if decision.action_type == ActionType.NOOP:
                break

            if decision.action_type == ActionType.LLM_SKILL and decision.skill:
                context = self._build_prompt_context(state)
                output = self._llm_call(decision.skill, context)
                state = update_state_from_skill(state, decision.skill, output)
                continue

            if decision.action_type == ActionType.TOOL and decision.tool_type:
                state = self._execute_tool(state, decision.task_id)
                continue

            raise RuntimeError(f"Unhandled coordinator decision: {decision}")
        else:
            # Only executed if the for-loop does not break
            message = (
                "Reached step limit before completion. Consider increasing max_steps."
            )
            logger.warning(message)
            self._logger.warning(message)

        completed = state.workflow.all_tasks_complete
        return ResearchAgentResult(
            state=state, steps_executed=steps_executed, completed=completed
        )

    def _build_prompt_context(self, state: ResearchState) -> Dict[str, object]:
        return {
            "state": state,
            "core": state.core,
            "semantic": state.semantic,
            "episodic": state.episodic,
            "workflow": state.workflow,
            "working": state.working,
        }

    def _llm_call(self, skill_name: SkillName, context: Dict[str, object]):
        try:
            return self._llm_executor.execute(skill_name, context)
        except LLMCallError as exc:
            raise RuntimeError(
                f"LLM call failed for {skill_name.value}: {exc}"
            ) from exc

    def _execute_tool(
        self, state: ResearchState, task_id_override: Optional[str]
    ) -> ResearchState:
        task = state.active_task
        if not task or not task.pending_search_request:
            raise RuntimeError("Coordinator requested Tavily search without parameters")
        target_task_id = task_id_override or task.task_id
        try:
            result = self._tavily_client.search(
                target_task_id, task.pending_search_request
            )
        except requests.RequestException as exc:
            raise RuntimeError("Tavily request failed") from exc
        return ingest_search_results(state, result)
