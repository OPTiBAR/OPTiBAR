"""short messages in a dialog that looks like the app; the ones of tkinter look like the system, or like old Tk on Linux"""
import tkinter as tk
from tkinter import ttk
from typing import Optional

from PIL import Image, ImageDraw, ImageTk

from optibar.gui.view.utils.common import Popup
from optibar.gui.view.utils.controls import SMOOTH
from optibar.gui.view.utils.styles import palette

WIDTH = 420 # px the text wraps at, on a display without scaling
SIGN_SIZE = 28


class Message(Popup):
    def __init__(self, root: tk.Misc, title: str, message: str, kind: str) -> None:
        Popup.__init__(self, root, title)
        main = self.main
        scale = main.winfo_fpixels('1i') / 96
        def px(value: float) -> int:
            return round(value * scale)

        self._sign = ImageTk.PhotoImage(_sign(kind, px(SIGN_SIZE)), master=main)
        sign = ttk.Label(main, image=self._sign)
        text = ttk.Label(main, text=message, justify='left', wraplength=px(WIDTH))
        ok_button = ttk.Button(main, text='OK', style='Accent.TButton', command=self.close)

        sign.grid(row=0, column=0, sticky='n', padx=(0, px(14)))
        text.grid(row=0, column=1, sticky='w')
        ok_button.grid(row=1, column=0, columnspan=2, sticky='e', pady=(px(20), 0))
        main.columnconfigure(1, weight=1)
        main.rowconfigure(0, weight=1)
        self.bind('<Return>', lambda e: self.close())
        self.show()
        ok_button.focus_set()


def _sign(kind: str, size: int) -> Image.Image:
    """an i in a circle, or upside down as an exclamation mark for an error"""
    side = size * SMOOTH
    colors = palette()
    picture = Image.new('RGBA', (side, side))
    draw = ImageDraw.Draw(picture)
    draw.ellipse((0, 0, side - 1, side - 1), colors['error' if kind == 'error' else 'link'])
    middle, half = side / 2, side * 0.055
    for top, bottom in ((0.22, 0.33), (0.42, 0.78)):
        draw.rounded_rectangle((middle - half, top * side, middle + half, bottom * side), half, colors['card_bg'])
    if kind == 'error':
        picture = picture.rotate(180)
    return picture.resize((size, size), Image.Resampling.BOX)


def _show(kind: str, title: str, message: str, parent: Optional[tk.Misc]) -> None:
    root = (parent or tk._get_default_root()).winfo_toplevel()
    dialog = Message(root, title, message, kind)
    root.wait_window(dialog.window)


def showinfo(title: str, message: str, parent: Optional[tk.Misc] = None) -> None:
    """shows the message and waits until it is closed"""
    _show('info', title, message, parent)


def showerror(title: str, message: str, parent: Optional[tk.Misc] = None) -> None:
    """shows the error and waits until it is closed"""
    _show('error', title, message, parent)
