"""the frame of a window on Windows. Only the caption is taken away: the window keeps its sizing frame, so Windows
still resizes, snaps and maximizes it like any other, and keeps its taskbar button."""
import ctypes
import tkinter as tk
from ctypes import wintypes

from optibar.gui.view.utils.frame import MOVE, WindowFrame

GWL_STYLE = -16
WS_CAPTION = 0xC00000
SWP_FLAGS = 0x37 # keep the position, size, order and activation; the frame changed
WM_NCLBUTTONDOWN = 0xA1
# the parts of a frame, as WM_NCLBUTTONDOWN names them
HIT = {MOVE: 2, 'w': 10, 'e': 11, 'n': 12, 'nw': 13, 'ne': 14, 's': 15, 'sw': 16, 'se': 17}
DWMWA_BORDER_COLOR, DWMWA_CAPTION_COLOR = 34, 35 # Windows 11; earlier versions refuse them
DWMWA_WINDOW_CORNER_PREFERENCE, DWMWCP_ROUND = 33, 2 # these too


class WindowsFrame(WindowFrame):
    resizable = True

    def __init__(self, window: tk.Tk) -> None:
        super().__init__(window)
        # a library object of its own: the types set here don't change ctypes.windll for others
        user32 = ctypes.WinDLL('user32')
        user32.GetParent.argtypes = [wintypes.HWND]
        user32.GetParent.restype = wintypes.HWND
        user32.GetWindowLongPtrW.argtypes = [wintypes.HWND, ctypes.c_int]
        user32.GetWindowLongPtrW.restype = ctypes.c_ssize_t
        user32.SetWindowLongPtrW.argtypes = [wintypes.HWND, ctypes.c_int, ctypes.c_ssize_t]
        user32.SetWindowLongPtrW.restype = ctypes.c_ssize_t
        user32.SetWindowPos.argtypes = [wintypes.HWND, wintypes.HWND] + [ctypes.c_int] * 4 + [wintypes.UINT]
        user32.PostMessageW.argtypes = [wintypes.HWND, wintypes.UINT, wintypes.WPARAM, wintypes.LPARAM]
        self._user32 = user32

    @property
    def _handle(self) -> int:
        # the window of Windows is the one Tk puts around its own; Tk may replace it, so it is never kept
        return self._user32.GetParent(self.window.winfo_id())

    def remove(self) -> None:
        self.window.update_idletasks() # creates the window, if it isn't yet
        # Windows sends messages to Tk during these calls, and Tk answers them with its events. That is only safe
        # for Python's callbacks while Tk handles an event already, so run it as one
        self.window.after_idle(self._remove)
        self.window.update_idletasks()
        self.window.bind('<Map>', lambda e: self._remove() if e.widget is self.window else None, add='+')

    def _remove(self) -> None:
        handle = self._handle
        style = self._user32.GetWindowLongPtrW(handle, GWL_STYLE)
        if style & WS_CAPTION:
            self._user32.SetWindowLongPtrW(handle, GWL_STYLE, style & ~WS_CAPTION)
            self._user32.SetWindowPos(handle, None, 0, 0, 0, 0, SWP_FLAGS)

    def drag(self, x: int, y: int, action: str) -> None:
        # as if the button was pressed on the title bar of the system. Posted, not sent: Windows then moves the
        # window from the event loop of Tk, not from inside the callback that called this
        self._user32.ReleaseCapture()
        self._user32.PostMessageW(self._handle, WM_NCLBUTTONDOWN, HIT[action], (y & 0xFFFF) << 16 | (x & 0xFFFF))

    def set_color(self, color: str) -> None:
        # the sizing frame shows a line above the content
        red, green, blue = (int(color[i:i + 2], 16) for i in (1, 3, 5))
        value = wintypes.DWORD(blue << 16 | green << 8 | red)
        try:
            for attribute in (DWMWA_CAPTION_COLOR, DWMWA_BORDER_COLOR):
                ctypes.windll.dwmapi.DwmSetWindowAttribute(wintypes.HWND(self._handle), attribute, ctypes.byref(value), ctypes.sizeof(value))
        except (AttributeError, OSError):
            pass

    @property
    def maximized(self) -> bool:
        return self.window.state() == 'zoomed'

    @maximized.setter
    def maximized(self, value: bool) -> None:
        self.window.state('zoomed' if value else 'normal')


def round_window(window: tk.Toplevel) -> bool:
    """rounded corners, a thin border and a shadow for a window without a frame, on Windows 11"""
    try:
        user32 = ctypes.WinDLL('user32')
        user32.GetAncestor.argtypes = [wintypes.HWND, wintypes.UINT]
        user32.GetAncestor.restype = wintypes.HWND
        handle = user32.GetAncestor(window.winfo_id(), 2) # GA_ROOT: the window Tk puts around its own, if any
        value = ctypes.c_int(DWMWCP_ROUND)
        return ctypes.windll.dwmapi.DwmSetWindowAttribute(wintypes.HWND(handle), DWMWA_WINDOW_CORNER_PREFERENCE,
            ctypes.byref(value), ctypes.sizeof(value)) == 0
    except (AttributeError, OSError):
        return False
