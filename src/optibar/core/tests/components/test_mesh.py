import pytest
from optibar.core.components.mesh import Mesh, Section
from optibar.core.components.diagram import Diagram
from optibar.core.components.period import Period
from optibar.core.codes import get_code
from optibar.core.components.piece import Piece, Bend
from optibar.core.components.rebar import Rebar, RebarType
from optibar.core.optimization.required import DominationType, PieceDomination

import warnings

@pytest.fixture
def mesh():
    stations = list(range(10))
    areas = [.008, .006, .005, .008, .009, .007, .005, .002, .008, .005]
    diagram = Diagram(stations, areas)
    section = Section(width=1, thickness=.9, effective_thickness=.8)
    mesh = Mesh(diagram, section)
    mesh.set_side_cover(0.05)
    return mesh

@pytest.fixture
def filled_mesh(mesh, rebar):
    arrangment = {
            "method": "MIN_RATIO",
            "min_ratio": 0.0018
        }
    mesh.set_typical_rebar(rebar, rebar, arrangment)
    mesh.set_additional_rebar(rebar, 0.1)
    return mesh

@pytest.fixture
def piece_factory(rebar):
    def _factory(start, end, shortest_piece_length):
        piece = Piece(rebar, Period(start,end))
        piece.required = Period(start,end)
        piece.shortest_piece_length = shortest_piece_length
        return piece
    return _factory


class TestTypical():
    def test_insert_min_ratio(self, mesh, rebar):
        arrangment = {
            "method": "MIN_RATIO",
            "min_ratio": 0.0018
        }

        mesh.set_typical_rebar(rebar, None, arrangment)
        assert mesh.typical_rebar_num == 6

    def test_insert_count_less(self,mesh, rebar):
        arrangment = {
            "method": "COUNT",
            "min_ratio": 0.0018,
            "value": 5,
        }
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            mesh.set_typical_rebar(rebar, rebar, arrangment)
        assert mesh.typical_rebar_num == 5
    
    def test_insert_count_more(self,mesh, rebar):
        arrangment = {
            "method": "COUNT",
            "min_ratio": 0.0018,
            "value": 10,
        }
        mesh.set_typical_rebar(rebar, rebar, arrangment)
        assert mesh.typical_rebar_num == 10
    
    def test_insert_interval_less(self,mesh, rebar):
        arrangment = {
            "method": "INTERVAL",
            "min_ratio": 0.0018,
            "value": .4,
        }
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            mesh.set_typical_rebar(rebar, rebar, arrangment)
        assert mesh.typical_rebar_num == 3
    
    def test_insert_interval_more(self,mesh, rebar):
        arrangment = {
            "method": "INTERVAL",
            "min_ratio": 0.0018,
            "value": .1,
        }
        mesh.set_typical_rebar(rebar, rebar, arrangment)
        assert mesh.typical_rebar_num == 10
    
    def test_insert_smart_middle(self,mesh, rebar):
        arrangment = {
            "method": "SMART",
            "min_ratio": 0.0018
        }
        mesh.set_typical_rebar(rebar, rebar, arrangment)
        assert mesh.typical_rebar_num == 18
    
    def test_insert_smart_side(self,mesh, rebar):
        arrangment = {
            "method": "SMART",
            "min_ratio": 0.0018
        }
        stations = list(range(10))
        areas = [.008, .006, .005, .008, .009, .007, .006, .0045, .0045, .001]
        diagram = Diagram(stations, areas)
        section = Section(width=1, thickness=.9, effective_thickness=.8)
        mesh = Mesh(diagram, section)
        mesh.set_typical_rebar(rebar, rebar, arrangment)
        assert mesh.typical_rebar_num == 14
    
    def test_get_pieces(self,mesh,rebar):
        method = {
            "method": "MIN_RATIO",
            "min_ratio": 0.0018
        }
        stations = list(range(20))
        areas = 20 * [.008]
        diagram = Diagram(stations, areas)
        section = Section(width=1, thickness=.9, effective_thickness=.8)
        mesh = Mesh(diagram, section)
        mesh.set_side_cover(0.05)
        mesh.set_typical_rebar(rebar, rebar, method)
        piece = mesh.get_typical_piece()
        pieces = piece.get_subpieces()
        
        period = Period(-.25,11.75)
        piece_1 = Piece(rebar, period)
        piece_1.required = period
        piece_1.practical = period
        piece_1.bend.start = .3

        period = Period(10.45, 19.25)
        piece_2 = Piece(rebar, period)
        piece_2.required = period
        piece_2.practical = period
        piece_2.bend.end = .3

        assert pieces == [piece_1, piece_2]

class TestSetRequired():
    def test_set_required(self, mesh, rebar):
        method = {
            "method": "MIN_RATIO",
            "min_ratio": 0.0018
        }
        mesh.set_typical_rebar(rebar, rebar, method)
        mesh.additional_rebar = rebar
        mesh._insert_additional(0.1)
        mesh._set_required()

    @pytest.mark.parametrize('code, extension', [('ACI318', 0.384), ('IS456', 0.384)])
    def test_extension_of_large_bars(self, code, extension):
        """in a thin mat, 12 db is longer than d; on the long plateau it governs over Ld"""
        mesh = Mesh(Diagram([0, 5, 6, 14, 15, 20], [0, 0, .004, .004, 0, 0]), Section(1, .3, .25))
        mesh.set_code(get_code(code))
        mesh.set_side_cover(0.05)
        rebar = Rebar(RebarType(32), 3000, 40000, 'bottom')
        mesh.set_typical_rebar(rebar, rebar, {'method': 'COUNT', 'value': 1, 'min_ratio': 0})
        mesh.additional_rebar = rebar
        mesh._insert_additional(0.1)
        mesh._set_required()
        longest = max(mesh.container.get_pieces(), key=lambda piece: piece.theoretical.get_length())
        ends = [longest.theoretical.start - longest.required.start, longest.required.end - longest.theoretical.end]
        assert min(ends) == pytest.approx(extension)

    @pytest.mark.parametrize('power', [2, 8])
    def test_resisting_force_of_ec2(self, power):
        """EN 1992-1-1, figure 9.2: the steel, with the force of every bar growing linearly over Ld from its
        ends, covers the moment diagram shifted by d everywhere"""
        stations = [0.05 * i for i in range(401)]
        areas = [.006 * (1 - ((station - 10) / 6) ** power) for station in stations] # a parabola, or flat with steep ends
        diagram = [(station, max(area, 0)) for station, area in zip(stations, areas)]
        mesh = Mesh(Diagram(*zip(*diagram)), Section(3, .8, .7))
        mesh.set_code(get_code('EC2'))
        mesh.set_side_cover(0.05)
        rebar = Rebar(RebarType(25), 3000, 40000, 'bottom')
        mesh.set_typical_rebar(rebar, rebar, {'method': 'COUNT', 'value': 2, 'min_ratio': 0})
        mesh.additional_rebar = rebar
        mesh._insert_additional(0)
        mesh._set_required()
        pieces = list(mesh.container.get_pieces())
        assert len(pieces) > 5

        def needed(station):
            return max(.006 * (1 - ((min(max(10, station - .7), station + .7) - 10) / 6) ** power), 0)
        def missing(station):
            force = lambda piece: min(max(min(station - piece.required.start, piece.required.end - station) / ld, 0), 1)
            return needed(station) / rebar.get_area() - 2 - sum(force(piece) for piece in pieces)
        ld = rebar.get_ld()
        assert max(missing(0.01 * i) for i in range(300, 1701)) < 0.01 # the diagram is a polyline

class TestUnify():
    def test_unify(self, mesh, rebar):
        mesh.additional_rebar = rebar
        mesh._insert_additional(0.1)
        mesh._set_required()
        mesh._unify(by="required")


class TestInsertAdditional():
    def test_insert(self, mesh, rebar):
        method = {
            "method": "MIN_RATIO",
            "min_ratio": 0.0018
        }
        mesh.set_typical_rebar(rebar, rebar, method)
        mesh.additional_rebar = rebar
        mesh._insert_additional(0.1)
    
    def test_insert_rebar(self, mesh, rebar):
        method = {
            "method": "MIN_RATIO",
            "min_ratio": 0.0018
        }
        mesh.set_typical_rebar(rebar, rebar, method)
        mesh.set_additional_rebar(rebar, 0.1)

def test_get_bounds(mesh: Mesh):
    bounds = mesh._get_bounds()
    assert bounds == Period(0.05, 8.95)

class TestBend():
    def test_bend_theoretcal(self, mesh, rebar):
        piece = Piece(rebar,Period(-1,5))
        piece.required = Period(-1,5)
        mesh._bend_piece(piece)
        assert piece.bend == Bend(0.3,0)

        piece = Piece(rebar,Period(1,10))
        piece.required = Period(1,10)
        mesh._bend_piece(piece)
        assert piece.bend == Bend(0,0.3)

        piece = Piece(rebar,Period(-1,10))
        piece.required = Period(-1,10)
        mesh._bend_piece(piece)
        assert piece.bend == Bend(0.3,0.3)
    
    @pytest.mark.parametrize('room, bend', [(-0.01, 0.3), (0.01, 0)])
    def test_bend_required(self, mesh, rebar, room, bend):
        """an end that passes the side is bent if Ld doesn't fit before it, or else cut; the extension past
        the theoretical end doesn't matter"""
        ld = rebar.get_ld()
        piece = Piece(rebar, Period(1, 8))
        piece.required = Period(-1, 8)
        piece.full_strength = Period(0.05 + ld + room, 5)
        piece.domination = PieceDomination(DominationType.D, DominationType.D)
        mesh._bend_piece(piece)
        assert piece.bend == Bend(bend, 0)
        assert piece.required.start == pytest.approx(0.05 - bend)

        piece = Piece(rebar, Period(1, 8))
        piece.required = Period(1, 9.5)
        piece.full_strength = Period(4, 8.95 - ld - room)
        piece.domination = PieceDomination(DominationType.D, DominationType.D)
        mesh._bend_piece(piece)
        assert piece.bend == Bend(0, bend)
        assert piece.required.end == pytest.approx(8.95 + bend)

    def test_below_a_bent_bar(self, mesh, rebar):
        piece = Piece(rebar, Period(1, 8))
        piece.required = Period(-1, 8)
        piece.full_strength = Period(4, 5)
        mesh._bend_piece(piece, above=Bend(0.3, 0))
        assert piece.bend == Bend(0.3, 0)

    def test_moment_shift(self, mesh, rebar):
        """Ld has to fit from the section in the shifted diagram"""
        mesh.set_code(get_code('EC2'))
        shift = mesh.section.effective_thickness
        for room, bend in ((-0.01, 0.3), (0.01, 0)):
            piece = Piece(rebar, Period(2, 8))
            piece.required = Period(-1, 8)
            piece.full_strength = Period(0.05 + shift + rebar.get_ld() + room, 5)
            mesh._bend_piece(piece)
            assert piece.bend == Bend(bend, 0)


class TestSideWarnings():
    @staticmethod
    def warnings(mesh, rebar, starts):
        """of bars that are needed at full strength from these distances to the side"""
        mesh.additional_rebar, mesh.clear_spacing = rebar, 0.1
        pieces = []
        for start in starts:
            piece = Piece(rebar, Period(1, 5))
            piece.full_strength = Period(0.05 + start, 5)
            pieces.append(piece)
        mesh.container.add_row(pieces)
        return mesh.get_bend_anchorage_warning(), mesh.get_side_strength_warning()

    def test_warnings(self, mesh, rebar):
        needed = mesh.code.bent_anchorage(rebar.get_ld(), rebar.fc, rebar.fy, rebar.get_diameter_mm(), 0.1)
        assert 0.1 < needed < rebar.get_ld()
        bend, side = self.warnings(mesh, rebar, [needed + 0.01, needed - 0.01, 0.1, 0.02, 0])
        assert bend == {'ends': 2, 'length': pytest.approx(0.1), 'min_length': pytest.approx(needed, abs=1e-3)}
        assert side == {'ends': 2}

    def test_moment_shift(self, mesh, rebar):
        """the room is measured in the shifted diagram, but only bars that the diagram of SAFE needs at the
        side itself count as such"""
        mesh.set_code(get_code('EC2'))
        shift = mesh.section.effective_thickness
        bend, side = self.warnings(mesh, rebar, [shift + rebar.get_ld(), shift + 0.1, 0.1, 0.02])
        assert bend['ends'] == 2 and bend['length'] == 0
        assert side == {'ends': 1}

    def test_no_warnings(self, mesh, rebar):
        assert self.warnings(mesh, rebar, [rebar.get_ld(), 3]) == (None, None)


class TestUpperBound():
    def test_set_upper_bound(self, mesh, rebar):
        piece = Piece(rebar,Period(1,8))
        piece.required = Period(.25,8)
        piece.bend.start = .3
        mesh._set_piece_upper_bound(piece)
        assert piece.length_upper_bound == 9.2 #(9.3 - 2 * 0.05)

        piece = Piece(rebar,Period(1,8))
        piece.required = Period(1,9.25)
        piece.bend.end = .3
        mesh._set_piece_upper_bound(piece)
        assert piece.length_upper_bound == 9.2 #(9.3 - 2 * 0.05)

        piece = Piece(rebar,Period(1,8))
        piece.required = Period(-.25,9.25)
        piece.bend.start = .3
        piece.bend.end = .3
        mesh._set_piece_upper_bound(piece)
        assert piece.length_upper_bound == 9.5 #(9.3 - 2 * 0.05)

class TestRound():
    def test_round_down(self, mesh, rebar):
        piece = Piece(rebar,Period(1,8))
        piece.required = Period(0,8.96)
        piece.length_upper_bound = 9
        mesh._round_piece(piece)
        assert piece.shortest_piece_length == 9
    
    def test_round_up(self, mesh, rebar):
        piece = Piece(rebar,Period(1,8))
        piece.required = Period(0,8.96)
        piece.length_upper_bound = 8.99
        mesh._round_piece(piece)
        # 9.0 exceeds the bound, so it is rounded down to 10 cm
        assert piece.shortest_piece_length == 8.9

    @pytest.mark.parametrize('step, length, upper_bound, expected', [
        # rounded up to the step
        (.1, 8.83, 9.2, 8.9), (.2, 8.83, 9.2, 9.0), (.25, 8.83, 9.2, 9.0), (1, 8.83, 9.2, 9.0),
        # it doesn't fit: rounded up to the largest smaller step that does
        (1, 8.33, 8.45, 8.4), (1, 8.21, 8.35, 8.3), (1, 8.83, 8.95, 8.9), (.2, 8.83, 8.95, 8.9), (1, 7.13, 7.95, 7.2),
        # none fits: rounded down to the smallest step
        (.1, 8.83, 8.84, 8.8), (.2, 8.83, 8.84, 8.8), (1, 8.88, 8.89, 8.8), (1, .85, .89, .8),
        # longer than the bound: the bound is rounded down
        (.1, 9.03, 8.99, 8.9), (1, 9.03, 8.99, 8.9),
        # a multiple of the step stays as it is, also when it is the bound
        (.1, 8.8, 8.8, 8.8), (.1, .3, .3, .3), (.2, 1.4, 1.4, 1.4), (1, 9, 9, 9),
    ])
    def test_length_step(self, mesh, rebar, step, length, upper_bound, expected):
        piece = Piece(rebar, Period(.2, .5))
        piece.required = Period(0, length)
        piece.length_upper_bound = upper_bound
        mesh.set_length_step(step)
        mesh._round_piece(piece)
        assert piece.shortest_piece_length == pytest.approx(expected)


class TestUnifyPiece():
    def test_twp_piece(self, mesh, rebar):
        piece_1 = Piece(rebar,Period(1,4))
        piece_2 = Piece(rebar,Period(4,8))
        row = [piece_1, piece_2]
        mesh.additional_rebar = rebar
        is_unified = mesh._unify_row(row, "theoretical", [[] for _ in row], [])
        assert row[0].theoretical == Period(1,8) and is_unified
    
    def test_four_piece(self, mesh, rebar):
        piece_1 = Piece(rebar,Period(1,4))
        piece_2 = Piece(rebar,Period(4,6))
        piece_3 = Piece(rebar,Period(5,7))
        piece_4 = Piece(rebar,Period(6.5,8))
        row = [piece_1, piece_2, piece_3, piece_4]
        mesh.additional_rebar = rebar
        mesh._unify_row(row, "theoretical", [[] for _ in row], [])
        assert row[0].theoretical == Period(1,8)
    
    def test_four_piece_splited(self, mesh, rebar):
        piece_1 = Piece(rebar,Period(0,4))
        piece_2 = Piece(rebar,Period(4,6))
        piece_3 = Piece(rebar,Period(6,7))
        piece_4 = Piece(rebar,Period(6.5,13))
        row = [piece_1, piece_2, piece_3, piece_4]
        mesh.additional_rebar = rebar
        mesh._unify_row(row, "theoretical", [[] for _ in row], [])
        assert row[0].theoretical == Period(0,4)
        assert row[1].theoretical == Period(4,13)

class TestSetPiecePractical():
    def test_no_bend_negative(self, mesh, piece_factory):
        piece = piece_factory(0,5,4)
        mesh._set_piece_practical(piece)
        assert piece.theoretical == Period(0.5, 4.5)
    
    def test_no_bend_positive_no_base(self, mesh, piece_factory):
        # exactly reach start 
        piece = piece_factory(1,5,4.95)
        mesh._set_piece_practical(piece)
        assert piece.practical == Period(0.05, 5)
        # reach start and has more to be added
        piece = piece_factory(1,5,5)
        mesh._set_piece_practical(piece)
        assert piece.practical == Period(0.05, 5.05)
        # exactly reach end
        piece = piece_factory(4,8,4.95)
        mesh._set_piece_practical(piece)
        assert piece.practical == Period(4, 8.95)
        # exactly reach end and has more to be added
        piece = piece_factory(4,8,5)
        mesh._set_piece_practical(piece)
        assert piece.practical == Period(3.95, 8.95)
        # doesn't reach end
        piece = piece_factory(3,7,5)
        mesh._set_piece_practical(piece)
        assert piece.practical == Period(2.5, 7.5)
    
    def test_no_bend_positive_no_bend_base(self, mesh, piece_factory):
        # reach start
        base = piece_factory(1,5,5)
        base.practical = Period(.6,5.5)
        piece = piece_factory(1,5,5)
        mesh._set_piece_practical(piece, base)
        assert piece.practical == Period(.6, 5.5)
        # reach end
        base = piece_factory(1,5,5)
        base.practical = Period(.5,6.5)
        piece = piece_factory(2,6,5)
        mesh._set_piece_practical(piece)
        assert piece.practical == Period(1.5, 6.5)
        # doesn't reach any of ends
        base = piece_factory(1,5,5)
        base.practical = Period(1.5,8.5)
        piece = piece_factory(3,7,5)
        mesh._set_piece_practical(piece)
        assert piece.practical == Period(2.5, 7.5)

    def test_no_bend_positive_start_bend_base(self, mesh, piece_factory):
        # reach end
        base = piece_factory(1,5,5)
        base.practical = Period(-.25,8)
        base.bend.start = .3
        piece = piece_factory(1,5,7)
        mesh._set_piece_practical(piece, base)
        assert piece.practical == Period(1, 8)
        # reach end
        base = piece_factory(1,5,7.25)
        base.practical = Period(-.25,7)
        base.bend.start = .3
        piece = piece_factory(2,6,7)
        mesh._set_piece_practical(piece, base)
        assert piece.practical == Period(-.25, 6.75)
        # increase length
        base = piece_factory(1,5,6.4)
        base.practical = Period(-.25,6.15)
        base.bend.start = .3
        piece = piece_factory(2,6,6.15)
        mesh._set_piece_practical(piece, base)
        assert piece.practical == Period(-.25, 6.15) and base.shortest_piece_length == piece.shortest_piece_length
        # doesn't reach any of ends , equal increase
        base = piece_factory(1,5,6.4)
        base.practical = Period(-.25,8)
        base.bend.start = .3
        piece = piece_factory(2,6,5)
        mesh._set_piece_practical(piece, base)
        assert piece.practical == Period(1.5, 6.5)
        # doesn't reach any of ends , but reaches start bound
        base = piece_factory(1,5,6.4)
        base.practical = Period(-.25,8)
        base.bend.start = .3
        piece = piece_factory(.1,6.1,6.3)
        mesh._set_piece_practical(piece, base)
        assert piece.practical == Period(0.05, 6.35)

    def test_no_bend_positive_end_bend_base(self, mesh, piece_factory):
        # reach start
        base = piece_factory(1,5,5)
        base.practical = Period(4.5,9.25)
        base.bend.end = .3
        piece = piece_factory(5,8,4)
        mesh._set_piece_practical(piece, base)
        assert piece.practical == Period(4.5, 8.5)
        # reach end
        base = piece_factory(1,5,5)
        base.practical = Period(4.5,9.25)
        base.bend.end = .3
        piece = piece_factory(7,8,3)
        mesh._set_piece_practical(piece, base)
        assert piece.practical == Period(6.25, 9.25) and piece.bend.end == .3
        # increase length
        base = piece_factory(3,9,6.4)
        base.practical = Period(2.85,9.25)
        base.bend.end = .3
        piece = piece_factory(3,7,6.15)
        mesh._set_piece_practical(piece, base)
        assert piece.practical == Period(2.85, 9.25) and piece.bend.end == .3
        # doesn't reach any of ends , equal increase
        base = piece_factory(1,5,8.25)
        base.practical = Period(1,9.25)
        base.bend.end = .3
        piece = piece_factory(3,7,5)
        mesh._set_piece_practical(piece, base)
        assert piece.practical == Period(2.5, 7.5)
        # doesn't reach any of ends , but reaches end bound
        base = piece_factory(1,5,8.25)
        base.practical = Period(1,9.25)
        base.bend.end = .3
        piece = piece_factory(2.9,8.9,6.3)
        mesh._set_piece_practical(piece, base)
        assert piece.practical == Period(2.65, 8.95)

    def test_start_bend(self, mesh, piece_factory):
        # decrease length
        piece = piece_factory(-0.25,5,4.25)
        piece.bend.start = 0.3
        mesh._set_piece_practical(piece)
        assert piece.practical == Period(-.25,4)
        # increase length
        piece = piece_factory(-0.25,5,8.25)
        piece.bend.start = 0.3
        mesh._set_piece_practical(piece)
        assert piece.practical == Period(-.25,8)
    
    def test_end_bend(self, mesh, piece_factory):
        # decrease length
        piece = piece_factory(4,9.25,4.25)
        piece.bend.end = 0.3
        mesh._set_piece_practical(piece)
        assert piece.practical == Period(5,9.25)
        # increase length
        piece = piece_factory(5,9.25,5.25)
        piece.bend.end = 0.3
        mesh._set_piece_practical(piece)
        assert piece.practical == Period(4,9.25)
    
    def test_both_bend(self, mesh, piece_factory):
        # decrease length
        piece = piece_factory(-0.25,9.25,9.25)
        piece.bend.end = 0.3
        piece.bend.start = 0.3
        mesh._set_piece_practical(piece)
        assert piece.practical == Period(-0.25,9)
        # increase length
        piece = piece_factory(-0.25,9.25,10)
        piece.bend.end = 0.3
        piece.bend.start = 0.3
        mesh._set_piece_practical(piece)
        assert piece.practical == Period(-0.25,9.25)

    def test_no_bend_positive_both_bend_base(self, mesh, piece_factory):
        """on a base piece bent at both ends, a piece is placed as without a base piece:
        inside the strip, 0.05 to 8.95"""
        def base():
            base = piece_factory(-0.25, 9.25, 9.5)
            base.practical = Period(-0.25, 9.25)
            base.bend.start = 0.3
            base.bend.end = 0.3
            return base
        # reaches the start side
        piece = piece_factory(0.5, 4, 5)
        mesh._set_piece_practical(piece, base())
        assert piece.practical == Period(0.05, 5.05)
        # reaches the end side
        piece = piece_factory(5, 8.5, 5)
        mesh._set_piece_practical(piece, base())
        assert piece.practical == Period(3.95, 8.95)
        # reaches neither side
        piece = piece_factory(3, 6, 4)
        mesh._set_piece_practical(piece, base())
        assert piece.practical == Period(2.5, 6.5)
        # longer than the strip: it stops at the other side too, it doesn't pass it
        piece = piece_factory(1, 8, 10)
        mesh._set_piece_practical(piece, base())
        assert piece.practical == Period(0.05, 8.95)
            

class TestBarNextToBend():
    """the shortest piece is long enough to keep the 12 m bar next to it out of its bend (0.3 m, with 1.3 m of overlap)"""
    @pytest.fixture
    def mesh(self, mesh):
        mesh._get_bounds = lambda: Period(.05, 14.1)
        return mesh

    @pytest.mark.parametrize('start, end, bend, expected', [
        # there is room at the unbent end: the 12 m bar is moved back
        (2.2, 14.4, Bend(0, .3), [(2.1, 14.1), (12.8, 14.4)]),
        (-.25, 11.95, Bend(.3, 0), [(-.25, 1.35), (.05, 12.05)]),
    ])
    def test_room_to_move(self, mesh, piece_factory, start, end, bend, expected):
        piece = piece_factory(start, end, None)
        piece.bend = bend
        mesh._set_piece_upper_bound(piece)
        mesh._round_piece(piece)
        assert piece.shortest_piece_length == pytest.approx(1.6)
        mesh._set_piece_practical(piece)
        assert [(bar.practical.start, bar.practical.end) for bar in piece.get_subpieces()] == [pytest.approx(period) for period in expected]

    def test_no_room(self, mesh, piece_factory):
        # bent at both ends, as in strip CSA1 of model_21
        mesh._get_bounds = lambda: Period(.05, 11.6)
        piece = piece_factory(-.25, 11.9, None)
        piece.bend = Bend(.3, .3)
        mesh._set_piece_upper_bound(piece)
        mesh._round_piece(piece)
        mesh._set_piece_practical(piece)
        bars = [bar.practical for bar in piece.get_subpieces()]
        assert [bar.get_length() for bar in bars] == pytest.approx([11.8, 1.7])
        assert bars[0].end == pytest.approx(11.55)
        assert bars[0].end - bars[1].start == pytest.approx(1.35)


class TestCutPiece():
    """a piece that got a length that doesn't fit in the strip"""
    @pytest.fixture
    def mesh(self, mesh):
        mesh._get_bounds = lambda: Period(0.05, 9.87) # 9.82 m, as in strip CSB2 of model_15
        return mesh

    @staticmethod
    def check(piece, start, end):
        assert (piece.practical.start, piece.practical.end) == pytest.approx((start, end))
        assert piece.practical.start <= piece.required.start and piece.required.end <= piece.practical.end

    def test_stack(self, mesh, piece_factory):
        # the pieces get the length of the bent base piece, 10.5 m
        base = piece_factory(-.3, 10.2, 10.5)
        base.bend = Bend(.35, .35)
        mesh._set_piece_practical(base)
        self.check(base, -.3, 10.2)
        for start, end in ((.06, 9.86), (.163, 9.726), (.433, 8.338)):
            piece = piece_factory(start, end, 10.5)
            mesh._set_piece_practical(piece, base)
            self.check(piece, .06, 9.86) # 9.8 m, in the middle
            assert piece.bend == Bend(0, 0)
            base = piece

    def test_required_longer(self, mesh, piece_factory):
        piece = piece_factory(.05, 9.87, 10.5)
        mesh._set_piece_practical(piece)
        self.check(piece, .06, 9.86)

    def test_bent_at_one_end(self, mesh, piece_factory):
        # the bent end stays where it is
        piece = piece_factory(-.3, 8, 10.5)
        piece.bend = Bend(.35, 0)
        mesh._set_piece_practical(piece)
        self.check(piece, -.3, 9.8)
        piece = piece_factory(2, 10.22, 10.5)
        piece.bend = Bend(0, .35)
        mesh._set_piece_practical(piece)
        self.check(piece, .12, 10.22)

    def test_fits(self, mesh, piece_factory):
        piece = piece_factory(2, 6.2, 5.0)
        mesh._set_piece_practical(piece)
        self.check(piece, 1.6, 6.6)


class TestTheoreticalToPractical():
    def test_theoretical_to_practical(self, mesh, rebar):
        method = {
            "method": "MIN_RATIO",
            "min_ratio": 0.0018
        }
        mesh.set_typical_rebar(rebar, rebar, method)
        mesh.additional_rebar = rebar
        mesh._insert_additional(0.1)
        mesh._theoretical_to_practical()

class TestEffectiveDiagram():
    def test_effecitive_area_diagram(self, mesh, rebar):
        method = {
            "method": "MIN_RATIO",
            "min_ratio": 0.0018
        }
        mesh.set_typical_rebar(rebar, rebar, method)
        mesh.additional_rebar = rebar
        mesh._insert_additional(.1)
        mesh._theoretical_to_practical()
        mesh._get_effective_area_diagram()
        # assert False
    
    def test_resistance_moment_diagram(self, filled_mesh, rebar):
        diagram = filled_mesh.get_resistance_moment_diagram(
            widths= [1,1,1.2,3,4],
            stations= [0,5,6,8,9],
            fy= 40000,
            fc= 3000
        )
        # print(diagram)
        # assert False

        
        

@pytest.mark.filterwarnings('error')
def test_resistance_without_bars(mesh, rebar):
    """where a strip has no bars, for example where it runs outside the slab and has zero width, the
    resisting moment is zero, without a division by zero"""
    mesh.set_typical_rebar(rebar, rebar, {"method": "COUNT", "value": 0})
    diagram = mesh.get_resistance_moment_diagram([1.0] * 10, list(range(10)), rebar.fy, rebar.fc)
    assert all(value == 0 for value in diagram.get_values())
