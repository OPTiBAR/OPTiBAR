from optibar.gui.view.body.tooltip import CreateToolTip
import tkinter as tk
from tkinter import ttk
from optibar.gui.view.utils.common import IntCombo, IntEntry
from optibar.core.codes import CODES, DEFAULT_CODE, get_code
from typing import Dict, List, Tuple

class Typical(ttk.LabelFrame):
    def __init__(self, parent):
        ttk.LabelFrame.__init__(self, parent, text='Typical arrangement')

        # widgets
        entry_label = ttk.Label(self, text='Interval', cursor='question_arrow')
        CreateToolTip(entry_label, 'interval')
        self.entry = IntEntry(self, 100)
        self.entry.set_value('20')
        entry_label.grid(row=0, column=0, sticky='w')
        self.entry.grid(row=0, column=1, sticky='w')
        ttk.Label(self, text='cm', style='Unit.TLabel').grid(row=0, column=2, sticky='w')

        self.columnconfigure(0,weight=1)
        self.columnconfigure(1,weight=1)
        self.rowconfigure(0, weight=1)
        for child in self.winfo_children(): 
            child.grid_configure(padx=(0, 12), pady=4)

    def get_values(self):
        return {
            "method": "INTERVAL",
            "value": self.entry.get_value()/100,
        }

class DesignCode(ttk.LabelFrame):
    """the design code; generates <<code-changed>> when another one is chosen"""
    def __init__(self, parent):
        ttk.LabelFrame.__init__(self, parent, text='Design code')
        self._names = {code.title: name for name, code in CODES.items()}
        self.var = tk.StringVar(self, get_code(DEFAULT_CODE).title)
        label = ttk.Label(self, text='Code', cursor='question_arrow')
        CreateToolTip(label, 'code')
        self.combo = ttk.Combobox(self, textvariable=self.var, values=list(self._names), width=14)
        self.combo.state(['readonly'])
        self.combo.bind('<<ComboboxSelected>>', lambda e: self.event_generate('<<code-changed>>'))
        label.grid(row=0, column=0, sticky='w')
        self.combo.grid(row=0, column=1, sticky='w')
        self.columnconfigure(0, weight=1)
        self.columnconfigure(1, weight=1)
        self.rowconfigure(0, weight=1)
        for child in self.winfo_children():
            child.grid_configure(padx=(0, 12), pady=4)

    def get_value(self) -> str:
        """the name of the code, e.g. ACI318"""
        return self._names[self.var.get()]

    def set_value(self, name: str) -> None:
        self.var.set(get_code(name).title)

class Setting(ttk.Frame):
    def __init__(self, parent):
        ttk.Frame.__init__(self, parent, padding=(2, 12, 2, 4))
        self.diameter = Diameter(self)
        self.type_num_calc = TypeNumCalc(self)
        self.type_num_analysis = TypeNumAnalysis(self)
        self.elimination = Elimination(self)
        self.typical = Typical(self)
        self.cover = Cover(self)
        self.code = DesignCode(self)

        # geometry: two columns, to fit the settings pane
        self.diameter.grid(row=0, column=0, sticky='nwes', padx=(0, 16), pady=(0, 14))
        self.elimination.grid(row=1, column=0, sticky='nwes', padx=(0, 16), pady=(0, 14))
        self.typical.grid(row=1, column=1, sticky='ewns', padx=(16, 0), pady=(0, 14))
        self.cover.grid(row=2, column=1, sticky='ewns', padx=(16, 0), pady=(0, 14))
        self.code.grid(row=2, column=0, sticky='ewns', padx=(0, 16), pady=(0, 14))
        self.set_calc_layout()
        self.columnconfigure(0, weight=1)
        self.columnconfigure(1, weight=1)
        # groups keep their natural height, the space left over stays below them
        self.rowconfigure(3, weight=1)

    def set_analysis_layout(self):
        self.type_num_calc.grid_remove()
        self.type_num_analysis.grid(row=0, column=1, sticky='ewns', padx=(16, 0), pady=(0, 14))

    def set_calc_layout(self):
        self.type_num_analysis.grid_remove()
        self.type_num_calc.grid(row=0, column=1, sticky='ewns', padx=(16, 0), pady=(0, 14))

    def get_values(self):
        output = {
            'diameter': self.diameter.get_values(),
            'elimination': self.elimination.get_values(),
            'side_cover': self.cover.get_value(),
            'typical_arrangement': self.typical.get_values(),
            'code': self.code.get_value(),
        }
        # non empty dict boolean value is True
        if self.type_num_calc.grid_info():
            output['type_number'] = self.type_num_calc.get_values()
        elif self.type_num_analysis.grid_info():
            output['type_number'] = self.type_num_analysis.get_values()
        else:
            raise Exception('It should not happen!! please investigate.')
        return output

class Elimination(ttk.LabelFrame):
    def __init__(self, parent):
        super().__init__(parent, text='Elimination')
        # variables
        self.additional_var = tk.DoubleVar()
        self.additional_var.set(0.2)
        self.shear_var = tk.DoubleVar()
        self.shear_var.set(2)
        
        # additional_entry = ttk.Entry(self, textvariable=self.additional_var, validate='focusout', validatecommand=check_num_wrapper)
        additional_spinbox = ttk.Spinbox(self, width=10,from_=0, to=2.0, increment=0.1, textvariable=self.additional_var)
        additional_spinbox.state(['readonly'])
        shear_spinbox = ttk.Spinbox(self, width=10, from_=0, to=5, increment=0.5, textvariable=self.shear_var)
        shear_spinbox.state(['readonly'])
        additional_label = ttk.Label(self, text='Additional', cursor='question_arrow')
        CreateToolTip(additional_label, 'elim-additional')
        shear_label = ttk.Label(self, text='Shear', cursor='question_arrow')
        CreateToolTip(shear_label, 'elim-shear')

        # geometry
        additional_label.grid(row=0, column=0, sticky='w')
        additional_spinbox.grid(row=0, column=1, sticky='w')
        shear_label.grid(row=1, column=0, sticky='w')
        shear_spinbox.grid(row=1, column=1, sticky='w')
        for row in (0, 1):
            ttk.Label(self, text='m', style='Unit.TLabel').grid(row=row, column=2, sticky='w')
        for child in self.winfo_children(): 
            child.grid_configure(padx=(0, 12), pady=4)
        self.columnconfigure(0,weight=1)
        self.columnconfigure(1, weight=1)
        self.rowconfigure(0,weight=1)
        self.rowconfigure(1,weight=1)

    def get_values(self) -> Dict[str, float]:
        return {
            'additional': self.additional_var.get(),
            'shear': self.shear_var.get(),
        }


class Cover(ttk.LabelFrame):
    def __init__(self, parent):
        ttk.LabelFrame.__init__(self, parent, text='Cover')
        entry = IntEntry(self, 20)
        self.entry = entry
        label = ttk.Label(self, text='Side cover', cursor='question_arrow')
        CreateToolTip(label, 'side-cover')
        label.grid(row=0, column=0, sticky='w')
        entry.grid(row=0,column=1, sticky='w')
        ttk.Label(self, text='cm', style='Unit.TLabel').grid(row=0, column=2, sticky='w')
        entry.set_value('5')
        self.columnconfigure(0,weight=1)
        self.columnconfigure(1,weight=1)
        self.rowconfigure(0,weight=1)

        for child in self.winfo_children(): 
            child.grid_configure(padx=(0, 12), pady=4)
    def get_value(self):
        return self.entry.get_value()/100


class Diameter(ttk.LabelFrame):
    def __init__(self, parent):
        super().__init__(parent, text='Diameter (mm)')
        values = get_code(DEFAULT_CODE).bar_sizes

        self.typical_combo = IntCombo(self, values)
        self.typical_combo.set_value(18)
        self.additional_combo = IntCombo(self, values)
        self.additional_combo.set_value(25)
        self.thermal_combo = IntCombo(self, values)
        self.thermal_combo.set_value(12)
        self.shear_combo = IntCombo(self, values)
        self.shear_combo.set_value(14)

        typical_label = ttk.Label(self, text='Typical', cursor='question_arrow')
        CreateToolTip(typical_label, 'typical')
        additional_label = ttk.Label(self, text='Additional', cursor='question_arrow')
        CreateToolTip(additional_label, 'additional')
        thermal_label = ttk.Label(self, text='Thermal', cursor='question_arrow')
        CreateToolTip(thermal_label, 'thermal')
        shear_label = ttk.Label(self, text='Shear', cursor='question_arrow')
        CreateToolTip(shear_label, 'shear')

        # geometry
        typical_label.grid(row=0, column=0, sticky='w')
        self.typical_combo.grid(row=0, column=1, sticky='w')
        
        additional_label.grid(row=1, column=0, sticky='w')
        self.additional_combo.grid(row=1, column=1, sticky='w')

        thermal_label.grid(row=2, column=0, sticky='w')
        self.thermal_combo.grid(row=2, column=1, sticky='w')

        shear_label.grid(row=3, column=0, sticky='w')
        self.shear_combo.grid(row=3, column=1, sticky='w')
        
        for child in self.winfo_children(): 
            child.grid_configure(padx=(0, 12), pady=4)
        
        for i in range(4):
            self.rowconfigure(i, weight=1)
        self.columnconfigure(0, weight=1)
        self.columnconfigure(1, weight=1)
    
    def set_bar_sizes(self, bar_sizes) -> None:
        """offers the given sizes only; a chosen size that isn't one of them becomes the nearest one"""
        for combo in (self.typical_combo, self.additional_combo, self.thermal_combo, self.shear_combo):
            combo.set_values(bar_sizes)
            value = combo.get_value()
            if value not in bar_sizes:
                combo.set_value(min(bar_sizes, key=lambda size: (abs(size - value), -size)))

    def get_values(self) -> Dict[str, int]:
        return {
            'typical': self.typical_combo.get_value(),
            'additional': self.additional_combo.get_value(),
            'thermal': self.thermal_combo.get_value(),
            'shear': self.shear_combo.get_value(),
        }
    
class TypeNumCalc(ttk.LabelFrame):
    def __init__(self, parent):
        super().__init__(parent, text='Number of length types')
        self.total_combo = IntCombo(self, range(10,41))
        self.stack_combo = IntCombo(self, range(1,6))
        self.shear_combo = IntCombo(self, range(1,6))

        self.total_combo.set_value(20)
        self.stack_combo.set_value(2)
        self.shear_combo.set_value(4)

        total_label = ttk.Label(self, text='Total', cursor='question_arrow')
        CreateToolTip(total_label, 'total')
        stack_label = ttk.Label(self, text='Stack', cursor='question_arrow')
        CreateToolTip(stack_label, 'stack')
        shear_label = ttk.Label(self, text='Shear', cursor='question_arrow')
        CreateToolTip(shear_label, 'type-shear')

        # geometry
        total_label.grid(row=0, column=0, sticky='w')
        self.total_combo.grid(row=0, column=1, sticky='w')

        stack_label.grid(row=1, column=0, sticky='w')
        self.stack_combo.grid(row=1, column=1, sticky='w')

        shear_label.grid(row=2, column=0, sticky='w')
        self.shear_combo.grid(row=2, column=1, sticky='w')

        for child in self.winfo_children(): 
            child.grid_configure(padx=(0, 12), pady=4)
        self.columnconfigure(0, weight=1)
        self.columnconfigure(1, weight=1)
        self.rowconfigure(0,weight=1)
        self.rowconfigure(1,weight=1)
        self.rowconfigure(2,weight=1)

    def get_values(self) -> Dict[str,int]:
        return {
            'total': self.total_combo.get_value(),
            'stack': self.stack_combo.get_value(),
            'shear': self.shear_combo.get_value(),
        }

class TypeNumAnalysis(ttk.LabelFrame):
    class Range(ttk.LabelFrame):
        def __init__(self, parent, title: str, max_diff: int, value_range: List[int], initial_values: Tuple[int,int]):
            super().__init__(parent, text=title)
            self.max_diff = max_diff
            self.combo_from = IntCombo(self, value_range)
            self.combo_to = IntCombo(self, value_range)
            self.combo_from.set_value(initial_values[0])
            self.combo_to.set_value(initial_values[1])
            self.combo_from.bind('<<ComboboxSelected>>', self.from_fun)
            self.combo_to.bind('<<ComboboxSelected>>', self.to_fun)
            from_label = ttk.Label(self, text='From')
            to_label = ttk.Label(self, text='To')
            

            from_label.grid(row=0, column=0, sticky='w')
            self.combo_from.grid(row=0, column=1, sticky='w')
            to_label.grid(row=1, column=0, sticky='w')
            self.combo_to.grid(row=1, column=1, sticky='w')
            self.columnconfigure(0, weight=1)
            self.columnconfigure(1, weight=1)
            self.rowconfigure(0, weight=1)
            self.rowconfigure(1, weight=1)

            for child in self.winfo_children():
                child.grid_configure(padx=(0, 12), pady=4)

        def from_fun(self, e):
            if self.combo_from.get_value() > self.combo_to.get_value():
                self.combo_to.set_value(self.combo_from.get_value())
            if self.combo_from.get_value() < self.combo_to.get_value() - self.max_diff:
                self.combo_to.set_value(self.combo_from.get_value() + self.max_diff)

        def to_fun(self, e):
            if self.combo_to.get_value() < self.combo_from.get_value():
                self.combo_from.set_value(self.combo_to.get_value())
            if self.combo_to.get_value() > self.combo_from.get_value() + self.max_diff:
                self.combo_from.set_value(self.combo_to.get_value() - self.max_diff)
        def get_values(self):
            return {
                'from': self.combo_from.get_value(),
                'to': self.combo_to.get_value(),
            }

    def __init__(self, parent):
        super().__init__(parent, text='Number of length types')

        self.total_frame = self.Range(self, title = 'Total', max_diff=10, value_range= range(10,41), initial_values=(10,20))
        self.stack_frame = self.Range(self, title = 'Stack', max_diff=2, value_range= range(1,6), initial_values=(2,4))

        self.shear_combo = IntCombo(self, range(1,6))
        self.shear_combo.set_value(4)
        shear_label = ttk.Label(self, text='Shear')

        # geometry
        self.total_frame.grid(row=0, column=0, columnspan=2, sticky='nswe')
        self.stack_frame.grid(row=1, column=0, columnspan=2,  sticky='nsew')

        shear_label.grid(row=2, column=0, sticky='w')
        self.shear_combo.grid(row=2, column=1, sticky='w')

        for child in self.winfo_children():
            child.grid_configure(padx=(0, 12), pady=4)
        self.columnconfigure(0, weight=1)
        self.columnconfigure(1, weight=1)
        self.rowconfigure(0,weight=1)
        self.rowconfigure(1,weight=1)
        self.rowconfigure(2,weight=1)

    def get_values(self) -> Dict[str,int]:
        return {
            'total': self.total_frame.get_values(),
            'stack': self.stack_frame.get_values(),
            'shear': self.shear_combo.get_value(),
        }


