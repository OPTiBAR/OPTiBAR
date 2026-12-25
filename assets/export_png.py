"""exports the PNG logos of the app from the SVG logos of this folder.

The app can't show SVG (Tk and Pillow don't read it), so it has PNG copies, made by this script:

    uv run --with pymupdf python assets/export_png.py

- src/optibar/gui/data/images/logo.png: the window icon, logo-app.svg, 256 x 256
- src/optibar/gui/data/images/optibar.png: the About dialog, logo.svg on a 615 x 511 canvas
- src/optibar/gui/data/images/name.png: the title bar of the window, the name of logo.svg, 128 pixels high
- optibar-dark.png and name-dark.png: the same for the dark theme, from logo-dark.svg
- assets/optibar.ico: the icon of the Windows executable and installer, logo-app.svg,
  16 to 256 pixels

logo-app.svg is the bars of logo-mark.svg on a light tile, so they show on dark taskbars and docks too.
Run it after changing the SVGs, and commit the PNGs and the ICO with them.
"""
import io
from pathlib import Path

import pymupdf
from PIL import Image

ASSETS = Path(__file__).resolve().parent
IMAGES = ASSETS.parent / 'src' / 'optibar' / 'gui' / 'data' / 'images'


def render(svg: Path, width: int) -> Image.Image:
    """the SVG drawn at the given width, with a transparent background"""
    page = pymupdf.open(svg)[0]
    zoom = width / page.rect.width
    pixmap = page.get_pixmap(matrix=pymupdf.Matrix(zoom, zoom), alpha=True)
    return Image.open(io.BytesIO(pixmap.tobytes('png'))).convert('RGBA')


def on_canvas(image: Image.Image, size: tuple[int, int], fill: float) -> Image.Image:
    """the image centered on a transparent canvas, taking the given share of its width or height"""
    scale = min(size[0] * fill / image.width, size[1] * fill / image.height)
    image = image.resize((round(image.width * scale), round(image.height * scale)), Image.LANCZOS)
    canvas = Image.new('RGBA', size, (0, 0, 0, 0))
    canvas.alpha_composite(image, ((size[0] - image.width) // 2, (size[1] - image.height) // 2))
    return canvas


def name_only(logo: Image.Image, height: int) -> Image.Image:
    """the name under the bars of the logo, without margins"""
    name = logo.crop((0, round(logo.height * 0.8), logo.width, logo.height)) # the bars end at 78% of the height
    name = name.crop(name.getbbox())
    return name.resize((round(name.width * height / name.height), height), Image.LANCZOS)


def main() -> None:
    # drawn larger than needed, then scaled down: smoother edges
    icon = on_canvas(render(ASSETS / 'logo-app.svg', 1024), (256, 256), 1)
    icon.save(IMAGES / 'logo.png', optimize=True)
    icon.save(ASSETS / 'optibar.ico', sizes=[(16, 16), (24, 24), (32, 32), (48, 48), (64, 64), (128, 128), (256, 256)])
    on_canvas(render(ASSETS / 'logo.svg', 1600), (615, 511), 0.65).save(IMAGES / 'optibar.png', optimize=True)
    on_canvas(render(ASSETS / 'logo-dark.svg', 1600), (615, 511), 0.65).save(IMAGES / 'optibar-dark.png', optimize=True)
    name_only(render(ASSETS / 'logo.svg', 1600), 128).save(IMAGES / 'name.png', optimize=True)
    name_only(render(ASSETS / 'logo-dark.svg', 1600), 128).save(IMAGES / 'name-dark.png', optimize=True)
    for name in ('logo.png', 'optibar.png', 'name.png', 'optibar-dark.png', 'name-dark.png'):
        print(f'written {IMAGES / name}')
    print(f'written {ASSETS / "optibar.ico"}')


if __name__ == '__main__':
    main()
