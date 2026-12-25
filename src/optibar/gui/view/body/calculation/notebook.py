import tkinter as tk
from tkinter import ttk
from .basic import Setting as BasicSetting
from .advanced import Setting as AdvancedSetting
from .calc_type import CalcType
from optibar.gui.view.utils.common import ScrollFrame
from optibar.gui.view.utils.styles import CARD_PADDING
from optibar.gui.view.body.status import StatusBar
from optibar.gui.view.utils.spacing import px


class Setting(ttk.Notebook):
    """the pages of the settings: Basic, Special lengths and Strips"""
    def __init__(self, parent):
        ttk.Notebook.__init__(self, parent)
        basic = BasicSetting(self)
        self.basic = basic
        self.add(basic, text='Basic')
        # adds the Special lengths and Strips pages
        self.advanced = AdvancedSetting(self)

        # geometry
        self.columnconfigure(0,weight=1)
        self.rowconfigure(0,weight=1)
    
    def get_values(self):
        basic = self.basic.get_values()
        advanced = self.advanced.get_values()
        basic['typical_arrangement']['exceptions'] = advanced['exceptions']
        basic['special_lengths'] = advanced['special_lengths']
        return basic

class CalcRequest(ttk.Frame):
    """the footer of the settings, the Calculate button; the state of the run and its progress
    are in the status bar"""
    def __init__(self, parent, status_bar: StatusBar):
        ttk.Frame.__init__(self, parent)

        #variables
        self.button_var = tk.StringVar()
        self.button_var.set('Calculate')
        self.status_var = status_bar.run_var
        self.cut_var = tk.StringVar()
        self.cut_var.set('Not')

        
        #widgets
        self.progress = status_bar.progress
        self.calculate_button = ttk.Button(self, textvariable=self.button_var, command=self.calc_fun, style='Accent.TButton', width=16)

        #geometry
        self.calculate_button.grid(row=0, column=0, sticky='e', ipady=px(2))
        self.columnconfigure(0, weight=1)
    
    def set_status(self, value: str) -> None:
        self.status_var.set(value)
    
    def set_button_state(self, state: str):
        """toggles the state of the calc botton

        Args:
            state (str): should be disabled or !disabled

        Raises:
            Exception: raises if the input value is not appropriate.
        """
        if state == 'disabled':
            # self.set_button_label(True)
            self.calculate_button.state(['disabled'])
        elif state == '!disabled':
            self.calculate_button.state(['!disabled'])
        else:
            raise Exception("state value should be disabled or !disabled")
    
    def start_progress(self) -> None:
        """a moving bar until the first progress report, or for runs that have none"""
        self.progress.grid()
        self.progress.configure(mode='indeterminate')
        self.progress.start(15)

    def set_progress(self, done: int, total: int) -> None:
        self.progress.stop()
        self.progress.configure(mode='determinate', maximum=total, value=done)

    def stop_progress(self) -> None:
        self.progress.stop()
        self.progress.configure(value=0)
        self.progress.grid_remove()

    def set_button_label(self, label: bool) -> None:
        self.button_var.set(label)
    
    def get_button_label(self) -> str:
        return self.button_var.get()

    def calc_fun(self):
        self.event_generate('<<calc-pressed>>')


class SettingsPane(ttk.Frame):
    """the left pane, a card: the settings every request shares, then the type of
    request with the settings that depend on it, and the Calculate button"""
    def __init__(self, parent, status_bar: StatusBar):
        # the gray margin to the results card; the card is inside it
        ttk.Frame.__init__(self, parent, style='App.TFrame', padding=px(0, 0, 6, 0))
        card = ttk.Frame(self, style='Card.TFrame', padding=px(*CARD_PADDING))

        title = ttk.Label(card, text='Settings', style='Section.TLabel')
        self.setting = Setting(card)
        self.calc_type = CalcType(card)
        self.request = CalcRequest(card, status_bar)

        # geometry
        card.grid(row=0, column=0, sticky='news')
        title.grid(row=0, column=0, sticky='w', pady=px(0, 14))
        self.setting.grid(row=1, column=0, sticky='news')
        # parts the pages from what stays the same below them
        ttk.Separator(card, orient=tk.HORIZONTAL).grid(row=2, column=0, sticky='we', pady=px(4, 24))
        # in line with the fields of the pages, which keep space for a scrollbar
        self.calc_type.grid(row=3, column=0, sticky='news', padx=px(0, ScrollFrame.BAR_SPACE), pady=px(0, 28))
        self.request.grid(row=4, column=0, sticky='news')
        card.columnconfigure(0, weight=1)
        card.rowconfigure(1, weight=1)
        self.columnconfigure(0, weight=1)
        self.rowconfigure(0, weight=1)
