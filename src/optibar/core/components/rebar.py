from __future__ import annotations
from enum import Enum
import math
from typing import override
from optibar.core.codes import DesignCode, get_code

class Rebar():
    special_lengths = None # lengths set by the user; they replace the ones of the code
    code: DesignCode = get_code() # the design code of the run, set by Foundation.run

    def __init__(self, rebar_type: RebarType, fc: float = None, fy: float = None, level: str = None) -> None:
        self.rebar_type = rebar_type
        self.fc = fc
        self.fy = fy
        self.level = level
        self.spacing_factor = 1.0 # of Ld, from the clear spacing and cover of the bars, see set_spacing
        self.lap_factor = 1.0 # of the overlap, likewise
        if not any((fc is None, fy is None, level is None)):
            self._ld_length = Rebar.calc_ld(fc, fy, rebar_type, level)
        else:
            self._ld_length = None

    @classmethod
    def calc_ld(cls, fc: float, fy: float, rebar_type: RebarType, level: str) -> float:
        """ level should be "top" or "bottom" """
        if cls.special_lengths is not None:
            return cls.special_lengths['ld'][level][cls.special_lengths['diameters'].index(rebar_type.value)]
        return cls.code.ld(fc, fy, rebar_type.value, level)

    @classmethod
    def calc_bend_legth(cls, rebar_type: RebarType, degree: float) -> float:
        if cls.special_lengths is not None:
            return cls.special_lengths['bend']['B'+str(degree)][cls.special_lengths['diameters'].index(rebar_type.value)]
        return cls.code.bend(rebar_type.value, degree)


    @classmethod
    def calc_overlap_length(cls, fc: float, fy: float, rebar_type: RebarType, level: str) -> None:
        if cls.special_lengths is not None:
            return cls.special_lengths['overlap'][level][cls.special_lengths['diameters'].index(rebar_type.value)]
        return cls.code.overlap(Rebar.calc_ld(fc, fy, rebar_type, level), rebar_type.value)

    def set_spacing(self, clear_spacing: float, clear_cover: float) -> None:
        """lengthens Ld, and with it the overlap, or the overlap alone, if the code asks for it at this clear
        spacing and cover in m. Special lengths set by the user are kept as they are."""
        if Rebar.special_lengths is not None or self._ld_length is None:
            return
        self.spacing_factor = Rebar.code.ld_spacing_factor(self.rebar_type.value, clear_spacing, clear_cover)
        self._ld_length = Rebar.code.ld(self.fc, self.fy, self.rebar_type.value, self.level, self.spacing_factor)
        self.lap_factor = Rebar.code.lap_factor(self.rebar_type.value, self.level, clear_spacing, clear_cover)

    def get_area(self) -> float:
        diameter: float = self.rebar_type.value
        return (math.pi * (diameter ** 2))/(4 * 1e6)

    def get_ld(self) -> float:
        return self._ld_length

    def get_overlap_length(self) -> float:
        if Rebar.special_lengths is not None and self.level is not None:
            return Rebar.calc_overlap_length(self.fc, self.fy, self.rebar_type, self.level)
        return Rebar.code.overlap(self._ld_length, self.rebar_type.value, self.lap_factor)

    def get_bend_length(self, degree: float = 90) -> float:
        return Rebar.calc_bend_legth(self.rebar_type, degree)

    def get_diameter_mm(self) -> float:
        return self.rebar_type.value

    @override
    def __eq__(self, o: object) -> bool:
        return all((
            self.rebar_type == o.rebar_type,
            self._ld_length == o._ld_length,
            self.lap_factor == o.lap_factor
        ))

class RebarType(Enum):
    T8 = 8
    T10 = 10
    T12 = 12
    T14 = 14
    T16 = 16
    T18 = 18
    T20 = 20
    T22 = 22
    T25 = 25
    T28 = 28
    T32 = 32
    T36 = 36
    T40 = 40
    # US bars, see optibar.core.units
    N3 = 9.525
    N4 = 12.7
    N5 = 15.875
    N6 = 19.05
    N7 = 22.225
    N8 = 25.4
    N9 = 28.6512
    N10 = 32.258
    N11 = 35.814
