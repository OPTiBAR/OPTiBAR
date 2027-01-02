import pytest
from optibar.core.codes import get_code

ACI_SIZES = get_code('ACI318').bar_sizes
IS_SIZES = get_code('IS456').bar_sizes


def choose_code(app, title: str) -> None:
    code = app.settings.setting.basic.code
    code.var.set(title)
    code.event_generate('<<code-changed>>')
    app.update()


def combo_values(combo):
    return tuple(int(v) for v in combo['values'])


def test_default_is_aci(app):
    basic = app.settings.setting.basic
    assert basic.code.var.get() == 'ACI 318-19'
    assert basic.get_values()['code'] == 'ACI318'
    assert combo_values(basic.typical.diameter_combo) == ACI_SIZES
    assert app.settings.setting.advanced.special_length.bar_sizes == ACI_SIZES
    assert combo_values(app.settings.setting.advanced.typical.table.diameter_combo) == ACI_SIZES


def test_choose_code_without_file(app):
    choose_code(app, 'IS 456:2000')
    basic = app.settings.setting.basic
    assert basic.get_values()['code'] == 'IS456'
    for combo in (basic.typical.diameter_combo, basic.additional.diameter_combo, basic.thermal.diameter_combo, basic.shear.diameter_combo):
        assert combo_values(combo) == IS_SIZES
        assert combo.get_value() in IS_SIZES
    # 18 and 14 aren't IS sizes: the nearest, the larger one on a tie
    assert basic.typical.diameter_combo.get_value() == 20
    assert basic.shear.diameter_combo.get_value() == 16
    assert basic.additional.diameter_combo.get_value() == 25 # kept
    special_length = app.settings.setting.advanced.special_length
    assert special_length.bar_sizes == IS_SIZES
    assert not special_length.row_labels[18].winfo_ismapped()
    assert combo_values(app.settings.setting.advanced.typical.table.diameter_combo) == IS_SIZES
    assert app.errors() == []


def test_special_lengths_follow_code(loaded_app):
    app = loaded_app
    special_length = app.settings.setting.advanced.special_length
    aci = special_length.get_values()
    assert 'ACI 318-19' in special_length.material_var.get()

    choose_code(app, 'IS 456:2000')
    indian = special_length.get_values()
    assert indian['diameters'] == IS_SIZES
    assert 'IS 456:2000' in special_length.material_var.get()
    assert 'fck' in special_length.material_var.get()
    # IS 456 has no top bar factor
    assert indian['ld']['top'] == indian['ld']['bottom']
    assert indian['ld']['top'] != aci['ld']['top'][:len(IS_SIZES)]

    choose_code(app, 'ACI 318-19')
    assert special_length.get_values() == aci
    assert app.errors() == []


def test_code_the_model_can_not_use(loaded_app, monkeypatch):
    def too_weak(fck):
        raise ValueError('IS 456 needs at least M20 for reinforced concrete (fck = 15.0 MPa)')
    monkeypatch.setattr('optibar.core.codes.is456.design_bond_stress', too_weak)
    app = loaded_app
    before = app.settings.setting.advanced.special_length.get_values()
    choose_code(app, 'IS 456:2000')
    assert app.dialogs[-1][0] == 'showerror'
    assert 'M20' in app.dialogs[-1][2]
    # back to ACI 318, with its sizes and lengths
    basic = app.settings.setting.basic
    assert basic.get_values()['code'] == 'ACI318'
    assert combo_values(basic.typical.diameter_combo) == ACI_SIZES
    assert app.settings.setting.advanced.special_length.get_values() == before


def test_calculation_with_is456(loaded_app):
    app = loaded_app
    choose_code(app, 'IS 456:2000')
    app.calculate()
    assert app.request.status_var.get() == 'Finished'
    assert app.errors() == []
    assert 'Mass summary' in app.log_text()


def test_codes_offered(app):
    assert list(app.settings.setting.basic.code.combo['values']) == ['ACI 318-19', 'ACI 318-25', 'IS 456:2000', 'Eurocode 2']


def test_choose_aci318_25(loaded_app):
    app = loaded_app
    special_length = app.settings.setting.advanced.special_length
    before = special_length.get_values()
    choose_code(app, 'ACI 318-25')
    assert app.settings.setting.basic.get_values()['code'] == 'ACI318-25'
    assert special_length.get_values() == before # only the hooks differ
    app.calculate()
    assert app.request.status_var.get() == 'Finished'
    assert app.errors() == []


def test_choose_eurocode(app):
    choose_code(app, 'Eurocode 2')
    basic = app.settings.setting.basic
    assert basic.get_values()['code'] == 'EC2'
    sizes = get_code('EC2').bar_sizes
    assert combo_values(basic.typical.diameter_combo) == sizes
    assert basic.typical.diameter_combo.get_value() == 20 # 18 isn't a size: the nearest, the larger on a tie
    assert basic.shear.diameter_combo.get_value() == 14 # kept
    assert app.settings.setting.advanced.special_length.bar_sizes == sizes
    assert app.errors() == []


def test_calculation_with_eurocode(loaded_app):
    app = loaded_app
    choose_code(app, 'Eurocode 2')
    special_length = app.settings.setting.advanced.special_length
    values = special_length.get_values()
    assert 'Eurocode 2' in special_length.material_var.get()
    # top bars in poor bond conditions
    assert all(top > bottom for top, bottom in zip(values['ld']['top'], values['ld']['bottom']))
    app.calculate()
    assert app.request.status_var.get() == 'Finished'
    assert app.errors() == []


def test_code_values_of_special_lengths_are_not_sent(loaded_app):
    """special lengths that are still those of the code leave the code to the engine, so the longer Ld of
    closely spaced bars applies; lengths the user changed replace those of the code, with no longer Ld"""
    app = loaded_app
    app.calculate()
    assert app.request.status_var.get() == 'Finished'
    assert 'Longer Ld' in app.log_text()

    special_length = app.settings.setting.advanced.special_length
    entry = special_length.entries['ld']['bottom'][25]
    entry.set_value(entry.get_value() + 1)
    app.calculate()
    assert app.request.status_var.get() == 'Finished'
    assert 'Mass summary' in app.log_text()
    assert 'Longer Ld' not in app.log_text()
    assert app.errors() == []
