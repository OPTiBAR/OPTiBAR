"""the frame of a window: its title bar and borders. The app draws the title bar of its main window, and asks the
system for the rest here: to leave out its own, and to move and resize the window with the pointer."""
import os
import sys
import tkinter as tk
from typing import Optional, Tuple

MOVE = 'move'
EDGES = ('nw', 'n', 'ne', 'e', 'se', 's', 'sw', 'w') # to resize from


class WindowFrame:
    """what the title bar of the app needs from the system; a subclass for each"""
    resizable = False # whether the system keeps edges to resize the window from; the app has them otherwise

    def __init__(self, window: tk.Tk) -> None:
        self.window = window

    def remove(self) -> None:
        """hides the title bar of the system"""
        raise NotImplementedError

    def drag(self, x: int, y: int, action: str) -> None:
        """moves or resizes the window with the pointer, until the button is released

        Args:
            x, y: where the button was pressed, on the screen
            action: MOVE, or the edge or corner to resize from, one of EDGES
        """
        raise NotImplementedError

    def set_color(self, color: str) -> None:
        """the color of what stays of the system's frame"""

    @property
    def maximized(self) -> bool:
        return bool(self.window.attributes('-zoomed'))

    @maximized.setter
    def maximized(self, value: bool) -> None:
        self.window.attributes('-zoomed', value)

    def close(self) -> None:
        """called when the window is gone"""


def window_frame(window: tk.Tk) -> Optional[WindowFrame]:
    """the frame of the window, or None where the app has to keep the title bar of the system, as on macOS"""
    if sys.platform == 'win32':
        from optibar.gui.view.utils.win32 import WindowsFrame
        return WindowsFrame(window)
    if sys.platform.startswith('linux'):
        from optibar.gui.view.utils.x11 import WaylandFrame, X11Frame, load_x11
        x11 = load_x11()
        display = x11 and x11.XOpenDisplay(window.winfo_screen().encode())
        if display:
            return (WaylandFrame if os.environ.get('WAYLAND_DISPLAY') else X11Frame)(window, x11, display)
    return None


def round_window(window: tk.Toplevel) -> bool:
    """lets the system round the corners of a window without a frame, and draw its border; False where it can't"""
    if sys.platform == 'win32':
        from optibar.gui.view.utils import win32
        return win32.round_window(window)
    return False


def main_monitor(window: tk.Misc) -> Tuple[int, int, int, int]:
    """the left, top, width and height of the main monitor. For Tk, all the monitors are one screen on Linux"""
    if sys.platform.startswith('linux'):
        from optibar.gui.view.utils import x11
        area = x11.main_monitor(window)
        if area is not None:
            return area
    return 0, 0, window.winfo_screenwidth(), window.winfo_screenheight()
