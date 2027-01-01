from optibar.gui.view.body.table import Excel
from optibar.gui.view.body.tooltip import ToolTip
import tkinter as tk
from tkinter import font, ttk
from optibar.gui.view.utils.common import IntEntry, ScrollFrame
from optibar.gui.view.utils.styles import PAGE_PADDING
from typing import List, Dict
from optibar.gui.setting import REBAR_LIST
from optibar.gui.view.utils.spacing import px
from optibar.core.codes import DEFAULT_CODE, get_code
from optibar.core.units import IMPERIAL, METRIC, UnitSystem

class Setting():
    """the advanced settings, as two pages of the settings notebook: Special lengths and Strips"""
    def __init__(self, notebook: ttk.Notebook):
        self.special_length = SpecialLength(notebook)
        self.typical = Typical(notebook)
        notebook.add(self.special_length, text='Special lengths')
        notebook.add(self.typical, text='Strips')

    def get_values(self):
        return {
            'special_lengths': self.special_length.get_values(),
            'exceptions': self.typical.get_values()
        }

class Typical(ttk.Frame):
    """the Strips page: the typical rebars of single strips and levels, by number and diameter"""
    def __init__(self, parent):
        ttk.Frame.__init__(self, parent, padding=px(*PAGE_PADDING))

        title = ttk.Label(self, text='Typical rebars by strip', style='TLabelframe.Label')
        # a fixed width, about 55 characters: wrapping to the page would widen the page, and the hint again
        hint = ttk.Label(self, style='Muted.TLabel', justify='left', wraplength=font.nametofont('SunValleyBodyFont', self).measure('0' * 55),
            text='Select a strip and level, then set the number and diameter of its typical rebars. '
                 'They replace the interval of the Basic page for that strip and level.')
        self.table = Excel(self)

        # geometry
        title.grid(row=0, column=0, sticky='w')
        hint.grid(row=1, column=0, sticky='w', pady=px(2, 10))
        self.table.grid(row=2, column=0, sticky='ewns')
        self.columnconfigure(0, weight=1)
        self.rowconfigure(2, weight=1)

    def set_strip_names(self, strip_names: List):
        self.table.set_labels(strip_names)

    def get_values(self):
        exceptions_dict  = self.table.get_values()
        exceptions = []
        for (strip_name, level) in exceptions_dict:
            exceptions.append({
                'strip_name': strip_name,
                'level': str.lower(level),
                'method': 'COUNT',
                'value': exceptions_dict[(strip_name, level)]['number'],
                'diameter': exceptions_dict[(strip_name, level)]['diameter'],
            })
        return exceptions


class SpecialLength(ttk.Frame):
    """the Special lengths page: the development length, overlap and bend of each bar diameter. The rows
    scroll below the column titles, so the page needn't be as high as its table."""
    MIN_ROWS = 5 # visible in the smallest height the page asks for
    def __init__(self, parent):
        ttk.Frame.__init__(self, parent, padding=px(*PAGE_PADDING))
        column_names = (
            'Bottom',
            'Top',
            'Bottom',
            'Top',
            '90\u00B0',
            '135\u00B0',
        )

        entries = {
            'ld': {
                'bottom': {},
                'top': {},
            },
            'overlap': {
                'bottom': {},
                'top': {},
            },
            'bend': {
                'B90': {},
                'B135': {},
            }
        }
        self.entries = entries
        self.rows = ScrollFrame(self)
        head = ttk.Frame(self)
        for item in entries:
            if item == 'bend':
                upper_bound = 100
            else:
                upper_bound = 400
            for subitem in entries[item]:
                for rebar in REBAR_LIST:
                    entries[item][subitem][rebar] = IntEntry(self.rows.inner, upper_bound)
                    entries[item][subitem][rebar].configure(width=5)

        self.material_var = tk.StringVar(self)
        self.material_var.set('Concrete and steel: open a file first')
        self.units = METRIC
        title = self.title = ttk.Label(self, text='Lengths by bar diameter (cm)', style='TLabelframe.Label')
        material_label = ttk.Label(self, textvariable=self.material_var, style='Muted.TLabel')
        ld_label = ttk.Label(head, text='Ld', style='TLabelframe.Label')
        overlap_label = ttk.Label(head, text='Overlap', style='TLabelframe.Label')
        bend_label = ttk.Label(head, text='Bend', style='TLabelframe.Label')

        check_var = tk.BooleanVar(self, False)
        self.check_var = check_var
        check = ttk.Checkbutton(self, text='Automatic', cursor='question_arrow',
                command=lambda: self.event_generate('<<check-changed>>'), variable=check_var,
                onvalue=True, offvalue=False
            )
        ToolTip(check, 'The top Ld and the overlaps follow from the bottom Ld; only the bottom Ld and the bends stay editable.')
        reset_button = ttk.Button(self, command=lambda: self.event_generate('<<reset-pressed>>'), text='Reset to code values')

        # geometry
        title.grid(row=0, column=0, columnspan=2, sticky='w')
        material_label.grid(row=1, column=0, columnspan=2, sticky='w', pady=px(2, 10))
        head.grid(row=2, column=0, columnspan=2, sticky='we', padx=px(0, ScrollFrame.BAR_SPACE), pady=px(0, 4))
        self.rows.grid(row=3, column=0, columnspan=2, sticky='news')
        check.grid(row=4, column=0, sticky='w', pady=px(10, 0))
        reset_button.grid(row=4, column=1, sticky='e', padx=px(0, ScrollFrame.BAR_SPACE), pady=px(10, 0))
        self.columnconfigure(0, weight=1)
        self.rowconfigure(3, weight=1)

        # the titles, in the same columns as the entries below them
        column_padding = lambda column: px(10, 5) if column % 2 == 0 else px(5, 10)
        for i, label in enumerate((ld_label, overlap_label, bend_label)):
            label.grid(row=0, column=2*i + 1, columnspan=2, sticky='w', padx=px(10, 0), pady=px(0, 2))
        size_title = self.size_title = ttk.Label(head, text='Ø mm', style='Muted.TLabel')
        size_title.grid(row=1, column=0, padx=px(0, 6), sticky='e')
        for i, column in enumerate(column_names):
            ttk.Label(head, text=column, style='Muted.TLabel').grid(row=1, column=i+1, sticky='w', padx=column_padding(i))

        self.row_labels = {}
        for i, rebar in enumerate(REBAR_LIST):
            self.row_labels[rebar] = ttk.Label(self.rows.inner, text=(IMPERIAL if rebar in IMPERIAL.bar_sizes else METRIC).bar(rebar))
            self.row_labels[rebar].grid(row=i, column=0, padx=px(0, 6), sticky='e')
            columns = [entries[item][subitem][rebar] for item in entries for subitem in entries[item]]
            for j, entry in enumerate(columns):
                entry.grid(row=i, column=j+1, padx=column_padding(j), pady=px(3), sticky='we')
        # the diameter column keeps its width; the entry columns share the rest
        entry_width = max(entry.winfo_reqwidth() for entry in columns) + 15
        for table in (head, self.rows.inner):
            table.columnconfigure(0, minsize=size_title.winfo_reqwidth() + px(6))
            for j in range(1, len(column_names)+1):
                table.columnconfigure(j, weight=1, uniform='entries', minsize=entry_width)
        self.rows.set_height(self.MIN_ROWS * (columns[0].winfo_reqheight() + 8))
        self.rows.bind_scrolling()
        self.bar_sizes = REBAR_LIST
        self.set_bar_sizes(get_code().bar_sizes)

    def set_bar_sizes(self, bar_sizes, units: UnitSystem = METRIC) -> None:
        """shows the rows of the given bar sizes only. The lengths are not converted, they are set again
        from the design code."""
        self.bar_sizes = tuple(bar_sizes)
        if units is not self.units:
            self.units = units
            self.title.configure(text=f'Lengths by bar size ({units.section.name})' if units.bar_sizes else 'Lengths by bar diameter (cm)')
            self.size_title.configure(text='Size' if units.bar_sizes else 'Ø mm')
            for item, rows in self.entries.items():
                upper_bound = 400 if item != 'bend' else 100
                if units is not METRIC:
                    upper_bound = 250 if item != 'bend' else 40
                for entry in (entry for row in rows.values() for entry in row.values()):
                    entry.upper_bound = upper_bound
        for rebar in REBAR_LIST:
            widgets = [self.row_labels[rebar]] + [self.entries[item][subitem][rebar]
                for item in self.entries for subitem in self.entries[item]]
            for widget in widgets:
                if rebar in self.bar_sizes:
                    widget.grid()
                else:
                    widget.grid_remove()

    def get_checked(self):
        return self.check_var.get()

    def get_values(self) -> Dict[str, Dict[int, int]]:
        output = {
            'diameters': self.bar_sizes
        }
        for item in self.entries:
            output[item] = {}
            for subitem in self.entries[item]:
                output[item][subitem] = []
                for rebar in self.bar_sizes:
                    output[item][subitem].append(self.units.section.si(self.entries[item][subitem][rebar].get_value()))
        return output

    def set_values(self, values: Dict[str, Dict[str,Dict[int, int]]]) -> None:
        for item in values:
            for subitem in values[item]:
                for rebar in values[item][subitem]:
                    self.entries[item][subitem][rebar].set_value(round(self.units.section.of(values[item][subitem][rebar])))

    def set_columns_state(self, state: str):
        for item,subitem in (('ld', 'top'), ('overlap', 'bottom'), ('overlap', 'top')):
            for rebar in self.bar_sizes:
                self.entries[item][subitem][rebar]['state'] = state

    def set_material(self, fy:float, fc:float, code: str = DEFAULT_CODE) -> None:
        stress = self.units.stress
        strength = lambda value: f'{round(value)} tonf/m²' if self.units is METRIC else f'{stress.of(value)} {stress.name}'
        design_code = get_code(code)
        self.material_var.set(f"{design_code.title}  ·  Concrete {design_code.concrete_strength_symbol} {strength(fc)}  ·  Steel fy {strength(fy)}")