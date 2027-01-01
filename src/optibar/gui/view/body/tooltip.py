import tkinter as tk
from optibar.gui.view.utils.controls import RADIUS
from optibar.gui.view.utils.dropdown import draw_popup
from optibar.gui.view.utils.styles import palette

class ToolTip(object):
    """a tooltip with the given text for a widget; no tooltip while the text is empty"""
    def __init__(self, widget, text: str):
        self.waittime = 500     #miliseconds
        self.wraplength = 320   #pixels
        self.widget = widget
        self.text = text
        self.widget.bind("<Enter>", self.enter)
        self.widget.bind("<Leave>", self.leave)
        self.widget.bind("<ButtonPress>", self.leave)
        self.id = None
        self.tw = None

    def enter(self, event=None):
        self.schedule()

    def leave(self, event=None):
        self.unschedule()
        self.hidetip()

    def schedule(self):
        self.unschedule()
        self.id = self.widget.after(self.waittime, self.showtip)

    def unschedule(self):
        id = self.id
        self.id = None
        if id:
            self.widget.after_cancel(id)

    def showtip(self, event=None):
        if not self.text:
            return
        # below the widget, starting at the mouse
        x = self.widget.winfo_pointerx() + 4
        y = self.widget.winfo_rooty() + self.widget.winfo_height() + 4
        # creates a toplevel window
        window = tk.Toplevel(self.widget)
        self.tw = window
        window.withdraw() # until its border is drawn
        # Leaves only the label and removes the app window
        window.wm_overrideredirect(True)
        colors = palette()
        scale = window.winfo_fpixels('1i') / 96
        back = tk.Label(window, borderwidth=0, highlightthickness=0)
        back.place(x=0, y=0, relwidth=1, relheight=1)
        label = tk.Label(window, text=self.text, justify='left', background=colors['tooltip_bg'], foreground=colors['text_fg'],
            borderwidth=0, highlightthickness=0, padx=0, pady=0, font='SunValleyCaptionFont', wraplength=round(self.wraplength * scale))
        label.pack(padx=round(10 * scale), pady=round(6 * scale))
        window.update_idletasks()
        width, height = window.winfo_reqwidth(), window.winfo_reqheight()
        window.wm_geometry(f'{width}x{height}+{x}+{y}')
        self._image = draw_popup(window, back, (x, y, width, height), round(RADIUS * scale), max(1, round(scale)),
            colors['tooltip_bg'], colors['border'])
        window.deiconify()

    def hidetip(self):
        tw = self.tw
        self.tw= None
        if tw:
            tw.destroy()

class CreateToolTip(ToolTip):
    """the tooltip of a setting, by its key in tooltips_dict"""
    def __init__(self, widget, widget_key: str):
        super().__init__(widget, tooltips_dict[widget_key])


tooltips_dict = {
    'typical': "Typical rebar diameter",
    'additional': "Additional (reinforcing) rebar diameter",
    'thermal': "Thermal rebar diameter",
    'shear': "Shear rebar diameter",
    "elim-additional": "Rebars shorter than the selected length will be removed.\nIt is compared with their theoretical length.",
    'elim-shear': "If the length of a section of the strip that requires shear rebars is less than this value, shear rebars for that section will be removed.",
    "interval": "Spacing between typical rebars",
    "total": "Maximum variety of reinforcing rebar lengths in the entire foundation",
    "stack": "Maximum variety of reinforcing rebar lengths in a single batch",
    "type-shear": "Maximum variety of shear rebar arrangement (number of legs per section and longitudinal spacing of legs) in the foundation.",
    "computation": "Foundation drawing",
    "analysis": "Foundation analysis for different reinforcing rebar arrangement scenarios.\n The final result of using this option will be a chart showing the weight of reinforcing rebars based on length variety in a batch and in the entire foundation.",
    "side-cover": "Minimum distance of longitudinal rebars to the side surface of the foundation",
    "length-step": "The lengths of the longitudinal rebars are rounded up to a multiple of this. Where the rebar would then not fit in the foundation, a smaller step is used",
    "units": "The units of the settings and results. Imperial also details with US bar sizes, lengths in steps of inches and stock bars in feet, whatever units the SAFE model has",
    "stock-length": "The length of the bars the pieces are cut from. Longer rebars are spliced from several pieces",
    "code": "The design code whose detailing rules are applied: development and lap lengths, minimum steel, maximum spacing of bars and stirrups, and the bar sizes",
}