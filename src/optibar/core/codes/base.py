"""The rules of a design code that OPTiBAR applies when it details the reinforcement.

The required steel areas come from SAFE, which designs them with its own code setting;
OPTiBAR only needs the detailing rules: anchorage (Ld), laps, bends, minimum steel and
the limits of the bar and stirrup spacing, and the resisting moment that is drawn next to the
moment of the loads.

Units follow the engine: fc and fy in tonf/m^2, bar diameters in mm, lengths in m. The lengths are
rounded up to the steps of the units of the run, see optibar.core.units.
"""
from __future__ import annotations
import math
from abc import ABC, abstractmethod
from typing import Dict, Tuple

from optibar.core import units
from optibar.core.components.utilities import round_up
from optibar.core.setting import (
    REBAR_90_BEND_COEFFICIENT,
    REBAR_135_BEND_COEFFICIENT,
)

LEVELS = ("top", "bottom")
STEEL_MODULUS = 200_000 # MPa


def to_mpa(stress: float) -> float:
    """tonf/m^2 to MPa"""
    return stress * 9.81 / 1000


def to_tonf(stress: float) -> float:
    """MPa to tonf/m^2"""
    return stress * 1000 / 9.81


def neutral_axis(area: float, width: float, effective_depth: float, concrete: float, yield_stress: float,
                 ultimate_strain: float, steel_modulus: float) -> Tuple[float, float]:
    """the depth of the neutral axis and the stress of the tension steel of a rectangular section at its
    ultimate moment. Plane sections remain plane, and the steel is elastic up to yield_stress.

    concrete is the compression force per unit of width and of neutral axis depth, ultimate_strain the strain
    of the concrete at the compressed face. Stresses are in the same unit."""
    depth = area * yield_stress / (concrete * width)
    if depth <= effective_depth * ultimate_strain / (ultimate_strain + yield_stress / steel_modulus):
        return depth, yield_stress
    # the concrete crushes before the steel yields:
    # concrete*width*x = area*steel_modulus*ultimate_strain*(d-x)/x
    k = area * steel_modulus * ultimate_strain / (concrete * width)
    depth = (math.sqrt(k**2 + 4 * k * effective_depth) - k) / 2
    return depth, steel_modulus * ultimate_strain * (effective_depth - depth) / depth


class DesignCode(ABC):
    name: str # the key used in the configuration, e.g. "ACI318"
    title: str # for people, e.g. "ACI 318"
    top_bar_factor: float = 1.0 # multiplies Ld of the top bars
    bar_sizes: Tuple[int, ...] # the bar diameters in mm that can be chosen
    concrete_strength_symbol: str # how the code names fc, e.g. "f'c" or "fck"
    resisting_moment_symbol: str # how the code names the resisting moment, in ASCII; "phi" stands for the Greek letter
    factored_moment_symbol: str = "Mu" # and the moment of the factored loads

    # Ld

    @abstractmethod
    def basic_ld(self, fc: float, fy: float, diameter: int) -> float:
        """the unrounded development length of a bottom bar in tension, in m"""

    def ld(self, fc: float, fy: float, diameter: int, level: str, spacing_factor: float = 1.0) -> float:
        """development length in m, rounded up; level is "top" or "bottom";
        spacing_factor from ld_spacing_factor"""
        if level not in LEVELS:
            raise ValueError("level should be top or bottom")
        ld = self.basic_ld(fc, fy, diameter) * spacing_factor
        if level == "top":
            ld *= self.top_bar_factor
        return round_up(ld, units.current().ld_step)

    def ld_spacing_factor(self, diameter: int, clear_spacing: float, clear_cover: float) -> float:
        """multiplies Ld of bars with the given clear spacing and clear cover in m; 1 unless the code
        asks for a longer Ld for closely spaced bars or small covers"""
        return 1.0

    # overlap

    @abstractmethod
    def basic_overlap(self, ld: float, diameter: int) -> float:
        """the unrounded tension lap length in m of a bar with the development length ld"""

    def overlap(self, ld: float, diameter: int, lap_factor: float = 1.0) -> float:
        """tension lap length in m, rounded up; lap_factor from lap_factor"""
        return round_up(self.basic_overlap(ld, diameter) * lap_factor, units.current().overlap_step)

    def lap_factor(self, diameter: int, level: str, clear_spacing: float, clear_cover: float) -> float:
        """multiplies the laps of bars with the given clear spacing and clear cover in m; 1 unless the code
        asks for longer laps for closely spaced bars or small covers"""
        return 1.0

    def lap_spacing(self, diameter: int) -> float:
        """the clear distance in m between laps below which lap_factor is more than 1; 0 if there is none"""
        return 0.0

    max_lap_diameter = math.inf # mm, the largest bar that may be lapped

    # bend

    def bend(self, diameter: int, degree: int) -> float:
        """the length in m of the bent leg; 90 for the bars of the mesh, 135 for the stirrups.
        These are detailing practice values shared by all codes."""
        if degree == 90:
            return round_up((diameter/1000) * REBAR_90_BEND_COEFFICIENT, units.current().bend_step)
        elif degree == 135:
            return round_up((diameter/1000) * REBAR_135_BEND_COEFFICIENT, units.current().bend_step)
        else:
            raise ValueError("degree should be 90 or 135")

    def derived_lengths(self, diameter: int, ld_bottom: float) -> Dict[str, float]:
        """the top Ld and both overlaps that follow from a given bottom Ld
        (the "Automatic" option of the special lengths)"""
        ld_top = self.top_bar_factor * ld_bottom
        return {
            "ld_top": round_up(ld_top, units.current().ld_step),
            "overlap_bottom": self.overlap(ld_bottom, diameter),
            "overlap_top": self.overlap(ld_top, diameter),
        }

    # bends at the sides

    @abstractmethod
    def bent_anchorage(self, ld: float, fc: float, fy: float, diameter: int, clear_spacing: float) -> float:
        """the length in m a bar needs from the section where it has its full strength to the outside of a
        standard 90 degree bend, instead of Ld; clear_spacing is that of the bars, in m"""

    # extension

    @abstractmethod
    def extension(self, diameter: int, effective_depth: float) -> float:
        """the least length in m that a bar runs past the point where it is no longer needed"""

    # whether the force of the bars has to cover the moment diagram at every section, also within their Ld
    partial_force = False

    def moment_shift(self, effective_depth: float) -> float:
        """the distance in m by which the moment diagram is moved outwards before Ld is measured from it;
        0 if the code measures Ld from the diagram itself"""
        return 0.0

    # minimum steel

    @abstractmethod
    def min_ratio(self, fc: float, fy: float, thickness: float, effective_depth: float) -> float:
        """minimum steel of a layer with typical rebars, as a ratio of the gross section b*h"""

    def thermal_min_ratio(self, fc: float, fy: float, thickness: float, effective_depth: float) -> float:
        """minimum steel of a layer that needs no flexural steel (thermal rebars), ratio of b*h:
        half of the minimum steel, per face"""
        return self.min_ratio(fc, fy, thickness, effective_depth) / 2

    @abstractmethod
    def min_ratio_label(self, fc: float, fy: float) -> str:
        """the minimum steel for people, e.g. "0.0018" """

    # spacing

    @abstractmethod
    def max_gap(self, thickness: float, effective_depth: float) -> float:
        """maximum spacing in m of the bars of a layer, centre to centre"""

    @abstractmethod
    def max_shear_interval(self, thickness: float, effective_depth: float) -> float:
        """maximum longitudinal spacing in m of the stirrups"""

    # resisting moment

    @abstractmethod
    def resisting_moment(self, fc: float, fy: float, area: float, width: float, effective_depth: float) -> float:
        """the design resisting moment in tonf.m of a rectangular section with the tension steel area in m^2;
        compression steel is not counted"""

    def __repr__(self) -> str:
        return f"<DesignCode {self.name}>"
