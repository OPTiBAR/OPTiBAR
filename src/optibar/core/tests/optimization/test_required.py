import pytest
from optibar.core.components.collections import Stack
from optibar.core.components.period import Period
from optibar.core.optimization.required import (
    PieceDomination,
    RequiredLengthDP,
    RequiredOptimization,
    IncreasedLength,
    DominationType
)


@pytest.fixture
def pair_factory(rebar):
    def _factory(value, ref, domination):
        pair = RequiredLengthDP.Pair()
        pair.value = value
        pair.ref = ref
        pair.domination = domination
        return pair
    return _factory

@pytest.fixture
def stack(piece_theoretical_factory):
    stack = Stack(0)
    stack.add_piece(piece_theoretical_factory(-2,1))
    stack.add_piece(piece_theoretical_factory(-3,1.5))
    stack.add_piece(piece_theoretical_factory(-3.5,2))
    return stack

class TestHelperClasses():
    def test_pair(self):
        pair_1 = RequiredLengthDP.Pair()
        pair_1.domination = DominationType.D
        pair_1.value = 10
        pair_1.ref = 2

        pair_2 = RequiredLengthDP.Pair()
        pair_2.domination = DominationType.D
        pair_2.value = 10
        pair_2.ref = 2

        pair_3 = RequiredLengthDP.Pair()
        pair_3.domination = DominationType.LD
        pair_3.value = 11
        pair_3.ref = 2
        assert all((
            pair_1 == pair_2,
            pair_1 != pair_3
        ))
    def test_selected_length(self):
        selected_length_1 = RequiredLengthDP.SelectedLength(10, DominationType.D)
        selected_length_2 = RequiredLengthDP.SelectedLength(10, DominationType.D)
        selected_length_3 = RequiredLengthDP.SelectedLength(11, DominationType.LD)
        assert all((
            selected_length_1 == selected_length_2,
            selected_length_1 != selected_length_3
        ))

    def test_increased_length(self):
        increased_length_1 = IncreasedLength(10, DominationType.LD)
        increased_length_2 = IncreasedLength(10, DominationType.LD)
        increased_length_3 = IncreasedLength(12, DominationType.D)
        assert all((
            increased_length_1 == increased_length_2,
            increased_length_1 != increased_length_3
        ))
    def test_piece_domination(self):
        piece_domination_1  = PieceDomination(DominationType.D, DominationType.LD)
        piece_domination_2  = PieceDomination(DominationType.D, DominationType.LD)
        piece_domination_3  = PieceDomination(DominationType.LD, DominationType.LD)
        assert all((
            piece_domination_1 == piece_domination_2,
            piece_domination_1 != piece_domination_3
        ))

class TestRequiredLengthDP():
    def test_container(self, pair_factory):
        sm = RequiredLengthDP(lengths=[1,1.5,2], d_length=.3, ld_length=1.4)
        container = [
            [
                pair_factory(1.4,None,DominationType.LD),
                pair_factory(3.6,None,DominationType.D),
                pair_factory(6.9,None,DominationType.D)
            ],
            [
                None,
                pair_factory(3.8,0,DominationType.LD),
                pair_factory(6.2,0,DominationType.LD)
            ],
            [
                None,
                None,
                pair_factory(6.7,1,DominationType.LD)
            ]
        ]
        equality = True
        for i,row in enumerate(sm._container):
            for j,pair in enumerate(row):
                if container[i][j] != pair:
                    equality = False
                    break
        assert equality
    
    def test_selected_length(self):
        sm = RequiredLengthDP(lengths=[1,1.5,2], d_length=.3, ld_length=1.4)
        selected_lengths = [
            RequiredLengthDP.SelectedLength(2,DominationType.LD),
            RequiredLengthDP.SelectedLength(0,DominationType.LD),
        ]
        
        assert sm._selected_lengths == selected_lengths
    
    def test_get_results(self):
        sm = RequiredLengthDP(lengths=[1,1.5,2], d_length=.3, ld_length=1.4)
        # groups [1] and [1.5, 2]: each group is cut at one station, 1.4 (Ld) and 2.4 (1 + Ld)
        increased_lengths = [
            IncreasedLength(.4, DominationType.LD),
            IncreasedLength(.9, DominationType.LD),
            IncreasedLength(.4, DominationType.LD)
        ]
        assert increased_lengths == sm.get_results()



class TestRequiredOptimization():
    def test_extract_lengths(self, stack):
        po = RequiredOptimization(stack=stack, d_length=0.3, ld_length=1.4)
        # for piece in stack.get_pieces():
        #     print(piece)
        assert all((
            po._extract_lengths("start") == [2,3,3.5],
            po._extract_lengths("end") == [1,1.5,2]
        ))
    def test_results(self, stack):
        po = RequiredOptimization(stack=stack, d_length=0.3, ld_length=1.4)
        assert (
            [piece.required for piece in stack.get_pieces()] == [
                Period(-2.3,1.4),
                Period(-3.8,2.4),
                Period(-3.8,2.4)
            ]
        )

    def test_full_strength(self, stack):
        # the first group from the base, the second from the end of the first
        RequiredOptimization(stack=stack, d_length=0.3, ld_length=1.4)
        assert [piece.full_strength for piece in stack.get_pieces()] == [Period(0, 0), Period(-2, 1), Period(-2, 1)]

    def test_shift(self, stack):
        # Ld from the shifted diagram; at the end, the groups [1, 1.5] and [2] are now the shortest:
        # 2 * max(0.3 + 1.4, 1.5 + 0.3) + max(1.5 + 0.3 + 1.4, 2 + 0.3) = 6.8
        RequiredOptimization(stack=stack, d_length=0.3, ld_length=1.4, shift=0.3)
        assert [piece.required for piece in stack.get_pieces()] == [Period(-2.3, 1.8), Period(-3.8, 1.8), Period(-3.8, 3.2)]
        assert [piece.full_strength for piece in stack.get_pieces()] == [Period(0, 0), Period(-2, 0), Period(-2, 1.5)]


class TestDemand():
    """the force of the bars, which grows linearly over Ld, covers the demand"""
    ARGS = {'d_length': 0.3, 'ld_length': 1.4, 'shift': 0.3}

    def test_linear_demand(self):
        # one bar, needed up to 1: the end that Ld asks for, 1.7, is enough
        demand = [(0, 1), (1, 0)]
        assert RequiredLengthDP([1], **self.ARGS, demand=demand)._get_ends(-1, 0) == (pytest.approx(1.7), pytest.approx(1.3))

    def test_curved_demand(self):
        # at 0.9, 80% of the bar is still needed, which takes 0.8 Ld
        demand = [(0, 1), (0.9, 0.8), (1, 0)]
        optimization = RequiredLengthDP([1], **self.ARGS, demand=demand)
        assert optimization._get_ends(-1, 0) == (pytest.approx(0.9 + 0.3 + 0.8 * 1.4), pytest.approx(1.3))
        assert optimization._get_full_strength(-1, 0) == pytest.approx(0.9 - 0.2 * 1.4)

    def test_bars_ending_together(self):
        # at 1.9, the end of the first bar, half of the force of the two is needed
        demand = [(0, 2), (1.9, 1), (2, 0)]
        assert RequiredLengthDP([1.9, 2], **self.ARGS)._get_ends(-1, 1) == (pytest.approx(1.7), pytest.approx(2.3))
        assert (RequiredLengthDP([1.9, 2], **self.ARGS, demand=demand)._get_ends(-1, 1)
                == (pytest.approx(1.9 + 0.3 + 0.5 * 1.4), pytest.approx(2.3)))

    def test_demand_of_other_bars(self):
        # the demand rises again past the end of the first bar; another bar of its row covers it
        demand = [(0, 2), (1, 1), (2, 1), (3, 2), (4, 1), (5, 0)]
        optimization = RequiredLengthDP([1, 5], **self.ARGS, demand=demand)
        assert optimization._get_full_strength(-1, 0) == 0
        assert optimization._get_full_strength(0, 1) == pytest.approx(4)

    def test_sides(self, stack):
        # from the base at 0, mirrored at the start
        demand = [(-3.5, 0), (-3, 1), (-2, 2), (-1, 3), (0, 3), (1, 2), (1.5, 1), (2, 0)]
        optimization = RequiredOptimization(stack=stack, **self.ARGS, demand=demand)
        assert optimization._extract_demand("start") == [(0, 3), (1, 3), (2, 2), (3, 1), (3.5, 0)]
        assert optimization._extract_demand("end") == [(0, 3), (1, 2), (1.5, 1), (2, 0)]
