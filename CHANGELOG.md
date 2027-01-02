# Changelog

Format: [Better Changelogs](https://github.com/NullAngst/Better_Changelogs)

## 2027.01.01 - v1.0.0 - First release - Release [here](https://github.com/NullAngst/Starfield_Genesis_Linux/releases/tag/v1.0.0)

* Added everything. This is the first release.
* Added finding Starfield in every library of native and Flatpak Steam, on any drive.
* Added checks for the Starfield version, Shattered Space, leftover mods, language and Steam's update setting. The needed version is read from the Genesis file, so it stays right after an update.
* Added checks for what Jackify needs, with buttons that install it on apt, dnf, zypper, pacman and emerge.
* Added a swap file on the main SSD or a second one, for ext4, XFS and btrfs. It only adds what you're missing, and existing swap stays.
* Added opening Jackify with the folders and file ready to paste, and a check that says when the install is finished.
* Added the documents and settings step that Genesis only has for Windows. It needs no PowerShell and no separate download.
* Added updating a Genesis that's already installed, including one set up by hand.
* Added backups of the saves and of the game folder.
* Added `--report`, which prints every check as text.

Why: Setting this up by hand is a long list of steps, and the steps go stale with every Genesis and Jackify update.
