"""IS 456:2000, Plain and Reinforced Concrete, Code of Practice (India).

fc is taken as fck, the characteristic cube strength, as SAFE stores it for IS 456 models.
"""
from .base import DesignCode, STEEL_MODULUS, to_mpa

# design bond stress of plain bars in tension, tau_bd in MPa (26.2.1.1); (grade, tau_bd)
DESIGN_BOND_STRESS = ((40, 1.9), (35, 1.7), (30, 1.5), (25, 1.4), (20, 1.2))
DEFORMED_BAR_FACTOR = 1.6 # tau_bd increases by 60% for deformed bars (IS 1786)
PLAIN_BAR_MAX_FY = 300 # MPa; bars with a lower fy are taken as mild steel (Fe 250, IS 432)
BEND_ANCHORAGE_DIAMETERS = 8 # 26.2.2.1 (b): 4 phi for each 45 degrees of a bend
MIN_LAP_DIAMETERS = 30 # 26.2.5.1 (c): lap in flexural tension >= max(Ld, 30 phi)
LAP_SPACING, LAP_SPACING_DIAMETERS = 0.075, 6 # 26.2.5.1 (c) 2): clear distance between laps, the greater of both
LAP_COVER_DIAMETERS = 2 # 26.2.5.1 (c) 1)


def design_bond_stress(fck: float) -> float:
    """tau_bd in MPa of plain bars for the concrete grade fck (MPa); a grade between two rows
    takes the lower row"""
    for grade, tau_bd in DESIGN_BOND_STRESS:
        if fck >= grade - 1e-6:
            return tau_bd
    raise ValueError(f"IS 456 needs at least M20 for reinforced concrete (fck = {fck:.1f} MPa)")


def is_deformed(fy: float) -> bool:
    """fy in tonf/m^2"""
    return to_mpa(fy) > PLAIN_BAR_MAX_FY


class IS456(DesignCode):
    name = "IS456"
    title = "IS 456:2000"
    top_bar_factor = 1.0 # IS 456 has no casting position factor
    bar_sizes = (8, 10, 12, 16, 20, 25, 28, 32, 36, 40) # IS 1786 deformed bars
    concrete_strength_symbol = "fck"
    resisting_moment_symbol = "MuR" # IS 456 calls both moments Mu

    def basic_ld(self, fc: float, fy: float, diameter: int) -> float:
        # 26.2.1: Ld = phi * sigma_s / (4 * tau_bd), sigma_s = 0.87 fy
        tau_bd = design_bond_stress(to_mpa(fc))
        if is_deformed(fy):
            tau_bd *= DEFORMED_BAR_FACTOR
        return (diameter/1000) * 0.87 * to_mpa(fy) / (4 * tau_bd)

    def basic_overlap(self, ld: float, diameter: int) -> float:
        return max(ld, MIN_LAP_DIAMETERS * diameter/1000)

    def lap_factor(self, diameter: int, level: str, clear_spacing: float, clear_cover: float) -> float:
        # 26.2.5.1 (c): 1.4 for top bars with a small cover, 1.4 for laps close to each other, 2.0 for both.
        # All bars are taken to be lapped side by side in one section, see lap_spacing. The corner bars of a section, which also get 1.4 for a small cover, are not considered
        is_top = level == "top" and clear_cover < LAP_COVER_DIAMETERS * diameter/1000 - 1e-9
        is_close = clear_spacing < self.lap_spacing(diameter) - 1e-9
        return 2.0 if is_top and is_close else 1.4 if is_top or is_close else 1.0

    def lap_spacing(self, diameter: int) -> float:
        # the two bars of a lap lie side by side, so laps are one diameter closer to each other than the bars
        return max(LAP_SPACING, LAP_SPACING_DIAMETERS * diameter/1000) + diameter/1000

    # 26.2.5.1 (a) has 36 mm; a later amendment is reported to lower it to 32 mm, which is on the safe side.
    # The half millimetre is for the #10 bar, 32.3 mm
    max_lap_diameter = 32.5

    def bent_anchorage(self, ld: float, fc: float, fy: float, diameter: int, clear_spacing: float) -> float:
        return max(ld - BEND_ANCHORAGE_DIAMETERS * diameter/1000, 0)

    def extension(self, diameter: int, effective_depth: float) -> float:
        return max(effective_depth, 12 * diameter/1000) # 26.2.3.1

    def min_ratio(self, fc: float, fy: float, thickness: float, effective_depth: float) -> float:
        # 26.5.2.1, also for footings (34.5.1)
        return 0.0012 if is_deformed(fy) else 0.0015

    def min_ratio_label(self, fc: float, fy: float) -> str:
        return "0.0012" if is_deformed(fy) else "0.0015"

    def max_gap(self, thickness: float, effective_depth: float) -> float:
        return min(3 * effective_depth, 0.30) # 26.3.3 (b)(1), main bars of slabs

    def max_shear_interval(self, thickness: float, effective_depth: float) -> float:
        return min(0.75 * effective_depth, 0.30) # 26.5.1.5, vertical stirrups

    def resisting_moment(self, fc: float, fy: float, area: float, width: float, effective_depth: float) -> float:
        # 38.1 and annex G-1.1: the force of the concrete is 0.36 fck b xu, at 0.42 xu from the compressed face.
        # The depth of the neutral axis is limited to xu,max, so steel above that of a balanced section adds nothing
        if area <= 0:
            return 0.0
        max_depth = 0.0035 / (0.0055 + 0.87 * to_mpa(fy) / STEEL_MODULUS) * effective_depth
        xu = min(0.87 * fy * area / (0.36 * fc * width), max_depth)
        return 0.36 * fc * width * xu * (effective_depth - 0.42 * xu)
