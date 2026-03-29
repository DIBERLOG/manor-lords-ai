from __future__ import annotations

import logging
import time
from threading import Event
from collections.abc import Callable

from manor_ai.actuator import InputActuator
from manor_ai.capture import ScreenCapture
from manor_ai.config import AppConfig
from manor_ai.llm_planner import OllamaPlanner
from manor_ai.planner import RulePlanner
from manor_ai.state import AgentCycleResult
from manor_ai.vision import VisionEngine

LOG = logging.getLogger(__name__)


class ManorAgent:
    def __init__(
        self,
        config: AppConfig,
        dry_run: bool = False,
        pre_action_delay_seconds: float = 0.0,
        on_cycle: Callable[[AgentCycleResult], None] | None = None,
    ) -> None:
        self._config = config
        self._objective = ""
        self._capture = ScreenCapture(config.capture_region, window_title=config.capture_window_title)
        self._vision = VisionEngine(config)
        self._planner = RulePlanner(config.thresholds)
        self._llm_planner = OllamaPlanner(config.llm) if config.llm and config.llm.enabled else None
        self._on_cycle = on_cycle
        self._actuator = InputActuator(
            config.actions,
            dry_run=dry_run,
            pre_action_delay_seconds=pre_action_delay_seconds,
        )

    def set_objective(self, objective: str) -> None:
        self._objective = objective.strip()

    def run_once(self, stop_event: Event | None = None) -> AgentCycleResult:
        frame = self._capture.grab()
        state = self._vision.extract_state(frame)
        problem_reports = self._planner.build_problem_reports(state)
        problems = [report.summary for report in problem_reports if report.problem_type != "none"]
        LOG.info(
            "state food=%s firewood=%s timber=%s housing=%s confidence=%.2f",
            state.food,
            state.firewood,
            state.timber,
            state.housing_free,
            state.confidence,
        )

        action = None
        action_source = "rule"
        alert_action = self._planner.choose_action_for_alerts(state.alerts)
        if alert_action is not None:
            action = alert_action
            action_source = "alert"
            LOG.info("alert action=%s reason=%s", action.action_type.value, action.reason)

        if action is None and self._llm_planner is not None:
            action = self._llm_planner.choose_action(
                state,
                objective=self._objective,
                problems=problems,
            )
            if action is not None:
                action_source = "llm"
                LOG.info("llm action=%s reason=%s", action.action_type.value, action.reason)

        if action is None:
            action = self._planner.choose_action(state)
            action_source = "rule"
            LOG.info("rule action=%s reason=%s", action.action_type.value, action.reason)

        executed = self._actuator.execute(action, stop_event=stop_event)
        result = AgentCycleResult(
            state=state,
            action=action,
            action_source=action_source,
            executed=executed,
            objective=self._objective,
            problems=problems,
            problem_reports=problem_reports,
        )
        if self._on_cycle is not None:
            self._on_cycle(result)
        return result

    def run(self, single_step: bool = False, stop_event: Event | None = None) -> None:
        LOG.info("agent started")
        while True:
            self.run_once(stop_event=stop_event)
            if single_step:
                LOG.info("single-step complete")
                return
            if stop_event is not None:
                if stop_event.wait(self._config.poll_interval_seconds):
                    LOG.info("agent stopped")
                    return
            else:
                time.sleep(self._config.poll_interval_seconds)
