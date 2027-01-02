"""Owns the order of everything GENESIS_DOCUMENTS.bat does on Windows."""

from genesis_linux.core import documents_copy, installed_genesis, prefs_apply, running_game, shader_cache


class NotReady(Exception):
    """Something has to happen first."""


def run(game, shortcut, genesis_dir, preset, log):
    source = installed_genesis.documents_folder(genesis_dir)
    if not source.is_dir():
        raise NotReady(f"{source} is missing, so the Jackify install did not finish")
    if not (shortcut.prefix / "pfx").is_dir():
        raise NotReady("the Genesis shortcut has no Proton prefix yet. Start it once from Steam, close Mod "
                       "Organizer 2, and try again")
    open_program = running_game.running()
    if open_program:
        raise NotReady(f"{open_program} is running. Close it first, since it overwrites these files when it exits")

    # read before anything is changed, so a changed script stops here
    tables = [prefs_apply.targets_for(source, "medium")]
    if preset == "max":
        tables.append(prefs_apply.targets_for(source, "max"))

    copied = documents_copy.copy(source, shortcut.documents)
    log(f"Copied {len(copied)} files to {shortcut.documents}")

    prefs = shortcut.documents / prefs_apply.c.PREFS_INI
    if prefs_apply.start_from(prefs_apply.starfield_prefs(game), prefs):
        log("Took your resolution and detected settings from Starfield's own first start")
    elif prefs_apply.is_stub(prefs):
        log("Starfield has never written its settings, so it picks a resolution on the first start")
    prefs_apply.write(prefs, *tables)
    log(f"Applied Genesis's {'maximum' if preset == 'max' else 'medium'} settings and read them back")

    if shader_cache.clear(shortcut.appdata):
        log("Deleted the old shader cache. The next start takes longer while shaders are rebuilt")
    if installed_genesis.profile_overrides_documents(genesis_dir):
        log("WARNING: Mod Organizer 2 is set to use profile-specific game INI files, so the game ignores these. "
            "Turn that off in its profile settings")
    log("Done. The documents files are where the game reads them")
