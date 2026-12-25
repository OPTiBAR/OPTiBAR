"""checks GitHub for a newer release of OPTiBAR and offers its download page

The check runs in a thread, so a slow or missing network never blocks the window; its result is
handed to the Tk thread with after(). At startup it is silent unless there is a newer version the
user hasn't skipped; from the Help menu it always reports what it found.
"""
import json
import os
import pathlib
import threading
import tkinter as tk
import urllib.error
import urllib.request
import webbrowser
from dataclasses import dataclass
from typing import Optional

from packaging.version import InvalidVersion, Version

from optibar.gui.setting import LATEST_RELEASE_API, RELEASES_URL, VERSION
from optibar.gui.view.menu.help import UpdateAvailable
from optibar.gui.view.utils.messages import showerror, showinfo

TIMEOUT = 10 # s
POLL_MS = 200


@dataclass
class Release:
    version: str
    url: str # its page on GitHub, with the installer to download


def parse_version(text: str) -> Optional[Version]:
    """the version of a tag like 'v1.2.0' or '1.2.0', None if it isn't one"""
    try:
        return Version(text.strip().removeprefix('v').removeprefix('V'))
    except InvalidVersion:
        return None


def fetch_latest_release(timeout: float = TIMEOUT) -> Optional[Release]:
    """the newest release on GitHub, None if none is published; raises OSError or ValueError when it can't tell"""
    request = urllib.request.Request(LATEST_RELEASE_API, headers={
        'Accept': 'application/vnd.github+json',
        'User-Agent': 'OPTiBAR-update-check',
    })
    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            data = json.load(response)
    except urllib.error.HTTPError as e:
        if e.code == 404: # no release yet
            return None
        raise
    tag = data.get('tag_name', '')
    if parse_version(tag) is None:
        raise ValueError(f'the latest release has no version tag: {tag!r}')
    return Release(version=str(parse_version(tag)), url=data.get('html_url') or RELEASES_URL)


def is_newer(release: Release, current: str = VERSION) -> bool:
    """whether the release is newer than the running version; never for a source tree ('dev')"""
    installed = parse_version(current)
    return installed is not None and parse_version(release.version) > installed


def settings_path() -> pathlib.Path:
    base = os.environ.get('APPDATA') or pathlib.Path.home().joinpath('.config')
    return pathlib.Path(base).joinpath('OPTiBAR', 'settings.json')


def _load_settings() -> dict:
    try:
        return json.loads(settings_path().read_text(encoding='utf-8'))
    except (OSError, ValueError):
        return {}


def skipped_version() -> Optional[str]:
    return _load_settings().get('skipped_version')


def skip_version(version: str) -> None:
    settings = _load_settings()
    settings['skipped_version'] = version
    try:
        path = settings_path()
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(settings, indent=2), encoding='utf-8')
    except OSError:
        pass # not remembered, it is asked again next time


class UpdateCheck():
    """checks for a newer release in the background, and shows the result in the window

    Args:
        root: the main window
        manual: True when the user asked for it: also tells when there is no update, or the check
            failed, and offers a skipped version again
    """
    def __init__(self, root: tk.Tk, manual: bool = False) -> None:
        self.root = root
        self.manual = manual
        self._result = None # a Release, or the exception of a failed check
        self._thread = threading.Thread(target=self._run, daemon=True)

    def start(self) -> 'UpdateCheck':
        self._thread.start()
        self.root.after(POLL_MS, self._poll)
        return self

    def _run(self) -> None:
        try:
            self._result = fetch_latest_release()
        except Exception as e: # no network, rate limited, GitHub changed: never crash the app
            self._result = e

    def _poll(self) -> None:
        if self._thread.is_alive():
            self.root.after(POLL_MS, self._poll)
            return
        try:
            self.root.winfo_exists()
        except tk.TclError: # the window was closed meanwhile
            return
        self._show(self._result)

    def _show(self, result) -> None:
        if isinstance(result, Exception):
            if self.manual:
                showerror('Check for updates', f'Could not check for updates:\n{result}\n\n'
                    f'You can look for a new version on {RELEASES_URL}', parent=self.root)
            return
        if result is None:
            if self.manual:
                showinfo('Check for updates', 'No release of OPTiBAR has been published yet.', parent=self.root)
            return
        if is_newer(result) and (self.manual or result.version != skipped_version()):
            dialog = UpdateAvailable(self.root, VERSION, result.version)
            dialog.download_button['command'] = lambda: (webbrowser.open(result.url), dialog.close())
            dialog.skip_button['command'] = lambda: (skip_version(result.version), dialog.close())
        elif self.manual and parse_version(VERSION) is None:
            showinfo('Check for updates', f'This is a development build ({VERSION}); the latest release is '
                f'{result.version}.', parent=self.root)
        elif self.manual:
            showinfo('Check for updates', f'OPTiBAR {VERSION} is the latest version.', parent=self.root)
