# Maintenance

How to check Starfield Genesis Linux every couple of months. Genesis and Jackify both change often, and this app depends on both.

Last checked: not yet

It was written on 2027.01.01 against Genesis 8.8.5.1, Starfield 1.16.244 and Jackify 0.8.2. Nobody has done a full install on a real Starfield with it yet, so do step 10 first.

## What can go stale

Every address, ID and file name is in `genesis_linux/constants.py`. Start there.

* `GENESIS_FILE_URL`. If Genesis moves the file, the first page can't download it.
* `DOCUMENTS_SOURCE`, `PREFS_SCRIPTS` and `SCRIPT_EXTENDER`. These are paths inside the install. If Genesis renames them, the Install page never says it's finished and the Documents page has nothing to copy.
* The `$targets` table in Genesis's PowerShell scripts, read by `genesis_linux/core/prefs_script.py`. If Genesis writes it another way, the Documents page stops with an error before it changes anything.
* The button names in `genesis_linux/ui/page_install.py`. Jackify 0.8.2 changed its menus and its own wiki still shows the old ones, so check the window and not the wiki.
* `PROTONTRICKS_MIN`. If Jackify raises it, the system page says an old one is fine and Jackify then refuses it.
* `OFFICIAL_PLUGINS`. If Bethesda adds an expansion, the app calls its files leftover mods.
* `OLD_RUNTIME_LAST_VERSION`, and the advice about moons and F2. They come from the official Updating and Existing Save Issues pages.
* The `ubuntu-22.04` image in `.github/workflows/build.yml`. GitHub removes it on 2027.04.17, and builds on it fail on some days from 2027.03.23 on. EVERY RELEASE BUILD BREAKS AFTER THAT.
* PyQt6, vdf, pefile and PyInstaller. They aren't pinned, so a build always gets the newest. A bad one fails the build and never reaches anyone.

## Every couple of months

1. Check that the Genesis file is still there: `curl -fsSIL https://github.com/DeityVengy/Genesis-Mod-Repo/releases/download/GenesisModRepo/Star.Wars.Genesis.wabbajack | grep -i last-modified`. You want a date, close to the newest Genesis update.
2. Compare that address with the one on the [Genesis Linux page](https://genesismodlist.com/linux-support/). They should be the same.
3. Run the tests with the newest packages: `python3 -m venv .venv && .venv/bin/pip install -U -r requirements.txt pytest ruff && QT_QPA_PLATFORM=offscreen .venv/bin/python -m pytest -q`. All of them should pass.
4. Run the swap test: `sudo bash tests/swap_helper_test.sh`. Every line should start with ok.
5. Start the app and click Get the newest Genesis file. It should show the version from the [Updating page](https://genesismodlist.com/updating/), and the Starfield version there should match too.
6. Click Get and open Jackify on the Install page, and go to its install form. Every button and field name on our page should be in Jackify's window.
7. See if Jackify can install a file on its own yet: read the newest entries in its [changelog](https://github.com/Omni-guides/Jackify/blob/main/CHANGELOG.md). If `--install-modlist` takes an install folder and a `.wabbajack` file, the Install page can do the whole step.
8. Look up the Protontricks version Jackify wants in `jackify/backend/handlers/protontricks_detection.py` in its repo. It should match `PROTONTRICKS_MIN`.
9. Compare `OFFICIAL_PLUGINS` with `primaryPlugins` in Mod Organizer 2's [gamestarfield.cpp](https://github.com/ModOrganizer2/modorganizer-game_bethesda/blob/master/src/games/starfield/gamestarfield.cpp). Every name there should be in ours.
10. After a Genesis update, go through the Documents page on a real install. It should end with "The documents files are where the game reads them", and the game should start as Genesis and not as plain Starfield.
11. Look at the last run under Actions. The check and appimage jobs should be green, with no notices about old actions or images.
12. Change the "Last checked" date at the top.

## If something is wrong

* The Genesis file is gone: take the new address from the Genesis Linux page and put it in `GENESIS_FILE_URL`.
* "is not a plain setting" or "there is no $targets table": open `UpdateStarfieldPrefs.ps1` in `mods/Star Wars Genesis Documents/Document Installation`, and make `prefs_script.py` read its new layout. Until then, set the options from the [settings page](https://genesismodlist.com/settings/) by hand in the game.
* The Install page says files are missing after Jackify is done: look for them in the Genesis folder and correct their paths in `constants.py`.
* The game starts as plain Starfield: open the Documents page. If it says the files are in place, compare the folder it names with the prefix Steam uses, since the number under `compatdata` has to be the Genesis entry's own.
* The swap file is gone after a reboot: run `swapon -a -v`. If it can't find the file, the drive wasn't mounted in time, so add that drive to `/etc/fstab`.
* The build fails on the image: change `ubuntu-22.04` to `ubuntu-24.04` in `build.yml`. The AppImage then needs glibc 2.39, so change that in the README too. Ubuntu 22.04 and Debian 12 are too old from then on.
* A new PyQt6 breaks the window: the last line of the build log says what's missing. Most of the time it's a system library to add to the workflow's `apt-get install` line.

## When you change something

1. Run the checks from steps 3 and 4, then `.venv/bin/ruff check .` and `find . -name '*.sh' -exec shellcheck {} +`. None of them should print a problem.
2. Build it once: `bash tools/build_appimage.sh`. It opens every page on its own and has to end with "self-test passed" and "Built".
3. Add an entry to `CHANGELOG.md`.
