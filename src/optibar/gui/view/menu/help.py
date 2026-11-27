import tkinter as tk
from tkinter import ttk

from PIL import Image, ImageTk
import webbrowser
from optibar.gui.view.utils.common import Popup
from optibar.gui.setting import VERSION, REPO_URL
from optibar.gui.view.utils.styles import themed_image

class HelpMenu(tk.Menu):
    def __init__(self, parent, root):
        super().__init__(parent)
        self.add_command(label='Documentation', command=lambda: root.event_generate("<<open-doc>>"))
        self.add_command(label='Check for Updates…', command=lambda: root.event_generate("<<check-updates>>"))
        self.add_command(label='About', command=lambda: root.event_generate("<<about>>"))

class About(Popup):
    def __init__(self, root) -> None:
        Popup.__init__(self, title='About', root=root)
        main = self.main

        # widgets
        optibar_img = Image.open(themed_image('optibar')).convert("RGBA").resize((120,100))
        main.optibar_image = ImageTk.PhotoImage(optibar_img)
        logo_label = ttk.Label(main, image=main.optibar_image)
        version_label = ttk.Label(main, text='Software Version: ' + VERSION)
        repo_link = ttk.Label(main, text=REPO_URL, cursor="hand2", style='Link.TLabel')
        repo_link.bind('<Button-1>', lambda e: webbrowser.open(REPO_URL))
        ok_button = ttk.Button(main, text='OK', command=self.close)

        # geometry
        logo_label.grid(row=0,column=0, sticky='n', padx=40, pady=15)
        version_label.grid(row=1,column=0, sticky='w', padx=15, pady=(15,5))
        repo_link.grid(row=2,column=0, sticky='w', padx=15, pady=(5,15))
        ok_button.grid(row=3, column=0, sticky='s', padx=15, pady=15)

        for i in range(4):
            main.rowconfigure(i, weight=1)
        main.columnconfigure(0, weight=1)


class UpdateAvailable(Popup):
    """tells that a newer version is out; the controller gives the Download and Skip buttons their commands"""
    def __init__(self, root, current: str, latest: str) -> None:
        Popup.__init__(self, title='Update Available', root=root)
        main = self.main
        main['padding'] = 15

        # widgets
        message = ttk.Label(main, text=f'OPTiBAR {latest} is available. You have {current}.\n\n'
            'Download its installer and run it: it updates OPTiBAR in place.', justify='left')
        buttons = ttk.Frame(main)
        self.download_button = ttk.Button(buttons, text='Download', style='Accent.TButton')
        self.later_button = ttk.Button(buttons, text='Later', command=self.close)
        self.skip_button = ttk.Button(buttons, text='Skip This Version', command=self.close)

        # geometry
        message.grid(row=0, column=0, sticky='w')
        buttons.grid(row=1, column=0, sticky='e', pady=(15, 0))
        self.download_button.grid(row=0, column=0, padx=(0, 6))
        self.later_button.grid(row=0, column=1, padx=6)
        self.skip_button.grid(row=0, column=2, padx=(6, 0))
        main.columnconfigure(0, weight=1)
        self.download_button.focus_set()
