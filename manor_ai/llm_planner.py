from __future__ import annotations

import json
import logging
from urllib import request

from manor_ai.config import LLMConfig
from manor_ai.state import ActionType, GameState, PlannedAction

LOG = logging.getLogger(__name__)


class OllamaPlanner:
    def __init__(self, config: LLMConfig) -> None:
        self._config = config

    def choose_action(
        self,
        state: GameState,
        *,
        objective: str = "",
        problems: list[str] | None = None,
    ) -> PlannedAction | None:
        if state.confidence < 0.5:
            LOG.info("skip llm planner because state confidence is low: %.2f", state.confidence)
            return None

        prompt = self._build_prompt(state, objective=objective, problems=problems or [])
        payload = {
            "model": self._config.model,
            "prompt": prompt,
            "stream": False,
            "options": {
                "temperature": self._config.temperature,
            },
        }
        body = json.dumps(payload).encode("utf-8")
        req = request.Request(
            self._config.endpoint,
            data=body,
            headers={"Content-Type": "application/json"},
            method="POST",
        )

        try:
            with request.urlopen(req, timeout=self._config.timeout_seconds) as response:
                raw = json.loads(response.read().decode("utf-8"))
        except Exception as exc:
            LOG.warning("llm planner request failed: %s", exc)
            return None

        text = (raw.get("response") or "").strip()
        action = self._parse_action(text)
        if action is None:
            LOG.warning("llm planner returned unsupported response: %r", text)
            return None

        return PlannedAction(action_type=action, reason=f"llm: {text}")

    def _build_prompt(self, state: GameState, *, objective: str, problems: list[str]) -> str:
        state_json = json.dumps(
            {
                "food": state.food,
                "firewood": state.firewood,
                "timber": state.timber,
                "housing_free": state.housing_free,
                "confidence": state.confidence,
                "problems": problems,
            },
            ensure_ascii=True,
        )
        objective_text = objective.strip() or "stabilize the settlement and solve the most urgent problems"
        return (
            "You are a planner for Manor Lords.\n"
            "Pick exactly one action from this list and return only the action id.\n"
            "Allowed actions: build_logging_camp, build_woodcutter, build_hunting_camp, build_burgage_plot, none.\n"
            f"Current objective: {objective_text}\n"
            "Prioritize stabilizing the early settlement while following the current objective.\n"
            f"Game state: {state_json}\n"
            "Return exactly one action id and nothing else."
        )

    def _parse_action(self, text: str) -> ActionType | None:
        normalized = text.lower().strip().splitlines()[0].strip()
        mapping = {
            "build_logging_camp": ActionType.BUILD_LOGGING_CAMP,
            "build_woodcutter": ActionType.BUILD_WOODCUTTER,
            "build_hunting_camp": ActionType.BUILD_HUNTING_CAMP,
            "build_burgage_plot": ActionType.BUILD_BURGAGE_PLOT,
            "none": ActionType.NONE,
        }
        return mapping.get(normalized)
