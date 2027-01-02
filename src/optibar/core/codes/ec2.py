"""Eurocode 2, EN 1992-1-1:2004 + AC:2010, with the recommended values (no National Annex).

fc is taken as fck, the characteristic cylinder strength, as SAFE stores it for Eurocode models.
"""
import math
from typing import Tuple

from optibar.core import units
from optibar.core.components.utilities import round_up
from .base import DesignCode, LEVELS, STEEL_MODULUS, neutral_axis, to_mpa, to_tonf

GAMMA_C = 1.5 # partial factor of concrete (2.4.2.4)
GAMMA_S = 1.15 # partial factor of reinforcing steel (2.4.2.4)
ALPHA_CC = 1.0 # long term effects on the compressive strength (3.1.6 (1))
ALPHA_CT = 1.0 # long term effects on the tensile strength (3.1.6 (2))
MIN_FCK, MAX_FCK = 12, 90 # C12/15 to C90/105 (3.1.2 (2))
FBD_MAX_FCK = 60 # fctd in fbd is limited to that of C60/75 (8.4.2 (2))
POOR_BOND = 0.7 # eta_1 of the top bars of slabs thicker than 250 mm (8.4.2 (2), figure 8.2)
LAP_FACTOR = 1.5 # alpha_6: all bars lapped in one section (8.7.3, table 8.3)


def fctm(fck: float) -> float:
    """mean tensile strength in MPa (table 3.1)"""
    if fck <= 50:
        return 0.30 * fck ** (2/3)
    return 2.12 * math.log(1 + (fck + 8) / 10)


def bond_strength(fck: float, diameter: int) -> float:
    """fbd in MPa of ribbed bars in good bond conditions (8.4.2)"""
    fctd = ALPHA_CT * 0.7 * fctm(min(fck, FBD_MAX_FCK)) / GAMMA_C
    eta_2 = 1.0 if diameter <= 32 else (132 - diameter) / 100
    return 2.25 * eta_2 * fctd


def stress_block(fck: float) -> Tuple[float, float, float]:
    """lambda, eta and eps_cu3 of the rectangular stress distribution (3.1.7 (3), table 3.1)"""
    if fck <= 50:
        return 0.8, 1.0, 0.0035
    return 0.8 - (fck - 50) / 400, 1.0 - (fck - 50) / 200, (2.6 + 35 * ((90 - fck) / 100) ** 4) / 1000


def check_fck(fck: float) -> None:
    if not MIN_FCK - 1e-6 <= fck <= MAX_FCK + 1e-6:
        raise ValueError(f"EN 1992-1-1 covers C12/15 to C90/105 (fck = {fck:.1f} MPa)")


class EC2(DesignCode):
    name = "EC2"
    title = "Eurocode 2"
    top_bar_factor = 1 / POOR_BOND # mats are thicker than 250 mm, their top bars are in poor bond conditions
    bar_sizes = (8, 10, 12, 14, 16, 20, 25, 28, 32, 40) # 8 mm and more in footings (9.8.2.1)
    concrete_strength_symbol = "fck"
    resisting_moment_symbol = "MRd"
    factored_moment_symbol = "MEd"

    def basic_ld(self, fc: float, fy: float, diameter: int) -> float:
        """the basic required anchorage length lb,rqd of a bar stressed to fyd (8.4.3)"""
        fck = to_mpa(fc)
        check_fck(fck)
        fyd = to_mpa(fy) / GAMMA_S
        return (diameter/1000) / 4 * fyd / bond_strength(fck, diameter)

    def ld(self, fc: float, fy: float, diameter: int, level: str, spacing_factor: float = 1.0) -> float:
        """the design anchorage length lbd of a straight bar in tension, alpha_1..5 = 1 (8.4.4)"""
        if level not in LEVELS:
            raise ValueError("level should be top or bottom")
        lb_rqd = self.basic_ld(fc, fy, diameter) * spacing_factor
        if level == "top":
            lb_rqd *= self.top_bar_factor
        lb_min = max(0.3 * lb_rqd, 10 * diameter/1000, 0.100)
        return round_up(max(lb_rqd, lb_min), units.current().ld_step)

    def basic_overlap(self, ld: float, diameter: int) -> float:
        # 8.7.3: l0 = alpha_6 * lbd >= l0,min
        return max(LAP_FACTOR * ld, 15 * diameter/1000, 0.200)

    def bent_anchorage(self, ld: float, fc: float, fy: float, diameter: int, clear_spacing: float) -> float:
        # 8.4.4, table 8.2: alpha_1 = 0.7 for bends with c_d > 3 phi, or else 1. c_d is half of the clear
        # spacing (figure 8.3 b); the side cover only matters for the outermost bars
        alpha_1 = 0.7 if clear_spacing / 2 > 3 * diameter/1000 else 1.0
        return min(max(alpha_1 * ld, 10 * diameter/1000, 0.100), ld)

    def extension(self, diameter: int, effective_depth: float) -> float:
        return effective_depth # the shift of the moment diagram, a_l = d without shear reinforcement (6.2.2 (5), 9.3.1.1 (4))

    partial_force = True # 9.2.1.3 (3), figure 9.2: the force grows linearly over the anchorage length

    def moment_shift(self, effective_depth: float) -> float:
        # 9.2.1.3 (2), 9.3.1.1 (4): a_l = d. The anchorage starts where the bar is needed at full strength
        # in the shifted diagram (figure 9.2)
        return effective_depth

    def min_ratio(self, fc: float, fy: float, thickness: float, effective_depth: float) -> float:
        # 9.3.1.1 (1) and 9.2.1.1 (1): As,min = 0.26 fctm/fyk bt d >= 0.0013 bt d
        ratio_of_bd = max(0.26 * fctm(to_mpa(fc)) / to_mpa(fy), 0.0013)
        return ratio_of_bd * effective_depth / thickness

    def min_ratio_label(self, fc: float, fy: float) -> str:
        ratio_of_bd = max(0.26 * fctm(to_mpa(fc)) / to_mpa(fy), 0.0013)
        return f"{ratio_of_bd:.5f} of b·d"

    def max_gap(self, thickness: float, effective_depth: float) -> float:
        # 9.3.1.1 (3), principal reinforcement of slabs in areas of maximum moment or with concentrated
        # loads; min(3h, 400 mm) elsewhere is not used
        return min(2 * thickness, 0.25)

    def max_shear_interval(self, thickness: float, effective_depth: float) -> float:
        return 0.75 * effective_depth # 9.3.2 (4), vertical links of slabs

    def resisting_moment(self, fc: float, fy: float, area: float, width: float, effective_depth: float) -> float:
        # 6.1, with the rectangular stress distribution of 3.1.7 (3) and the steel of 3.2.7 (2) b), which has a
        # horizontal top branch without a strain limit
        if area <= 0:
            return 0.0
        fck = to_mpa(fc)
        block, eta, strain = stress_block(fck)
        fcd = ALPHA_CC * fck / GAMMA_C
        x, stress = neutral_axis(area, width, effective_depth, block * eta * fcd, to_mpa(fy) / GAMMA_S, strain, STEEL_MODULUS)
        return area * to_tonf(stress) * (effective_depth - block * x / 2)
