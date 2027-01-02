import pytest
from conftest import OWN_PREFS, PREFS_SCRIPT

from genesis_linux.core import (
    documents_copy,
    genesis_shortcut,
    ini_edit,
    installed_genesis,
    prefs_apply,
    prefs_script,
    running_game,
    saves_backup,
)
from genesis_linux.jobs import set_up_documents


@pytest.fixture
def shortcut(setup, game):
    return genesis_shortcut.find(game.steam, setup.genesis)


def apply(setup, game, shortcut, preset="medium"):
    lines = []
    set_up_documents.run(game, shortcut, setup.genesis, preset, lines.append)
    return lines


def test_does_what_the_batch_file_does(setup, game, shortcut):
    source = installed_genesis.documents_folder(setup.genesis)
    assert documents_copy.state(source, setup.documents) == documents_copy.MISSING
    apply(setup, game, shortcut)
    assert documents_copy.state(source, setup.documents) == documents_copy.SAME
    prefs = ini_edit.read((setup.documents / "StarfieldPrefs.ini").read_text(encoding="utf-8"))
    assert prefs["display"]["isize w"] == "2560", "the resolution Starfield detected is kept"
    assert prefs["display"]["benablevsync"] == "0"
    assert prefs["display"]["fgamma"] == "2.6200"
    assert prefs["quality"]["ushadows"] == "2"
    assert prefs["mainmenu"]["bshownusernewcontentprompt"] == "1"
    assert not (shortcut.appdata / "pipeline.cache").exists()
    assert (setup.documents / "StarfieldCustom.ini.before_genesis").read_text() == "[General]\n"


def test_starfields_own_prefix_is_left_alone(setup, game, shortcut):
    own = setup.own_prefix / "pfx/drive_c/users/steamuser/Documents/My Games/Starfield"
    before = (own / "StarfieldPrefs.ini").read_bytes()
    apply(setup, game, shortcut)
    assert [p.name for p in own.iterdir()] == ["StarfieldPrefs.ini"]
    assert (own / "StarfieldPrefs.ini").read_bytes() == before


def test_maximum_goes_on_top_of_medium(setup, game, shortcut):
    apply(setup, game, shortcut, "max")
    text = (setup.documents / "StarfieldPrefs.ini").read_text(encoding="utf-8")
    assert ini_edit.read(text)["quality"]["ushadows"] == "4"


def test_an_update_keeps_the_players_own_settings(setup, game, shortcut):
    apply(setup, game, shortcut)
    prefs = setup.documents / "StarfieldPrefs.ini"
    prefs.write_bytes(prefs.read_bytes().replace(b"iSize W = 2560", b"iSize W = 1280") + b"[Controls]\r\nfMine=1\r\n")
    apply(setup, game, shortcut)
    after = ini_edit.read(prefs.read_text(encoding="utf-8"))
    assert after["display"]["isize w"] == "1280" and after["controls"]["fmine"] == "1"


def test_works_when_starfield_never_ran(setup, game, shortcut):
    (setup.own_prefix / "pfx/drive_c/users/steamuser/Documents/My Games/Starfield/StarfieldPrefs.ini").unlink()
    assert any("never written" in line for line in apply(setup, game, shortcut))


def test_stops_while_the_game_is_open(setup, game, shortcut, monkeypatch):
    monkeypatch.setattr(running_game, "running", lambda: "starfield.exe")
    with pytest.raises(set_up_documents.NotReady):
        apply(setup, game, shortcut)
    assert not (setup.documents / "DeityVengy was here.ico").exists()


def test_a_changed_script_stops_before_anything_is_copied(setup, game, shortcut):
    source = installed_genesis.documents_folder(setup.genesis)
    setup.write(source / "UpdateStarfieldPrefs.ps1", "Write-Host 'new way'")
    with pytest.raises(prefs_script.ScriptChanged):
        apply(setup, game, shortcut)
    assert not (setup.documents / "DeityVengy was here.ico").exists()


def test_warns_about_profile_settings(setup, game, shortcut):
    setup.write(setup.genesis / "profiles/p/settings.ini", "LocalSettings=true")
    assert any(line.startswith("WARNING") for line in apply(setup, game, shortcut))


def test_edited_documents_are_told_apart_from_missing_ones(setup, game, shortcut):
    apply(setup, game, shortcut)
    custom = setup.documents / "StarfieldCustom.ini"
    custom.write_bytes(custom.read_bytes().replace(b"fFPWorldFOV=90", b"fFPWorldFOV=100"))
    source = installed_genesis.documents_folder(setup.genesis)
    assert documents_copy.state(source, setup.documents) == documents_copy.CHANGED


def test_reads_the_settings_table():
    assert prefs_script.parse(PREFS_SCRIPT) == {
        "Display": {"bDynamicResolutionEnabled": "0", "bEnableVsync": "0", "fGamma": "2.6200"},
        "Quality": {"uShadows": "2"}, "MainMenu": {"bShownUserNewContentPrompt": "1"}}


@pytest.mark.parametrize("text", ["", "$targets = @{\n}", '$targets = @{\n  "A" = Get-Thing\n}'])
def test_refuses_a_script_it_cannot_read(text):
    with pytest.raises(prefs_script.ScriptChanged):
        prefs_script.parse(text)


def test_ini_edit_keeps_everything_else():
    text = ini_edit.apply(OWN_PREFS, {"Display": {"bEnableVsync": "0", "fNew": "1"}, "Extra": {"a": "b"}})
    assert text == (
        "\ufeff[Display]\r\niSize W = 2560\r\niSize H = 1440\r\nbEnableVsync=0\r\nbHasRunAutoQualitySettings = 1\r\n"
        "fNew=1\r\n\r\n[Quality]\r\nuShadows = 3\r\n\r\n[Extra]\r\na=b\r\n")
    assert ini_edit.apply(text, {"Display": {"bEnableVsync": "0"}}) == text, "a second run changes nothing"
    assert ini_edit.unmatched(text, {"display": {"FNEW": "1", "gone": "1"}}) == ["display/gone"]


def test_ini_edit_on_an_empty_file():
    assert ini_edit.apply("", {"A": {"b": "1"}}) == "[A]\nb=1\n"


def test_written_settings_are_read_back(tmp_path):
    prefs_apply.write(tmp_path / "x.ini", {"A": {"b": "1"}})
    assert prefs_apply.differences(tmp_path / "x.ini", {"A": {"b": "1"}}) == []


def test_finds_the_running_game(tmp_path):
    (tmp_path / "12").mkdir()
    (tmp_path / "12/cmdline").write_bytes(b"Z:\\games\\Starfield\\Starfield.exe\0-x\0")
    (tmp_path / "self").mkdir()
    assert running_game.running(tmp_path) == "starfield.exe"
    (tmp_path / "12/cmdline").write_bytes(b"/usr/bin/nano\0Starfield.exe\0")
    assert running_game.running(tmp_path) == ""


def test_saves_backup(setup, shortcut, tmp_path):
    assert saves_backup.count(shortcut.documents) == 0
    setup.write(setup.documents / "Saves/Save1.sfs", "x")
    assert saves_backup.count(shortcut.documents) == 1
    assert (saves_backup.copy(shortcut.documents, tmp_path / "out") / "Save1.sfs").read_text() == "x"
