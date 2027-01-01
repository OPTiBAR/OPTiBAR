import sys
import tkinter as tk
from tkinter import ttk
from typing import Optional

from optibar.gui.view.body.status import StatusBar
from optibar.gui.view.body.upload import FileBar
from optibar.gui.view.body.calculation.notebook import SettingsPane
from optibar.gui.view.body.results import ResultsPane
from optibar.gui.view.menu.menu import MenuBar
from optibar.gui.view.titlebar import TitleBar
from optibar.gui.view.utils.common import Panes
from optibar.gui.view.utils.dropdown import use_dropdowns
from optibar.gui.view.utils.frame import main_monitor, window_frame
from optibar.gui.view.utils.styles import GAP, enable_dpi_awareness, set_theme, system_theme
from optibar.gui.setting import IMAGES_PATH
from optibar.gui.view.utils.spacing import px, set_space_scale

LEAST_PAGE = 0.62 # of the height of a settings page, in the lowest window


class Root(tk.Tk):
    """one window: the title bar with the menus, then three cards, the input file across the window, the settings on
    the left and the results on the right, and the status bar at the bottom

    The app draws its title bar where it can (see window_frame()), elsewhere it has the system's.

    Args:
        theme: 'light' or 'dark'; by default the one Windows uses for apps
    """
    def __init__(self, theme: Optional[str] = None):
        enable_dpi_awareness()
        # the name Linux desktops know the window by: packaging/linux/install.py gives it its icon
        tk.Tk.__init__(self, className='Optibar') # Tk would write OPTiBAR like this too
        set_space_scale(self)
        theme = theme or system_theme()
        set_theme(self, theme)
        use_dropdowns(self)

        # title and icon
        self.option_add('*tearOff', False)
        self.title("OPTiBAR")
        self.iconphoto(True, tk.PhotoImage(master=self, file=IMAGES_PATH.joinpath('logo.png')))

        # widgets
        frame = window_frame(self)
        self.menu = MenuBar(self)
        self.menu.view.dark_var.set(theme == 'dark')
        if frame is None:
            self['menu'] = self.menu
        else:
            frame.remove()
            self.title_bar = TitleBar(self, self.menu, frame)
            self.title_bar.grid(row=0, column=0, sticky='ew')
        self.status_bar = StatusBar(self)
        body = ttk.Frame(self, style='App.TFrame', padding=px(GAP, GAP, GAP, GAP))
        self.body = body
        self.file_bar = FileBar(body, self.status_bar)
        self.panes = Panes(body)
        self.settings = SettingsPane(self.panes, self.status_bar)
        self.results = ResultsPane(self.panes)
        self.panes.add(self.settings, weight=0)
        self.panes.add(self.results, weight=1)

        # geometry
        body.grid(row=1, column=0, sticky='ewns')
        self.status_bar.grid(row=2, column=0, sticky='ew')
        self.file_bar.grid(row=0, column=0, sticky='ew', pady=px(0, GAP))
        self.panes.grid(row=1, column=0, sticky='ewns')
        body.columnconfigure(0, weight=1)
        body.rowconfigure(1, weight=1)
        self.columnconfigure(0, weight=1)
        self.rowconfigure(1, weight=1)
        self._set_size()

    def _set_size(self):
        """opens at a size that fits both panes, centered on the main monitor and within it"""
        # a window already on the screen may keep the size it was first shown with: on Linux, the window
        # manager's answer to that size can arrive after the new one is set
        hidden = sys.platform != 'win32'
        if hidden:
            self.withdraw()
        self.update_idletasks()
        # its final size: the theme changes the paddings after the page is made
        self.settings.setting.basic.scroll.ask_for_content()
        self.update_idletasks()
        left, top, screen_width, screen_height = main_monitor(self)
        # the report pane gets more room than the settings, for its wide tables
        width = min(max(int(2.2 * self.settings.winfo_reqwidth()) + px(60), px(1200)), int(screen_width * 0.92))
        # the size that shows every label and field
        needed_width, needed = self.winfo_reqwidth(), self.winfo_reqheight()
        width = min(max(width, needed_width), screen_width)
        height = min(max(needed, px(720)), int(screen_height * 0.88))
        x = left + (screen_width - width) // 2
        y = top + (screen_height - height) // 3
        self.geometry(f'{width}x{height}+{x}+{y}')
        # no narrower than that, but lower: the pages of the settings and the report scroll then
        page = self.settings.setting.winfo_reqheight()
        self.minsize(min(width, needed_width), min(height, needed - round(page * (1 - LEAST_PAGE))))
        self.panes.set_least_widths(self.settings.winfo_reqwidth(), self.results.winfo_reqwidth())
        if hidden:
            self.deiconify()
