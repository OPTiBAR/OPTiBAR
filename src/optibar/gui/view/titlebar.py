import tkinter as tk
from tkinter import font, ttk

from PIL import Image, ImageTk

from optibar.gui.view.menu.menu import MenuBar
from optibar.gui.view.utils.frame import MOVE, WindowFrame
from optibar.gui.view.utils.styles import palette, themed_image

DRAG_START = 4 # px the pointer moves before a press on the title bar drags the window
STATE_DELAY = 150 # ms
CURSORS = {'n': 'top_side', 's': 'bottom_side', 'w': 'left_side', 'e': 'right_side', 'nw': 'top_left_corner',
    'ne': 'top_right_corner', 'sw': 'bottom_left_corner', 'se': 'bottom_right_corner'}


class TitleBar(ttk.Frame):
    """the title bar of the main window where the app draws its own: the menus, the name as the logo writes it,
    and the window buttons. The system's title bar can only show plain text.

    Where the system's frame doesn't keep edges to resize the window from, they are a margin of the root around
    its content.
    """
    def __init__(self, root: tk.Tk, menu: MenuBar, frame: WindowFrame):
        ttk.Frame.__init__(self, root, style='App.TFrame')
        self.root = root
        self.frame = frame
        self.menus = (menu.file, menu.view, menu.help)
        self._unit = font.nametofont('SunValleyBodyFont', self).metrics('linespace') # follows the display scaling
        self._pressed = None

        # widgets
        self.name_label = ttk.Label(self, text='OPTiBAR', style='Brand.TLabel') # the image replaces the text
        menus = ttk.Frame(self, style='App.TFrame')
        for i, (label, items) in enumerate((('File', menu.file), ('View', menu.view), ('Help', menu.help))):
            button = ttk.Menubutton(menus, text=label, menu=items, style='TitleBar.TMenubutton', takefocus=False)
            button.grid(row=0, column=i)
            # as in a menu bar: Alt and the first letter open the menu
            root.bind(f'<Alt-{label[0].lower()}>', lambda e, button=button: button.event_generate('<<Invoke>>'))
        buttons = ttk.Frame(self, style='App.TFrame')
        self.minimize_button = WindowButton(buttons, 'minimize', self._unit, root.iconify)
        self.maximize_button = WindowButton(buttons, 'maximize', self._unit, self.toggle_maximized)
        self.close_button = WindowButton(buttons, 'close', self._unit, self._close)
        for i, button in enumerate((self.minimize_button, self.maximize_button, self.close_button)):
            button.grid(row=0, column=i)

        # geometry: the name in the middle of the window, whatever the width of the sides
        menus.grid(row=0, column=0, sticky='w')
        buttons.grid(row=0, column=2, sticky='e')
        self.name_label.grid(row=0, column=1)
        self.columnconfigure((0, 2), weight=1, uniform='side')

        for widget in (self, menus, self.name_label):
            widget.bind('<ButtonPress-1>', self._press)
            widget.bind('<B1-Motion>', self._drag)
            widget.bind('<Double-Button-1>', self._double_click)
        if not frame.resizable:
            root.bind('<Motion>', self._show_edge, add='+')
            root.bind('<Leave>', self._leave_edge, add='+')
            root.bind('<ButtonPress-1>', self._press_edge, add='+')
        root.bind('<Configure>', self._resized, add='+')
        root.bind('<<ThemeChanged>>', lambda e: self.after_idle(self._show_colors), add='+')
        self.bind('<Destroy>', lambda e: frame.close() if e.widget is self else None)
        self._maximized = None
        self._check = None
        self._show_maximized()
        self._show_colors()

    def _show_colors(self) -> None:
        # black would vanish on the dark theme, the name has a light version
        name = Image.open(themed_image('name')).convert('RGBA')
        height = round(self._unit * 0.62)
        name = name.resize((round(name.width * height / name.height), height), Image.LANCZOS)
        self._name_image = ImageTk.PhotoImage(name, master=self)
        self.name_label.configure(image=self._name_image)
        colors = palette()
        self.root.configure(background=colors['window_bg'], highlightbackground=colors['border'], highlightcolor=colors['border'])
        self.frame.set_color(colors['window_bg'])
        for menu in self.menus:
            menu.configure(relief='flat', borderwidth=1, activeborderwidth=self._unit // 4, background=colors['card_bg'],
                foreground=colors['text_fg'], activebackground=colors['border'], activeforeground=colors['text_fg'])
        for button in (self.minimize_button, self.maximize_button, self.close_button):
            button.draw()

    # the window
    def _close(self) -> None:
        self.root.destroy()

    def toggle_maximized(self) -> None:
        self.frame.maximized = not self.frame.maximized

    def _resized(self, event) -> None:
        # the desktop tells that the window is maximized or restored only after its new size
        if event.widget is self.root:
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
            self.root.configure(padx=edge, pady=edge, highlightthickness=1 if has_edges else 0)
            self.maximize_button.show('restore' if maximized else 'maximize')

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
        self.toggle_maximized()

    # resizing
    def _edge(self, event) -> str:
        """the edge or corner under the pointer, '' over the content"""
        if event.widget is not self.root or self._maximized:
            return ''
        corner = self._unit # the corners reach further along the edges, they are hard to hit otherwise
        edge = int(str(self.root.cget('padx'))) + 1
        width, height = self.root.winfo_width(), self.root.winfo_height()
        if min(event.x, event.y, width - 1 - event.x, height - 1 - event.y) >= edge:
            return ''
        vertical = 'n' if event.y < corner else 's' if event.y >= height - corner else ''
        horizontal = 'w' if event.x < corner else 'e' if event.x >= width - corner else ''
        return vertical + horizontal

    def _show_edge(self, event) -> None:
        if event.widget is self.root:
            self.root.configure(cursor=CURSORS.get(self._edge(event), ''))

    def _leave_edge(self, event) -> None:
        # the content would take over the cursor of the edge
        if event.widget is self.root:
            self.root.configure(cursor='')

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
