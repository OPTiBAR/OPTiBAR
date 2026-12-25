"""adds OPTiBAR to the app list of a Linux desktop, for the current user, with its icon:

    uv run python packaging/linux/install.py

The dock then shows the logo for the window instead of a generic icon. The entry starts OPTiBAR from the
environment that runs this script; run it again after moving the folder. To remove it: --remove
"""
import argparse
import os
import shutil
import subprocess
import sys
from pathlib import Path

LOGO = Path(__file__).resolve().parents[2] / 'assets' / 'logo-app.svg'
DATA = Path(os.environ.get('XDG_DATA_HOME') or Path.home() / '.local' / 'share')
# GNOME keeps showing the old picture when a file changes: rename it here when the logo changes
ICON = DATA / 'icons' / 'hicolor' / 'scalable' / 'apps' / 'optibar-rebars.svg'
ENTRY = DATA / 'applications' / 'optibar.desktop'


def main() -> None:
    parser = argparse.ArgumentParser(description='adds OPTiBAR to the app list of a Linux desktop')
    parser.add_argument('--remove', action='store_true', help='removes it again')
    if parser.parse_args().remove:
        for path in (ENTRY, ICON):
            path.unlink(missing_ok=True)
            print(f'removed {path}')
    else:
        program = Path(sys.executable).with_name('optibar')
        if not program.exists():
            sys.exit(f'{program} not found: run "uv sync" first')
        for path in (ENTRY, ICON):
            path.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(LOGO, ICON)
        # StartupWMClass is the className of the main window, in gui/view/root.py
        ENTRY.write_text(f'''[Desktop Entry]
Type=Application
Name=OPTiBAR
Comment=Optimizes the rebars of foundations designed in SAFE
Exec="{program}"
Icon={ICON}
StartupWMClass=Optibar
Categories=Science;Engineering;
Terminal=false
''')
        print(f'written {ENTRY}\nwritten {ICON}')
    if shutil.which('update-desktop-database'):
        subprocess.run(['update-desktop-database', ENTRY.parent], check=False)


if __name__ == '__main__':
    main()
