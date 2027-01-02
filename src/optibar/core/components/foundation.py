from __future__ import annotations
from typing import Callable, Dict, List
from .config import Config
from .shear import ShearType, ShearZone
from typing import Iterator
from .rebar import RebarType, Rebar
from .strip import Strip
from .piece import Piece
from .collections import Bunch
from optibar.core.optimization.practical.practical import PracticalOptimization
from optibar.core.optimization.practical.errors import NotEnoughTypes
from optibar.core.optimization.shear import ShearOptimization, ShearType
from optibar.core.io.input import InputInterpreter
from .utilities import round_up
from optibar.core.units import current, set_current
import math

class Foundation():
    def __init__(self, input: InputInterpreter):
        strips = []
        self._strips: List[Strip] = strips
        self._shear_types = []
        self.input = input
        self.config = None

        self.errors: Dict = {}
        self.warnings: Dict = {} # keys may be 'min_gap', 'min_ratio' and 'excess_stack'
        for strip_data in input.get_strips():
            strips.append(Strip(strip_data))

    def _set_side_cover(self, side_cover: float) -> None:
        for strip in self._strips:
            strip.set_side_cover(side_cover)

    def _set_length_step(self, length_step: float) -> None:
        for strip in self._strips:
            strip.set_length_step(length_step)

    def _set_typical_rebar(self, typical_rebar_type: RebarType, thermal_rebar_type: RebarType, typical_arrangement):
        general_method = {
            'method': typical_arrangement['method'],
            'value' : typical_arrangement['value'],
        }
        for strip in self._strips:
            strip_data = {
                'top': {
                    'method':general_method,
                    'typical_rebar_type': typical_rebar_type,
                    'thermal_rebar_type': thermal_rebar_type,
                },
                'bottom': {
                    'method':general_method,
                    'typical_rebar_type': typical_rebar_type,
                    'thermal_rebar_type': thermal_rebar_type,
                },
            }
            if strip.name in typical_arrangement['exceptions']:
                for level in typical_arrangement['exceptions'][strip.name]:
                    special_method = {
                        'method': typical_arrangement['exceptions'][strip.name][level]['method'],
                        'value': typical_arrangement['exceptions'][strip.name][level]['value'],
                    }
                    strip_data[level] = {
                        'method': special_method,
                        'typical_rebar_type': RebarType(typical_arrangement['exceptions'][strip.name][level]['diameter']),
                        'thermal_rebar_type': thermal_rebar_type,
                    }
            strip.set_typical_rebar(strip_data)

    def _set_additional_rebar(self, rebar_type: RebarType, elimination: float):
        for strip in self._strips:
            strip.set_additional_rebar(rebar_type, elimination)

    def _set_shear_rebar(self, rebar_type: RebarType, shear_elimination: float, number_of_types: int):
        max_interval = self.config.code.max_shear_interval(
            thickness=self.input.get_min_thickness(),
            effective_depth=min(strip.get_min_effective_depth() for strip in self._strips),
        )
        shear_rebar = Rebar(rebar_type)
        shear_zones = []
        for strip in self._strips:
            strip.set_shear(shear_elimination)
            shear_zones.extend(strip.get_shear_zones())
        so = ShearOptimization(shear_rebar, max_interval, shear_zones, number_of_types)
        so.run()
        self._shear_types = so.get_shear_types()

    def get_shear_types(self) -> List[ShearType]:
        return self._shear_types

    def get_strip_shear_zones(self) -> List[List[ShearZone]]:
        shear_zones = []
        for strip in self._strips:
            shear_zones.append(strip.get_shear_zones())
        return shear_zones

    def _reduce_length_types(self, total_num_of_types: int, stack_num_of_types: int) -> List[Dict]:
        """reduces the length types of the foundation and of the stacks, and places the pieces.

        Returns:
            List[Dict]: the stacks that needed more types than the given number

        Raises:
            NotEnoughTypes: if the total number of types is not feasible
        """
        def get_pieces():
            for strip in self._strips:
                for piece in strip.get_additional_pieces():
                    yield piece
        def get_stacks():
            stack_dict = {}
            for strip in self._strips:
                stack_dict[strip.name] = strip.get_stacks()
            return stack_dict
        while True:
            is_unified = False
            fixed_lengths = {piece.get_cut_bar_length() for piece in get_pieces()} - {None}
            stack_excess_list = PracticalOptimization(
                get_pieces(), get_stacks(), total_num_of_types, stack_num_of_types, fixed_lengths).run()
            for strip in self._strips:
                if strip.adjust_reduced_type_lengths():
                    is_unified = True
            if not is_unified:
                return stack_excess_list
            for strip in self._strips:
                strip.refresh()

    def get_length_type_num(self) -> int:
        """the number of different lengths of the additional bars, as they are cut"""
        return len({
            current().round_length(subpiece.practical.get_length())
            for strip in self._strips for piece in strip.get_additional_pieces() for subpiece in piece.get_subpieces()
        })

    def _set_length_type_num(self, total_num_of_types: int, stack_num_of_types: int) -> None:
        """reduces the length types until the bars have at most total_num_of_types different lengths.

        A bar that doesn't fit in the strip with its chosen length is cut when it is placed, which can add
        lengths to the chosen ones. The reduction is then repeated from the start with one type less.
        If that is not feasible, more types are tried: the bars don't always use all the chosen lengths.
        """
        containers = [strip.copy_containers() for strip in self._strips]
        min_feasible_num = float('inf')

        def reduce(num_of_types: int) -> bool:
            """returns whether the bars have at most the given number of lengths"""
            nonlocal min_feasible_num
            for strip, strip_containers in zip(self._strips, containers):
                strip.set_containers(strip_containers)
            stack_excess_list = self._reduce_length_types(num_of_types, stack_num_of_types)
            length_type_num = self.get_length_type_num()
            min_feasible_num = min(min_feasible_num, length_type_num)
            if length_type_num > total_num_of_types:
                return False
            if len(stack_excess_list) > 0:
                self.warnings['excess_stack'] = stack_excess_list
            return True

        num_of_types = total_num_of_types
        try:
            while num_of_types > 0:
                if reduce(num_of_types):
                    return
                num_of_types -= 1
            num_of_types = total_num_of_types + 1
        except NotEnoughTypes as e:
            num_of_types = max(e.min_feasible_type_num, total_num_of_types + 1)
        while num_of_types <= min_feasible_num:
            try:
                if reduce(num_of_types):
                    return
                num_of_types += 1
            except NotEnoughTypes as e: # merged pieces can need more types than before
                num_of_types = max(e.min_feasible_type_num, num_of_types + 1)
        self.errors['total_type_num'] = {
            'num': total_num_of_types,
            'min_feasible_num': min_feasible_num
        }

    def get_additional_subpieces(self) -> Iterator[Piece]:
        strips = []
        for i,strip in enumerate(self._strips):
            strip_dict = strip.get_additional_piece_rows()
            strips.append({
                "top": [[subpiece for piece in row for subpiece in piece.get_subpieces()] for row in strip_dict["top"]],
                "bottom": [[subpiece for piece in row for subpiece in piece.get_subpieces()] for row in strip_dict["bottom"]]
            })
        return strips

    def get_drawing_data(self) -> List[Dict[str,List[List[Bunch]]]]:
        return [strip.get_drawing_data() for strip in self._strips]

    def get_typical_subpieces(self) -> Iterator[Piece]:
        strips = []
        for strip in self._strips:
            strip_dict = strip.get_typical_pieces()
            strips.append({
                "top": {
                    "subpieces": strip_dict["top"]["piece"].get_subpieces(),
                    "number": strip_dict["top"]["number"],
                    "type": strip_dict["top"]["type"]
                },
                "bottom": {
                    "subpieces": strip_dict["bottom"]["piece"].get_subpieces(),
                    "number": strip_dict["bottom"]["number"],
                    "type": strip_dict["bottom"]["type"]
                }
            })
        return strips

    def _get_min_gap_warning(self) -> List[Dict]:
        output = []
        for strip in self._strips:
            strip_min_gap_warning = strip.get_min_gap_warning()
            for level in strip_min_gap_warning:
                if strip_min_gap_warning[level]["error_type"] is not None:
                    output.append({
                        'strip_name': strip.name,
                        'level': level,
                        'detail': strip_min_gap_warning[level]
                    })
        return output

    def _set_min_gap_warning(self) -> None:
        min_gap_warnings = self._get_min_gap_warning()
        if len(min_gap_warnings) > 0:
            self.warnings['min_gap'] = min_gap_warnings

    def _get_min_ratio_warning(self) -> List[Dict]:
        output = []
        for strip in self._strips:
            strip_min_ratio_warning = strip.get_min_ratio_warning()
            for level in strip_min_ratio_warning:
                if strip_min_ratio_warning[level] is not None:
                    output.append({
                        'strip_name': strip.name,
                        'level': level,
                        'detail': strip_min_ratio_warning[level]
                    })
        return output

    def _set_min_ratio_warning(self) -> None:
        min_ratio_warnings = self._get_min_ratio_warning()
        if len(min_ratio_warnings) > 0:
            self.warnings['min_ratio'] = min_ratio_warnings

    def _get_max_gap_warning(self):
        output = []
        for strip in self._strips:
            strip_max_gap_warning = strip.get_max_gap_warning()
            for level in strip_max_gap_warning:
                if strip_max_gap_warning[level] is not None:
                    output.append({
                        'strip_name': strip.name,
                        'level': level,
                        'detail': strip_max_gap_warning[level]
                    })
        return output

    def _set_max_gap_warning(self) -> None:
        max_gap_warnings = self._get_max_gap_warning()
        if len(max_gap_warnings) > 0:
            self.warnings['max_gap'] = max_gap_warnings

    def _set_warning(self):
        self._set_max_gap_warning()
        self._set_min_gap_warning()
        self._set_min_ratio_warning()
        self._set_level_warning('ld_spacing', Strip.get_ld_spacing_warning)
        self._set_level_warning('lap_spacing', Strip.get_lap_spacing_warning)
        self._set_level_warning('lap_diameter', Strip.get_lap_diameter_warning)
        self._set_level_warning('bend_anchorage', Strip.get_bend_anchorage_warning)
        self._set_level_warning('side_strength', Strip.get_side_strength_warning)

    def _set_level_warning(self, key: str, get_details: Callable[[Strip], Dict]) -> None:
        """sets a warning with one entry for each level of a strip that has a detail"""
        output = []
        for strip in self._strips:
            for level, detail in get_details(strip).items():
                if detail is not None:
                    output.append({'strip_name': strip.name, 'level': level, 'detail': detail})
        if output:
            self.warnings[key] = output

    def get_shear_piece_list(self):
        piece_list = []
        for shear_zones in self.get_strip_shear_zones():
            for shear_zone in shear_zones:
                bend_length_135 = shear_zone.shear_type.rebar.get_bend_length(degree=135)
                bend_length_90 = shear_zone.shear_type.rebar.get_bend_length(degree=90)
                length = round_up(shear_zone.thickness + bend_length_135 + bend_length_90, current().stirrup_step)
                number = shear_zone.shear_type.number * math.ceil(shear_zone.period.get_length()/ shear_zone.shear_type.interval)
                piece_list.append({
                    "rebar": shear_zone.shear_type.rebar,
                    "number": number,
                    "length": length
                })
        return piece_list

    def get_strips_resistance_moment(self):
        strips = []
        for strip in self._strips:
            strips.append(strip.get_resistance_moment())
        return strips

    def get_strips_ultimate_moment(self):
        strips = []
        for strip in self._strips:
            strips.append(strip.get_ultimate_moment())
        return strips


    def run(self, config: Config) -> None:
        self.config = config
        set_current(config.units, config.stock_length)
        Rebar.special_lengths = config.special_lengths
        Rebar.code = config.code
        for strip in self._strips:
            strip.set_code(config.code)
        self._set_side_cover(config.side_cover)
        self._set_length_step(config.length_step)
        self._set_typical_rebar(config.typical_rebar_type, config.thermal_rebar_type, config.typical_arrangement)
        self._set_additional_rebar(config.additional_rebar_type, config.reinfordement_elimination)
        self._set_shear_rebar(config.shear_rebar_type, config.shear_elimination, config.shear_type_number)
        self._set_length_type_num(config.total_type_number, config.stack_type_number)
        self._set_warning()
