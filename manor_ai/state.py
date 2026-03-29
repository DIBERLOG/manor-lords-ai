from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum


class ActionType(str, Enum):
    NONE = "none"
    BUILD_HUNTING_CAMP = "build_hunting_camp"
    BUILD_WOODCUTTER = "build_woodcutter"
    BUILD_LOGGING_CAMP = "build_logging_camp"
    BUILD_BURGAGE_PLOT = "build_burgage_plot"


@dataclass(slots=True)
class GameState:
    food: int = 0
    firewood: int = 0
    timber: int = 0
    housing_free: int = 0
    confidence: float = 0.0
    notes: list[str] = field(default_factory=list)
    alerts: list[str] = field(default_factory=list)


@dataclass(slots=True)
class PlannedAction:
    action_type: ActionType
    reason: str

    @classmethod
    def none(cls, reason: str = "no action needed") -> "PlannedAction":
        return cls(action_type=ActionType.NONE, reason=reason)


@dataclass(slots=True)
class ProblemReport:
    problem_type: str
    severity: str
    recommendation: str
    summary: str


@dataclass(slots=True)
class AgentCycleResult:
    state: GameState
    action: PlannedAction
    action_source: str
    executed: bool = True
    objective: str = ""
    problems: list[str] = field(default_factory=list)
    problem_reports: list[ProblemReport] = field(default_factory=list)
