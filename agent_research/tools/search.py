from __future__ import annotations

from dataclasses import dataclass, field
from typing import List

from tavily import TavilyClient

from .models import (
    SearchToolItem,
    SearchToolResult,
    TavilySearchRequest,
    TavilySearchResponse,
)


@dataclass(slots=True)
class TavilySearchClient:
    """Thin wrapper around the Tavily Search API."""

    api_key: str
    client: TavilyClient = field(init=False)

    def __post_init__(self) -> None:
        self.client = TavilyClient(api_key=self.api_key)

    def search(self, task_id: str, payload: TavilySearchRequest) -> SearchToolResult:
        """Execute a Tavily search request and normalize it into SearchToolResult."""

        params = payload.model_dump(exclude_none=True)
        # Tavily API rejects start_date/end_date when time_range is set
        if "time_range" in params:
            params.pop("start_date", None)
            params.pop("end_date", None)
        data = self.client.search(**params)
        tavily_response = TavilySearchResponse.model_validate(data)

        items: List[SearchToolItem] = []
        for result in tavily_response.results:
            findings: List[str] = []
            if result.content:
                findings.append(result.content)
            elif result.title:
                findings.append(result.title)

            source_urls: List[str] = []
            if result.url:
                source_urls.append(result.url)

            items.append(
                SearchToolItem(
                    query=payload.query,
                    findings=findings,
                    source_urls=source_urls,
                )
            )

        return SearchToolResult(
            task_id=task_id,
            items=items,
            raw_response=tavily_response,
        )
