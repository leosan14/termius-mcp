"""Multi-window behaviour: with several Termius main windows only one renderer is
reachable, so anything that types must fail closed and reads must say they are partial."""
import json

import pytest

import server
from conftest import FakeBridge, FakeTerm, run


class FakeResponse:
    def __init__(self, targets):
        self._b = json.dumps(targets).encode()

    def read(self, *a):
        return self._b

    def __enter__(self):
        return self

    def __exit__(self, *a):
        return False


def target(n, kind="primary", origin=server.TERMIUS_ORIGIN):
    return {"url": f"{origin}main.html?type={kind}&id={n}",
            "webSocketDebuggerUrl": f"ws://127.0.0.1:9222/devtools/page/{n}"}


def serve(monkeypatch, targets):
    monkeypatch.setattr(server.urllib.request, "urlopen", lambda *a, **k: FakeResponse(targets))


def test_single_main_window(monkeypatch):
    serve(monkeypatch, [target(3), target(2, "preferences")])
    assert server._target_ws() == ("ws://127.0.0.1:9222/devtools/page/3", 1)


def test_preferences_and_background_windows_are_not_counted(monkeypatch):
    serve(monkeypatch, [target(2, "preferences"), target(3), target(9, "background")])
    assert server._target_ws()[1] == 1


def test_window_choice_is_deterministic_whatever_the_list_order(monkeypatch):
    serve(monkeypatch, [target(7), target(3)])
    first = server._target_ws()
    serve(monkeypatch, [target(3), target(7)])
    assert server._target_ws() == first and first[1] == 2


def test_foreign_page_on_the_port_is_ignored(monkeypatch):
    serve(monkeypatch, [target(3, origin="file:///Applications/Other.app/")])
    with pytest.raises(RuntimeError, match="no Termius main window"):
        server._target_ws()


def test_windows_file_url_is_encoded_like_chromium():
    assert server._file_url(r"C:\Program Files\Termius\resources\app.asar") == \
        "file:///C:/Program%20Files/Termius/resources/app.asar/"
    assert server._file_url(r"C:\Users\joão\AppData\Local\Programs\Termius") == \
        "file:///C:/Users/jo%C3%A3o/AppData/Local/Programs/Termius/"


WIN_URL = ("file:///C:/Users/u/AppData/Local/Programs/Termius/resources/app.asar/"
           "ui-process/src/ui-process/main.html?type=primary&id=3")


def _as_windows(monkeypatch, local="C:\\Users\\u\\AppData\\Local"):
    monkeypatch.setattr(server, "WINDOWS", True)
    monkeypatch.delenv("TERMIUS_ORIGIN", raising=False)
    monkeypatch.setenv("LOCALAPPDATA", local)
    monkeypatch.setenv("ProgramFiles", "C:\\Program Files")
    monkeypatch.setattr(server, "TERMIUS_ORIGINS", server._termius_origins())


def test_windows_per_user_install_is_recognised(monkeypatch):
    _as_windows(monkeypatch)
    serve(monkeypatch, [{"url": WIN_URL, "webSocketDebuggerUrl": "ws://x/1"},
                        {"url": WIN_URL.replace("ui-process/main.html?type=primary",
                                                "settings-process/main.html?type=preferences"),
                         "webSocketDebuggerUrl": "ws://x/2"}])
    assert server._target_ws() == ("ws://x/1", 1)


def test_windows_match_ignores_path_case(monkeypatch):
    _as_windows(monkeypatch, local="c:\\users\\U\\appdata\\local")
    assert server._is_termius_url(WIN_URL)


def test_windows_machine_wide_install_is_recognised(monkeypatch):
    _as_windows(monkeypatch)
    assert server._is_termius_url("file:///C:/Program%20Files/Termius/resources/app.asar/"
                                  "ui-process/src/ui-process/main.html?type=primary&id=1")


def test_windows_other_electron_app_is_refused(monkeypatch):
    _as_windows(monkeypatch)
    assert not server._is_termius_url(
        "file:///C:/Users/u/AppData/Local/Programs/Other/resources/app.asar/main.html?type=primary")
    assert not server._is_termius_url(
        "file:///C:/Users/u/AppData/Local/Programs/TermiusEvil/resources/app.asar/x?type=primary")


def test_origin_override(monkeypatch):
    monkeypatch.setenv("TERMIUS_ORIGIN", "file:///D:/Apps/Termius/resources/app.asar/")
    assert server._termius_origins() == ("file:///D:/Apps/Termius/resources/app.asar/",)


def test_closed_port_gives_actionable_error(monkeypatch):
    def boom(*a, **k):
        raise OSError("refused")
    monkeypatch.setattr(server.urllib.request, "urlopen", boom)
    with pytest.raises(RuntimeError, match="remote-debugging-port"):
        server._target_ws()


@pytest.fixture
def two_windows(monkeypatch, lockdir):
    t = FakeTerm("aaaa1111-0000-0000-0000-000000000001")
    b = FakeBridge([t], windows=2)
    monkeypatch.setattr(server, "Page", lambda: b)
    return t


def test_claim_is_refused_when_several_windows_are_open(two_windows):
    with pytest.raises(RuntimeError, match="2 Termius main windows"):
        run(server.claim_terminal("Local Terminal"))


def test_input_is_refused_even_with_a_prior_claim(two_windows):
    server._write_claim(two_windows.id)        # claim made while one window was open
    for call in (lambda: server.run_command("echo hi", "Local Terminal"),
                 lambda: server.send_key("enter", "Local Terminal"),
                 lambda: server.send_text("ls", "Local Terminal")):
        with pytest.raises(RuntimeError, match="Nothing was sent"):
            run(call())
    assert two_windows.sent == []


def test_reads_still_work_but_warn_they_are_partial(two_windows):
    assert "WARNING: 2 Termius main windows" in run(server.read_terminal("Local Terminal"))
    assert "WARNING: 2 Termius main windows" in run(server.list_terminal_sessions())


def test_no_warning_with_one_window(monkeypatch, lockdir):
    t = FakeTerm("aaaa1111-0000-0000-0000-000000000001")
    monkeypatch.setattr(server, "Page", lambda: FakeBridge([t]))
    assert "WARNING" not in run(server.list_terminal_sessions())
