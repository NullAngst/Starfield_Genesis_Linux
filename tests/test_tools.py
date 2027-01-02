"""Jackify, Protontricks, downloads and the programs this app starts."""

import ast
import io
from pathlib import Path

import pytest

import genesis_linux
from genesis_linux.core import (
    child_env,
    https_fetch,
    jackify_app,
    protontricks,
    root_helper,
    run_command,
    steam_links,
)
from genesis_linux.core.check import FAIL, OK
from genesis_linux.core.host_needs import check_map_count, install_command


def test_finds_the_sum_for_the_appimage():
    good = "a" * 64
    assert jackify_app.sum_from(f"{'b' * 64}  other\n{good} *Jackify.AppImage\n") == good
    with pytest.raises(https_fetch.FetchError):
        jackify_app.sum_from("nothing useful")


def fake_download(content):
    def download(url, target, progress=None, cancelled=None):
        Path(target).parent.mkdir(parents=True, exist_ok=True)
        Path(target).write_bytes(content)
        return Path(target)
    return download


def test_a_jackify_with_the_wrong_sum_is_deleted(setup, monkeypatch):
    monkeypatch.setattr(jackify_app, "latest_sum", lambda: "0" * 64)
    monkeypatch.setattr(jackify_app, "download", fake_download(b"\x7fELF bad"))
    with pytest.raises(https_fetch.FetchError, match="does not match"):
        jackify_app.fetch()
    assert not jackify_app.managed_path().exists()
    assert not list(jackify_app.managed_path().parent.glob("*.new"))


def test_jackify_is_only_downloaded_when_it_is_old(setup, monkeypatch):
    content = b"\x7fELF good"
    path = setup.write(setup.home / "x", content)
    monkeypatch.setattr(jackify_app, "latest_sum", lambda: jackify_app.sha256(path))
    monkeypatch.setattr(jackify_app, "download", fake_download(content))
    target = jackify_app.fetch()
    assert target.stat().st_mode & 0o111
    monkeypatch.setattr(jackify_app, "download", lambda *_: pytest.fail("downloaded again"))
    assert jackify_app.fetch() == target


class FakeResponse(io.BytesIO):
    def __init__(self, content, length):
        super().__init__(content)
        self.headers = {"Content-Length": str(length)}


def test_a_cut_off_download_keeps_the_old_file(tmp_path, monkeypatch):
    target = tmp_path / "file"
    target.write_text("old")
    monkeypatch.setattr(https_fetch, "_open", lambda url: FakeResponse(b"half", 8))
    with pytest.raises(https_fetch.FetchError):
        https_fetch.download("https://example.com/x", target)
    assert target.read_text() == "old" and len(list(tmp_path.iterdir())) == 1


def test_stopping_a_download(tmp_path, monkeypatch):
    monkeypatch.setattr(https_fetch, "_open", lambda url: FakeResponse(b"data", 4))
    with pytest.raises(https_fetch.Cancelled):
        https_fetch.download("https://example.com/x", tmp_path / "file", cancelled=lambda: True)
    assert not list(tmp_path.iterdir())


def test_only_https():
    with pytest.raises(https_fetch.FetchError):
        https_fetch.read_text("http://example.com")


@pytest.mark.parametrize("native, flatpak, status", [
    ((1, 10, 5), (1, 13, 0), FAIL),     # Jackify takes the package even though the Flatpak is fine
    ((1, 12, 0), (), OK), ((), (1, 13, 0), OK), ((), (1, 11, 1), FAIL), ((), (), FAIL),
])
def test_which_protontricks_jackify_would_use(monkeypatch, native, flatpak, status):
    monkeypatch.setattr(protontricks, "_native_version", lambda: native)
    monkeypatch.setattr(protontricks, "_flatpak_version", lambda: flatpak)
    monkeypatch.setattr(protontricks, "have", lambda program: True)
    check = protontricks.check()
    assert check.status == status
    assert bool(check.fix) == (status == FAIL and not native)


def test_protontricks_version():
    assert protontricks.parse_version("protontricks (1.12.1)") == (1, 12, 1)
    assert protontricks.parse_version("") == ()


def test_map_count():
    assert check_map_count("65530\n").status == "warn"
    assert check_map_count("1048576\n").status == OK


def test_install_command_for_a_known_package_manager(monkeypatch):
    monkeypatch.setattr("genesis_linux.core.host_needs.package_manager", lambda: "zypper")
    monkeypatch.setattr("genesis_linux.core.host_needs._read_only_system", lambda: False)
    assert install_command({"zypper": "fuse3"}) == ["zypper", "--non-interactive", "install", "fuse3"]
    assert install_command({"dnf": "fuse3"}) == []


def test_programs_do_not_get_the_appimages_libraries(monkeypatch):
    monkeypatch.setenv("LD_LIBRARY_PATH", "/tmp/.mount_x/usr/lib")
    monkeypatch.setenv("LD_LIBRARY_PATH_ORIG", "/opt/mine")
    monkeypatch.setenv("QT_PLUGIN_PATH", "/tmp/.mount_x")
    monkeypatch.setenv("APPIMAGE", "/x")
    env = child_env.clean_env(EXTRA="1")
    assert env["LD_LIBRARY_PATH"] == "/opt/mine" and env["EXTRA"] == "1"
    assert not {"QT_PLUGIN_PATH", "APPIMAGE", "LD_LIBRARY_PATH_ORIG"} & set(env)
    monkeypatch.delenv("LD_LIBRARY_PATH_ORIG")
    assert "LD_LIBRARY_PATH" not in child_env.clean_env()


def test_steam_command(monkeypatch):
    monkeypatch.setattr(steam_links, "have", lambda program: True)
    assert steam_links.command("flatpak", "steam://x") == ["flatpak", "run", "com.valvesoftware.Steam", "steam://x"]
    assert steam_links.command("native", "steam://x") == ["steam", "steam://x"]
    monkeypatch.setattr(steam_links, "have", lambda program: False)
    with pytest.raises(run_command.CommandError):
        steam_links.command("native", "steam://x")


def test_run_logged():
    lines = []
    run_command.run_logged(["sh", "-c", "cat; echo err >&2"], lines.append, stdin_text="in\n")
    assert sorted(lines) == ["err", "in"]
    with pytest.raises(run_command.CommandError, match="the reason"):
        run_command.run_logged(["sh", "-c", "echo the reason; exit 3"], lines.append)
    with pytest.raises(run_command.CommandError):
        run_command.run_logged(["/no/such/program"], lines.append)


def test_root_scripts_go_in_through_stdin(monkeypatch):
    seen = {}
    monkeypatch.setattr(root_helper, "available", lambda: True)
    monkeypatch.setattr(root_helper, "run_logged",
                        lambda args, log, stdin_text: seen.update(args=args, text=stdin_text))
    root_helper.run("swap_helper.sh", ["create", "/mnt/Game SSD", "81920", "keep"], print)
    assert seen["args"][0] == "pkexec" and seen["args"][2:] == ["-s", "--", "create", "/mnt/Game SSD", "81920", "keep"]
    assert seen["text"].startswith("#!/usr/bin/env bash")


def test_closing_the_password_prompt(monkeypatch):
    def refuse(*_, **__):
        raise run_command.CommandError("Error executing command as another user: Request dismissed")
    monkeypatch.setattr(root_helper, "available", lambda: True)
    monkeypatch.setattr(root_helper, "run_logged", refuse)
    with pytest.raises(run_command.CommandError, match="nothing was changed"):
        root_helper.run("swap_helper.sh", [], print)


def test_command_for_the_terminal(setup):
    root_helper.save_for_terminal("swap_helper.sh")
    line = root_helper.command_line("swap_helper.sh", ["remove", "/mnt/Game SSD"])
    assert line.startswith("sudo bash ") and line.endswith("remove '/mnt/Game SSD'")
    assert Path(line.split()[2]).is_file()


def test_core_has_no_gui_imports():
    package = Path(genesis_linux.__file__).parent
    for path in [*(package / "core").glob("*.py"), package / "session.py"]:
        for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
            names = [a.name for a in node.names] if isinstance(node, ast.Import) else []
            if isinstance(node, ast.ImportFrom):
                names = [node.module or ""]
            assert not any(n.startswith(("PyQt6", "genesis_linux.ui")) for n in names), path.name
