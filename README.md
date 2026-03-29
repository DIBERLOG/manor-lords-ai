# Manor Lords Local AI Agent

Desktop control app for an external local AI agent that can observe `Manor Lords`, estimate game state from the screen, explain its decisions, and execute basic scripted actions through mouse automation.

## What this is

- External desktop agent, not an in-process game mod
- Safe starter architecture for experimentation
- Rule-based planner with clear extension points for a local LLM later

## Current Scope

- Capture the game window region
- Read resource counters from the HUD
- Show current state, logs, and AI decisions in a separate GUI window
- Use local `Ollama + Qwen3 8B` as a planner with rule-based fallback
- Execute scripted build sequences with mouse clicks
- Run in dry-run, single-step, and loop modes

## Why this approach

`Manor Lords` does not expose a stable official modding API for deep AI control, so the practical first version is:

1. Observe the game from the outside
2. Convert observations into a compact state
3. Choose the next action with deterministic rules
4. Execute clicks through desktop automation

Once that works, a local model can be added as a high-level planner instead of giving the model raw control.

## Install

```bash
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
```

## Paths

Project root:

```text
C:\Users\angel\OneDrive\Desktop\MOd_foe_steam
```

GUI launcher from source:

```bash
python -m manor_ai --gui
```

Built Windows exe:

```text
C:\Users\angel\OneDrive\Desktop\MOd_foe_steam\dist\ManorLordsAI.exe
```

Ollama binary:

```text
C:\Users\angel\AppData\Local\Programs\Ollama\ollama.exe
```

Ollama model store:

```text
C:\Users\angel\.ollama\models
```

## Configure

Copy the example config:

```bash
copy config.example.json config.json
```

Then edit `config.json`:

- Set the capture region for your game window
- Set `capture_window_title` if you want reliable window capture even when the game is behind other windows
- Set OCR regions for food, firewood, timber, and housing
- Set click positions for UI buttons, build tabs, card slots, and placement points
- Tune thresholds for your current save and screen scale

## Run

Dry run:

```bash
python -m manor_ai --config config.json --dry-run
```

GUI:

```bash
python -m manor_ai --gui
```

Windows exe after build:

```text
dist\ManorLordsAI.exe
```

With local LLM planner through Ollama:

- Set `"llm": { "enabled": true, "model": "qwen3:8b" }` in `config.json`
- The agent will try the LLM planner first and fall back to rules on errors
- Ollama installs to `C:\Users\angel\AppData\Local\Programs\Ollama\ollama.exe` by default
- The model cache is usually under `C:\Users\angel\.ollama\models`

Safe single-step dry run:

```bash
python -m manor_ai --config config.json --dry-run --single-step
```

Safe single-step live run with a 3-second confirmation window:

```bash
python -m manor_ai --config config.json --single-step --confirm-delay 3
```

Live mode:

```bash
python -m manor_ai --config config.json
```

Build the Windows exe:

```powershell
.\build_gui.ps1
```

Alternative spec-based build:

```bash
.\build.ps1
```

The packaged app is written to `dist\ManorLordsAI.exe`.

Capture a calibration screenshot:

```bash
python -m manor_ai.calibrate --config config.json --output calibration.png
```

Use the screenshot to measure the exact UI rectangles and click points you need in `config.json`.

## Structure

- `manor_ai/config.py`: config schema and loader
- `manor_ai/capture.py`: screen capture
- `manor_ai/vision.py`: OCR and state extraction
- `manor_ai/state.py`: state model and action model
- `manor_ai/planner.py`: decision logic
- `manor_ai/llm_planner.py`: Ollama/Qwen3 planner
- `manor_ai/actuator.py`: mouse control
- `manor_ai/agent.py`: control loop
- `manor_ai/calibrate.py`: save a frame for UI calibration
- `manor_ai/__main__.py`: CLI entrypoint
- `manor_ai/gui.py`: desktop control window
- `build_gui.ps1`: one-file Windows packaging script
- `build.ps1`: spec-based Windows packaging script

## Practical limits

- OCR needs calibration for your UI scale and language
- Build-menu tabs and card slots still need per-save calibration
- Building placement still needs fixed or semi-fixed camera assumptions
- This will break after UI changes unless regions are updated
- Anti-cheat or input restrictions in other games may block automation

## Next steps

- Tighten click calibration for every build-menu tab/card
- Add save/load profiles for different resolutions
- Persist decision history to a JSONL session log
- Add template matching for buttons and alerts
