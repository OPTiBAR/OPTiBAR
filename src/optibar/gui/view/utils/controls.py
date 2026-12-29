"""the shapes of the cards, buttons, input fields, dropdowns, radio buttons, checkboxes, tabs and scrollbars.

sv-ttk draws them from small pictures of a fixed size, so on a scaled display the text grows but the corners and
the space around the text don't. These are drawn for the scaling of the display instead.
"""
import io
import tkinter as tk
from tkinter import ttk
from typing import Dict, List, Optional, Sequence, Tuple

from PIL import Image, ImageDraw

COLORS = {
    'light': {
        'fg': '#1c1c1c', 'disabled_fg': '#a0a0a0', 'ring': '#1c1c1c', 'card': '#fafafa',
        'accent_fg': '#ffffff', 'accent': '#005fb8', 'accent_hover': '#1a70c2', 'accent_pressed': '#004f9a',
        'accent_disabled': '#c8c8c8', 'accent_disabled_fg': '#ffffff',
        'button': '#ffffff', 'button_hover': '#f0f0f0', 'button_pressed': '#e6e6e6', 'button_disabled': '#f7f7f7',
        'field': '#ffffff', 'field_disabled': '#f4f4f4',
        'border': '#c4c4c4', 'border_hover': '#8c8c8c', 'border_disabled': '#e2e2e2', 'error': '#c42b1c',
        'arrow': '#5c5c5c', 'mark_border': '#767676',
        'window': '#e8e8e8', 'card_border': '#dadada', 'stat': '#f0f0f0', 'warning_bg': '#fff4ce', 'error_bg': '#fde7e9',
        'thumb': '#c2c2c2', 'thumb_hover': '#8c8c8c',
        'popup': '#ffffff', 'popup_hover': '#ececec', 'popup_border': '#cfcfcf', 'muted': '#6b6b6b', 'title_hover': '#d6d6d6',
    },
    'dark': {
        'fg': '#fafafa', 'disabled_fg': '#757575', 'ring': '#ffffff', 'card': '#1c1c1c',
        'accent_fg': '#000000', 'accent': '#57c8ff', 'accent_hover': '#7ad4ff', 'accent_pressed': '#46a9d8',
        'accent_disabled': '#3a3a3a', 'accent_disabled_fg': '#8a8a8a',
        'button': '#2d2d2d', 'button_hover': '#383838', 'button_pressed': '#262626', 'button_disabled': '#222222',
        'field': '#282828', 'field_disabled': '#222222',
        'border': '#4a4a4a', 'border_hover': '#7a7a7a', 'border_disabled': '#303030', 'error': '#ff99a4',
        'arrow': '#c0c0c0', 'mark_border': '#9a9a9a',
        'window': '#111111', 'card_border': '#303030', 'stat': '#282828', 'warning_bg': '#433519', 'error_bg': '#442726',
        'thumb': '#5a5a5a', 'thumb_hover': '#8a8a8a',
        'popup': '#2b2b2b', 'popup_hover': '#3b3b3b', 'popup_border': '#484848', 'muted': '#a6a6a6', 'title_hover': '#333333',
    },
}

# in px of a display without scaling
RADIUS = 1.5 # only a hint of a round corner, the same on everything
BUTTON_PADDING = (14, 6)
FIELD_PADDING = (10, 6)
ARROW_WIDTH = 28
MARK_SIZE = 18 # of a radio button and a checkbox
MARK_SPACE = 8 # between them and their label
CELL_PADDING = 8 # left and right of the text in a table
CARD_RADIUS = RADIUS
TAB_PADDING = (12, 8)
SCROLLBAR_WIDTH = 8
POPUP_RADIUS = RADIUS # of the lists of dropdown.py
HIGHLIGHT_RADIUS = RADIUS # of a row in them, and of a title in the menu bar

TILE = 256 # px of the part of an image that is repeated to fill a large box; opaque and not small, or drawing is slow
ROW_TILE = 64 # px, the same for the height of buttons and fields: Tk blends every repeat of a transparent image on its own
SMOOTH = 8 # the shapes are drawn this many times larger, then shrunk, for smooth edges


def style_controls(root: tk.Misc, mode: str) -> None:
    """gives the current theme, of the given mode, the app's controls"""
    colors = COLORS[mode]
    style = ttk.Style(root)
    scale = root.winfo_fpixels('1i') / 96
    if 'App.Button.button' not in style.element_names(): # a theme keeps its elements
        _create_elements(root, style, colors, scale)

    def px(*values: int) -> Tuple[int, ...]:
        return tuple(round(value * scale) for value in values)

    for name, fg, disabled_fg in (('TButton', 'fg', 'disabled_fg'), ('Accent.TButton', 'accent_fg', 'accent_disabled_fg')):
        element = 'App.AccentButton.button' if name.startswith('Accent') else 'App.Button.button'
        style.layout(name, [(element, {'sticky': 'nswe', 'children': [
            ('Button.padding', {'sticky': 'nswe', 'children': [('Button.label', {'sticky': 'nswe'})]})]})])
        style.configure(name, padding=px(*BUTTON_PADDING), anchor='center', foreground=colors[fg])
        style.map(name, foreground=[('disabled', colors[disabled_fg])])

    arrows = {
        'TEntry': [],
        'TCombobox': ['App.Combobox.downarrow'],
        'TSpinbox': ['App.Spinbox.downarrow', 'App.Spinbox.uparrow'], # from the right
    }
    for name, elements in arrows.items():
        kind = name[1:]
        style.layout(name, [('App.Entry.field', {'sticky': 'nswe', 'children': [
            *((element, {'side': 'right', 'sticky': 'ns'}) for element in elements),
            (f'{kind}.padding', {'sticky': 'nswe', 'children': [(f'{kind}.textarea', {'sticky': 'nswe'})]})]})])
        x, y = px(*FIELD_PADDING)
        style.configure(name, padding=(x, y, 0 if elements else x, y), foreground=colors['fg'])
        style.map(name, foreground=[('disabled', colors['disabled_fg'])],
            # where the text can't be edited, a chosen value isn't shown as selected text
            selectbackground=[('readonly', colors['field'])], selectforeground=[('readonly', colors['fg'])])

    for kind in ('Radiobutton', 'Checkbutton'):
        style.layout(f'T{kind}', [(f'{kind}.padding', {'sticky': 'nswe', 'children': [
            (f'App.{kind}.indicator', {'side': 'left', 'sticky': ''}),
            (f'{kind}.label', {'side': 'left', 'sticky': 'nswe'})]})])
        style.configure(f'T{kind}', padding=(0, *px(4)), foreground=colors['fg'])
        style.map(f'T{kind}', foreground=[('disabled', colors['disabled_fg'])])

    # a table looks like those of the report: no lines, and its titles aren't buttons
    style.layout('Treeview', [('Treeview.treearea', {'sticky': 'nswe'})])
    style.layout('Treeview.Heading', [('Treeheading.padding', {'sticky': 'nswe', 'children': [('Treeheading.text', {'sticky': 'we'})]})])
    style.configure('Treeview.Heading', padding=px(CELL_PADDING, 6), foreground=colors['muted'], background=colors['card'],
        font='SunValleyBodyStrongFont')
    style.map('Treeview.Heading', background=[], foreground=[])
    style.configure('Treeview.Cell', padding=px(CELL_PADDING, 0))

    # boxes with round corners; the background of the style is the color behind the corners, see styles.py
    for name, element in (('Card.TFrame', 'Card'), ('StatCard.TFrame', 'StatCard')):
        style.layout(name, [(f'App.{element}.border', {'sticky': 'nswe'})])
    for name, element in (('WarningBanner.TLabel', 'WarningBanner'), ('ErrorBanner.TLabel', 'ErrorBanner')):
        style.layout(name, [(f'App.{element}.border', {'sticky': 'nswe', 'children': [
            ('Label.padding', {'sticky': 'nswe', 'children': [('Label.label', {'sticky': 'nswe'})]})]})])

    # the tabs are titles, with a line under the chosen one
    style.layout('TNotebook', [('App.Notebook.client', {'sticky': 'nswe'})])
    style.configure('TNotebook', padding=(0, max(1, round(scale)), 0, 0), tabmargins=0, background=colors['card'])
    style.layout('TNotebook.Tab', [('App.Notebook.tab', {'sticky': 'nswe', 'children': [
        ('Notebook.padding', {'sticky': 'nswe', 'children': [('Notebook.label', {'sticky': ''})]})]})])
    style.configure('TNotebook.Tab', padding=px(*TAB_PADDING), foreground=colors['muted'], background=colors['card'])
    style.map('TNotebook.Tab', foreground=[('selected', colors['fg']), ('active', colors['fg'])], background=[])

    # the scrollbars are only their thumb
    for orient, along in (('Vertical', 'ns'), ('Horizontal', 'we')):
        style.layout(f'{orient}.TScrollbar', [(f'App.{orient}.Scrollbar.trough', {'sticky': 'nswe', 'children': [
            (f'App.{orient}.Scrollbar.thumb', {'expand': 1, 'sticky': 'nswe'})]})])
        style.configure(f'{orient}.TScrollbar', background=colors['card'])
    style.configure('Dropdown.Vertical.TScrollbar', background=colors['popup'])

    # the lists of dropdown.py: a menu, or the values of a dropdown
    style.configure('Dropdown.TFrame', background=colors['popup'])
    style.configure('DropdownLine.TFrame', background=colors['popup_border'])
    style.layout('DropdownRow.TFrame', [('App.DropdownRow.border', {'sticky': 'nswe'})])
    style.configure('DropdownRow.TFrame', background=colors['popup'])
    style.layout('DropdownCheck.TLabel', [('App.DropdownCheck.indicator', {'sticky': ''})])
    for name, color in (('Check', 'fg'), ('Text', 'fg'), ('Shortcut', 'muted')):
        label = f'Dropdown{name}.TLabel'
        style.configure(label, background=colors['popup'], foreground=colors[color])
        style.map(label, background=[('active', '!disabled', colors['popup_hover'])],
            foreground=[('disabled', colors['disabled_fg'])] + ([('selected', colors['accent'])] if name == 'Text' else []))
    # the titles of the menu bar have no arrow, and a background only under the pointer
    style.layout('TitleBar.TMenubutton', [('App.TitleBar.button', {'sticky': 'nswe', 'children': [
        ('Menubutton.padding', {'sticky': 'nswe', 'children': [('Menubutton.label', {'sticky': ''})]})]})])
    style.configure('TitleBar.TMenubutton', padding=px(12, 5))


def _create_elements(root: tk.Misc, style: ttk.Style, colors: Dict[str, str], scale: float) -> None:
    # an image lives as long as its Python object
    images = root.__dict__.setdefault('_control_images', [])
    radius = round(RADIUS * scale)
    line = max(1, round(scale))
    ring = 2 * line # around the widget with the focus
    # the part of an image that isn't repeated to fill the widget: the round corners, and the ring with its gap
    corner = max(radius, ring + line) + 1

    def image(picture: Image.Image) -> tk.PhotoImage:
        data = io.BytesIO()
        picture.save(data, 'png')
        images.append(tk.PhotoImage(master=root, data=data.getvalue()))
        return images[-1]

    def box(fill: str, border: str, width: int = line, gap: Optional[str] = None, radius: int = radius) -> tk.PhotoImage:
        """a rounded box; with a gap, a line of that color parts the border from the fill"""
        size = (2 * max(radius, corner) + 10) * SMOOTH
        picture = Image.new('RGBA', (size, size))
        draw = ImageDraw.Draw(picture)
        layers = [(0, border), (width, gap), (width + line, fill)] if gap else [(0, border), (width, fill)]
        for inset, color in layers:
            start = inset * SMOOTH
            draw.rounded_rectangle((start, start, size - 1 - start, size - 1 - start), max(0, radius - inset) * SMOOTH, color)
        return image(_widen(_shrink(picture), max(radius, corner)))

    def arrow(color: str, up: bool) -> tk.PhotoImage:
        width, height, margin = 9 * scale * SMOOTH, 4.5 * scale * SMOOTH, scale * SMOOTH
        picture = Image.new('RGBA', (_whole(width + 2 * margin), _whole(height + 2 * margin)))
        top, bottom = (margin + height, margin) if up else (margin, margin + height)
        points = [(margin, top), (margin + width / 2, bottom), (margin + width, top)]
        stroke = 1.4 * scale * SMOOTH
        _stroke(ImageDraw.Draw(picture), points, color, stroke)
        return image(_shrink(picture))

    def mark(kind: str, fill: str, border: str, sign: Optional[str] = None, dash: bool = False, focus: bool = False) -> tk.PhotoImage:
        """a radio button or a checkbox; sign is the color of its dot or tick, None when it isn't chosen"""
        side = round(MARK_SIZE * scale) * SMOOTH
        picture = Image.new('RGBA', (side, side))
        draw = ImageDraw.Draw(picture)

        def shape(inset: float, color: str) -> None:
            corner = side / 2 if kind == 'Radiobutton' else RADIUS * scale * SMOOTH
            area = (inset, inset, side - 1 - inset, side - 1 - inset)
            draw.rounded_rectangle(area, max(0, corner - inset), color)

        inset = 0
        if focus:
            shape(0, colors['ring'])
            shape(ring * SMOOTH, colors['card'])
            inset = (ring + line) * SMOOTH
        shape(inset, border)
        shape(inset + line * SMOOTH, fill)
        if sign is not None:
            size = side - 2 * inset
            if kind == 'Radiobutton':
                shape(inset + size * 0.29, sign)
            else:
                points = [(0.27, 0.5), (0.73, 0.5)] if dash else [(0.25, 0.52), (0.43, 0.69), (0.76, 0.33)]
                _stroke(draw, [(inset + x * size, inset + y * size) for x, y in points], sign, 0.1 * size)
        return image(_shrink(picture))
    # the images are larger than the least size of the widgets
    least = 2 * corner + 10
    options = {'border': corner, 'padding': 0, 'sticky': 'nswe', 'width': least, 'height': least}
    for name, fill, border in (('Button', 'button', 'border'), ('AccentButton', 'accent', None)):
        def button(state: str = '', **ring_options) -> tk.PhotoImage:
            color = colors[fill + state]
            edge = color if border is None else colors['border_disabled' if state == '_disabled' else border]
            return box(color, **{'border': edge, **ring_options})
        focus = {'border': colors['ring'], 'width': ring, 'gap': colors['card']}
        style.element_create(f'App.{name}.button', 'image', button(),
            ('disabled', button('_disabled')), ('pressed', button('_pressed')),
            ('active', 'focus', button('_hover', **focus)), ('focus', button(**focus)),
            ('active', button('_hover')), **options)

    style.element_create('App.Entry.field', 'image', box(colors['field'], colors['border']),
        ('disabled', box(colors['field_disabled'], colors['border_disabled'])),
        ('invalid', box(colors['field'], colors['error'], ring)),
        ('focus', box(colors['field'], colors['accent'], ring)),
        ('hover', box(colors['field'], colors['border_hover'])), **options)
    for name, up in (('Combobox.downarrow', False), ('Spinbox.downarrow', False), ('Spinbox.uparrow', True)):
        style.element_create(f'App.{name}', 'image', arrow(colors['arrow'], up),
            ('disabled', arrow(colors['disabled_fg'], up)), width=round(ARROW_WIDTH * scale), sticky='')

    for kind in ('Radiobutton', 'Checkbutton'):
        def empty(fill: str = 'field', border: str = 'mark_border', focus: bool = False) -> tk.PhotoImage:
            return mark(kind, colors[fill], colors[border], focus=focus)
        def chosen(fill: str = 'accent', sign: str = 'accent_fg', **more: bool) -> tk.PhotoImage:
            return mark(kind, colors[fill], colors[fill], colors[sign], **more)
        # a checkbox without a value shows a dash. ttk also puts a radio button without one in this state
        partly = [('alternate', 'disabled', chosen('accent_disabled', 'accent_disabled_fg', dash=True)),
            ('alternate', 'focus', chosen(dash=True, focus=True)), ('alternate', chosen(dash=True))]
        style.element_create(f'App.{kind}.indicator', 'image', empty(),
            *(partly if kind == 'Checkbutton' else []),
            ('selected', 'disabled', chosen('accent_disabled', 'accent_disabled_fg')),
            ('disabled', empty('field_disabled', 'border_disabled')),
            ('selected', 'pressed', chosen('accent_pressed')), ('pressed', empty('button_pressed')),
            ('selected', 'focus', chosen(focus=True)), ('focus', empty(focus=True)),
            ('selected', 'active', chosen('accent_hover')), ('selected', chosen()), ('active', empty('button_hover', 'fg')),
            width=round((MARK_SIZE + MARK_SPACE) * scale), sticky='w')

    highlight = round(HIGHLIGHT_RADIUS * scale)
    least = 2 * highlight + 10
    empty = image(_widen(Image.new('RGBA', (least, least)), highlight + 1))
    options = {'border': highlight + 1, 'padding': 0, 'sticky': 'nswe', 'width': least, 'height': least}
    hovered = box(colors['popup_hover'], colors['popup_hover'], radius=highlight)
    style.element_create('App.DropdownRow.border', 'image', empty, ('active', '!disabled', hovered), **options)
    hovered = box(colors['title_hover'], colors['title_hover'], radius=highlight)
    style.element_create('App.TitleBar.button', 'image', empty, ('active', hovered), ('pressed', hovered), **options)
    side = round(14 * scale) * SMOOTH
    picture = Image.new('RGBA', (side, side))
    _stroke(ImageDraw.Draw(picture), [(0.12 * side, 0.52 * side), (0.38 * side, 0.78 * side), (0.88 * side, 0.24 * side)],
        colors['fg'], 1.5 * scale * SMOOTH)
    style.element_create('App.DropdownCheck.indicator', 'image', image(Image.new('RGBA', (side // SMOOTH, side // SMOOTH))),
        ('selected', image(_shrink(picture))), sticky='')

    card = round(CARD_RADIUS * scale)
    for name, fill, border, corner, behind in (('Card', 'card', 'card_border', card, 'window'), ('StatCard', 'stat', 'stat', radius, 'card'),
            ('WarningBanner', 'warning_bg', 'warning_bg', radius, 'card'), ('ErrorBanner', 'error_bg', 'error_bg', radius, 'card')):
        picture = rounded_box((2 * corner + TILE, 2 * corner + TILE), corner, line, colors[fill], colors[border], [colors[behind]] * 4)
        style.element_create(f'App.{name}.border', 'image', image(picture), border=corner + 1, padding=0, sticky='nswe',
            width=2 * corner + 2, height=2 * corner + 2)

    client = Image.new('RGB', (TILE, TILE + line), colors['card'])
    client.paste(colors['card_border'], (0, 0, TILE, line))
    style.element_create('App.Notebook.client', 'image', image(client), border=(0, line, 0, 0), padding=0, sticky='nswe',
        width=1, height=line)
    stripe = round(3 * scale)
    def tab(fill: str, stripe_color: str) -> tk.PhotoImage:
        picture = Image.new('RGB', (8, 8 + stripe), colors[fill])
        picture.paste(colors[stripe_color], (0, 8, 8, 8 + stripe))
        return image(picture)
    style.element_create('App.Notebook.tab', 'image', tab('card', 'card'), ('selected', 'focus', tab('button_hover', 'accent')),
        ('selected', tab('card', 'accent')), ('active', tab('card', 'card_border')), border=(0, 0, 0, stripe), padding=0, sticky='nswe')

    width = max(4, round(SCROLLBAR_WIDTH * scale))
    def thumb(color: str, vertical: bool) -> tk.PhotoImage:
        size = (width * SMOOTH, 4 * width * SMOOTH) if vertical else (4 * width * SMOOTH, width * SMOOTH)
        picture = Image.new('RGBA', size)
        ImageDraw.Draw(picture).rounded_rectangle((0, 0, size[0] - 1, size[1] - 1), min(radius, width / 2) * SMOOTH, colors[color])
        return image(_shrink(picture))
    for orient in ('Vertical', 'Horizontal'):
        vertical = orient == 'Vertical'
        end = width // 2 + 1
        style.element_create(f'App.{orient}.Scrollbar.trough', 'image', image(Image.new('RGBA', (width, width))), padding=0, sticky='nswe')
        style.element_create(f'App.{orient}.Scrollbar.thumb', 'image', thumb('thumb', vertical),
            ('disabled', image(Image.new('RGBA', (width, 4 * width) if vertical else (4 * width, width)))), # as large: Tk hangs without a middle to repeat
            ('pressed', thumb('thumb_hover', vertical)),
            ('active', thumb('thumb_hover', vertical)), border=(0, end) if vertical else (end, 0), padding=0, sticky='nswe')


def rounded_box(size: Tuple[int, int], radius: int, line: int, fill: str, border: str, corners: Sequence[str]) -> Image.Image:
    """an opaque box with rounded corners

    Args:
        corners: the colors behind the corners: top left, top right, bottom left, bottom right
    """
    width, height = size
    picture = Image.new('RGB', size, border)
    picture.paste(fill, (line, line, width - line, height - line))
    # a circle, of which each corner shows a quarter
    side = 2 * radius * SMOOTH
    for i, color in enumerate(corners):
        circle = Image.new('RGB', (side, side), color)
        draw = ImageDraw.Draw(circle)
        draw.ellipse((0, 0, side - 1, side - 1), border)
        inset = line * SMOOTH
        if radius > line: # else the corner is all border, as on Windows without scaling
            draw.ellipse((inset, inset, side - 1 - inset, side - 1 - inset), fill)
        right, bottom = i % 2, i // 2
        part = _shrink(circle).crop((right * radius, bottom * radius, (right + 1) * radius, (bottom + 1) * radius))
        picture.paste(part, (right * (width - radius), bottom * (height - radius)))
    return picture


def _widen(picture: Image.Image, corner: int) -> Image.Image:
    """the box with a larger middle, which is one color between its corners"""
    width, height = picture.size
    wide = picture.resize((TILE, height), Image.Resampling.NEAREST, (corner, 0, corner + 1, height))
    row = Image.new('RGBA', (2 * corner + TILE, height))
    row.paste(picture.crop((0, 0, corner, height)), (0, 0))
    row.paste(wide, (corner, 0))
    row.paste(picture.crop((width - corner, 0, width, height)), (corner + TILE, 0))
    box = Image.new('RGBA', (row.width, 2 * corner + ROW_TILE))
    box.paste(row.crop((0, 0, row.width, corner)), (0, 0))
    box.paste(row.resize((row.width, ROW_TILE), Image.Resampling.NEAREST, (0, corner, row.width, corner + 1)), (0, corner))
    box.paste(row.crop((0, height - corner, row.width, height)), (0, corner + ROW_TILE))
    return box


def _stroke(draw: ImageDraw.ImageDraw, points: List[Tuple[float, float]], color: str, width: float) -> None:
    """a line with round ends"""
    draw.line(points, color, round(width), joint='curve')
    for x, y in (points[0], points[-1]):
        draw.ellipse((x - width / 2, y - width / 2, x + width / 2, y + width / 2), color)


def _whole(length: float) -> int:
    """the nearest size that shrinks to whole pixels"""
    return max(1, round(length / SMOOTH)) * SMOOTH


def _shrink(picture: Image.Image) -> Image.Image:
    return picture.resize((picture.width // SMOOTH, picture.height // SMOOTH), Image.Resampling.BOX)
