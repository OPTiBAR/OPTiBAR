"""prepares a result for export: format-neutral tables of plain values, built once, written by the writers.

The input is the saved result, the dictionary that Save Results writes to its JSON file:
{"optibar_version", "created", "input_file", "calc_type", "config", "result"}. So the tables can be made
right after a calculation, or later from a results file.

Values are numbers, strings, booleans or None (an empty cell), never formatted text, so a spreadsheet
can sum and sort them. Units are in the columns, not in the values. Lengths are in m, masses of piece
lists in kg and of summaries in t, as in the drawing and the report; for a result in imperial units in
decimal ft (covers, overlaps and spacings in inches), lb and US tons, with the bar sizes as #3 to #11.
"""
from __future__ import annotations
import math
from dataclasses import dataclass, field
from typing import Any, Dict, Iterable, List, Optional

from optibar.core.optimization.cut import LABEL_PREFIX, WASTE_LABEL, pattern_text
from optibar.core.setting import STEEL_DENSITY
from optibar.core.codes import code_of_output, get_code
from optibar.core.units import METRIC, UnitSystem, get_units, units_of_config, units_of_output

SHAPES = {'no_side': 'straight', 'one_side': 'bent at one end', 'two_side': 'bent at both ends'}
REBAR_TYPES = (('typical', 'Typical Rebars'), ('thermal', 'Thermal Rebars'), ('additional', 'Additional Rebars'))


@dataclass
class Column:
    name: str
    unit: Optional[str] = None

    @property
    def label(self) -> str:
        """the header of the column: the name with its unit"""
        return f'{self.name} ({self.unit})' if self.unit else self.name


@dataclass
class Table:
    name: str
    columns: List[Column]
    rows: List[List[Any]] = field(default_factory=list)

    def __post_init__(self) -> None:
        names = [c.name for c in self.columns]
        if len(set(names)) != len(names):
            raise ValueError(f'the columns of {self.name} need distinct names: {names}')

    def records(self) -> List[Dict[str, Any]]:
        """the rows as dictionaries keyed by column name"""
        return [dict(zip((c.name for c in self.columns), row)) for row in self.rows]


@dataclass
class Tables:
    """a prepared result: what it is (meta) and its tables, in the order to show them"""
    meta: Dict[str, Any]
    tables: List[Table]

    def __getitem__(self, name: str) -> Table:
        return next(t for t in self.tables if t.name == name)

    def names(self) -> List[str]:
        return [t.name for t in self.tables]


def columns(*specs) -> List[Column]:
    """columns from names, or (name, unit) pairs"""
    return [Column(*spec) if isinstance(spec, tuple) else Column(spec) for spec in specs]


def bar_mass_kg(diameter_mm: float, length: float, number: int) -> float:
    """mass of a number of bars in kg, with the density the engine uses"""
    area = math.pi * diameter_mm ** 2 / 4 / 1e6 # m²
    return area * length * number * STEEL_DENSITY * 1000


def prepare(saved: Dict) -> Tables:
    """the tables of a saved result: a computation, an infeasible computation or an analysis"""
    meta = {
        'OPTiBAR version': saved.get('optibar_version'),
        'Created': saved.get('created'),
        'Input file': saved.get('input_file'),
        'Type': saved['calc_type'],
    }
    config, result = saved.get('config') or {}, saved['result']
    units = units_of_config(config)
    if saved['calc_type'] != 'analysis' and 'data' in result:
        units = units_of_output(result['data'])
    tables = [_settings(config, units)]
    if saved['calc_type'] == 'analysis':
        tables.append(_analysis(result, config, units))
    elif 'errors' in result:
        tables.append(_errors(result['errors']))
    else:
        tables += _calculation(result['data'], result.get('warnings', {}), units)
    return Tables(meta, tables)


# --- settings ---------------------------------------------------------------------------------

# the settings as the window names them, in its order, with what they measure; the keys are those of the config
SETTING_NAMES = {
    'code': ('Design code', None),
    'units': ('Units', None),
    'side_cover': ('Side cover', 'section'),
    'length_step': ('Length step', 'section'),
    'stock_length': ('Stock length', 'length'),
    'diameter.typical': ('Typical, Diameter', 'bar'),
    'typical_arrangement.value': ('Typical, Interval', 'section'),
    'diameter.additional': ('Additional, Diameter', 'bar'),
    'elimination.additional': ('Additional, Min. length', 'length'),
    'diameter.shear': ('Shear, Diameter', 'bar'),
    'elimination.shear': ('Shear, Min. length', 'length'),
    'type_number.shear': ('Shear, Max. types', None),
    'diameter.thermal': ('Thermal, Diameter', 'bar'),
    'type_number.total': ('Length types of the additional rebars, Total', None),
    'type_number.total.from': ('Length types of the additional rebars, Total, From', None),
    'type_number.total.to': ('Length types of the additional rebars, Total, To', None),
    'type_number.stack': ('Length types of the additional rebars, Stack', None),
    'type_number.stack.from': ('Length types of the additional rebars, Stack, From', None),
    'type_number.stack.to': ('Length types of the additional rebars, Stack, To', None),
    'special_lengths.diameters': ('Special lengths, Diameters', 'bar'),
    'special_lengths.ld.bottom': ('Special lengths, Ld, Bottom', 'section'),
    'special_lengths.ld.top': ('Special lengths, Ld, Top', 'section'),
    'special_lengths.overlap.bottom': ('Special lengths, Overlap, Bottom', 'section'),
    'special_lengths.overlap.top': ('Special lengths, Overlap, Top', 'section'),
    'special_lengths.bend.B90': ('Special lengths, Bend, 90°', 'section'),
    'special_lengths.bend.B135': ('Special lengths, Bend, 135°', 'section'),
}


def _flatten(config: Dict, prefix: str = '') -> Iterable[tuple]:
    for key, value in config.items():
        name = f'{prefix}{key}'
        if isinstance(value, dict):
            yield from _flatten(value, name + '.')
        elif isinstance(value, (list, tuple)):
            yield name, list(value)
        elif value is None or isinstance(value, (int, float, str, bool)):
            yield name, value
        else:
            yield name, str(value)


def _setting(value: Any, quantity: Optional[str], units: UnitSystem) -> List[Any]:
    """the value of a setting in its unit, and the unit"""
    convert, unit = {
        None: (lambda v: v, None),
        'bar': (units.bar_value, units.bar_column[1]),
        'length': (units.length.of, units.length.name),
        'section': (units.table_section.of, units.table_section.name),
    }[quantity]
    if isinstance(value, list):
        return [', '.join(str(convert(v)) for v in value), unit]
    return [convert(value), unit]


def _settings(config: Dict, units: UnitSystem) -> Table:
    table = Table('Settings', columns('Setting', 'Value', 'Unit'))
    typical = dict(config.get('typical_arrangement') or {})
    exceptions = typical.pop('exceptions', None) or [] # the typical rebars of single strips
    if typical.get('method') == 'INTERVAL': # the name of the value tells it
        del typical['method']
    settings = dict(_flatten({**config, 'typical_arrangement': typical}))
    if 'code' in settings:
        settings['code'] = get_code(settings['code']).title
    if 'units' in settings:
        settings['units'] = get_units(settings['units']).title
    for key, (name, quantity) in SETTING_NAMES.items():
        if key in settings:
            table.rows.append([name, *_setting(settings.pop(key), quantity, units)])
    # a setting the window doesn't have keeps its key
    table.rows += [[key, *_setting(value, None, units)] for key, value in settings.items()]
    for item in exceptions:
        strip = f"Strips, {item['strip_name']} {item['level']}"
        is_interval = item['method'] == 'INTERVAL'
        table.rows.append([f"{strip}, {'Interval' if is_interval else 'Number'}", *_setting(item['value'], 'section' if is_interval else None, units)])
        table.rows.append([f'{strip}, Diameter', *_setting(item['diameter'], 'bar', units)])
    return table


# --- computation ------------------------------------------------------------------------------

def _calculation(data: Dict, warnings: Dict, units: UnitSystem) -> List[Table]:
    return [
        _mass_summary(data['summary'], units),
        *(_piece_list(title, data['pieces'].get(kind, []), LABEL_PREFIX[kind], units) for kind, title in REBAR_TYPES),
        _shear_piece_list(data['pieces'].get('shear', []), units),
        _shear_types(data.get('shear_types', []), units),
        _cutting_plans(data.get('cut', []), units),
        _cutting_patterns(data.get('cut', []), units),
        _bars(data['strips'], units),
        _shear_zones(data['strips'], units),
        _specifications(data['technical_spec'], data['summary'], units),
        _rebar_specifications(data['technical_spec']['rebars'], units),
        _warnings(warnings, data['technical_spec'], units),
    ]


def _mass_summary(summary: Dict, units: UnitSystem) -> Table:
    rebar = summary['rebar']
    masses = lambda *tons: [units.mass.of(value) for value in tons]
    table = Table('Mass Summary', columns('Type', ('Top', units.mass.name), ('Bottom', units.mass.name), ('Total', units.mass.name)))
    for kind in ('typical', 'thermal', 'additional'):
        top, bottom = float(rebar[kind]['top']), float(rebar[kind]['bottom'])
        table.rows.append([kind.capitalize(), *masses(top, bottom, round(top + bottom, 3))])
    table.rows.append(['Shear', None, None, *masses(float(rebar['shear']))])
    top, bottom = (sum(float(rebar[kind][level]) for kind in ('typical', 'thermal', 'additional')) for level in ('top', 'bottom'))
    table.rows.append(['Total', *masses(round(top, 3), round(bottom, 3), round(top + bottom + float(rebar['shear']), 3))])
    return table


def _piece_list(title: str, pieces: List[Dict], prefix: str, units: UnitSystem) -> Table:
    """one row per piece and bend shape, numbered like the piece lists of the drawing (T1, A3, ...)"""
    table = Table(title, columns('Position', units.bar_column, 'Shape', 'Number', ('Length', units.length.name), ('Weight', units.piece_mass.name)))
    for piece in pieces:
        for shape in SHAPES:
            number = piece['bend'][shape]
            if number:
                position = f'{prefix}{len(table.rows) + 1}'
                weight = units.piece_mass.of(bar_mass_kg(piece['diameter'], piece['length'], number), 1)
                table.rows.append([position, units.bar_value(piece['diameter']), SHAPES[shape], number, units.length.of(piece['length']), weight])
    return table


def _shear_piece_list(pieces: List[Dict], units: UnitSystem) -> Table:
    table = Table('Shear Rebars', columns('Position', units.bar_column, 'Number', ('Length', units.length.name), ('Weight', units.piece_mass.name)))
    for row, piece in enumerate(pieces, start=1):
        weight = units.piece_mass.of(bar_mass_kg(piece['diameter'], piece['length'], piece['number']), 1)
        table.rows.append([f"{LABEL_PREFIX['shear']}{row}", units.bar_value(piece['diameter']), piece['number'], units.length.of(piece['length']), weight])
    return table


def _shear_types(shear_types: List[Dict], units: UnitSystem) -> Table:
    table = Table('Shear Types', columns('Type', units.bar_column, 'Legs', ('Spacing', units.table_section.name)))
    for shear_type in shear_types:
        table.rows.append([int(shear_type['id']), units.bar_value(shear_type['diameter']), shear_type['number'], units.table_section.of(shear_type['interval'])])
    return table


def _cutting_plans(plans: List[Dict], units: UnitSystem) -> Table:
    table = Table('Cutting Plans', columns(
        units.bar_column, ('Stock length', units.length.name), 'Bars', 'Optimal', 'Lower bound', ('Waste', units.length.name), ('Waste share', '%'), 'Patterns'))
    for plan in plans:
        table.rows.append([
            units.bar_value(plan['diameter']), units.length.of(plan['stock_length']), plan['bars'], plan.get('optimal'), plan.get('lower_bound'),
            units.length.of(float(plan['waste']), 2), round(100 * plan['waste_ratio'], 1), len(plan['patterns']),
        ])
    return table


def _cutting_patterns(plans: List[Dict], units: UnitSystem) -> Table:
    """one row per pattern; the pieces are grouped, with their position in the piece lists"""
    table = Table('Cutting Patterns', columns(
        units.bar_column, 'Pattern', 'Bars', 'Pieces', ('Used', units.length.name), ('Waste', units.length.name)))
    for plan in plans:
        for number, pattern in enumerate(plan['patterns'], start=1):
            used = sum(p['length'] for p in pattern['pieces'] if p['label'] != [WASTE_LABEL])
            table.rows.append([units.bar_value(plan['diameter']), number, pattern['number'], pattern_text(pattern, units), units.length.of(used, 2), units.length.of(pattern['waste'])])
    return table


def _bars(strips: List[Dict], units: UnitSystem) -> Table:
    """every bar along every strip: typical rebars, and additional ones by row; a bar longer than the
    stock length is spliced from several pieces, one row each"""
    table = Table('Bars', columns(
        'Strip', 'Level', 'Kind', 'Row', 'Piece', 'Number', units.bar_column,
        ('Start', units.length.name), ('End', units.length.name), ('Length', units.length.name), ('Bend at start', units.table_section.name), ('Bend at end', units.table_section.name), 'Spliced'))

    def add(strip, level, kind, row, piece, bunch, spliced):
        if bunch['number'] == 0:
            return
        start, end = bunch['stations']
        table.rows.append([
            strip['name'], level, kind, row, piece, bunch['number'], units.bar_value(bunch['diameter']),
            units.length.of(start, 3), units.length.of(end, 3), units.length.of(end - start, 3),
            units.table_section.of(bunch['bends'][0]), units.table_section.of(bunch['bends'][1]), spliced,
        ])

    for strip in strips:
        mesh = strip['mesh']
        for level in ('top', 'bottom'):
            for bunch in mesh['typical'][level]:
                add(strip, level, 'typical', None, None, bunch, False)
            for row_number, row in enumerate(mesh['additional'][level], start=1):
                for piece in row:
                    for k, bunch in enumerate(piece, start=1):
                        add(strip, level, 'additional', row_number, k, bunch, len(piece) > 1)
    return table


def _shear_zones(strips: List[Dict], units: UnitSystem) -> Table:
    table = Table('Shear Zones', columns('Strip', 'Type', ('Start', units.length.name), ('End', units.length.name), ('Length', units.length.name)))
    for strip in strips:
        for zone in strip['shear_zones']:
            start, end = zone['period']
            table.rows.append([strip['name'], int(zone['id']), units.length.of(start, 3), units.length.of(end, 3), units.length.of(end - start, 3)])
    return table


def _specifications(spec: Dict, summary: Dict, units: UnitSystem) -> Table:
    """materials, covers, numbers of length types and the concrete volume"""
    table = Table('Specifications', columns('Item', 'Value', 'Unit'))
    material, covers = spec['material'], spec['covers']
    code = code_of_output(spec)
    table.rows += [
        ['Design code', code.title, None],
        [f"Concrete strength {code.concrete_strength_symbol}", units.stress.of(material['fc']), units.stress.name],
        ['Steel yield strength fy', units.stress.of(material['fy']), units.stress.name],
        ['Side cover', units.table_section.of(covers['side']), units.table_section.name],
        ['Top cover', units.table_section.of(covers['top']), units.table_section.name],
        ['Bottom cover', units.table_section.of(covers['bottom']), units.table_section.name],
        ['Length types per stack', spec['length_type']['stack'], None],
        ['Length types in total', spec['length_type']['total'], None],
        ['Concrete volume', units.volume.of(summary['concrete']), units.volume.name],
    ]
    return table


def _rebar_specifications(rebars: List[Dict], units: UnitSystem) -> Table:
    table = Table('Rebar Specifications', columns(
        units.bar_column, ('Bend 90°', units.table_section.name), ('Bend 135°', units.table_section.name), ('Ld top', units.table_section.name), ('Ld bottom', units.table_section.name),
        ('Overlap top', units.table_section.name), ('Overlap bottom', units.table_section.name)))
    section = units.table_section.of
    for rebar in rebars:
        table.rows.append([
            units.bar_value(rebar['diameter']), section(rebar['bend']['B90']), section(rebar['bend']['B135']),
            section(rebar['Ld']['top']), section(rebar['Ld']['bottom']),
            section(rebar['overlap']['top']), section(rebar['overlap']['bottom']),
        ])
    return table


# warning key: (name, value and limit keys of its detail, unit; None for a length). The limit can be None
WARNINGS = {
    'min_gap': ('Min gap', 'gap', 'min_gap', None),
    'max_gap': ('Max spacing, centre to centre', 'gap', 'max_gap', None),
    'min_ratio': ('Ratio ({})', 'num', 'min_num', 'bars'), # {}: the minimum steel of the design code
    'ld_spacing': ('Longer Ld, close spacing or small cover', 'gap', 'min_gap', None),
    'lap_spacing': ('Longer laps, close spacing or small cover', 'gap', 'min_gap', None),
    'lap_diameter': ('Bars too large to be lapped', 'laps', None, 'laps'),
    'bend_anchorage': ('Length before the bend at the side', 'length', 'min_length', None),
    'side_strength': ('Full strength needed at the end of the strip', 'ends', None, 'bar ends'),
}


def _warnings(warnings: Dict, spec: Dict, units: UnitSystem = METRIC) -> Table:
    """the warnings of the report: value against the limit; for an excess stack, the length types used"""
    table = Table('Warnings', columns('Warning', 'Strip', 'Level', 'Value', 'Limit', 'Unit'))
    min_ratio = code_of_output(spec).min_ratio_label(spec['material']['fc'], spec['material']['fy'])
    for key, (name, value, limit, unit) in WARNINGS.items():
        name = name.format(min_ratio)
        convert = units.table_section.of if unit is None else (lambda v: v)
        for w in warnings.get(key, []):
            table.rows.append([name, w['strip_name'], w['level'], None if w['detail'][value] is None else convert(w['detail'][value]), convert(w['detail'][limit]) if limit else None, unit or units.table_section.name])
    for w in warnings.get('excess_stack', []):
        table.rows.append(['Excess stack number', w['strip_name'], w['level'], ', '.join(map(str, w['excess_list'])), None, 'length types'])
    return table


def _errors(errors: Dict) -> Table:
    table = Table('Errors', columns('Error', 'Value'))
    if 'min_feasible_num' in errors:
        table.rows.append(['The total number of length types is too small; the minimum feasible is', errors['min_feasible_num']])
    return table


# --- analysis ---------------------------------------------------------------------------------

def _analysis(results: List[Dict], config: Dict, units: UnitSystem) -> Table:
    """the masses of every combination of stack and total; empty for a combination that isn't feasible.
    The total mass leaves out the shear rebars, as the report and the diagram of the app do."""
    table = Table('Analysis', columns(
        'Stack', 'Total', 'Feasible', ('Typical', units.mass.name), ('Thermal', units.mass.name), ('Additional', units.mass.name), ('Total mass', units.mass.name), ('Shear', units.mass.name)))
    type_number = config.get('type_number', {})
    pairs = None
    if isinstance(type_number.get('stack'), dict) and isinstance(type_number.get('total'), dict):
        pairs = [(stack, total)
                 for stack in range(type_number['stack']['from'], type_number['stack']['to'] + 1)
                 for total in range(type_number['total']['from'], type_number['total']['to'] + 1)]
        if len(pairs) != len(results):
            pairs = None
    for i, data in enumerate(results):
        if data:
            length_type = data['technical_spec']['length_type']
            rebar = data['summary']['rebar']
            masses = [round(float(rebar[k]['top']) + float(rebar[k]['bottom']), 3) for k in ('typical', 'thermal', 'additional')]
            table.rows.append([length_type['stack'], length_type['total'], True,
                               *(units.mass.of(mass) for mass in (*masses, round(sum(masses), 3), float(rebar['shear'])))])
        elif pairs:
            table.rows.append([*pairs[i], False, None, None, None, None, None])
    return table
