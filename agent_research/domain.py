from enum import Enum


class SkillName(str, Enum):
    """LLM skill identifiers used by the coordinator."""

    PLAN_RESEARCH = "plan_research"
    PREPARE_SEARCH = "prepare_search"
    ANALYZE_FINDINGS = "analyze_findings"
    EXPAND_SUBTOPICS = "expand_subtopics"
    SYNTHESIZE_REPORT = "synthesize_report"
    FINAL_REPORT = "final_report"


class ToolName(str, Enum):
    """Tool identifiers for non-LLM actions."""

    WEB_SEARCH = "web_search"


class TaskStage(str, Enum):
    """Represents the next required step for a research task."""

    PLANNING = "planning"
    TOOL_PARAMETERIZATION = "tool_parameterization"
    DATA_COLLECTION = "data_collection"
    ANALYSIS = "analysis"
    EXPANSION_IDEATION = "expansion_ideation"
    AWAITING_CHILDREN = "awaiting_children"
    REPORTING = "reporting"
    COMPLETE = "complete"
