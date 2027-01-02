import math
import pytest
from optibar.core.components.config import Config
from optibar.core.components.foundation import Foundation
from optibar.core.io.input import InputInterpreter
from optibar.core.optimization.practical.errors import NotEnoughTypes

LEVELS = ('top', 'bottom')


class TestFoundation():
    def test_run(self, foundation: Foundation):
        assert foundation.errors == {}
        assert foundation.config is not None

    def test_shear_types(self, foundation: Foundation):
        shear_types = foundation.get_shear_types()
        assert 0 < len(shear_types) <= 4
        for shear_type in shear_types:
            assert shear_type.rebar.get_diameter_mm() == 14

    def test_strip_shear_zones(self, foundation: Foundation):
        for zones in foundation.get_strip_shear_zones():
            for zone in zones:
                assert zone.shear_type in foundation.get_shear_types()

    def test_additional_subpieces(self, foundation: Foundation):
        strips = foundation.get_additional_subpieces()
        assert len(strips) == len(foundation._strips)
        for strip in strips:
            for level in LEVELS:
                for row in strip[level]:
                    for subpiece in row:
                        assert subpiece.rebar.get_diameter_mm() == 25
                        assert subpiece.practical.get_length() > 0

    def test_typical_subpieces(self, foundation: Foundation):
        for strip in foundation.get_typical_subpieces():
            for level in LEVELS:
                assert strip[level]['type'] in ('typical', 'thermal')
                assert strip[level]['number'] > 0
                assert len(strip[level]['subpieces']) > 0

    def test_shear_piece_list(self, foundation: Foundation):
        piece_list = foundation.get_shear_piece_list()
        assert len(piece_list) > 0
        for piece in piece_list:
            assert piece['number'] > 0 and piece['length'] > 0

    def test_total_type_number(self, foundation: Foundation):
        """the practical lengths of the additional pieces use at most the configured number of types"""
        lengths = {
            (subpiece.rebar.get_diameter_mm(), round(subpiece.practical.get_length(), 2))
            for strip in foundation.get_additional_subpieces()
            for level in LEVELS for row in strip[level] for subpiece in row
        }
        assert len(lengths) <= foundation.config.total_type_number

    def test_warnings(self, foundation: Foundation):
        assert set(foundation.warnings) <= {'min_gap', 'max_gap', 'min_ratio', 'excess_stack', 'ld_spacing', 'lap_spacing', 'lap_diameter', 'bend_anchorage', 'side_strength'}


def test_not_enough_types(input_interpreter: InputInterpreter, config_dict):
    config = Config(dict(config_dict, type_number={'shear': 4, 'stack': 1, 'total': 1}))
    foundation = Foundation(input_interpreter)
    foundation.run(config)
    assert foundation.errors['total_type_num']['num'] == 1
    assert foundation.errors['total_type_num']['min_feasible_num'] > 1


class TestLengthTypeLimit():
    """the limit holds for the bars as they are cut, also when cutting them adds lengths to the chosen ones"""
    @staticmethod
    def reduce(foundation, monkeypatch, counts, limit):
        """runs the reduction with the given number of lengths for each number of types; None is not feasible"""
        tried = []
        def fake(total, stack):
            tried.append(total)
            if counts.get(total) is None:
                raise NotEnoughTypes('', min((n for n in counts if n > total and counts[n]), default=total + 1))
            return []
        monkeypatch.setattr(foundation, '_reduce_length_types', fake)
        monkeypatch.setattr(foundation, 'get_length_type_num', lambda: counts[tried[-1]])
        monkeypatch.setattr(foundation, 'errors', {})
        foundation._set_length_type_num(limit, 2)
        return tried, foundation.errors

    def test_within_the_limit(self, foundation, monkeypatch):
        assert self.reduce(foundation, monkeypatch, {20: 20}, 20) == ([20], {})

    def test_repeated_with_fewer_types(self, foundation, monkeypatch):
        assert self.reduce(foundation, monkeypatch, {20: 22, 19: 21, 18: 20}, 20) == ([20, 19, 18], {})

    def test_more_types_with_fewer_lengths(self, foundation, monkeypatch):
        assert self.reduce(foundation, monkeypatch, {12: None, 13: 12}, 12) == ([12, 13], {})

    def test_min_feasible_num(self, foundation, monkeypatch):
        tried, errors = self.reduce(foundation, monkeypatch, {11: 14, 12: 15, 13: 16, 14: 17, 15: 18}, 12)
        assert tried == [12, 11, 10, 13, 14]
        assert errors == {'total_type_num': {'num': 12, 'min_feasible_num': 14}}

    def test_one_type_is_the_least(self, foundation, monkeypatch):
        tried, errors = self.reduce(foundation, monkeypatch, {0: 1, 1: 3, 2: 4, 3: 4}, 2)
        assert tried == [2, 1, 3]
        assert errors == {'total_type_num': {'num': 2, 'min_feasible_num': 3}}

    def test_same_start(self, input_interpreter, config):
        """the number of types tried before doesn't change the result"""
        def get_bars(foundation):
            return [
                (piece.practical.start, piece.practical.end, piece.bend.start, piece.bend.end)
                for strip in foundation.get_additional_subpieces() for level in LEVELS for row in strip[level] for piece in row
            ]
        foundations = [Foundation(input_interpreter) for _ in range(2)]
        for foundation in foundations:
            foundation._set_length_type_num = lambda total, stack: None
            foundation.run(config)
            del foundation._set_length_type_num
        repeated, direct = foundations
        counts = iter([21, 20])
        repeated.get_length_type_num = lambda: next(counts)
        repeated._set_length_type_num(20, 2)
        direct._set_length_type_num(19, 2)
        assert get_bars(repeated) == get_bars(direct) != []


def test_exception_levels(input_interpreter: InputInterpreter, config_dict):
    """a strip exception applies its own method and diameter to the level it names only"""
    name = input_interpreter.get_strips()[0]['name']
    exceptions = [{'strip_name': name, 'level': 'top', 'method': 'COUNT', 'value': 7, 'diameter': 20}]
    arrangement = dict(config_dict['typical_arrangement'], exceptions=exceptions)
    foundation = Foundation(input_interpreter)
    foundation.run(Config(dict(config_dict, typical_arrangement=arrangement)))
    interval_num = lambda mesh: math.ceil(round(mesh.section.width, 2) / 0.2)
    strip = foundation._strips[0]
    top, bottom = strip._top_mesh, strip._bottom_mesh
    assert top.typical_type == bottom.typical_type == 'typical'
    assert (top.typical_rebar_num, top.typical_rebar.get_diameter_mm()) == (7, 20)
    assert (bottom.typical_rebar_num, bottom.typical_rebar.get_diameter_mm()) == (interval_num(bottom), 18)
    for strip in foundation._strips[1:]:
        for mesh in (strip._top_mesh, strip._bottom_mesh):
            if mesh.typical_type == 'typical':
                assert (mesh.typical_rebar_num, mesh.typical_rebar.get_diameter_mm()) == (interval_num(mesh), 18)
