from typing import List, Dict
from optibar.core.codes import DEFAULT_CODE, get_code
from optibar.core.units import METRIC, UnitSystem, using


class Rebar():
    """the values of the Special lengths page, from the rules of a design code"""

    @staticmethod
    def get_values(fc: float, fy: float, code: str = DEFAULT_CODE, units: UnitSystem = METRIC) -> Dict[str, Dict[str, Dict[int, float]]]:
        """the lengths of every bar size of the code, or of the units; raises ValueError if the code can't use the materials"""
        design_code = get_code(code)
        bar_sizes = units.bar_sizes or design_code.bar_sizes
        output = {
            'ld': {
                'top':{},
                'bottom': {},
            },
            'overlap': {
                'top': {},
                'bottom': {},
            },
            'bend': {
                'B90': {},
                'B135': {},
            }
        }
        for level in output['ld']:
            for d in bar_sizes:
                with using(units):
                    ld = design_code.ld(fc, fy, d, level)
                    output['ld'][level][d] = ld
                    output['overlap'][level][d] = design_code.overlap(ld, d)

        for degree in output['bend']:
            for d in bar_sizes:
                with using(units):
                    output['bend'][degree][d] = design_code.bend(d, int(degree[1:]))
        return output

    @staticmethod
    def calc_automatic(ld_bottom: List[float], code: str = DEFAULT_CODE, units: UnitSystem = METRIC) -> Dict[str, Dict[str, Dict[int, float]]]:
        """the top Ld and the overlaps that follow from the bottom Ld, given for the bar sizes of the code"""
        design_code = get_code(code)
        bar_sizes = units.bar_sizes or design_code.bar_sizes
        output = {
            'ld': {
                'top': {}
            },
            'overlap': {
                'bottom': {},
                'top': {}
            }
        }
        for i,rebar in enumerate(bar_sizes):
            with using(units):
                lengths = design_code.derived_lengths(rebar, ld_bottom[i])
            output['ld']['top'][rebar] = lengths['ld_top']
            output['overlap']['bottom'][rebar] = lengths['overlap_bottom']
            output['overlap']['top'][rebar] = lengths['overlap_top']
        return output
