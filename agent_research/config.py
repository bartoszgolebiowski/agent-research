from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class ResearchConfig:
    """Immutable configuration for the research workflow."""

    max_depth: int = 3
    search_provider: str = "web"

    def with_depth(self, depth: int) -> "ResearchConfig":
        """Return a new config with a different depth limit."""
        return ResearchConfig(max_depth=depth, search_provider=self.search_provider)
