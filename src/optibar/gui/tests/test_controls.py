import pytest

from PIL import Image

from optibar.gui.view.utils.controls import ROW_TILE, TILE, _widen, rounded_box


@pytest.mark.parametrize('radius, line', [(1, 1), (2, 1), (2, 2), (3, 2), (4, 3)])
def test_rounded_box(radius, line):
    """also with corners as small as the border, as on a display without scaling"""
    fill, border, behind = (255, 255, 255), (200, 0, 0), (0, 0, 200)
    box = rounded_box((40, 30), radius, line, '#ffffff', '#c80000', ['#0000c8'] * 4)
    assert box.size == (40, 30)
    assert box.getpixel((20, 15)) == fill
    assert box.getpixel((20, 0)) == box.getpixel((0, 15)) == border
    assert box.getpixel((0, 0)) not in (fill, border) # some of the color behind shows


def test_widened_box_keeps_its_corners():
    """buttons and fields are drawn from images with a large middle, or Tk takes long to fill them"""
    corner, size = 7, 24
    small = Image.new('RGBA', (size, size), 'red')
    small.paste('blue', (2, 2, size - 2, size - 2))
    small.putpixel((0, 0), (0, 0, 0, 0))
    wide = _widen(small, corner)
    assert wide.size == (2 * corner + TILE, 2 * corner + ROW_TILE)
    for x, wide_x in ((0, 0), (size - corner, wide.width - corner)):
        for y, wide_y in ((0, 0), (size - corner, wide.height - corner)):
            part = small.crop((x, y, x + corner, y + corner))
            assert wide.crop((wide_x, wide_y, wide_x + corner, wide_y + corner)).tobytes() == part.tobytes()
    assert wide.getpixel((wide.width // 2, 0)) == small.getpixel((size // 2, 0))
    assert wide.getpixel((wide.width // 2, wide.height // 2)) == small.getpixel((size // 2, size // 2))
