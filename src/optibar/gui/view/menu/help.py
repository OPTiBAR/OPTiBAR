import tkinter as tk
from tkinter import ttk

from PIL import Image, ImageTk
import webbrowser
from optibar.gui.view.utils.common import Popup
from optibar.gui.setting import VERSION, REPO_URL
from optibar.gui.view.utils.styles import themed_image
from optibar.gui.view.utils.spacing import px

class HelpMenu(tk.Menu):
    def __init__(self, parent, root):
        super().__init__(parent)
        self.add_command(label='Documentation', command=lambda: root.event_generate("<<open-doc>>"))
        self.add_command(label='Questions and feedback…', command=lambda: root.event_generate("<<open-discussions>>"))
        self.add_command(label='Star OPTiBAR on GitHub', command=lambda: root.event_generate("<<open-repo>>"))
        self.add_command(label='Check for updates…', command=lambda: root.event_generate("<<check-updates>>"))
        self.add_command(label='About', command=lambda: root.event_generate("<<about>>"))

class About(Popup):
    def __init__(self, root) -> None:
        Popup.__init__(self, title='About', root=root)
        main = self.main

        # widgets
        scale = main.winfo_fpixels('1i') / 96
        optibar_img = Image.open(themed_image('optibar')).convert("RGBA").resize((round(120 * scale), round(100 * scale)), Image.LANCZOS)
        main.optibar_image = ImageTk.PhotoImage(optibar_img)
        logo_label = ttk.Label(main, image=main.optibar_image)
        version_label = ttk.Label(main, text='Version ' + VERSION, style='Muted.TLabel')
        repo_link = ttk.Label(main, text=REPO_URL, cursor="hand2", style='Link.TLabel')
        repo_link.bind('<Button-1>', lambda e: webbrowser.open(REPO_URL))
        ok_button = ttk.Button(main, text='OK', style='Accent.TButton', command=self.close)

        # geometry
        logo_label.grid(row=0, column=0, padx=px(40), pady=px(20, 10))
        version_label.grid(row=1, column=0, padx=px(20), pady=px(5))
        repo_link.grid(row=2, column=0, padx=px(30), pady=px(5))
        ok_button.grid(row=3, column=0, padx=px(20), pady=px(20, 24))

        for i in range(4):
            main.rowconfigure(i, weight=1)
        main.columnconfigure(0, weight=1)
        self.show()


class UpdateAvailable(Popup):
    """tells that a newer version is out; the controller gives the Download and Skip buttons their commands"""
    def __init__(self, root, current: str, latest: str) -> None:
        Popup.__init__(self, title='Update available', root=root)
        main = self.main

        # widgets
        title = ttk.Label(main, text=f'OPTiBAR {latest} is available', style='Section.TLabel')
        message = ttk.Label(main, text=f'You have {current}.\n\nDownload its installer and run it: it updates OPTiBAR in place.', justify='left')
        buttons = ttk.Frame(main)
        self.download_button = ttk.Button(buttons, text='Download', style='Accent.TButton')
        self.later_button = ttk.Button(buttons, text='Later', command=self.close)
        self.skip_button = ttk.Button(buttons, text='Skip this version', command=self.close)

        # geometry
        title.grid(row=0, column=0, sticky='w', pady=px(0, 8))
        message.grid(row=1, column=0, sticky='w')
        # the main one on the right, as in the main window
        buttons.grid(row=2, column=0, sticky='e', pady=px(20, 0))
        for i, button in enumerate((self.skip_button, self.later_button, self.download_button)):
            button.grid(row=0, column=i, padx=px(0 if i == 0 else 8, 0))
        main.columnconfigure(0, weight=1)
        self.show()
        self.download_button.focus_set()
