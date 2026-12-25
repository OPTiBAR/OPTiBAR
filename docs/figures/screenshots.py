"""Take the screenshots of the app for the docs, from the sample foundation.

Opens the window in the light theme at the size it chooses, loads tonf_m.accdb and runs the calculation of the
tutorial, and saves into docs/source/_static/images:

- gui_loaded.png: the window after loading the sample
- gui_results.png: the results
- gui_special_lengths.png, gui_strips.png: the two other pages of the settings
- gui_stale.png: the warning that the results are out of date, after Stack changed from 2 to 3

The title bar is in the pictures, as the app draws it. The window has to stay visible on the screen while it runs: the screenshots are taken from the screen.
"""
import os, sys, time, pathlib
from PIL import ImageGrab
from optibar.gui.view.root import Root
from optibar.gui.control.controller import Controller

REPO = pathlib.Path(__file__).resolve().parents[2]
# relative to the repository, so the window shows no folder of the computer the screenshots are taken on
SAMPLE = pathlib.Path('src/optibar/core/tests/parser/data_files/tonf_m.accdb')
IMAGES = REPO / 'docs/source/_static/images'


def main():
    out = pathlib.Path(sys.argv[1]).resolve() if len(sys.argv) > 1 else IMAGES
    os.chdir(REPO)
    root = Root(theme='light')
    Controller(root)
    root.geometry('+20+20')
    root.update(); root.lift(); root.attributes('-topmost', True)

    def pump(s):
        end = time.time() + s
        while time.time() < end:
            root.update(); time.sleep(0.05)

    def shot(name):
        pump(1.5)
        x, y = root.winfo_rootx(), root.winfo_rooty()
        ImageGrab.grab((x, y, x + root.winfo_width(), y + root.winfo_height()), all_screens=True).save(out / name)
        print(name, root.settings.request.status_var.get())

    notebook = root.settings.setting
    root.file_bar.path_var.set(str(SAMPLE))
    root.file_bar.event_generate('<<load-button-pressed>>')
    shot('gui_loaded.png')

    req = root.settings.request
    req.event_generate('<<calc-pressed>>'); pump(1)
    end = time.time() + 300
    while req.get_button_label() != 'Calculate' and time.time() < end:
        pump(0.2)
    shot('gui_results.png')

    notebook.select(1); shot('gui_special_lengths.png')
    notebook.select(2); shot('gui_strips.png')
    notebook.select(0)
    stack = root.settings.calc_type.type_num_calc.stack_combo
    stack.set_value(stack.get_value() + 1)
    shot('gui_stale.png')
    root.destroy()


if __name__ == "__main__":
    main()
