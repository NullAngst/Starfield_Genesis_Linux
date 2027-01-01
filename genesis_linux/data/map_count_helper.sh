#!/usr/bin/env bash
# Raises vm.max_map_count, now and after every boot. Runs as root.
#
#   map_count_helper.sh VALUE
#
# To undo it, delete /etc/sysctl.d/90-starfield-genesis.conf and reboot.
set -euo pipefail
shopt -s inherit_errexit

die() {
    printf '%s\n' "$*" >&2
    exit 1
}

command -v sysctl >/dev/null 2>&1 || die "The sysctl command is missing."
[ "$(id -u)" -eq 0 ] || die "This has to run as root."
value=${1:-}
case "$value" in
    '' | *[!0-9]*) die "The value has to be a number." ;;
esac

mkdir -p /etc/sysctl.d
printf '# Written by Starfield Genesis Linux. Some Proton games crash below this.\nvm.max_map_count = %s\n' \
    "$value" >/etc/sysctl.d/90-starfield-genesis.conf
sysctl -w "vm.max_map_count=$value"
