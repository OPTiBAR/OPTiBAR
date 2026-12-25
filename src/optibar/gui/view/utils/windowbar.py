"""the title bar the app draws for its windows, so they all look alike whatever the system draws"""
import sys
import tkinter as tk
from tkinter import font, ttk
from typing import Callable, Optional, Sequence

from optibar.gui.view.utils.frame import MOVE, WindowFrame, window_frame
from optibar.gui.view.utils.styles import palette

DRAG_START = 4 # px the pointer moves before a press on the title bar drags the window
STATE_DELAY = 150 # ms
CURSORS = {'n': 'top_side', 's': 'bottom_side', 'w': 'left_side', 'e': 'right_side', 'nw': 'top_left_corner',
    'ne': 'top_right_corner', 'sw': 'bottom_left_corner', 'se': 'bottom_right_corner'}


class WindowBar(ttk.Frame):
    """the title bar of a window without the system's one: the title in the middle and the window buttons

    Where the system's frame doesn't keep edges to resize the window from, they are a margin of the window around
    its content.

    Args:
        buttons: which window buttons to show, of 'minimize', 'maximize' and 'close'
        close: called by the close button; destroys the window by default
    """
    def __init__(self, window: tk.Misc, frame: WindowFrame, title: str = '',
            buttons: Sequence[str] = ('minimize', 'maximize', 'close'), close: Optional[Callable[[], None]] = None):
        ttk.Frame.__init__(self, window, style='App.TFrame')
        self.window = window
        self.frame = frame
        self._unit = font.nametofont('SunValleyBodyFont', self).metrics('linespace') # follows the display scaling
        self._pressed = None

        # widgets
        self.name_label = ttk.Label(self, text=title, style='Brand.TLabel', font='SunValleyBodyStrongFont')
        self.left = ttk.Frame(self, style='App.TFrame')
        right = ttk.Frame(self, style='App.TFrame')
        commands = {'minimize': window.iconify, 'maximize': self.toggle_maximized, 'close': close or window.destroy}
        self.buttons = {kind: WindowButton(right, kind, self._unit, commands[kind]) for kind in buttons}
        for i, button in enumerate(self.buttons.values()):
            button.grid(row=0, column=i)

        # geometry: the name in the middle of the window, whatever the width of the sides
        self.left.grid(row=0, column=0, sticky='w')
        right.grid(row=0, column=2, sticky='e')
        self.name_label.grid(row=0, column=1)
        self.columnconfigure((0, 2), weight=1, uniform='side')

        for widget in (self, self.left, self.name_label):
            widget.bind('<ButtonPress-1>', self._press)
            widget.bind('<B1-Motion>', self._drag)
            widget.bind('<Double-Button-1>', self._double_click)
        if not frame.resizable:
            window.bind('<Motion>', self._show_edge, add='+')
            window.bind('<Leave>', self._leave_edge, add='+')
            window.bind('<ButtonPress-1>', self._press_edge, add='+')
        window.bind('<Configure>', self._resized, add='+')
        self.bind('<<ThemeChanged>>', lambda e: self.after_idle(self._show_colors))
        self.bind('<Destroy>', lambda e: frame.close() if e.widget is self else None)
        self._maximized = None
        self._check = None
        self._show_maximized()
        self._show_colors()

    def _show_colors(self) -> None:
        colors = palette()
        self.window.configure(background=colors['window_bg'], highlightbackground=colors['border'], highlightcolor=colors['border'])
        self.frame.set_color(colors['window_bg'])
        for button in self.buttons.values():
            button.draw()

    # the window
    def toggle_maximized(self) -> None:
        self.frame.maximized = not self.frame.maximized

    def _resized(self, event) -> None:
        # the desktop tells that the window is maximized or restored only after its new size
        if event.widget is self.window:
            if self._check is not None:
                self.after_cancel(self._check)
            self._check = self.after(STATE_DELAY, self._show_maximized)

    def _show_maximized(self) -> None:
        """a maximized window has no edges, and its button restores it"""
        self._check = None
        maximized = self.frame.maximized
        if maximized != self._maximized:
            self._maximized = maximized
            has_edges = not maximized and not self.frame.resizable
            edge = max(5, self._unit // 5) if has_edges else 0
            self.window.configure(padx=edge, pady=edge, highlightthickness=1 if has_edges else 0)
            if 'maximize' in self.buttons:
                self.buttons['maximize'].show('restore' if maximized else 'maximize')

    # moving
    def _press(self, event) -> None:
        self._pressed = (event.x_root, event.y_root)

    def _drag(self, event) -> None:
        if self._pressed is None:
            return
        x, y = self._pressed
        if max(abs(event.x_root - x), abs(event.y_root - y)) >= DRAG_START:
            self._pressed = None
            self.frame.drag(x, y, MOVE)

    def _double_click(self, event) -> None:
        self._pressed = None
        if 'maximize' in self.buttons:
            self.toggle_maximized()

    # resizing
    def _edge(self, event) -> str:
        """the edge or corner under the pointer, '' over the content"""
        if event.widget is not self.window or self._maximized:
            return ''
        corner = self._unit # the corners reach further along the edges, they are hard to hit otherwise
        edge = int(str(self.window.cget('padx'))) + 1
        width, height = self.window.winfo_width(), self.window.winfo_height()
        if min(event.x, event.y, width - 1 - event.x, height - 1 - event.y) >= edge:
            return ''
        vertical = 'n' if event.y < corner else 's' if event.y >= height - corner else ''
        horizontal = 'w' if event.x < corner else 'e' if event.x >= width - corner else ''
        return vertical + horizontal

    def _show_edge(self, event) -> None:
        if event.widget is self.window:
            self.window.configure(cursor=CURSORS.get(self._edge(event), ''))

    def _leave_edge(self, event) -> None:
        # the content would take over the cursor of the edge
        if event.widget is self.window:
            self.window.configure(cursor='')

    def _press_edge(self, event) -> None:
        edge = self._edge(event)
        if edge:
            self.frame.drag(event.x_root, event.y_root, edge)


class WindowButton(tk.Canvas):
    """minimize, maximize, restore or close, drawn as lines"""
    def __init__(self, parent, kind: str, unit: int, command):
        self._size = (round(unit * 1.9), round(unit * 1.6))
        tk.Canvas.__init__(self, parent, width=self._size[0], height=self._size[1], highlightthickness=0, borderwidth=0)
        self.kind = kind
        self.command = command
        self._unit = unit
        self._hover = False
        self.bind('<Enter>', lambda e: self._set_hover(True))
        self.bind('<Leave>', lambda e: self._set_hover(False))
        self.bind('<ButtonRelease-1>', self._release)

    def _release(self, event) -> None:
        # as for any button, moving away before the release cancels the click
        if 0 <= event.x < self.winfo_width() and 0 <= event.y < self.winfo_height():
            self.command()

    def _set_hover(self, hover: bool) -> None:
        self._hover = hover
        self.draw()

    def show(self, kind: str) -> None:
        self.kind = kind
        self.draw()

    def draw(self) -> None:
        colors = palette()
        closing = self._hover and self.kind == 'close'
        self.configure(background='#c42b1c' if closing else colors['border'] if self._hover else colors['window_bg'])
        line = {'fill': '#ffffff' if closing else colors['text_fg'], 'width': max(1, self._unit // 16)}
        x, y = self._size[0] // 2, self._size[1] // 2
        r = max(4, round(self._unit * 0.19))
        self.delete('all')
        if self.kind == 'minimize':
            self.create_line(x - r, y, x + r + 1, y, **line)
        elif self.kind == 'close':
            self.create_line(x - r, y - r, x + r + 1, y + r + 1, **line)
            self.create_line(x - r, y + r, x + r + 1, y - r - 1, **line)
        elif self.kind == 'maximize':
            self.create_line(x - r, y - r, x + r, y - r, x + r, y + r, x - r, y + r, x - r, y - r, **line)
        else: # restore: a window in front of another
            d = max(2, r // 2)
            self.create_line(x - r, y - r + d, x + r - d, y - r + d, x + r - d, y + r, x - r, y + r, x - r, y - r + d, **line)
            self.create_line(x - r + d, y - r, x + r, y - r, x + r, y + r - d, **line)


def add_window_bar(window: tk.Toplevel, title: str, **options) -> Optional[WindowBar]:
    """hides the title bar of the system on a new window and returns the app's one, for the caller to place at the
    top; None where the app keeps the system's. On Linux the window stays hidden until show_over()"""
    window.title(title) # the system still shows it, in the dock and when switching windows
    if sys.platform != 'win32':
        window.withdraw() # it would show up with the title bar of the system first
    frame = window_frame(window)
    if frame is None:
        return None
    frame.remove()
    return WindowBar(window, frame, title, **options)


def show_over(window: tk.Toplevel, root: tk.Misc) -> None:
    """shows the window over the middle of the main one"""
    window.update_idletasks() # its size
    x = root.winfo_rootx() + (root.winfo_width() - window.winfo_reqwidth()) // 2
    y = root.winfo_rooty() + (root.winfo_height() - window.winfo_reqheight()) // 3
    window.geometry(f'+{max(x, 0)}+{max(y, 0)}')
    window.deiconify()
