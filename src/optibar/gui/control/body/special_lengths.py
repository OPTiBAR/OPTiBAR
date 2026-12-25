from typing import List, Dict
from optibar.core.codes import DEFAULT_CODE, get_code


class Rebar():
    """the values of the Special lengths page, from the rules of a design code"""

    @staticmethod
    def get_values(fc: float, fy: float, code: str = DEFAULT_CODE) -> Dict[str, Dict[str, Dict[int, float]]]:
        """the lengths of every bar size of the code; raises ValueError if the code can't use the materials"""
        design_code = get_code(code)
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
            for d in design_code.bar_sizes:
                ld = design_code.ld(fc, fy, d, level)
                output['ld'][level][d] = ld
                output['overlap'][level][d] = design_code.overlap(ld, d)

        for degree in output['bend']:
            for d in design_code.bar_sizes:
                output['bend'][degree][d] = design_code.bend(d, int(degree[1:]))
        return output

    @staticmethod
    def calc_automatic(ld_bottom: List[float], code: str = DEFAULT_CODE) -> Dict[str, Dict[str, Dict[int, float]]]:
        """the top Ld and the overlaps that follow from the bottom Ld, given for the bar sizes of the code"""
        design_code = get_code(code)
        output = {
            'ld': {
                'top': {}
            },
            'overlap': {
                'bottom': {},
                'top': {}
            }
        }
        for i,rebar in enumerate(design_code.bar_sizes):
            lengths = design_code.derived_lengths(rebar, ld_bottom[i])
            output['ld']['top'][rebar] = lengths['ld_top']
            output['overlap']['bottom'][rebar] = lengths['overlap_bottom']
            output['overlap']['top'][rebar] = lengths['overlap_top']
        return output
