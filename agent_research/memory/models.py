from __future__ import annotations

from typing import Dict, List, Optional
from uuid import uuid4

from pydantic import BaseModel, Field

from ..domain import TaskStage
from ..tools.models import TavilySearchRequest


class CoreMemory(BaseModel):
    """Identity and persona that stay constant for the agent."""

    agent_name: str = "Research Analyzer"
    persona: str = (
        "A methodical AI researcher who decomposes complex queries into "
        "actionable research plans and validates findings with external data."
    )


class SemanticMemory(BaseModel):
    """Long-lived knowledge about domains and preferences."""

    focus_domains: List[str] = Field(
        default_factory=lambda: ["technology", "economics", "science"]
    )
    style_guidelines: List[str] = Field(
        default_factory=lambda: [
            "Reason step-by-step",
            "Surface assumptions explicitly",
            "Track unanswered questions",
        ]
    )


class EpisodicEvent(BaseModel):
    """Record of a meaningful research run."""

    topic: str
    outcome: str
    depth: int


class EpisodicMemory(BaseModel):
    """Stores historical interaction summaries."""

    events: List[EpisodicEvent] = Field(default_factory=list)


class PlanInsights(BaseModel):
    """Grouped knowledge signals captured during planning."""

    known_information: List[str] = Field(default_factory=list)
    knowledge_gaps: List[str] = Field(default_factory=list)


class PlanStrategy(BaseModel):
    """Actionable directions distilled from the plan."""

    direct_search_queries: List[str] = Field(default_factory=list)
    data_requirements: List[str] = Field(default_factory=list)
    subtopics: List[str] = Field(default_factory=list)


class DeepPlan(BaseModel):
    """Full plan returned by the planning skill."""

    objective: str
    insights: PlanInsights = Field(default_factory=PlanInsights)
    strategy: PlanStrategy = Field(default_factory=PlanStrategy)
    ai_response: str


class SearchEvidence(BaseModel):
    """Single search result bundle from the web search tool."""

    query: str
    findings: List[str] = Field(default_factory=list)
    source_urls: List[str] = Field(default_factory=list)


class AnalysisVerdict(BaseModel):
    """Structured summary of the analysis skill."""

    summary: str
    is_sufficient: bool
    missing_information: List[str] = Field(default_factory=list)
    recommended_subtopics: List[str] = Field(default_factory=list)
    ai_response: str


class FinalReport(BaseModel):
    """Container for the final run-wide deliverable."""

    markdown_report: str
    ai_response: str
    key_insights: List[str] = Field(default_factory=list)
    open_questions: List[str] = Field(default_factory=list)


class ResearchTask(BaseModel):
    """Represents a single node in the research tree."""

    task_id: str = Field(default_factory=lambda: str(uuid4()))
    topic: str
    depth: int
    stage: TaskStage = TaskStage.PLANNING
    data_collection_attempts: int = 0
    analysis_iterations: int = 0
    plan: Optional[DeepPlan] = None
    search_results: List[SearchEvidence] = Field(default_factory=list)
    analysis: Optional[AnalysisVerdict] = None
    pending_search_request: Optional[TavilySearchRequest] = None
    requires_expansion: bool = False
    forced_completion_reason: Optional[str] = None
    pending_child_ids: List[str] = Field(default_factory=list)
    completed_child_ids: List[str] = Field(default_factory=list)
    parent_id: Optional[str] = None
    child_insights: List[str] = Field(default_factory=list)
    synthesized_report: Optional[str] = None
    total_children_spawned: int = 0


class WorkingMemory(BaseModel):
    """Short-lived data for the active workflow."""

    tasks: Dict[str, ResearchTask] = Field(default_factory=dict)
    active_task_id: Optional[str] = None

    def get_active_task(self) -> Optional[ResearchTask]:
        """Return the currently selected task, if any."""
        if self.active_task_id:
            return self.tasks.get(self.active_task_id)
        return None


class WorkflowState(BaseModel):
    """Flags that drive the deterministic coordinator."""

    # Configuration limits
    max_depth: int = 3
    max_data_collection_cycles: int = 3
    max_analysis_cycles: int = 2
    max_task_iterations: int = 6
    max_child_tasks_per_node: int = 3
    max_total_tasks: int = 20

    # Dynamic routing state
    pending_task_ids: List[str] = Field(default_factory=list)
    completed_task_ids: List[str] = Field(default_factory=list)
    root_task_id: Optional[str] = None
    all_tasks_complete: bool = False


class ResearchState(BaseModel):
    """Full memory object available to the engine layer."""

    core: CoreMemory
    semantic: SemanticMemory
    episodic: EpisodicMemory
    workflow: WorkflowState
    working: WorkingMemory
    final_report: Optional[FinalReport] = None

    @property
    def active_task(self) -> Optional[ResearchTask]:
        """Shortcut for accessing the current task."""
        return self.working.get_active_task()
