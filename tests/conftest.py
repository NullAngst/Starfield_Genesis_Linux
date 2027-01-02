"""A made-up home folder with Steam, Starfield and a finished Genesis in it."""

import json
import sys
import zipfile
from pathlib import Path

import pytest
import vdf

sys.path.insert(0, str(Path(__file__).resolve().parent))
import fake_exe  # noqa: E402

from genesis_linux import constants as c  # noqa: E402

SHORTCUT_ID = 3000000001     # past 31 bits, so Steam stores it as a negative number

PREFS_SCRIPT = '''$iniPath = "StarfieldPrefs.ini"

# Define all target settings
$targets = @{
    "Display" = @{
        "bDynamicResolutionEnabled"    = "0"
\t\t"bEnableVsync"                 = "0"
\t\t"fGamma"                       = "2.6200"
    }
    "Quality" = @{
        "uShadows"               = "2"
    }
\t"MainMenu" = @{
        "bShownUserNewContentPrompt" = "1"
    }
}

# Read original INI
$lines = Get-Content -Path $iniPath -Encoding UTF8
'''

OWN_PREFS = ("\ufeff[Display]\r\niSize W = 2560\r\niSize H = 1440\r\nbEnableVsync = 1\r\nbHasRunAutoQualitySettings = 1"
             "\r\n\r\n[Quality]\r\nuShadows = 3\r\n")


class FakeSetup:
    """Paths of everything in the made-up home folder, and ways to change it."""

    def __init__(self, home):
        self.home = home
        self.steam = home / ".local/share/Steam"
        self.library = home / "game drive" / "SteamLibrary"
        self.game = self.library / "steamapps/common/Starfield"
        self.own_prefix = self.library / f"steamapps/compatdata/{c.STARFIELD_APPID}"
        self.genesis = self.library / c.GENESIS_FOLDER / "Game"
        self.prefix = self.steam / f"steamapps/compatdata/{SHORTCUT_ID}"
        self.documents = self.prefix / "pfx/drive_c/users/steamuser/Documents/My Games/Starfield"

    def write(self, path, content=""):
        path.parent.mkdir(parents=True, exist_ok=True)
        if isinstance(content, bytes):
            path.write_bytes(content)
        else:
            path.write_bytes(content.encode("utf-8"))
        return path

    def make_steam(self, **changes):
        state = {"appid": c.STARFIELD_APPID, "name": "Starfield", "StateFlags": "4", "installdir": "Starfield",
                 "AutoUpdateBehavior": "1", "SizeOnDisk": "1000", "UserConfig": {"language": "english"}, **changes}
        folders = {"0": {"path": str(self.steam), "apps": {}},
                   "1": {"path": str(self.library), "apps": {c.STARFIELD_APPID: "1000"}}}
        self.write(self.steam / "steamapps/libraryfolders.vdf", vdf.dumps({"libraryfolders": folders}))
        self.write(self.library / f"steamapps/appmanifest_{c.STARFIELD_APPID}.acf", vdf.dumps({"AppState": state}))

    def make_game(self, version="1.16.244.0"):
        self.write(self.game / "Starfield.exe", fake_exe.build(version))
        for name in ("Starfield.esm", "ShatteredSpace.esm", "BlueprintShips-Starfield.esm"):
            self.write(self.game / "Data" / name)
        self.write(self.game / "Data/Starfield - Textures02.ba2", "1234567")
        self.write(self.own_prefix / "pfx/drive_c/users/steamuser/Documents/My Games/Starfield/StarfieldPrefs.ini",
                   OWN_PREFS)

    def make_genesis(self, version="8.8.5.1"):
        for name in (c.MO2_EXE, c.MO2_INI):
            self.write(self.genesis / name)
        self.write(self.genesis.joinpath(*c.SCRIPT_EXTENDER))
        self.write(self.genesis / c.GENESIS_SETTINGS_FILE, json.dumps({"Version": version}))
        source = self.genesis.joinpath(*c.DOCUMENTS_SOURCE)
        self.write(source / c.DOCUMENTS_MARKER, "icon")
        self.write(source / c.CUSTOM_INI, "[General]\r\nbAlwaysActive=1\r\n[Camera]\r\nfFPWorldFOV=90\r\n")
        self.write(source / c.PREFS_SCRIPTS["medium"], PREFS_SCRIPT)
        self.write(source / c.PREFS_SCRIPTS["max"], PREFS_SCRIPT.replace('"2"', '"4"'))
        self.write(self.genesis / "profiles/Star Wars Genesis Compiler/settings.ini",
                   "[General]\r\nLocalSaves=false\r\nLocalSettings=false\r\n")

    def make_shortcut(self, appid=SHORTCUT_ID, folder=None, name="Star Wars Genesis"):
        folder = folder or self.genesis
        other = {"appid": -5, "AppName": "Other", "Exe": '"/usr/bin/other"', "StartDir": '"/usr/bin"'}
        genesis = {"appid": appid - 2**32, "AppName": name, "Exe": f'"{folder}/{c.MO2_EXE}"',
                   "StartDir": f'"{folder}"', "LaunchOptions": ""}
        path = self.steam / "userdata/1234/config/shortcuts.vdf"
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(vdf.binary_dumps({"shortcuts": {"0": other, "1": genesis}}))
        # what Jackify leaves there before the game has ever run
        self.write(self.documents / c.PREFS_INI, "[Display]\n")
        self.write(self.documents / c.CUSTOM_INI, "[General]\n")
        self.write(self.prefix / "pfx/drive_c/users/steamuser/AppData/Local/Starfield/pipeline.cache", "old")

    def make_genesis_file(self, **changes):
        modlist = {
            "Name": "Star Wars Genesis", "GameType": "Starfield", "Version": "8.8.5.1",
            "Archives": [
                {"Size": 1000, "State": {"$type": "NexusDownloader, Wabbajack.Lib"}},
                {"Size": 500, "State": {"$type": "HttpDownloader, Wabbajack.Lib"}},
                {"Size": 7, "State": {"$type": "GameFileSourceDownloader, Wabbajack.Lib", "GameVersion": "1.16.244.0",
                                      "GameFile": "Data\\Starfield - Textures02.ba2"}},
            ],
            "Directives": [
                {"$type": "FromArchive", "To": "mods\\A\\textures\\a.dds", "Size": 300},
                {"$type": "FromArchive", "To": "TEMP_BSA_FILES\\1\\b.dds", "Size": 200},
                {"$type": "CreateBSA", "To": "mods\\A\\A - Main.ba2"},
            ], **changes,
        }
        path = self.home / ".local/share" / c.APP_ID / c.GENESIS_FILE_NAME
        path.parent.mkdir(parents=True, exist_ok=True)
        with zipfile.ZipFile(path, "w") as archive:
            archive.writestr("modlist", json.dumps(modlist))
        return path


@pytest.fixture
def setup(tmp_path, monkeypatch):
    """Everything in place: Starfield on a second drive, Genesis installed by Jackify, never applied."""
    home = tmp_path / "home"
    home.mkdir()
    monkeypatch.setenv("HOME", str(home))
    for variable in ("XDG_DATA_HOME", "XDG_CONFIG_HOME"):
        monkeypatch.delenv(variable, raising=False)
    fake = FakeSetup(home)
    fake.make_steam()
    fake.make_game()
    fake.make_genesis()
    fake.make_shortcut()
    fake.make_genesis_file()
    return fake


@pytest.fixture
def game(setup):
    from genesis_linux.core import steam_find
    return steam_find.find_games()[0]
