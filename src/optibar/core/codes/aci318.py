"""ACI 318 (SI units, ACI 318M). These are the rules OPTiBAR has always used."""
import math

from .base import DesignCode, to_mpa


class ACI318(DesignCode):
    name = "ACI318"
    title = "ACI 318"
    top_bar_factor = 1.3 # psi_t, more than 300 mm of fresh concrete below the bar (25.4.2.5)
    bar_sizes = (8, 10, 12, 14, 16, 18, 20, 22, 25, 28, 32)
    concrete_strength_symbol = "f'c"

    def basic_ld(self, fc: float, fy: float, diameter: int) -> float:
        # 25.4.2.3, clear spacing >= db and cover >= db: db*fy/(2.1*sqrt(fc')) up to 19 mm, /(1.7*sqrt(fc')) above
        coefficient = 2.1 if diameter < 20 else 1.7
        return (diameter/1000) * (to_mpa(fy) / (math.sqrt(to_mpa(fc)) * coefficient))

    def basic_overlap(self, ld: float, diameter: int) -> float:
        return 1.3 * ld # class B splice (25.5.2)

    def min_ratio(self, fc: float, fy: float, thickness: float, effective_depth: float) -> float:
        return 0.0018 # 7.6.1.1 / 24.4.3.2

    def thermal_min_ratio(self, fc: float, fy: float, thickness: float, effective_depth: float) -> float:
        return 0.0009 # half of the minimum steel, per face

    def min_ratio_label(self, fc: float, fy: float) -> str:
        return "0.0018"

    def max_gap(self, thickness: float, effective_depth: float) -> float:
        return 0.35

    def max_shear_interval(self, thickness: float, effective_depth: float) -> float:
        return thickness / 2
