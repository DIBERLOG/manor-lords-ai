from __future__ import annotations

import copy
import logging
import threading
from dataclasses import dataclass, field
from pathlib import Path
from typing import Callable

from manor_ai.agent import ManorAgent
from manor_ai.config import AppConfig, LLMConfig, load_config
from manor_ai.state import AgentCycleResult, GameState, PlannedAction

LOG = logging.getLogger(__name__)


@dataclass(slots=True)
class SessionSnapshot:
    status: str = "idle"
    config_path: str = ""
    dry_run: bool = True
    single_step: bool = False
    use_llm: bool = True
    confirm_delay: float = 0.0
    step_count: int = 0
    last_state: GameState | None = None
    last_action: PlannedAction | None = None
    last_action_source: str = ""
    last_error: str = ""
    last_update: str = ""
    executed: bool = False


class BotSession:
    def __init__(
        self,
        config_path: str | Path,
        dry_run: bool,
        single_step: bool,
        use_llm: bool,
        confirm_delay: float,
        on_cycle: Callable[[AgentCycleResult], None] | None = None,
    ) -> None:
        self._config_path = Path(config_path)
        self._dry_run = dry_run
        self._single_step = single_step
        self._use_llm = use_llm
        self._confirm_delay = confirm_delay
        self._on_cycle = on_cycle
        self._stop_event = threading.Event()
        self._thread: threading.Thread | None = None
        self._lock = threading.Lock()
        self._snapshot = SessionSnapshot(
            status="idle",
            config_path=str(self._config_path),
            dry_run=dry_run,
            single_step=single_step,
            use_llm=use_llm,
            confirm_delay=confirm_delay,
        )

    def start(self) -> None:
        if self._thread is not None and self._thread.is_alive():
            raise RuntimeError("Session is already running")
        self._stop_event.clear()
        self._thread = threading.Thread(target=self._run, name="ManorSession", daemon=True)
        self._thread.start()

    def stop(self) -> None:
        self._stop_event.set()
        with self._lock:
            self._snapshot.status = "stopping"
            self._snapshot.last_update = "stop requested"

    def join(self, timeout: float | None = None) -> None:
        if self._thread is not None:
            self._thread.join(timeout)

    def is_running(self) -> bool:
        return self._thread is not None and self._thread.is_alive()

    def snapshot(self) -> SessionSnapshot:
        with self._lock:
            return copy.deepcopy(self._snapshot)

    def _run(self) -> None:
        try:
            config = load_config(self._config_path)
            self._apply_llm_flag(config)
            agent = ManorAgent(
                config,
                dry_run=self._dry_run,
                pre_action_delay_seconds=self._confirm_delay,
                on_cycle=self._on_cycle,
            )
            self._set_status("running")
            while not self._stop_event.is_set():
                result = agent.run_once(stop_event=self._stop_event)
                self._record_cycle(result)
                if self._single_step:
                    self._set_status("completed")
                    return
                if self._stop_event.wait(config.poll_interval_seconds):
                    self._set_status("stopped")
                    return
            self._set_status("stopped")
        except Exception as exc:
            LOG.exception("session failed")
            with self._lock:
                self._snapshot.status = "error"
                self._snapshot.last_error = str(exc)
                self._snapshot.last_update = "error"

    def _apply_llm_flag(self, config: AppConfig) -> None:
        if self._use_llm:
            if config.llm is None:
                config.llm = LLMConfig(enabled=True)
            else:
                config.llm.enabled = True
        elif config.llm is not None:
            config.llm.enabled = False

    def _record_cycle(self, result: AgentCycleResult) -> None:
        with self._lock:
            self._snapshot.step_count += 1
            self._snapshot.last_state = copy.deepcopy(result.state)
            self._snapshot.last_action = copy.deepcopy(result.action)
            self._snapshot.last_action_source = result.action_source
            self._snapshot.executed = result.executed
            self._snapshot.last_error = ""
            self._snapshot.last_update = "cycle complete"

    def _set_status(self, status: str) -> None:
        with self._lock:
            self._snapshot.status = status
            self._snapshot.last_update = status
