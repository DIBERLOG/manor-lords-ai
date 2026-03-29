<div align="center">

# Manor Lords AI Agent
### Локальный AI-агент для Manor Lords с GUI, OCR, Ollama и автодействиями

External desktop agent for `Manor Lords` that can read HUD state, detect alerts, plan actions with `Ollama + Qwen3 8B`, and execute build actions through a separate control window.

---

[![💾 GitHub](https://img.shields.io/badge/💾_GitHub-manor--lords--ai-black?style=for-the-badge&logo=github)](https://github.com/DIBERLOG/manor-lords-ai)
[![🪟 Windows EXE](https://img.shields.io/badge/🪟_Windows-Desktop_EXE-0078D6?style=for-the-badge)](https://github.com/DIBERLOG/manor-lords-ai)
[![🤖 Ollama](https://img.shields.io/badge/🤖_Local_LLM-Ollama_+_Qwen3_8B-111111?style=for-the-badge)](https://ollama.com/)
[![🐍 Python](https://img.shields.io/badge/🐍_Python-Desktop_Automation-3776AB?style=for-the-badge&logo=python&logoColor=white)](https://www.python.org/)

</div>

---

## 🇷🇺 Русская версия

### 🚀 Что это такое

`Manor Lords AI Agent` это внешний desktop-агент, а не внутриигровой мод.  
Он наблюдает за окном игры, считывает ресурсы и красные уведомления, показывает диагностику в отдельном GUI и в `live`-режиме может сам выполнять действия: открывать меню, выбирать карточки и ставить здания.

### ✨ Основные возможности

✅ **Отдельное окно управления**  
Есть GUI с логами, состоянием, последними решениями ИИ, таблицей проблем и переключением `RU / EN`.

✅ **Считывание состояния HUD**  
Агент читает еду, дрова, брёвна, свободное жильё и общую уверенность OCR.

✅ **Считывание красных событий**  
Агент пытается распознавать красные алерты вроде бездомности, нехватки еды и топлива.

✅ **Локальный LLM planner**  
Поддерживается `Ollama + Qwen3 8B`. ИИ может учитывать твою цель, проблемы поселения и выбирать следующее действие.

✅ **Автоматическое выполнение действий**  
В `Live One Step` и `Live Loop` агент сам кликает, открывает меню строительства и ставит здания.

✅ **История решений**  
Все решения сохраняются в `jsonl/txt`, а также показываются в GUI.

✅ **Калибровка зон интерфейса**  
Есть отдельные утилиты для калибровки кадра и зоны красных уведомлений.

### 🧱 Технологический стек

| Раздел | Технологии |
|--------|-------------|
| 🖥️ GUI | Tkinter |
| 👁️ Захват окна | MSS, PrintWindow, PyGetWindow |
| 🔍 OCR / CV | OpenCV, Tesseract OCR |
| 🤖 Локальный ИИ | Ollama, Qwen3 8B |
| 🧠 Planner | Rule-based + LLM fallback / priority |
| 🖱️ Автодействия | PyAutoGUI |
| 📦 Сборка | PyInstaller |

### 🛠️ Быстрый старт

1. Создай окружение:

```powershell
python -m venv .venv
.\.venv\Scripts\activate
pip install -r requirements.txt
```

2. Подготовь конфиг:

```powershell
copy config.example.json config.json
```

3. Запусти GUI:

```powershell
python -m manor_ai --gui
```

4. Или собери `exe`:

```powershell
.\build_gui.ps1
```

### 📁 Важные пути

- Проект: `C:\Users\angel\OneDrive\Desktop\MOd_foe_steam`
- GUI exe: `C:\Users\angel\OneDrive\Desktop\MOd_foe_steam\dist\ManorLordsAI.exe`
- Ollama: `C:\Users\angel\AppData\Local\Programs\Ollama\ollama.exe`
- Кэш моделей Ollama: `C:\Users\angel\.ollama\models`

### 🎮 Режимы работы

- `Probe Dry-Run` — безопасная проверка цикла без реальных кликов.
- `Dry Single-Step` — один шаг анализа без действий в игре.
- `Live Single-Step` — один реальный шаг с задержкой подтверждения.
- `Dry Loop` — непрерывное планирование без кликов.
- `Live Loop` — непрерывное автодействие в игре.

### ⚠️ Ограничения

- OCR зависит от масштаба интерфейса и качества калибровки.
- Координаты карточек строительства и placement points зависят от разрешения и камеры.
- Красные уведомления пока читаются эвристически, поэтому иногда могут определяться неточно.
- Для стабильного `live`-режима нужен хорошо видимый HUD и корректный `config.json`.

### 📊 Структура проекта

```mermaid
graph TD
    A["GUI / EXE"] --> B["Screen Capture"]
    B --> C["Vision + OCR"]
    C --> D["HUD State"]
    C --> E["Red Alerts"]
    D --> F["Rule Planner"]
    D --> G["Ollama / Qwen3 8B"]
    E --> F
    F --> H["Action Decision"]
    G --> H
    H --> I["Input Actuator"]
    I --> J["Clicks / Building"]
    H --> K["History JSONL / TXT"]
```

---

## 🇬🇧 English Version

### 🚀 What It Is

`Manor Lords AI Agent` is an external desktop agent, not an in-game mod.  
It watches the game window, reads HUD resources and red alerts, shows diagnostics in a separate GUI, and in `live` mode can execute actions on its own by opening menus, selecting cards, and placing buildings.

### ✨ Core Features

✅ **Separate control window**  
Desktop GUI with logs, current state, latest AI decisions, problem tables, and `RU / EN` switching.

✅ **HUD state extraction**  
Reads food, firewood, timber, free housing, and OCR confidence from the game UI.

✅ **Red alert detection**  
Attempts to recognize red warnings such as homelessness, food issues, or fuel shortages.

✅ **Local LLM planner**  
Supports `Ollama + Qwen3 8B`. The model can consider your objective, current problems, and choose the next action.

✅ **Automatic action execution**  
In `Live One Step` and `Live Loop`, the agent can click through build menus and place buildings automatically.

✅ **Decision history**  
All AI decisions are stored in `jsonl/txt` files and shown in the GUI.

✅ **Calibration tools**  
Includes utilities for frame calibration and red-alert region calibration.

### 🧱 Tech Stack

| Area | Technologies |
|------|--------------|
| 🖥️ GUI | Tkinter |
| 👁️ Window Capture | MSS, PrintWindow, PyGetWindow |
| 🔍 OCR / CV | OpenCV, Tesseract OCR |
| 🤖 Local AI | Ollama, Qwen3 8B |
| 🧠 Planning | Rule-based + LLM priority / fallback |
| 🖱️ Automation | PyAutoGUI |
| 📦 Packaging | PyInstaller |

### 🛠️ Quick Start

1. Create the environment:

```powershell
python -m venv .venv
.\.venv\Scripts\activate
pip install -r requirements.txt
```

2. Prepare the config:

```powershell
copy config.example.json config.json
```

3. Launch the GUI:

```powershell
python -m manor_ai --gui
```

4. Or build the Windows executable:

```powershell
.\build_gui.ps1
```

### 📁 Important Paths

- Project root: `C:\Users\angel\OneDrive\Desktop\MOd_foe_steam`
- GUI executable: `C:\Users\angel\OneDrive\Desktop\MOd_foe_steam\dist\ManorLordsAI.exe`
- Ollama binary: `C:\Users\angel\AppData\Local\Programs\Ollama\ollama.exe`
- Ollama model cache: `C:\Users\angel\.ollama\models`

### 🎮 Modes

- `Probe Dry-Run` — safe probe without real clicks.
- `Dry Single-Step` — one planning cycle without interacting with the game.
- `Live Single-Step` — one real action with a confirmation delay.
- `Dry Loop` — continuous planning without clicking.
- `Live Loop` — continuous autonomous in-game actions.

### ⚠️ Practical Limits

- OCR quality depends on UI scale and calibration quality.
- Build-card coordinates and placement points depend on resolution and camera position.
- Red alert recognition is heuristic for now, so detection may be imperfect.
- Stable `live` mode requires a clearly visible HUD and a well-tuned `config.json`.

### 📊 Project Structure

```mermaid
graph TD
    A["GUI / EXE"] --> B["Screen Capture"]
    B --> C["Vision + OCR"]
    C --> D["HUD State"]
    C --> E["Red Alerts"]
    D --> F["Rule Planner"]
    D --> G["Ollama / Qwen3 8B"]
    E --> F
    F --> H["Action Decision"]
    G --> H
    H --> I["Input Actuator"]
    I --> J["Clicks / Building"]
    H --> K["History JSONL / TXT"]
```

---

<div align="center">

### 📌 Repository

This project is available here:  
[https://github.com/DIBERLOG/manor-lords-ai](https://github.com/DIBERLOG/manor-lords-ai)

</div>
