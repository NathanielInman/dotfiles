#!/bin/bash
# One half of an app's lamp, so a quiet lamp can wait in the desk drawer and
# step out into the bar when it has something to say. waybar can't move a
# module between groups, so each such lamp is two modules: the one in the
# drawer runs this with "quiet", its "#lit" twin in the bar with "lit", and
# each prints an empty line (waybar hides the module) while the other shows.
#
#   lamp.sh quiet|lit CLASS[,CLASS...] COMMAND...
#
# The classes are the ones that count as quiet. Any other class shows in the
# bar, so a state this list has never heard of is seen, not hidden. So does a
# quiet lamp with words beside its glyph: Layover counts down the last five
# minutes before the saver.

want=$1 quiet=$2
shift 2

# No `exec`: when the command ends, so does this, and waybar's
# restart-interval starts both again.
"$@" | jq --unbuffered -c --arg want "$want" --arg quiet "$quiet" '
  ($quiet | split(",")) as $q
  | (.class // [] | if type == "array" then . else split(" ") end) as $c
  | (any($c[]; IN($q[])) and (.text // "" | test("[[:alnum:]]") | not)) as $hush
  | if $hush == ($want == "quiet") then . else {text: "", tooltip: ""} end'
