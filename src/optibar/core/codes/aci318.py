"""ACI 318-19 (SI units, ACI 318M-19); the clause numbers are the same in ACI 318-25."""
import math
from typing import Dict

from optibar.core.components.utilities import round_up
from optibar.core.setting import REBAR_LD_ROUND_UNIT
from .base import DesignCode, LEVELS, to_mpa

MIN_LD = 0.30 # m, 25.4.2.1(b)
MIN_LAP = 0.30 # m, table 25.5.2.1
GRADE_TOLERANCE = 0.5 # MPa, so that a grade converted from other units still counts as that grade


def grade_factor(fy_mpa: float) -> float:
    """psi_g of table 25.4.2.5: 1.0 up to Grade 420, 1.15 for Grade 550, 1.3 for Grade 690.
    A yield strength between two grades takes the higher grade."""
    if fy_mpa <= 420 + GRADE_TOLERANCE:
        return 1.0
    if fy_mpa <= 550 + GRADE_TOLERANCE:
        return 1.15
    return 1.3


class ACI318(DesignCode):
    name = "ACI318"
    title = "ACI 318"
    top_bar_factor = 1.3 # psi_t, more than 300 mm of fresh concrete below the bar (table 25.4.2.5)
    bar_sizes = (8, 10, 12, 14, 16, 18, 20, 22, 25, 28, 32)
    concrete_strength_symbol = "f'c"

    def basic_ld(self, fc: float, fy: float, diameter: int) -> float:
        # table 25.4.2.3, clear spacing >= db and cover >= db: fy*psi_g*db/(2.1*sqrt(fc')) up to No. 19,
        # /(1.7*sqrt(fc')) above; psi_e = lambda = 1
        coefficient = 2.1 if diameter < 20 else 1.7
        fy_mpa = to_mpa(fy)
        return (diameter/1000) * (fy_mpa * grade_factor(fy_mpa) / (math.sqrt(to_mpa(fc)) * coefficient))

    def ld(self, fc: float, fy: float, diameter: int, level: str, spacing_factor: float = 1.0) -> float:
        # 25.4.2.1: the greater of the table length, with psi_t for top bars, and 300 mm
        if level not in LEVELS:
            raise ValueError("level should be top or bottom")
        ld = self.basic_ld(fc, fy, diameter) * spacing_factor
        if level == "top":
            ld *= self.top_bar_factor
        return round_up(max(ld, MIN_LD), REBAR_LD_ROUND_UNIT)

    def ld_spacing_factor(self, diameter: int, clear_spacing: float, clear_cover: float) -> float:
        # table 25.4.2.3: the short expressions need a clear cover of at least db and a clear spacing of at
        # least 2db (or db with the Code minimum stirrups throughout Ld, which a mat doesn't have);
        # other cases divide by 1.4 instead of 2.1 up to No. 19, by 1.1 instead of 1.7 above
        db = diameter / 1000
        if clear_spacing >= 2 * db and clear_cover >= db:
            return 1.0
        return 2.1 / 1.4 if diameter < 20 else 1.7 / 1.1

    def derived_lengths(self, diameter: int, ld_bottom: float) -> Dict[str, float]:
        lengths = super().derived_lengths(diameter, ld_bottom)
        lengths["ld_top"] = max(lengths["ld_top"], MIN_LD)
        return lengths

    def basic_overlap(self, ld: float, diameter: int) -> float:
        # class B splice (table 25.5.2.1); ld here already has the 300 mm minimum of 25.4.2.1(b), which
        # the code leaves out of laps, so the lap is slightly conservative where that minimum governs
        return max(1.3 * ld, MIN_LAP)

    def min_ratio(self, fc: float, fy: float, thickness: float, effective_depth: float) -> float:
        return 0.0018 # mat foundations 13.3.4.4 -> 8.6.1.1

    def thermal_min_ratio(self, fc: float, fy: float, thickness: float, effective_depth: float) -> float:
        return 0.0009 # half of the minimum steel, per face

    def min_ratio_label(self, fc: float, fy: float) -> str:
        return "0.0018"

    def max_gap(self, thickness: float, effective_depth: float) -> float:
        return 0.35 # practice value; 8.7.2.2 allows min(2h, 450 mm) at critical sections

    def max_shear_interval(self, thickness: float, effective_depth: float) -> float:
        return effective_depth / 2 # table 8.7.6.3
