import tkinter as tk
import webbrowser
from optibar.gui.view.menu.help import About
from optibar.gui.setting import DISCUSSIONS_URL, DOCS_URL, REPO_URL
from optibar.gui.control.update import UpdateCheck


class HelpMenu():
    def __init__(self, root: tk.Tk) -> None:
        self.root = root
        root.bind('<<open-doc>>', self.open_doc_fun)
        root.bind('<<open-discussions>>', lambda e: webbrowser.open(DISCUSSIONS_URL))
        root.bind('<<open-repo>>', lambda e: webbrowser.open(REPO_URL))
        root.bind('<<about>>', self.about_fun)
        root.bind('<<check-updates>>', self.check_updates_fun)

    def open_doc_fun(self, e):
        webbrowser.open(DOCS_URL)

    def about_fun(self, e):
        About(self.root)

    def check_updates_fun(self, e):
        UpdateCheck(self.root, manual=True).start()
