from __future__ import annotations

from ..actions import CoordinatorDecision
from ..domain import SkillName, TaskStage, ToolName
from ..memory.models import ResearchState, ResearchTask


class ResearchCoordinator:
    """Deterministic state machine that decides the next action."""

    def next_action(self, state: ResearchState) -> CoordinatorDecision:
        task = state.active_task
        if not task:
            return self._handle_no_active_task(state)

        if task.stage == TaskStage.COMPLETE:
            return self._handle_completed_task(state)

        if task.depth >= state.workflow.max_depth and task.stage != TaskStage.REPORTING:
            return CoordinatorDecision.llm(
                skill=SkillName.SYNTHESIZE_REPORT,
                task_id=task.task_id,
                reason="Depth limit reached; summarizing instead of recursing",
            )

        return self._route_by_stage(task)

    def _handle_no_active_task(self, state: ResearchState) -> CoordinatorDecision:
        if state.workflow.all_tasks_complete:
            if not state.final_report:
                target_id = state.workflow.root_task_id or "final-report"
                return CoordinatorDecision.llm(
                    skill=SkillName.FINAL_REPORT,
                    task_id=target_id,
                    reason="All tasks complete; generate final deliverable",
                )
            return CoordinatorDecision.complete("All research tasks finished")
        return CoordinatorDecision.noop("No active task yet; awaiting state update")

    def _handle_completed_task(self, state: ResearchState) -> CoordinatorDecision:
        if state.workflow.all_tasks_complete:
            return CoordinatorDecision.complete("All research tasks finished")
        return CoordinatorDecision.noop("Current task already completed")

    def _route_by_stage(self, task: ResearchTask) -> CoordinatorDecision:
        stage = task.stage
        if stage == TaskStage.PLANNING:
            return CoordinatorDecision.llm(
                skill=SkillName.PLAN_RESEARCH,
                task_id=task.task_id,
                reason="Plan the research steps",
            )
        if stage == TaskStage.TOOL_PARAMETERIZATION:
            return CoordinatorDecision.llm(
                skill=SkillName.PREPARE_SEARCH,
                task_id=task.task_id,
                reason="Decide Tavily search parameters",
            )
        if stage == TaskStage.DATA_COLLECTION:
            if not task.pending_search_request:
                return CoordinatorDecision.llm(
                    skill=SkillName.PREPARE_SEARCH,
                    task_id=task.task_id,
                    reason="Missing search parameters; regenerate",
                )
            return CoordinatorDecision.tool(
                tool=ToolName.WEB_SEARCH,
                task_id=task.task_id,
                reason="Run web searches defined in the plan",
            )
        if stage == TaskStage.ANALYSIS:
            return CoordinatorDecision.llm(
                skill=SkillName.ANALYZE_FINDINGS,
                task_id=task.task_id,
                reason="Evaluate whether findings satisfy the goal",
            )
        if stage == TaskStage.EXPANSION_IDEATION:
            return CoordinatorDecision.llm(
                skill=SkillName.EXPAND_SUBTOPICS,
                task_id=task.task_id,
                reason="Generate subtopics for deeper exploration",
            )
        if stage == TaskStage.AWAITING_CHILDREN:
            return CoordinatorDecision.noop(
                "Waiting for delegated child tasks to finish"
            )
        if stage == TaskStage.REPORTING:
            return CoordinatorDecision.llm(
                skill=SkillName.SYNTHESIZE_REPORT,
                task_id=task.task_id,
                reason="Synthesize findings and conclude",
            )
        return CoordinatorDecision.noop("No matching action for the current stage")
