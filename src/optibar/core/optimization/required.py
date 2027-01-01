from __future__ import annotations
from typing import List, NoReturn
from bisect import bisect_left
from enum import Enum
from optibar.core.components.collections import Stack
from optibar.core.components.period import Period

def _interpolate(points: List[tuple[float, float]], distance: float) -> float:
    """the value at the distance, of points sorted by their distance; that of the nearest end outside them"""
    i = bisect_left(points, distance, key=lambda point: point[0])
    if i == 0 or i == len(points):
        return points[min(i, len(points) - 1)][1]
    (x1, y1), (x2, y2) = points[i-1], points[i]
    return y1 + (y2 - y1) * (distance - x1) / (x2 - x1)


class RequiredLengthDP():
    """gets a list of lengths in ascending order and two lengths d and Ld.
    and returns the selected lengths and status of the domination.
    """
    def __init__(self, lengths: List[float], d_length: float, ld_length: float, shift: float = 0.0,
                 demand: List[tuple[float, float]] = None):
        """[summary]

        Args:
            lengths (List[float]): list of lengths in ascending order
            d_length (float): the least extension past the theoretical end: the effective depth d, or
                12 db if the design code asks for it and it is longer
            ld_length (float): Ld length
            shift (float): the distance the moment diagram is moved outwards before Ld is measured from it
            demand (List[tuple[float, float]]): the points of the diagram of additional steel, before the
                shift: distances from the base in ascending order, and the number of bars needed. If given, the
                force developed by the bars within Ld of their end has to cover it
        """
        self.shift = shift
        self.demand = demand
        self.d_length = d_length
        self.ld_length = ld_length
        self.lengths = lengths # ascending
        self._needed_sums = self._get_needed_sums() if demand else []
        self._run()
        self._retrieve_selected_lengths()

    class Pair():
        """helper class for dynamic programming algorithm
        """
        def __init__(self):
            self.value = None
            self.ref = None
            self.domination: DominationType = None

        def __eq__(self, other: object) -> bool:
            return all((
                round(self.value,3) == round(other.value,3),
                self.ref == other.ref,
                self.domination == other.domination
            ))

        def __str__(self):
            return (f"Pair: [value: {self.value}, ref: {self.ref}, domination: {self.domination}]")

    class SelectedLength():
        """helper class for retrieving new lengths from calculation results
        """
        def __init__(self, index: int, domination: DominationType):
            self.index: int = index
            self.domination: DominationType = domination
        def __eq__(self, other: object):
            return all((
                self.index == other.index,
                self.domination == other.domination
            ))
        def __str__(self):
            return (f"SelectedLength: [index: {self.index}, domination: {self.domination}]")

    def _get_needed_sums(self) -> List[tuple[float, List[float]]]:
        """for every point of the demand, and every theoretical end, its distance from the base and the
        running sums of the bars needed there: sums[j] is for the bars before bar j.

        The last bar covers the demand up to one bar, the one before it up to two bars, and so on. Past its
        theoretical end, a bar isn't needed: a demand there belongs to other bars of its row.
        """
        points = self.demand + [(length, _interpolate(self.demand, length)) for length in self.lengths]
        result = []
        for distance, bars in points:
            sums = [0.0]
            for j, length in enumerate(self.lengths):
                needed = min(max(bars - (len(self.lengths) - 1 - j), 0), 1) if length >= distance - 1e-9 else 0
                sums.append(sums[-1] + needed)
            result.append((distance, sums))
        return result

    def _get_full_strength(self, previous: int, last: int) -> float:
        """the distance from the base up to which the bars previous+1..last, which end together, are needed
        at full strength: the theoretical end of the bar before them, or the base if previous is -1.

        If the demand is given, the force of the bars, which grows linearly over Ld from their end, also has to
        cover it further out. Where a share s of their force is needed, they run s * Ld further, as if they
        were needed at full strength (1 - s) * Ld before. The demand is linear between its points, so these
        and the theoretical ends are the only sections to check.
        """
        distance = self.lengths[previous] if previous >= 0 else 0
        for station, sums in self._needed_sums:
            share = (sums[last + 1] - sums[previous + 1]) / (last - previous)
            if share > 1e-6:
                distance = max(distance, station - (1 - share) * self.ld_length)
        return distance

    def _get_ends(self, previous: int, last: int) -> tuple[float, float]:
        """the least distances from the base to the end of the bars previous+1..last, for Ld and for d"""
        return self._get_full_strength(previous, last) + self.shift + self.ld_length, self.lengths[last] + self.d_length

    def _run(self) -> NoReturn:
        lengths = self.lengths # local ref for clarity
        ends = {(k, j): self._get_ends(k, j) for j in range(len(lengths)) for k in range(-1, j)}
        container = []
        self._container = container
        for i in range(len(lengths)):
            row = []
            container.append(row)
            for j in range(len(lengths)):
                if j < i:
                    row.append(None)
                else:
                    row.append(self.Pair())
        for i in range(len(lengths)):
            for j in range(i,len(lengths)):
                if i == 0:
                    ld_end, d_end = ends[-1, j]
                    container[i][j].value = max(ld_end, d_end) * (j+1)
                    if ld_end > d_end:
                        domination = DominationType.LD
                    else:
                        domination = DominationType.D
                    container[i][j].domination = domination
                else:
                    min_value = float("inf")
                    min_index = None
                    min_domination = None
                    for k in range(i-1, j): # doesn't include j
                        ld_end, d_end = ends[k, j]
                        value = container[i-1][k].value + (j-k) * max(ld_end, d_end)
                        if ld_end > d_end:
                            domination = DominationType.LD
                        else:
                            domination = DominationType.D
                        if value < min_value:
                            min_value = value
                            min_index = k
                            min_domination = domination
                    container[i][j].value = min_value
                    container[i][j].ref = min_index
                    container[i][j].domination = min_domination

    def _retrieve_selected_lengths(self) -> None:
        """returns the list of indices that results in the minimum total length
        and the domination status of each one
        """
        min_value = float("inf")
        min_index = None
        for i in range(len(self.lengths)):
            if self._container[i][len(self.lengths)-1].value < min_value:
                min_value = self._container[i][len(self.lengths)-1].value
                min_index = i

        row_index = min_index
        col_index = len(self.lengths)-1
        selected_lengths = []
        while (row_index >= 0):
            selected_length = self.SelectedLength(index=col_index, domination=self._container[row_index][col_index].domination)
            selected_lengths.append(selected_length)
            col_index = self._container[row_index][col_index].ref
            row_index -= 1
        self._selected_lengths = selected_lengths

    def get_results(self) -> List[IncreasedLength]:
        increased_lengths = []
        selected_lengths = list(reversed(self._selected_lengths))
        i = 0
        for j,selected_length in enumerate(selected_lengths):
            base_length = None
            previous = -1 if j == 0 else selected_lengths[j-1].index
            full_strength = self._get_full_strength(previous, selected_length.index)
            ld_end, d_end = self._get_ends(previous, selected_length.index)
            base_length = ld_end if selected_length.domination == DominationType.LD else d_end
            for k in range(i,selected_length.index+1):
                increased_length = IncreasedLength(addition = base_length - self.lengths[k], domination=selected_length.domination, full_strength=full_strength)
                increased_lengths.append(increased_length)
            i = selected_length.index+1
        return increased_lengths

class IncreasedLength():
    def __init__(self, addition: float, domination: DominationType, full_strength: float = None):
        self.addition = addition
        self.domination = domination
        self.full_strength = full_strength # distance from the base
    def __eq__(self, other: IncreasedLength):
        return all((
            round(self.addition,3) == round(other.addition,3),
            self.domination == other.domination
        ))
    def __str__(self):
        return (f"IncreasedLength: [addition: {self.addition}, domination: {self.domination}]")

class DominationType(Enum):
    D = 0
    LD = 1

class PieceDomination():
    def __init__(self, start=None, end=None):
        self.start = start
        self.end = end
    def __eq__(self, other: PieceDomination) -> bool:
        return all((
            self.start == other.start,
            self.end == other.end
        ))
    def __str__(self):
        return f"Piece Domination:({self.start}, {self.end})"


class RequiredOptimization():
    def __init__(self, stack: Stack, d_length: float, ld_length: float, shift: float = 0.0,
                 demand: List[tuple[float, float]] = None):
        """see RequiredLengthDP; here, the demand has stations instead of distances"""
        self.stack = stack
        self.shift = shift
        self.demand = demand
        self.d_length = d_length
        self.ld_length = ld_length
        self._run()

    def _extract_lengths(self, side: str) -> List[float]:
        """extracts list of lengths for each side of the stack

        Args:
            side (str): it could be "start" or "end"

        Returns:
            List[float]: list of lengths in ascending order
        """
        lengths = []
        for piece in self.stack.get_pieces():
            lengths.append(abs(self.stack.peak_station - getattr(piece.theoretical,side)))
        return lengths

    def _extract_demand(self, side: str) -> List[tuple[float, float]] | None:
        """the demand on one side of the base, with the distances from the base in ascending order"""
        if self.demand is None:
            return None
        sign = -1 if side == "start" else 1
        points = [(sign * (station - self.stack.peak_station), bars) for station, bars in self.demand]
        return [point for point in points[::sign] if point[0] >= 0]

    def _initialize_required(self) -> None:
        """initializes required period and domination for each piece of stack
        """
        for piece in self.stack.get_pieces():
            if piece.required is None:
                piece.required = Period()
                piece.domination = PieceDomination()
                piece.full_strength = Period()

    def _set_required(self, side:str, increased_lengths: List[IncreasedLength])->None:
        """sets the required period value for each side according to the given
        increased lengths.

        Args:
            side (str): could be "start" or "end"
            increased_lengths (List[IncreasedLength]): containing the addition value and the domination status
        """
        for i in range(len(self.stack)):
            station = None
            piece = self.stack.get_pieces()[i]
            distance = increased_lengths[i].full_strength
            full_strength = self.stack.peak_station + (-distance if side == "start" else distance)
            if side == "start":
                station = getattr(piece.theoretical, side) - increased_lengths[i].addition
                if piece.required.start is not None:
                    station = min(station, piece.required.start)
                    full_strength = min(full_strength, piece.full_strength.start)
            else:
                station = getattr(piece.theoretical, side) + increased_lengths[i].addition
                if piece.required.end is not None:
                    station = max(station, piece.required.end)
                    full_strength = max(full_strength, piece.full_strength.end)

            setattr(piece.required, side, station)
            setattr(piece.full_strength, side, full_strength)
            setattr(piece.domination, side, increased_lengths[i].domination)

    def _set_side(self, side) -> None:
        """sets the required length for each side of the stack

        Args:
            side ([type]): [description]
        """
        lengths = self._extract_lengths(side)
        optimization = RequiredLengthDP(lengths=lengths, d_length=self.d_length, ld_length=self.ld_length,
                                        shift=self.shift, demand=self._extract_demand(side))
        increased_lengths = optimization.get_results()
        self._set_required(side=side, increased_lengths=increased_lengths)

    def _run(self) -> None:
        self._initialize_required()
        self._set_side("start")
        self._set_side("end")
