"""ACI 318-19 and ACI 318-25. The clause numbers are the same, and so are the rules used here, except for Ldh
of the standard hooks (25.4.3).

In metric units, the expressions are those of the SI editions (ACI 318M), in imperial units those of the
inch-pound editions, whose coefficients are not rounded to MPa: Ld is about 2% longer.
"""
import math
from typing import Dict, Tuple

from optibar.core import units
from optibar.core.components.utilities import round_up
from .base import DesignCode, LEVELS, STEEL_MODULUS, neutral_axis, to_mpa, to_tonf

GRADE_TOLERANCE = 2 # MPa, so that a grade converted from other units still counts as that grade: Grade 80 is 551.6 MPa


KSI = 6.894757 # MPa
PSI_ROOT = math.sqrt(1000 / KSI) # sqrt(psi) per sqrt(MPa), for the coefficients of the inch-pound edition
CONCRETE_STRAIN = 0.003 # the strain of the concrete at the compressed face (22.2.2.1)


def min_length() -> float:
    """the minimum in m of Ld (25.4.2.1(b)) and of laps (table 25.5.2.1): 300 mm, or 12 in"""
    return units.FOOT if units.current() is units.IMPERIAL else 0.30


def ld_coefficients(diameter: float) -> Tuple[float, float]:
    """the numbers that divide fy/sqrt(f'c) in MPa in table 25.4.2.3, for a bar up to No. 19 (#6) or a larger
    one: with enough clear spacing and cover, and in other cases"""
    is_small = diameter < 20
    if units.current() is units.IMPERIAL:
        return (25 / PSI_ROOT, 50 / 3 / PSI_ROOT) if is_small else (20 / PSI_ROOT, 40 / 3 / PSI_ROOT)
    return (2.1, 1.4) if is_small else (1.7, 1.1)


def grade_factor(fy_mpa: float) -> float:
    """psi_g of table 25.4.2.5: 1.0 up to Grade 420, 1.15 for Grade 550, 1.3 for Grade 690.
    A yield strength between two grades takes the higher grade."""
    if fy_mpa <= 420 + GRADE_TOLERANCE:
        return 1.0
    if fy_mpa <= 550 + GRADE_TOLERANCE:
        return 1.15
    return 1.3


def steel_modulus() -> float:
    """Es in MPa (20.2.2.2): 200 000 MPa, or 29 000 000 psi"""
    return 29_000 * KSI if units.current() is units.IMPERIAL else STEEL_MODULUS


def beta_1(fc_mpa: float) -> float:
    """depth of the rectangular stress block over that of the neutral axis (table 22.2.2.4.3)"""
    if units.current() is units.IMPERIAL:
        value = 0.85 - 0.05 * (fc_mpa / KSI - 4)
    else:
        value = 0.85 - 0.05 * (fc_mpa - 28) / 7
    return min(max(value, 0.65), 0.85)


def strength_reduction(steel_strain: float, fy_mpa: float) -> float:
    """phi for moment, other than with spirals (table 21.2.2)"""
    # 21.2.2.1: the yield strain is fy/Es, and may be taken as 0.002 for Grade 420 (60)
    is_grade_420 = abs(fy_mpa - 420) <= GRADE_TOLERANCE
    yield_strain = 0.002 if is_grade_420 else fy_mpa / steel_modulus()
    return min(max(0.65 + 0.25 * (steel_strain - yield_strain) / 0.003, 0.65), 0.9)


class ACI318(DesignCode):
    name = "ACI318"
    title = "ACI 318-19"
    top_bar_factor = 1.3 # psi_t, more than 300 mm of fresh concrete below the bar (table 25.4.2.5)
    bar_sizes = (8, 10, 12, 14, 16, 18, 20, 22, 25, 28, 32)
    concrete_strength_symbol = "f'c"
    resisting_moment_symbol = "phiMn"

    def basic_ld(self, fc: float, fy: float, diameter: int) -> float:
        # table 25.4.2.3, clear spacing >= db and cover >= db: fy*psi_g*db/(2.1*sqrt(fc')) up to No. 19,
        # /(1.7*sqrt(fc')) above; 25 and 20 in psi; psi_e = lambda = 1
        coefficient, _ = ld_coefficients(diameter)
        fy_mpa = to_mpa(fy)
        return (diameter/1000) * (fy_mpa * grade_factor(fy_mpa) / (math.sqrt(to_mpa(fc)) * coefficient))

    def ld(self, fc: float, fy: float, diameter: int, level: str, spacing_factor: float = 1.0) -> float:
        # 25.4.2.1: the greater of the table length, with psi_t for top bars, and 300 mm
        if level not in LEVELS:
            raise ValueError("level should be top or bottom")
        ld = self.basic_ld(fc, fy, diameter) * spacing_factor
        if level == "top":
            ld *= self.top_bar_factor
        return round_up(max(ld, min_length()), units.current().ld_step)

    def ld_spacing_factor(self, diameter: int, clear_spacing: float, clear_cover: float) -> float:
        # table 25.4.2.3: the short expressions need a clear cover of at least db and a clear spacing of at
        # least 2db (or db with the Code minimum stirrups throughout Ld, which a mat doesn't have);
        # other cases divide by 1.4 instead of 2.1 up to No. 19, by 1.1 instead of 1.7 above (in psi 50/3
        # instead of 25, and 40/3 instead of 20)
        db = diameter / 1000
        if clear_spacing >= 2 * db and clear_cover >= db:
            return 1.0
        enough, other = ld_coefficients(diameter)
        return enough / other

    def derived_lengths(self, diameter: int, ld_bottom: float) -> Dict[str, float]:
        lengths = super().derived_lengths(diameter, ld_bottom)
        lengths["ld_top"] = max(lengths["ld_top"], min_length())
        return lengths

    def basic_overlap(self, ld: float, diameter: int) -> float:
        # class B splice (table 25.5.2.1); ld here already has the 300 mm minimum of 25.4.2.1(b), which
        # the code leaves out of laps, so the lap is slightly conservative where that minimum governs
        return max(1.3 * ld, min_length())

    def bent_anchorage(self, ld: float, fc: float, fy: float, diameter: int, clear_spacing: float) -> float:
        # Ldh of a standard hook, 25.4.3.1: fy*psi_r*psi_c*db^1.5/(23*sqrt(fc')) in mm and MPa, or 55 in
        # inches and psi. psi_e = lambda = 1, and psi_o = 1 as the side cover of the bars of a mat is large
        db = diameter / 1000
        fc_mpa, fy_mpa = to_mpa(fc), to_mpa(fy)
        psi_r = 1.0 if clear_spacing + db >= 6 * db - 1e-9 else 1.6 # no ties around the hooks
        is_imperial = units.current() is units.IMPERIAL
        psi_c = min(fc_mpa / (15 * KSI if is_imperial else 105) + 0.6, 1.0)
        if is_imperial:
            length = fy_mpa * psi_r * psi_c / (55 / PSI_ROOT * math.sqrt(fc_mpa)) * (db / units.INCH) ** 1.5 * units.INCH
            return min(max(length, 8 * db, 6 * units.INCH), ld)
        length = fy_mpa * psi_r * psi_c / (23 * math.sqrt(fc_mpa)) * diameter ** 1.5 / 1000
        return min(max(length, 8 * db, 0.150), ld)

    def extension(self, diameter: int, effective_depth: float) -> float:
        # 7.7.3.3, for one-way slabs. The bars of two-way slabs (13.3.4.1) have minimum extensions as
        # fractions of the clear span instead (8.7.4.1.3), which are not checked
        return max(effective_depth, 12 * diameter/1000)

    def min_ratio(self, fc: float, fy: float, thickness: float, effective_depth: float) -> float:
        return 0.0018 # mat foundations 13.3.4.4 -> 8.6.1.1

    def thermal_min_ratio(self, fc: float, fy: float, thickness: float, effective_depth: float) -> float:
        return 0.0009 # half of the minimum steel, per face

    def min_ratio_label(self, fc: float, fy: float) -> str:
        return "0.0018"

    def max_gap(self, thickness: float, effective_depth: float) -> float:
        # 8.7.2.2: 2h and 450 mm (18 in) at critical sections; 3h elsewhere, which is not used
        return min(2 * thickness, 18 * units.INCH if units.current() is units.IMPERIAL else 0.45)

    def max_shear_interval(self, thickness: float, effective_depth: float) -> float:
        return effective_depth / 2 # table 8.7.6.3

    def resisting_moment(self, fc: float, fy: float, area: float, width: float, effective_depth: float) -> float:
        # 22.2 and 22.3: the rectangular stress block of 22.2.2.4, and phi of table 21.2.2
        if area <= 0:
            return 0.0
        fc_mpa, fy_mpa = to_mpa(fc), to_mpa(fy)
        block = beta_1(fc_mpa)
        c, stress = neutral_axis(area, width, effective_depth, 0.85 * fc_mpa * block, fy_mpa, CONCRETE_STRAIN, steel_modulus())
        phi = strength_reduction(CONCRETE_STRAIN * (effective_depth - c) / c, fy_mpa)
        return phi * area * to_tonf(stress) * (effective_depth - block * c / 2)


class ACI318_25(ACI318):
    name = "ACI318-25"
    title = "ACI 318-25"

    def bent_anchorage(self, ld: float, fc: float, fy: float, diameter: int, clear_spacing: float) -> float:
        # Ldh of a standard hook, 25.4.3.1: fy*psi_s*db/(50*sqrt(fc')) in psi. The 50 is converted to MPa (4.15)
        # and used for both units. The SI edition prints 21, which seems wrong: Ldh would be five times shorter, and the
        # same edition converts the 65 of 18.8.5.1 to 5.4. TODO: check with ACI's errata for the SI edition.
        # psi_s is that of table 25.4.3.2: 1.0 up to No. 29 (#9), 1.15 up to No. 36 (#11). psi_cc = psi_r = 1.0, which
        # is always allowed (25.4.3.2): 0.7 for a large cover isn't used, and a mat has no ties around the hooks.
        # 25.4.3.3 needs ties where both the side cover and the top or bottom cover are small; the side cover of the
        # bars is large
        db = diameter / 1000
        psi_s = 1.0 if diameter < 30 else 1.15
        is_imperial = units.current() is units.IMPERIAL
        length = to_mpa(fy) * psi_s / (50 / PSI_ROOT * math.sqrt(to_mpa(fc))) * db
        return min(max(length, 8 * db, 6 * units.INCH if is_imperial else 0.150), ld)
