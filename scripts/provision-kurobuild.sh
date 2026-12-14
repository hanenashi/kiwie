#!/usr/bin/env bash
# Run interactively with sudo after Beechan has proved fresh SSH key login.
set -euo pipefail

if [[ ${EUID} != 0 || $(hostname -s) != kurobuild ]]; then
    echo 'Run with sudo on Kurobuild only.' >&2
    exit 1
fi
source /etc/os-release
[[ $ID == ubuntu && $VERSION_ID == 24.04 ]] || exit 1

export DEBIAN_FRONTEND=noninteractive NEEDRESTART_MODE=l
apt-get update
apt-get -y --no-remove dist-upgrade
apt-get install -y ca-certificates curl dmidecode git gperf intel-microcode \
    lm-sensors pkgconf python3 smartmontools sysstat tmux

# Keep the installer swap and supplement it to at least 16 GiB.
swap_file=/swap.kiwie
target_bytes=$((16 * 1024**3))
active_bytes=$(swapon --show --bytes --noheadings --output SIZE | awk '{sum += $1} END {printf "%.0f\n", sum}')
if ((active_bytes < target_bytes)); then
    if [[ ! -e $swap_file ]]; then
        available_bytes=$(df -B1 --output=avail / | tail -n 1)
        needed_mib=$(((target_bytes - active_bytes + 1048575) / 1048576))
        ((available_bytes >= needed_mib * 1048576 + 150 * 1024**3))
        install -m 0600 /dev/null "$swap_file"
        if ! fallocate -l "${needed_mib}M" "$swap_file" ||
           ! mkswap "$swap_file" ||
           ! swapon "$swap_file"; then
            rm -f "$swap_file"
            exit 1
        fi
    elif ! swapon --show --noheadings --output NAME | grep -Fxq "$swap_file"; then
        swapon "$swap_file"
    fi
fi
if [[ -e $swap_file ]]; then
    grep -qE '^/swap\.kiwie[[:space:]]' /etc/fstab ||
        printf '%s none swap sw 0 0\n' "$swap_file" >> /etc/fstab
fi
swapon --show
systemctl mask sleep.target suspend.target hibernate.target hybrid-sleep.target

tmp_dir=$(mktemp -d)
trap 'rm -rf "$tmp_dir"' EXIT
curl -fSsL --retry 3 https://pkgs.tailscale.com/stable/ubuntu/noble.noarmor.gpg \
    -o "$tmp_dir/tailscale.gpg"
curl -fSsL --retry 3 https://pkgs.tailscale.com/stable/ubuntu/noble.tailscale-keyring.list \
    -o "$tmp_dir/tailscale.list"
install -m 0644 "$tmp_dir/tailscale.gpg" /usr/share/keyrings/tailscale-archive-keyring.gpg
install -m 0644 "$tmp_dir/tailscale.list" /etc/apt/sources.list.d/tailscale.list
apt-get update
apt-get install -y tailscale
systemctl enable --now tailscaled

# Keep the original SSH configuration intact and verify effective settings.
dropin=/etc/ssh/sshd_config.d/00-kiwie-key-only.conf
printf '%s\n' 'PubkeyAuthentication yes' 'PasswordAuthentication no' \
    'KbdInteractiveAuthentication no' 'PermitRootLogin no' > "$tmp_dir/sshd"
if [[ -e $dropin ]]; then
    cmp "$tmp_dir/sshd" "$dropin"
    touch "$tmp_dir/retained-dropin"
else
    install -m 0644 "$tmp_dir/sshd" "$dropin"
fi
if ! sshd -t || ! sshd -T | awk '
    $0 == "pubkeyauthentication yes" { key = 1 }
    $0 == "passwordauthentication no" { password = 1 }
    $0 == "kbdinteractiveauthentication no" { keyboard = 1 }
    $0 == "permitrootlogin no" { root = 1 }
    END { exit !(key && password && keyboard && root) }
'; then
    echo "Check SSH configuration from the existing session before reloading." >&2
    if [[ ! -e "$tmp_dir/retained-dropin" ]]; then
        rm -f "$dropin"
    fi
    exit 1
fi
systemctl reload ssh
echo 'Verify fresh key login from Beechan before rebooting.'
echo 'Enroll from an owner-controlled terminal using sudo tailscale up --hostname=kurobuild --accept-dns=false.'
