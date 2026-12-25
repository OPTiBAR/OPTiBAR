import tkinter as tk

from PIL import Image, ImageTk

from optibar.gui.view.menu.menu import MenuBar
from optibar.gui.view.utils.dropdown import MenuButton
from optibar.gui.view.utils.frame import WindowFrame
from optibar.gui.view.utils.styles import themed_image
from optibar.gui.view.utils.windowbar import WindowBar


class TitleBar(WindowBar):
    """the title bar of the main window where the app draws its own: the menus, the name as the logo writes it,
    and the window buttons. The system's title bar can only show plain text."""
    def __init__(self, root: tk.Tk, menu: MenuBar, frame: WindowFrame):
        WindowBar.__init__(self, root, frame, 'OPTiBAR') # the image replaces the text
        titles = []
        for i, (label, items) in enumerate((('File', menu.file), ('View', menu.view), ('Help', menu.help))):
            button = MenuButton(self.left, label, items, titles)
            button.grid(row=0, column=i)
            # as in a menu bar: Alt and the first letter open the menu
            root.bind(f'<Alt-{label[0].lower()}>', lambda e, button=button: button.open(keyboard=True))

    def _show_colors(self) -> None:
        WindowBar._show_colors(self)
        # black would vanish on the dark theme, the name has a light version
        name = Image.open(themed_image('name')).convert('RGBA')
        height = round(self._unit * 0.62)
        name = name.resize((round(name.width * height / name.height), height), Image.LANCZOS)
        self._name_image = ImageTk.PhotoImage(name, master=self)
        self.name_label.configure(image=self._name_image)
