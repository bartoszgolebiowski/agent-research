from __future__ import annotations

from enum import Enum
from typing import Dict, List, Optional, Union

from pydantic import BaseModel, Field


class TavilyTopic(str, Enum):
    GENERAL = "general"
    NEWS = "news"
    FINANCE = "finance"


class TavilySearchDepth(str, Enum):
    BASIC = "basic"
    ADVANCED = "advanced"


class TavilyTimeRange(str, Enum):
    DAY = "day"
    WEEK = "week"
    MONTH = "month"
    YEAR = "year"
    SHORT_DAY = "d"
    SHORT_WEEK = "w"
    SHORT_MONTH = "m"
    SHORT_YEAR = "y"


class TavilyIncludeAnswerOption(str, Enum):
    BASIC = "basic"
    ADVANCED = "advanced"


class TavilyRawContentFormat(str, Enum):
    MARKDOWN = "markdown"
    TEXT = "text"


class TavilySearchImage(BaseModel):
    url: str
    description: Optional[str] = None


class TavilySearchResultEntry(BaseModel):
    title: Optional[str] = None
    url: Optional[str] = None
    content: Optional[str] = None
    score: Optional[float] = None
    raw_content: Optional[str] = None
    favicon: Optional[str] = None


class TavilyUsage(BaseModel):
    credits: Optional[int] = None


class TavilySearchRequest(BaseModel):
    """Full Tavily /search payload shaped for LLM parameterization."""

    query: str
    auto_parameters: bool = False
    topic: TavilyTopic = TavilyTopic.GENERAL
    search_depth: TavilySearchDepth = TavilySearchDepth.BASIC
    chunks_per_source: Optional[int] = Field(default=None, ge=1, le=3)
    max_results: int = Field(default=5, ge=0, le=20)
    time_range: Optional[TavilyTimeRange] = None
    start_date: Optional[str] = None
    end_date: Optional[str] = None
    include_answer: Optional[Union[bool, TavilyIncludeAnswerOption]] = False
    include_raw_content: Optional[Union[bool, TavilyRawContentFormat]] = False
    include_images: bool = False
    include_image_descriptions: bool = False
    include_favicon: bool = False
    include_domains: List[str] = Field(default_factory=list)
    exclude_domains: List[str] = Field(default_factory=list)
    include_usage: bool = False


class TavilySearchResponse(BaseModel):
    """Subset of Tavily response data retained by the coordinator."""

    query: str
    answer: Optional[str] = None
    images: List[TavilySearchImage] = Field(default_factory=list)
    results: List[TavilySearchResultEntry] = Field(default_factory=list)
    auto_parameters: Optional[Dict[str, str]] = None
    response_time: Optional[float] = None
    usage: Optional[TavilyUsage] = None
    request_id: Optional[str] = None


class SearchToolItem(BaseModel):
    """Single hit returned by the web search tool after normalization."""

    query: str
    findings: List[str] = Field(default_factory=list)
    source_urls: List[str] = Field(default_factory=list)


class SearchToolResult(BaseModel):
    """Aggregate payload returned by the search executor."""

    task_id: str
    items: List[SearchToolItem] = Field(default_factory=list)
    raw_response: Optional[TavilySearchResponse] = None
