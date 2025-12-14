from __future__ import annotations

from typing import List

from pydantic import BaseModel, Field

from ..tools.models import TavilySearchRequest


class ResearchPlanOutput(BaseModel):
    """Structured fields returned by the planning skill."""

    ai_response: str = Field(description="The AI's conversational response to the user")
    analysis_goal: str = Field(
        description="The primary objective of the research analysis"
    )
    known_information: List[str] = Field(
        default_factory=list,
        description="List of information already known about the topic",
    )
    missing_information: List[str] = Field(
        default_factory=list,
        description="List of information gaps that need to be filled",
    )
    search_queries: List[str] = Field(
        default_factory=list, description="Suggested search queries to gather data"
    )
    data_requirements: List[str] = Field(
        default_factory=list, description="Specific data types or sources required"
    )
    subtopics: List[str] = Field(
        default_factory=list, description="Potential subtopics for deeper exploration"
    )


class AnalysisOutput(BaseModel):
    """Structured output from the findings analysis skill."""

    ai_response: str = Field(
        description="The AI's conversational response explaining the analysis"
    )
    summary: str = Field(description="A concise summary of the gathered findings")
    is_sufficient: bool = Field(
        description="Whether the current findings are sufficient to answer the query"
    )
    missing_information: List[str] = Field(
        default_factory=list, description="List of remaining information gaps"
    )
    needs_expansion: bool = Field(
        default=False, description="Whether additional subtopics should be explored"
    )
    recommended_subtopics: List[str] = Field(
        default_factory=list, description="Suggested subtopics for further research"
    )


class ExpansionOutput(BaseModel):
    """Structured child-topic generation output."""

    ai_response: str = Field(
        description="The AI's response explaining the subtopic suggestions"
    )
    subtopics: List[str] = Field(
        default_factory=list, description="List of recommended subtopics to explore"
    )


class ReportOutput(BaseModel):
    """Structured final synthesis output."""

    ai_response: str = Field(description="The AI's final conversational response")
    bullet_summary: List[str] = Field(
        default_factory=list, description="Bullet points summarizing key findings"
    )
    conclusion: str = Field(description="The overall conclusion of the research")


class SearchParametersOutput(BaseModel):
    """LLM output for configuring the Tavily search tool."""

    ai_response: str = Field(
        description="The AI's explanation of the chosen search parameters"
    )
    parameters: TavilySearchRequest = Field(
        description="The configured search parameters for Tavily API"
    )


class FinalReportOutput(BaseModel):
    """End-of-run deliverable produced by the final report skill."""

    ai_response: str = Field(
        description="The AI's conversational response tying findings to the user request"
    )
    markdown_report: str = Field(
        description="Extended Markdown document covering context, evidence, insights, and recommendations"
    )
    key_insights: List[str] = Field(
        default_factory=list,
        description="Bullet list of the most important takeaways",
    )
    open_questions: List[str] = Field(
        default_factory=list,
        description="Outstanding questions or suggested follow-up investigations",
    )
