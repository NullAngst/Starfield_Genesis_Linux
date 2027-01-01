"""The environment for programs this app starts.

An AppImage points LD_LIBRARY_PATH and Qt's variables at its own files. Steam, Jackify and
Flatpak would then load this app's libraries instead of the system's and fail to start.
"""

import os

_APPIMAGE_ONLY = (
    "APPDIR", "APPIMAGE", "ARGV0", "OWD", "QT_PLUGIN_PATH", "QT_QPA_PLATFORM_PLUGIN_PATH",
    "QML2_IMPORT_PATH", "PYTHONHOME", "PYTHONPATH",
)


def clean_env(**extra):
    env = {k: v for k, v in os.environ.items() if k not in _APPIMAGE_ONLY and not k.startswith("_PYI_")}
    # PyInstaller keeps the original value under this name
    original = env.pop("LD_LIBRARY_PATH_ORIG", None)
    if original:
        env["LD_LIBRARY_PATH"] = original
    else:
        env.pop("LD_LIBRARY_PATH", None)
    env.update(extra)
    return env
