from optibar.gui.view.body.tooltip import CreateToolTip
import tkinter as tk
from tkinter import font, ttk
from optibar.gui.view.utils.common import BarCombo, IntCombo, IntEntry, ScrollFrame
from optibar.gui.view.utils.styles import PAGE_PADDING
from optibar.gui.view.utils.spacing import px
from optibar.core.codes import CODES, DEFAULT_CODE, get_code
from optibar.core.units import DEFAULT_UNITS, METRIC, UNITS, Unit, UnitSystem, get_units
from typing import Dict, Optional, Sequence, Tuple

FIELD_SPACE = 20 # px between a label and its field
UNIT_SPACE = 10 # px between a field and its unit
ROW_SPACE = 4 # px above and below each row
GROUP_SPACE = 18 # px between two rows of groups
LINE_SPACE = (14, 18) # px above and below the line between the sections


class Group(ttk.LabelFrame):
    """a group of settings, one per row: a label, its field, and its unit. The label and unit columns are
    as wide in every group, so the fields line up across the groups of a page."""
    # which one is the widest depends on the font
    LONG_LABELS = ('Design code', 'Side cover', 'Length step', 'Stock length', 'Min. length', 'Max. types')
    LONGEST_UNIT = 'mm'

    def __init__(self, parent, title: str = ''):
        ttk.LabelFrame.__init__(self, parent, text=title)
        if not title:
            # an empty title would still take the height of a line
            self.configure(labelwidget=ttk.Frame(self, width=1, height=1))
        self._rows = 0
        label_width, unit_width = self.column_widths(self)
        self.columnconfigure(0, minsize=label_width)
        self.columnconfigure(1, weight=1)
        self.columnconfigure(2, minsize=unit_width)

    @classmethod
    def column_widths(cls, widget: tk.Misc) -> Tuple[int, int]:
        """the widths of the label and the unit columns, px"""
        body = font.nametofont('SunValleyBodyFont', widget)
        return max(map(body.measure, cls.LONG_LABELS)) + px(FIELD_SPACE), body.measure(cls.LONGEST_UNIT) + px(UNIT_SPACE)

    def add_row(self, text: str, field: tk.Widget, unit: str = '', tooltip: Optional[str] = None) -> Optional[ttk.Label]:
        """tooltip is the name of the help text of the label; returns the label of the unit"""
        label = ttk.Label(self, text=text)
        if tooltip is not None:
            label.configure(cursor='question_arrow')
            CreateToolTip(label, tooltip)
        label.grid(row=self._rows, column=0, sticky='w', padx=px(0, FIELD_SPACE), pady=px(ROW_SPACE))
        field.grid(row=self._rows, column=1, sticky='we', pady=px(ROW_SPACE))
        unit_label = None
        if unit:
            unit_label = ttk.Label(self, text=unit, style='Unit.TLabel')
            unit_label.grid(row=self._rows, column=2, sticky='w', padx=px(UNIT_SPACE, 0), pady=px(ROW_SPACE))
        self._rows += 1
        return unit_label


def convert_entry(entry: IntEntry, old: Unit, new: Unit, upper_bound: int) -> None:
    """gives the entry the nearest whole number in another unit"""
    entry.upper_bound = upper_bound
    try:
        value = old.si(entry.get_value())
    except ValueError: # being edited
        value = old.si(int(entry.last_valid))
    entry.set_value(str(max(1, round(new.of(value)))))


class RebarGroup(Group):
    """the settings of one type of rebars; the first is their diameter"""
    def __init__(self, parent, title: str, diameter: int, tooltip: str):
        super().__init__(parent, title)
        self.units = METRIC
        self.diameter_combo = BarCombo(self, get_code(DEFAULT_CODE).bar_sizes)
        self.diameter_combo.set_value(diameter)
        self.diameter_unit = self.add_row('Diameter', self.diameter_combo, 'mm', tooltip)

    def add_min_length(self, value: float, ranges: Dict[str, Tuple[float, float]], tooltip: str) -> None:
        """what is shorter than this is left out; ranges are the maximum and the increment in each unit system"""
        self.min_length_var = var = tk.DoubleVar(self, value)
        self._ranges = ranges
        to, increment = ranges[self.units.name]
        self._spinbox = spinbox = ttk.Spinbox(self, width=10, from_=0, to=to, increment=increment, textvariable=var)
        spinbox.state(['readonly'])
        self._min_length_unit = self.add_row('Min. length', spinbox, 'm', tooltip)

    def get_min_length(self) -> float:
        """in m"""
        return self.units.length.si(self.min_length_var.get())

    def set_bar_sizes(self, bar_sizes: Sequence[float], units: UnitSystem) -> None:
        """offers the given sizes only; a chosen size that isn't one of them becomes the nearest one"""
        self.diameter_combo.set_sizes(bar_sizes, units)
        self.diameter_unit.configure(text=units.bar_column[1] or '')

    def set_units(self, units: UnitSystem) -> None:
        """converts the lengths to other units, rounded to what can be chosen there"""
        if hasattr(self, 'min_length_var'):
            to, increment = self._ranges[units.name]
            value = units.length.of(self.get_min_length())
            self._spinbox.configure(to=to, increment=increment)
            self.min_length_var.set(round(min(round(value / increment) * increment, to), 2))
            self._min_length_unit.configure(text=units.length.name)
        self.units = units


class Typical(RebarGroup):
    def __init__(self, parent):
        super().__init__(parent, 'Typical', 18, 'typical')
        self.entry = IntEntry(self, 100)
        self.entry.set_value('20')
        self._interval_unit = self.add_row('Interval', self.entry, 'cm', 'interval')

    def get_arrangement(self) -> Dict:
        return {
            "method": "INTERVAL",
            "value": self.units.section.si(self.entry.get_value()),
        }

    def set_units(self, units: UnitSystem) -> None:
        convert_entry(self.entry, self.units.section, units.section, 100 if units is METRIC else 40)
        self._interval_unit.configure(text=units.section.name)
        super().set_units(units)


class Additional(RebarGroup):
    def __init__(self, parent):
        super().__init__(parent, 'Additional', 25, 'additional')
        self.add_min_length(0.2, {'metric': (2.0, 0.1), 'imperial': (6.0, 0.5)}, tooltip='elim-additional')


class Shear(RebarGroup):
    def __init__(self, parent):
        super().__init__(parent, 'Shear', 14, 'shear')
        self.add_min_length(2, {'metric': (5, 0.5), 'imperial': (16, 1)}, tooltip='elim-shear')
        self.types_combo = IntCombo(self, range(1,6))
        self.types_combo.set_value(4)
        self.add_row('Max. types', self.types_combo, tooltip='type-shear')


class Thermal(RebarGroup):
    def __init__(self, parent):
        super().__init__(parent, 'Thermal', 12, 'thermal')


class DesignCode(Group):
    """the design code and the units; generates <<code-changed>> and <<units-changed>> when another one is chosen"""
    def __init__(self, parent):
        super().__init__(parent)
        self._names = {code.title: name for name, code in CODES.items()}
        self.var = tk.StringVar(self, get_code(DEFAULT_CODE).title)
        self.combo = ttk.Combobox(self, textvariable=self.var, values=list(self._names), width=14)
        self.combo.state(['readonly'])
        self.combo.bind('<<ComboboxSelected>>', lambda e: self.event_generate('<<code-changed>>'))
        self.add_row('Design code', self.combo, tooltip='code')
        self._unit_names = {units.title: name for name, units in UNITS.items()}
        self.units_var = tk.StringVar(self, get_units(DEFAULT_UNITS).title)
        self.units_combo = ttk.Combobox(self, textvariable=self.units_var, values=list(self._unit_names), width=14)
        self.units_combo.state(['readonly'])
        self.units_combo.bind('<<ComboboxSelected>>', lambda e: self.event_generate('<<units-changed>>'))
        self.add_row('Units', self.units_combo, tooltip='units')

    def get_units(self) -> UnitSystem:
        return get_units(self._unit_names[self.units_var.get()])

    def get_value(self) -> str:
        """the name of the code, e.g. ACI318"""
        return self._names[self.var.get()]

    def set_value(self, name: str) -> None:
        self.var.set(get_code(name).title)


class Lengths(Group):
    """the side cover, the step of the rebar lengths and the length of the stock bars"""
    def __init__(self, parent):
        super().__init__(parent)
        self.cover_entry = IntEntry(self, 20)
        self.cover_entry.set_value('5')
        self.units = METRIC
        self._section_units = [self.add_row('Side cover', self.cover_entry, 'cm', 'side-cover')]
        self.step_combo = IntCombo(self, [])
        self._section_units.append(self.add_row('Length step', self.step_combo, 'cm', 'length-step'))
        self.stock_combo = IntCombo(self, [])
        self._stock_unit = self.add_row('Stock length', self.stock_combo, 'm', 'stock-length')
        self._set_choices()

    def _set_choices(self) -> None:
        """the steps and stock lengths of the units, the default ones chosen"""
        section, length = self.units.section, self.units.length
        self.step_combo.set_values([round(section.of(step)) for step in self.units.length_steps])
        self.step_combo.set_value(round(section.of(self.units.default_length_step)))
        self.stock_combo.set_values([round(length.of(stock)) for stock in self.units.stock_lengths])
        self.stock_combo.set_value(round(length.of(self.units.stock_lengths[0])))

    def set_units(self, units: UnitSystem) -> None:
        convert_entry(self.cover_entry, self.units.section, units.section, 20 if units is METRIC else 8)
        self.units = units
        self._set_choices()
        for label in self._section_units:
            label.configure(text=units.section.name)
        self._stock_unit.configure(text=units.length.name)

    def get_stock_length(self) -> float:
        return self.units.length.si(self.stock_combo.get_value())

    def get_side_cover(self) -> float:
        return self.units.section.si(self.cover_entry.get_value())

    def get_length_step(self) -> float:
        return self.units.section.si(self.step_combo.get_value())


class Setting(ttk.Frame):
    """the Basic page, the settings that a computation and an analysis share: those of the whole foundation
    at the top, then a group for each type of rebars"""
    def __init__(self, parent):
        ttk.Frame.__init__(self, parent)
        # scrolls on screens too low for the whole page
        self.scroll = ScrollFrame(self)
        page = self.scroll.inner
        self.page = page
        left, top, right, bottom = PAGE_PADDING
        page.configure(padding=px(left, top, max(0, right - ScrollFrame.BAR_SPACE), bottom))
        self.code = DesignCode(page)
        self.lengths = Lengths(page)
        self.typical = Typical(page)
        self.additional = Additional(page)
        self.shear = Shear(page)
        self.thermal = Thermal(page)

        # geometry: two columns, to fit the settings pane. The line sets the whole foundation apart from the
        # rebars; the groups of rebars are equals, so only space separates them
        self._place_title(0, 'General', space=4)
        self._place_row(1, self.code, self.lengths)
        ttk.Separator(page, orient=tk.HORIZONTAL).grid(row=2, column=0, columnspan=2, sticky='we', pady=px(*LINE_SPACE))
        self._place_title(3, 'Rebars', space=10) # more, as the titles of the groups follow
        self._place_row(4, self.typical, self.additional)
        page.rowconfigure(5, minsize=px(GROUP_SPACE))
        self._place_row(6, self.shear, self.thermal)
        page.columnconfigure(0, weight=1, uniform='groups')
        page.columnconfigure(1, weight=1, uniform='groups')
        self.scroll.grid(row=0, column=0, sticky='news')
        self.columnconfigure(0, weight=1)
        self.rowconfigure(0, weight=1)
        self.scroll.ask_for_content()
        self.scroll.bind_scrolling()

    def _place_title(self, row: int, text: str, space: int) -> None:
        ttk.Label(self.page, text=text, style='PageSection.TLabel').grid(row=row, column=0, columnspan=2, sticky='w', pady=px(0, space))

    @staticmethod
    def _place_row(row: int, left: Group, right: Group) -> None:
        left.grid(row=row, column=0, sticky='nwe', padx=px(0, 20))
        right.grid(row=row, column=1, sticky='nwe', padx=px(20, 0))

    def set_bar_sizes(self, bar_sizes: Sequence[float], units: UnitSystem) -> None:
        for group in (self.typical, self.additional, self.shear, self.thermal):
            group.set_bar_sizes(bar_sizes, units)

    def set_units(self, units: UnitSystem) -> None:
        """converts the lengths; the bar sizes depend on the design code too, see set_bar_sizes"""
        for group in (self.lengths, self.typical, self.additional, self.shear, self.thermal):
            group.set_units(units)

    def get_values(self) -> Dict:
        return {
            'diameter': {
                'typical': self.typical.diameter_combo.get_value(),
                'additional': self.additional.diameter_combo.get_value(),
                'thermal': self.thermal.diameter_combo.get_value(),
                'shear': self.shear.diameter_combo.get_value(),
            },
            'elimination': {
                'additional': self.additional.get_min_length(),
                'shear': self.shear.get_min_length(),
            },
            'side_cover': self.lengths.get_side_cover(),
            'length_step': self.lengths.get_length_step(),
            'stock_length': self.lengths.get_stock_length(),
            'units': self.code.get_units().name,
            'typical_arrangement': self.typical.get_arrangement(),
            'code': self.code.get_value(),
            # total and stack depend on the type of request, see CalcType
            'type_number': {'shear': self.shear.types_combo.get_value()},
        }
