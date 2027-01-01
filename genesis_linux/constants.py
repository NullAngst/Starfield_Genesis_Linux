"""Every ID, address, name and size the app relies on.

If Genesis, Jackify or Steam changes something, this is the file to check first.
maintenance.md says how to check each one.
"""

APP_NAME = "Starfield Genesis Linux"
APP_ID = "starfield-genesis-linux"
PROJECT_URL = "https://github.com/NullAngst/Starfield_Genesis_Linux"

# ---- Starfield on Steam ----
STARFIELD_APPID = "1716740"
STARFIELD_EXE = "Starfield.exe"
SHATTERED_SPACE_PLUGIN = "ShatteredSpace.esm"
# appmanifest AutoUpdateBehavior: 1 is "Wait until I launch the game"
UPDATE_ON_LAUNCH = "1"
# appmanifest StateFlags: 4 is fully installed, 2 is update required
STATE_INSTALLED = 4
STATE_UPDATE_REQUIRED = 2
# Plugins Bethesda ships with the game and its two expansions, from Mod Organizer 2's own
# Starfield plugin (modorganizer-game_bethesda, gamestarfield.cpp, primaryPlugins).
# Starfield HD.esm is not in that list. Genesis brings its own copy, so one in Data does no harm.
OFFICIAL_PLUGINS = (
    "Starfield.esm", "Constellation.esm", "OldMars.esm", "ShatteredSpace.esm",
    "SFBGS00D.esm", "SFBGS050.esm", "SFBGS003.esm", "SFBGS004.esm", "SFBGS006.esm",
    "SFBGS007.esm", "SFBGS008.esm", "SFBGS047.esm", "Starfield HD.esm",
)
# A paired ship file for any plugin is called BlueprintShips-<plugin>
SHIP_PLUGIN_PREFIX = "BlueprintShips-"

# ---- Star Wars Genesis ----
GENESIS_NAME = "Star Wars Genesis"
GENESIS_FILE_URL = (
    "https://github.com/DeityVengy/Genesis-Mod-Repo/releases/download/"
    "GenesisModRepo/Star.Wars.Genesis.wabbajack"
)
GENESIS_FILE_NAME = "Star.Wars.Genesis.wabbajack"
GENESIS_FOLDER = "Star_Wars_Genesis"
# Inside the finished install
MO2_EXE = "ModOrganizer.exe"
MO2_INI = "ModOrganizer.ini"
GENESIS_SETTINGS_FILE = "Star Wars Genesis.compiler_settings"
DOCUMENTS_SOURCE = ("mods", "Star Wars Genesis Documents", "Document Installation")
DOCUMENTS_MARKER = "DeityVengy was here.ico"
SCRIPT_EXTENDER = ("mods", "Starfield Script Extender (SFSE)", "root", "sfse_loader.exe")
PREFS_SCRIPTS = {
    "medium": "UpdateStarfieldPrefs.ps1",
    "max": "UpdateStarfieldPrefsExtremeGraphics.ps1",
}
# Genesis 8.7.0 and older put this next to Starfield.exe, and it has to go before updating
OLD_RUNTIME_DLL = "vcruntime140_1.dll"
OLD_RUNTIME_LAST_VERSION = "8.7.0"
# Free space for unpacking on top of what the modlist itself needs
INSTALL_MARGIN_BYTES = 20 * 1000**3

# ---- Where the game keeps its files inside a Proton prefix ----
PREFIX_USER = ("pfx", "drive_c", "users", "steamuser")
MY_GAMES = ("Documents", "My Games", "Starfield")
LOCAL_APPDATA = ("AppData", "Local", "Starfield")
PREFS_INI = "StarfieldPrefs.ini"
CUSTOM_INI = "StarfieldCustom.ini"
SHADER_CACHE = "pipeline.cache"

# ---- Swap ----
# Genesis asks for an 80000 MB Windows page file. 80 GiB covers that.
SWAP_TARGET_GIB = 80
SWAP_FOLDER = "genesis_swap"
SWAP_FILE = "swapfile"
SWAP_FILESYSTEMS = ("ext4", "xfs", "btrfs")
# Filesystems that Wine prefixes, symlinks or Steam itself have trouble with
BAD_GAME_FILESYSTEMS = ("ntfs", "ntfs3", "fuseblk", "exfat", "vfat")

# ---- Jackify ----
JACKIFY_PAGE = "https://github.com/Omni-guides/Jackify"
JACKIFY_LATEST = JACKIFY_PAGE + "/releases/latest/download/"
JACKIFY_FILE = "Jackify.AppImage"
JACKIFY_SUMS = "SHA256SUMS"

# ---- Tools Jackify needs on the system ----
PROTONTRICKS_ID = "com.github.Matoking.protontricks"
PROTONTRICKS_MIN = (1, 12)
STEAM_FLATPAK_ID = "com.valvesoftware.Steam"
FLATHUB_REPO = "https://dl.flathub.org/repo/flathub.flatpakrepo"
XCB_CURSOR_LIB = "libxcb-cursor.so.0"
XCB_CURSOR_PACKAGES = {
    "apt-get": "libxcb-cursor0",
    "dnf": "xcb-util-cursor",
    "zypper": "libxcb-cursor0",
    "pacman": "xcb-util-cursor",
    "emerge": "x11-libs/xcb-util-cursor",
}
FUSE_PACKAGES = {
    "apt-get": "fuse3",
    "dnf": "fuse3",
    "zypper": "fuse3",
    "pacman": "fuse3",
    "emerge": "sys-fs/fuse:3",
}
# What Ubuntu, Fedora and Arch set by default. Some Proton games crash below it.
MAX_MAP_COUNT = 1048576
MAX_MAP_COUNT_FILE = "/proc/sys/vm/max_map_count"

# ---- Help pages ----
HELP = {
    "cleanup": "https://genesismodlist.com/modded-starfield-cleanup/",
    "updates": "https://genesismodlist.com/turning-off-automatic-updates/",
    "updating": "https://genesismodlist.com/updating/",
    "settings": "https://genesismodlist.com/settings/",
    "saves": "https://genesismodlist.com/existing-save-issues/",
    "self_help": "https://genesismodlist.com/self-help/",
    "hd": "https://genesismodlist.com/hd-overhaul-install/",
    "controller": "https://genesismodlist.com/controller-support/",
    "ultrawide": "https://genesismodlist.com/ultrawide-support/",
    "install": "https://genesismodlist.com/install/",
    "linux": "https://genesismodlist.com/linux-support/",
    "guide": "https://borked.it/docs/linux/starfield-star-wars-genesis/",
}
