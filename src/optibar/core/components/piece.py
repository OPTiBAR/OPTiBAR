from __future__ import annotations
from typing import final, override
from .period import Period
from .rebar import Rebar
from .utilities import round_down, round_up
import math
from optibar.core.units import current, stock_length

TOLERANCE = 1e-3 # the lengths of the bars are found from lengths rounded to 1 mm

class Piece():
    def __init__(self, rebar: Rebar, theoretical: Period):
        self.theoretical: Period = theoretical
        self.rebar: Rebar = rebar
        self.refresh()

    def refresh(self) -> 0:
        self.required: Period = None
        self.domination = None
        self.full_strength: Period = None # the stations between which the bar is needed at full strength

        self.practical: Period = None

        self.shortest_piece_length: float = None
        self.length_upper_bound: float = None

        self.bend: Bend = Bend()

    @override
    def __eq__(self, other: Piece):
        checks = (
            self.theoretical == other.theoretical,
            self.required == other.required,
            self.practical == other.practical,
            self.bend == other.bend,
        )
        return all(checks)

    @override
    def __str__(self):
        return (
            "Piece:\n"
            f"\t theoretical: {self.theoretical}\n"
            f"\t required: {self.required}\n"
            f"\t practical: {self.practical}\n"
            f"\t bend: {self.bend}"
        )

    @staticmethod
    def get_net_length(length: float, overlap_length: float) -> float:
        """returns the net length of rebars according to the length of period and
        the overlap length of the corresponding rebar.

        Args:
            length (float): length of the period
            overlap_length (float): the length of the overlap

        Returns:
            float: net length of the rebars
        """
        length = current().clean(length)
        if length <= stock_length():
            return length
        else:
            num_of_pieces = math.ceil(round((length - overlap_length)/(stock_length() - overlap_length),3))
            return ((num_of_pieces - 1) * overlap_length) + length

    @staticmethod
    def get_shortest_piece_net_length(length: float, overlap_length: float) -> float:
        length = current().clean(length)
        if length <= stock_length():
            return length
        else:
            num_of_pieces = math.ceil(round((length - overlap_length)/(stock_length() - overlap_length),3))
            net_length = Piece.get_net_length(length, overlap_length)
            return net_length - ((num_of_pieces - 1) * stock_length())

    def get_shortest_piece_length(self, by:str) -> float:
        """returns the shortest piece length based on required period.
        Returns:
            float: the length.
        """
        length = current().clean(getattr(self,by).get_length())
        return Piece.get_shortest_piece_net_length(length, self.rebar.get_overlap_length())

    def get_num_of_pieces(self, by: str) -> int:
        length = current().clean(getattr(self, by).get_length())
        if length <= stock_length():
            return 1
        else:
            overlap_length = self.rebar.get_overlap_length()
            num_of_pieces = math.ceil(round((length - overlap_length)/(stock_length() - overlap_length),3))
            return num_of_pieces

    def get_min_shortest_piece_length(self) -> float:
        """returns the least length of the shortest piece, based on the required period, with which
        the bar next to it ends before the bend of the shortest piece. See `_fit_next_bar`.
        """
        length = self.get_shortest_piece_length("required")
        num_of_pieces = self.get_num_of_pieces("required")
        if num_of_pieces == 1:
            return length
        bend = self.bend.end if self.bend.end > 0 else self.bend.start
        next_length = stock_length()
        if num_of_pieces == 2 and self.bend.start > 0 and self.bend.end > 0:
            # there is no room to move the next bar, so it may have to be cut
            straight = self.required.get_length() - bend
            if straight < stock_length() - TOLERANCE:
                next_length = round_down(straight + TOLERANCE, min(current().length_steps))
                bend = self.required.get_length() - next_length
        return max(length, self.rebar.get_overlap_length() + bend)

    def get_cut_bar_length(self) -> float | None:
        """returns the length of the bar next to the shortest piece if it is cut (see `_fit_next_bar`) and
        the reduction of the length types can't change that, as the piece is bent at both ends; else None.
        """
        if self.bend.start == 0 or self.bend.end == 0 or self.get_num_of_pieces("practical") != 2:
            return None
        length = current().clean(self.get_subpieces()[0].practical.get_length()) # the shortest piece is at the end
        return length if length < stock_length() else None

    def _fit_next_bar(self, pieces: list[Piece], shortest_piece_length: float) -> None:
        """keeps the bar next to the shortest piece out of the bend of the shortest piece.

        It would end outside the strip there, as it has no bend at that end. With three bars or more it is
        moved back, which makes its other overlap longer. With two bars it is at the other end of the piece
        and can't be moved, so it is cut to a multiple of the smallest length step. The shortest piece is
        made longer if its overlap is then too short.

        Args:
            pieces (list[Piece]): the bars, from the shortest piece on
            shortest_piece_length (float): the length of the shortest piece
        """
        shortest, following = pieces[0], pieces[1]
        at_end = shortest.practical.start > following.practical.start
        if at_end:
            excess = following.practical.end - (self.practical.end - self.bend.end)
        else:
            excess = (self.practical.start + self.bend.start) - following.practical.start
        if excess <= TOLERANCE:
            return
        step = min(current().length_steps)
        start, end = following.practical.start, following.practical.end
        if len(pieces) > 2:
            start, end = (start - excess, end - excess) if at_end else (start + excess, end + excess)
        else:
            length = round_down(end - start - excess + TOLERANCE, step)
            start, end = (start, start + length) if at_end else (end - length, end)
        following.practical = Period(start, end)
        for by in ("theoretical", "required"):
            period = getattr(following, by)
            if len(pieces) > 2:
                period = Period(start, end)
            else:
                period = Period(min(max(period.start, start), end), max(min(period.end, end), start))
            setattr(following, by, period)

        overlap_length = self.rebar.get_overlap_length()
        rest = self.practical.end - end if at_end else start - self.practical.start
        length = max(shortest_piece_length, round_up(overlap_length + rest - TOLERANCE, step))
        if at_end:
            start, end = self.practical.end - length, self.practical.end
            shortest.theoretical = Period(start, max(start, self.theoretical.end))
            shortest.required = Period(start, max(start, self.required.end))
        else:
            start, end = self.practical.start, self.practical.start + length
            shortest.theoretical = Period(min(end, self.theoretical.start), end)
            shortest.required = Period(min(end, self.required.start), end)
        shortest.practical = Period(start, end)

    def get_subpieces(self) -> list[Piece]:
        """returns a list of subpieces of the piece

        Returns:
            List[Piece]: list of pieces
        """
        if current().clean(self.practical.get_length()) <= stock_length():
            return [self]
        else: # multiple pieces
            short_piece_side = None
            pieces = []
            if self.bend.end > 0:
                short_piece_side = "end" # short piece at end
            elif self.bend.start > 0:
                short_piece_side = "start"
            else:
                short_piece_side = "end"

            # typical rebars shortest_piece_length is None
            if self.shortest_piece_length is None:
                shortest_piece_length = self.get_shortest_piece_length("practical")
            else:
                shortest_piece_length = self.shortest_piece_length

            if short_piece_side == "start":
                # build start piece
                end = self.practical.start + shortest_piece_length
                if self.theoretical.start < end:
                    theoretical = Period(self.theoretical.start,end)
                else:
                    theoretical = Period(end,end)
                piece = Piece(rebar = self.rebar, theoretical=theoretical)
                if self.required.start < end:
                    required = Period(self.required.start,end)
                else:
                    required = Period(end,end)
                piece.required = required
                piece.practical = Period(self.practical.start,end)
                piece.bend = Bend(self.bend.start, 0)
                pieces.append(piece)

                # this new end the overlap of the shortest piece will be longer than the standard length
                end = self.practical.start + self.get_shortest_piece_length("practical")

                # middle pieces
                for i in range(self.get_num_of_pieces(by="practical")-2):
                    start = end - self.rebar.get_overlap_length()
                    end = start + stock_length()
                    theoretical = Period(start,end)
                    piece = Piece(rebar=self.rebar, theoretical=theoretical)
                    piece.required = theoretical
                    piece.practical = theoretical
                    pieces.append(piece)

                # build end piece
                start = end - self.rebar.get_overlap_length()
                end = start + stock_length()
                theoretical = Period(start,self.theoretical.end)
                piece = Piece(self.rebar, theoretical)
                piece.required = Period(start,self.required.end)
                piece.practical = Period(start,end)
                piece.bend = Bend(0,self.bend.end)
                pieces.append(piece)

            else: # short_piece_side == "end"
                # start piece
                end = self.practical.start + stock_length()
                theoretical = Period(self.theoretical.start, end)
                piece = Piece(self.rebar, theoretical)
                piece.required = Period(self.required.start, end)
                piece.practical = Period(self.practical.start, end)
                piece.bend = Bend(self.bend.start, 0)
                pieces.append(piece)

                # middle pieces
                Piece.get_num_of_pieces
                for i in range(self.get_num_of_pieces(by="practical")-2):
                    start = end - self.rebar.get_overlap_length()
                    end = start + stock_length()
                    theoretical = Period(start,end)
                    piece = Piece(rebar=self.rebar, theoretical=theoretical)
                    piece.required = theoretical
                    piece.practical = theoretical
                    piece.bend = Bend(0,0)
                    pieces.append(piece)

                # build end piece
                # this new start the overlap of the shortest piece will be longer than the standard length
                start = end - (shortest_piece_length - self.get_shortest_piece_length("practical")) - self.rebar.get_overlap_length()
                end = start + shortest_piece_length
                if self.theoretical.end > start:
                    theoretical = Period(start,self.theoretical.end)
                else:
                    theoretical = Period(start,start)
                if self.required.end > start:
                    required = Period(start, self.required.end)
                else:
                    required = Period(start,start)
                piece = Piece(self.rebar, theoretical)
                piece.required = required
                piece.practical = Period(start,end)
                piece.bend = Bend(0,self.bend.end)
                pieces.append(piece)

            self._fit_next_bar(pieces if short_piece_side == "start" else pieces[::-1], shortest_piece_length)
            return pieces

@final
class Bend():
    def __init__(self,start:float=0, end:float=0):
        self.start = start
        self.end = end

    @override
    def __str__(self):
        return f"[{self.start}, {self.end}]"

    @override
    def __eq__(self, other: Bend):
        return self.start == other.start and self.end == other.end
