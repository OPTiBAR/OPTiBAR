import tkinter as tk
from tkinter import ttk
from typing import Dict, Tuple

from optibar.gui.view.body.tooltip import CreateToolTip
from optibar.gui.view.utils.common import IntCombo
from optibar.gui.view.utils.spacing import px
from .basic import Group

TOTAL_VALUES = range(10, 41)
STACK_VALUES = range(1, 6)
HALF_SPACE = 20 # px from the middle to each of the two fields


class CalcType(ttk.Frame):
    """the type of request, and the only settings that depend on it: the number of length types, single
    numbers for a computation and ranges for an analysis. Both take one row, so nothing moves on a switch.
    Generates <<calc-type-changed>>."""
    def __init__(self, parent):
        ttk.Frame.__init__(self, parent)
        # variable and widgets
        self.type_var = tk.StringVar(self, 'calculation')
        title = ttk.Label(self, text='Type of request', style='PageSection.TLabel')
        computation_radio = ttk.Radiobutton(self, text='Computation', cursor='question_arrow', variable=self.type_var, value='calculation', command=self.changed_fun)
        CreateToolTip(computation_radio, 'computation')
        analysis_radio = ttk.Radiobutton(self, text='Analysis', cursor='question_arrow', variable=self.type_var, value='analysis', command=self.changed_fun)
        CreateToolTip(analysis_radio, 'analysis')
        self.analysis_radio = analysis_radio
        types_title = ttk.Label(self, text='Number of length types of the additional rebars', style='TLabelframe.Label')
        self.type_num_calc = TypeNumCalc(self)
        self.type_num_analysis = TypeNumAnalysis(self)

        # geometry
        title.grid(row=0, column=0, columnspan=3, sticky='w', pady=px(0, 14))
        computation_radio.grid(row=1, column=0, sticky='w', padx=px(0, 32))
        analysis_radio.grid(row=1, column=1, sticky='w')
        types_title.grid(row=2, column=0, columnspan=3, sticky='w', pady=px(26, 14))
        for fields in (self.type_num_calc, self.type_num_analysis):
            fields.grid(row=3, column=0, columnspan=3, sticky='we')
        self.columnconfigure(2, weight=1)
        self.show_fields()

    def get_value(self) -> str:
        """calculation or analysis"""
        return self.type_var.get()

    def get_type_number(self) -> Dict:
        """total and stack: numbers for a computation, ranges for an analysis"""
        return self._fields().get_values()

    def show_fields(self) -> None:
        """the fields of the chosen type; the others keep their values"""
        for fields in (self.type_num_calc, self.type_num_analysis):
            if fields is self._fields():
                fields.grid()
            else:
                fields.grid_remove()

    def _fields(self):
        return self.type_num_analysis if self.get_value() == 'analysis' else self.type_num_calc

    def changed_fun(self):
        self.event_generate("<<calc-type-changed>>")


class _Halves(ttk.Frame):
    """Total on the left half, Stack on the right, their fields in line with those of the Basic page"""
    def __init__(self, parent):
        ttk.Frame.__init__(self, parent)
        self.columnconfigure(0, weight=1, uniform='halves')
        self.columnconfigure(1, weight=1, uniform='halves')

    def _half(self, column: int, text: str, tooltip: str) -> ttk.Frame:
        half = ttk.Frame(self)
        half.grid(row=0, column=column, sticky='we', padx=px(*((0, HALF_SPACE) if column == 0 else (HALF_SPACE, 0))))
        label = ttk.Label(half, text=text, cursor='question_arrow')
        CreateToolTip(label, tooltip)
        label.grid(row=0, column=0, sticky='w')
        label_width, unit_width = Group.column_widths(self)
        half.columnconfigure(0, minsize=label_width)
        half.columnconfigure(4, minsize=unit_width)
        return half


class TypeNumCalc(_Halves):
    def __init__(self, parent):
        super().__init__(parent)
        self.total_combo = self._add(0, 'Total', 'total', TOTAL_VALUES, 20)
        self.stack_combo = self._add(1, 'Stack', 'stack', STACK_VALUES, 2)

    def _add(self, column: int, text: str, tooltip: str, values: range, value: int) -> IntCombo:
        half = self._half(column, text, tooltip)
        combo = IntCombo(half, values)
        combo.set_value(value)
        combo.grid(row=0, column=1, sticky='we')
        half.columnconfigure(1, weight=1)
        return combo

    def get_values(self) -> Dict[str, int]:
        return {
            'total': self.total_combo.get_value(),
            'stack': self.stack_combo.get_value(),
        }


class TypeNumAnalysis(_Halves):
    class Range():
        """the two ends of a range; choosing one end moves the other to keep the range valid"""
        def __init__(self, parent: ttk.Frame, max_diff: int, values: range, initial_values: Tuple[int, int]):
            self.max_diff = max_diff
            self.combo_from = IntCombo(parent, values)
            self.combo_to = IntCombo(parent, values)
            for combo, value in zip((self.combo_from, self.combo_to), initial_values):
                combo.configure(width=4)
                combo.set_value(value)
            self.combo_from.bind('<<ComboboxSelected>>', self.from_fun)
            self.combo_to.bind('<<ComboboxSelected>>', self.to_fun)

            self.combo_from.grid(row=0, column=1, sticky='we')
            ttk.Label(parent, text='to', style='Unit.TLabel').grid(row=0, column=2, padx=px(10))
            self.combo_to.grid(row=0, column=3, sticky='we')
            parent.columnconfigure(1, weight=1, uniform='ends')
            parent.columnconfigure(3, weight=1, uniform='ends')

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

        def get_values(self) -> Dict[str, int]:
            return {
                'from': self.combo_from.get_value(),
                'to': self.combo_to.get_value(),
            }

    def __init__(self, parent):
        super().__init__(parent)
        self.total_frame = self.Range(self._half(0, 'Total', 'total'), max_diff=10, values=TOTAL_VALUES, initial_values=(10, 20))
        self.stack_frame = self.Range(self._half(1, 'Stack', 'stack'), max_diff=2, values=STACK_VALUES, initial_values=(2, 4))

    def get_values(self) -> Dict[str, Dict[str, int]]:
        return {
            'total': self.total_frame.get_values(),
            'stack': self.stack_frame.get_values(),
        }
