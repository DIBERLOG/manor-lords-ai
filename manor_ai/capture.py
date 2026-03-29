from __future__ import annotations

import ctypes

import numpy as np
from mss import mss
from PIL import Image
import pygetwindow as gw

from manor_ai.config import Region


class ScreenCapture:
    def __init__(self, region: Region, window_title: str | None = None) -> None:
        self._region = {
            "left": region.left,
            "top": region.top,
            "width": region.width,
            "height": region.height,
        }
        self._window_title = window_title
        self._sct = mss()

    def grab(self) -> np.ndarray:
        if self._window_title:
            frame = self._grab_window()
            if frame is not None:
                return frame
        raw = self._sct.grab(self._region)
        frame = np.array(raw)
        return frame[:, :, :3]

    def _grab_window(self) -> np.ndarray | None:
        windows = [w for w in gw.getAllWindows() if self._window_title in w.title]
        if not windows:
            return None

        window = windows[0]
        width = window.width
        height = window.height
        if width <= 0 or height <= 0:
            return None

        user32 = ctypes.windll.user32
        gdi32 = ctypes.windll.gdi32
        hwnd = window._hWnd
        pw_renderfullcontent = 0x00000002
        dib_rgb_colors = 0
        bi_rgb = 0
        srccopy = 0x00CC0020

        class BitmapInfoHeader(ctypes.Structure):
            _fields_ = [
                ("biSize", ctypes.c_uint32),
                ("biWidth", ctypes.c_long),
                ("biHeight", ctypes.c_long),
                ("biPlanes", ctypes.c_ushort),
                ("biBitCount", ctypes.c_ushort),
                ("biCompression", ctypes.c_uint32),
                ("biSizeImage", ctypes.c_uint32),
                ("biXPelsPerMeter", ctypes.c_long),
                ("biYPelsPerMeter", ctypes.c_long),
                ("biClrUsed", ctypes.c_uint32),
                ("biClrImportant", ctypes.c_uint32),
            ]

        class BitmapInfo(ctypes.Structure):
            _fields_ = [("bmiHeader", BitmapInfoHeader), ("bmiColors", ctypes.c_uint32 * 3)]

        hwnd_dc = user32.GetWindowDC(hwnd)
        mem_dc = gdi32.CreateCompatibleDC(hwnd_dc)
        bitmap = gdi32.CreateCompatibleBitmap(hwnd_dc, width, height)
        old_bitmap = gdi32.SelectObject(mem_dc, bitmap)
        result = user32.PrintWindow(hwnd, mem_dc, pw_renderfullcontent)
        if result != 1:
            gdi32.BitBlt(mem_dc, 0, 0, width, height, hwnd_dc, 0, 0, srccopy)

        bmi = BitmapInfo()
        bmi.bmiHeader.biSize = ctypes.sizeof(BitmapInfoHeader)
        bmi.bmiHeader.biWidth = width
        bmi.bmiHeader.biHeight = -height
        bmi.bmiHeader.biPlanes = 1
        bmi.bmiHeader.biBitCount = 32
        bmi.bmiHeader.biCompression = bi_rgb

        buffer = ctypes.create_string_buffer(width * height * 4)
        bits = gdi32.GetDIBits(mem_dc, bitmap, 0, height, buffer, ctypes.byref(bmi), dib_rgb_colors)

        gdi32.SelectObject(mem_dc, old_bitmap)
        gdi32.DeleteObject(bitmap)
        gdi32.DeleteDC(mem_dc)
        user32.ReleaseDC(hwnd, hwnd_dc)

        if bits != height:
            return None

        image = Image.frombuffer("RGBA", (width, height), buffer, "raw", "BGRA", 0, 1).convert("RGB")
        frame = np.array(image)
        return frame[:, :, ::-1]
