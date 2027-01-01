import json

import pytest
from optibar.core.codes import get_code
from optibar.core.units import IMPERIAL

US_SIZES = tuple(IMPERIAL.BARS)


def choose_units(app, title: str) -> None:
    code = app.settings.setting.basic.code
    code.units_var.set(title)
    code.event_generate('<<units-changed>>')
    app.update()


def unit_labels(app):
    basic = app.settings.setting.basic
    return [label.cget('text') for label in (
        *basic.lengths._section_units, basic.lengths._stock_unit, basic.typical._interval_unit,
        basic.additional._min_length_unit, basic.additional.diameter_unit)]


def test_settings_are_converted(app):
    basic = app.settings.setting.basic
    before = basic.get_values()
    assert (before['units'], before['stock_length']) == ('metric', 12)

    choose_units(app, 'Imperial (US)')
    assert unit_labels(app) == ['in', 'in', 'ft', 'in', 'ft', '']
    assert basic.typical.diameter_combo['values'] == US_SIZES
    assert basic.lengths.step_combo['values'] == ('3', '6', '12')
    assert basic.lengths.stock_combo['values'] == ('40', '60')
    values = basic.get_values()
    assert values['units'] == 'imperial'
    assert values['diameter'] == {'typical': 19.05, 'additional': 25.4, 'thermal': 12.7, 'shear': 12.7}
    assert values['side_cover'] == pytest.approx(2 * 0.0254)
    assert values['typical_arrangement']['value'] == pytest.approx(8 * 0.0254)
    assert values['length_step'] == pytest.approx(3 * 0.0254)
    assert values['stock_length'] == pytest.approx(40 * 0.3048)
    assert values['elimination'] == pytest.approx({'additional': 0.5 * 0.3048, 'shear': 7 * 0.3048})

    choose_units(app, 'Metric')
    after = basic.get_values()
    # the nearest sizes don't always lead back: 18 mm is #6, and #6 is 20 mm
    assert {**after, 'diameter': None} == {**before, 'diameter': None}
    assert set(after['diameter'].values()) <= set(get_code().bar_sizes)
    assert unit_labels(app) == ['cm', 'cm', 'm', 'cm', 'm', 'mm']
    assert app.errors() == []


def test_strips_are_converted(loaded_app):
    table = loaded_app.settings.setting.advanced.typical.table
    row = table.tree.get_children()[0]
    table.tree.selection_set(row)
    loaded_app.update()
    table.number_var.set('9')
    table.diameter_combo.set_value(25)
    table.on_enter()
    choose_units(loaded_app, 'Imperial (US)')
    assert [value['diameter'] for value in table.get_values().values()] == [25.4]
    assert table.tree.item(table.tree.get_children()[0], 'values')[3] == '#8'
    assert table.tree.heading('diameter', 'text') == 'Bar size'
    assert loaded_app.errors() == []


def test_sizes_stay_when_the_code_changes(loaded_app):
    choose_units(loaded_app, 'Imperial (US)')
    code = loaded_app.settings.setting.basic.code
    code.var.set('Eurocode 2')
    code.event_generate('<<code-changed>>')
    loaded_app.update()
    assert loaded_app.settings.setting.basic.typical.diameter_combo['values'] == US_SIZES
    assert loaded_app.settings.setting.advanced.special_length.bar_sizes == IMPERIAL.bar_sizes
    assert loaded_app.errors() == []


def test_calculation(loaded_app, tmp_path):
    app = loaded_app
    choose_units(app, 'Imperial (US)')
    special_length = app.settings.setting.advanced.special_length
    assert special_length.title.cget('text') == 'Lengths by bar size (in)'
    assert 'psi' in special_length.material_var.get()
    app.settings.setting.basic.lengths.stock_combo.set_value(60)
    app.calculate()
    assert app.request.status_var.get() == 'Finished'
    text = app.log_text()
    assert 'US ton' in text and "60'-0\"" in text and '(cm)' not in text and '(t)' not in text
    # the lengths of the code are left to the engine, as in metric units
    assert 'Longer Ld' in text

    path = tmp_path / 'result.json'
    app.press(app.results.files, '<<save-button-pressed>>', path)
    saved = json.loads(path.read_text(encoding='utf-8'))
    assert saved['config']['units'] == saved['result']['data']['technical_spec']['units'] == 'imperial'
    assert 'special_lengths' not in saved['config']
    summary = (tmp_path / 'result_summary.txt').read_text(encoding='utf-8')
    assert 'Stock length (ft)' in summary and 'Cutting plan, bar size #8' in summary
    for event, name in (('<<dxf-button-pressed>>', 'map.dxf'), ('<<pdf-button-pressed>>', 'map.pdf'), ('<<export-button-pressed>>', 'map.xlsx')):
        app.press(app.results.files, event, tmp_path / name)
        assert (tmp_path / name).exists()
    assert app.errors() == []
