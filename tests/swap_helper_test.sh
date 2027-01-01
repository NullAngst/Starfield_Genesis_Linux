#!/usr/bin/env bash
# Runs the swap helper for real on small ext4, XFS and btrfs images. Needs root.
#
#   sudo bash tests/swap_helper_test.sh
#
# It turns on 128 MiB of swap for a moment and edits /etc/fstab, then puts both back.
set -euo pipefail
shopt -s inherit_errexit

missing=()
for tool in awk btrfs cmp cp dd findmnt grep losetup mkfs.btrfs mkfs.ext4 mkfs.xfs mktemp mount swapon truncate umount; do
    command -v "$tool" >/dev/null 2>&1 || missing+=("$tool")
done
[ "${#missing[@]}" -eq 0 ] || { printf 'missing: %s\n' "${missing[*]}" >&2; exit 1; }
[ "$(id -u)" -eq 0 ] || { printf 'This has to run as root.\n' >&2; exit 1; }

here=$(cd -- "$(dirname -- "$0")/.." && pwd)
helper=$here/genesis_linux/data/swap_helper.sh
work=$(mktemp -d "${TMPDIR:-/tmp}/genesis_swap_test.XXXXXX")
cp -p -- /etc/fstab "$work/fstab"
had_backup=no
[ -e /etc/fstab.before_genesis ] && had_backup=yes
mounted=()

clean_up() {
    local mount
    for mount in "${mounted[@]}"; do
        swapoff -- "$mount/genesis_swap/swapfile" 2>/dev/null || true
        umount -- "$mount" 2>/dev/null || true
    done
    cat -- "$work/fstab" >/etc/fstab
    [ "$had_backup" = yes ] || rm -f -- /etc/fstab.before_genesis
    rm -rf -- "${work:?}"
}
trap clean_up EXIT

fail() { printf 'FAILED: %s\n' "$*" >&2; exit 1; }
ok() { printf 'ok   %s\n' "$*"; }

swap_on() { swapon --show=NAME --noheadings | grep -Fx -- "$1" >/dev/null; }

# a space in the name, since labels like "Game SSD" end up in mount points
make_drive() {
    local type=$1 image=$work/$1.img
    mount_point="$work/$type drive"
    truncate -s 1600M "$image"
    "mkfs.$type" "$image" >/dev/null 2>&1
    mkdir -- "$mount_point"
    mount -o loop -- "$image" "$mount_point"
    mounted+=("$mount_point")
}

# fstab without a line break at the end, which a careless append would break
printf '# test\nLABEL=x /x ext4 defaults 0 0' >/etc/fstab
cp -- /etc/fstab "$work/before"

for type in ext4 xfs btrfs; do
    make_drive "$type"
    file=$mount_point/genesis_swap/swapfile

    bash "$helper" create "$mount_point" 128 keep >/dev/null
    swap_on "$file" || fail "$type: swap is not on"
    [ "$(stat -c %a "$file")" = 600 ] || fail "$type: the swap file is readable by others"
    [ "$(grep -c 'genesis_swap' /etc/fstab)" = 1 ] || fail "$type: fstab does not have one line for it"
    grep -F "${type}\\040drive/genesis_swap/swapfile none swap defaults,nofail 0 0" /etc/fstab >/dev/null ||
        fail "$type: the fstab line is wrong"
    grep -Fx 'LABEL=x /x ext4 defaults 0 0' /etc/fstab >/dev/null || fail "$type: another fstab line was damaged"
    ok "$type: made, turned on and added to fstab"

    # what happens at boot
    swapoff -- "$file"
    swapon -a
    swap_on "$file" || fail "$type: swapon -a does not accept the fstab line"
    ok "$type: comes back from fstab alone"

    if [ "$type" = btrfs ]; then
        btrfs subvolume snapshot "$mount_point" "$mount_point/snap" >/dev/null || fail "btrfs: snapshots are blocked"
        ok "btrfs: the drive can still be snapshotted"
    fi

    bash "$helper" create "$mount_point" 200 keep >/dev/null
    [ "$(grep -c 'genesis_swap' /etc/fstab)" = 1 ] || fail "$type: a second run added a second fstab line"
    ok "$type: a second run replaces the first"

    bash "$helper" remove "$mount_point" >/dev/null
    ! swap_on "$file" || fail "$type: still on after remove"
    [ ! -e "$mount_point/genesis_swap" ] || fail "$type: files left after remove"
    ! grep genesis_swap /etc/fstab >/dev/null || fail "$type: fstab line left after remove"
    ok "$type: removed without a trace"

    bash "$helper" create "$mount_point" 128 once >/dev/null
    ! grep genesis_swap /etc/fstab >/dev/null || fail "$type: once still wrote to fstab"
    bash "$helper" remove "$mount_point" >/dev/null
    ok "$type: once leaves fstab alone"

    ! bash "$helper" create "$mount_point" 1500 keep >/dev/null 2>&1 || fail "$type: filled the drive"
    [ ! -e "$mount_point/genesis_swap" ] || fail "$type: a refused size left files"
    ok "$type: refuses a size that does not fit"
done

# a step that fails halfway has to clean up after itself
mkdir -- "$work/bin"
cat >"$work/bin/swapon" <<'EOF'
#!/bin/sh
[ "$1" = --show=NAME ]
EOF
chmod +x "$work/bin/swapon"
! PATH="$work/bin:$PATH" bash "$helper" create "$work/ext4 drive" 128 keep >/dev/null 2>&1 || fail "hid a failure"
[ ! -e "$work/ext4 drive/genesis_swap" ] || fail "a failed run left the swap file behind"
! grep genesis_swap /etc/fstab >/dev/null || fail "a failed run wrote to fstab"
ok "a failure halfway leaves nothing behind"

! bash "$helper" create "$work" 128 keep >/dev/null 2>&1 || fail "accepted a folder that is not a mount"
! bash "$helper" create /dev/shm 128 keep >/dev/null 2>&1 || fail "accepted tmpfs"
! bash "$helper" create "$work/ext4 drive" '1;id' keep >/dev/null 2>&1 || fail "accepted a size that is not a number"
mkdir "$work/target"
ln -s "$work/target" "$work/ext4 drive/genesis_swap"
! bash "$helper" create "$work/ext4 drive" 128 keep >/dev/null 2>&1 || fail "followed a link"
ok "refuses anything that is not a real drive"

printf '\n' >>"$work/before"
cmp -s "$work/before" /etc/fstab || fail "fstab is not what it was"
ok "fstab is back to what it was"
