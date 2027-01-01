import vdf
from conftest import SHORTCUT_ID

from genesis_linux.core import genesis_shortcut, host_needs, steam_find
from genesis_linux.core.check import FAIL, OK


def test_finds_the_game_on_a_second_library(setup):
    games = steam_find.find_games()
    assert [g.folder for g in games] == [setup.game]
    assert games[0].library == setup.library
    assert games[0].steam.kind == steam_find.NATIVE
    assert (games[0].state_flags, games[0].update_behavior, games[0].language) == (4, "1", "english")
    assert games[0].prefix == setup.own_prefix


def test_links_to_the_same_steam_count_once(setup):
    (setup.home / ".steam").mkdir()
    (setup.home / ".steam/steam").symlink_to(setup.steam)
    (setup.home / ".steam/root").symlink_to(setup.steam)
    assert len(steam_find.find_roots()) == 1


def test_finds_flatpak_steam(setup):
    flatpak = setup.home / ".var/app/com.valvesoftware.Steam/.local/share/Steam"
    flatpak.parent.mkdir(parents=True)
    setup.steam.rename(flatpak)
    assert steam_find.find_games()[0].steam.kind == steam_find.FLATPAK


def test_snap_steam_is_refused(setup):
    root = steam_find.SteamRoot(steam_find.SNAP, setup.steam)
    assert host_needs.check_steam_package(root).status == FAIL


def test_a_drive_that_is_not_mounted_is_skipped(setup):
    setup.library.rename(setup.home / "gone")
    assert steam_find.find_games() == []


def test_old_and_broken_library_files_do_no_harm(setup):
    path = setup.steam / "steamapps/libraryfolders.vdf"
    path.write_text(vdf.dumps({"LibraryFolders": {"TimeNextStatsReport": "1", "1": str(setup.library)}}))
    assert len(steam_find.find_games()) == 1
    path.write_text('"libraryfolders" { "0" ')
    assert steam_find.find_games() == []


def test_shortcut_and_prefix(setup, game):
    shortcut = genesis_shortcut.find(game.steam, setup.genesis)
    assert shortcut.appid == SHORTCUT_ID
    assert shortcut.prefix == setup.prefix
    assert shortcut.documents == setup.documents
    # the longer number Steam uses in steam://rungameid links
    assert shortcut.run_url == f"steam://rungameid/{SHORTCUT_ID * 2**32 + 0x02000000}"
    assert genesis_shortcut.find(game.steam, setup.home / "elsewhere") is None


def test_finds_an_install_made_by_hand(setup, game):
    assert genesis_shortcut.find_existing_install(game.steam) == setup.genesis


def test_a_shortcut_through_a_link_still_matches(setup, game):
    link = setup.home / "STARFIELD"
    link.symlink_to(setup.genesis.parent)
    setup.make_shortcut(folder=link / "Game")
    assert genesis_shortcut.find(game.steam, setup.genesis)


def test_broken_shortcuts_file(setup, game):
    (setup.steam / "userdata/1234/config/shortcuts.vdf").write_bytes(b"\x00short\xff")
    assert genesis_shortcut.find(game.steam, setup.genesis) is None


def test_finds_proton(setup, game):
    assert host_needs.check_proton(game.steam).status == FAIL
    setup.write(setup.library / "steamapps/common/Proton - Experimental/proton")
    assert host_needs.check_proton(game.steam).status == OK
