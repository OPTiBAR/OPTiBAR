import sys
import tkinter as tk
from tkinter import ttk
from typing import Optional

from optibar.gui.view.body.status import StatusBar
from optibar.gui.view.body.upload import FileBar
from optibar.gui.view.body.calculation.notebook import SettingsPane
from optibar.gui.view.body.results import ResultsPane
from optibar.gui.view.menu.menu import MenuBar
from optibar.gui.view.utils.styles import enable_dpi_awareness, set_theme, system_theme
from optibar.gui.setting import IMAGES_PATH

GAP = 12 # px between the cards, and around them


class Root(tk.Tk):
    """one window: the app and the input file across the top, then two cards, the settings on the left
    and the results on the right, and the status bar at the bottom

    Args:
        theme: 'light' or 'dark'; by default the one Windows uses for apps
    """
    def __init__(self, theme: Optional[str] = None):
        enable_dpi_awareness()
        tk.Tk.__init__(self)
        theme = theme or system_theme()
        set_theme(self, theme)

        # title and icon
        self.option_add('*tearOff', False)
        self.title("OPTiBAR")
        self.iconphoto(True, tk.PhotoImage(file=IMAGES_PATH.joinpath('logo.png')))

        # widgets
        self.menu = MenuBar(self)
        self.menu.view.dark_var.set(theme == 'dark')
        self.status_bar = StatusBar(self)
        self.file_bar = FileBar(self, self.status_bar)
        body = ttk.Frame(self, style='App.TFrame', padding=(GAP, GAP, GAP, GAP))
        self.panes = ttk.PanedWindow(body, orient=tk.HORIZONTAL)
        self.settings = SettingsPane(self.panes, self.status_bar)
        self.results = ResultsPane(self.panes)
        self.panes.add(self.settings, weight=0)
        self.panes.add(self.results, weight=1)

        # geometry
        self.file_bar.grid(row=0, column=0, sticky='ew')
        body.grid(row=1, column=0, sticky='ewns')
        self.status_bar.grid(row=2, column=0, sticky='ew')
        self.panes.grid(row=0, column=0, sticky='ewns')
        body.columnconfigure(0, weight=1)
        body.rowconfigure(0, weight=1)
        self.columnconfigure(0, weight=1)
        self.rowconfigure(1, weight=1)
        self._set_size()

    def _set_size(self):
        """opens at a size that fits both panes, centered and within the screen"""
        # a window already on the screen may keep the size it was first shown with: on Linux, the window
        # manager's answer to that size can arrive after the new one is set
        hidden = sys.platform != 'win32'
        if hidden:
            self.withdraw()
        self.update_idletasks()
        # the report pane gets more room than the settings, for its wide tables
        width = min(max(int(2.2 * self.settings.winfo_reqwidth()) + 60, 1200), int(self.winfo_screenwidth() * 0.92))
        needed = self.file_bar.winfo_reqheight() + self.settings.winfo_reqheight() + 2 * GAP + self.status_bar.winfo_reqheight()
        height = min(max(needed, 720), int(self.winfo_screenheight() * 0.88))
        x = (self.winfo_screenwidth() - width) // 2
        y = (self.winfo_screenheight() - height) // 3
        self.geometry(f'{width}x{height}+{x}+{y}')
        # narrower, the buttons of the results would be cut
        both_panes = self.settings.winfo_reqwidth() + self.results.winfo_reqwidth() + 3 * GAP
        self.minsize(min(width, both_panes), min(height, 640))
        if hidden:
            self.deiconify()
