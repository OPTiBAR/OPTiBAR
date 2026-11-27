import multiprocessing

from optibar.gui.view.root import Root
from optibar.gui.control.controller import Controller
from optibar.gui.control.update import UpdateCheck


def main():
    # required for engine processes in a frozen (PyInstaller) build; no-op otherwise
    multiprocessing.freeze_support()
    root = Root()
    Controller(root)
    # in the background, and silent unless there is a newer version; not part of the Controller, so the tests don't go online
    UpdateCheck(root).start()
    root.mainloop()


if __name__ == '__main__':
    main()
