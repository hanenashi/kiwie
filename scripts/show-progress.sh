#!/usr/bin/env bash
set -euo pipefail

configure_only=false
if [[ ${1:-} == --configure ]]; then
    configure_only=true
    shift
fi
if [[ $# != 1 ]]; then
    echo 'Usage: show-progress.sh [--configure] CHROMIUM_WORKSPACE' >&2
    exit 2
fi

workspace=$(realpath -- "$1")
script_dir=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd -P)
viewer=$(command -v python3)
session=kiwie-progress
unset TMUX
tmux_view=(tmux -L "$session")
if ! "${tmux_view[@]}" has-session -t "=$session" 2>/dev/null; then
    "${tmux_view[@]}" -f /dev/null new-session -d -s "$session" -n Progress \
        "$viewer" "$script_dir/progress-display.py" logs "$workspace"
    "${tmux_view[@]}" set-option -g mouse on
    "${tmux_view[@]}" set-option -g history-limit 20000
    "${tmux_view[@]}" set-option -g status off
    "${tmux_view[@]}" bind-key -T root PageUp copy-mode -u
    "${tmux_view[@]}" split-window -v -b -l 17 -t "$session:0.0" \
        "$viewer" "$script_dir/progress-display.py" dashboard "$workspace"
    "${tmux_view[@]}" select-pane -t "$session:0.1"
    "${tmux_view[@]}" set-hook -g client-attached "resize-pane -t $session:0.0 -y 17"
fi
if [[ $(hostname -s) == kurobuild ]]; then
    printf -v shutdown_window 'new-window -n Shutdown %q %q %q' \
        "$viewer" "$script_dir/shutdown-worker.py" "$workspace"
    "${tmux_view[@]}" bind-key -T prefix S confirm-before \
        -p 'Power off Kurobuild after the build is safe? (y/N)' "$shutdown_window"
fi
if "$configure_only"; then
    exit 0
fi
exec "${tmux_view[@]}" attach-session -t "=$session"
