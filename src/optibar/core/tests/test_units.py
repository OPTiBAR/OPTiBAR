"""detailing in imperial units: rounding, bar sizes, stock lengths, and how the outputs write them"""
import copy
import json
import math

import ezdxf
import pytest
from jsonschema import Draft7Validator

from optibar.core import units as units_module
from optibar.core.codes import get_code
from optibar.core.codes.aci318 import grade_factor
from optibar.core.components.config import Config
from optibar.core.components.utilities import round_down, round_up
from optibar.core.export import prepare
from optibar.core.run import run_analysis, run_calculation
from optibar.core.sketch.dxf import DxfDrawing
from optibar.core.sketch.sketch import Sketch
from optibar.core.tests.conftest import SCHEMA_PATH
from optibar.core.units import FOOT, IMPERIAL, INCH, METRIC, feet_inches, inches, using

CONFIG = {
    "units": "imperial",
    "diameter": {"additional": 25.4, "shear": 12.7, "thermal": 12.7, "typical": 19.05},
    "elimination": {"additional": 0.1524, "shear": 1.8288},
    "type_number": {"shear": 4, "stack": 2, "total": 20},
    "side_cover": 0.0508,
    "typical_arrangement": {"method": "INTERVAL", "value": 0.2032, "exceptions": []},
}


def is_multiple(value: float, step: float) -> bool:
    return abs(value / step - round(value / step)) < 1e-4


@pytest.fixture(scope='module')
def parsed():
    with open(SCHEMA_PATH.parent.joinpath('tests', 'data_files', 'parsed_data.json'), 'r') as file:
        return json.load(file)


@pytest.fixture(scope='module', params=IMPERIAL.stock_lengths, ids=['40ft', '60ft'])
def result(request, parsed):
    config = dict(CONFIG, stock_length=request.param)
    return config, run_calculation(parsed, config)


@pytest.mark.parametrize('length, text', [
    (0, '0"'), (8 * INCH, '8"'), (FOOT, "1'-0\""), (12.5 * FOOT, "12'-6\""), (40 * FOOT, "40'-0\""),
    (12 * FOOT + 6.5 * INCH, "12'-6 1/2\""), (FOOT + 0.5 * INCH, "1'-0 1/2\""), (0.75 * INCH, '3/4"'),
    (11.99 * INCH, "1'-0\""), (-18 * INCH, "-1'-6\""),
])
def test_feet_inches(length, text):
    assert feet_inches(length) == text


def test_inches():
    assert inches(14 * INCH) == '14"'
    assert inches(6.5 * INCH) == '6 1/2"'


def test_multiples_of_a_step_stay():
    """a whole number of inches is not rounded to the next one by the noise of its floating point number"""
    for step in (INCH / 2, INCH, *IMPERIAL.length_steps):
        for n in range(1, 400):
            assert round_up(n * step, step) == round_down(n * step, step) == pytest.approx(n * step, abs=1e-6)
            assert round_up((n + 0.01) * step, step) == pytest.approx((n + 1) * step, abs=1e-6)


def test_intervals():
    assert IMPERIAL.interval_num(10 * FOOT, FOOT) == 10
    assert IMPERIAL.interval_num(10 * FOOT + INCH, FOOT) == 11


def test_bar_sizes():
    """areas and masses of ASTM A615, which rounds them"""
    table = {'#3': (0.11, 0.376), '#4': (0.20, 0.668), '#5': (0.31, 1.043), '#6': (0.44, 1.502), '#7': (0.60, 2.044),
             '#8': (0.79, 2.670), '#9': (1.00, 3.400), '#10': (1.27, 4.303), '#11': (1.56, 5.313)}
    assert [IMPERIAL.bar(d) for d in IMPERIAL.bar_sizes] == list(table)
    for diameter in IMPERIAL.bar_sizes:
        area, pounds_per_foot = table[IMPERIAL.bar(diameter)]
        assert math.pi * (diameter / 25.4) ** 2 / 4 == pytest.approx(area, abs=0.006)
        mass = math.pi * (diameter / 1000) ** 2 / 4 * 7850 * FOOT
        assert IMPERIAL.piece_mass.of(mass * 1000) / 1000 == pytest.approx(pounds_per_foot, rel=0.003)


def test_conversions():
    assert IMPERIAL.stress.of(units_module.POUND / 1000 / INCH ** 2 * 60000) == 60000 # psi
    assert IMPERIAL.mass.of(0.90718474) == 1 # US ton
    assert IMPERIAL.volume.of(0.764554858 * 10) == 10 # yd³
    assert IMPERIAL.moment.of(1) == 7.23 # kip-ft per tonf·m
    assert METRIC.length.of(1.23456) == 1.23456


def test_grade_80():
    """Grade 60, 80 and 100 are the grades 420, 550 and 690 of table 25.4.2.5"""
    mpa = lambda ksi: ksi * 6.894757
    assert [grade_factor(mpa(ksi)) for ksi in (60, 80, 100)] == [1.0, 1.15, 1.3]


def test_code_lengths_are_whole_inches():
    fc, fy = 4000 / IMPERIAL.stress.factor, 60000 / IMPERIAL.stress.factor
    code = get_code('ACI318')
    with using(IMPERIAL):
        for diameter in IMPERIAL.bar_sizes:
            lengths = (code.ld(fc, fy, diameter, 'bottom'), code.bend(diameter, 90), code.bend(diameter, 135),
                       code.overlap(code.ld(fc, fy, diameter, 'top'), diameter))
            assert all(is_multiple(length, INCH) for length in lengths)
        # #8: 60000 / (20 sqrt(4000)) = 47.4 db (25.4.2.3, in-lb)
        assert code.ld(fc, fy, 25.4, 'bottom') == pytest.approx(48 * INCH)
        assert code.ld(fc, fy, 9.525, 'bottom') == pytest.approx(15 * INCH) # 60000 / (25 sqrt(4000)) * 3/8 = 14.2
        assert code.ld(fc, fy / 3, 9.525, 'bottom') == pytest.approx(12 * INCH) # the minimum
        # other cases of the table: 3/40 * 60000 / sqrt(4000) = 71.2 db for #8
        factor = code.ld_spacing_factor(25.4, clear_spacing=INCH, clear_cover=3 * INCH)
        assert factor == pytest.approx(1.5)
        assert code.ld(fc, fy, 25.4, 'bottom', factor) == pytest.approx(72 * INCH)
        assert code.max_gap(1.0, 0.9) == pytest.approx(18 * INCH)
        # Ldh of #8: 60000 * 0.867 / (55 sqrt(4000)) = 14.9 in (25.4.3.1, in-lb)
        assert code.bent_anchorage(1.2, fc, fy, 25.4, clear_spacing=5 * INCH) == pytest.approx(14.95 * INCH, rel=1e-3)
        # 318-25: 60000 / (50 sqrt(4000)) = 18.97 in, and 1.15 times that per inch of #10
        newer = get_code('ACI318-25')
        assert newer.bent_anchorage(2.0, fc, fy, 25.4, clear_spacing=INCH) == pytest.approx(18.97 * INCH, rel=1e-3)
        assert newer.bent_anchorage(2.0, fc, fy, 32.258, clear_spacing=INCH) == pytest.approx(27.71 * INCH, rel=1e-3)
        assert code.derived_lengths(9.525, 0.1)['ld_top'] == pytest.approx(12 * INCH)
    assert units_module.current() is METRIC # as before


class TestConfig:
    def test_default_is_metric(self, config_dict):
        config = Config(config_dict)
        assert (config.units, config.stock_length, config.length_step) == (METRIC, 12, 0.1)
        assert config.bar_sizes == get_code('ACI318').bar_sizes

    def test_imperial(self):
        config = Config(CONFIG)
        assert (config.units, config.bar_sizes) == (IMPERIAL, IMPERIAL.bar_sizes)
        assert config.stock_length == pytest.approx(40 * FOOT)
        assert config.length_step == pytest.approx(3 * INCH)

    @pytest.mark.parametrize('change, message', [
        ({'units': 'nautical'}, 'unknown units'),
        ({'stock_length': 12}, 'stock length'),
        ({'length_step': 1}, 'length step'),
        ({'diameter': dict(CONFIG['diameter'], typical=18)}, 'not a US bar size'),
    ])
    def test_wrong(self, change, message):
        with pytest.raises(ValueError, match=message):
            Config(dict(CONFIG, **change))

    def test_us_size_in_metric(self, config_dict):
        with pytest.raises(ValueError, match='not a bar size of ACI 318'):
            Config(dict(config_dict, diameter=CONFIG['diameter']))

    def test_schema(self):
        with open(SCHEMA_PATH.joinpath('config.json'), 'r') as file:
            schema = json.load(file)
        config = dict(CONFIG, stock_length=IMPERIAL.stock_lengths[1], length_step=IMPERIAL.length_steps[0])
        assert list(Draft7Validator(schema).iter_errors(config)) == []


class TestResult:
    def test_schema(self, result):
        with open(SCHEMA_PATH.joinpath('output.json'), 'r') as file:
            schema = json.load(file)
        out = json.loads(json.dumps(result[1]))
        assert [f'{list(e.path)}: {e.message}' for e in Draft7Validator(schema).iter_errors(out)] == []

    def test_lengths(self, result):
        config, output = result
        pieces = output['data']['pieces']
        assert pieces['typical'] and pieces['additional'] and pieces['shear']
        for piece in [piece for kind in pieces.values() for piece in kind]:
            assert piece['diameter'] in IMPERIAL.bar_sizes
            assert piece['length'] <= config['stock_length'] + 1e-6
            assert is_multiple(piece['length'], INCH / 2)
        assert all(is_multiple(piece['length'], 3 * INCH) for piece in pieces['additional'])
        for shear_type in output['data']['shear_types']:
            assert is_multiple(shear_type['interval'], INCH / 2)
            assert shear_type['interval'] >= 6 * INCH - 1e-6

    def test_stock_length_is_used(self, result):
        config, output = result
        longest = max(piece['length'] for piece in output['data']['pieces']['typical'])
        strip_length = max(max(strip['moment']['ultimate']['top']['stations']) for strip in output['data']['strips'])
        assert longest == pytest.approx(config['stock_length']) or strip_length < config['stock_length']
        for plan in output['data']['cut']:
            assert plan['stock_length'] == config['stock_length']
            for pattern in plan['patterns']:
                assert sum(piece['length'] for piece in pattern['pieces']) == pytest.approx(config['stock_length'], abs=1e-3)

    def test_mass_is_of_the_pieces(self, result):
        data = result[1]['data']
        mass = sum(math.pi * (p['diameter'] / 1000) ** 2 / 4 * p['length'] * p['number'] * 7.85
                   for p in data['pieces']['additional'])
        total = data['summary']['rebar']['additional']
        assert mass == pytest.approx(total['top'] + total['bottom'], rel=0.002)

    def test_units_are_reset(self, result):
        assert units_module.current() is METRIC
        assert units_module.stock_length() == 12

    def test_tables(self, result):
        config, output = result
        tables = prepare({'calc_type': 'calculation', 'config': config, 'result': output})
        table = tables['Additional Rebars']
        assert [column.label for column in table.columns] == ['Position', 'Bar size', 'Shape', 'Number', 'Length (ft)', 'Weight (lb)']
        assert {row[1] for row in table.rows} == {'#8'}
        # the weights in lb add up to the mass in US tons
        mass = next(row for row in tables['Mass Summary'].rows if row[0] == 'Additional')
        assert sum(row[5] for row in table.rows) / 2000 == pytest.approx(mass[3], rel=0.002)
        units = {column.unit for table in tables.tables for column in table.columns}
        assert not units & {'m', 'mm', 'cm', 'kg', 't'}
        settings = {row[0]: row[1:] for row in tables['Settings'].rows}
        assert settings['Units'] == ['Imperial (US)', None]
        assert settings['Side cover'] == [2, 'in']
        assert settings['Typical, Diameter'] == ['#6', None]

    def test_pdf(self, result, tmp_path):
        Sketch(result[1]['data']).save(tmp_path / 'sketch.pdf')
        assert (tmp_path / 'sketch.pdf').stat().st_size > 1000


def drawing(data, path):
    DxfDrawing(data).save(path)
    return ezdxf.readfile(path)


def test_dxf_is_in_inches(parsed, config_dict, tmp_path):
    """the same result drawn in both units: the drawing in inches has the same things, at true scale"""
    data = run_calculation(parsed, config_dict)['data']
    in_inches = copy.deepcopy(data)
    in_inches['technical_spec']['units'] = 'imperial'
    metric, imperial = drawing(data, tmp_path / 'm.dxf'), drawing(in_inches, tmp_path / 'i.dxf')
    assert (metric.units, imperial.units) == (ezdxf.units.M, ezdxf.units.IN)
    pairs = list(zip(metric.modelspace(), imperial.modelspace(), strict=True))
    for a, b in pairs:
        assert a.dxftype() == b.dxftype()
        if a.dxftype() == 'LWPOLYLINE':
            for p, q in zip(a.get_points('xy'), b.get_points('xy'), strict=True):
                assert [v / INCH for v in p] == pytest.approx(q, abs=1e-3)
        elif a.dxftype() == 'HATCH' and not a.dxf.solid_fill:
            for p, q in zip(a.pattern.lines, b.pattern.lines, strict=True):
                assert math.hypot(*p.offset) / INCH == pytest.approx(math.hypot(*q.offset), rel=1e-3)


def test_dxf_texts(result, tmp_path):
    doc = drawing(result[1]['data'], tmp_path / 'map.dxf')
    texts = [e.dxf.text for e in doc.modelspace().query('TEXT')] + [e.text for e in doc.modelspace().query('MTEXT')]
    assert any('-#8 x ' in text and '\'-' in text for text in texts)
    assert any('-#4 @ ' in text for text in texts)
    assert not [text for text in texts if '%%C' in text and text != '%%CMn'] # no diameter signs
    assert not [text for text in texts if any(unit in text for unit in ('(m)', 'kg', ' cm', '(m³)', 'ton.m'))]
    dimensions = [e.dxf.text for e in doc.modelspace().query('DIMENSION')]
    assert dimensions and all(text.endswith('"') or text == 'Width Of Strip' for text in dimensions)


def test_analysis(parsed):
    config = dict(CONFIG, type_number={'shear': 4, 'stack': {'from': 2, 'to': 2}, 'total': {'from': 15, 'to': 16}})
    results = run_analysis(parsed, config)
    table = prepare({'calc_type': 'analysis', 'config': config, 'result': results})['Analysis']
    assert table.columns[3].label == 'Typical (US ton)'
    assert len(table.rows) == 2
