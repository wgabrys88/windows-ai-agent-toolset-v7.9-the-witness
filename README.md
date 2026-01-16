# Desktop Automation Agent - Technical Documentation

## Overview

Windows desktop automation system using Vision-Language Models (VLMs) for screenshot analysis and action execution. Python-only implementation with no external dependencies beyond standard library and ctypes for Windows API access.

## Architecture

### Core Design

**Stateless LLM + Python State Management**
- VLM endpoint is stateless (no conversation memory)
- Python manages complete action history and context
- Each LLM call receives: task + full history + current screenshot
- Auto-capture after every action ensures feedback loop integrity

### Key Components

1. **Screenshot Capture**: GDI32-based screen capture with cursor overlay, BGRA→RGB conversion, PNG encoding
2. **Input Simulation**: Windows SendInput API for mouse/keyboard control
3. **Coordinate System**: Normalized 0-1000 scale (hardware-agnostic)
4. **History Management**: Python-side storage of all actions with full justifications
5. **LLM Integration**: OpenAI-compatible API (tested with LM Studio + qwen3-vl-2b-instruct)

## System Flow

```
1. Initial screenshot capture (turn 0)
2. LLM receives: task + screenshot
3. LLM calls tool with mandatory justification field
4. Tool executes → Auto-capture new screenshot (turn N+1)
5. History updated with: tool name, args, justification, result, screenshot path
6. Repeat steps 2-5 until report_completion called or max_steps reached
```

## Tool Inventory

| Tool | Purpose | Required Fields | Result Format |
|------|---------|----------------|---------------|
| `report_completion` | Signal goal achieved | `evidence` (100-200 tokens) | COMPLETION_SIGNAL |
| `click_element` | Left-click | `justification`, `label`, `box` | "Clicked: {label}" |
| `double_click_element` | Open files/folders | `justification`, `label`, `box` | "Double-clicked: {label}" |
| `right_click_element` | Context menu | `justification`, `label`, `box` | "Right-clicked: {label}" |
| `drag_element` | Drag & drop | `justification`, `label`, `start`, `end` | "Dragged: {label}" |
| `type_text` | Text input (ASCII) | `justification`, `text` | "Typed: {text}" |
| `press_key` | Keyboard shortcuts | `justification`, `key` | "Pressed: {key}" |
| `scroll_down` | Scroll content | `justification`, optional `box` | "Scrolled down" |

**Critical Design Decision**: Tool results contain NO coordinate values. This prevents the model from hallucinating or copying pixel/normalized coordinates, which caused infinite loops in earlier versions.

## Coordinate System

**Normalized Scale (0-1000)**
- Independent of screen resolution
- `[x, y]` format for points
- `[x1, y1, x2, y2]` format for bounding boxes
- Conversion to pixels handled internally

**Reference Points**:
- `(0, 0)` - Top-left corner
- `(500, 500)` - Screen center
- `(1000, 1000)` - Bottom-right corner
- `(20, 990)` - Windows Start button (typical)
- `(950, 990)` - System tray (typical)

## Configuration (Environment Variables)

```bash
LMSTUDIO_ENDPOINT="http://localhost:1234/v1/chat/completions"
LMSTUDIO_MODEL="qwen3-vl-2b-instruct"
LMSTUDIO_TIMEOUT="240"
LMSTUDIO_TEMPERATURE="0.5"
LMSTUDIO_MAX_TOKENS="2048"
AGENT_IMAGE_W="1536"
AGENT_IMAGE_H="864"
AGENT_DUMP_DIR="dumps"
AGENT_DUMP_PREFIX="screen_"
AGENT_DUMP_START="1"
AGENT_MAX_STEPS="5"
AGENT_STEP_DELAY="0.4"
```

## History Format Sent to LLM

```
**TASK:** {original user request}

**PREVIOUS ACTIONS:**

Action 1: click_element
  Target: Start menu button
  Reasoning: {FULL justification text - no truncation}
  Result: Clicked: Start menu button

Action 2: {next action...}

**CURRENT SITUATION:**
Analyze the screenshot below.
Previous actions were already taken - verify if they achieved the goal.

**YOUR DECISION:**
- If goal is visible on screen → call report_completion
- Otherwise → call ONE tool to progress toward the goal

**CURRENT SCREEN:**
[base64 PNG image]
```

**Key Feature**: Full justification text is preserved (no `[:100]` truncation), allowing the model to learn from complete reasoning chains.

## Execution Trace (Verified Working Example)

**Task**: "open start menu"

**Turn 0** (Python):
```
Capturing initial screenshot...
Initial screenshot saved: dumps\screen_0000.png
```

**Turn 1** (LLM → Python):
```
Tool: click_element
Args: {
  "justification": "The current screen shows the Task Manager application open...",
  "label": "Start menu button",
  "box": [14, 965, 32, 987]
}
Result: Clicked: Start menu button
Screenshot: dumps\screen_0001.png
```

**Turn 2** (LLM → Python):
```
Tool: report_completion
Args: {
  "evidence": "The Start menu is visible on the screen, showing various pinned applications and a search bar."
}
Result: COMPLETION_SIGNAL
```

**Final Output**:
```
============================================================
GOAL ACHIEVED
Evidence: The Start menu is visible on the screen, showing various pinned applications and a search bar.
============================================================

Mission accomplished. The Start menu is visible on the screen, showing various pinned applications and a search bar.

Total turns: 1
Screenshots saved in: dumps/
```

## Technical Details

### Screenshot Capture Pipeline
1. `GetDC(None)` - Capture desktop device context
2. `CreateCompatibleDC` - Create memory DC
3. `CreateDIBSection` - Allocate bitmap buffer (32-bit BGRA)
4. `StretchBlt` with HALFTONE - Scale to target resolution
5. `DrawIconEx` - Overlay cursor
6. BGRA→RGB conversion - Manual byte reordering
7. PNG encoding - zlib compression with manual chunk packing

### Input Simulation
- `SetCursorPos` - Move mouse
- `SendInput` - Unified input injection (mouse buttons, keyboard, scroll)
- Unicode keyboard via `KEYEVENTF_UNICODE` flag
- Keyboard shortcuts via simultaneous key down/up events
- Drag implemented as: move → hold LMB → interpolate movement (20 steps) → release LMB

### DPI Awareness
`SetProcessDpiAwarenessContext(DPI_AWARENESS_CONTEXT_PER_MONITOR_AWARE_V2)` ensures accurate coordinate mapping on high-DPI displays.

## Known Limitations

1. **ASCII-only text input** - Unicode handled via `KEYEVENTF_UNICODE` but non-ASCII filtered
2. **No scroll up** - Only `scroll_down` implemented (trivial to add scroll up/left/right)
3. **Fixed scroll amount** - 120 units (Windows default), not configurable per call
4. **No multi-monitor support** - Captures primary monitor only
5. **VLM hallucinations** - Small models (2B) may misidentify UI elements verbally while still grounding coordinates correctly

## Model Behavior Notes

**Observed with qwen3-vl-2b-instruct**:
- Spatial grounding is more reliable than textual descriptions
- Model may confuse element names but click correct locations
- Temperature 0.5 provides good balance between determinism and flexibility
- Justification field forces reasoning, improving action quality

## Debugging Features

1. **Full request/response logging** - Truncates base64 images but preserves all metadata
2. **Screenshot dumps** - Numbered PNG files for post-execution analysis
3. **Console output** - Real-time tool execution results
4. **Error propagation** - Exceptions include context (tool name, args, error message)

## Usage

```bash
python agent.py
# Enter task: open start menu
```

## Dependencies

**Standard Library Only**:
- `ctypes` (Windows API bindings)
- `json`, `base64`, `hashlib`, `struct`, `zlib` (data handling)
- `urllib.request` (HTTP client)
- `typing` (type hints)
- `re`, `os`, `sys`, `time` (utilities)

**External Requirements**:
- Windows OS (tested on Windows 10/11)
- OpenAI-compatible VLM API endpoint
- Python 3.7+ (uses `from __future__ import annotations`)

## Production Considerations

- **Security**: Full desktop control with no sandboxing - run in isolated environment
- **Rate limiting**: Configurable delay between LLM calls (`AGENT_STEP_DELAY`)
- **Resource cleanup**: GDI objects properly deleted to prevent leaks
- **Error recovery**: Tool execution wrapped in try/except, returns error strings to LLM
- **Screenshot storage**: Configure `AGENT_DUMP_DIR` for persistent logging

## Future Enhancements

- Multi-monitor support via `EnumDisplayMonitors`
- Scroll direction parameter (up/down/left/right)
- OCR integration for text element identification
- Template matching for UI element localization
- Multi-tool execution (currently limited to 1 per turn)
- Async screenshot capture during LLM inference

---

**Status**: Production-ready for simple desktop automation tasks with VLM-based control. Verified functional on Windows 10/11 with LM Studio + qwen3-vl-2b-instruct (2024-01-16).