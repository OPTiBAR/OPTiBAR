"""the lists that open below a widget: the menus of the title bar and the values of the dropdowns.

Tk draws its own as plain gray boxes with tight rows, which can't be styled much; these are drawn with the
styles of the app (see controls.py).
"""
import os
import sys
import tkinter as tk
from tkinter import font, ttk
from typing import Callable, List, NamedTuple, Optional, Sequence, Tuple

from PIL import ImageTk

from optibar.gui.view.utils.controls import COLORS, POPUP_RADIUS, rounded_box
from optibar.gui.view.utils.frame import round_window
from optibar.gui.view.utils.styles import palette, theme_mode

MOST_ROWS = 10 # more of them scroll
SHADOW = 0.07 # how much the shadow GNOME draws around the lists darkens what is beside their corners
GAP = 2 # px between the widget and its list, without display scaling


class Item(NamedTuple):
    """a row of a list; a separator has no text"""
    text: str
    command: Optional[Callable[[], None]] = None
    shortcut: str = ''
    enabled: bool = True
    checked: Optional[bool] = None # None where it can't be
    chosen: bool = False # the current value of a dropdown


def draw_popup(window: tk.Toplevel, back: tk.Label, area: Tuple[int, int, int, int], radius: int, line: int,
        fill: str, border: str) -> Optional[ImageTk.PhotoImage]:
    """gives a window without a frame, not shown yet, round corners and a border. A window has square corners: where
    the system can't round them, they get the color behind them

    Args:
        back: a label behind the content, for the picture of the border; the caller places it over the whole window
        area: left, top, width and height of the window
    Returns:
        the picture, for the caller to keep, or None if the system draws the border
    """
    window.configure(background=fill)
    if round_window(window):
        back.place_forget()
        return None
    x, y, width, height = area
    corners = [_color_at(window, x + right * (width - 1), y + bottom * (height - 1)) for bottom in (0, 1) for right in (0, 1)]
    if 'GNOME' in os.environ.get('XDG_CURRENT_DESKTOP', ''):
        corners = [_darken(window, color, SHADOW) for color in corners]
    image = ImageTk.PhotoImage(rounded_box((width, height), radius, line, fill, border, corners), master=window)
    back.configure(image=image)
    return image


def _darken(window: tk.Misc, color: str, amount: float) -> str:
    return '#' + ''.join(f'{round(value / 257 * (1 - amount)):02x}' for value in window.winfo_rgb(color))


def _color_at(window: tk.Misc, x: int, y: int) -> str:
    """the background of the app at a point of the screen"""
    # the background of these styles is the color outside of their round corners
    boxes = {'Card.TFrame': 'card', 'StatCard.TFrame': 'stat'}
    widget = window.winfo_containing(x, y)
    while widget is not None:
        kind = widget.winfo_class()
        if kind in ('Frame', 'Canvas', 'Text'):
            return str(widget.cget('background'))
        if kind in ('TFrame', 'TPanedwindow', 'TNotebook'):
            style = str(widget.cget('style')) or kind
            return COLORS[theme_mode()][boxes[style]] if style in boxes else str(ttk.Style(window).lookup(style, 'background'))
        widget = widget.master
    return palette()['window_bg']


class Dropdown(tk.Toplevel):
    """a list below the anchor. It takes the pointer and the keyboard until a row is chosen or it is closed.

    Args:
        width: the least width, px
        first: the row to start from; by default none is highlighted
        neighbors: the widgets beside the anchor with lists of their own, the anchor included
        open_neighbor: opens the list of one of them
        on_close: called once the list is gone
    """
    def __init__(self, anchor: tk.Misc, items: Sequence[Item], width: int = 0, first: Optional[int] = None,
            neighbors: Sequence[tk.Misc] = (), open_neighbor: Optional[Callable[[tk.Misc], None]] = None,
            on_close: Optional[Callable[[], None]] = None):
        tk.Toplevel.__init__(self, anchor, borderwidth=0)
        self.withdraw()
        self.wm_overrideredirect(True)
        self.anchor = anchor
        self.items = list(items)
        self.neighbors = list(neighbors)
        self.open_neighbor = open_neighbor
        self.on_close = on_close
        self._previous_focus = anchor.focus_get()
        self._index = first # the highlighted row
        self._offset = 0 # the first item shown
        self._closed = False
        self._scale = self.winfo_fpixels('1i') / 96

        # widgets
        self._back = tk.Label(self, borderwidth=0, highlightthickness=0) # the border, behind the rows
        self._back.place(x=0, y=0)
        self._frame = ttk.Frame(self, style='Dropdown.TFrame')
        self._frame.pack(fill='both', expand=True, padx=self._px(5), pady=self._px(5))
        self._frame.columnconfigure(0, weight=1)
        self._rows: List[Row] = []
        checks = any(item.checked is not None for item in self.items)
        for i in range(min(len(self.items), MOST_ROWS)):
            if self.items[i].text:
                row = Row(self._frame, checks, self._scale)
                row.grid(row=i, column=0, sticky='ew')
            else: # only menus have them, which don't scroll
                row = None
                line = ttk.Frame(self._frame, style='DropdownLine.TFrame', height=max(1, self._px(1)))
                line.grid(row=i, column=0, sticky='ew', pady=self._px(5), padx=self._px(10))
            self._rows.append(row)
        self._scrollbar = None
        if len(self.items) > MOST_ROWS:
            self._scrollbar = ttk.Scrollbar(self._frame, orient='vertical', style='Dropdown.Vertical.TScrollbar', command=self._scroll_to)
            self._scrollbar.grid(row=0, column=1, rowspan=MOST_ROWS, sticky='ns', padx=(self._px(4), 0))
        # the longest text sets the width, also while it is scrolled away
        longest = max(font.nametofont('SunValleyBodyFont', self).measure(item.text) for item in self.items)
        for row in filter(None, self._rows):
            row.columnconfigure(1, minsize=longest)
        self._show()

        # geometry
        self._place(width)
        self._draw_border()
        self.deiconify()
        self.lift()

        self.bind('<Motion>', self._motion)
        self.bind('<ButtonPress>', self._press)
        self.bind('<ButtonRelease-1>', self._release)
        for sequence, rows in (('<Up>', -1), ('<Down>', 1), ('<Prior>', -MOST_ROWS), ('<Next>', MOST_ROWS)):
            self.bind(sequence, lambda e, rows=rows: self._move(rows))
        self.bind('<Home>', lambda e: self._move(-len(self.items)))
        self.bind('<End>', lambda e: self._move(len(self.items)))
        self.bind('<Left>', lambda e: self._go_to_neighbor(-1))
        self.bind('<Right>', lambda e: self._go_to_neighbor(1))
        for sequence in ('<Return>', '<KP_Enter>', '<space>'):
            self.bind(sequence, lambda e: self._choose(self._index))
        for sequence in ('<Escape>', '<Tab>', '<Alt-Key>', '<F10>'):
            self.bind(sequence, lambda e: self.close() or 'break')
        self.bind('<Key>', self._find)
        self.bind('<MouseWheel>', lambda e: self._scroll_by(-1 if e.delta > 0 else 1))
        self.bind('<Button-4>', lambda e: self._scroll_by(-1))
        self.bind('<Button-5>', lambda e: self._scroll_by(1))
        self.bind('<FocusOut>', lambda e: self.after(50, self._close_without_focus))
        self._grab()

    def _px(self, value: float) -> int:
        return round(value * self._scale)

    def _place(self, width: int) -> None:
        self.update_idletasks()
        anchor, window = self.anchor, self.anchor.winfo_toplevel()
        width, height = max(width, self.winfo_reqwidth()), self.winfo_reqheight()
        below = anchor.winfo_rooty() + anchor.winfo_height() + self._px(GAP)
        above = anchor.winfo_rooty() - height - self._px(GAP)
        # above where there is no space below, preferably within the window
        top, bottom = self.winfo_vrooty(), self.winfo_vrooty() + self.winfo_vrootheight()
        fits_window = below + height <= window.winfo_rooty() + window.winfo_height()
        if (not fits_window and above >= window.winfo_rooty()) or below + height > bottom:
            y = max(top, above)
        else:
            y = below
        left = self.winfo_vrootx()
        x = max(left, min(anchor.winfo_rootx(), left + self.winfo_vrootwidth() - width))
        self._area = (x, y, width, height)
        self.geometry(f'{width}x{height}+{x}+{y}')
        self.update_idletasks()

    def _draw_border(self) -> None:
        colors = COLORS[theme_mode()]
        self._image = draw_popup(self, self._back, self._area, self._px(POPUP_RADIUS), max(1, self._px(1)),
            colors['popup'], colors['popup_border'])

    def _grab(self) -> None:
        self.focus_force()
        try:
            self.grab_set_global() # also tells about clicks on other windows
        except tk.TclError: # not visible yet, or another program holds the pointer
            self.after(20, self._grab_again)

    def _grab_again(self) -> None:
        if not self._closed:
            try:
                self.grab_set_global()
            except tk.TclError:
                self.grab_set()

    # the rows
    def _show(self) -> None:
        shown = len(self._rows)
        for i, row in enumerate(self._rows):
            if row is not None:
                row.show(self.items[self._offset + i], self._offset + i == self._index)
        if self._scrollbar is not None:
            self._scrollbar.set(self._offset / len(self.items), (self._offset + shown) / len(self.items))

    def _highlight(self, index: Optional[int]) -> None:
        if index != self._index:
            self._index = index
            self._show()

    def reveal(self, index: int) -> None:
        """scrolls until the row is shown"""
        shown = len(self._rows)
        self._offset = min(max(self._offset, index - shown + 1), index)
        self._show()

    def _scroll_by(self, rows: int) -> str:
        self._offset = max(0, min(len(self.items) - len(self._rows), self._offset + rows))
        self._show()
        return 'break'

    def _scroll_to(self, action: str, value: str, unit: str = '') -> None:
        if action == 'moveto':
            self._scroll_by(round(float(value) * len(self.items)) - self._offset)
        else:
            self._scroll_by(int(value) * (len(self._rows) if unit == 'pages' else 1))

    def _row_at(self, event) -> Optional[int]:
        """the item under the pointer that can be chosen"""
        for i, row in enumerate(self._rows):
            if row is not None and _over(row, event):
                return self._offset + i if self.items[self._offset + i].enabled else None
        return None

    # the pointer
    def _motion(self, event) -> None:
        for neighbor in self.neighbors:
            if neighbor is not self.anchor and _over(neighbor, event):
                self.close()
                self.open_neighbor(neighbor)
                return
        index = self._row_at(event)
        if index is not None or _over(self, event):
            self._highlight(index)

    def _press(self, event) -> Optional[str]:
        if not _over(self, event): # on its widget, too: a second click closes the list
            self.close()
            return 'break'
        return None

    def _release(self, event) -> None:
        # the button may still be down from the press that opened the list
        if _over(self, event):
            self._choose(self._row_at(event))

    # the keyboard
    def _move(self, rows: int) -> str:
        step = 1 if rows > 0 else -1
        last = len(self.items) - 1
        index = (-1 if step > 0 else last + 1) if self._index is None else self._index
        index = max(0, min(last, index + rows))
        while 0 <= index <= last and not (self.items[index].text and self.items[index].enabled):
            index += step
        if 0 <= index <= last:
            self._index = index
            self.reveal(index)
        return 'break'

    def _find(self, event) -> None:
        """goes to the next row that starts with the typed character"""
        if not event.char or not event.char.isprintable():
            return
        start = -1 if self._index is None else self._index
        count = len(self.items)
        for index in ((start + i) % count for i in range(1, count + 1)):
            item = self.items[index]
            if item.enabled and item.text.lower().startswith(event.char.lower()):
                self._index = index
                self.reveal(index)
                return

    def _go_to_neighbor(self, step: int) -> str:
        if self.neighbors:
            neighbor = self.neighbors[(self.neighbors.index(self.anchor) + step) % len(self.neighbors)]
            self.close()
            self.open_neighbor(neighbor)
        return 'break'

    # closing
    def _choose(self, index: Optional[int]) -> str:
        if index is not None:
            command = self.items[index].command
            root = self.nametowidget('.')
            self.close()
            if command is not None:
                root.after_idle(command)
        return 'break'

    def _close_without_focus(self) -> None:
        if not self._closed and self.focus_get() is None: # another program has it
            self.close()

    def close(self) -> None:
        if self._closed:
            return
        self._closed = True
        self.grab_release()
        if self._previous_focus is not None and self._previous_focus.winfo_exists():
            self._previous_focus.focus_set()
        self.destroy()
        if self.on_close is not None:
            self.on_close()


class Row(ttk.Frame):
    """a check mark where the list has them, a text and a shortcut"""
    def __init__(self, parent, checks: bool, scale: float):
        ttk.Frame.__init__(self, parent, style='DropdownRow.TFrame', padding=(round(10 * scale), round(6 * scale)))
        self.check = ttk.Label(self, style='DropdownCheck.TLabel')
        self.text = ttk.Label(self, style='DropdownText.TLabel')
        self.shortcut = ttk.Label(self, style='DropdownShortcut.TLabel')
        if checks:
            self.check.grid(row=0, column=0, padx=(0, round(8 * scale)))
        self.text.grid(row=0, column=1, sticky='w')
        self.columnconfigure(1, weight=1)
        self._space = round(32 * scale)

    def show(self, item: Item, highlighted: bool) -> None:
        self.text.configure(text=item.text)
        if item.shortcut:
            self.shortcut.configure(text=item.shortcut)
            self.shortcut.grid(row=0, column=2, sticky='e', padx=(self._space, 0))
        states = ['active' if highlighted else '!active', '!disabled' if item.enabled else 'disabled',
            'selected' if item.checked or item.chosen else '!selected']
        for widget in (self, self.check, self.text, self.shortcut):
            widget.state(states)
        if item.checked:
            self.text.state(['!selected']) # the mark tells it


def _over(widget: tk.Misc, event) -> bool:
    return 0 <= event.x_root - widget.winfo_rootx() < widget.winfo_width() and 0 <= event.y_root - widget.winfo_rooty() < widget.winfo_height()


class MenuButton(ttk.Menubutton):
    """a title in the menu bar. The items of the tk.Menu are shown in a Dropdown"""
    def __init__(self, parent, text: str, items: tk.Menu, titles: List['MenuButton']):
        """titles: all the titles of the menu bar; the button adds itself"""
        ttk.Menubutton.__init__(self, parent, text=text, style='TitleBar.TMenubutton', takefocus=False)
        self.items = items
        self.titles = titles
        titles.append(self)
        self.dropdown: Optional[Dropdown] = None
        self.bind('<ButtonPress-1>', lambda e: self.open() or 'break')
        self.bind('<ButtonRelease-1>', lambda e: 'break')
        self.bind('<B1-Motion>', lambda e: 'break')
        self.bind('<<Invoke>>', lambda e: self.open(keyboard=True) or 'break')

    def open(self, keyboard: bool = False) -> None:
        if self.dropdown is not None:
            return
        self.state(['pressed'])
        self.dropdown = Dropdown(self, menu_items(self.items), first=0 if keyboard else None, neighbors=self.titles,
            open_neighbor=lambda title: title.open(), on_close=self._closed)

    def _closed(self) -> None:
        self.dropdown = None
        self.state(['!pressed', '!active'])


def menu_items(menu: tk.Menu) -> List[Item]:
    last = menu.index('end')
    items = []
    for i in range(0 if last is None else last + 1):
        kind = menu.type(i)
        if kind == 'separator':
            items.append(Item(''))
            continue
        checked = None
        if kind == 'checkbutton':
            checked = str(menu.getvar(str(menu.entrycget(i, 'variable')))) == str(menu.entrycget(i, 'onvalue'))
        items.append(Item(menu.entrycget(i, 'label'), lambda i=i: menu.invoke(i), menu.entrycget(i, 'accelerator'),
            str(menu.entrycget(i, 'state')) != 'disabled', checked))
    return items


def use_dropdowns(root: tk.Tk) -> None:
    """every ttk.Combobox shows its values in a Dropdown"""
    if sys.platform == 'darwin': # the lists of macOS fit its other apps
        return
    root.tk.call('info', 'body', 'ttk::combobox::Post') # fails if a later Tk names it differently
    command = root.register(lambda name: _open_values(root.nametowidget(name)))
    # at the top level: names are looked up in the namespace of ttk otherwise
    root.tk.eval(f'proc ttk::combobox::Post {{cb}} {{uplevel #0 [list {command} $cb]}}')


def _open_values(combo: ttk.Combobox) -> None:
    if combo.instate(['disabled']) or combo.instate(['pressed']):
        return
    if str(combo.cget('postcommand')):
        combo.tk.eval(str(combo.cget('postcommand')))
    values = [str(value) for value in combo.tk.splitlist(combo.cget('values'))]
    if not values:
        return
    current = combo.current()

    def choose(index: int) -> None:
        combo.tk.call('ttk::combobox::SelectEntry', combo, index) # sends <<ComboboxSelected>>

    combo.state(['pressed'])
    items = [Item(value, lambda i=i: choose(i), chosen=i == current) for i, value in enumerate(values)]
    dropdown = Dropdown(combo, items, combo.winfo_width(), current if current >= 0 else None,
        on_close=lambda: combo.state(['!pressed']))
    if current >= 0:
        dropdown.reveal(current)
