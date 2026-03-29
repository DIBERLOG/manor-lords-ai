from __future__ import annotations

import logging
import time
from threading import Event

import pyautogui

from manor_ai.config import ActionMap, Point
from manor_ai.state import ActionType, PlannedAction

LOG = logging.getLogger(__name__)


class InputActuator:
    def __init__(self, actions: ActionMap, dry_run: bool = False, pre_action_delay_seconds: float = 0.0) -> None:
        self._actions = actions
        self._dry_run = dry_run
        self._pre_action_delay_seconds = pre_action_delay_seconds
        pyautogui.PAUSE = 0.15
        pyautogui.FAILSAFE = True

    def execute(self, action: PlannedAction, stop_event: Event | None = None) -> bool:
        if action.action_type == ActionType.NONE:
            LOG.info("skip: %s", action.reason)
            return False

        placement = self._next_slot()
        LOG.info("execute %s: %s", action.action_type.value, action.reason)

        if self._pre_action_delay_seconds > 0:
            LOG.info("waiting %.1fs before action", self._pre_action_delay_seconds)
            if stop_event is not None and stop_event.wait(self._pre_action_delay_seconds):
                LOG.info("action aborted before execution")
                return False

        for point in self._sequence_for(action.action_type):
            if stop_event is not None and stop_event.is_set():
                LOG.info("action aborted during click sequence")
                return False
            self._click(point)
        if stop_event is not None and stop_event.is_set():
            LOG.info("action aborted before placement")
            return False
        self._click(placement)
        return True

    def _next_slot(self) -> Point:
        if not self._actions.placement_slots:
            raise RuntimeError("No placement slots configured")
        return self._actions.placement_slots[0]

    def _sequence_for(self, action_type: ActionType) -> list[Point]:
        if action_type == ActionType.BUILD_LOGGING_CAMP:
            return [
                self._actions.open_build_menu,
                self._actions.tab_forestry,
                self._actions.card_slot_1,
            ]

        if action_type == ActionType.BUILD_WOODCUTTER:
            return [
                self._actions.open_build_menu,
                self._actions.tab_forestry,
                self._actions.card_slot_2,
            ]

        if action_type == ActionType.BUILD_HUNTING_CAMP:
            return [
                self._actions.open_build_menu,
                self._actions.tab_forestry,
                self._actions.card_slot_6,
            ]

        if action_type == ActionType.BUILD_BURGAGE_PLOT:
            return [
                self._actions.open_build_menu,
                self._actions.tab_housing,
                self._actions.card_slot_1,
            ]

        return []

    def _click(self, point: Point) -> None:
        if self._dry_run:
            LOG.info("dry-run click at (%s, %s)", point.x, point.y)
            return
        pyautogui.moveTo(point.x, point.y, duration=0.1)
        pyautogui.click()
        time.sleep(0.2)
