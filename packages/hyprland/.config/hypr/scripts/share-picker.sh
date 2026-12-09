#!/usr/bin/env bash
# Screen share picker for xdg-desktop-portal-hyprland (custom_picker_binary
# in xdph.conf). Chrome opens two portal sessions per share: one for the
# preview in its own "Choose what to share" dialog and one when you press
# Share, so the picker asked twice. This shows the picker once and answers
# the second request with the same choice if it comes within a minute.
# Each pick is used at most twice, so the next share asks again.
# The picker is share-picker.py (monitor thumbnails); if it fails to
# start, the stock hyprland-share-picker runs instead.

# Default: share the leftmost monitor without asking. To get the picker
# back, create ~/.local/state/share-picker-ask.
if [[ ! -e ${XDG_STATE_HOME:-$HOME/.local/state}/share-picker-ask ]]; then
  left=$(hyprctl monitors -j | jq -r '[.[] | select(.disabled | not)] | min_by(.x).name')
  if [[ -n $left && $left != null ]]; then
    echo "[SELECTION]/screen:$left"
    exit 0
  fi
fi

cache="${XDG_RUNTIME_DIR:-/tmp}/xdph-last-pick"
window=60

if [[ -f $cache ]] && (( $(date +%s) - $(stat -c %Y "$cache") < window )); then
  cat "$cache"
  rm -f "$cache"
  exit 0
fi
rm -f "$cache"

here=$(dirname "$(readlink -f "$0")")
out=$("$here/share-picker.py" "$@")
status=$?
if (( status != 0 )); then
  out=$(hyprland-share-picker "$@")
  status=$?
fi
[[ $out == *'[SELECTION]'* ]] && printf '%s\n' "$out" > "$cache"
printf '%s\n' "$out"
exit $status
