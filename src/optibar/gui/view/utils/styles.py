"""the app theme: sv-ttk (Windows 11 style), plus the app's own styles and colors for the widgets it doesn't style.

The layout follows Windows 11 apps: the panes are white cards on a light gray window, groups of settings are
titled sections without borders, and the main numbers of a result are shown large.
"""
import sys
import tkinter as tk
from tkinter import font, ttk
from pathlib import Path
from typing import Dict

import sv_ttk

from optibar.gui.setting import IMAGES_PATH
from optibar.gui.view.utils.controls import style_controls
from optibar.gui.view.utils.spacing import px

PALETTES = {
    'light': {
        'text_bg': '#fafafa', 'text_fg': '#1c1c1c', 'muted': '#6b6b6b', 'border': '#d0d0d0',
        'success': '#0f7b0f', 'warning': '#9d5d00', 'error': '#c42b1c', 'link': '#005fb8',
        'stripe': '#f0f0f0', 'tooltip_bg': '#f9f9f9', 'card_bg': '#fafafa', 'subtle_bg': '#f0f0f0', 'window_bg': '#e8e8e8',
    },
    'dark': {
        'text_bg': '#1c1c1c', 'text_fg': '#e4e4e4', 'muted': '#9d9d9d', 'border': '#3f3f3f',
        'success': '#6ccb5f', 'warning': '#fce100', 'error': '#ff99a4', 'link': '#60cdff',
        'stripe': '#252525', 'tooltip_bg': '#2b2b2b', 'card_bg': '#1c1c1c', 'subtle_bg': '#282828', 'window_bg': '#111111',
    },
}


GAP = 12 # px between the cards of a window, and around them
# the space inside the cards of the panes, px
CARD_PADDING = (20, 12, 20, 12)
# the space inside the pages of the settings, px
PAGE_PADDING = (0, 16, 0, 12)


def enable_dpi_awareness() -> None:
    """lets Windows render the app at the display's real resolution instead of stretching it,
    which blurs text and misplaces widgets on scaled displays. Must run before the first Tk()."""
    if sys.platform != 'win32':
        return
    try:
        import ctypes
        ctypes.windll.shcore.SetProcessDpiAwareness(1) # system aware
    except (AttributeError, OSError):
        pass


def system_theme() -> str:
    """'dark' when Windows uses the dark mode for apps, otherwise 'light'"""
    if sys.platform != 'win32':
        return 'light'
    try:
        import winreg
        key = winreg.OpenKey(winreg.HKEY_CURRENT_USER, r'Software\Microsoft\Windows\CurrentVersion\Themes\Personalize')
        with key:
            return 'light' if winreg.QueryValueEx(key, 'AppsUseLightTheme')[0] else 'dark'
    except OSError:
        return 'light'


def set_title_bar(window: tk.Misc, mode: str) -> None:
    """the title bar of Windows 10 and 11 follows the theme; it stays light without this"""
    if sys.platform != 'win32':
        return
    try:
        import ctypes
        window.update_idletasks()
        hwnd = ctypes.windll.user32.GetParent(window.winfo_id())
        value = ctypes.c_int(1 if mode == 'dark' else 0)
        # DWMWA_USE_IMMERSIVE_DARK_MODE: 20 on current Windows, 19 on early Windows 10 builds
        for attribute in (20, 19):
            if ctypes.windll.dwmapi.DwmSetWindowAttribute(hwnd, attribute, ctypes.byref(value), ctypes.sizeof(value)) == 0:
                break
    except (AttributeError, OSError):
        pass


def themed_image(name: str) -> Path:
    """the image of the GUI for the current theme: <name>-dark.png in the dark theme, when there is one"""
    if sv_ttk.get_theme() == 'dark' and IMAGES_PATH.joinpath(f'{name}-dark.png').exists():
        return IMAGES_PATH.joinpath(f'{name}-dark.png')
    return IMAGES_PATH.joinpath(f'{name}.png')


def theme_mode() -> str:
    """'light' or 'dark'"""
    return 'dark' if sv_ttk.get_theme() == 'dark' else 'light'


def palette() -> Dict[str, str]:
    return PALETTES[theme_mode()]


def set_theme(root: tk.Misc, mode: str) -> None:
    """applies 'light' or 'dark'; widgets with their own colors refresh on <<ThemeChanged>>"""
    sv_ttk.set_theme(mode, root)
    # on <<ThemeChanged>>, sv-ttk calls tk_setPalette, which gives every label a foreground and background
    # of its own, over the colors of its style (Muted.TLabel would be black). New labels are kept from it
    # by the option database, the others are reset once sv-ttk is done
    root.option_add('*TLabel.foreground', '')
    root.option_add('*TLabel.background', '')
    if not getattr(root, '_label_colors_bound', False):
        # only widget options here: changing a style would send <<ThemeChanged>> again, forever
        # the window also gets the event of every widget in it; one is enough
        root.bind('<<ThemeChanged>>', lambda e: root.after_idle(_clear_label_colors, root) if e.widget is root else None, add='+')
        root._label_colors_bound = True
    _scale_fonts(root)
    _replace_missing_fonts(root)
    set_title_bar(root, mode)
    style_controls(root, mode)
    colors = palette()
    style = ttk.Style(root)
    style.configure('Link.TLabel', foreground=colors['link'])
    style.configure('Muted.TLabel', foreground=colors['muted'])
    style.configure('Info.TLabel', foreground=colors['muted'])
    # the status badge of the file bar
    style.configure('Success.TLabel', foreground=colors['success'])
    style.configure('Warning.TLabel', foreground=colors['warning'])
    style.configure('Error.TLabel', foreground=colors['error'])
    # a warning above the results
    for kind in ('warning', 'error'):
        style.configure(f'{kind.title()}Banner.TLabel', foreground=colors[kind], background=colors['card_bg'], padding=px(12, 10))
    # the widgets sit on cards of sv-ttk's background color (sv-ttk sets it on every theme change);
    # only the gaps between the cards show the darker color of the window
    style.configure('App.TFrame', background=colors['window_bg'])
    # for the boxes with round corners, this is the color behind the corners
    style.configure('Card.TFrame', background=colors['window_bg'])
    style.configure('StatCard.TFrame', background=colors['card_bg'])
    style.configure('TPanedwindow', background=colors['window_bg'])
    # titled sections instead of boxed groups: the label frames lose their border
    style.layout('TLabelframe', [('Labelframe.padding', {'sticky': 'nswe', 'expand': 1})])
    style.configure('TLabelframe', padding=px(0, 2, 0, 0), labelmargins=px(0, 0, 0, 4))
    style.configure('TLabelframe.Label', font='SunValleyBodyStrongFont')
    style.configure('Section.TLabel', font='SunValleySubtitleFont')
    # the sections of a settings page, above the titles of the groups in them
    style.configure('PageSection.TLabel', font='SunValleyBodyLargeFont')
    style.configure('Unit.TLabel', foreground=colors['muted'])
    style.configure('Status.TLabel', foreground=colors['muted'])
    # the title bar, on the background of the window
    style.configure('Brand.TLabel', background=colors['window_bg'])
    style.configure('TitleBar.TMenubutton', background=colors['window_bg'])
    style.configure('FileName.TLabel', font='SunValleyBodyStrongFont')
    # the cards of the result summary: a caption, a large number and its unit
    subtle = colors['subtle_bg']
    style.configure('Stat.TFrame', background=subtle)
    style.configure('StatCaption.TLabel', background=subtle, foreground=colors['muted'], font='SunValleyCaptionFont')
    style.configure('StatValue.TLabel', background=subtle, font='SunValleyTitleFont')
    style.configure('StatUnit.TLabel', background=subtle, foreground=colors['muted'])
    style.configure('StatNote.TLabel', background=subtle, foreground=colors['muted'], font='SunValleyCaptionFont')
    # sv-ttk fixes the row height in pixels; follow the font instead so rows don't overlap on scaled displays
    tree_font = str(style.lookup('Treeview', 'font') or 'TkDefaultFont') # lookup returns a Tcl object
    linespace = font.nametofont(tree_font, root).metrics('linespace')
    style.configure('Treeview', rowheight=max(26, int(linespace * 1.5)))


def _clear_label_colors(widget: tk.Misc) -> None:
    """lets the labels under the widget take their colors from their style again"""
    if widget.winfo_class() == 'TLabel':
        widget.configure(foreground='', background='')
    for child in widget.winfo_children():
        _clear_label_colors(child)


def _scale_fonts(root: tk.Misc) -> None:
    """sv-ttk sizes its fonts in pixels, which don't grow with the display scaling;
    points do, so convert them (96 dpi: 1 px = 0.75 pt). Only negative sizes are pixels."""
    for name in root.tk.splitlist(root.tk.call('font', 'names')):
        if name.startswith('SunValley'):
            named = font.nametofont(name, root)
            size = named.cget('size')
            if size < 0:
                named.configure(size=max(1, round(-size * 0.75)))


def _replace_missing_fonts(root: tk.Misc) -> None:
    """sv-ttk uses Segoe UI, which only Windows has. Elsewhere Tk would replace it with a regular font, also for
    the semibold titles; use the font of the system instead, in bold for those"""
    if sys.platform == 'win32':
        return
    family = font.nametofont('TkDefaultFont', root).actual('family')
    for name in root.tk.splitlist(root.tk.call('font', 'names')):
        if name.startswith('SunValley'):
            named = font.nametofont(name, root)
            requested = named.cget('family')
            if requested.startswith('Segoe UI'):
                named.configure(family=family, weight='bold' if requested.endswith('Semibold') else 'normal')


def report_font(size: int = 10, semibold: bool = False) -> font.Font:
    """the text of the report; its tables are laid out with tab stops, so it needn't be monospaced"""
    if sys.platform == 'win32':
        return font.Font(family='Segoe UI Semibold' if semibold else 'Segoe UI', size=size)
    family = font.nametofont('TkDefaultFont').actual('family')
    return font.Font(family=family, size=size, weight='bold' if semibold else 'normal')


def mono_font(size: int = 10) -> font.Font:
    family = 'Consolas' if sys.platform == 'win32' else font.nametofont('TkFixedFont').actual('family')
    return font.Font(family=family, size=size)
