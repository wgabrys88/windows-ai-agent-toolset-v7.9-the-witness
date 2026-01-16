from __future__ import annotations
import base64
import ctypes
import hashlib
import json
import os
import re
import struct
import sys
import time
import urllib.request
import zlib
from ctypes import wintypes
from typing import Any, Dict, List, Optional, Tuple

for attr in ["HCURSOR", "HICON", "HBITMAP", "HGDIOBJ", "HBRUSH", "HDC"]:
    if not hasattr(wintypes, attr):
        setattr(wintypes, attr, wintypes.HANDLE)
if not hasattr(wintypes, "ULONG_PTR"):
    wintypes.ULONG_PTR = ctypes.c_size_t

user32 = ctypes.WinDLL("user32", use_last_error=True)
gdi32 = ctypes.WinDLL("gdi32", use_last_error=True)

DPI_AWARENESS_CONTEXT_PER_MONITOR_AWARE_V2 = ctypes.c_void_p(-4)
SM_CXSCREEN, SM_CYSCREEN = 0, 1
CURSOR_SHOWING, DI_NORMAL = 0x00000001, 0x0003
BI_RGB, DIB_RGB_COLORS = 0, 0
HALFTONE, SRCCOPY = 4, 0x00CC0020
INPUT_MOUSE, INPUT_KEYBOARD = 0, 1
KEYEVENTF_KEYUP, KEYEVENTF_UNICODE = 0x0002, 0x0004
MOUSEEVENTF_LEFTDOWN, MOUSEEVENTF_LEFTUP = 0x0002, 0x0004
MOUSEEVENTF_RIGHTDOWN, MOUSEEVENTF_RIGHTUP = 0x0008, 0x0010
MOUSEEVENTF_WHEEL = 0x0800

class POINT(ctypes.Structure):
    _fields_ = [("x", wintypes.LONG), ("y", wintypes.LONG)]

class CURSORINFO(ctypes.Structure):
    _fields_ = [("cbSize", wintypes.DWORD), ("flags", wintypes.DWORD),
                ("hCursor", wintypes.HCURSOR), ("ptScreenPos", POINT)]

class ICONINFO(ctypes.Structure):
    _fields_ = [("fIcon", wintypes.BOOL), ("xHotspot", wintypes.DWORD),
                ("yHotspot", wintypes.DWORD), ("hbmMask", wintypes.HBITMAP),
                ("hbmColor", wintypes.HBITMAP)]

class BITMAPINFOHEADER(ctypes.Structure):
    _fields_ = [("biSize", wintypes.DWORD), ("biWidth", wintypes.LONG),
                ("biHeight", wintypes.LONG), ("biPlanes", wintypes.WORD),
                ("biBitCount", wintypes.WORD), ("biCompression", wintypes.DWORD),
                ("biSizeImage", wintypes.DWORD), ("biXPelsPerMeter", wintypes.LONG),
                ("biYPelsPerMeter", wintypes.LONG), ("biClrUsed", wintypes.DWORD),
                ("biClrImportant", wintypes.DWORD)]

class BITMAPINFO(ctypes.Structure):
    _fields_ = [("bmiHeader", BITMAPINFOHEADER), ("bmiColors", wintypes.DWORD * 3)]

class MOUSEINPUT(ctypes.Structure):
    _fields_ = [("dx", wintypes.LONG), ("dy", wintypes.LONG), ("mouseData", wintypes.DWORD),
                ("dwFlags", wintypes.DWORD), ("time", wintypes.DWORD),
                ("dwExtraInfo", wintypes.ULONG_PTR)]

class KEYBDINPUT(ctypes.Structure):
    _fields_ = [("wVk", wintypes.WORD), ("wScan", wintypes.WORD),
                ("dwFlags", wintypes.DWORD), ("time", wintypes.DWORD),
                ("dwExtraInfo", wintypes.ULONG_PTR)]

class HARDWAREINPUT(ctypes.Structure):
    _fields_ = [("uMsg", wintypes.DWORD), ("wParamL", wintypes.WORD), ("wParamH", wintypes.WORD)]

class INPUT_I(ctypes.Union):
    _fields_ = [("mi", MOUSEINPUT), ("ki", KEYBDINPUT), ("hi", HARDWAREINPUT)]

class INPUT(ctypes.Structure):
    _fields_ = [("type", wintypes.DWORD), ("ii", INPUT_I)]

user32.GetSystemMetrics.argtypes = [wintypes.INT]
user32.GetSystemMetrics.restype = wintypes.INT
user32.GetCursorInfo.argtypes = [ctypes.POINTER(CURSORINFO)]
user32.GetCursorInfo.restype = wintypes.BOOL
user32.GetIconInfo.argtypes = [wintypes.HICON, ctypes.POINTER(ICONINFO)]
user32.GetIconInfo.restype = wintypes.BOOL
user32.DrawIconEx.argtypes = [wintypes.HDC, wintypes.INT, wintypes.INT, wintypes.HICON,
                              wintypes.INT, wintypes.INT, wintypes.UINT, wintypes.HBRUSH, wintypes.UINT]
user32.DrawIconEx.restype = wintypes.BOOL
user32.GetDC.argtypes = [wintypes.HWND]
user32.GetDC.restype = wintypes.HDC
user32.ReleaseDC.argtypes = [wintypes.HWND, wintypes.HDC]
user32.ReleaseDC.restype = wintypes.INT
user32.SetCursorPos.argtypes = [wintypes.INT, wintypes.INT]
user32.SetCursorPos.restype = wintypes.BOOL
user32.SendInput.argtypes = [wintypes.UINT, ctypes.POINTER(INPUT), ctypes.c_int]
user32.SendInput.restype = wintypes.UINT
user32.SetProcessDpiAwarenessContext.argtypes = [wintypes.HANDLE]
user32.SetProcessDpiAwarenessContext.restype = wintypes.BOOL
gdi32.CreateCompatibleDC.argtypes = [wintypes.HDC]
gdi32.CreateCompatibleDC.restype = wintypes.HDC
gdi32.DeleteDC.argtypes = [wintypes.HDC]
gdi32.DeleteDC.restype = wintypes.BOOL
gdi32.SelectObject.argtypes = [wintypes.HDC, wintypes.HGDIOBJ]
gdi32.SelectObject.restype = wintypes.HGDIOBJ
gdi32.DeleteObject.argtypes = [wintypes.HGDIOBJ]
gdi32.DeleteObject.restype = wintypes.BOOL
gdi32.CreateDIBSection.argtypes = [wintypes.HDC, ctypes.POINTER(BITMAPINFO), wintypes.UINT,
                                    ctypes.POINTER(ctypes.c_void_p), wintypes.HANDLE, wintypes.DWORD]
gdi32.CreateDIBSection.restype = wintypes.HBITMAP
gdi32.StretchBlt.argtypes = [wintypes.HDC, wintypes.INT, wintypes.INT, wintypes.INT, wintypes.INT,
                             wintypes.HDC, wintypes.INT, wintypes.INT, wintypes.INT, wintypes.INT, wintypes.DWORD]
gdi32.StretchBlt.restype = wintypes.BOOL
gdi32.SetStretchBltMode.argtypes = [wintypes.HDC, wintypes.INT]
gdi32.SetStretchBltMode.restype = wintypes.INT
gdi32.SetBrushOrgEx.argtypes = [wintypes.HDC, wintypes.INT, wintypes.INT, ctypes.POINTER(POINT)]
gdi32.SetBrushOrgEx.restype = wintypes.BOOL

_THINK_RE = re.compile(r"<think>.*?</think>", re.DOTALL)
_VK = {
    "enter": 0x0D, "tab": 0x09, "escape": 0x1B, "esc": 0x1B, "windows": 0x5B, "win": 0x5B,
    "ctrl": 0x11, "alt": 0x12, "shift": 0x10, "f4": 0x73, "c": 0x43, "v": 0x56,
    "t": 0x54, "w": 0x57, "f": 0x46, "l": 0x4C, "r": 0x52,
}

SYSTEM_PROMPT = """You are a desktop automation agent that analyzes screenshots and takes actions.

Each turn you receive:
1. Original task description
2. Complete action history (all previous tool calls with justifications and results)
3. Current screenshot showing desktop state

Your job:
1. Carefully analyze the screenshot
2. Determine the single best next action
3. Provide detailed justification explaining your reasoning
4. Call ONE tool

JUSTIFICATION REQUIREMENTS (mandatory for every tool):
- Describe what you observe on the current screen
- Explain why this specific action will progress toward the goal
- State what you expect to happen after the action
- Length: 100-300 tokens
- Be specific about UI elements, positions, and state

COORDINATES:
Use normalized 0-1000 scale:
- (0, 0) = top-left corner
- (500, 500) = center
- (1000, 1000) = bottom-right corner
- Windows Start button typically at (20, 990)
- System tray typically at (950, 990)

COMPLETION PROTOCOL:
When you verify the goal is fully achieved (visible on screen):
1. DO NOT take another action
2. Call 'report_completion' tool with evidence
3. Example: report_completion(evidence="The Windows Start menu is visible showing Pinned apps")

IMPORTANT:
- Never call multiple tools in one turn
- Always provide justification for every tool call
- Base decisions only on what you see in the current screenshot
- If you see the goal is already complete, call report_completion immediately
- Do NOT click elements that are already in the desired state
- Each action should change the screen state toward the goal"""

TOOLS = [
    {
        "type": "function",
        "function": {
            "name": "report_completion",
            "description": "Report that the goal is fully achieved. Only call when you can see evidence on screen.",
            "parameters": {
                "type": "object",
                "properties": {
                    "evidence": {
                        "type": "string",
                        "description": "Describe exactly what you see on screen proving the goal is complete (100-200 tokens)"
                    }
                },
                "required": ["evidence"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "click_element",
            "description": "Left-click at specified coordinates",
            "parameters": {
                "type": "object",
                "properties": {
                    "justification": {
                        "type": "string",
                        "description": "Explain what you see and why clicking here progresses toward the goal (100-300 tokens)"
                    },
                    "label": {"type": "string", "description": "Name/description of element being clicked"},
                    "box": {
                        "description": "Coordinates [x,y] or [x1,y1,x2,y2] in 0-1000 scale",
                        "anyOf": [
                            {"type": "array", "items": {"type": "number"}, "minItems": 2, "maxItems": 2},
                            {"type": "array", "items": {"type": "number"}, "minItems": 4, "maxItems": 4}
                        ]
                    }
                },
                "required": ["justification", "label", "box"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "double_click_element",
            "description": "Double-click at specified coordinates (opens files/folders)",
            "parameters": {
                "type": "object",
                "properties": {
                    "justification": {"type": "string", "description": "Reasoning for this action (100-300 tokens)"},
                    "label": {"type": "string"},
                    "box": {
                        "anyOf": [
                            {"type": "array", "items": {"type": "number"}, "minItems": 2, "maxItems": 2},
                            {"type": "array", "items": {"type": "number"}, "minItems": 4, "maxItems": 4}
                        ]
                    }
                },
                "required": ["justification", "label", "box"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "right_click_element",
            "description": "Right-click at specified coordinates (opens context menu)",
            "parameters": {
                "type": "object",
                "properties": {
                    "justification": {"type": "string", "description": "Reasoning for this action (100-300 tokens)"},
                    "label": {"type": "string"},
                    "box": {
                        "anyOf": [
                            {"type": "array", "items": {"type": "number"}, "minItems": 2, "maxItems": 2},
                            {"type": "array", "items": {"type": "number"}, "minItems": 4, "maxItems": 4}
                        ]
                    }
                },
                "required": ["justification", "label", "box"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "drag_element",
            "description": "Drag from start position to end position",
            "parameters": {
                "type": "object",
                "properties": {
                    "justification": {"type": "string", "description": "Reasoning for this action (100-300 tokens)"},
                    "label": {"type": "string"},
                    "start": {"type": "array", "items": {"type": "number"}, "minItems": 2, "maxItems": 2},
                    "end": {"type": "array", "items": {"type": "number"}, "minItems": 2, "maxItems": 2}
                },
                "required": ["justification", "label", "start", "end"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "type_text",
            "description": "Type text into currently focused field (ASCII only)",
            "parameters": {
                "type": "object",
                "properties": {
                    "justification": {"type": "string", "description": "Reasoning for typing this text (100-300 tokens)"},
                    "text": {"type": "string", "description": "Text to type"}
                },
                "required": ["justification", "text"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "press_key",
            "description": "Press keyboard key or combination (e.g., 'enter', 'ctrl+c', 'alt+f4')",
            "parameters": {
                "type": "object",
                "properties": {
                    "justification": {"type": "string", "description": "Reasoning for pressing this key (100-300 tokens)"},
                    "key": {"type": "string", "description": "Key or combination to press"}
                },
                "required": ["justification", "key"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "scroll_down",
            "description": "Scroll down at specified position (or center if not provided)",
            "parameters": {
                "type": "object",
                "properties": {
                    "justification": {"type": "string", "description": "Reasoning for scrolling (100-300 tokens)"},
                    "box": {
                        "description": "Optional position to scroll at",
                        "anyOf": [
                            {"type": "array", "items": {"type": "number"}, "minItems": 2, "maxItems": 2},
                            {"type": "array", "items": {"type": "number"}, "minItems": 4, "maxItems": 4}
                        ]
                    }
                },
                "required": ["justification"]
            }
        }
    }
]

def init_dpi() -> None:
    user32.SetProcessDpiAwarenessContext(DPI_AWARENESS_CONTEXT_PER_MONITOR_AWARE_V2)

def get_screen_size() -> Tuple[int, int]:
    w, h = user32.GetSystemMetrics(SM_CXSCREEN), user32.GetSystemMetrics(SM_CYSCREEN)
    return (w if w > 0 else 1920, h if h > 0 else 1080)

def norm_to_px(xn: float, yn: float, sw: int, sh: int) -> Tuple[int, int]:
    xn, yn = max(0.0, min(1000.0, xn)), max(0.0, min(1000.0, yn))
    return int(round((xn / 1000.0) * (sw - 1))), int(round((yn / 1000.0) * (sh - 1)))

def move_mouse(x: int, y: int) -> None:
    user32.SetCursorPos(int(x), int(y))

def draw_cursor(hdc_mem: int, sw: int, sh: int, dw: int, dh: int) -> None:
    ci = CURSORINFO(cbSize=ctypes.sizeof(CURSORINFO))
    if not user32.GetCursorInfo(ctypes.byref(ci)) or not (ci.flags & CURSOR_SHOWING):
        return
    ii = ICONINFO()
    if not user32.GetIconInfo(ci.hCursor, ctypes.byref(ii)):
        return
    try:
        cx, cy = int(ci.ptScreenPos.x) - int(ii.xHotspot), int(ci.ptScreenPos.y) - int(ii.yHotspot)
        dx, dy = int(round(cx * (dw / float(sw)))), int(round(cy * (dh / float(sh))))
        user32.DrawIconEx(hdc_mem, dx, dy, ci.hCursor, 0, 0, 0, None, DI_NORMAL)
    finally:
        if ii.hbmMask:
            gdi32.DeleteObject(ii.hbmMask)
        if ii.hbmColor:
            gdi32.DeleteObject(ii.hbmColor)

def png_pack(tag: bytes, data: bytes) -> bytes:
    chunk = tag + data
    return struct.pack("!I", len(data)) + chunk + struct.pack("!I", zlib.crc32(chunk) & 0xFFFFFFFF)

def rgb_to_png(rgb: bytes, w: int, h: int) -> bytes:
    raw = bytearray(b"".join(b"\x00" + rgb[y * w * 3:(y + 1) * w * 3] for y in range(h)))
    compressed = zlib.compress(bytes(raw), level=6)
    png = bytearray(b"\x89PNG\r\n\x1a\n")
    png.extend(png_pack(b"IHDR", struct.pack("!IIBBBBB", w, h, 8, 2, 0, 0, 0)))
    png.extend(png_pack(b"IDAT", compressed))
    png.extend(png_pack(b"IEND", b""))
    return bytes(png)

def capture_png(tw: int, th: int) -> Tuple[bytes, int, int]:
    sw, sh = get_screen_size()
    hdc_scr = user32.GetDC(None)
    if not hdc_scr:
        raise RuntimeError("GetDC failed")
    hdc_mem = gdi32.CreateCompatibleDC(hdc_scr)
    if not hdc_mem:
        user32.ReleaseDC(None, hdc_scr)
        raise RuntimeError("CreateCompatibleDC failed")
    bmi = BITMAPINFO()
    bmi.bmiHeader.biSize = ctypes.sizeof(BITMAPINFOHEADER)
    bmi.bmiHeader.biWidth, bmi.bmiHeader.biHeight = tw, -th
    bmi.bmiHeader.biPlanes, bmi.bmiHeader.biBitCount = 1, 32
    bmi.bmiHeader.biCompression = BI_RGB
    bits = ctypes.c_void_p()
    hbm = gdi32.CreateDIBSection(hdc_scr, ctypes.byref(bmi), DIB_RGB_COLORS, ctypes.byref(bits), None, 0)
    if not hbm or not bits:
        gdi32.DeleteDC(hdc_mem)
        user32.ReleaseDC(None, hdc_scr)
        raise RuntimeError("CreateDIBSection failed")
    old = gdi32.SelectObject(hdc_mem, hbm)
    gdi32.SetStretchBltMode(hdc_mem, HALFTONE)
    gdi32.SetBrushOrgEx(hdc_mem, 0, 0, None)
    if not gdi32.StretchBlt(hdc_mem, 0, 0, tw, th, hdc_scr, 0, 0, sw, sh, SRCCOPY):
        gdi32.SelectObject(hdc_mem, old)
        gdi32.DeleteObject(hbm)
        gdi32.DeleteDC(hdc_mem)
        user32.ReleaseDC(None, hdc_scr)
        raise RuntimeError("StretchBlt failed")
    draw_cursor(hdc_mem, sw, sh, tw, th)
    raw = bytes((ctypes.c_ubyte * (tw * th * 4)).from_address(bits.value))
    gdi32.SelectObject(hdc_mem, old)
    gdi32.DeleteObject(hbm)
    gdi32.DeleteDC(hdc_mem)
    user32.ReleaseDC(None, hdc_scr)
    rgb = bytearray(tw * th * 3)
    for i in range(tw * th):
        rgb[i * 3:i * 3 + 3] = [raw[i * 4 + 2], raw[i * 4 + 1], raw[i * 4 + 0]]
    return rgb_to_png(bytes(rgb), tw, th), sw, sh

def send_input(inputs) -> None:
    arr = (INPUT * len(inputs))(*inputs)
    if user32.SendInput(len(inputs), arr, ctypes.sizeof(INPUT)) != len(inputs):
        raise RuntimeError("SendInput failed")

def click() -> None:
    send_input([
        INPUT(type=INPUT_MOUSE, ii=INPUT_I(mi=MOUSEINPUT(dx=0, dy=0, mouseData=0, dwFlags=MOUSEEVENTF_LEFTDOWN, time=0, dwExtraInfo=0))),
        INPUT(type=INPUT_MOUSE, ii=INPUT_I(mi=MOUSEINPUT(dx=0, dy=0, mouseData=0, dwFlags=MOUSEEVENTF_LEFTUP, time=0, dwExtraInfo=0)))
    ])

def double_click() -> None:
    click()
    time.sleep(0.05)
    click()

def right_click() -> None:
    send_input([
        INPUT(type=INPUT_MOUSE, ii=INPUT_I(mi=MOUSEINPUT(dx=0, dy=0, mouseData=0, dwFlags=MOUSEEVENTF_RIGHTDOWN, time=0, dwExtraInfo=0))),
        INPUT(type=INPUT_MOUSE, ii=INPUT_I(mi=MOUSEINPUT(dx=0, dy=0, mouseData=0, dwFlags=MOUSEEVENTF_RIGHTUP, time=0, dwExtraInfo=0)))
    ])

def drag(x1: int, y1: int, x2: int, y2: int) -> None:
    move_mouse(x1, y1)
    time.sleep(0.1)
    send_input([INPUT(type=INPUT_MOUSE, ii=INPUT_I(mi=MOUSEINPUT(dx=0, dy=0, mouseData=0, dwFlags=MOUSEEVENTF_LEFTDOWN, time=0, dwExtraInfo=0)))])
    time.sleep(0.05)
    steps = 20
    for i in range(steps + 1):
        t = i / float(steps)
        x, y = int(x1 + (x2 - x1) * t), int(y1 + (y2 - y1) * t)
        move_mouse(x, y)
        time.sleep(0.01)
    time.sleep(0.05)
    send_input([INPUT(type=INPUT_MOUSE, ii=INPUT_I(mi=MOUSEINPUT(dx=0, dy=0, mouseData=0, dwFlags=MOUSEEVENTF_LEFTUP, time=0, dwExtraInfo=0)))])

def scroll_down_action(amt: int = 120) -> None:
    send_input([INPUT(type=INPUT_MOUSE, ii=INPUT_I(mi=MOUSEINPUT(dx=0, dy=0, mouseData=amt, dwFlags=MOUSEEVENTF_WHEEL, time=0, dwExtraInfo=0)))])

def type_text(text: str) -> None:
    for ch in text:
        code = ord(ch)
        send_input([
            INPUT(type=INPUT_KEYBOARD, ii=INPUT_I(ki=KEYBDINPUT(wVk=0, wScan=code, dwFlags=KEYEVENTF_UNICODE, time=0, dwExtraInfo=0))),
            INPUT(type=INPUT_KEYBOARD, ii=INPUT_I(ki=KEYBDINPUT(wVk=0, wScan=code, dwFlags=KEYEVENTF_UNICODE | KEYEVENTF_KEYUP, time=0, dwExtraInfo=0)))
        ])
        time.sleep(0.005)

def press_key(key: str) -> None:
    parts = [p.strip() for p in key.strip().lower().split("+") if p.strip()]
    vks = [_VK[p] for p in parts]
    send_input([INPUT(type=INPUT_KEYBOARD, ii=INPUT_I(ki=KEYBDINPUT(wVk=vk, wScan=0, dwFlags=0, time=0, dwExtraInfo=0))) for vk in vks] +
               [INPUT(type=INPUT_KEYBOARD, ii=INPUT_I(ki=KEYBDINPUT(wVk=vk, wScan=0, dwFlags=KEYEVENTF_KEYUP, time=0, dwExtraInfo=0))) for vk in reversed(vks)])

def parse_box(box: Any) -> Tuple[float, float, float, float]:
    def clamp(v: float) -> float:
        return max(0.0, min(1000.0, v))
    if isinstance(box, list) and len(box) == 2 and all(isinstance(v, (int, float)) for v in box):
        x, y = clamp(float(box[0])), clamp(float(box[1]))
        return (x, y, x, y)
    if isinstance(box, list) and len(box) == 4 and all(isinstance(v, (int, float)) for v in box):
        x1, y1, x2, y2 = [clamp(float(v)) for v in box]
        return (min(x1, x2), min(y1, y2), max(x1, x2), max(y1, y2))
    raise ValueError("box must be [x,y] or [x1,y1,x2,y2]")

def box_center(x1: float, y1: float, x2: float, y2: float) -> Tuple[float, float]:
    return (x1 + x2) / 2.0, (y1 + y2) / 2.0

def strip_think(text: str) -> str:
    return _THINK_RE.sub("", text).strip() if isinstance(text, str) else ""

def truncate_images(obj: Any) -> Any:
    if isinstance(obj, dict):
        for k, v in list(obj.items()):
            if k == "url" and isinstance(v, str) and v.startswith("data:image/"):
                comma = v.find(",")
                if comma != -1 and len(v) > comma + 100:
                    sha = hashlib.sha256(v[comma + 1:].encode()).hexdigest()[:12]
                    obj[k] = f"{v[:comma + 1]}[b64 sha={sha} len={len(v) - comma - 1}]"
            else:
                truncate_images(v)
    elif isinstance(obj, list):
        for it in obj:
            truncate_images(it)
    return obj

def print_dict(data, indent=0):
    sp = "  " * indent
    if isinstance(data, dict):
        for k, v in data.items():
            if k == "image_url" and isinstance(v, dict) and "url" in v:
                print(f"{sp}{k}: {{url: {v['url']}}}")
            elif isinstance(v, (dict, list)):
                print(f"{sp}{k}:")
                print_dict(v, indent + 1)
            else:
                print(f"{sp}{k}: {v}")
    elif isinstance(data, list):
        for i, it in enumerate(data):
            if isinstance(it, (dict, list)):
                print(f"{sp}[{i}]:")
                print_dict(it, indent + 1)
            else:
                print(f"{sp}[{i}]: {it}")
    else:
        print(f"{sp}{data}")

def post_json(payload: Dict[str, Any], endpoint: str, timeout: int) -> Dict[str, Any]:
    logged = truncate_images(json.loads(json.dumps(payload)))
    logged["tools"] = "[TOOLS TRUNCATED]"
    if len(logged["messages"]) > 0:
        logged["messages"][0]["content"] = "[SYSTEM PROMPT TRUNCATED]"
    if len(logged["messages"]) > 1 and isinstance(logged["messages"][1]["content"], str):
        logged["messages"][1]["content"] = "[TASK TRUNCATED]"
    print("REQUEST:")
    print_dict(logged)
    print()
    data = json.dumps(payload, ensure_ascii=True).encode("utf-8")
    req = urllib.request.Request(endpoint, data=data, headers={"Content-Type": "application/json"}, method="POST")
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        response = json.loads(resp.read().decode("utf-8"))
    print("RESPONSE:")
    print_dict(response)
    print()
    return response

def save_screenshot(png: bytes, cfg: Dict[str, Any], turn: int) -> str:
    os.makedirs(cfg["dump_dir"], exist_ok=True)
    fn = os.path.join(cfg["dump_dir"], f"{cfg['dump_prefix']}{turn:04d}.png")
    with open(fn, "wb") as f:
        f.write(png)
    return fn

def build_history_text(ctx: Dict[str, Any]) -> str:
    lines = [f"**TASK:** {ctx['task']}\n"]
    
    if ctx["history"]:
        lines.append("**PREVIOUS ACTIONS:**")
        for h in ctx["history"]:
            lines.append(f"\nAction {h['turn']}: {h['tool']}")
            if 'label' in h['args']:
                lines.append(f"  Target: {h['args']['label']}")
            lines.append(f"  Reasoning: {h['justification']}")
            lines.append(f"  Result: {h['result']}")
        lines.append("")
    
    lines.append("**CURRENT SITUATION:**")
    lines.append("Analyze the screenshot below.")
    if ctx["history"]:
        lines.append("Previous actions were already taken - verify if they achieved the goal.")
    lines.append("")
    lines.append("**YOUR DECISION:**")
    lines.append("- If goal is visible on screen → call report_completion")
    lines.append("- Otherwise → call ONE tool to progress toward the goal")
    
    return "\n".join(lines)

def execute_tool(name: str, args: Dict[str, Any], ctx: Dict[str, Any], cfg: Dict[str, Any]) -> str:
    if name == "report_completion":
        evidence = args.get("evidence", "")
        if not evidence or len(evidence.strip()) < 50:
            return "Error: evidence field required (100-200 tokens)"
        print(f"\n{'='*60}")
        print(f"GOAL ACHIEVED")
        print(f"Evidence: {evidence}")
        print(f"{'='*60}\n")
        return "COMPLETION_SIGNAL"
    
    justification = args.pop("justification", "")
    
    if not justification or len(justification.strip()) < 50:
        return "Error: justification field is required and must be at least 50 characters (100-300 tokens recommended)"
    
    sw, sh = ctx["screen_dims"]
    result = ""
    
    try:
        if name == "click_element":
            label = args.get("label", "")
            box = args.get("box")
            if not label or box is None:
                return "Error: label and box required"
            bbox = parse_box(box)
            cx, cy = box_center(*bbox)
            px, py = norm_to_px(cx, cy, sw, sh)
            move_mouse(px, py)
            time.sleep(0.08)
            click()
            time.sleep(0.12)
            result = f"Clicked: {label}"
        
        elif name == "double_click_element":
            label = args.get("label", "")
            box = args.get("box")
            if not label or box is None:
                return "Error: label and box required"
            bbox = parse_box(box)
            cx, cy = box_center(*bbox)
            px, py = norm_to_px(cx, cy, sw, sh)
            move_mouse(px, py)
            time.sleep(0.08)
            double_click()
            time.sleep(0.12)
            result = f"Double-clicked: {label}"
        
        elif name == "right_click_element":
            label = args.get("label", "")
            box = args.get("box")
            if not label or box is None:
                return "Error: label and box required"
            bbox = parse_box(box)
            cx, cy = box_center(*bbox)
            px, py = norm_to_px(cx, cy, sw, sh)
            move_mouse(px, py)
            time.sleep(0.08)
            right_click()
            time.sleep(0.12)
            result = f"Right-clicked: {label}"
        
        elif name == "drag_element":
            label = args.get("label", "")
            start = args.get("start")
            end = args.get("end")
            if not label or not start or not end:
                return "Error: label, start, end required"
            if not (isinstance(start, list) and len(start) == 2):
                return "Error: start must be [x,y]"
            if not (isinstance(end, list) and len(end) == 2):
                return "Error: end must be [x,y]"
            sx, sy = norm_to_px(float(start[0]), float(start[1]), sw, sh)
            ex, ey = norm_to_px(float(end[0]), float(end[1]), sw, sh)
            drag(sx, sy, ex, ey)
            time.sleep(0.12)
            result = f"Dragged: {label}"
        
        elif name == "type_text":
            text = str(args.get("text", ""))
            text_ascii = text.encode("ascii", "ignore").decode("ascii")
            if not text_ascii:
                return "Error: no ASCII characters in text"
            type_text(text_ascii)
            time.sleep(0.08)
            result = f"Typed: {text_ascii}"
        
        elif name == "press_key":
            key = str(args.get("key", "")).strip().lower()
            if not key:
                return "Error: key required"
            press_key(key)
            time.sleep(0.08)
            result = f"Pressed: {key}"
        
        elif name == "scroll_down":
            box = args.get("box")
            if box is not None:
                bbox = parse_box(box)
                cx, cy = box_center(*bbox)
            else:
                cx, cy = 500.0, 500.0
            px, py = norm_to_px(cx, cy, sw, sh)
            move_mouse(px, py)
            time.sleep(0.06)
            scroll_down_action()
            time.sleep(0.08)
            result = "Scrolled down"
        
        else:
            return f"Error: unknown tool '{name}'"
        
    except Exception as e:
        return f"Error executing {name}: {str(e)}"
    
    time.sleep(0.3)
    png, sw, sh = capture_png(cfg["target_w"], cfg["target_h"])
    ctx["screen_dims"] = (sw, sh)
    ctx["turn"] += 1
    screenshot_path = save_screenshot(png, cfg, ctx["turn"])
    ctx["screenshot"] = png
    
    ctx["history"].append({
        "turn": ctx["turn"],
        "tool": name,
        "args": args,
        "justification": justification,
        "result": result,
        "screenshot": screenshot_path
    })
    
    return result


def run_agent(ctx: Dict[str, Any], cfg: Dict[str, Any]) -> str:
    for iteration in range(cfg["max_steps"]):
        history_text = build_history_text(ctx)
        b64 = base64.b64encode(ctx["screenshot"]).decode("ascii")
        
        messages = [
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": [
                {"type": "text", "text": history_text},
                {"type": "text", "text": "**CURRENT SCREEN:**"},
                {"type": "image_url", "image_url": {"url": f"data:image/png;base64,{b64}"}}
            ]}
        ]
        
        resp = post_json({
            "model": cfg["model"],
            "messages": messages,
            "tools": TOOLS,
            "tool_choice": "auto",
            "temperature": cfg["temp"],
            "max_tokens": cfg["max_tok"]
        }, cfg["endpoint"], cfg["timeout"])
        
        msg = resp["choices"][0]["message"]
        
        if not msg.get("tool_calls"):
            content = msg.get("content", "")
            return strip_think(content)
        
        tcs = msg["tool_calls"]
        if len(tcs) > 1:
            print(f"Warning: Agent tried to call {len(tcs)} tools, only executing first")
        
        tc = tcs[0]
        tool_name = tc["function"]["name"]
        
        try:
            tool_args = json.loads(tc["function"]["arguments"])
        except json.JSONDecodeError as e:
            print(f"Error: Invalid JSON in tool arguments: {e}")
            continue
        
        result = execute_tool(tool_name, tool_args, ctx, cfg)
        
        if result == "COMPLETION_SIGNAL":
            return f"Mission accomplished. {tool_args.get('evidence', '')}"
        
        print(f"\nTool Result: {result}\n")
        
        time.sleep(cfg["delay"])
    
    return "Maximum steps reached without completion"

def main() -> None:
    init_dpi()
    task = input("Enter task: ").strip()
    if not task:
        sys.exit("Error: no task provided")
    
    cfg = {
        "endpoint": os.getenv("LMSTUDIO_ENDPOINT", "http://localhost:1234/v1/chat/completions"),
        "model": os.getenv("LMSTUDIO_MODEL", "qwen3-vl-2b-instruct"),
        "timeout": int(os.getenv("LMSTUDIO_TIMEOUT", "240")),
        "temp": float(os.getenv("LMSTUDIO_TEMPERATURE", "0.3")),
        "max_tok": int(os.getenv("LMSTUDIO_MAX_TOKENS", "2048")),
        "target_w": int(os.getenv("AGENT_IMAGE_W", "1536")),
        "target_h": int(os.getenv("AGENT_IMAGE_H", "864")),
        "dump_dir": os.getenv("AGENT_DUMP_DIR", "dumps"),
        "dump_prefix": os.getenv("AGENT_DUMP_PREFIX", "screen_"),
        "max_steps": int(os.getenv("AGENT_MAX_STEPS", "5")),
        "delay": float(os.getenv("AGENT_STEP_DELAY", "0.4")),
    }
    
    print("Capturing initial screenshot...")
    png, sw, sh = capture_png(cfg["target_w"], cfg["target_h"])
    screenshot_path = save_screenshot(png, cfg, 0)
    print(f"Initial screenshot saved: {screenshot_path}\n")
    
    ctx = {
        "task": task,
        "history": [],
        "screenshot": png,
        "screen_dims": (sw, sh),
        "turn": 0
    }
    
    try:
        result = run_agent(ctx, cfg)
        print(f"\n{'='*60}")
        print(f"AGENT FINAL RESPONSE:")
        print(f"{'='*60}")
        print(result)
        print(f"{'='*60}\n")
        print(f"Total turns: {ctx['turn']}")
        print(f"Screenshots saved in: {cfg['dump_dir']}/")
    except Exception as e:
        print(f"\nException: {e}", file=sys.stderr)
        raise

if __name__ == "__main__":
    main()
