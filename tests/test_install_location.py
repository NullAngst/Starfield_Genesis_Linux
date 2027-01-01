from types import SimpleNamespace

import pytest

from genesis_linux.core import drives, genesis_file, install_location, installed_genesis
from genesis_linux.core.check import FAIL, OK, WARN


def test_a_second_library_keeps_genesis_next_to_the_game(setup, game):
    assert install_location.suggest(game, []) == setup.genesis
    assert install_location.suggest_downloads(setup.genesis) == setup.genesis.parent / "Downloads"


def test_the_main_library_uses_the_games_folder(setup, game):
    main = SimpleNamespace(steam=game.steam, library=game.steam.path, folder=game.folder)
    assert install_location.suggest(main, []) == setup.home / "Games/Star_Wars_Genesis/Game"


def test_folder_inside_a_prefix(setup, game):
    inside = setup.own_prefix / "pfx/drive_c/Star Wars Genesis/Game"
    check = install_location.check_folder(inside, game, None, [])
    assert check.status == WARN and "prefix" in check.detail


def test_too_long_for_windows_programs(setup, game):
    genesis = SimpleNamespace(longest_path=187)
    long = setup.library / ("x" * 60)
    assert install_location.check_folder(long, game, genesis, []).status == WARN
    assert install_location.check_folder(setup.genesis, game, SimpleNamespace(longest_path=10), []).status == OK


@pytest.mark.parametrize("free, status", [(10_000, FAIL), (10 * 1000**3, WARN), (60 * 1000**3, OK)])
def test_space(setup, monkeypatch, free, status):
    monkeypatch.setattr(drives, "free_bytes", lambda path: free)
    genesis = genesis_file.read_saved()
    genesis = SimpleNamespace(**{**genesis.__dict__, "install_bytes": 5 * 1000**3})
    if free == 10_000:
        genesis.install_bytes = 50_000
    assert install_location.check_space(setup.genesis, setup.genesis.parent / "Downloads", genesis).status == status


def test_finished_downloads_are_not_counted_twice(setup):
    folder = setup.genesis.parent / "Downloads"
    setup.write(folder / "a.7z", "x" * 400)
    assert install_location._size_of_downloads(folder) == 400


def test_install_states(setup):
    assert installed_genesis.inspect(setup.genesis).state == installed_genesis.COMPLETE
    assert installed_genesis.inspect(setup.genesis).version == "8.8.5.1"
    (setup.genesis / "ModOrganizer.ini").unlink()
    partial = installed_genesis.inspect(setup.genesis)
    assert partial.state == installed_genesis.PARTIAL and partial.missing == ("ModOrganizer.ini",)
    assert installed_genesis.inspect(setup.home / "nothing").state == installed_genesis.EMPTY


def test_profile_settings_that_override_the_documents(setup):
    assert not installed_genesis.profile_overrides_documents(setup.genesis)
    setup.write(setup.genesis / "profiles/Star Wars Genesis Compiler/settings.ini", "[General]\nLocalSettings = true\n")
    assert installed_genesis.profile_overrides_documents(setup.genesis)
