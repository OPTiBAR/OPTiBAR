import io
import json
import tkinter as tk

import pytest

import optibar.gui.control.update as update
from optibar.gui.control.update import Release


@pytest.fixture(autouse=True)
def settings_dir(monkeypatch, tmp_path):
    """the skipped version goes to a temporary folder, not the user's settings"""
    monkeypatch.setenv('APPDATA', str(tmp_path))
    return tmp_path


def test_parse_version():
    assert str(update.parse_version('v1.2.0')) == '1.2.0'
    assert str(update.parse_version('0.10.1')) == '0.10.1'
    assert update.parse_version('dev') is None
    assert update.parse_version('') is None


@pytest.mark.parametrize('latest, current, newer', [
    ('0.2.0', '0.1.0', True),
    ('0.10.0', '0.9.0', True), # compared as versions, not as text
    ('0.1.0', '0.1.0', False),
    ('0.1.0', '0.2.0', False),
    ('0.2.0', 'dev', False), # a source tree is never offered an installer
])
def test_is_newer(latest, current, newer):
    assert update.is_newer(Release(latest, 'url'), current) is newer


def test_fetch_latest_release(monkeypatch):
    body = json.dumps({'tag_name': 'v0.3.0', 'html_url': 'https://github.com/OPTiBAR/OPTiBAR/releases/tag/v0.3.0'})
    monkeypatch.setattr(update.urllib.request, 'urlopen', lambda request, timeout: io.BytesIO(body.encode()))
    assert update.fetch_latest_release() == Release('0.3.0', 'https://github.com/OPTiBAR/OPTiBAR/releases/tag/v0.3.0')


def test_fetch_rejects_a_tag_without_version(monkeypatch):
    body = json.dumps({'tag_name': 'nightly'})
    monkeypatch.setattr(update.urllib.request, 'urlopen', lambda request, timeout: io.BytesIO(body.encode()))
    with pytest.raises(ValueError):
        update.fetch_latest_release()


def test_fetch_without_releases(monkeypatch):
    def not_found(request, timeout):
        raise update.urllib.error.HTTPError(request.full_url, 404, 'Not Found', {}, None)
    monkeypatch.setattr(update.urllib.request, 'urlopen', not_found)
    assert update.fetch_latest_release() is None


def test_skip_version_is_remembered(settings_dir):
    assert update.skipped_version() is None
    update.skip_version('0.2.0')
    assert update.skipped_version() == '0.2.0'
    assert settings_dir.joinpath('OPTiBAR', 'settings.json').exists()


def test_broken_settings_file_is_ignored(settings_dir):
    settings_dir.joinpath('OPTiBAR').mkdir()
    settings_dir.joinpath('OPTiBAR', 'settings.json').write_text('{not json')
    assert update.skipped_version() is None


class Checker():
    """runs update checks against a fake GitHub, recording the dialogs"""
    def __init__(self, app, monkeypatch) -> None:
        self.app = app
        self.result = Release('0.2.0', 'https://example.com/release')
        monkeypatch.setattr(update, 'VERSION', '0.1.0')
        monkeypatch.setattr(update, 'fetch_latest_release', self._fetch)
        for kind in ('showinfo', 'showerror'):
            monkeypatch.setattr(update, kind, lambda title, message, kind=kind, **kwargs: app.dialogs.append((kind, title, message)))
        monkeypatch.setattr(update.webbrowser, 'open', lambda url: app.dialogs.append(('browser', url, '')))

    def _fetch(self):
        if isinstance(self.result, Exception):
            raise self.result
        return self.result

    def run(self, manual: bool):
        check = update.UpdateCheck(self.app.root, manual=manual).start()
        self.app.wait_until(lambda: not check._thread.is_alive(), timeout=10)
        self.app.update(2 * update.POLL_MS / 1000)

    def dialog(self):
        windows = [w for w in self.app.root.winfo_children() if isinstance(w, tk.Toplevel)]
        return windows[0] if windows else None

    def press(self, label: str):
        def buttons(widget):
            for child in widget.winfo_children():
                yield child
                yield from buttons(child)
        button = next(b for b in buttons(self.dialog()) if b.winfo_class() == 'TButton' and b['text'] == label)
        button.invoke()
        self.app.update()


@pytest.fixture
def checker(app, monkeypatch):
    return Checker(app, monkeypatch)


def test_offers_newer_version(checker):
    checker.run(manual=False)
    assert checker.dialog() is not None
    checker.press('Download')
    assert checker.app.dialogs == [('browser', 'https://example.com/release', '')]
    assert checker.dialog() is None


def test_skipped_version_is_not_offered_at_startup(checker):
    checker.run(manual=False)
    checker.press('Skip this version')
    assert update.skipped_version() == '0.2.0'
    checker.run(manual=False)
    assert checker.dialog() is None
    # but asking for it from the menu still shows it
    checker.run(manual=True)
    assert checker.dialog() is not None
    checker.press('Later')


def test_startup_check_is_silent(checker):
    checker.result = Release('0.1.0', 'url')
    checker.run(manual=False)
    checker.result = OSError('no network')
    checker.run(manual=False)
    assert checker.dialog() is None
    assert checker.app.dialogs == []


def test_manual_check_reports_up_to_date(checker):
    checker.result = Release('0.1.0', 'url')
    checker.run(manual=True)
    assert checker.app.dialogs == [('showinfo', 'Check for updates', 'OPTiBAR 0.1.0 is the latest version.')]


def test_manual_check_reports_failure(checker):
    checker.result = OSError('no network')
    checker.run(manual=True)
    [(kind, title, message)] = checker.app.dialogs
    assert kind == 'showerror' and 'no network' in message


def test_manual_check_without_releases(checker):
    checker.result = None
    checker.run(manual=False)
    assert checker.app.dialogs == []
    checker.run(manual=True)
    assert checker.app.dialogs == [('showinfo', 'Check for updates', 'No release of OPTiBAR has been published yet.')]


def test_help_menu_runs_the_check(checker):
    checker.app.root.event_generate('<<check-updates>>')
    checker.app.update(1)
    assert checker.dialog() is not None
    checker.press('Later')
