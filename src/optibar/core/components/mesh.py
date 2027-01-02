from __future__ import annotations
from typing import List
from .diagram import Diagram
from .collections import Container, Stack
from .piece import Piece, Bend
from .rebar import Rebar
from optibar.core.optimization.required import RequiredOptimization
from .period import Period
from .utilities import round_down, round_up
import copy
import math
from typing import Union, Iterator
from optibar.core.units import current, stock_length
from optibar.core.codes import DesignCode, get_code
import warnings
import numpy as np

LENGTH_TOLERANCE = 1e-3 # m
MIN_WIDTH = 0.01 # m; the width used for the resisting moment where a strip has none
FULL_STRENGTH_AT_SIDE = 0.05 # m; a bar needed at full strength closer to the side is counted as needed at the side

class Section():
    def __init__(self, width, thickness, effective_thickness):
        self.width = width
        self.thickness = thickness
        self.effective_thickness = effective_thickness

class Mesh():
    def __init__(self, diagram: Diagram, section: Section):
        self.diagram = diagram
        self.container = Container(diagram)
        self.section = section
        self.typical_rebar_num = None
        self.side_cover = None
        self.length_step = current().default_length_step
        self.code: DesignCode = get_code()

    def set_side_cover(self, side_cover: float) -> None:
        self.side_cover = side_cover

    def set_length_step(self, length_step: float) -> None:
        self.length_step = length_step

    def set_code(self, code: DesignCode) -> None:
        self.code = code

    def _min_ratio(self) -> float:
        """the minimum steel ratio of b*h of the typical rebars"""
        rebar = self.typical_rebar
        return self.code.min_ratio(rebar.fc, rebar.fy, self.section.thickness, self.section.effective_thickness)

    def set_typical_rebar(
            self,
            typical_rebar: Rebar,
            thermal_rebar: Rebar,
            arrangement: dict[str,str|float]
        ) -> None:
        """inserts typical rebar and reduces the needed steel diagram

        Args:
            typical_rebar (Rebar): typical rebar
            thermal_rebar (Rebar): thermal rebar
            method (Dict): "method" : "MIN_RATIO" | "COUNT" | "INTERVAL" | "SMART"
                                    "count": int (if type == "COUNT")
                                    "interval": float (if type == "INTERVAL")
            arrangement (Dict[str]): the setting of typical rebar insertion
        """
        if self.diagram.is_positive():
            self.typical_type = 'typical'
            self.typical_rebar = typical_rebar
            min_ratio_area = self.section.width * self.section.thickness * self._min_ratio()
            min_ratio_num = math.ceil(min_ratio_area/self.typical_rebar.get_area())

            if arrangement["method"] == "MIN_RATIO":
                self.typical_rebar_num = min_ratio_num
                amount = self.typical_rebar_num * self.typical_rebar.get_area()
                self.diagram.insert_typical(amount)
            elif arrangement["method"] == "COUNT":
                self.typical_rebar_num = arrangement["value"]
                amount = self.typical_rebar_num * self.typical_rebar.get_area()
                self.diagram.insert_typical(amount)
            elif arrangement["method"] == "INTERVAL":
                interval_num = current().interval_num(self.section.width, arrangement["value"])
                self.typical_rebar_num = interval_num
                amount = self.typical_rebar_num * self.typical_rebar.get_area()
                self.diagram.insert_typical(amount)
            elif arrangement["method"] == "SMART":
                self.typical_rebar_num = min_ratio_num
                amount = self.typical_rebar_num * self.typical_rebar.get_area()
                self.diagram.insert_typical(amount)
                d = self.section.thickness
                while (self.diagram.get_side_distance() < d) and (self.diagram.get_middle_distance() < 2*d):
                    self.typical_rebar_num += 1
                    self.diagram.insert_typical(self.typical_rebar.get_area())
            else:
                raise ValueError("typical method type should be one of MIN_RATIO, COUNT,INTERVAL, SMART")
        else: # self.diagram.is_positive() == False
            self.typical_type = 'thermal'
            self.typical_rebar = thermal_rebar
            min_ratio_area = self.section.width * self.section.thickness * self.code.thermal_min_ratio(self.typical_rebar.fc, self.typical_rebar.fy, self.section.thickness, self.section.effective_thickness)
            rebar_num = math.ceil(min_ratio_area/self.typical_rebar.get_area())
            # centre to centre, from the first bar to the last
            width = self.section.width - 2 * self.side_cover - thermal_rebar.get_diameter_mm()/1000
            if width >= thermal_rebar.get_diameter_mm()/1000 + current().min_rebar_gap:
                rebar_num = max(rebar_num, 2) # one at each side; a narrower strip has room for one bar only
                while width / (rebar_num - 1) > self.code.max_gap(self.section.thickness, self.section.effective_thickness) + 1e-9:
                    rebar_num += 1
            self.typical_rebar_num = rebar_num
            amount = self.typical_rebar_num * self.typical_rebar.get_area()
            self.diagram.insert_typical(amount)

    def set_additional_rebar(self, additional_rebar: Rebar, additional_elimination: float) -> None:
        """inserts additional rebar and keeps them in the container.
        the process of generating practical lengths is called here.

        Args:
            additional_rebar (Rebar): rebar

        """
        self.additional_rebar = additional_rebar
        self._insert_additional(additional_elimination)
        self._set_spacing()
        self._theoretical_to_practical()

    def _set_spacing(self) -> None:
        """gives the clear spacing and cover of the bars to their rebars, which may lengthen Ld or the laps.
        The spacing is taken where the required steel is largest, with the typical rebars and one
        additional rebar of every row there; it doesn't change when the bars get their lengths."""
        max_station = self.diagram.get_max_point(self._get_bounds()).station
        additional_num = sum(1 for piece in self.container.get_pieces()
                             if piece.theoretical.start <= max_station <= piece.theoretical.end)
        bars = [self.typical_rebar] * self.typical_rebar_num + [self.additional_rebar] * additional_num
        width = self.section.width - 2 * self.side_cover
        gap_num = len(bars) - 1
        self.clear_spacing = (width - sum(bar.get_diameter_mm()/1000 for bar in bars)) / gap_num if gap_num > 0 else float('inf')
        cover = self.section.thickness - self.section.effective_thickness # to the centre of the bars
        self.clear_cover = cover - max(bar.get_diameter_mm() for bar in bars)/2000 if bars else cover
        self._spaced_rebars = [self.typical_rebar] + ([self.additional_rebar] if additional_num else [])
        for rebar in self._spaced_rebars:
            rebar.set_spacing(max(self.clear_spacing, 0), cover - rebar.get_diameter_mm()/2000)

    def _get_clear_spacing(self) -> float | None:
        """the clear spacing for the warnings; None if there is a single bar"""
        return None if math.isinf(self.clear_spacing) else current().clean(max(self.clear_spacing, 0))

    def get_ld_spacing_warning(self):
        """the rebars of this level whose Ld is longer because of their clear spacing or cover"""
        lengthened = [rebar for rebar in self._spaced_rebars if rebar.spacing_factor > 1]
        if not lengthened:
            return None
        return {
            'gap': self._get_clear_spacing(),
            'min_gap': 2 * max(rebar.get_diameter_mm() for rebar in lengthened) / 1000, # 2 db
            'cover': current().clean(self.clear_cover),
            'diameters': [rebar.get_diameter_mm() for rebar in lengthened],
            'ld': [rebar.get_ld() for rebar in lengthened],
        }

    def _get_lapped_rebars(self) -> list[tuple[Rebar, int]]:
        """the rebars of this level with bars that are lapped, and the number of their laps"""
        typical = self.get_typical_piece().get_num_of_pieces("practical") - 1
        additional = sum(piece.get_num_of_pieces("practical") - 1 for piece in self.container.get_pieces())
        laps = [(self.typical_rebar, typical * self.typical_rebar_num), (self.additional_rebar, additional)]
        return [(rebar, number) for rebar, number in laps if number > 0]

    def get_lap_spacing_warning(self) -> dict | None:
        """the lapped rebars of this level whose laps are longer because of their clear spacing or cover"""
        lengthened = [rebar for rebar, _ in self._get_lapped_rebars() if rebar.lap_factor > 1]
        if not lengthened:
            return None
        return {
            'gap': self._get_clear_spacing(),
            'min_gap': max(self.code.lap_spacing(rebar.get_diameter_mm()) for rebar in lengthened),
            'cover': current().clean(self.clear_cover),
            'diameters': [rebar.get_diameter_mm() for rebar in lengthened],
            'factors': [rebar.lap_factor for rebar in lengthened],
            'overlaps': [rebar.get_overlap_length() for rebar in lengthened],
        }

    def get_lap_diameter_warning(self) -> dict | None:
        """the lapped rebars of this level that are too large to be lapped"""
        large = [(rebar, number) for rebar, number in self._get_lapped_rebars()
                 if rebar.get_diameter_mm() > self.code.max_lap_diameter]
        if not large:
            return None
        return {
            'diameters': [rebar.get_diameter_mm() for rebar, _ in large],
            'laps': sum(number for _, number in large),
        }

    def get_typical_piece(self) -> Piece:
        period = self._get_bounds()
        period.start -= self.typical_rebar.get_bend_length()
        period.end += self.typical_rebar.get_bend_length()
        piece = Piece(self.typical_rebar, period)
        piece.bend.start = self.typical_rebar.get_bend_length()
        piece.bend.end = self.typical_rebar.get_bend_length()
        piece.required = period
        self._set_piece_upper_bound(piece)
        self._round_piece(piece)
        self._set_piece_practical(piece)
        return piece

    def _get_bounds(self) -> Period:
        bounds = self.diagram.get_bounds()
        bounds.start += self.side_cover
        bounds.end -= self.side_cover
        return bounds

    def _insert_additional(self, additional_elimination) -> None:
        """inserts additional rebars and initializes the theoretical periods
        if period length is less than the ELIMINATION_LENGTH it should be eliminated.
        the resulting pieces are stored in container.
        """
        bar_area = self.additional_rebar.get_area()
        self._additional_demand = [(station, area / bar_area) for station, area
                                   in zip(self.diagram.get_stations(), self.diagram.get_values())]
        while self.diagram.is_positive():
            periods = self.diagram.insert_additional(self.additional_rebar.get_area())
            row = [] # row of pieces
            for period in periods:
                if period.get_length() > additional_elimination:
                    piece = Piece(rebar=self.additional_rebar, theoretical=period)
                    row.append(piece)
            if len(row) > 0:
                self.container.add_row(row)

    def _set_required(self) -> None:
        """gets stacks from container and adds optimized required lengths to them.
        """
        extension = self.code.extension(self.additional_rebar.get_diameter_mm(), self.section.effective_thickness)
        for stack in self.container.get_stacks("theoretical"):
            RequiredOptimization(stack, d_length=extension, ld_length=self.additional_rebar.get_ld(),
                                 shift=self._get_moment_shift(),
                                 demand=self._additional_demand if self.code.partial_force else None)

    def _get_moment_shift(self) -> float:
        return self.code.moment_shift(self.section.effective_thickness)

    def _bend_piece(self, piece: Piece, above: Bend = None) -> None:
        """bends or cuts the ends of a piece that pass the sides, less the side cover. An end is bent if
        - the theoretical end passes the side,
        - or Ld doesn't fit between the section where the bar is needed at full strength and the side,
        - or the piece above it in the stack is bent there.
        If only the extension past the theoretical end passes the side, the bar is cut there.
        """
        bend_length = piece.rebar.get_bend_length()
        bounds = self._get_bounds()
        above = above or Bend()
        # theoretical exceed
        if piece.theoretical.start < bounds.start:
            piece.bend.start = bend_length
            piece.theoretical.start = bounds.start - bend_length
            piece.required.start = piece.theoretical.start
        if piece.theoretical.end > bounds.end:
            piece.bend.end = bend_length
            piece.theoretical.end = bounds.end + bend_length
            piece.required.end = piece.theoretical.end
        # required exceed
        if piece.required.start < bounds.start and piece.bend.start == 0:
            if self._room_at_side(piece, "start") < piece.rebar.get_ld() - LENGTH_TOLERANCE or above.start > 0:
                piece.bend.start = bend_length
                piece.required.start = bounds.start - bend_length
            else:
                piece.required.start = bounds.start
        if piece.required.end > bounds.end and piece.bend.end == 0:
            if self._room_at_side(piece, "end") < piece.rebar.get_ld() - LENGTH_TOLERANCE or above.end > 0:
                piece.bend.end = bend_length
                piece.required.end = bounds.end + bend_length
            else:
                piece.required.end = bounds.end

    def _room_at_side(self, piece: Piece, side: str) -> float:
        """the length in m for the anchorage of the bar before the side, less the side cover: from the section
        where it is needed at full strength, in the moment diagram shifted by the code"""
        return max(self._full_strength_to_side(piece, side) - self._get_moment_shift(), 0)

    def _full_strength_to_side(self, piece: Piece, side: str) -> float:
        """the distance in m between the section where the bar is needed at full strength in the moment
        diagram of SAFE and the side, less the side cover"""
        bounds = self._get_bounds()
        if side == "start":
            return max(piece.full_strength.start - bounds.start, 0)
        return max(bounds.end - piece.full_strength.end, 0)

    def _bend_stack_base(self) -> None:
        for stack in self.container.get_stacks("theoretical"):
            above = None
            for piece in stack.get_pieces():
                self._bend_piece(piece, above)
                above = piece.bend

    def _get_short_bends(self) -> tuple[list[tuple[Piece, str]], float]:
        """the ends of the additional bars that are too short even with a bend: the piece and side of each one,
        and the length they need, in m"""
        ends = [(piece, side) for piece in self.container.get_pieces() for side in ("start", "end")]
        rebar = self.additional_rebar
        ld = rebar.get_ld()
        needed = self.code.bent_anchorage(ld, rebar.fc, rebar.fy, rebar.get_diameter_mm(), max(self.clear_spacing, 0))
        return [end for end in ends if self._room_at_side(*end) < min(ld, needed) - LENGTH_TOLERANCE], needed

    def get_bend_anchorage_warning(self) -> dict | None:
        """the bent bars without enough length before the bend, with the worst one"""
        ends, needed = self._get_short_bends()
        rooms = [self._room_at_side(*end) for end in ends if self._full_strength_to_side(*end) >= FULL_STRENGTH_AT_SIDE]
        if not rooms:
            return None
        return {
            'ends': len(rooms),
            'length': current().clean(min(rooms)),
            'min_length': current().clean(needed),
        }

    def get_side_strength_warning(self) -> dict | None:
        """the bars needed at full strength at the side itself, which no bend can anchor"""
        ends = sum(self._full_strength_to_side(*end) < FULL_STRENGTH_AT_SIDE for end in self._get_short_bends()[0])
        return {'ends': ends} if ends > 0 else None

    def _set_upper_bound(self) -> None:
        """sets the upper bound property for all the pieces
        """
        for piece in self.container.get_pieces():
            self._set_piece_upper_bound(piece)

    def _set_piece_upper_bound(self, piece:Piece) -> None:
        """sets the length_upper_bound property
        """
        if piece.get_num_of_pieces("required") > 1:
            piece.length_upper_bound = stock_length()
        else:
            piece_upper_bound = self._get_bounds().get_length() + piece.bend.start + piece.bend.end
            piece.length_upper_bound = min(piece_upper_bound, stock_length())

    def _refresh(self) -> None:
        """refreshes all the pieces to their initial status
        """
        for piece in self.container.get_pieces():
            piece.refresh()

    def _round_piece(self, piece: Piece):
        """rounds the length of the smallest subpiece of the piece, and sets its shortest_piece_length.

        It is rounded up to the length step. If it doesn't fit then, it is rounded up to the smaller steps,
        from large to small. Only if none of them fits it is rounded down, to the smallest step: the piece
        is then shorter than required, by as little as possible.
        In a piece made of several bars, it is long enough to keep the bar next to it out of its bend.
        """
        tolerance = 1e-6 # of the floating point lengths
        length = piece.get_min_shortest_piece_length()
        upper_bound = piece.length_upper_bound + tolerance
        steps = [self.length_step] + [step for step in sorted(current().length_steps, reverse=True) if step < self.length_step]
        for step in steps:
            revised_length = round_up(length - tolerance, step)
            if revised_length <= upper_bound:
                break
        else:
            revised_length = round_down(min(length + tolerance, upper_bound), steps[-1])
        piece.shortest_piece_length = revised_length

    def _round(self):
        for piece in self.container.get_pieces():
            self._round_piece(piece)

    def _unify(self, by: str) -> bool:
        """try to unify all intersecting pieces based on their <by> lengths in the container
        Args:
            by (str): could be required or practical
        Returns:
            bool: if any pieces are unified, return True else return False.
        """
        stacks = self.container.get_stacks(by)
        banned_stack_pairs = []

        is_unified = False
        for row in self.container.get_rows():
            row_piece_stacks = []
            for piece in row:
                piece_stacks = []
                for stack in stacks:
                    if piece in stack.get_pieces():
                        piece_stacks.append(stack)
                row_piece_stacks.append(piece_stacks)
            if self._unify_row(row,by, row_piece_stacks, banned_stack_pairs):
                is_unified = True
        return is_unified

    def _unify_row(self, row: List[Piece], by: str, row_piece_stacks, banned_stack_pairs) -> bool:
        """
        try to unify all intersecting pieces based on their <by> lengths in a row
        try all possible partitionings and choose the best.
        Args:
            by (str): could be required or practical
        Returns:
            bool: if any pieces are unified, return True else return False.
        """
        def partition(collection: List[object]) -> List[List[object]]:
            """returns all partitions of the input collection

            Args:
                collection (List[object]): list of any object

            Returns:
                List[List[object]]: [description]

            Yields:
                Iterator[List[List[object]]]: partitition of the input collection
            """
            if len(collection) == 1:
                yield [ collection ]
                return

            first = collection[0]
            for smaller in partition(collection[1:]):
                # insert `first` in first subpartition's subsets
                yield [[ first ] + smaller[0]] + smaller[1:]
                # put `first` in its own subset
                yield [ [ first ] ] + smaller
        rebar = self.additional_rebar
        sublist = []
        is_unified = False
        i = 0
        while i < len(row):
            sublist.append(i)
            if i < len(row)-1 and getattr(row[i],by).has_intersection_with(getattr(row[i+1],by)) and \
                not any([row[i] in pair[0].get_pieces() and row[i+1] in pair[1].get_pieces() for pair in banned_stack_pairs]):
                i += 1
                continue
            if len(sublist) == 1:
                sublist = []
                i += 1
                continue
            # find the min partitioning
            min_value = float("inf")
            min_parts = None
            for parts in partition(sublist):
                length_sum = 0
                for part in parts: # part : List[Piece]
                    length = getattr(row[part[-1]],by).end - getattr(row[part[0]],by).start
                    length_sum += Piece.get_net_length(length, rebar.get_overlap_length())
                if length_sum < min_value:
                    min_value = length_sum
                    min_parts = parts
            # determine not unified pieces and add them to the stack ban list
            # to prevent aggregation of these stacks in upper rows
            for j in range(len(min_parts)-1):
                for start_index in min_parts[j]:
                    for end_index in min_parts[j+1]:
                        for stack_start in row_piece_stacks[start_index]:
                            for stack_end in row_piece_stacks[end_index]:
                                pair = (stack_start, stack_end)
                                if pair not in banned_stack_pairs:
                                    banned_stack_pairs.append(pair)

            # aggregate pieces and replace
            if max(map(len, min_parts)) > 1: # if partition has a sublist of length greater than one
                pieces = [] # new pieces
                for part in min_parts:
                    period = Period(row[part[0]].theoretical.start, row[part[-1]].theoretical.end)
                    pieces.append(Piece(rebar= rebar, theoretical= period))
                # replace new pieces and assign correct index to i
                del row[sublist[0]: sublist[-1]+1] # delete aggregated
                row[sublist[0]:sublist[0]] = pieces
                is_unified = True
            i += 1 - sum(list(map(lambda x: len(x)-1, min_parts)))
            sublist = []
        return is_unified

    def _set_practical(self, by: str):
        """sets practical period of all pieces, based on their shortest piece length
        and considers stack of pieces according to their <by>(required or practical) property.

        Args:
            by (str): could be required or practical
        """
        for stack in self.container.get_stacks(by=by):
            pieces = list(reversed(stack.get_pieces())) # longer to shorter
            for i in range(len(stack)):
                if i == 0:
                    self._set_piece_practical(piece= pieces[i])
                else:
                    self._set_piece_practical(piece= pieces[i], base_piece= pieces[i-1])

    def _set_piece_practical(self, piece: Piece, base_piece: Piece= None):
        """set practical period based on shortest_piece_length property.
        See the "Adjusting the length of a piece" algorithm in docs/source/explanation/practical.md.

        A piece or base piece bent only at the end is mirrored (x -> -x) so that
        `_place_piece` only has to handle bends at the start.

        Args:
            base_piece (Piece, optional): the base piece to be considered to revise length.
                Defaults to None.
        """
        delta = piece.shortest_piece_length - piece.get_shortest_piece_length("required")
        required = piece.required

        if piece.bend.start > 0 and piece.bend.end > 0:
            # bent at both ends: already as long as it can be, so it can only get shorter
            if delta <= 0:
                required.end += delta
            piece.practical = Period(required.start, required.end)
            return

        if piece.bend.start == 0 and piece.bend.end == 0 and delta < 0:
            # not bent, shorter: take the same amount off both ends
            start = required.start - delta/2
            end = required.end + delta/2
            required.start = start
            required.end = end
            if piece.theoretical.start < start:
                piece.theoretical.start = start
            if piece.theoretical.end > end:
                piece.theoretical.end = end
            piece.practical = Period(start, end)
            return

        base_bend = base_piece.bend if base_piece is not None else Bend()
        flip = piece.bend.end > 0 or (
            piece.bend.start == 0 and base_bend.start == 0 and base_bend.end > 0)
        if flip:
            frame = lambda p: Period(-p.end, -p.start)
            swap = lambda b: Bend(b.end, b.start)
        else:
            frame = lambda p: Period(p.start, p.end)
            swap = lambda b: Bend(b.start, b.end)

        local_required = frame(required)
        local_bend = swap(piece.bend)
        practical, takes_base_length = _place_piece(
            required=local_required,
            bend=local_bend,
            delta=delta,
            bounds=frame(self._get_bounds()),
            base=frame(base_piece.practical) if base_piece is not None else None,
            base_bend=swap(base_bend),
            bend_length=piece.rebar.get_bend_length(),
        )

        # write back in place: required may be the same object as theoretical
        new_required = frame(local_required)
        required.start, required.end = new_required.start, new_required.end
        new_bend = swap(local_bend)
        piece.bend.start, piece.bend.end = new_bend.start, new_bend.end
        if takes_base_length:
            piece.shortest_piece_length = base_piece.shortest_piece_length
        piece.practical = frame(practical)
        if not takes_base_length:
            self._round_cut_piece(piece)

    def _round_cut_piece(self, piece: Piece) -> None:
        """rounds a piece down to the smallest length step if it was cut off when it was placed.

        The reduction of the length types can give a piece a length that doesn't fit in the strip. It then
        ends at the sides of the strip, with whatever length is left. The rest is taken off the unbent ends.
        Pieces made of several bars keep their length, as their overlap takes up the difference.
        """
        tolerance = 1e-3 # the shortest piece length is found from lengths rounded to 1 mm
        practical, required, theoretical = piece.practical, piece.required, piece.theoretical
        length = practical.get_length()
        if length > stock_length() + tolerance or length > piece.shortest_piece_length - tolerance:
            return
        if piece.bend.start > 0 and piece.bend.end > 0:
            return
        rest = length - round_down(length + tolerance, min(current().length_steps))
        if rest < tolerance:
            return
        if piece.bend.start > 0:
            start, end = practical.start, practical.end - rest
        elif piece.bend.end > 0:
            start, end = practical.start + rest, practical.end
        else:
            start, end = practical.start + rest/2, practical.end - rest/2
        piece.practical = Period(start, end)
        for period in (required, theoretical):
            period.start = max(period.start, start)
            period.end = min(period.end, end)

    def get_stacks(self) -> list[Stack]:
        """returns list if stacks based on their practical period
        """
        return self.container.get_stacks(by="practical")

    def get_additional_pieces(self) -> Iterator[Piece]:
        """return an Iterator over all the pieces

        Returns:
            List[Piece]: list of pieces
        """
        return self.container.get_pieces()

    def get_piece_rows(self) -> list[list[Piece]]:
        return reversed(self.container.get_rows())

    def _get_effective_area_diagram(self) -> Diagram:
        """return diagram of the effective As area of the rebar

        Returns:
            Diagram: diagram of effective area of the rebar
        """
        # initialize diagram
        diagram = Diagram(
            stations = [self.diagram.get_bounds().start, self.diagram.get_bounds().end],
            areas = [0,0]
        )
        # add additional rebars
        for piece in self.container.get_pieces():
            bends = {
                "start":piece.bend.start > 0 ,
                "end": piece.bend.end > 0
            }
            stations = None
            if piece.bend.start > 0 and piece.bend.end > 0:
                stations = []
            elif piece.bend.start > 0 and piece.bend.end == 0:
                stations = [piece.practical.end - piece.rebar.get_ld(), piece.practical.end]
            elif piece.bend.start == 0 and piece.bend.end > 0:
                stations = [piece.practical.start, piece.practical.start + piece.rebar.get_ld()]
            else: # piece.bend.start == 0 and piece.bend.end == 0
                stations = [
                    piece.practical.start, piece.practical.start + piece.rebar.get_ld(),
                    piece.practical.end - piece.rebar.get_ld(), piece.practical.end
                ]
            value = piece.rebar.get_area()
            diagram.increase_area(bends=bends, stations=stations, value=value)
        # add typical rebars
        diagram.increase_area(
            bends = {"start": True, "end": True},
            stations = [],
            value = self.typical_rebar.get_area() * self.typical_rebar_num
        )
        return diagram

    def get_resistance_moment_diagram(
            self,
            widths: list[float],
            stations: list[float],
            fy: float,
            fc: float
        ) -> Diagram:
        """the resisting moment along the strip, by the design code of the run

        Args:
            widths: the widths of the strip at the stations
            stations: the stations of the widths
            fy (float): yield strength of the steel
            fc (float): strength of the concrete

        Returns:
            Diagram: diagram of the resistance moment
        """
        area_diagram = self._get_effective_area_diagram()
        area_diagram_stations = area_diagram.get_stations()
        areas_diagram_values = area_diagram.get_values()
        extended_stations = sorted(list(set(stations + area_diagram_stations)))
        interpolated_areas = np.interp(extended_stations, area_diagram_stations, areas_diagram_values)
        interpolated_widths = np.interp(extended_stations, stations, widths)

        depth = self.section.effective_thickness
        moments = [
            self.code.resisting_moment(fc, fy, area, width if width > 0 else MIN_WIDTH, depth)
            for area, width in zip(interpolated_areas, interpolated_widths)
        ]
        return Diagram(stations=extended_stations, areas=moments)

    def get_drawing_data(self):
        return self.container.get_drawing_data()

    def _theoretical_to_practical(self):
        """process theoretical pieces to practical ones
        after this process they are ready to reduce their length type
        """
        def sub_process():
            """inserts required and unifies until no unification happens.
            """
            while True:
                self._set_required()
                is_unified = self._unify(by="required")
                if is_unified:
                    self._refresh()
                else:
                    break
        # first set required
        # then round and unify
        while True:
            sub_process()
            self._bend_stack_base()
            self._set_upper_bound()
            self._round()
            self._set_practical(by="required")
            is_unified = self._unify(by="practical")
            if is_unified:
                self._refresh()
            else:
                break

    def _copy(self, container: Container) -> Container:
        # the diagram and the rebar don't change any more, so the copies share them
        return copy.deepcopy(container, {id(shared): shared for shared in (self.diagram, self.additional_rebar)})

    def copy_container(self) -> Container:
        return self._copy(self.container)

    def set_container(self, container: Container) -> None:
        """sets a copy, so the given container can be used again"""
        self.container = self._copy(container)

    def refresh(self) -> None:
        self._refresh()
        self._theoretical_to_practical()

    def adjust_reduced_type_lengths(self) -> bool:
        """it is assumed that the length types are reduced and shortest piece length
        property is assigned.
        """
        self._set_practical(by="practical")
        is_unified = self._unify(by="practical")
        return is_unified

    def _get_min_gap(self):
        # get max station of original diagram
        max_station = self.diagram.get_max_point(self._get_bounds()).station
        # calculate number of additional rebars in max station
        additional_rebar_num = 0 # number of additional rebars
        for piece in self.container.get_pieces():
            if piece.practical.start <= max_station <= piece.practical.end:
                additional_rebar_num += 1
        # calculate min gap between rebars
        width = self.section.width - 2 * self.side_cover
        gap_length = max(0,width - (additional_rebar_num * (self.additional_rebar.get_diameter_mm() / 1000)) - (self.typical_rebar_num * (self.typical_rebar.get_diameter_mm() / 1000)))
        gap_num = self.typical_rebar_num + additional_rebar_num - 1
        if gap_num > 0:
            return gap_length / gap_num
        else:
            return float('inf')

    def _get_max_gap(self):
        """the spacing of the bars, centre to centre, where the required steel is smallest. Next to bars of
        two sizes it is taken with the larger one, which gives the larger spacing."""
        # get min station of original diagram
        min_station = self.diagram.get_min_point(self._get_bounds()).station
        # calculate number of additional rebars in max station
        additional_rebar_num = 0 # number of additional rebars
        for piece in self.container.get_pieces():
            if piece.practical.start <= min_station <= piece.practical.end:
                additional_rebar_num += 1
        # calculate the spacing of the rebars
        width = self.section.width - 2 * self.side_cover
        gap_length = width - (additional_rebar_num * (self.additional_rebar.get_diameter_mm() / 1000)) - (self.typical_rebar_num * (self.typical_rebar.get_diameter_mm() / 1000))
        gap_num = self.typical_rebar_num + additional_rebar_num - 1
        if gap_num > 0:
            rebars = [self.typical_rebar] * (self.typical_rebar_num > 0) + [self.additional_rebar] * (additional_rebar_num > 0)
            return gap_length / gap_num + max(rebar.get_diameter_mm() for rebar in rebars) / 1000
        else:
            return float('-inf')

    def get_max_gap_warning(self):
        max_gap = current().clean(self._get_max_gap())
        limit = self.code.max_gap(self.section.thickness, self.section.effective_thickness)
        if max_gap > limit + 1e-9:
            return {
                'gap': max_gap,
                'max_gap': limit,
            }
        else:
            return None

    def get_min_gap_warning(self):
        min_gap = current().clean(self._get_min_gap())
        output = {'gap': min_gap}
        if min_gap < current().min_rebar_gap:
            output['error_type'] = 'MIN_GAP'
            output['min_gap'] = current().min_rebar_gap
        elif min_gap < min(self.typical_rebar.get_diameter_mm() /1000, self.additional_rebar.get_diameter_mm() /1000):
            output['error_type'] = 'REBAR_DIAMETER'
            output['min_gap'] = min(self.typical_rebar.get_diameter_mm() /1000, self.additional_rebar.get_diameter_mm() /1000)
        else:
            output['error_type'] = None
        return output

    def get_min_ratio_warning(self):
        if self.typical_type == 'typical':
            min_ratio_area = self.section.width * self.section.thickness * self._min_ratio()
            min_ratio_num = math.ceil(min_ratio_area/self.typical_rebar.get_area())
            if self.typical_rebar_num < min_ratio_num:
                return {
                    'num': self.typical_rebar_num,
                    'min_num': min_ratio_num
                }
            else:
                return None
        else:
            return None


def _snap_or_center(required: Period, delta: float, limits: Period) -> Period:
    """lengthens `required` by `delta` inside `limits`.
    If adding all of `delta` to one end reaches that limit, the piece is aligned
    with it and the rest goes to the other end; otherwise both ends get delta/2.
    """
    length = required.get_length()
    if required.start - delta <= limits.start:
        start = limits.start
        return Period(start, min(start + length + delta, limits.end))
    if required.end + delta >= limits.end:
        end = limits.end
        return Period(max(end - length - delta, limits.start), end)
    return Period(required.start - delta/2, required.end + delta/2)


def _place_piece(
        required: Period,
        bend: Bend,
        delta: float,
        bounds: Period,
        base: Period | None,
        base_bend: Bend,
        bend_length: float,
    ) -> tuple[Period, bool]:
    """places a piece that is not bent at its end, and whose base piece, if the piece
    is not bent, is not bent only at its end. The caller mirrors the other cases.
    Changes `required` and `bend` in place where the piece gets bent.

    Returns:
        the practical period, and whether the piece takes the length of the base piece.
    """
    length = required.get_length()

    if bend.start > 0:
        # bent at the start: only the end moves
        if delta < 0:
            required.end += delta
            return Period(required.start, required.end), False
        if base is None:
            return Period(required.start, min(required.end + delta, bounds.end)), False
        if base_bend.end > 0:
            if required.end + delta >= base.end:
                # reaches the bent end of the base piece: bend there too
                bend.end = bend_length
                required.end = base.end
                return Period(required.start, base.end), False
            return Period(required.start, min(required.end + delta, bounds.end)), False
        return Period(required.start, min(required.end + delta, base.end, bounds.end)), False

    # not bent, longer
    if base is None or (base_bend.start > 0 and base_bend.end > 0):
        return _snap_or_center(required, delta, bounds), False
    if base_bend.start == 0:
        return _snap_or_center(required, delta, base), False

    # the base piece is bent only at the start
    reaches_base_end = required.end + delta >= base.end
    if reaches_base_end and base.end - length - delta >= bounds.start:
        # align with the unbent end of the base piece
        return Period(base.end - length - delta, base.end), False
    if required.start - delta <= bounds.start - bend_length:
        # long enough to reach the side and be bent there
        bend.start = bend_length
        start = bounds.start - bend_length
        required.start = start
        return Period(start, min(start + length + delta, base.end)), False
    if reaches_base_end:
        # aligned with the base piece it would pass the side: copy the base piece
        bend.start = bend_length
        required.start = base.start
        return Period(base.start, base.end), True
    # reaches neither end
    if required.start - delta/2 >= bounds.start:
        return Period(required.start - delta/2, required.end + delta/2), False
    start = bounds.start
    return Period(start, start + length + delta), False
