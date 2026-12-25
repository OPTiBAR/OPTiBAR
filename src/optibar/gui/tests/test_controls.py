import pytest

from optibar.gui.view.utils.controls import rounded_box


@pytest.mark.parametrize('radius, line', [(1, 1), (2, 1), (2, 2), (3, 2), (4, 3)])
def test_rounded_box(radius, line):
    """also with corners as small as the border, as on a display without scaling"""
    fill, border, behind = (255, 255, 255), (200, 0, 0), (0, 0, 200)
    box = rounded_box((40, 30), radius, line, '#ffffff', '#c80000', ['#0000c8'] * 4)
    assert box.size == (40, 30)
    assert box.getpixel((20, 15)) == fill
    assert box.getpixel((20, 0)) == box.getpixel((0, 15)) == border
    assert box.getpixel((0, 0)) not in (fill, border) # some of the color behind shows
