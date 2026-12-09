#!/usr/bin/env bash
# Screen share picker for xdg-desktop-portal-hyprland (custom_picker_binary
# in xdph.conf). Chrome opens two portal sessions per share: one for the
# preview in its own "Choose what to share" dialog and one when you press
# Share, so the stock picker asked twice. This shows the stock picker once
# and answers the second request with the same choice if it comes within
# a minute. Each pick is used at most twice, so the next share asks again.

cache="${XDG_RUNTIME_DIR:-/tmp}/xdph-last-pick"
window=60

if [[ -f $cache ]] && (( $(date +%s) - $(stat -c %Y "$cache") < window )); then
  cat "$cache"
  rm -f "$cache"
  exit 0
fi
rm -f "$cache"

out=$(hyprland-share-picker "$@")
status=$?
[[ $out == *'[SELECTION]'* ]] && printf '%s\n' "$out" > "$cache"
printf '%s\n' "$out"
exit $status
