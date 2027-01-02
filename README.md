# Starfield Genesis Linux

Sets up the Star Wars Genesis modlist for Starfield on Linux, for anyone who owns Starfield on Steam and doesn't want to do it all by hand. It finds your game, checks it, makes the swap file, opens [Jackify](https://github.com/Omni-guides/Jackify) with the right values ready to paste, and does the part Genesis only does on Windows.

This is unofficial. The Genesis author doesn't use Linux and can't help with it. Ask in the Linux-Help channel on the Genesis Discord.

## What you need

* 64-bit Linux with glibc 2.35 or newer. Ubuntu 22.04, Debian 12, Fedora, Arch and openSUSE Tumbleweed all have that.
* Starfield on Steam, in English, with the Shattered Space expansion. Steam can be the native package or the Flatpak. Jackify doesn't support the Snap.
* An internal SSD with room for the game and about 190 GB on top, or about 130 GB if the downloads go on another drive. It can be your main drive or a second one.
* Up to 80 GB for the swap file, on any internal SSD formatted as ext4, XFS or btrfs.
* A Nexus Mods account. With Premium the downloads run on their own. Without it you click through all 383 of them.
* FUSE 3, which most distros install already.

## Install

1. Download `Starfield_Genesis_Linux-x86_64.AppImage` from the [Releases page](https://github.com/NullAngst/Starfield_Genesis_Linux/releases).
2. Make it executable: `chmod +x Starfield_Genesis_Linux-x86_64.AppImage`
3. Start it: `./Starfield_Genesis_Linux-x86_64.AppImage`

Now the window is open and it's looking for Starfield in every Steam library you have.

## Using it

Go through the pages from top to bottom. Each one says what it found, and has a button for anything it can fix.

1. Starfield: click Get the newest Genesis file. It compares your game with the version Genesis needs, and looks for old mods.
2. This system: fix anything marked with a cross. These are things Jackify needs from your distro.
3. Folders: keep the suggestion, or pick your own. Genesis goes on the same drive as Starfield.
4. Swap: pick a drive and click Make the swap file. It asks for your password, since swap needs root.
5. First start: start Starfield once and quit at the main menu, so it writes down your resolution.
6. Install: click Get and open Jackify, then paste the four values from the page into its window. This takes hours.
7. Documents: click Copy the files and apply the settings. IF YOU SKIP THIS, YOU GET PLAIN STARFIELD, or people without bodies.
8. Play: click Start Genesis. In Mod Organizer 2, pick Star Wars Genesis at the top right and click Run.

Now Genesis is running from its own entry in your Steam library, and that's the one to start from now on. To update it later, open this again and go through the same pages.

Some things to know:

* You still fill in Jackify's window yourself. Jackify 0.8.2 has no command that installs a modlist file on its own.
* Your Genesis saves are inside the Proton prefix of the Genesis entry. "Remove from List" in Jackify deletes that prefix unless you untick the box. The Backups page copies the saves out.
* To see every check as text, run it with `--report`. That's handy to paste when you ask for help.

### What it changes

* `~/.local/share/starfield-genesis-linux`: the Genesis file, Jackify, and the swap script.
* `~/.config/starfield-genesis-linux`: what you picked.
* `genesis_swap` on the drive you picked, and one line in `/etc/fstab`. A copy of the old one is in `/etc/fstab.before_genesis`. The Swap page can remove both again.
* `/etc/sysctl.d/90-starfield-genesis.conf`, only if you click Raise it on the system page.
* The Documents folder inside the Genesis entry's Proton prefix. Starfield's own prefix stays as it is.

## Building it yourself

1. Install Python 3 with venv, pip, curl, and libxcb-cursor: `sudo apt install python3-venv python3-pip curl libxcb-cursor0`, or whichever packages your distro has.
2. Build it: `bash tools/build_appimage.sh`

Now the AppImage is in `dist`. It runs on systems with a glibc at least as new as yours.

To run it without building:

1. Put the packages in a folder of their own, since most distros block a plain `pip install`: `python3 -m venv .venv && .venv/bin/pip install -r requirements.txt`
2. Start it: `.venv/bin/python -m genesis_linux`

## Making a release

1. Add the version to the newest entry in `CHANGELOG.md`, and merge that into main.
2. On the Releases page, draft a new release with a new tag that matches the version, like `v1.0.0`, and publish it.
3. Go to Actions, pick build, and click Run workflow.
4. Under "Use workflow from", pick the tag. If you leave it on main, it stops with an error.

Now it builds from the tag, attaches the AppImage and its SHA-256 sum, and fills in the notes from `CHANGELOG.md`.

## More

* [CHANGELOG.md](CHANGELOG.md): what changed in each update
* [maintenance.md](maintenance.md): what to check every couple of months
* [The guide on Borked.IT](https://borked.it/docs/linux/starfield-star-wars-genesis/): the same steps by hand

## License

GPL-3.0. The full text is in [LICENSE](LICENSE).

This is not affiliated with Bethesda, Lucasfilm, Disney, Valve, Jackify or the Genesis team. It contains none of their files.
