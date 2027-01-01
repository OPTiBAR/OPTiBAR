"""the maximum spacing of the bars, measured from centre to centre"""
import pytest

from optibar.core.codes import get_code
from optibar.core.components.diagram import Diagram
from optibar.core.components.mesh import Mesh, Section
from optibar.core.components.rebar import Rebar, RebarType

FC, FY = 3000, 40000


def thermal_mesh(code: str, width: float, thickness: float) -> Mesh:
    """a level that needs no flexural steel"""
    mesh = Mesh(Diagram([0, 5, 10], [0, 0, 0]), Section(width, thickness, thickness - 0.05))
    mesh.set_code(get_code(code))
    mesh.set_side_cover(0.05)
    rebar = Rebar(RebarType(12), FC, FY, 'top')
    mesh.set_typical_rebar(rebar, rebar, {'method': 'INTERVAL', 'value': 0.2})
    mesh.additional_rebar = rebar
    return mesh


@pytest.mark.parametrize('code, thickness, limit', [
    ('ACI318', 0.3, 0.45), ('ACI318', 0.2, 0.40), ('IS456', 0.3, 0.30), ('EC2', 0.3, 0.40),
])
def test_thermal_rebars(code, thickness, limit):
    """the fewest bars within the limit, or more where the minimum steel needs them"""
    width = 1.9
    mesh = thermal_mesh(code, width, thickness)
    spacing = lambda num: (width - 0.1 - 0.012) / (num - 1)
    num = mesh.typical_rebar_num
    minimum = mesh.code.thermal_min_ratio(FC, FY, thickness, thickness - 0.05) * width * thickness
    assert spacing(num) <= limit
    assert spacing(num - 1) > limit or (num - 1) * mesh.typical_rebar.get_area() < minimum
    assert mesh._get_max_gap() == pytest.approx(spacing(num))
    assert mesh.get_max_gap_warning() is None


def test_warning():
    mesh = thermal_mesh('ACI318', 1.9, 0.3)
    mesh.typical_rebar_num = 5 # clear 43.5 cm, 44.7 cm from centre to centre
    assert mesh.get_max_gap_warning() is None
    mesh.typical_rebar_num = 4
    assert mesh.get_max_gap_warning() == {'gap': pytest.approx(0.596), 'max_gap': 0.45}
