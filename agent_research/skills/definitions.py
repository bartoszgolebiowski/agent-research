"""Skill definitions used by the research workflow."""

from .base import SkillDefinition
from .models import (
    AnalysisOutput,
    ExpansionOutput,
    FinalReportOutput,
    ReportOutput,
    ResearchPlanOutput,
    SearchParametersOutput,
)
from ..domain import SkillName

RESEARCH_PLAN_SKILL = SkillDefinition(
    name=SkillName.PLAN_RESEARCH,
    template_name="skills/research_plan.j2",
    output_model=ResearchPlanOutput,
)

PREPARE_SEARCH_SKILL = SkillDefinition(
    name=SkillName.PREPARE_SEARCH,
    template_name="skills/prepare_search.j2",
    output_model=SearchParametersOutput,
)

ANALYZE_FINDINGS_SKILL = SkillDefinition(
    name=SkillName.ANALYZE_FINDINGS,
    template_name="skills/analyze_findings.j2",
    output_model=AnalysisOutput,
)

EXPAND_SUBTOPICS_SKILL = SkillDefinition(
    name=SkillName.EXPAND_SUBTOPICS,
    template_name="skills/expand_subtopics.j2",
    output_model=ExpansionOutput,
)

SYNTHESIZE_REPORT_SKILL = SkillDefinition(
    name=SkillName.SYNTHESIZE_REPORT,
    template_name="skills/synthesize_report.j2",
    output_model=ReportOutput,
)

FINAL_REPORT_SKILL = SkillDefinition(
    name=SkillName.FINAL_REPORT,
    template_name="skills/final_report.j2",
    output_model=FinalReportOutput,
)

ALL_SKILLS = [
    RESEARCH_PLAN_SKILL,
    PREPARE_SEARCH_SKILL,
    ANALYZE_FINDINGS_SKILL,
    EXPAND_SUBTOPICS_SKILL,
    SYNTHESIZE_REPORT_SKILL,
    FINAL_REPORT_SKILL,
]
