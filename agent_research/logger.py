"""Custom logger for the agent research project."""

from __future__ import annotations

import json
import logging
import os
from typing import Any, Dict, Optional, TYPE_CHECKING

if TYPE_CHECKING:
    from pydantic import BaseModel

    from .domain import SkillName

LOG_DIR = os.getenv("AGENT_LOG_DIR", "logs")
DEFAULT_LOG_FILE = os.getenv("AGENT_LOG_FILE", "agent")


class AgentLogger:
    """Project-wide logger that writes structured events to disk."""

    def __init__(
        self, log_file_name: Optional[str] = None, level: Optional[int] = None
    ) -> None:
        file_name = log_file_name or DEFAULT_LOG_FILE
        os.makedirs(LOG_DIR, exist_ok=True)

        self._logger = logging.getLogger(f"agent_research.{file_name}")
        if not self._logger.handlers:
            file_handler = logging.FileHandler(
                os.path.join(LOG_DIR, f"{file_name}.log")
            )
            formatter = logging.Formatter("%(message)s")
            file_handler.setFormatter(formatter)
            self._logger.addHandler(file_handler)
            stream_handler = logging.StreamHandler()
            stream_handler.setFormatter(formatter)
            self._logger.addHandler(stream_handler)
            self._logger.setLevel(level or logging.DEBUG)
            self._logger.propagate = False

    def logs(self, message: str) -> None:
        self._logger.info(f"[logs] {message}")

    def debug(self, message: str) -> None:
        self._logger.debug(f"[debug] {message}")

    def verbose(self, message: str) -> None:
        self._logger.debug(f"[verbose] {message}")

    def error(self, message: str) -> None:
        self._logger.error(f"[error] {message}")

    def warning(self, message: str) -> None:
        self._logger.warning(f"[warning] {message}")

    def critical(self, message: str) -> None:
        self._logger.critical(f"[critical] {message}")

    def log_skill_selection(
        self,
        *,
        skill: "SkillName",
        task_id: Optional[str],
        reason: str,
        stage: Optional[str],
    ) -> None:
        details = self._format_meta(
            {
                "skill": skill.value,
                "task": task_id,
                "reason": reason,
                "stage": stage,
            }
        )
        self.logs(f"Skill selected {details}")

    def log_llm_prompt(self, *, skill: "SkillName", prompt: str) -> None:
        self.debug(f"Prompt for {skill.value}:\n{prompt}")

    def log_llm_output(self, *, skill: "SkillName", output: "BaseModel") -> None:
        payload = json.dumps(output.model_dump(), ensure_ascii=True, indent=2)
        self.verbose(f"Output for {skill.value}: {payload}")

    def log_llm_failure(self, *, skill: "SkillName", error: str) -> None:
        self.error(f"LLM failure for {skill.value}: {error}")

    def log_tool_execution(
        self,
        *,
        tool: str,
        task_id: Optional[str],
        payload: Optional[Dict[str, Any]] = None,
    ) -> None:
        meta = {"tool": tool, "task": task_id}
        if payload is not None:
            meta["payload"] = payload
        self.logs(f"Tool execution {self._format_meta(meta)}")

    def log_agent_step(
        self,
        *,
        step: int,
        task_id: Optional[str],
        stage: Optional[str],
        action: str,
    ) -> None:
        details = self._format_meta(
            {
                "step": step,
                "task": task_id,
                "stage": stage,
                "action": action,
            }
        )
        self.debug(f"Agent step {details}")

    def log_agent_status(self, message: str, **metadata: Any) -> None:
        details = self._format_meta(metadata)
        self.logs(f"{message}{details}")

    @staticmethod
    def _format_meta(metadata: Dict[str, Any]) -> str:
        compact = {k: v for k, v in metadata.items() if v is not None}
        if not compact:
            return ""
        encoded = json.dumps(compact, ensure_ascii=True, sort_keys=True)
        return f" | meta={encoded}"


_AGENT_LOGGER: Optional[AgentLogger] = None


def get_agent_logger() -> AgentLogger:
    global _AGENT_LOGGER
    if _AGENT_LOGGER is None:
        _AGENT_LOGGER = AgentLogger()
    return _AGENT_LOGGER
