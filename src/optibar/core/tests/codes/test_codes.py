import copy
import json
import pathlib
import pytest

from optibar.core.codes import CODES, DEFAULT_CODE, get_code, ACI318, ACI318_25, IS456, EC2
from optibar.core.codes.aci318 import beta_1, grade_factor, strength_reduction
from optibar.core.codes.ec2 import fctm, bond_strength, stress_block
from optibar.core.codes.is456 import design_bond_stress
from optibar.core.components.config import Config
from optibar.core.components.rebar import Rebar, RebarType
from optibar.core import units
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
    assert set(CODES) == {"ACI318", "ACI318-25", "IS456", "EC2"}
    assert isinstance(get_code(), ACI318)
    assert isinstance(get_code("IS456"), IS456)
    with pytest.raises(ValueError):
        get_code("BS8110")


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
    with pytest.raises(ValueError, match="additional diameter 40 mm is not a bar size of ACI 318-19"):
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

    def test_grade_factor(self):
        # table 25.4.2.5: psi_g 1.0 up to Grade 420, 1.15 for Grade 550, 1.3 for Grade 690
        assert grade_factor(400) == 1.0
        assert grade_factor(420) == grade_factor(420.4) == 1.0 # a grade converted from other units
        assert grade_factor(500) == grade_factor(550) == 1.15 # between two grades: the higher one
        assert grade_factor(600) == grade_factor(690) == 1.3

    def test_ld_grade_550(self):
        # 16*500*1.15/(2.1*sqrt(30)) = 799.9 mm
        assert self.code.ld(30 * MPA, 500 * MPA, 16, "bottom") == 0.80

    def test_min_ld(self):
        # 25.4.2.1(b): 8*400/(2.1*sqrt(30)) = 278.2 mm < 300 mm; top x1.3 = 361.7 mm
        fc, fy = 30 * MPA, 400 * MPA
        assert self.code.ld(fc, fy, 8, "bottom") == 0.30
        assert self.code.ld(fc, fy, 8, "top") == 0.37

    def test_overlap(self):
        assert self.code.overlap(0.56, 16) == 0.75 # 1.3 * 0.56 = 0.728
        assert self.code.overlap(0.20, 8) == 0.30 # table 25.5.2.1: at least 300 mm
        assert self.code.overlap(0.30, 8) == 0.40 # 0.39

    def test_ld_spacing_factor(self):
        # table 25.4.2.3: clear spacing >= 2db and clear cover >= db, otherwise 2.1/1.4 up to No. 19, 1.7/1.1 above
        assert self.code.ld_spacing_factor(16, 0.032, 0.016) == 1.0
        assert self.code.ld_spacing_factor(16, 0.031, 0.05) == pytest.approx(1.5)
        assert self.code.ld_spacing_factor(16, 0.05, 0.015) == pytest.approx(1.5)
        assert self.code.ld_spacing_factor(25, 0.04, 0.05) == pytest.approx(1.7 / 1.1)
        # 16*400*1.5/(2.1*sqrt(30)) = 834.6 mm
        assert self.code.ld(30 * MPA, 400 * MPA, 16, "bottom", spacing_factor=1.5) == 0.84

    def test_rebar_spacing(self):
        rebar = Rebar(RebarType.T16, 30 * MPA, 400 * MPA, "bottom")
        rebar.set_spacing(0.05, 0.05)
        assert rebar.get_ld() == 0.56 and rebar.spacing_factor == 1.0
        rebar.set_spacing(0.02, 0.05)
        assert rebar.get_ld() == 0.84
        assert rebar.get_overlap_length() == 1.10 # 1.3 * 0.84 = 1.092

    def test_derived_lengths_minimum(self):
        # an Ld typed on the Special lengths page: the top Ld derived from it is at least 300 mm too
        lengths = self.code.derived_lengths(8, 0.20)
        assert lengths == {"ld_top": 0.30, "overlap_bottom": 0.30, "overlap_top": 0.35} # 1.3*0.26 = 0.338

    def test_rules(self):
        assert self.code.min_ratio(30 * MPA, 400 * MPA, 1.0, 0.9) == 0.0018
        assert self.code.thermal_min_ratio(30 * MPA, 400 * MPA, 1.0, 0.9) == 0.0009
        assert self.code.max_gap(1.0, 0.9) == 0.45 # 8.7.2.2
        assert self.code.max_gap(0.2, 0.15) == pytest.approx(0.40) # 2h
        assert self.code.max_shear_interval(thickness=1.0, effective_depth=0.9) == 0.45 # d/2, table 8.7.6.3

    def test_bent_anchorage(self):
        # 25.4.3.1: 420 * 0.867 / (23 * sqrt(28)) * 25^1.5 = 374 mm, and 1.6 times that for bars closer than 6 db
        args = (1.2, 28 * MPA, 420 * MPA, 25)
        assert self.code.bent_anchorage(*args, clear_spacing=0.125) == pytest.approx(0.374, abs=1e-3)
        assert self.code.bent_anchorage(*args, clear_spacing=0.120) == pytest.approx(0.598, abs=1e-3)
        assert self.code.bent_anchorage(0.3, 40 * MPA, 300 * MPA, 8, clear_spacing=0.2) == 0.150 # the minimum

    def test_extension(self):
        assert self.code.extension(32, 0.30) == pytest.approx(0.384) # 12 db, 7.7.3.3
        assert self.code.extension(32, 0.40) == 0.40

    def test_rebar_uses_code(self):
        # the default code of Rebar gives the lengths it gave before the codes existed
        assert Rebar.calc_ld(30 * MPA, 400 * MPA, RebarType.T16, "bottom") == 0.56
        assert Rebar(RebarType.T16, 30 * MPA, 400 * MPA, "bottom").get_overlap_length() == 0.75


class TestACI318_25:
    code = get_code("ACI318-25")

    @pytest.mark.parametrize("diameter, length", [
        # 25.4.3.1: 420 * d / (4.152 * sqrt(28)), 4.152 = 50 in psi, and 1.15 times that above No. 29. The SI
        # edition prints 21, which seems wrong (to be checked with the errata)
        (25, 0.478), (28, 0.535), (32, 0.704),
    ])
    def test_bent_anchorage(self, diameter, length):
        for clear_spacing in (0.03, 0.2): # the spacing doesn't count
            value = self.code.bent_anchorage(2.0, 28 * MPA, 420 * MPA, diameter, clear_spacing)
            assert value == pytest.approx(length, abs=1e-3)

    def test_limits_of_bent_anchorage(self):
        assert self.code.bent_anchorage(0.3, 80 * MPA, 300 * MPA, 8, 0.2) == 0.150 # the minimum
        assert self.code.bent_anchorage(0.4, 28 * MPA, 420 * MPA, 25, 0.2) == 0.4 # not more than Ld

    def test_rules_of_the_2019_edition(self):
        """only Ldh of the hooks differs"""
        old = get_code("ACI318")
        changed = {name for name in vars(ACI318_25) if not name.startswith("_")}
        assert changed == {"name", "title", "bent_anchorage"}
        assert self.code.ld(30 * MPA, 420 * MPA, 25, "top") == old.ld(30 * MPA, 420 * MPA, 25, "top")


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

    def test_bent_anchorage(self):
        # 26.2.2.1: a 90 degree bend counts as 8 phi
        assert self.code.bent_anchorage(1.0, 25 * MPA, 415 * MPA, 25, clear_spacing=0.1) == pytest.approx(0.8)

    def test_extension(self):
        assert self.code.extension(40, 0.30) == pytest.approx(0.48) # 12 db, 26.2.3.1
        assert self.code.extension(20, 0.30) == 0.30

    def test_min_ratio(self):
        assert self.code.min_ratio(25 * MPA, 415 * MPA, 1.0, 0.9) == 0.0012
        assert self.code.min_ratio(25 * MPA, 250 * MPA, 1.0, 0.9) == 0.0015
        assert self.code.thermal_min_ratio(25 * MPA, 415 * MPA, 1.0, 0.9) == 0.0006
        assert self.code.min_ratio_label(25 * MPA, 415 * MPA) == "0.0012"

    @pytest.mark.parametrize("diameter, level, spacing, cover, factor", [
        (25, "bottom", 0.175, 0.03, 1.0), # 6 phi + phi = 175 mm; the cover only counts for top bars
        (25, "bottom", 0.174, 0.10, 1.4),
        (12, "bottom", 0.087, 0.10, 1.0), # 6 phi = 72 mm < 75 mm
        (12, "bottom", 0.086, 0.10, 1.4),
        (25, "top", 0.200, 0.050, 1.0),
        (25, "top", 0.200, 0.049, 1.4),
        (25, "top", 0.174, 0.049, 2.0),
    ])
    def test_lap_factor(self, diameter, level, spacing, cover, factor):
        assert self.code.lap_factor(diameter, level, spacing, cover) == factor # 26.2.5.1 (c)

    def test_longer_overlap(self):
        # the factor applies to the larger of Ld and 30 phi, before rounding up to 5 cm
        assert self.code.overlap(1.01, 25, 1.4) == 1.45 # 1.414
        assert self.code.overlap(0.30, 16, 2.0) == pytest.approx(1.0) # 2 * 0.48

    def test_other_codes_have_no_lap_factor(self):
        for name in ("ACI318", "EC2"):
            assert get_code(name).lap_factor(32, "top", 0.01, 0.01) == 1.0

    def test_spacing(self):
        assert self.code.max_gap(1.0, 0.9) == 0.30
        assert self.code.max_gap(0.15, 0.08) == pytest.approx(0.24)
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


class TestEC2:
    code = get_code("EC2")

    @pytest.mark.parametrize("fck, value", [(20, 2.2104), (30, 2.8965), (50, 4.0716), (60, 4.3547), (90, 5.0446)])
    def test_fctm(self, fck, value):
        # table 3.1: 0.30 fck^(2/3) up to C50/60, 2.12 ln(1 + fcm/10) above
        assert fctm(fck) == pytest.approx(value, abs=1e-4)

    def test_bond_strength(self):
        # 8.4.2: fbd = 2.25 eta_1 eta_2 fctd, fctd = 0.7 fctm / 1.5
        assert bond_strength(30, 16) == pytest.approx(3.0413, abs=1e-4)
        assert bond_strength(30, 40) == pytest.approx(0.92 * 3.0413, abs=1e-4) # eta_2 = (132 - 40)/100
        assert bond_strength(80, 16) == bond_strength(60, 16) # limited to C60/75

    @pytest.mark.parametrize("fck", [10, 95])
    def test_fck_range(self, fck):
        with pytest.raises(ValueError, match="C12/15 to C90/105"):
            self.code.ld(fck * MPA, 500 * MPA, 16, "bottom")

    @pytest.mark.parametrize("diameter, bottom, top", [
        (16, 0.58, 0.82), # lb,rqd = 16/4 * 434.78/3.0413 = 571.8 mm; top: /0.7 = 816.9 mm
        (40, 1.56, 2.22), # fbd x 0.92: 1553.9 mm; top 2219.9 mm
        (8, 0.29, 0.41), # 285.9 mm > lb,min = max(85.8, 80, 100) mm
    ])
    def test_ld(self, diameter, bottom, top):
        # C30/37, fyk 500
        assert self.code.ld(30 * MPA, 500 * MPA, diameter, "bottom") == bottom
        assert self.code.ld(30 * MPA, 500 * MPA, diameter, "top") == top

    def test_ld_minimum(self):
        # a short lb,rqd: lb,min = max(0.3 lb,rqd, 10 phi, 100 mm) governs
        assert self.code.ld(90 * MPA, 200 * MPA, 8, "bottom") == 0.10

    def test_overlap(self):
        assert self.code.overlap(0.58, 16) == 0.90 # alpha_6 = 1.5: 0.87
        assert self.code.overlap(0.82, 16) == 1.25 # 1.23
        assert self.code.overlap(0.10, 8) == 0.20 # l0,min = max(15 phi, 200 mm)

    def test_bent_anchorage(self):
        # table 8.2: alpha_1 = 0.7 if half of the clear spacing is more than 3 phi
        args = (1.0, 30 * MPA, 500 * MPA, 20)
        assert self.code.bent_anchorage(*args, clear_spacing=0.13) == pytest.approx(0.7)
        assert self.code.bent_anchorage(*args, clear_spacing=0.12) == 1.0
        assert self.code.bent_anchorage(0.12, 30 * MPA, 500 * MPA, 8, clear_spacing=0.2) == 0.1 # the minimum

    def test_extension(self):
        assert self.code.extension(40, 0.30) == 0.30 # d, whatever the diameter

    def test_moment_shift(self):
        # 9.3.1.1 (4): a_l = d; the other codes measure Ld from the diagram itself
        assert self.code.moment_shift(0.30) == 0.30
        assert get_code("ACI318").moment_shift(0.30) == get_code("IS456").moment_shift(0.30) == 0

    def test_min_ratio(self):
        # 9.2.1.1: 0.26 fctm/fyk b d >= 0.0013 b d, as a ratio of b h
        assert self.code.min_ratio(30 * MPA, 500 * MPA, 1.0, 0.9) == pytest.approx(0.26 * 2.8965 / 500 * 0.9, rel=1e-4)
        assert self.code.min_ratio(20 * MPA, 500 * MPA, 1.0, 0.9) == pytest.approx(0.0013 * 0.9)
        assert self.code.thermal_min_ratio(20 * MPA, 500 * MPA, 1.0, 0.9) == pytest.approx(0.0013 * 0.9 / 2)
        assert self.code.min_ratio_label(30 * MPA, 500 * MPA) == "0.00151 of b·d"

    def test_spacing(self):
        assert self.code.max_gap(1.0, 0.9) == 0.25 # 2h <= 250 mm
        assert self.code.max_gap(0.1, 0.06) == pytest.approx(0.20)
        assert self.code.max_shear_interval(thickness=1.0, effective_depth=0.9) == pytest.approx(0.675) # 0.75 d

    def test_derived_lengths(self):
        assert self.code.derived_lengths(16, 0.58) == {"ld_top": 0.83, "overlap_bottom": 0.90, "overlap_top": 1.25}


class TestResistingMoment:
    """a section of 1 m by d = 0.9 m, in kN.m; fc = 30 MPa unless given"""

    def moment(self, name, fy, area_mm2, fc=30):
        moment = get_code(name).resisting_moment(fc * MPA, fy * MPA, area_mm2 * 1e-6, 1.0, 0.9)
        return moment * 9.81

    @pytest.mark.parametrize("name, fy, area, expected", [
        # a = 2000*400/(0.85*30*1000) = 31.37 mm, 0.9*800*(0.9 - 0.01569)
        ("ACI318", 400, 2000, 636.7),
        # x = 2000*347.83/(0.8*20*1000) = 43.48 mm, 695.65*(0.9 - 0.4*0.04348)
        ("EC2", 400, 2000, 614.0),
        # xu = 0.87*400*2000/(0.36*30*1000) = 64.44 mm, 696*(0.9 - 0.42*0.06444)
        ("IS456", 400, 2000, 607.6),
        # the steel doesn't yield: c = 571.4 mm, stress 345.1 MPa, phi = 0.65 (a = 477.5 mm with beta_1 = 0.8357)
        ("ACI318", 500, 35294, 5232),
        # x = 620.0 mm, stress 316.1 MPa: 9920 kN*(0.9 - 0.4*0.620)
        ("EC2", 500, 31381, 6468),
        # xu,max = 0.456 d = 410.4 mm: 0.36*30*410.4*(0.9 - 0.42*0.4104), whatever the steel
        ("IS456", 500, 20000, 3225),
        ("IS456", 500, 40000, 3225),
    ])
    def test_moment(self, name, fy, area, expected):
        assert self.moment(name, fy, area) == pytest.approx(expected, rel=1e-3)

    @pytest.mark.parametrize("name", ["ACI318", "ACI318-25", "IS456", "EC2"])
    @pytest.mark.parametrize("fc, fy", [(25, 250), (30, 420), (50, 500), (80, 550)])
    def test_grows_steadily_with_the_steel(self, name, fc, fy):
        """without jumps, also where the steel stops yielding. phi*Mn of ACI 318 may fall where phi does"""
        moments = [self.moment(name, fy, area, fc) for area in range(0, 60000, 50)]
        assert moments[0] == 0
        steps = [b - a for a, b in zip(moments, moments[1:])]
        assert max(abs(step) for step in steps) <= steps[0] * 1.5
        if not name.startswith("ACI318"):
            assert min(steps) >= -1e-9

    @pytest.mark.parametrize("fy, ratio", [(250, 0.531), (415, 0.479), (500, 0.456)])
    def test_is456_limit_of_the_neutral_axis(self, fy, ratio):
        # xu,max/d = 0.53, 0.48 and 0.46 in 38.1
        xu = ratio * 0.9
        assert self.moment("IS456", fy, 80000) == pytest.approx(0.36 * 30e3 * xu * (0.9 - 0.42 * xu), rel=2e-3)

    def test_beta_1(self):
        assert [beta_1(fc) for fc in (20, 28, 35, 55, 56, 80)] == pytest.approx([0.85, 0.85, 0.80, 0.85 - 0.05 * 27 / 7, 0.65, 0.65])

    def test_strength_reduction(self):
        # table 21.2.2: 0.65 up to the yield strain, 0.9 from 0.003 above it
        assert [strength_reduction(e, 420) for e in (0.001, 0.002, 0.0035, 0.005, 0.02)] == pytest.approx([0.65, 0.65, 0.775, 0.9, 0.9])
        assert [strength_reduction(e, 500) for e in (0.0025, 0.005, 0.0055)] == pytest.approx([0.65, 0.65 + 0.25 * 2.5 / 3, 0.9])

    def test_stress_block(self):
        assert stress_block(50) == pytest.approx((0.8, 1.0, 0.0035))
        assert stress_block(90) == pytest.approx((0.7, 0.8, 0.0026)) # table 3.1


class TestEngine:
    def test_runs(self, code_runs):
        for output in code_runs:
            assert 'data' in output

    def test_code_does_not_leak(self, code_runs):
        aci, _, aci_again = code_runs
        assert aci == aci_again

    def test_ld_spacing(self, code_runs):
        # the bottom levels of the test model are crowded where the steel peaks: their Ld is longer
        aci, indian, _ = code_runs
        warnings = aci['warnings']['ld_spacing']
        assert warnings
        for w in warnings:
            detail = w['detail']
            assert detail['gap'] < detail['min_gap'] or detail['cover'] < max(detail['diameters']) / 1000
            standard = next(r for r in aci['data']['technical_spec']['rebars'] if r['diameter'] == detail['diameters'][-1])
            assert detail['ld'][-1] > standard['Ld'][w['level']]
        # IS 456 has no such rule
        assert 'ld_spacing' not in indian.get('warnings', {})

    def test_lap_spacing(self, code_runs):
        """the bars of the crowded levels lap by the longer length of IS 456"""
        aci, indian, _ = code_runs
        assert 'lap_spacing' not in aci['warnings']
        warnings = indian['warnings']['lap_spacing']
        assert warnings
        lengths = {r['diameter']: r['overlap'] for r in indian['data']['technical_spec']['rebars']}
        strips = {s['name']: s for s in indian['data']['strips']}
        for w in warnings:
            detail = w['detail']
            assert detail['gap'] < detail['min_gap'] or detail['cover'] < 2 * max(detail['diameters']) / 1000
            for diameter, overlap in zip(detail['diameters'], detail['overlaps']):
                assert overlap > lengths[diameter][w['level']]
                if diameter == 16: # the typical bars
                    bars = sorted(strips[w['strip_name']]['mesh']['typical'][w['level']], key=lambda bar: bar['stations'][0])
                    laps = [bar['stations'][1] - following['stations'][0] for bar, following in zip(bars, bars[1:])]
                    assert laps and min(laps) >= overlap - 1e-6

    def test_gap_of_a_single_bar(self):
        from optibar.core.components.diagram import Diagram
        from optibar.core.components.mesh import Mesh, Section
        mesh = Mesh(Diagram([0, 20], [0, 0]), Section(0.3, 0.5, 0.45))
        mesh.clear_spacing = float('inf')
        assert mesh._get_clear_spacing() is None # infinity isn't valid in JSON
        mesh.clear_spacing = -0.01
        assert mesh._get_clear_spacing() == 0

    def test_lap_diameter(self):
        with open(DATA_PATH) as f:
            data = json.load(f)
        def warning(diameter):
            config = {**CONFIG, "code": "IS456", "diameter": {**CONFIG["diameter"], "typical": diameter}}
            return run_calculation(data, config, cutting=False).get('warnings', {}).get('lap_diameter')
        assert warning(32) is None
        assert all(w['detail']['diameters'] == [36] and w['detail']['laps'] > 0 for w in warning(36))

    def test_ld_spacing_keeps_special_lengths(self):
        with open(DATA_PATH) as f:
            data = json.load(f)
        D = list(get_code("ACI318").bar_sizes)
        special = {'diameters': D, 'ld': {'top': [0.06 * d for d in D], 'bottom': [0.045 * d for d in D]},
                   'overlap': {'top': [0.09 * d for d in D], 'bottom': [0.07 * d for d in D]},
                   'bend': {'B90': [0.0137 * d for d in D], 'B135': [0.011 * d for d in D]}}
        output = run_calculation(data, {**CONFIG, 'special_lengths': special}, cutting=False)
        assert 'ld_spacing' not in output.get('warnings', {})

    def test_bars_lap_by_the_special_overlap(self):
        with open(DATA_PATH) as f:
            data = json.load(f)
        D = list(get_code("ACI318").bar_sizes)
        overlaps = {'top': 1.5, 'bottom': 2.5} # far from 1.3 Ld = 1.0 m of the 16 mm typical bars
        special = {'diameters': D, 'ld': {level: [0.05 * d for d in D] for level in overlaps},
                   'overlap': {level: [overlap] * len(D) for level, overlap in overlaps.items()},
                   'bend': {'B90': [0.0137 * d for d in D], 'B135': [0.011 * d for d in D]}}
        output = run_calculation(data, {**CONFIG, 'special_lengths': special}, cutting=False)
        for level, overlap in overlaps.items():
            laps = [bar['stations'][1] - following['stations'][0]
                    for strip in output['data']['strips']
                    for bars in [sorted(strip['mesh']['typical'][level], key=lambda bar: bar['stations'][0])]
                    for bar, following in zip(bars, bars[1:])]
            assert laps
            # the laps are only longer by the rounding of the bar lengths
            assert all(overlap - 1e-6 <= lap < overlap + 0.2 for lap in laps), laps

    @staticmethod
    def rebar_25(output):
        return next(r for r in output['data']['technical_spec']['rebars'] if r['diameter'] == 25)

    def test_technical_spec(self, code_runs):
        aci, indian, _ = code_runs
        assert aci['data']['technical_spec']['code'] == {'name': 'ACI318', 'title': 'ACI 318-19'}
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
    @pytest.mark.parametrize("name, symbols", [("ACI318", {"%%CMn", "Mu"}), ("IS456", {"MuR", "Mu"}), ("EC2", {"MRd", "MEd"})])
    def test_moment_legend(self, code_runs, ec2_run, tmp_path, name, symbols):
        import ezdxf
        from optibar.core.sketch.dxf import DxfDrawing
        aci, indian, _ = code_runs
        run = {"ACI318": aci, "IS456": indian, "EC2": ec2_run}[name]
        DxfDrawing(run["data"]).save(tmp_path / "map.dxf")
        texts = {t.dxf.text for t in ezdxf.readfile(tmp_path / "map.dxf").modelspace().query("TEXT")}
        assert texts & {"%%CMn", "Mu", "MuR", "MRd", "MEd"} == symbols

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
        assert ['Design code', 'ACI 318-19', None] in spec.rows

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


@pytest.fixture(scope="module")
def ec2_run():
    with open(DATA_PATH) as f:
        data = json.load(f)
    return run_calculation(data, {**CONFIG, "code": "EC2"})


class TestEC2Engine:
    def test_runs(self, ec2_run):
        assert 'data' in ec2_run
        spec = ec2_run['data']['technical_spec']
        assert spec['code'] == {'name': 'EC2', 'title': 'Eurocode 2'}
        assert [r['diameter'] for r in spec['rebars']] == list(get_code("EC2").bar_sizes)

    def test_lengths(self, ec2_run):
        # the fixture is fck 30 MPa, fyk 400 MPa: lb,rqd of 25 mm = 25/4 * (400/1.15)/3.0420 = 714.9 mm
        rebar = next(r for r in ec2_run['data']['technical_spec']['rebars'] if r['diameter'] == 25)
        assert rebar['Ld'] == {'top': 1.03, 'bottom': 0.72} # top: /0.7 = 1021.3 mm
        assert rebar['overlap'] == {'top': 1.55, 'bottom': 1.1} # 1.5 Ld

    def test_shear_spacing(self, ec2_run):
        # at most 0.75 d, d the smallest effective depth of the strips
        from optibar.core.io.input import InputInterpreter
        with open(DATA_PATH) as f:
            strips = InputInterpreter(json.load(f)).get_strips()
        d = min(s['prop']['thickness'] - max(s['geometry']['covers'].values()) for s in strips)
        intervals = [t['interval'] for t in ec2_run['data']['shear_types']]
        assert intervals and all(i <= 0.75 * d + 1e-9 for i in intervals)

    def test_tables(self, ec2_run):
        from optibar.core.export.tables import prepare
        tables = prepare({'calc_type': 'calculation', 'config': {**CONFIG, 'code': 'EC2'}, 'result': ec2_run})
        assert ['Design code', 'Eurocode 2', None] in tables['Specifications'].rows

    def test_no_state_left_behind(self, ec2_run):
        # Rebar keeps the code of a run as class state; run_calculation resets it
        assert Rebar.code.name == DEFAULT_CODE
        assert Rebar.special_lengths is None
