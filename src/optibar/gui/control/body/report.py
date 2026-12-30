"""builds the text report of a result, shown in the results log and saved as the summary file."""
from typing import Dict, List, Optional, Sequence, Tuple
from optibar.core.optimization.cut import optimality_text, pattern_text
from optibar.core.codes import DEFAULT_CODE, code_of_output, get_code
from optibar.core.setting import LENGTH_STEP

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

    report = _heading('Mass summary')
    # masses can come as int 0, show them like the others
    rebar = {kind: ({level: float(v) for level, v in value.items()} if isinstance(value, dict) else float(value))
             for kind, value in output['data']['summary']['rebar'].items()}
    level_sum = lambda level: sum(rebar[kind][level] for kind in ('typical', 'thermal', 'additional'))
    report += table(
        ["Type of rebars", "Top (t)", "Bottom (t)", "Total (t)"],
        [
            ["Typical", rebar['typical']['top'], rebar['typical']['bottom'], rebar['typical']['top'] + rebar['typical']['bottom']],
            ["Thermal", rebar['thermal']['top'], rebar['thermal']['bottom'], rebar['thermal']['top'] + rebar['thermal']['bottom']],
            ["Additional", rebar['additional']['top'], rebar['additional']['bottom'], rebar['additional']['top'] + rebar['additional']['bottom']],
            ["Shear", DASH, DASH, rebar['shear']],
        ],
        total=["Total", level_sum('top'), level_sum('bottom'), level_sum('top') + level_sum('bottom') + rebar['shear']],
    )
    report += cutting_report(output['data'].get('cut', []))

    # warnings, a section with a table for each kind
    warnings = []
    warning_data = output.get('warnings', {})
    if 'min_gap' in warning_data:
        rows = [[i + 1, w['strip_name'], w['level'], w['detail']['gap'] * 100, w['detail']['min_gap'] * 100]
                for i, w in enumerate(warning_data['min_gap'])]
        warnings += _warning_table("Min gap warning", ['#', 'Strip', 'Level', 'Gap (cm)', 'Min gap (cm)'], rows)
    if 'min_ratio' in warning_data:
        rows = [[i + 1, w['strip_name'], w['level'], w['detail']['num'], w['detail']['min_num']]
                for i, w in enumerate(warning_data['min_ratio'])]
        spec = output['data']['technical_spec']
        min_ratio = code_of_output(spec).min_ratio_label(spec['material']['fc'], spec['material']['fy'])
        warnings += _warning_table(f"Ratio warning ({min_ratio})", ['#', 'Strip', 'Level', 'Bars', 'Min bars'], rows)
    if 'max_gap' in warning_data:
        rows = [[i + 1, w['strip_name'], w['level'], w['detail']['gap'] * 100, w['detail']['max_gap'] * 100]
                for i, w in enumerate(warning_data['max_gap'])]
        warnings += _warning_table("Max gap warning", ['#', 'Strip', 'Level', 'Gap (cm)', 'Max gap (cm)'], rows)
    if 'ld_spacing' in warning_data:
        rows = [[i + 1, w['strip_name'], w['level'], w['detail']['gap'] * 100, w['detail']['min_gap'] * 100,
                 w['detail']['cover'] * 100,
                 ', '.join(f"Ø{d}: {ld * 100:.0f}" for d, ld in zip(w['detail']['diameters'], w['detail']['ld']))]
                for i, w in enumerate(warning_data['ld_spacing'])]
        warnings += _warning_table("Longer Ld (clear spacing < 2 db or cover < db)",
                                   ['#', 'Strip', 'Level', 'Gap (cm)', '2 db (cm)', 'Cover (cm)', 'Ld (cm)'], rows)
    if 'excess_stack' in warning_data:
        rows = [[i + 1, w['strip_name'], w['level'], ', '.join(map(str, w['excess_list']))]
                for i, w in enumerate(warning_data['excess_stack'])]
        warnings += _warning_table("Excess stack number", ['#', 'Strip', 'Level', 'Length types used'], rows)
    if warnings:
        report += _heading('Warnings') + warnings
    return report


def _optimal_cell(plan: Dict) -> str:
    """the Optimal column: yes, or the fewest bars any plan could use; a dash for results saved
    before plans carried it"""
    if 'optimal' not in plan:
        return DASH
    return 'yes' if plan['optimal'] else f"no, ≥ {plan['lower_bound']}"


def cutting_report(plans: List[Dict], overview: bool = True, detailed: bool = False) -> Report:
    """bars and waste of the cutting plan per diameter, and whether it is optimal; with detailed, every
    pattern too"""
    if not plans:
        return []
    report = []
    if overview:
        stock = plans[0]['stock_length']
        report += _heading('Cutting plans')
        report += table(
            ["Diameter (mm)", f"Bars ({stock:g} m)", "Optimal", "Waste (m)", "Waste (%)", "Patterns"],
            [[plan['diameter'], plan['bars'], _optimal_cell(plan), float(plan['waste']), 100 * plan['waste_ratio'], len(plan['patterns'])]
             for plan in plans],
            decimals=1,
        )
    if detailed:
        for plan in plans:
            optimality = optimality_text(plan)
            report += _heading(f"Cutting plan, diameter {plan['diameter']}" + (f" ({optimality})" if optimality else ''))
            report += table(
                ['#', 'Bars', 'Pieces (m), position in the piece lists', 'Waste (m)'],
                [[i, pattern['number'], pattern_text(pattern), f"{pattern['waste']:g}"]
                 for i, pattern in enumerate(plan['patterns'], start=1)],
            )
    return report


def analysis_report(results: List[Dict]) -> Report:
    data = diagram_data(results)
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
        ["#", 'Stack', 'Total', 'Thermal (t)', 'Typical (t)', 'Additional (t)', 'Total (t)'], rows)


def diagram_data(results: List[Dict]) -> Dict:
    """returns the rebar masses of each analysis run, keyed by stack and total number of types"""
    output = {}
    for r in results:
        if r != {}:
            stack_num = r['technical_spec']['length_type']['stack']
            total_num = r['technical_spec']['length_type']['total']
            rebar = r['summary']['rebar']
            if stack_num not in output:
                output[stack_num] = {}
            output[stack_num][total_num] = {
                'additional': rebar['additional']['top'] + rebar['additional']['bottom'],
                'typical': rebar['typical']['top'] + rebar['typical']['bottom'],
                'thermal': rebar['thermal']['top'] + rebar['thermal']['bottom'],
            }
    return output


def settings_report(config: Dict) -> Report:
    """the main calculation settings, for the head of the summary file"""
    type_number = config['type_number']
    def type_value(value):
        return f"{value['from']} to {value['to']}" if isinstance(value, dict) else str(value)
    def centimeters(value):
        return f'{100 * value:.6g}'
    diameter, min_length = config['diameter'], config['elimination']
    # the names, order and units of the window
    rows = [
        ['Design code', get_code(config.get('code', DEFAULT_CODE)).title],
        ['Side cover (cm)', centimeters(config['side_cover'])],
        ['Length step (cm)', centimeters(config.get('length_step', LENGTH_STEP))],
        ['Typical, Diameter (mm)', str(diameter['typical'])],
        ['Typical, Interval (cm)', centimeters(config['typical_arrangement']['value'])],
        ['Additional, Diameter (mm)', str(diameter['additional'])],
        ['Additional, Min. length (m)', f"{min_length['additional']:.6g}"],
        ['Shear, Diameter (mm)', str(diameter['shear'])],
        ['Shear, Min. length (m)', f"{min_length['shear']:.6g}"],
        ['Shear, Max. types', type_value(type_number['shear'])],
        ['Thermal, Diameter (mm)', str(diameter['thermal'])],
        ['Length types of the additional rebars, Total', type_value(type_number['total'])],
        ['Length types of the additional rebars, Stack', type_value(type_number['stack'])],
    ]
    return _heading('Settings') + table(['Setting', 'Value'], rows)


def _tons(mass: float) -> str:
    return f'{mass:.2f}'


def calc_summary(output: Dict) -> List[Tuple[str, str, str, str]]:
    """the main numbers of a calculation, for the cards above the report: (caption, value, unit, note)"""
    if 'errors' in output:
        return []
    rebar = output['data']['summary']['rebar']
    level_total = lambda kind: float(rebar[kind]['top']) + float(rebar[kind]['bottom'])
    longitudinal = sum(level_total(kind) for kind in ('typical', 'thermal', 'additional'))
    shear = float(rebar['shear'])
    stats = [('Total steel', _tons(longitudinal + shear), 't', f'incl. {shear:.2f} t shear')]
    stats.append(('Typical', _tons(level_total('typical')), 't', f"{100 * level_total('typical') / (longitudinal + shear or 1):.0f}% of the total"))
    if level_total('thermal'):
        stats.append(('Thermal', _tons(level_total('thermal')), 't', ''))
    stats.append(('Additional', _tons(level_total('additional')), 't', f"{100 * level_total('additional') / (longitudinal + shear or 1):.0f}% of the total"))
    plans = output['data'].get('cut', [])
    if plans:
        bars = sum(plan['bars'] for plan in plans)
        stock = sum(plan['bars'] * plan['stock_length'] for plan in plans)
        waste = sum(float(plan['waste']) for plan in plans)
        stats.append(('Cutting waste', f'{100 * waste / stock:.1f}' if stock else DASH, '%',
                      f"{bars} bars of {plans[0]['stock_length']:g} m"))
    return stats


def analysis_summary(results: List[Dict]) -> List[Tuple[str, str, str, str]]:
    """the main numbers of an analysis: the runs, and the lightest of them"""
    data = diagram_data(results)
    runs = [(sum(float(m) for m in masses.values()), float(masses['additional']), stack, total)
            for stack, by_total in data.items() for total, masses in by_total.items()]
    stats = [('Feasible runs', str(len(runs)), f'of {len(results)}', 'combinations solved')]
    if runs:
        mass, _, stack, total = min(runs)
        stats.append(('Lightest total', _tons(mass), 't', f'{total} types · stack {stack}'))
        additional, stack, total = min((r[1], r[2], r[3]) for r in runs)
        stats.append(('Lightest additional', _tons(additional), 't', f'{total} types · stack {stack}'))
        heaviest = max(r[0] for r in runs)
        stats.append(('Saving', _tons(heaviest - mass), 't', 'heaviest − lightest'))
    return stats
