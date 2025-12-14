from __future__ import annotations

from copy import deepcopy
from typing import Callable, Dict, List

from ..domain import SkillName, TaskStage
from ..tools.models import SearchToolResult
from .models import (
    AnalysisVerdict,
    CoreMemory,
    DeepPlan,
    EpisodicMemory,
    FinalReport,
    PlanInsights,
    PlanStrategy,
    ResearchState,
    ResearchTask,
    SearchEvidence,
    SemanticMemory,
    WorkflowState,
    WorkingMemory,
)
from ..skills.models import (
    AnalysisOutput,
    ExpansionOutput,
    FinalReportOutput,
    ReportOutput,
    ResearchPlanOutput,
    SearchParametersOutput,
)

SkillHandler = Callable[[ResearchState, object], ResearchState]


def create_initial_state(
    topic: str,
    *,
    max_depth: int = 3,
    max_data_collection_cycles: int = 3,
    max_analysis_cycles: int = 2,
    max_task_iterations: int = 6,
    max_child_tasks_per_node: int = 3,
    max_total_tasks: int = 20,
) -> ResearchState:
    """Initialize a fully-populated state tree for a new research run."""

    root_task = ResearchTask(topic=topic, depth=0)
    working = WorkingMemory(
        tasks={root_task.task_id: root_task}, active_task_id=root_task.task_id
    )
    workflow = WorkflowState(
        max_depth=max_depth,
        max_data_collection_cycles=max_data_collection_cycles,
        max_analysis_cycles=max_analysis_cycles,
        max_task_iterations=max_task_iterations,
        max_child_tasks_per_node=max_child_tasks_per_node,
        max_total_tasks=max_total_tasks,
        root_task_id=root_task.task_id,
    )
    return ResearchState(
        core=CoreMemory(),
        semantic=SemanticMemory(),
        episodic=EpisodicMemory(),
        workflow=workflow,
        working=working,
    )


def update_state_from_skill(
    state: ResearchState, skill: SkillName, output: object
) -> ResearchState:
    """Route a structured skill output to its handler."""

    handler = _SKILL_HANDLERS.get(skill)
    if handler is None:
        raise ValueError(f"No handler registered for skill {skill}")
    return handler(state, output)


def ingest_search_results(
    state: ResearchState, payload: SearchToolResult
) -> ResearchState:
    """Place tool output into the active task and advance the stage."""

    new_state = deepcopy(state)
    task = new_state.working.get_active_task()
    if not task:
        return new_state

    evidence = [
        SearchEvidence(
            query=item.query, findings=item.findings, source_urls=item.source_urls
        )
        for item in payload.items
    ]
    task.search_results.extend(evidence)
    task.pending_search_request = None
    task.data_collection_attempts += 1

    if _has_exceeded_data_collection(task, new_state):
        task.requires_expansion = False
        task.stage = TaskStage.REPORTING
        if not task.forced_completion_reason:
            task.forced_completion_reason = "Exceeded maximum data collection cycles"
        return new_state

    task.stage = TaskStage.ANALYSIS
    return new_state


def _apply_plan_output(
    state: ResearchState, output: ResearchPlanOutput
) -> ResearchState:
    new_state = deepcopy(state)
    task = new_state.working.get_active_task()
    if not task:
        return new_state

    task.plan = DeepPlan(
        objective=output.analysis_goal,
        insights=PlanInsights(
            known_information=output.known_information,
            knowledge_gaps=output.missing_information,
        ),
        strategy=PlanStrategy(
            direct_search_queries=output.search_queries,
            data_requirements=output.data_requirements,
            subtopics=output.subtopics,
        ),
        ai_response=output.ai_response,
    )
    task.stage = TaskStage.TOOL_PARAMETERIZATION
    return new_state


def _apply_search_parameters_output(
    state: ResearchState, output: SearchParametersOutput
) -> ResearchState:
    new_state = deepcopy(state)
    task = new_state.working.get_active_task()
    if not task:
        return new_state

    task.pending_search_request = output.parameters
    task.stage = TaskStage.DATA_COLLECTION
    return new_state


def _apply_analysis_output(
    state: ResearchState, output: AnalysisOutput
) -> ResearchState:
    new_state = deepcopy(state)
    task = new_state.working.get_active_task()
    if not task:
        return new_state

    task.analysis = AnalysisVerdict(
        summary=output.summary,
        is_sufficient=output.is_sufficient,
        missing_information=output.missing_information,
        recommended_subtopics=output.recommended_subtopics,
        ai_response=output.ai_response,
    )
    task.analysis_iterations += 1

    if _has_exceeded_analysis(task, new_state):
        task.requires_expansion = False
        task.stage = TaskStage.REPORTING
        if not task.forced_completion_reason:
            task.forced_completion_reason = "Exceeded maximum analysis cycles"
        return new_state

    needs_expansion = (
        output.needs_expansion and task.depth < new_state.workflow.max_depth
    )
    task.requires_expansion = needs_expansion
    if needs_expansion:
        task.stage = TaskStage.EXPANSION_IDEATION
    else:
        task.stage = TaskStage.REPORTING
    return new_state


def _apply_expansion_output(
    state: ResearchState, output: ExpansionOutput
) -> ResearchState:
    new_state = deepcopy(state)
    task = new_state.working.get_active_task()
    if not task:
        return new_state

    if task.depth + 1 > new_state.workflow.max_depth:
        task.stage = TaskStage.REPORTING
        task.requires_expansion = False
        return new_state

    workflow = new_state.workflow
    existing_children = len(task.pending_child_ids) + len(task.completed_child_ids)
    remaining_for_task = workflow.max_child_tasks_per_node - existing_children
    if remaining_for_task <= 0:
        task.stage = TaskStage.REPORTING
        task.requires_expansion = False
        if not task.forced_completion_reason:
            task.forced_completion_reason = "Reached child task limit"
        return new_state

    available_global = workflow.max_total_tasks - len(new_state.working.tasks)
    if available_global <= 0:
        task.stage = TaskStage.REPORTING
        task.requires_expansion = False
        if not task.forced_completion_reason:
            task.forced_completion_reason = "Reached global task limit"
        return new_state

    allowed_new_children = min(remaining_for_task, available_global)
    existing_topics = {t.topic.lower() for t in new_state.working.tasks.values()}

    child_ids: List[str] = []
    for subtopic in output.subtopics:
        normalized = subtopic.strip()
        if not normalized:
            continue
        key = normalized.lower()
        if key in existing_topics:
            continue
        child = ResearchTask(
            topic=normalized, depth=task.depth + 1, parent_id=task.task_id
        )
        new_state.working.tasks[child.task_id] = child
        child_ids.append(child.task_id)
        existing_topics.add(key)
        task.total_children_spawned += 1
        if len(child_ids) >= allowed_new_children:
            break

    if not child_ids:
        task.stage = TaskStage.REPORTING
        task.requires_expansion = False
        if not task.forced_completion_reason:
            task.forced_completion_reason = "No eligible subtopics generated"
        return new_state

    task.pending_child_ids = child_ids.copy()
    new_state.workflow.pending_task_ids.extend(child_ids)
    task.stage = TaskStage.AWAITING_CHILDREN
    task.requires_expansion = False
    new_state.working.active_task_id = None
    return _activate_next_task(new_state)


def _apply_report_output(state: ResearchState, output: ReportOutput) -> ResearchState:
    new_state = deepcopy(state)
    task = new_state.working.get_active_task()
    if not task:
        return new_state

    task.synthesized_report = output.conclusion
    task.stage = TaskStage.COMPLETE
    new_state.workflow.completed_task_ids.append(task.task_id)

    if task.parent_id:
        parent = new_state.working.tasks.get(task.parent_id)
        if parent:
            parent.child_insights.append(output.conclusion)
            if task.task_id in parent.pending_child_ids:
                parent.pending_child_ids.remove(task.task_id)
                parent.completed_child_ids.append(task.task_id)
            if (
                not parent.pending_child_ids
                and parent.stage == TaskStage.AWAITING_CHILDREN
            ):
                parent.stage = TaskStage.REPORTING
                new_state.workflow.pending_task_ids.insert(0, parent.task_id)

    new_state.working.active_task_id = None
    new_state = _activate_next_task(new_state)
    new_state.workflow.all_tasks_complete = (
        not new_state.working.active_task_id
        and not any(
            t.stage != TaskStage.COMPLETE for t in new_state.working.tasks.values()
        )
    )
    return new_state


def _apply_final_report_output(
    state: ResearchState, output: FinalReportOutput
) -> ResearchState:
    new_state = deepcopy(state)
    new_state.final_report = FinalReport(
        markdown_report=output.markdown_report,
        ai_response=output.ai_response,
        key_insights=list(output.key_insights or []),
        open_questions=list(output.open_questions or []),
    )
    new_state.workflow.all_tasks_complete = True
    return new_state


def _activate_next_task(state: ResearchState) -> ResearchState:
    """Pick the next task from the queue if there is no active task."""

    if state.working.get_active_task():
        return state

    while state.workflow.pending_task_ids:
        candidate_id = state.workflow.pending_task_ids.pop(0)
        candidate = state.working.tasks.get(candidate_id)
        if candidate and candidate.stage != TaskStage.COMPLETE:
            state.working.active_task_id = candidate_id
            return state

    state.workflow.all_tasks_complete = True
    return state


def _has_exceeded_data_collection(task: ResearchTask, state: ResearchState) -> bool:
    workflow = state.workflow
    total_iterations = task.data_collection_attempts + task.analysis_iterations
    if task.data_collection_attempts >= workflow.max_data_collection_cycles:
        return True
    if total_iterations >= workflow.max_task_iterations:
        return True
    return False


def _has_exceeded_analysis(task: ResearchTask, state: ResearchState) -> bool:
    workflow = state.workflow
    total_iterations = task.data_collection_attempts + task.analysis_iterations
    if task.analysis_iterations >= workflow.max_analysis_cycles:
        return True
    if total_iterations >= workflow.max_task_iterations:
        return True
    return False


_SKILL_HANDLERS: Dict[SkillName, SkillHandler] = {
    SkillName.PLAN_RESEARCH: _apply_plan_output,
    SkillName.PREPARE_SEARCH: _apply_search_parameters_output,
    SkillName.ANALYZE_FINDINGS: _apply_analysis_output,
    SkillName.EXPAND_SUBTOPICS: _apply_expansion_output,
    SkillName.SYNTHESIZE_REPORT: _apply_report_output,
    SkillName.FINAL_REPORT: _apply_final_report_output,
}
