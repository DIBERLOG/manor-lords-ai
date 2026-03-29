from __future__ import annotations

import json
import logging
import queue
import threading
import time
from dataclasses import asdict
from datetime import datetime
from pathlib import Path
from tkinter import END, PhotoImage, StringVar, Text, Tk, ttk, filedialog

from manor_ai.agent import ManorAgent
from manor_ai.config import AppConfig, load_config
from manor_ai.ollama_client import check_status, generate_text
from manor_ai.state import AgentCycleResult

LOG = logging.getLogger(__name__)

T = {
    "ru": {
        "title": "Панель управления Manor Lords AI",
        "control": "Управление",
        "config": "Путь к конфигу",
        "browse": "Выбрать",
        "probe": "Пробный Dry-Run",
        "dry1": "Dry Один Шаг",
        "live1": "Live Один Шаг",
        "dryl": "Dry Цикл",
        "livel": "Live Цикл",
        "stop": "Стоп",
        "check": "Проверить Ollama",
        "test": "Тест модели",
        "export": "Экспорт логов",
        "lang": "Язык",
        "delay": "Задержка перед кликом (сек)",
        "log": "Лог выполнения",
        "runtime": "Состояние",
        "decision": "Решение",
        "guide": "Что делают кнопки",
        "mode": "Режим",
        "ollama": "Ollama",
        "model": "Модель",
        "food": "Еда",
        "firewood": "Дрова",
        "timber": "Брёвна",
        "housing": "Жильё",
        "confidence": "Уверенность",
        "source": "Источник",
        "action": "Действие",
        "idle": "Ожидание",
        "running": "Запущено",
        "error": "Ошибка",
        "stopping": "Запрошена остановка",
        "norun": "Нет запуска",
        "disabled": "выключено",
        "nomodel": "модель не настроена",
        "online": "в сети",
        "offline": "не в сети",
        "loaded": "загружена",
        "missing": "отсутствует",
        "guide_text": "Пробный Dry-Run: один безопасный цикл без реальных кликов.\nDry Один Шаг: один цикл анализа без ввода в игру.\nLive Один Шаг: одно реальное действие после паузы.\nDry Цикл: непрерывное планирование без кликов.\nLive Цикл: непрерывное реальное управление после калибровки.\nСтоп: просит остановить текущий процесс.\nПроверить Ollama: проверяет локальный сервер и модель.\nТест модели: отправляет короткий тестовый запрос.\nЭкспорт логов: сохраняет лог окна и историю решений.\nЯзык: переключает интерфейс.\nЗадержка перед кликом: даёт время отменить опасное действие.",
        "history": "Файлы истории решений: {jsonl} | {txt}",
        "loaded_cfg": "Конфиг загружен: {path}",
        "cfg_fail": "Не удалось загрузить конфиг: {error}",
        "ollama_fail": "Проверка Ollama не удалась: {error}",
        "model_skip": "Тест модели пропущен: LLM выключена",
        "model_reply": "Ответ теста модели: {reply}",
        "model_fail": "Тест модели завершился ошибкой: {error}",
        "worker_running": "Процесс уже запущен",
        "export_done": "Логи экспортированы в: {path}",
        "export_fail": "Не удалось экспортировать логи: {error}",
        "select_cfg": "Выбор конфига Manor Lords",
        "project": "Проект: {project}    Конфиг: {config}",
        "json_tab": "JSON",
        "recent_tab": "Последние 20",
        "objective": "Задание для ИИ",
        "problems": "Проблемы в игре",
        "objective_hint": "Например: стабилизируй поселение, подними еду и жильё",
        "problem_type": "Тип",
        "severity": "Серьёзность",
        "recommendation": "Рекомендация",
        "alerts": "Красные события",
    },
    "en": {
        "title": "Manor Lords AI Control Room",
        "control": "Control",
        "config": "Config path",
        "browse": "Browse",
        "probe": "Probe Dry-Run",
        "dry1": "Dry Single-Step",
        "live1": "Live Single-Step",
        "dryl": "Dry Loop",
        "livel": "Live Loop",
        "stop": "Stop",
        "check": "Check Ollama",
        "test": "Test Model",
        "export": "Export Logs",
        "lang": "Language",
        "delay": "Confirm Delay (sec)",
        "log": "Execution Log",
        "runtime": "Runtime",
        "decision": "Decision",
        "guide": "Buttons",
        "mode": "Mode",
        "ollama": "Ollama",
        "model": "Model",
        "food": "Food",
        "firewood": "Firewood",
        "timber": "Timber",
        "housing": "Housing",
        "confidence": "Confidence",
        "source": "Source",
        "action": "Action",
        "idle": "Idle",
        "running": "Running",
        "error": "Error",
        "stopping": "Stop requested",
        "norun": "No run",
        "disabled": "disabled",
        "nomodel": "no model configured",
        "online": "online",
        "offline": "offline",
        "loaded": "loaded",
        "missing": "missing",
        "guide_text": "Probe Dry-Run: one safe cycle without real clicks.\nDry Single-Step: one observe-plan-act cycle without input.\nLive Single-Step: one real action after the delay.\nDry Loop: continuous planning without clicking the game.\nLive Loop: continuous real control after calibration.\nStop: request the current worker to stop.\nCheck Ollama: verify local server and model.\nTest Model: send a short test prompt.\nExport Logs: save the GUI log and decision history.\nLanguage: switch the interface.\nConfirm Delay: gives you time to interrupt unsafe actions.",
        "history": "Decision history files: {jsonl} | {txt}",
        "loaded_cfg": "Config loaded: {path}",
        "cfg_fail": "Config load failed: {error}",
        "ollama_fail": "Ollama check failed: {error}",
        "model_skip": "Model test skipped: LLM is disabled",
        "model_reply": "Model test reply: {reply}",
        "model_fail": "Model test failed: {error}",
        "worker_running": "Worker already running",
        "export_done": "Logs exported to: {path}",
        "export_fail": "Export failed: {error}",
        "select_cfg": "Select Manor Lords config",
        "project": "Project: {project}    Config: {config}",
        "json_tab": "JSON",
        "recent_tab": "Last 20",
        "objective": "AI objective",
        "problems": "Detected problems",
        "objective_hint": "Example: stabilize the settlement, improve food and housing",
        "problem_type": "Type",
        "severity": "Severity",
        "recommendation": "Recommendation",
        "alerts": "Red alerts",
    },
}


class QueueLogHandler(logging.Handler):
    def __init__(self, target: queue.Queue[tuple[str, str]]) -> None:
        super().__init__()
        self._target = target

    def emit(self, record: logging.LogRecord) -> None:
        self._target.put(("log", self.format(record)))


class AgentWorker(threading.Thread):
    def __init__(self, config: AppConfig, event_queue: queue.Queue[tuple[str, object]], *, dry_run: bool, single_step: bool, confirm_delay: float, objective: str = "") -> None:
        super().__init__(daemon=True)
        self._config = config
        self._event_queue = event_queue
        self._dry_run = dry_run
        self._single_step = single_step
        self._confirm_delay = confirm_delay
        self._objective = objective
        self._stop_event = threading.Event()

    def stop(self) -> None:
        self._stop_event.set()

    def run(self) -> None:
        try:
            agent = ManorAgent(self._config, dry_run=self._dry_run, pre_action_delay_seconds=self._confirm_delay, on_cycle=self._handle_cycle)
            agent.set_objective(self._objective)
            while not self._stop_event.is_set():
                agent.run_once(stop_event=self._stop_event)
                if self._single_step or self._stop_event.wait(self._config.poll_interval_seconds):
                    break
        except Exception as exc:
            self._event_queue.put(("error", str(exc)))
        finally:
            self._event_queue.put(("worker_finished", None))

    def _handle_cycle(self, result: AgentCycleResult) -> None:
        self._event_queue.put(("cycle", result))


class ManorAIGui:
    def __init__(self, config_path: Path) -> None:
        self._config_path = config_path
        self._config = load_config(config_path)
        self._event_queue: queue.Queue[tuple[str, object]] = queue.Queue()
        self._worker: AgentWorker | None = None
        self._stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        self._history: list[dict[str, object]] = []
        self._artifacts = self._config_path.parent / "artifacts"
        self._history_dir = self._artifacts / "decision_history"
        self._export_dir = self._artifacts / "exports"
        self._history_dir.mkdir(parents=True, exist_ok=True)
        self._export_dir.mkdir(parents=True, exist_ok=True)
        self._session_jsonl = self._history_dir / f"session_{self._stamp}.jsonl"
        self._session_txt = self._history_dir / f"session_{self._stamp}.txt"
        self._root = Tk()
        self._language = StringVar(master=self._root, value="ru")
        self._status_text = StringVar(master=self._root)
        self._mode_text = StringVar(master=self._root)
        self._config_path_text = StringVar(master=self._root, value=str(self._config_path))
        self._ollama_text = StringVar(master=self._root, value="?")
        self._model_text = StringVar(master=self._root, value="")
        self._confirm_delay_text = StringVar(master=self._root, value="3")
        self._objective_text = StringVar(master=self._root, value="")
        self._state_text = {
            k: StringVar(master=self._root, value="-")
            for k in ["food", "firewood", "timber", "housing_free", "confidence", "source", "action"]
        }
        self._build_style()
        self._build_layout()
        self._attach_logging()
        self._apply_language()
        self._append_log(self._tr("history", jsonl=self._session_jsonl, txt=self._session_txt))
        self._refresh_ollama_status()
        self._root.protocol("WM_DELETE_WINDOW", self._on_close)
        self._root.after(150, self._pump_events)

    def _tr(self, key: str, **kwargs: object) -> str:
        value = T[self._language.get()][key]
        return value.format(**kwargs) if kwargs else value

    def run(self) -> None:
        self._root.mainloop()

    def _build_style(self) -> None:
        style = ttk.Style()
        style.theme_use("clam")
        style.configure(".", background="#14110f", foreground="#f6efe9", fieldbackground="#211d1b")
        style.configure("Panel.TFrame", background="#1a1614")
        style.configure("Card.TFrame", background="#201b18")
        style.configure("Title.TLabel", background="#14110f", foreground="#f4d7a1", font=("Segoe UI Semibold", 22))
        style.configure("Muted.TLabel", background="#14110f", foreground="#c8bbb1", font=("Segoe UI", 10))
        style.configure("CardMuted.TLabel", background="#201b18", foreground="#c8bbb1", font=("Segoe UI", 10))
        style.configure("Section.TLabel", background="#1a1614", foreground="#f6efe9", font=("Segoe UI Semibold", 11))
        style.configure("Value.TLabel", background="#201b18", foreground="#ffffff", font=("Consolas", 14))
        style.configure("Accent.TButton", background="#8a4b2f", foreground="#ffffff", padding=(12, 8))
        style.configure("Soft.TButton", background="#302925", foreground="#f6efe9", padding=(12, 8))
        style.configure(
            "Treeview",
            background="#120f0e",
            foreground="#f4ede8",
            fieldbackground="#120f0e",
            bordercolor="#3a302b",
            rowheight=28,
        )
        style.map("Treeview", background=[("selected", "#5f351f")], foreground=[("selected", "#ffffff")])
        style.configure(
            "Treeview.Heading",
            background="#241d19",
            foreground="#f6efe9",
            bordercolor="#3a302b",
            relief="flat",
            font=("Segoe UI Semibold", 10),
        )
        style.map("Treeview.Heading", background=[("active", "#362b25")])

    def _build_layout(self) -> None:
        root = self._root
        root.title(self._tr("title"))
        root.geometry("1320x820")
        root.minsize(1180, 760)
        root.configure(bg="#14110f")
        self._window_icon = None
        icon_png = self._config_path.parent / "assets" / "custom_icon.png"
        if not icon_png.exists():
            icon_png = self._config_path.parent / "assets" / "manor_ai_icon.png"
        if icon_png.exists():
            try:
                self._window_icon = PhotoImage(file=str(icon_png))
                root.iconphoto(True, self._window_icon)
            except Exception:
                self._window_icon = None
        root.columnconfigure(0, weight=3)
        root.columnconfigure(1, weight=2)
        root.rowconfigure(1, weight=1)

        header = ttk.Frame(root, style="Panel.TFrame", padding=18)
        header.grid(row=0, column=0, columnspan=2, sticky="nsew")
        header.columnconfigure(0, weight=1)
        self._title_label = ttk.Label(header, style="Title.TLabel")
        self._title_label.grid(row=0, column=0, sticky="w")
        self._project_label = ttk.Label(header, style="Muted.TLabel")
        self._project_label.grid(row=1, column=0, sticky="w", pady=(4, 0))
        self._language_label = ttk.Label(header, style="Muted.TLabel")
        self._language_label.grid(row=0, column=1, sticky="e", padx=(0, 8))
        self._language_combo = ttk.Combobox(header, state="readonly", width=8, values=("ru", "en"), textvariable=self._language)
        self._language_combo.grid(row=0, column=2, sticky="e")
        self._language_combo.bind("<<ComboboxSelected>>", self._on_language_change)

        left = ttk.Frame(root, style="Panel.TFrame", padding=(18, 6, 10, 18))
        right = ttk.Frame(root, style="Panel.TFrame", padding=(10, 6, 18, 18))
        left.grid(row=1, column=0, sticky="nsew")
        right.grid(row=1, column=1, sticky="nsew")
        left.rowconfigure(2, weight=1)
        left.columnconfigure(0, weight=1)
        right.rowconfigure(1, weight=1)
        right.rowconfigure(2, weight=1)
        right.columnconfigure(0, weight=1)

        self._build_controls(left)
        self._build_log_panel(left)
        self._build_status_panel(right)
        self._build_decision_panel(right)
        self._build_guide_panel(right)

    def _build_controls(self, parent: ttk.Frame) -> None:
        panel = ttk.Frame(parent, style="Card.TFrame", padding=16)
        panel.grid(row=0, column=0, sticky="ew")
        for index in range(4):
            panel.columnconfigure(index, weight=1)
        self._control_label = ttk.Label(panel, style="Section.TLabel")
        self._control_label.grid(row=0, column=0, sticky="w")
        ttk.Label(panel, textvariable=self._status_text, style="CardMuted.TLabel").grid(row=0, column=1, columnspan=3, sticky="e")
        self._config_label = ttk.Label(panel, style="CardMuted.TLabel")
        self._config_label.grid(row=1, column=0, sticky="w", pady=(10, 2))
        ttk.Entry(panel, textvariable=self._config_path_text).grid(row=1, column=1, columnspan=2, sticky="ew", pady=(10, 2), padx=(0, 8))
        self._btn_browse = ttk.Button(panel, style="Soft.TButton", command=self._browse_config)
        self._btn_browse.grid(row=1, column=3, sticky="ew", pady=(10, 2))
        self._btn_probe = ttk.Button(panel, style="Soft.TButton", command=self._probe)
        self._btn_dry_single = ttk.Button(panel, style="Soft.TButton", command=self._dry_single)
        self._btn_live_single = ttk.Button(panel, style="Accent.TButton", command=self._live_single)
        self._btn_dry_loop = ttk.Button(panel, style="Soft.TButton", command=self._dry_loop)
        self._btn_live_loop = ttk.Button(panel, style="Accent.TButton", command=self._live_loop)
        self._btn_stop = ttk.Button(panel, style="Soft.TButton", command=self._stop_worker)
        self._btn_check = ttk.Button(panel, style="Soft.TButton", command=self._refresh_ollama_status)
        self._btn_test = ttk.Button(panel, style="Soft.TButton", command=self._test_model)
        self._btn_export = ttk.Button(panel, style="Soft.TButton", command=self._export_logs)
        self._btn_probe.grid(row=2, column=0, sticky="ew", pady=(14, 8), padx=(0, 8))
        self._btn_dry_single.grid(row=2, column=1, sticky="ew", pady=(14, 8), padx=4)
        self._btn_live_single.grid(row=2, column=2, sticky="ew", pady=(14, 8), padx=4)
        self._btn_check.grid(row=2, column=3, sticky="ew", pady=(14, 8), padx=(8, 0))
        self._btn_dry_loop.grid(row=3, column=0, sticky="ew", pady=8, padx=(0, 8))
        self._btn_live_loop.grid(row=3, column=1, sticky="ew", pady=8, padx=4)
        self._btn_stop.grid(row=3, column=2, sticky="ew", pady=8, padx=4)
        self._btn_test.grid(row=3, column=3, sticky="ew", pady=8, padx=(8, 0))
        self._btn_export.grid(row=4, column=0, columnspan=3, sticky="ew", pady=(8, 0), padx=(0, 8))
        self._delay_label = ttk.Label(panel, style="CardMuted.TLabel")
        self._delay_label.grid(row=4, column=3, sticky="w", pady=(8, 2))
        ttk.Entry(panel, textvariable=self._confirm_delay_text).grid(row=5, column=3, sticky="ew", padx=(8, 0))
        self._objective_label = ttk.Label(panel, style="CardMuted.TLabel")
        self._objective_label.grid(row=6, column=0, sticky="w", pady=(12, 2))
        self._objective_entry = ttk.Entry(panel, textvariable=self._objective_text)
        self._objective_entry.grid(row=7, column=0, columnspan=4, sticky="ew")

    def _build_log_panel(self, parent: ttk.Frame) -> None:
        panel = ttk.Frame(parent, style="Card.TFrame", padding=16)
        panel.grid(row=2, column=0, sticky="nsew", pady=(12, 0))
        panel.rowconfigure(1, weight=1)
        panel.columnconfigure(0, weight=1)
        self._log_label = ttk.Label(panel, style="Section.TLabel")
        self._log_label.grid(row=0, column=0, sticky="w")
        self._log_text = Text(panel, bg="#120f0e", fg="#f4ede8", insertbackground="#f4ede8", relief="flat", wrap="word", font=("Consolas", 10))
        self._log_text.grid(row=1, column=0, sticky="nsew", pady=(12, 0))

    def _build_status_panel(self, parent: ttk.Frame) -> None:
        panel = ttk.Frame(parent, style="Card.TFrame", padding=16)
        panel.grid(row=0, column=0, sticky="ew")
        for col in range(2):
            panel.columnconfigure(col, weight=1)
        panel.rowconfigure(10, weight=1)
        self._runtime_label = ttk.Label(panel, style="Section.TLabel")
        self._runtime_label.grid(row=0, column=0, sticky="w")
        self._status_labels: list[ttk.Label] = []
        rows = [("mode", self._mode_text), ("ollama", self._ollama_text), ("model", self._model_text), ("food", self._state_text["food"]), ("firewood", self._state_text["firewood"]), ("timber", self._state_text["timber"]), ("housing", self._state_text["housing_free"]), ("confidence", self._state_text["confidence"])]
        for index, (key, var) in enumerate(rows, start=1):
            label = ttk.Label(panel, style="CardMuted.TLabel")
            label.grid(row=index, column=0, sticky="w", pady=3)
            label._translation_key = key  # type: ignore[attr-defined]
            self._status_labels.append(label)
            ttk.Label(panel, textvariable=var, style="Value.TLabel").grid(row=index, column=1, sticky="e", pady=3)
        self._problems_label = ttk.Label(panel, style="CardMuted.TLabel")
        self._problems_label.grid(row=9, column=0, sticky="nw", pady=(10, 4))
        problem_columns = ("problem_type", "severity", "recommendation")
        self._problems_table = ttk.Treeview(panel, columns=problem_columns, show="headings", height=5)
        self._problems_table.grid(row=10, column=0, columnspan=2, sticky="nsew")
        self._problems_table.column("problem_type", width=150, anchor="w")
        self._problems_table.column("severity", width=90, anchor="center")
        self._problems_table.column("recommendation", width=320, anchor="w")
        self._alerts_label = ttk.Label(panel, style="CardMuted.TLabel")
        self._alerts_label.grid(row=11, column=0, sticky="nw", pady=(10, 4))
        self._alerts_text = Text(panel, height=4, bg="#120f0e", fg="#f4ede8", insertbackground="#f4ede8", relief="flat", wrap="word", font=("Segoe UI", 10))
        self._alerts_text.grid(row=12, column=0, columnspan=2, sticky="nsew")

    def _build_decision_panel(self, parent: ttk.Frame) -> None:
        panel = ttk.Frame(parent, style="Card.TFrame", padding=16)
        panel.grid(row=1, column=0, sticky="nsew", pady=(12, 0))
        panel.columnconfigure(0, weight=1)
        panel.rowconfigure(3, weight=1)
        self._decision_label = ttk.Label(panel, style="Section.TLabel")
        self._decision_label.grid(row=0, column=0, sticky="w")
        self._source_label = ttk.Label(panel, style="CardMuted.TLabel")
        self._source_label.grid(row=1, column=0, sticky="w", pady=(12, 2))
        ttk.Label(panel, textvariable=self._state_text["source"], style="Value.TLabel").grid(row=1, column=0, sticky="e", pady=(12, 2))
        self._action_label = ttk.Label(panel, style="CardMuted.TLabel")
        self._action_label.grid(row=2, column=0, sticky="nw")
        self._decision_tabs = ttk.Notebook(panel)
        self._decision_tabs.grid(row=3, column=0, sticky="nsew", pady=(8, 0))

        self._decision_json_tab = ttk.Frame(self._decision_tabs, style="Card.TFrame")
        self._decision_recent_tab = ttk.Frame(self._decision_tabs, style="Card.TFrame")
        self._decision_json_tab.columnconfigure(0, weight=1)
        self._decision_json_tab.rowconfigure(0, weight=1)
        self._decision_recent_tab.columnconfigure(0, weight=1)
        self._decision_recent_tab.rowconfigure(0, weight=1)

        self._decision_text = Text(self._decision_json_tab, height=10, bg="#120f0e", fg="#f4ede8", insertbackground="#f4ede8", relief="flat", wrap="word", font=("Consolas", 10))
        self._decision_text.grid(row=0, column=0, sticky="nsew")

        columns = ("timestamp", "source", "action", "executed")
        self._history_table = ttk.Treeview(self._decision_recent_tab, columns=columns, show="headings", height=10)
        self._history_table.grid(row=0, column=0, sticky="nsew")
        scrollbar = ttk.Scrollbar(self._decision_recent_tab, orient="vertical", command=self._history_table.yview)
        scrollbar.grid(row=0, column=1, sticky="ns")
        self._history_table.configure(yscrollcommand=scrollbar.set)
        self._history_table.column("timestamp", width=145, anchor="w")
        self._history_table.column("source", width=95, anchor="center")
        self._history_table.column("action", width=170, anchor="w")
        self._history_table.column("executed", width=80, anchor="center")
        self._history_table.heading("timestamp", text="Time")
        self._history_table.heading("source", text="Source")
        self._history_table.heading("action", text="Action")
        self._history_table.heading("executed", text="Done")

        self._decision_tabs.add(self._decision_json_tab, text="JSON")
        self._decision_tabs.add(self._decision_recent_tab, text="Last 20")

    def _build_guide_panel(self, parent: ttk.Frame) -> None:
        panel = ttk.Frame(parent, style="Card.TFrame", padding=16)
        panel.grid(row=2, column=0, sticky="nsew", pady=(12, 0))
        panel.columnconfigure(0, weight=1)
        panel.rowconfigure(1, weight=1)
        self._guide_label = ttk.Label(panel, style="Section.TLabel")
        self._guide_label.grid(row=0, column=0, sticky="w")
        self._guide_text = Text(panel, height=11, bg="#120f0e", fg="#f4ede8", insertbackground="#f4ede8", relief="flat", wrap="word", font=("Segoe UI", 10))
        self._guide_text.grid(row=1, column=0, sticky="nsew", pady=(12, 0))
        self._guide_text.configure(state="disabled")

    def _apply_language(self) -> None:
        self._root.title(self._tr("title"))
        self._title_label.configure(text=self._tr("title"))
        self._project_label.configure(text=self._tr("project", project=self._config_path.parent, config=self._config_path))
        self._language_label.configure(text=self._tr("lang"))
        self._control_label.configure(text=self._tr("control"))
        self._config_label.configure(text=self._tr("config"))
        self._btn_browse.configure(text=self._tr("browse"))
        self._btn_probe.configure(text=self._tr("probe"))
        self._btn_dry_single.configure(text=self._tr("dry1"))
        self._btn_live_single.configure(text=self._tr("live1"))
        self._btn_dry_loop.configure(text=self._tr("dryl"))
        self._btn_live_loop.configure(text=self._tr("livel"))
        self._btn_stop.configure(text=self._tr("stop"))
        self._btn_check.configure(text=self._tr("check"))
        self._btn_test.configure(text=self._tr("test"))
        self._btn_export.configure(text=self._tr("export"))
        self._delay_label.configure(text=self._tr("delay"))
        self._log_label.configure(text=self._tr("log"))
        self._runtime_label.configure(text=self._tr("runtime"))
        self._decision_label.configure(text=self._tr("decision"))
        self._source_label.configure(text=self._tr("source"))
        self._action_label.configure(text=self._tr("action"))
        self._guide_label.configure(text=self._tr("guide"))
        self._decision_tabs.tab(0, text=self._tr("json_tab"))
        self._decision_tabs.tab(1, text=self._tr("recent_tab"))
        self._objective_label.configure(text=self._tr("objective"))
        self._problems_label.configure(text=self._tr("problems"))
        self._alerts_label.configure(text=self._tr("alerts"))
        self._problems_table.heading("problem_type", text=self._tr("problem_type"))
        self._problems_table.heading("severity", text=self._tr("severity"))
        self._problems_table.heading("recommendation", text=self._tr("recommendation"))
        self._history_table.heading("timestamp", text="Time" if self._language.get() == "en" else "Время")
        self._history_table.heading("source", text="Source" if self._language.get() == "en" else "Источник")
        self._history_table.heading("action", text="Action" if self._language.get() == "en" else "Действие")
        self._history_table.heading("executed", text="Done" if self._language.get() == "en" else "Вып.")
        if not self._objective_text.get().strip():
            self._objective_entry.delete(0, END)
            self._objective_entry.insert(0, self._tr("objective_hint"))
        for label in self._status_labels:
            label.configure(text=self._tr(getattr(label, "_translation_key")))
        if self._status_text.get() in {T["ru"]["idle"], T["en"]["idle"], "", T["ru"]["error"], T["en"]["error"]}:
            self._status_text.set(self._tr("idle"))
        if self._mode_text.get() in {T["ru"]["norun"], T["en"]["norun"], ""}:
            self._mode_text.set(self._tr("norun"))
        self._guide_text.configure(state="normal")
        self._guide_text.delete("1.0", END)
        self._guide_text.insert(END, self._tr("guide_text"))
        self._guide_text.configure(state="disabled")

    def _attach_logging(self) -> None:
        handler = QueueLogHandler(self._event_queue)
        handler.setFormatter(logging.Formatter("%(asctime)s %(levelname)s %(name)s: %(message)s"))
        root_logger = logging.getLogger()
        root_logger.addHandler(handler)
        root_logger.setLevel(logging.INFO)
        self._log_handler = handler

    def _parse_confirm_delay(self) -> float:
        try:
            return max(0.0, float(self._confirm_delay_text.get().strip()))
        except ValueError:
            return 3.0

    def _current_objective(self) -> str:
        objective = self._objective_entry.get().strip()
        hints = {T["ru"]["objective_hint"], T["en"]["objective_hint"]}
        return "" if objective in hints else objective

    def _probe(self) -> None:
        self._start_worker(dry_run=True, single_step=True)

    def _dry_single(self) -> None:
        self._start_worker(dry_run=True, single_step=True)

    def _live_single(self) -> None:
        self._start_worker(dry_run=False, single_step=True)

    def _dry_loop(self) -> None:
        self._start_worker(dry_run=True, single_step=False)

    def _live_loop(self) -> None:
        self._start_worker(dry_run=False, single_step=False)

    def _start_worker(self, *, dry_run: bool, single_step: bool) -> None:
        if self._worker is not None and self._worker.is_alive():
            self._append_log(self._tr("worker_running"))
            return
        config_path = self._current_config_path()
        try:
            self._config = load_config(config_path)
        except Exception as exc:
            self._append_log(self._tr("cfg_fail", error=exc))
            self._status_text.set(self._tr("error"))
            return
        self._config_path = config_path
        self._config_path_text.set(str(config_path))
        self._project_label.configure(text=self._tr("project", project=self._config_path.parent, config=self._config_path))
        self._refresh_ollama_status()
        self._mode_text.set(("dry-run" if dry_run else "live") + " / " + ("single-step" if single_step else "loop"))
        self._status_text.set(self._tr("running"))
        objective = self._current_objective()
        if objective:
            self._append_log(f"objective: {objective}")
        self._worker = AgentWorker(
            self._config,
            self._event_queue,
            dry_run=dry_run,
            single_step=single_step,
            confirm_delay=self._parse_confirm_delay(),
            objective=objective,
        )
        self._worker.start()

    def _stop_worker(self) -> None:
        if self._worker is not None:
            self._worker.stop()
        self._status_text.set(self._tr("stopping"))
        self._append_log(self._tr("stopping"))

    def _refresh_ollama_status(self) -> None:
        if self._config.llm is None:
            self._ollama_text.set(self._tr("disabled"))
            self._model_text.set(self._tr("nomodel"))
            return
        try:
            status = check_status(self._config.llm.endpoint, self._config.llm.model, timeout=5.0)
            self._ollama_text.set(self._tr("online") if status.online else self._tr("offline"))
            self._model_text.set(f"{self._config.llm.model} {self._tr('loaded') if status.model_available else self._tr('missing')}")
            if status.message and not status.online:
                self._append_log(self._tr("ollama_fail", error=status.message))
        except Exception as exc:
            self._ollama_text.set(self._tr("offline"))
            self._append_log(self._tr("ollama_fail", error=exc))

    def _test_model(self) -> None:
        if self._config.llm is None:
            self._append_log(self._tr("model_skip"))
            return

        def worker() -> None:
            try:
                prompt = "You are a Manor Lords planning assistant. Reply with exactly one short sentence about whether early settlement should prioritize food or wood."
                reply = generate_text(self._config.llm.endpoint, self._config.llm.model, prompt, timeout=30.0)
                self._event_queue.put(("log", self._tr("model_reply", reply=reply)))
            except Exception as exc:
                self._event_queue.put(("log", self._tr("model_fail", error=exc)))

        threading.Thread(target=worker, daemon=True).start()

    def _browse_config(self) -> None:
        selected = filedialog.askopenfilename(title=self._tr("select_cfg"), initialdir=str(self._config_path.parent), filetypes=[("JSON files", "*.json"), ("All files", "*.*")])
        if not selected:
            return
        path = Path(selected).resolve()
        try:
            self._config = load_config(path)
        except Exception as exc:
            self._append_log(self._tr("cfg_fail", error=exc))
            return
        self._config_path = path
        self._config_path_text.set(str(path))
        self._project_label.configure(text=self._tr("project", project=self._config_path.parent, config=self._config_path))
        self._append_log(self._tr("loaded_cfg", path=path))
        self._refresh_ollama_status()

    def _current_config_path(self) -> Path:
        raw = self._config_path_text.get().strip()
        return Path(raw).expanduser().resolve() if raw else self._config_path

    def _pump_events(self) -> None:
        try:
            while True:
                kind, payload = self._event_queue.get_nowait()
                if kind == "log":
                    self._append_log(str(payload))
                elif kind == "cycle":
                    self._apply_cycle(payload)
                elif kind == "error":
                    self._status_text.set(self._tr("error"))
                    self._append_log(f"ERROR: {payload}")
                elif kind == "worker_finished":
                    self._status_text.set(self._tr("idle"))
        except queue.Empty:
            pass
        finally:
            self._root.after(150, self._pump_events)

    def _apply_cycle(self, result: AgentCycleResult) -> None:
        self._state_text["food"].set(str(result.state.food))
        self._state_text["firewood"].set(str(result.state.firewood))
        self._state_text["timber"].set(str(result.state.timber))
        self._state_text["housing_free"].set(str(result.state.housing_free))
        self._state_text["confidence"].set(f"{result.state.confidence:.2f}")
        self._state_text["source"].set(result.action_source)
        self._state_text["action"].set(result.action.action_type.value)
        decision = {
            "timestamp": datetime.now().isoformat(timespec="seconds"),
            "objective": result.objective,
            "problems": result.problems,
            "problem_reports": [asdict(report) for report in result.problem_reports],
            "state": asdict(result.state),
            "alerts": list(result.state.alerts),
            "action_source": result.action_source,
            "executed": result.executed,
            "action": {"action_type": result.action.action_type.value, "reason": result.action.reason},
        }
        self._history.append(decision)
        self._append_history(decision)
        self._refresh_history_table()
        self._refresh_problem_table(decision["problem_reports"])
        self._alerts_text.delete("1.0", END)
        if decision["alerts"]:
            self._alerts_text.insert(END, "\n".join(f"- {item}" for item in decision["alerts"]))
        else:
            self._alerts_text.insert(END, "No red alerts" if self._language.get() == "en" else "Красных событий нет")
        self._decision_text.delete("1.0", END)
        self._decision_text.insert(END, json.dumps(decision, ensure_ascii=False, indent=2))

    def _refresh_history_table(self) -> None:
        for item in self._history_table.get_children():
            self._history_table.delete(item)
        for decision in reversed(self._history[-20:]):
            executed = "yes" if decision["executed"] else "no"
            self._history_table.insert(
                "",
                END,
                values=(
                    str(decision["timestamp"]).replace("T", " "),
                    decision["action_source"],
                    decision["action"]["action_type"],
                    executed,
                ),
            )

    def _refresh_problem_table(self, problem_reports: list[dict[str, object]]) -> None:
        for item in self._problems_table.get_children():
            self._problems_table.delete(item)
        for report in problem_reports:
            self._problems_table.insert(
                "",
                END,
                values=(
                    report["problem_type"],
                    report["severity"],
                    report["recommendation"],
                ),
            )

    def _append_history(self, decision: dict[str, object]) -> None:
        with self._session_jsonl.open("a", encoding="utf-8") as fh:
            fh.write(json.dumps(decision, ensure_ascii=False) + "\n")
        state = decision["state"]
        with self._session_txt.open("a", encoding="utf-8") as fh:
            fh.write(f"[{decision['timestamp']}] {decision['action_source']} -> {decision['action']['action_type']}\n")
            if decision["objective"]:
                fh.write(f"objective: {decision['objective']}\n")
            if decision["problems"]:
                fh.write(f"problems: {', '.join(decision['problems'])}\n")
            if decision["problem_reports"]:
                for report in decision["problem_reports"]:
                    fh.write(
                        f"problem_report: type={report['problem_type']} severity={report['severity']} recommendation={report['recommendation']}\n"
                    )
            fh.write(f"reason: {decision['action']['reason']}\n")
            fh.write(f"state: food={state['food']} firewood={state['firewood']} timber={state['timber']} housing={state['housing_free']} confidence={state['confidence']:.2f}\n\n")

    def _export_logs(self) -> None:
        stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        try:
            (self._export_dir / f"gui_log_{stamp}.txt").write_text(self._log_text.get("1.0", END).strip() + "\n", encoding="utf-8")
            with (self._export_dir / f"decision_history_{stamp}.jsonl").open("w", encoding="utf-8") as fh:
                for item in self._history:
                    fh.write(json.dumps(item, ensure_ascii=False) + "\n")
            self._append_log(self._tr("export_done", path=self._export_dir))
        except Exception as exc:
            self._append_log(self._tr("export_fail", error=exc))

    def _append_log(self, text: str) -> None:
        self._log_text.insert(END, f"{text}\n")
        self._log_text.see(END)

    def _on_language_change(self, _event: object) -> None:
        self._apply_language()

    def _on_close(self) -> None:
        if self._worker is not None:
            self._worker.stop()
            time.sleep(0.2)
        logging.getLogger().removeHandler(self._log_handler)
        self._root.destroy()


def run_gui(config_path: str | Path = "config.json") -> None:
    ManorAIGui(Path(config_path).resolve()).run()


def main() -> None:
    run_gui()


if __name__ == "__main__":
    main()
