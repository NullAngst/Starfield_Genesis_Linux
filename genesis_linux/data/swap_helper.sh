#!/usr/bin/env bash
# Makes or removes the swap file for Star Wars Genesis. Runs as root.
#
#   swap_helper.sh create MOUNT SIZE_MIB keep   turn it on now and after every boot
#   swap_helper.sh create MOUNT SIZE_MIB once   turn it on until the next reboot
#   swap_helper.sh remove MOUNT                 turn it off and delete it
#
# The file is MOUNT/genesis_swap/swapfile. Swap you already have stays as it is.
set -euo pipefail
shopt -s inherit_errexit

fstab=/etc/fstab

say() { printf '%s\n' "$*"; }
die() {
    printf '%s\n' "$*" >&2
    exit 1
}

missing=()
for tool in awk cat chmod cp df fallocate findmnt grep id mkdir mkswap mktemp rm rmdir sed stat swapoff swapon tail; do
    command -v "$tool" >/dev/null 2>&1 || missing+=("$tool")
done
[ "${#missing[@]}" -eq 0 ] || die "These commands are missing: ${missing[*]}"
[ "$(id -u)" -eq 0 ] || die "This has to run as root."

action=${1:-}
mount=${2:-}
case "$mount" in
    /*) ;;
    *) die "Say which mounted drive to use, as a full path." ;;
esac
[ "$(findmnt -n -o TARGET --mountpoint "$mount" | sed -n 1p)" = "$mount" ] || die "Nothing is mounted at $mount."
fstype=$(findmnt -n -o FSTYPE --mountpoint "$mount" | sed -n 1p)

folder=${mount%/}/genesis_swap
file=$folder/swapfile
# fstab writes a space as \040
entry=$(printf '%s' "$file" | sed -e 's/\\/\\134/g' -e 's/ /\\040/g' -e 's/	/\\011/g')

is_on() {
    swapon --show=NAME --noheadings | grep -Fx -- "$file" >/dev/null
}

in_fstab() {
    # through the environment, since awk -v would turn \040 back into a space
    ENTRY="$entry" awk '$1 == ENVIRON["ENTRY"] { found = 1 } END { exit !found }' "$fstab"
}

reload_systemd() {
    if [ -d /run/systemd/system ] && command -v systemctl >/dev/null 2>&1; then
        systemctl daemon-reload || say "systemd did not reload, so reboot before relying on $fstab."
    fi
}

drop_from_fstab() {
    in_fstab || return 0
    local new
    new=$(mktemp "${TMPDIR:-/tmp}/genesis_fstab.XXXXXX")
    ENTRY="$entry" awk '$1 != ENVIRON["ENTRY"]' "$fstab" >"$new"
    cp -p -- "$fstab" "$fstab.before_genesis"
    # written into the old file, so its owner, mode and SELinux label stay
    cat -- "$new" >"$fstab"
    rm -f -- "$new"
}

delete_files() {
    if is_on; then
        say "Turning off $file. This takes a while if it is in use."
        swapoff -- "$file" || return 1
    fi
    rm -f -- "$file"
    [ -d "$folder" ] || return 0
    if [ "$fstype" = btrfs ] && btrfs subvolume show "$folder" >/dev/null 2>&1; then
        btrfs subvolume delete "$folder" >/dev/null
    else
        rmdir -- "$folder"
    fi
}

make_file_btrfs() {
    command -v btrfs >/dev/null 2>&1 || die "The btrfs command is missing. Install btrfs-progs (btrfsprogs on openSUSE)."
    # its own subvolume, since btrfs refuses to snapshot one that has swap turned on
    btrfs subvolume create "$folder" >/dev/null
    chmod 700 -- "$folder"
    if btrfs filesystem mkswapfile --help >/dev/null 2>&1; then
        btrfs filesystem mkswapfile --size "${size}m" "$file" >/dev/null
    else
        # btrfs-progs before 6.1
        : >"$file"
        chattr +C "$file"
        chmod 600 -- "$file"
        fallocate -l "${size}MiB" "$file"
        mkswap "$file" >/dev/null
    fi
}

make_file_plain() {
    mkdir -m 700 -- "$folder"
    : >"$file"
    chmod 600 -- "$file"
    fallocate -l "${size}MiB" "$file"
    mkswap "$file" >/dev/null
}

label_for_selinux() {
    command -v selinuxenabled >/dev/null 2>&1 && selinuxenabled || return 0
    if command -v semanage >/dev/null 2>&1; then
        semanage fcontext -a -t swapfile_t "$file" 2>/dev/null ||
            semanage fcontext -m -t swapfile_t "$file" 2>/dev/null || true
    fi
    chcon -t swapfile_t "$file" || say "Could not label the swap file for SELinux, so it may not turn on at boot."
}

create() {
    size=${3:-}
    local keep=${4:-}
    case "$size" in
        '' | *[!0-9]*) die "The size has to be a number of MiB." ;;
    esac
    { [ "$size" -ge 64 ] && [ "$size" -le 1048576 ]; } || die "The size has to be between 64 MiB and 1 TiB."
    case "$keep" in
        keep | once) ;;
        *) die "Say keep or once after the size." ;;
    esac
    case "$fstype" in
        ext4 | xfs | btrfs) ;;
        *) die "$mount is $fstype. A swap file needs ext4, XFS or btrfs." ;;
    esac
    [ ! -L "$folder" ] || die "$folder is a link. Delete it and try again."
    if [ -d "$folder" ]; then
        [ "$(stat -c %u "$folder")" -eq 0 ] || die "$folder already exists and does not belong to root."
        say "Replacing the swap file from last time"
        delete_files || die "The old swap file is still in use. Close some programs and try again."
    fi

    local free
    free=$(LC_ALL=C df -Pk "$mount" | awk 'NR == 2 { print int($4 / 1024) }')
    # 1 GiB stays free, since a full drive breaks more than the game
    [ "$free" -ge $((size + 1024)) ] || die "$mount has $free MiB free, which is too little for $size MiB."

    # leaves nothing behind if any step below fails
    trap 'say "That did not work, so the swap file is being removed." >&2; delete_files || true' EXIT
    say "Making $file ($size MiB, $fstype)"
    if [ "$fstype" = btrfs ]; then
        make_file_btrfs
    else
        make_file_plain
    fi
    label_for_selinux
    say "Turning it on"
    swapon -- "$file"
    if [ "$keep" = keep ]; then
        say "Adding it to $fstab, so it comes back after a reboot"
        drop_from_fstab
        cp -p -- "$fstab" "$fstab.before_genesis"
        # a last line without a line break would swallow ours
        if [ -s "$fstab" ] && [ -n "$(tail -c 1 -- "$fstab")" ]; then
            printf '\n' >>"$fstab"
        fi
        # nofail: the system still boots if the drive is gone
        printf '%s none swap defaults,nofail 0 0\n' "$entry" >>"$fstab"
        reload_systemd
    fi
    trap - EXIT
    say "Done. Swap is on."
}

remove() {
    [ ! -L "$folder" ] || die "$folder is a link. Delete it yourself."
    delete_files || die "The swap file is still in use. Close some programs and try again."
    drop_from_fstab
    reload_systemd
    say "Done. The swap file is gone."
}

case "$action" in
    create) create "$@" ;;
    remove) remove ;;
    *) die "Say create or remove." ;;
esac
