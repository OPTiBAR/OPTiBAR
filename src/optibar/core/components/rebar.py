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

    def get_area(self) -> float:
        diameter: int = self.rebar_type.value
        return (math.pi * (diameter ** 2))/(4 * 1e6)

    def get_ld(self) -> float:
        return self._ld_length

    def get_overlap_length(self) -> float:
        return Rebar.code.overlap(self._ld_length, self.rebar_type.value)

    def get_bend_length(self, degree: float = 90) -> float:
        return Rebar.calc_bend_legth(self.rebar_type, degree)

    def get_diameter_mm(self) -> int:
        return self.rebar_type.value

    @override
    def __eq__(self, o: object) -> bool:
        return all((
            self.rebar_type == o.rebar_type,
            self._ld_length == o._ld_length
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
