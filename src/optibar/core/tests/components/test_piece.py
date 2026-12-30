import pytest
from optibar.core.components.piece import Piece,Bend
from optibar.core.components.period import Period


class TestStatic():
    """tests static methods of Piece class
    """
    def test_net_length_shorter_than_std(self):
        checks = (
            10 == Piece.get_net_length(10, 1),
            12 == Piece.get_net_length(12, 1)
        )
        assert all(checks)
    
    def test_net_length_longer_than_std(self):
        checks = (
            12 + 2 == Piece.get_net_length(13, 1),
            12 + 12 == Piece.get_net_length(23, 1),
            12 + 12 + 2 == Piece.get_net_length(24, 1),
        )
        assert all(checks)
    def test_get_shortest_piece_net_length(self):
        checks = (
            8 == Piece.get_shortest_piece_net_length(8, 1),
            12 == Piece.get_shortest_piece_net_length(12, 1),
            2 == Piece.get_shortest_piece_net_length(13, 1),
            12 == Piece.get_shortest_piece_net_length(23, 1),
            2 == Piece.get_shortest_piece_net_length(24, 1),
        )
        assert all(checks)

class TestShortestPiece():
    def test_long_piece(self,long_piece):
        checks = (
            3.3 == round(long_piece.get_shortest_piece_length("required"),3),
            4.3 == round(long_piece.get_shortest_piece_length("practical"),3)
        )
        assert all(checks)
    
    def test_short_piece(self, short_piece):
        checks = (
            4 == short_piece.get_shortest_piece_length("required"),
            5 == short_piece.get_shortest_piece_length("practical")
        )
        assert all(checks)

class TestNumOfPieces():
    def test_short_piece(self, short_piece):
        checks = (
            1 == short_piece.get_num_of_pieces("required"),
            1 == short_piece.get_num_of_pieces("practical")
        )
        assert all(checks)

    def test_medium_piece(self, medium_piece):
        checks = (
            1 == medium_piece.get_num_of_pieces("required"),
            2 == medium_piece.get_num_of_pieces("practical")
        )
        assert all(checks)
    def test_long_piece(self, long_piece):
        checks = (
            2 == long_piece.get_num_of_pieces("required"),
            2 == long_piece.get_num_of_pieces("practical"),
        )

class TestBend():
    def test_eq_init(self):
        bend_1 = Bend()
        bend_2 = Bend(0,0)
        assert bend_1 == bend_2
    
    def test_eq_start(self):
        bend_1 = Bend(0,1)
        bend_2 = Bend(0,0)
        assert bend_1 != bend_2

    def test_eq_start(self):
        bend_1 = Bend(1,1)
        bend_2 = Bend(0,0)
        assert bend_1 != bend_2

class TestEquality():
    def test_true(self, rebar, short_piece):
        theoretical =  Period(5,8)
        piece = Piece(rebar,theoretical)
        piece.required = Period(4.5,8.5)
        piece.practical = Period(4,9)
        assert piece == short_piece
    def test_bend_diff(self, rebar, short_piece):
        theoretical =  Period(5,8)
        piece = Piece(rebar,theoretical)
        piece.required = Period(4.5,8.5)
        piece.practical = Period(4,9)
        piece.bend.start = 1
        assert piece != short_piece

# @pytest.mark.usefixtures("rebar")
class TestSubpieces():
    def test_short_piece(self, rebar, short_piece):
        assert short_piece.get_subpieces() == [short_piece]
    def test_medium_piece(self, rebar, medium_piece):
        # first piece
        theoretical =  Period(5,16)
        piece_1 = Piece(rebar,theoretical)
        piece_1.required = Period(4.5,16)
        piece_1.practical = Period(4,16)
        # second piece
        theoretical =  Period(14.7,16)
        piece_2 = Piece(rebar,theoretical)
        piece_2.required = Period(14.7,16.5)
        piece_2.practical = Period(14.7,17)
        assert medium_piece.get_subpieces() == [piece_1,piece_2]

    def test_long_piece(self, rebar, long_piece):
        # first piece
        theoretical =  Period(5,16)
        piece_1 = Piece(rebar,theoretical)
        piece_1.required = Period(4.5,16)
        piece_1.practical = Period(4,16)
        # second piece
        theoretical =  Period(14.7,18)
        piece_2 = Piece(rebar,theoretical)
        piece_2.required = Period(14.7,18.5)
        piece_2.practical = Period(14.7,19)
        assert long_piece.get_subpieces() == [piece_1,piece_2]
    
    def test_long_start_bended_piece(self, rebar, long_piece):
        long_piece.bend.end = long_piece.rebar.get_bend_length()
        # first piece
        theoretical =  Period(5,16)
        piece_1 = Piece(rebar,theoretical)
        piece_1.required = Period(4.5,16)
        piece_1.practical = Period(4,16)
        # second piece
        theoretical =  Period(14.7,18)
        piece_2 = Piece(rebar,theoretical)
        piece_2.required = Period(14.7,18.5)
        piece_2.practical = Period(14.7,19)
        piece_2.bend.end = long_piece.rebar.get_bend_length()
        assert long_piece.get_subpieces() == [piece_1,piece_2]

    def test_long_end_bended_piece(self, rebar, long_piece):
        long_piece.bend.end = long_piece.rebar.get_bend_length()
        # first piece
        theoretical =  Period(5,16)
        piece_1 = Piece(rebar,theoretical)
        piece_1.required = Period(4.5,16)
        piece_1.practical = Period(4,16)
        # second piece
        theoretical =  Period(14.7,18)
        piece_2 = Piece(rebar,theoretical)
        piece_2.required = Period(14.7,18.5)
        piece_2.practical = Period(14.7,19)
        piece_2.bend.end = long_piece.rebar.get_bend_length()
        assert long_piece.get_subpieces() == [piece_1,piece_2]

    def test_long_two_side_bended_piece(self, rebar, long_piece):
        long_piece.bend.start = long_piece.rebar.get_bend_length()
        long_piece.bend.end = long_piece.rebar.get_bend_length()
        # first piece
        theoretical =  Period(5,16)
        piece_1 = Piece(rebar,theoretical)
        piece_1.required = Period(4.5,16)
        piece_1.practical = Period(4,16)
        piece_1.bend.start = long_piece.rebar.get_bend_length()
        # second piece
        theoretical =  Period(14.7,18)
        piece_2 = Piece(rebar,theoretical)
        piece_2.required = Period(14.7,18.5)
        piece_2.practical = Period(14.7,19)
        piece_2.bend.end = long_piece.rebar.get_bend_length()
        assert long_piece.get_subpieces() == [piece_1,piece_2]

    def test_very_long_piece(self, rebar, very_long_piece):
        # first piece
        theoretical =  Period(5,16)
        piece_1 = Piece(rebar,theoretical)
        piece_1.required = Period(4.5,16)
        piece_1.practical = Period(4,16)
        # second piece
        theoretical =  Period(14.7,26.7)
        piece_2 = Piece(rebar,theoretical)
        piece_2.required = Period(14.7,26.7)
        piece_2.practical = Period(14.7,26.7)
        # third piece
        theoretical =  Period(25.4,25.4)
        piece_3 = Piece(rebar,theoretical)
        piece_3.required = Period(25.4,26)
        piece_3.practical = Period(25.4,27)
        assert very_long_piece.get_subpieces() == [piece_1, piece_2, piece_3]

class TestNextBar():
    """the bar next to the shortest piece stays out of the bend of the shortest piece.
    The bend length of the rebar is 0.3 m and its overlap length 1.3 m."""
    @staticmethod
    def get_bars(rebar, start, end, bend, shortest_piece_length=None):
        piece = Piece(rebar, Period(start, end))
        piece.required = Period(start, end)
        piece.practical = Period(start, end)
        piece.bend = Bend(*bend)
        piece.shortest_piece_length = shortest_piece_length or piece.get_shortest_piece_length('required')
        return piece.get_subpieces()

    @staticmethod
    def check(bars, expected):
        assert [(bar.practical.start, bar.practical.end) for bar in bars] == [pytest.approx(period) for period in expected]
        for bar in bars:
            for period in (bar.theoretical, bar.required):
                assert bar.practical.start - 1e-9 <= period.start <= period.end <= bar.practical.end + 1e-9

    def test_two_bars_are_cut(self, rebar):
        # 12 m would end at 12, in the bend, which starts at 11.9
        self.check(self.get_bars(rebar, 0, 12.2, (.3, .3)), [(0, 11.9), (10.6, 12.2)])

    def test_cut_to_the_step(self, rebar):
        # 11.95 m fits, cut to 11.9 m
        self.check(self.get_bars(rebar, 0, 12.25, (.3, .3)), [(0, 11.9), (10.55, 12.25)])

    def test_long_enough_overlap_stays(self, rebar):
        self.check(self.get_bars(rebar, 0, 12.2, (.3, .3), 3), [(0, 11.9), (9.2, 12.2)])

    def test_three_bars_are_moved(self, rebar):
        # the middle bar keeps its 12 m, with a longer overlap with the first one
        self.check(self.get_bars(rebar, 0, 22.9, (.3, .3)), [(0, 12), (10.6, 22.6), (21.3, 22.9)])

    def test_bent_at_the_start(self, rebar):
        self.check(self.get_bars(rebar, 0, 22.9, (.3, 0)), [(0, 1.6), (.3, 12.3), (10.9, 22.9)])
        self.check(self.get_bars(rebar, 0, 12.2, (.3, 0)), [(0, 1.6), (.3, 12.2)])

    def test_no_change(self, rebar):
        # the 12 m bar ends where the bend starts, or the piece has no bend
        self.check(self.get_bars(rebar, 0, 12.3, (.3, .3)), [(0, 12), (10.7, 12.3)])
        self.check(self.get_bars(rebar, 0, 12.2, (0, 0)), [(0, 12), (10.7, 12.2)])

    @pytest.mark.parametrize('bend', [(0, 0), (.3, 0), (0, .3), (.3, .3)])
    def test_every_length(self, rebar, bend):
        for i in range(1201, 4600, 3):
            length = i/100
            bars = [bar for bar in self.get_bars(rebar, 0, length, bend)]
            periods = [bar.practical for bar in bars]
            assert periods[0].start == pytest.approx(0) and periods[-1].end == pytest.approx(length)
            assert all(period.get_length() <= 12 + 1e-9 for period in periods)
            for bar in bars:
                assert bar.practical.start + bar.bend.start >= bend[0] - 2e-3
                assert bar.practical.end - bar.bend.end <= length - bend[1] + 2e-3
            for previous, following in zip(periods, periods[1:]):
                assert previous.end - following.start >= 1.3 - 2e-3

    @pytest.mark.parametrize('length, bend, expected', [
        (12.2, (.3, .3), 11.9),
        (12.3, (.3, .3), None), # 12 m fits
        (22.9, (.3, .3), None), # three bars: moved, not cut
        (11, (.3, .3), None), (12.2, (.3, 0), None), (12.2, (0, .3), None), (12.2, (0, 0), None),
    ])
    def test_cut_bar_length(self, rebar, length, bend, expected):
        piece = Piece(rebar, Period(0, length))
        piece.required = Period(0, length)
        piece.practical = Period(0, length)
        piece.bend = Bend(*bend)
        assert piece.get_cut_bar_length() == expected

class TestRefresh():
    def test_refresh(self, short_piece):
        piece = short_piece
        piece.bend.start = 0.4
        piece.bend.start = 0.3
        piece.shortest_piece_length = 10
        piece.length_upper_bound = 11
        piece.refresh()
        checks = (
            piece.required is None,
            piece.practical is None,
            piece.shortest_piece_length is None,
            piece.length_upper_bound is None,
            piece.bend == Bend(),
        )
        assert all(checks)
