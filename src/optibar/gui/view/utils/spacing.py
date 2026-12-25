"""the space between and inside the widgets. The text grows with the display scaling, so the space around it has to, too"""
import tkinter as tk
from typing import Tuple, Union

from optibar.gui.view.utils.frame import main_monitor

WINDOW_HEIGHT = 1080 # px the main window needs to show everything, on a display without scaling
_scale = 1.0


def set_space_scale(root: tk.Tk) -> None:
    """call it before any widget is made"""
    global _scale
    # on a low screen the space gives way first, before the settings have to scroll
    fits = 0.88 * main_monitor(root)[3] / WINDOW_HEIGHT
    _scale = max(1.0, min(root.winfo_fpixels('1i') / 96, fits))


def px(*values: float) -> Union[int, Tuple[int, ...]]:
    """distances of a display without scaling, in px of this one: a number for one, a tuple for more"""
    scaled = tuple(round(value * _scale) for value in values)
    return scaled[0] if len(scaled) == 1 else scaled
