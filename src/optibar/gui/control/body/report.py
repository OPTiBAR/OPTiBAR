"""builds the text report of a result, shown in the results log and saved as the summary file."""
from typing import Dict, List, Optional, Sequence, Tuple
from optibar.core.optimization.cut import optimality_text, pattern_text
from optibar.core.codes import DEFAULT_CODE, code_of_output, get_code
from optibar.core.units import METRIC, UnitSystem, num, units_of_config, units_of_output

# each line is (tag, text), one line of text per item; the tags are styled by LogWindow:
#   INFO, SUCCESS, WARNING, ERROR   plain messages
#   HEADING, WARNING_HEADING        section titles
#   TABLE_HEAD, RULE, ROW, ROW_ALT, TOTAL   the lines of a table
Report = List[Tuple[str, str]]

COLUMN_GAP = '   '
DASH = '–'


def _is_number(value) -> bool:
    return isinstance(value, (int, float)) and not isinstance(value, bool)


def _cell(value, decimals: int) -> str:
    if isinstance(value, float):
        return f'{value:.{decimals}f}'
    return str(value)


def table(head: Sequence[str], rows: Sequence[Sequence], total: Optional[Sequence] = None, decimals: int = 3) -> Report:
    """a table without grid lines: bold header, a rule under it, striped rows and an optional total row.
    Numeric columns (numbers and dashes only) are right-aligned; floats get the given decimals."""
    body = [[_cell(v, decimals) for v in row] for row in rows]
    total_cells = [_cell(v, decimals) for v in total] if total is not None else None
    all_rows = [list(head)] + body + ([total_cells] if total_cells else [])
    widths = [max(len(row[i]) for row in all_rows) for i in range(len(head))]
    numeric = [
        all(_is_number(row[i]) or row[i] in ('-', DASH) for row in list(rows) + ([total] if total else []))
        and any(_is_number(row[i]) for row in list(rows) + ([total] if total else []))
        for i in range(len(head))
    ]

    def line(cells: Sequence[str]) -> str:
        return COLUMN_GAP.join(
            cell.rjust(widths[i]) if numeric[i] else cell.ljust(widths[i]) for i, cell in enumerate(cells))

    rule = '─' * (sum(widths) + len(COLUMN_GAP) * (len(widths) - 1))
    report = [('TABLE_HEAD', line(head)), ('RULE', rule)]
    for i, row in enumerate(body):
        report.append(('ROW_ALT' if i % 2 else 'ROW', line(row)))
    if total_cells:
        report += [('RULE', rule), ('TOTAL', line(total_cells))]
    report.append(('INFO', ''))
    return report


def _heading(title: str) -> Report:
    return [('HEADING', title), ('INFO', '')]


def _warning_table(title: str, head: Sequence[str], rows: Sequence[Sequence], decimals: int = 1) -> Report:
    return [('WARNING_HEADING', '⚠ ' + title), ('INFO', '')] + table(head, rows, decimals=decimals)


def calc_report(output: Dict) -> Report:
    if 'errors' in output:
        return [('ERROR', f"The minimum feasible total number of length types is {output['errors']['min_feasible_num']}")]

    units = units_of_output(output['data'])
    mass, section = units.mass, units.section
    report = _heading('Mass summary')
    # masses can come as int 0, show them like the others
    rebar = {kind: ({level: mass.of(float(v)) for level, v in value.items()} if isinstance(value, dict) else mass.of(float(value)))
             for kind, value in output['data']['summary']['rebar'].items()}
    level_sum = lambda level: sum(rebar[kind][level] for kind in ('typical', 'thermal', 'additional'))
    report += table(
        ["Type of rebars", f"Top ({mass.name})", f"Bottom ({mass.name})", f"Total ({mass.name})"],
        [
            ["Typical", rebar['typical']['top'], rebar['typical']['bottom'], rebar['typical']['top'] + rebar['typical']['bottom']],
            ["Thermal", rebar['thermal']['top'], rebar['thermal']['bottom'], rebar['thermal']['top'] + rebar['thermal']['bottom']],
            ["Additional", rebar['additional']['top'], rebar['additional']['bottom'], rebar['additional']['top'] + rebar['additional']['bottom']],
            ["Shear", DASH, DASH, rebar['shear']],
        ],
        total=["Total", level_sum('top'), level_sum('bottom'), level_sum('top') + level_sum('bottom') + rebar['shear']],
    )
    report += cutting_report(output['data'].get('cut', []), units=units)

    # warnings, a section with a table for each kind
    warnings = []
    warning_data = output.get('warnings', {})
    def gap_of(w): # a single bar has no gap
        return DASH if w['detail']['gap'] is None else section.of(w['detail']['gap'])
    if 'min_gap' in warning_data:
        rows = [[i + 1, w['strip_name'], w['level'], section.of(w['detail']['gap']), section.of(w['detail']['min_gap'])]
                for i, w in enumerate(warning_data['min_gap'])]
        warnings += _warning_table("Min gap warning", ['#', 'Strip', 'Level', f'Gap ({section.name})', f'Min gap ({section.name})'], rows)
    if 'min_ratio' in warning_data:
        rows = [[i + 1, w['strip_name'], w['level'], w['detail']['num'], w['detail']['min_num']]
                for i, w in enumerate(warning_data['min_ratio'])]
        spec = output['data']['technical_spec']
        min_ratio = code_of_output(spec).min_ratio_label(spec['material']['fc'], spec['material']['fy'])
        warnings += _warning_table(f"Ratio warning ({min_ratio})", ['#', 'Strip', 'Level', 'Bars', 'Min bars'], rows)
    if 'max_gap' in warning_data:
        rows = [[i + 1, w['strip_name'], w['level'], section.of(w['detail']['gap']), section.of(w['detail']['max_gap'])]
                for i, w in enumerate(warning_data['max_gap'])]
        warnings += _warning_table("Max spacing warning (centre to centre)", ['#', 'Strip', 'Level', f'Spacing ({section.name})', f'Max spacing ({section.name})'], rows)
    if 'ld_spacing' in warning_data:
        rows = [[i + 1, w['strip_name'], w['level'], gap_of(w), section.of(w['detail']['min_gap']),
                 section.of(w['detail']['cover']),
                 ', '.join(f"{units.bar_label(d)}: {section.of(ld):.0f}" for d, ld in zip(w['detail']['diameters'], w['detail']['ld']))]
                for i, w in enumerate(warning_data['ld_spacing'])]
        warnings += _warning_table("Longer Ld (clear spacing < 2 db or cover < db)",
                                   ['#', 'Strip', 'Level', f'Gap ({section.name})', f'2 db ({section.name})', f'Cover ({section.name})', f'Ld ({section.name})'], rows)
    if 'lap_spacing' in warning_data:
        rows = [[i + 1, w['strip_name'], w['level'], gap_of(w), section.of(w['detail']['min_gap']),
                 section.of(w['detail']['cover']),
                 ', '.join(f"{units.bar_label(d)}: {section.of(lap):.0f} (× {factor:g})"
                           for d, lap, factor in zip(w['detail']['diameters'], w['detail']['overlaps'], w['detail']['factors']))]
                for i, w in enumerate(warning_data['lap_spacing'])]
        warnings += _warning_table("Longer laps (small clear spacing, or top bars with a cover < 2 db)",
                                   ['#', 'Strip', 'Level', f'Gap ({section.name})', f'Min gap ({section.name})', f'Cover ({section.name})', f'Overlap ({section.name})'], rows)
    if 'lap_diameter' in warning_data:
        rows = [[i + 1, w['strip_name'], w['level'], ', '.join(units.bar_label(d) for d in w['detail']['diameters']), w['detail']['laps']]
                for i, w in enumerate(warning_data['lap_diameter'])]
        warnings += _warning_table("Bars too large to be lapped (weld or couple them)", ['#', 'Strip', 'Level', 'Bar', 'Laps'], rows)
    if 'bend_anchorage' in warning_data:
        rows = [[i + 1, w['strip_name'], w['level'], w['detail']['ends'], section.of(w['detail']['length']), section.of(w['detail']['min_length'])]
                for i, w in enumerate(warning_data['bend_anchorage'])]
        warnings += _warning_table("Bars too short at the side, even with a bend",
                                   ['#', 'Strip', 'Level', 'Bar ends', f'Shortest ({section.name})', f'Needed ({section.name})'], rows)
    if 'side_strength' in warning_data:
        rows = [[i + 1, w['strip_name'], w['level'], w['detail']['ends']] for i, w in enumerate(warning_data['side_strength'])]
        warnings += _warning_table("Bars needed at full strength at the end of the strip (check it in SAFE)",
                                   ['#', 'Strip', 'Level', 'Bar ends'], rows)
    if 'excess_stack' in warning_data:
        rows = [[i + 1, w['strip_name'], w['level'], ', '.join(map(str, w['excess_list']))]
                for i, w in enumerate(warning_data['excess_stack'])]
        warnings += _warning_table("Excess stack number", ['#', 'Strip', 'Level', 'Length types used'], rows)
    if warnings:
        report += _heading('Warnings') + warnings
    return report


def _bar_head(units: UnitSystem) -> str:
    name, unit = units.bar_column
    return f'{name} ({unit})' if unit else name


def _optimal_cell(plan: Dict) -> str:
    """the Optimal column: yes, or the fewest bars any plan could use; a dash for results saved
    before plans carried it"""
    if 'optimal' not in plan:
        return DASH
    return 'yes' if plan['optimal'] else f"no, ≥ {plan['lower_bound']}"


def cutting_report(plans: List[Dict], overview: bool = True, detailed: bool = False, units: UnitSystem = METRIC) -> Report:
    """bars and waste of the cutting plan per diameter, and whether it is optimal; with detailed, every
    pattern too"""
    if not plans:
        return []
    report = []
    if overview:
        stock = plans[0]['stock_length']
        report += _heading('Cutting plans')
        report += table(
            [_bar_head(units), f"Bars ({units.length_text(stock, unit=True)})", "Optimal", f"Waste ({units.length.name})", "Waste (%)", "Patterns"],
            [[units.bar_value(plan['diameter']), plan['bars'], _optimal_cell(plan), units.length.of(float(plan['waste'])), 100 * plan['waste_ratio'], len(plan['patterns'])]
             for plan in plans],
            decimals=1,
        )
    if detailed:
        unit = ' (m)' if units is METRIC else '' # feet and inches show theirs
        for plan in plans:
            optimality = optimality_text(plan)
            report += _heading(f"Cutting plan, {units.bar_column[0].lower()} {units.bar(plan['diameter'])}" + (f" ({optimality})" if optimality else ''))
            report += table(
                ['#', 'Bars', f'Pieces{unit}, position in the piece lists', f'Waste{unit}'],
                [[i, pattern['number'], pattern_text(pattern, units), units.length_text(pattern['waste'])]
                 for i, pattern in enumerate(plan['patterns'], start=1)],
            )
    return report


def analysis_report(results: List[Dict]) -> Report:
    data = diagram_data(results)
    unit = units_of_results(results).mass.name
    rows = []
    for stack_num in sorted(data.keys()):
        for total_num in sorted(data[stack_num].keys()):
            masses = {kind: float(mass) for kind, mass in data[stack_num][total_num].items()}
            rows.append([
                len(rows) + 1, stack_num, total_num,
                masses['thermal'], masses['typical'], masses['additional'],
                masses['thermal'] + masses['typical'] + masses['additional'],
            ])
    return _heading("Mass report") + table(
        ["#", 'Stack', 'Total', f'Thermal ({unit})', f'Typical ({unit})', f'Additional ({unit})', f'Total ({unit})'], rows)


def units_of_results(results: List[Dict]) -> UnitSystem:
    """the units of an analysis, the same for all its runs"""
    return units_of_output(next((r for r in results if r), {}))


def diagram_data(results: List[Dict]) -> Dict:
    """returns the rebar masses of each analysis run, keyed by stack and total number of types, in the
    mass unit of the results"""
    mass = units_of_results(results).mass
    output = {}
    for r in results:
        if r != {}:
            stack_num = r['technical_spec']['length_type']['stack']
            total_num = r['technical_spec']['length_type']['total']
            rebar = r['summary']['rebar']
            if stack_num not in output:
                output[stack_num] = {}
            output[stack_num][total_num] = {
                'additional': mass.of(rebar['additional']['top'] + rebar['additional']['bottom']),
                'typical': mass.of(rebar['typical']['top'] + rebar['typical']['bottom']),
                'thermal': mass.of(rebar['thermal']['top'] + rebar['thermal']['bottom']),
            }
    return output


def settings_report(config: Dict) -> Report:
    """the main calculation settings, for the head of the summary file"""
    type_number = config['type_number']
    def type_value(value):
        return f"{value['from']} to {value['to']}" if isinstance(value, dict) else str(value)
    units = units_of_config(config)
    section, length = units.section, units.length
    def short(value):
        return f'{section.of(value):.6g}'
    bar = _bar_head(units)
    diameter, min_length = config['diameter'], config['elimination']
    # the names, order and units of the window
    rows = [
        ['Design code', get_code(config.get('code', DEFAULT_CODE)).title],
        [f'Side cover ({section.name})', short(config['side_cover'])],
        [f'Length step ({section.name})', short(config.get('length_step', units.default_length_step))],
        [f'Typical, {bar}', units.bar(diameter['typical'])],
        [f'Typical, Interval ({section.name})', short(config['typical_arrangement']['value'])],
        [f'Additional, {bar}', units.bar(diameter['additional'])],
        [f'Additional, Min. length ({length.name})', f"{length.of(min_length['additional']):.6g}"],
        [f'Shear, {bar}', units.bar(diameter['shear'])],
        [f'Shear, Min. length ({length.name})', f"{length.of(min_length['shear']):.6g}"],
        ['Shear, Max. types', type_value(type_number['shear'])],
        [f'Thermal, {bar}', units.bar(diameter['thermal'])],
        ['Length types of the additional rebars, Total', type_value(type_number['total'])],
        ['Length types of the additional rebars, Stack', type_value(type_number['stack'])],
    ]
    # results saved before there was a choice don't have them
    if 'units' in config:
        rows.insert(1, ['Units', units.title])
    if 'stock_length' in config:
        rows.insert(1 + next(i for i, row in enumerate(rows) if row[0].startswith('Length step')),
                    [f'Stock length ({length.name})', num(length.of(config['stock_length']))])
    return _heading('Settings') + table(['Setting', 'Value'], rows)


def _tons(mass: float) -> str:
    return f'{mass:.2f}'


def calc_summary(output: Dict) -> List[Tuple[str, str, str, str]]:
    """the main numbers of a calculation, for the cards above the report: (caption, value, unit, note)"""
    if 'errors' in output:
        return []
    units = units_of_output(output['data'])
    unit = units.mass.name
    rebar = output['data']['summary']['rebar']
    level_total = lambda kind: units.mass.of(float(rebar[kind]['top']) + float(rebar[kind]['bottom']))
    longitudinal = sum(level_total(kind) for kind in ('typical', 'thermal', 'additional'))
    shear = units.mass.of(float(rebar['shear']))
    stats = [('Total steel', _tons(longitudinal + shear), unit, f'incl. {shear:.2f} {unit} shear')]
    stats.append(('Typical', _tons(level_total('typical')), unit, f"{100 * level_total('typical') / (longitudinal + shear or 1):.0f}% of the total"))
    if level_total('thermal'):
        stats.append(('Thermal', _tons(level_total('thermal')), unit, ''))
    stats.append(('Additional', _tons(level_total('additional')), unit, f"{100 * level_total('additional') / (longitudinal + shear or 1):.0f}% of the total"))
    plans = output['data'].get('cut', [])
    if plans:
        bars = sum(plan['bars'] for plan in plans)
        stock = sum(plan['bars'] * plan['stock_length'] for plan in plans)
        waste = sum(float(plan['waste']) for plan in plans)
        stats.append(('Cutting waste', f'{100 * waste / stock:.1f}' if stock else DASH, '%',
                      f"{bars} bars of {units.length_text(plans[0]['stock_length'], unit=True)}"))
    return stats


def analysis_summary(results: List[Dict]) -> List[Tuple[str, str, str, str]]:
    """the main numbers of an analysis: the runs, and the lightest of them"""
    data = diagram_data(results)
    unit = units_of_results(results).mass.name
    runs = [(sum(float(m) for m in masses.values()), float(masses['additional']), stack, total)
            for stack, by_total in data.items() for total, masses in by_total.items()]
    stats = [('Feasible runs', str(len(runs)), f'of {len(results)}', 'combinations solved')]
    if runs:
        mass, _, stack, total = min(runs)
        stats.append(('Lightest total', _tons(mass), unit, f'{total} types · stack {stack}'))
        additional, stack, total = min((r[1], r[2], r[3]) for r in runs)
        stats.append(('Lightest additional', _tons(additional), unit, f'{total} types · stack {stack}'))
        heaviest = max(r[0] for r in runs)
        stats.append(('Saving', _tons(heaviest - mass), unit, 'heaviest − lightest'))
    return stats
