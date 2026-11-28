import copy
import json
import pathlib
import pytest

from optibar.core.codes import CODES, DEFAULT_CODE, get_code, ACI318, IS456
from optibar.core.codes.is456 import design_bond_stress
from optibar.core.components.config import Config
from optibar.core.components.rebar import Rebar, RebarType
from optibar.core.run import run_calculation

MPA = 1000 / 9.81 # tonf/m^2 per MPa, the engine's unit of stress

DATA_PATH = pathlib.Path(__file__).parent.parent.joinpath('data_files', 'parsed_data.json')
CONFIG = { # diameters that are bar sizes of both codes
    "diameter": {"additional": 25, "shear": 12, "thermal": 12, "typical": 16},
    "elimination": {"additional": 0.2, "shear": 2.0},
    "type_number": {"shear": 4, "stack": 2, "total": 20},
    "side_cover": 0.05,
    "typical_arrangement": {"method": "INTERVAL", "value": 0.2, "exceptions": []},
}


def test_registry():
    assert DEFAULT_CODE == "ACI318"
    assert set(CODES) == {"ACI318", "IS456"}
    assert isinstance(get_code(), ACI318)
    assert isinstance(get_code("IS456"), IS456)
    with pytest.raises(ValueError):
        get_code("EC2")


def test_config_code():
    assert Config(CONFIG).code.name == "ACI318"
    assert Config({**CONFIG, "code": "IS456"}).code.name == "IS456"
    with pytest.raises(ValueError):
        Config({**CONFIG, "code": "XYZ"})


def test_bar_sizes():
    assert get_code("ACI318").bar_sizes == (8, 10, 12, 14, 16, 18, 20, 22, 25, 28, 32)
    assert get_code("IS456").bar_sizes == (8, 10, 12, 16, 20, 25, 28, 32, 36, 40)
    for code in CODES.values():
        for diameter in code.bar_sizes:
            RebarType(diameter) # every bar size is a rebar type


def test_config_checks_bar_sizes():
    with pytest.raises(ValueError, match="typical diameter 18 mm is not a bar size of IS 456"):
        Config({**CONFIG, "code": "IS456", "diameter": {**CONFIG["diameter"], "typical": 18}})
    with pytest.raises(ValueError, match="additional diameter 40 mm is not a bar size of ACI 318"):
        Config({**CONFIG, "diameter": {**CONFIG["diameter"], "additional": 40}})
    exception = {"strip_name": "CSA1", "level": "top", "method": "COUNT", "value": 5, "diameter": 22}
    arrangement = {**CONFIG["typical_arrangement"], "exceptions": [exception]}
    Config({**CONFIG, "typical_arrangement": arrangement}) # 22 mm is an ACI size
    with pytest.raises(ValueError, match="typical of CSA1 top diameter 22 mm"):
        Config({**CONFIG, "code": "IS456", "typical_arrangement": arrangement})


class TestACI318:
    code = get_code("ACI318")

    def test_ld(self):
        # 25.4.2.3: fy 400, fc' 30 -> 16 mm: 16*400/(2.1*sqrt(30)) = 556.4 mm; 25 mm: 25*400/(1.7*sqrt(30)) = 1073.9 mm
        fc, fy = 30 * MPA, 400 * MPA
        assert self.code.ld(fc, fy, 16, "bottom") == 0.56
        assert self.code.ld(fc, fy, 25, "bottom") == 1.08
        assert self.code.ld(fc, fy, 16, "top") == 0.73 # x1.3 = 723.4 mm
        with pytest.raises(ValueError):
            self.code.ld(fc, fy, 16, "middle")

    def test_overlap(self):
        assert self.code.overlap(0.56, 16) == 0.75 # 1.3 * 0.56 = 0.728

    def test_rules(self):
        assert self.code.min_ratio(400 * MPA) == 0.0018
        assert self.code.thermal_min_ratio(400 * MPA) == 0.0009
        assert self.code.max_gap(0.9) == 0.35
        assert self.code.max_shear_interval(thickness=1.0, effective_depth=0.9) == 0.5

    def test_rebar_uses_code(self):
        # the default code of Rebar gives the lengths it gave before the codes existed
        assert Rebar.calc_ld(30 * MPA, 400 * MPA, RebarType.T16, "bottom") == 0.56
        assert Rebar(RebarType.T16, 30 * MPA, 400 * MPA, "bottom").get_overlap_length() == 0.75


class TestIS456:
    code = get_code("IS456")

    @pytest.mark.parametrize("fck, tau_bd", [(20, 1.2), (22.5, 1.2), (25, 1.4), (30, 1.5), (35, 1.7), (40, 1.9), (60, 1.9)])
    def test_design_bond_stress(self, fck, tau_bd):
        assert design_bond_stress(fck) == tau_bd

    def test_below_m20(self):
        with pytest.raises(ValueError):
            self.code.ld(15 * MPA, 415 * MPA, 16, "bottom")

    @pytest.mark.parametrize("fck, fy, diameter, ld", [
        (25, 415, 16, 0.65), # 16*0.87*415/(4*1.4*1.6) = 644.7 mm (40.3 phi)
        (25, 415, 10, 0.41), # 403.0 mm
        (20, 500, 20, 1.14), # 20*0.87*500/(4*1.2*1.6) = 1132.8 mm
        (30, 500, 25, 1.14), # 25*0.87*500/(4*1.5*1.6) = 1132.8 mm
        (25, 250, 12, 0.47), # Fe 250, plain: 12*0.87*250/(4*1.4) = 466.1 mm
    ])
    def test_ld(self, fck, fy, diameter, ld):
        assert self.code.ld(fck * MPA, fy * MPA, diameter, "bottom") == ld
        # no top bar factor in IS 456
        assert self.code.ld(fck * MPA, fy * MPA, diameter, "top") == ld

    def test_overlap(self):
        assert self.code.overlap(0.65, 16) == 0.65 # Ld governs over 30 phi = 0.48
        assert self.code.overlap(0.41, 10) == 0.45 # Ld = 0.41 > 30 phi = 0.30, rounded up to 0.05
        assert self.code.overlap(0.20, 10) == 0.30 # 30 phi governs

    def test_derived_lengths(self):
        assert self.code.derived_lengths(16, 0.65) == {"ld_top": 0.65, "overlap_bottom": 0.65, "overlap_top": 0.65}

    def test_min_ratio(self):
        assert self.code.min_ratio(415 * MPA) == 0.0012
        assert self.code.min_ratio(250 * MPA) == 0.0015
        assert self.code.thermal_min_ratio(415 * MPA) == 0.0006

    def test_spacing(self):
        assert self.code.max_gap(0.9) == 0.30
        assert self.code.max_gap(0.08) == pytest.approx(0.24)
        assert self.code.max_shear_interval(thickness=1.0, effective_depth=0.9) == 0.30
        assert self.code.max_shear_interval(thickness=0.4, effective_depth=0.32) == pytest.approx(0.24)


@pytest.fixture(scope="module")
def code_runs():
    with open(DATA_PATH) as f:
        data = json.load(f)
    aci = run_calculation(data, CONFIG, cutting=False)
    indian = run_calculation(data, {**CONFIG, "code": "IS456"}, cutting=False)
    # the code of a run must not leak into the next one
    aci_again = run_calculation(data, CONFIG, cutting=False)
    return aci, indian, aci_again


class TestEngine:
    def test_runs(self, code_runs):
        for output in code_runs:
            assert 'data' in output

    def test_code_does_not_leak(self, code_runs):
        aci, _, aci_again = code_runs
        assert aci == aci_again

    @staticmethod
    def rebar_25(output):
        return next(r for r in output['data']['technical_spec']['rebars'] if r['diameter'] == 25)

    def test_technical_spec(self, code_runs):
        aci, indian, _ = code_runs
        assert aci['data']['technical_spec']['code'] == {'name': 'ACI318', 'title': 'ACI 318'}
        assert indian['data']['technical_spec']['code'] == {'name': 'IS456', 'title': 'IS 456:2000'}
        assert [r['diameter'] for r in indian['data']['technical_spec']['rebars']] == list(get_code("IS456").bar_sizes)

    def test_lengths(self, code_runs):
        # the fixture is fc 30 MPa, fy 400 MPa
        aci, indian, _ = code_runs
        # ACI: 25*400/(1.7*sqrt(30)) = 1073.9 mm, top x1.3
        assert self.rebar_25(aci)['Ld'] == {'top': 1.40, 'bottom': 1.08}
        # IS 456: 25*0.87*400/(4*1.5*1.6) = 906.3 mm, the same for the top bars; lap max(Ld, 30 phi = 0.75)
        assert self.rebar_25(indian)['Ld'] == {'top': 0.91, 'bottom': 0.91}
        assert self.rebar_25(indian)['overlap'] == {'top': 0.95, 'bottom': 0.95}

    def test_less_steel(self, code_runs):
        # shorter anchorage and less minimum steel than ACI
        aci, indian, _ = code_runs
        def mass(output):
            return sum(sum(v.values()) if isinstance(v, dict) else v for v in output['data']['summary']['rebar'].values())
        assert mass(indian) < mass(aci)


class TestDrawings:
    """the PDF, the DXF and the exported tables name the code of the run"""

    def test_tables(self, code_runs):
        from optibar.core.export.tables import prepare
        _, indian, _ = code_runs
        tables = prepare({'calc_type': 'calculation', 'config': {**CONFIG, 'code': 'IS456'}, 'result': indian})
        spec = tables['Specifications']
        assert ['Design code', 'IS 456:2000', None] in spec.rows
        assert any(row[0] == 'Concrete strength fck' for row in spec.rows)

    def test_tables_of_old_output(self, code_runs):
        # outputs saved before the codes existed have no code: they are ACI 318
        from optibar.core.export.tables import prepare
        aci, _, _ = code_runs
        old = copy.deepcopy(aci)
        del old['data']['technical_spec']['code']
        tables = prepare({'calc_type': 'calculation', 'config': CONFIG, 'result': old})
        spec = tables['Specifications']
        assert ['Design code', 'ACI 318', None] in spec.rows

    def test_dxf(self, code_runs, tmp_path):
        import ezdxf
        from optibar.core.sketch.dxf import DxfDrawing
        _, indian, _ = code_runs
        path = tmp_path / 'drawing.dxf'
        DxfDrawing(indian['data']).save(path)
        texts = [e.dxf.text for e in ezdxf.readfile(path).modelspace().query('TEXT')]
        assert any(text.startswith('IS 456:2000: fck=') for text in texts)

    def test_pdf(self, code_runs, tmp_path):
        from pypdf import PdfReader
        from optibar.core.sketch.sketch import Sketch
        _, indian, _ = code_runs
        path = tmp_path / 'sketch.pdf'
        Sketch(indian['data']).save(path)
        text = ''.join(page.extract_text() for page in PdfReader(path).pages)
        assert 'IS 456:2000' in text
