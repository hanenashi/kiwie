#!/usr/bin/env bash
set -euo pipefail
umask 077

repo_dir=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd -P)
source "$repo_dir/config/chromium-baseline.env"

usage() {
    echo 'Usage: chromium-android.sh {source|host-deps|hooks|build|build-kiwie-label|build-kiwie-opule|build-kiwie-icon|status} WORKSPACE' >&2
    exit 2
}

[[ $# == 2 ]] || usage
stage=$1
workspace=$(realpath -m -- "$2")
case "$workspace/" in
    "$repo_dir/"*|*' '*) echo 'Use a workspace outside this repository without spaces.' >&2; exit 2 ;;
esac
[[ $EUID != 0 && $(uname -s) == Linux && $(uname -m) == x86_64 ]] || {
    echo 'Use a native x86-64 Linux worker and run as a regular user.' >&2
    exit 2
}

mkdir -p "$workspace/logs"
cd "$workspace"
src="$workspace/src"
out=out/KiwieBaseline
export PATH="$PATH:$workspace/depot_tools"
export DEPOT_TOOLS_UPDATE=0 DEPOT_TOOLS_METRICS=0 PYTHONUNBUFFERED=1
export NINJA_STATUS='[%f/%t, %es] '
jobs=${KIWIE_JOBS:-2}
[[ $jobs =~ ^[1-9][0-9]*$ ]] || usage

monitored() {
    python3 "$repo_dir/scripts/monitor.py" "$workspace" "$1" "${@:2}"
}

verify_source() {
    [[ $(git -C "$src" rev-parse HEAD) == "$CHROMIUM_REV" ]]
    if ! git -C "$src" diff --quiet HEAD --; then
        echo 'Tracked Chromium source changes detected. Preserve the checkout and investigate.' >&2
        exit 1
    fi
}

matches_patches() {
    # The patches touch distinct paths. Compare in patch order so that a later
    # patch can modify an earlier alphabetic path without changing this check.
    git -C "$src" diff --no-ext-diff --full-index --binary \
        -O<(sed -n 's|^diff --git a/\([^ ]*\) b/.*|\1|p' "$@") HEAD -- |
        cmp -s - <(cat -- "$@")
}

checkout() {
    local directory=$1 url=$2 revision=$3 ref=$4
    if [[ ! -d $directory/.git ]]; then
        git init -q "$directory"
    fi
    if ! git -C "$directory" remote get-url origin >/dev/null 2>&1; then
        git -C "$directory" remote add origin "$url"
    fi
    [[ $(git -C "$directory" remote get-url origin) == "$url" ]]
    if ! git -C "$directory" cat-file -e "$revision^{commit}" 2>/dev/null; then
        monitored "$directory-fetch" git -C "$directory" -c protocol.version=2 \
            -c http.lowSpeedLimit=512 -c http.lowSpeedTime=240 \
            fetch --depth=1 --no-tags origin "$ref"
    fi
    monitored "$directory-checkout" git -C "$directory" -c advice.detachedHead=false checkout --detach "$revision"
}

if [[ $stage == status ]]; then
    df -h "$workspace"
    free -h
    for status_file in "$workspace"/logs/*.status; do
        [[ -f $status_file ]] || continue
        printf '%s ' "${status_file##*/}"
        cat "$status_file"
    done
    exit 0
fi

exec 9>worker.lock
flock -n 9 || { echo 'This workspace already has an active stage.' >&2; exit 1; }

case "$stage" in
    source)
        checkout src https://chromium.googlesource.com/chromium/src.git \
            "$CHROMIUM_REV" "refs/tags/$CHROMIUM_TAG"
        verify_source
        checkout depot_tools https://chromium.googlesource.com/chromium/tools/depot_tools.git \
            "$DEPOT_TOOLS_REV" "$DEPOT_TOOLS_REV"
        expected_config=$(cat <<'GCLIENT'
solutions = [
    {
        "name": "src",
        "url": "https://chromium.googlesource.com/chromium/src.git",
        "managed": False,
        "custom_deps": {},
    },
]
target_os = ["android"]
GCLIENT
)
        if [[ ! -e .gclient ]]; then
            printf '%s\n' "$expected_config" > .gclient
        fi
        [[ $(<.gclient) == "$expected_config" ]]
        monitored sync gclient sync --no-history --nohooks --jobs "$jobs" --revision "src@$CHROMIUM_REV"
        verify_source
        ;;
    host-deps)
        verify_source
        cd "$src"
        # Use upstream's package list. The SDK/NDK come from gclient.
        build/install-build-deps.sh --no-prompt --no-chromeos-fonts
        ;;
    hooks)
        verify_source
        cd "$src"
        monitored hooks gclient runhooks
        ;;
    build|build-kiwie-label|build-kiwie-opule|build-kiwie-icon)
        if [[ $stage == build ]]; then
            verify_source
        else
            [[ $(git -C "$src" rev-parse HEAD) == "$CHROMIUM_REV" ]]
            [[ -s $src/$out/build.ninja ]]
            cmp -- "$repo_dir/config/android-arm64.gn" "$src/$out/args.gn"
            label_patch="$repo_dir/patches/0001-android-display-name-kiwie.patch"
            opule_patch="$repo_dir/patches/0002-android-bundle-opule-gallery-preview.patch"
            icon_patch="$repo_dir/patches/0003-android-kiwie-launcher-icon.patch"
            patches=("$label_patch")
            if git -C "$src" diff --quiet HEAD --; then
                git -C "$src" apply "$label_patch"
            fi
            if [[ $stage != build-kiwie-label ]]; then
                if matches_patches "${patches[@]}"; then
                    git -C "$src" apply "$opule_patch"
                    git -C "$src" add -N -- chrome/renderer/resources/kiwie_opule.{js,css}
                fi
                patches+=("$opule_patch")
            fi
            if [[ $stage == build-kiwie-icon ]]; then
                if matches_patches "${patches[@]}"; then
                    git -C "$src" apply "$icon_patch"
                    git -C "$src" add -N -- \
                        chrome/android/java/res_base/mipmap-{mdpi,hdpi,xhdpi,xxhdpi,xxxhdpi}/kiwie_launcher_foreground.png \
                        chrome/android/java/res_base/mipmap-nodpi/kiwie_launcher_monochrome.png \
                        chrome/android/java/res_base/values/kiwie_launcher_colors.xml
                fi
                patches+=("$icon_patch")
            fi
            matches_patches "${patches[@]}" || {
                echo 'Chromium source differs from the expected patches for this stage.' >&2
                exit 1
            }
        fi
        if [[ ! -s $workspace/depot_tools/python3_bin_reldir.txt ]]; then
            monitored bootstrap "$workspace/depot_tools/ensure_bootstrap"
        fi
        "$workspace/depot_tools/python-bin/python3" --version
        cd "$src"
        mkdir -p "$out"
        if [[ ! -e $out/args.gn ]]; then
            cp -- "$repo_dir/config/android-arm64.gn" "$out/args.gn"
        fi
        cmp -- "$repo_dir/config/android-arm64.gn" "$out/args.gn"
        if [[ $stage != build-kiwie-label ]]; then
            monitored gn gn gen "$out" --fail-on-unused-args
        fi
        monitored compile autoninja -C "$out" -j "$jobs" chrome_public_apk
        apk="$out/apks/ChromePublic.apk"
        stat -c '%s bytes %n' "$apk"
        sha256sum "$apk"
        python3 - "$apk" <<'PY'
import sys
from zipfile import ZipFile

with ZipFile(sys.argv[1]) as apk:
    abis = {name.split("/")[1] for name in apk.namelist() if name.startswith("lib/") and name.endswith(".so")}
if abis != {"arm64-v8a"}:
    sys.exit(f"Unexpected native ABIs: {sorted(abis)}")
print(f"Native ABI: {abis.pop()}")
PY
        ;;
    *) usage ;;
esac
