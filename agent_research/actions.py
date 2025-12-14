from __future__ import annotations

from dataclasses import dataclass
from enum import Enum
from typing import Optional

from .domain import SkillName, ToolName
from .logger import get_agent_logger


_logger = get_agent_logger()


class ActionType(str, Enum):
    """Types of actions that the coordinator can request."""

    LLM_SKILL = "llm_skill"
    TOOL = "tool"
    COMPLETE = "complete"
    NOOP = "noop"


@dataclass(slots=True)
class CoordinatorDecision:
    """Structured instruction emitted by the coordinator."""

    action_type: ActionType
    skill: Optional[SkillName] = None
    tool_type: Optional[ToolName] = None
    task_id: Optional[str] = None
    reason: str = ""

    @staticmethod
    def llm(skill: SkillName, task_id: str, reason: str) -> "CoordinatorDecision":
        _logger.debug(
            f"Creating LLM decision: skill={skill.value}, task={task_id}, reason={reason}"
        )
        return CoordinatorDecision(
            action_type=ActionType.LLM_SKILL,
            skill=skill,
            task_id=task_id,
            reason=reason,
        )

    @staticmethod
    def tool(tool: ToolName, task_id: str, reason: str) -> "CoordinatorDecision":
        _logger.debug(
            f"Creating tool decision: tool={tool.value}, task={task_id}, reason={reason}"
        )
        return CoordinatorDecision(
            action_type=ActionType.TOOL,
            tool_type=tool,
            task_id=task_id,
            reason=reason,
        )

    @staticmethod
    def complete(reason: str) -> "CoordinatorDecision":
        _logger.debug(f"Creating complete decision: reason={reason}")
        return CoordinatorDecision(action_type=ActionType.COMPLETE, reason=reason)

    @staticmethod
    def noop(reason: str) -> "CoordinatorDecision":
        _logger.debug(f"Creating noop decision: reason={reason}")
        return CoordinatorDecision(action_type=ActionType.NOOP, reason=reason)
