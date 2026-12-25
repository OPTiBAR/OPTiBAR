"""the frame of a window on Linux.

Tk's windows are X11 windows, on Wayland too. The requests go over a connection of their own, as Tk doesn't
give access to its connection.
"""
import ctypes
import ctypes.util
import tkinter as tk
from typing import Optional, Tuple

from optibar.gui.view.utils.frame import EDGES, MOVE, WindowFrame

# the actions of _NET_WM_MOVERESIZE
ACTIONS = {**{edge: i for i, edge in enumerate(EDGES)}, MOVE: 8}

_CLIENT_MESSAGE = 33
_SUBSTRUCTURE_MASKS = (1 << 19) | (1 << 20) # notify and redirect: messages to the window manager


class _ClientMessage(ctypes.Structure):
    _fields_ = [('type', ctypes.c_int), ('serial', ctypes.c_ulong), ('send_event', ctypes.c_int),
        ('display', ctypes.c_void_p), ('window', ctypes.c_ulong), ('message_type', ctypes.c_ulong),
        ('format', ctypes.c_int), ('data', ctypes.c_long * 5)]


class _Event(ctypes.Union):
    _fields_ = [('client', _ClientMessage), ('pad', ctypes.c_long * 24)]


class LinuxFrame(WindowFrame):
    def __init__(self, window: tk.Tk, x11: ctypes.CDLL, display: int) -> None:
        super().__init__(window)
        self._x11 = x11
        self._display = display
        window.update_idletasks() # creates the window, if it isn't yet
        # the window the desktop knows is the parent Tk puts around its own
        root, parent, children, count = ctypes.c_ulong(), ctypes.c_ulong(), ctypes.POINTER(ctypes.c_ulong)(), ctypes.c_uint()
        x11.XQueryTree(display, window.winfo_id(), ctypes.byref(root), ctypes.byref(parent), ctypes.byref(children), ctypes.byref(count))
        if children:
            x11.XFree(children)
        self._root = root.value
        self._wrapper = parent.value

    def _atom(self, name: str) -> int:
        return self._x11.XInternAtom(self._display, name.encode(), 0)

    def remove(self) -> None:
        """hides the title bar and the borders of the desktop; call it before the window is shown"""
        atom = self._atom('_MOTIF_WM_HINTS')
        hints = (ctypes.c_long * 5)(2, 0, 0, 0, 0) # only the decorations are set: none
        self._x11.XChangeProperty(self._display, self._wrapper, atom, atom, 32, 0, hints, 5)
        self._x11.XFlush(self._display)

    def close(self) -> None:
        self._x11.XCloseDisplay(self._display)


class WaylandFrame(LinuxFrame):
    """the desktop moves and resizes the window, so it snaps to the sides of the screen like any other"""
    def drag(self, x: int, y: int, action: str) -> None:
        event = _Event()
        event.client = _ClientMessage(type=_CLIENT_MESSAGE, send_event=1, window=self._wrapper,
            message_type=self._atom('_NET_WM_MOVERESIZE'), format=32, data=(ctypes.c_long * 5)(x, y, ACTIONS[action], 1, 1))
        self._x11.XSendEvent(self._display, self._root, 0, _SUBSTRUCTURE_MASKS, ctypes.byref(event))
        self._x11.XFlush(self._display)


class X11Frame(LinuxFrame):
    """in an X11 session Tk holds the pointer while a button is down, and the desktop can't take over: the app
    moves and resizes the window itself"""
    def __init__(self, window: tk.Tk, x11: ctypes.CDLL, display: int) -> None:
        super().__init__(window, x11, display)
        self._start = None
        window.bind('<B1-Motion>', self._follow, add='+')
        window.bind('<ButtonRelease-1>', self._stop, add='+')

    def drag(self, x: int, y: int, action: str) -> None:
        if not self.maximized:
            window = self.window
            self._start = (x, y, action, window.winfo_x(), window.winfo_y(), window.winfo_width(), window.winfo_height())

    def _follow(self, event) -> None:
        if self._start is None:
            return
        x, y, action, left, top, width, height = self._start
        dx, dy = event.x_root - x, event.y_root - y
        if action == MOVE:
            self.window.geometry(f'+{left + dx}+{top + dy}')
            return
        least_width, least_height = self.window.minsize()
        new_width = max(least_width, width + (dx if 'e' in action else -dx if 'w' in action else 0))
        new_height = max(least_height, height + (dy if 's' in action else -dy if 'n' in action else 0))
        # the opposite edge stays in place
        if 'w' in action:
            left += width - new_width
        if 'n' in action:
            top += height - new_height
        self.window.geometry(f'{new_width}x{new_height}+{left}+{top}')

    def _stop(self, event) -> None:
        self._start = None


def load_x11() -> Optional[ctypes.CDLL]:
    """the X11 library, or None without one"""
    try:
        x11 = ctypes.CDLL(ctypes.util.find_library('X11') or 'libX11.so.6')
    except OSError:
        return None
    pointer, number = ctypes.c_void_p, ctypes.c_ulong
    x11.XOpenDisplay.restype = pointer
    x11.XOpenDisplay.argtypes = [ctypes.c_char_p]
    x11.XInternAtom.restype = number
    x11.XInternAtom.argtypes = [pointer, ctypes.c_char_p, ctypes.c_int]
    x11.XQueryTree.argtypes = [pointer, number] + [pointer] * 4
    x11.XChangeProperty.argtypes = [pointer, number, number, number, ctypes.c_int, ctypes.c_int, pointer, ctypes.c_int]
    x11.XSendEvent.argtypes = [pointer, number, ctypes.c_int, ctypes.c_long, pointer]
    for name in ('XFree', 'XFlush', 'XCloseDisplay'):
        getattr(x11, name).argtypes = [pointer]
    return x11


class _Monitor(ctypes.Structure):
    _fields_ = [('number', ctypes.c_int), ('x', ctypes.c_short), ('y', ctypes.c_short), ('width', ctypes.c_short), ('height', ctypes.c_short)]


def main_monitor(window: tk.Misc) -> Optional[Tuple[int, int, int, int]]:
    """the left, top, width and height of the main monitor, or None if the system doesn't tell"""
    x11 = load_x11()
    try:
        xinerama = ctypes.CDLL(ctypes.util.find_library('Xinerama') or 'libXinerama.so.1')
    except OSError:
        return None
    display = x11 and x11.XOpenDisplay(window.winfo_screen().encode())
    if not display:
        return None
    xinerama.XineramaQueryScreens.argtypes = [ctypes.c_void_p, ctypes.POINTER(ctypes.c_int)]
    xinerama.XineramaQueryScreens.restype = ctypes.POINTER(_Monitor)
    count = ctypes.c_int()
    monitors = xinerama.XineramaQueryScreens(display, ctypes.byref(count))
    area = None
    if monitors:
        if count.value:
            first = monitors[0] # the main one comes first
            area = (first.x, first.y, first.width, first.height)
        x11.XFree(monitors)
    x11.XCloseDisplay(display)
    return area
