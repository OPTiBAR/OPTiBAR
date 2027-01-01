"""The unit systems a foundation can be detailed in.

The engine always calculates in meters, tonf and bar diameters in mm, and so do the configuration and the
results file. A unit system says what the detailing is rounded to (length steps, stock lengths, bends,
spacings), which bar sizes there are, and how the values are written for people.

The system of a run is set by Foundation.run and reset by run_calculation, like the design code.
"""
from __future__ import annotations
import math
from contextlib import contextmanager
from typing import Dict, Iterator, NamedTuple, Optional, Tuple

from optibar.core.components.utilities import round_up
from optibar.core import setting

INCH = 0.0254 # m
FOOT = 12 * INCH
POUND = 0.45359237 # kg


def num(value: float, digits: int = 3) -> str:
    """a number without trailing zeros"""
    text = f"{round(value, digits):.{digits}f}".rstrip('0').rstrip('.')
    return '0' if text in ('', '-0') else text


class Unit(NamedTuple):
    """a unit for numbers: value * factor is the number in this unit; digits are those of the tables,
    None to leave the value as it is"""
    name: str
    factor: float = 1
    digits: Optional[int] = None

    def of(self, value: Optional[float], digits: Optional[int] = None) -> Optional[float]:
        """the number in this unit; digits only round a value that isn't converted"""
        if value is None:
            return None
        if self.factor == 1:
            return value if digits is None else round(value, digits)
        value *= self.factor
        return value if self.digits is None else round(value, self.digits or None)

    def si(self, number: float) -> float:
        """the value of a number in this unit, e.g. one the user typed"""
        return number if self.factor == 1 else round(number / self.factor, 6)


class UnitSystem():
    """the metric system, and what the others have to define"""
    name = 'metric' # the key in the configuration
    title = 'Metric' # for people
    bar_sizes: Optional[Tuple[float, ...]] = None # the diameters in mm; None: those of the design code

    # detailing, in m
    length_steps: Tuple[float, ...] = setting.LENGTH_STEPS
    default_length_step: float = setting.LENGTH_STEP
    stock_lengths: Tuple[float, ...] = (setting.STANDARD_LENGTH,) # the first is the default
    ld_step: float = setting.REBAR_LD_ROUND_UNIT
    overlap_step: float = setting.REBAR_OVERLAP_ROUND_UNIT
    bend_step: float = setting.REBAR_BEND_ROUND_UNIT
    stirrup_step: float = 0.01
    min_rebar_gap: float = setting.MIN_REBAR_GAP
    min_shear_interval: float = setting.MIN_SHEAR_INTERVAL
    length_digits = 3 # digits of a length in m that are kept in comparisons
    waste_digits = 2

    # numbers of the tables and reports
    length = Unit('m')
    section = Unit('cm', 100) # covers, spacings, overlaps
    table_section = Unit('m') # the same, in the exported tables
    piece_mass = Unit('kg')
    mass = Unit('t')
    stress = Unit('kg/cm²', 0.1, 1) # from tonf/m²
    volume = Unit('m³')
    moment = Unit('ton.m')

    def round_length(self, length: float) -> float:
        """the length of a bar as it is listed and cut"""
        return round(length, 2)

    def clean(self, length: float) -> float:
        """a length without the noise of floating point numbers"""
        return round(length, self.length_digits)

    def interval_num(self, width: float, interval: float) -> int:
        """the number of intervals that cover a width"""
        return math.ceil(round(width, 2) / interval)

    def shear_interval(self, area: float, density: float, max_interval: float) -> float:
        """the spacing of stirrups with this area for a steel density, rounded down"""
        return min(math.floor(100 * area / density) / 100, max_interval)

    # text

    def bar(self, diameter: float) -> str:
        """a bar size, e.g. 25"""
        return num(diameter)

    bar_column: Tuple[str, Optional[str]] = ('Diameter', 'mm') # the name and unit of bar_value

    def bar_value(self, diameter: float):
        """a bar size in a table"""
        return diameter

    def bar_label(self, diameter: float, sign: str = 'Ø') -> str:
        """a bar size that can stand alone, e.g. Ø25; sign is the diameter sign"""
        return sign + self.bar(diameter)

    def length_text(self, length: float, digits: int = 3, unit: bool = False) -> str:
        """the length of a bar or a part of the foundation; with unit, one that can stand alone"""
        return num(length, digits) + (' m' if unit else '')

    def spacing_text(self, length: float) -> str:
        return num(length * 100) + 'cm'

    def bars_text(self, number: int, diameter: float, length: float, sign: str = 'Ø') -> str:
        """a number of bars, e.g. 4Ø25-L=4.8"""
        return f"{number}{self.bar_label(diameter, sign)}-L={self.length_text(length, 2)}"

    def stirrups_text(self, legs: int, diameter: float, spacing: float, sign: str = 'Ø') -> str:
        """the stirrups of a shear type, e.g. 2Ø14@20cm"""
        return f'{legs}{self.bar_label(diameter, sign)}@{self.spacing_text(spacing)}'


METRIC = UnitSystem()


def _inches(eighths: int) -> str:
    whole, part = divmod(eighths, 8)
    if not part:
        return str(whole)
    divisor = math.gcd(part, 8)
    fraction = f'{part // divisor}/{8 // divisor}'
    return f'{whole} {fraction}' if whole else fraction


def feet_inches(length: float) -> str:
    """a length in m as feet and inches, to an eighth of an inch: 12'-6 1/2", or 8" below a foot"""
    eighths = round(abs(length) / INCH * 8)
    sign = '-' if length < 0 and eighths else ''
    feet, rest = divmod(eighths, 12 * 8)
    if not feet:
        return sign + _inches(rest) + '"'
    return f"{sign}{feet}'-{'0 ' if 0 < rest < 8 else ''}{_inches(rest)}\""


def inches(length: float) -> str:
    """a length in m in inches only, for spacings: 13 1/2\""""
    return _inches(round(length / INCH * 8)) + '"'


def _exact(length: float) -> float:
    """without the noise of the product, like the lengths rounded to these steps"""
    return round(length, 6)


class Imperial(UnitSystem):
    """US customary units and bar sizes"""
    name = 'imperial'
    title = 'Imperial (US)'
    # the nominal diameters of ASTM A615, in inches
    BARS: Dict[str, float] = {
        '#3': 0.375, '#4': 0.5, '#5': 0.625, '#6': 0.75, '#7': 0.875, '#8': 1.0, '#9': 1.128, '#10': 1.27, '#11': 1.41,
    }
    BAR_NAMES = {round(inches * 25.4, 4): name for name, inches in BARS.items()}
    bar_sizes = tuple(BAR_NAMES)

    length_steps = (_exact(3 * INCH), _exact(6 * INCH), _exact(FOOT))
    default_length_step = length_steps[0]
    stock_lengths = (_exact(40 * FOOT), _exact(60 * FOOT))
    ld_step = overlap_step = bend_step = INCH
    stirrup_step = INCH / 2
    min_rebar_gap = INCH
    min_shear_interval = _exact(6 * INCH)
    length_digits = 6
    waste_digits = 4

    length = Unit('ft', 1 / FOOT, 4)
    section = table_section = Unit('in', 1 / INCH, 3)
    piece_mass = Unit('lb', 1 / POUND, 1)
    mass = Unit('US ton', 1000 / POUND / 2000, 3)
    stress = Unit('psi', 1000 / POUND * INCH ** 2, 0) # from tonf/m²
    volume = Unit('yd³', 1 / (3 * FOOT) ** 3, 1)
    moment = Unit('kip-ft', 1 / POUND / FOOT, 2) # from tonf·m

    def round_length(self, length: float) -> float:
        return round(round(length / self.stirrup_step) * self.stirrup_step, 6)

    def interval_num(self, width: float, interval: float) -> int:
        return math.ceil(round(width / interval, 4)) # a width in feet often is a multiple of the interval

    def shear_interval(self, area: float, density: float, max_interval: float) -> float:
        step = INCH / 2
        return round(math.floor(min(area / density, max_interval) / step) * step, 6)

    def bar(self, diameter: float) -> str:
        return self.BAR_NAMES.get(round(diameter, 4), num(diameter / 25.4) + '"')

    def bar_label(self, diameter: float, sign: str = 'Ø') -> str:
        return self.bar(diameter)

    bar_column = ('Bar size', None)

    def bar_value(self, diameter: float):
        return self.bar(diameter)

    def length_text(self, length: float, digits: int = 3, unit: bool = False) -> str:
        return feet_inches(length)

    def spacing_text(self, length: float) -> str:
        return inches(length)

    def bars_text(self, number: int, diameter: float, length: float, sign: str = 'Ø') -> str:
        # 4-#8 x 15'-9", with a dash, as 4#8 is hard to read
        return f'{number}-{self.bar(diameter)} x {feet_inches(self.round_length(length))}'

    def stirrups_text(self, legs: int, diameter: float, spacing: float, sign: str = 'Ø') -> str:
        return f'{legs}-{self.bar(diameter)} @ {inches(spacing)}'


IMPERIAL = Imperial()
UNITS: Dict[str, UnitSystem] = {units.name: units for units in (METRIC, IMPERIAL)}
DEFAULT_UNITS = METRIC.name


def get_units(name: str = DEFAULT_UNITS) -> UnitSystem:
    try:
        return UNITS[name]
    except KeyError:
        raise ValueError(f"unknown units {name!r}, should be one of {', '.join(UNITS)}") from None


def units_of_config(config: Optional[Dict]) -> UnitSystem:
    return get_units((config or {}).get('units', DEFAULT_UNITS))


def units_of_output(data: Dict) -> UnitSystem:
    """the units of the "data" part of an output; outputs saved before there was a choice are metric"""
    return get_units(data.get('technical_spec', {}).get('units', DEFAULT_UNITS))


# --- the run ----------------------------------------------------------------------------------

_units: UnitSystem = METRIC
_stock_length: float = METRIC.stock_lengths[0]


def current() -> UnitSystem:
    """the units of the run"""
    return _units


def stock_length() -> float:
    """the longest bar of the run in m"""
    return _stock_length


def set_current(units: UnitSystem = METRIC, stock_length: Optional[float] = None) -> None:
    global _units, _stock_length
    _units = units
    _stock_length = units.stock_lengths[0] if stock_length is None else stock_length


@contextmanager
def using(units: UnitSystem, stock_length: Optional[float] = None) -> Iterator[None]:
    """the given units for a while, e.g. to ask a design code for a length"""
    previous = _units, _stock_length
    set_current(units, stock_length)
    try:
        yield
    finally:
        set_current(*previous)
