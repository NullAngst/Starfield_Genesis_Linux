import pytest

from genesis_linux.core import game_check, genesis_file, steam_find
from genesis_linux.core.check import FAIL, OK, WARN


@pytest.fixture
def genesis(setup):
    return genesis_file.read_saved()


def by_title(checks):
    return {check.title: check for check in checks}


def test_a_good_install_passes(game, genesis):
    assert {check.status for check in game_check.all_checks(game, genesis, "8.8.5.1")} == {OK}


@pytest.mark.parametrize("version, words", [("1.16.242.0", "Update Starfield"), ("1.17.3.0", "Wait for Genesis")])
def test_wrong_version(setup, game, genesis, version, words):
    setup.make_game(version)
    check = game_check.check_version(game, genesis)
    assert check.status == FAIL
    assert words in check.detail


def test_unreadable_exe_does_not_block(setup, game, genesis):
    setup.write(setup.game / "Starfield.exe", "not a program")
    assert game_check.check_version(game, genesis).status == WARN


def test_game_file_with_the_wrong_size(setup, game, genesis):
    setup.write(setup.game / "Data/Starfield - Textures02.ba2", "short")
    assert game_check.check_game_files(game, genesis).status == FAIL


def test_missing_expansion(setup, game):
    (setup.game / "Data/ShatteredSpace.esm").unlink()
    assert game_check.check_expansion(game).status == FAIL


def test_finds_creations_and_vortex(setup, game):
    setup.write(setup.game / "Data/sfbgs00a_trackers.esm")
    setup.write(setup.game / "Data/vortex.deployment.json")
    check = game_check.check_leftover_mods(game, False)
    assert check.status == WARN
    assert "sfbgs00a_trackers.esm" in check.detail and "vortex.deployment.json" in check.detail


def test_plugins_the_game_lists_itself_are_fine(setup, game):
    setup.write(setup.game / "Data/SFBGS099.esm")
    setup.write(setup.game / "Starfield.ccc", "Starfield.esm\r\nSFBGS099.esm\r\n")
    assert game_check.check_leftover_mods(game, False).status == OK


def test_script_extender_only_counts_before_genesis(setup, game):
    setup.write(setup.game / "sfse_loader.exe")
    assert game_check.check_leftover_mods(game, False).status == WARN
    assert game_check.check_leftover_mods(game, True).status == OK


def test_steam_settings(setup):
    setup.make_steam(StateFlags="6", AutoUpdateBehavior="0", UserConfig={"language": "german"})
    game = steam_find.find_games()[0]
    assert game_check.check_steam_state(game).status == WARN
    assert game_check.check_auto_update(game).status == WARN
    assert game_check.check_language(game).status == WARN


def test_old_runtime_only_matters_up_to_8_7_0(setup, game):
    leftover = setup.write(setup.game / "vcruntime140_1.dll")
    assert game_check.check_old_runtime(game, "8.8.4") is None
    assert game_check.check_old_runtime(game, "8.7.0").status == FAIL
    game_check.delete_old_runtime(game)
    assert not leftover.exists()


def test_reads_the_numbers_from_the_genesis_file(genesis):
    assert (genesis.version, genesis.starfield_version) == ("8.8.5.1", "1.16.244.0")
    assert (genesis.download_count, genesis.download_bytes) == (2, 1500)
    assert (genesis.install_bytes, genesis.work_bytes) == (500, 200)
    assert genesis.game_files == (("Data/Starfield - Textures02.ba2", 7),)


def test_refuses_another_modlist(setup):
    with pytest.raises(genesis_file.NotGenesis):
        genesis_file.read(setup.make_genesis_file(Name="Something Else"))
    setup.write(genesis_file.saved_path(), "cut off")
    assert genesis_file.read_saved() is None
