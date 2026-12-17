#!/usr/bin/env bash
# Switchyard's hooks.on_finish (config.toml). A run nobody started by hand
# (a schedule, a one-off --at, a watched timer) that failed opens one alarm
# task in Waybill's ops project: high priority, tagged alarm, so the Waybill
# lamp turns red. Later failures of the same job update that task's note
# (a count and the latest log) and add a visit only when the error changes.
# The next green run of the job, by hand or not, closes it.
#
# The same moments go to Discord's #alerts through rime's batcher (its /yard
# route, which takes this machine's address in place of a token, so this
# hook holds no secret): a new alarm, a failure that changed, and the green
# run that closes it. Discord tells Nate; Waybill keeps it from being
# forgotten. While rime is down the same line goes straight to Discord
# through this desktop's own webhook ("Frosty", broker's public
# DISCORD_FROSTY_WEBHOOK; until that is stored, the file plos-drift used).
# A post that fails is logged and changes nothing else.
#
# Nothing here calls an agent. An agent sees the task when Nate starts one,
# and may refile it under the right project.
#
# Switchyard passes YARD_TASK, YARD_LABEL, YARD_OUTCOME (ok|failed),
# YARD_TRIGGER (manual|schedule|timer), YARD_MESSAGE, YARD_ERROR, YARD_LOG,
# YARD_ENDED. Its output lands in ~/.local/state/switchyard/hooks.log.
set -uo pipefail

WAYBILL="${WAYBILL:-$HOME/.local/bin/waybill}"
BATCHER="${YARD_BATCHER:-http://192.168.1.51:30199/yard}"
ref="yard:$YARD_TASK"

# Posts one line straight to Discord through this desktop's own webhook,
# for when the batcher cannot be reached. The URL stays inside broker's
# child (or is read from the old file), never in this script's output.
direct() {
  local line
  line="$(python3 -I -c '
import json, os, socket
e = os.environ
ok = e.get("YARD_OUTCOME") == "ok"
what = "green again" if ok else "failed: " + (e.get("YARD_ERROR") or e.get("YARD_MESSAGE") or "no error line")
text = "%s **%s** (`%s` on %s, %s run) %s\n-# rime unreachable, so not batched" % (
    "\u2705" if ok else "\u274c", e.get("YARD_LABEL", ""), e.get("YARD_TASK", ""),
    socket.gethostname(), e.get("YARD_TRIGGER", ""), what.splitlines()[0][:300])
print(json.dumps({"username": "Frosty", "content": text}))')" || return 1
  if broker ls --json 2>/dev/null | grep -q '"name": *"DISCORD_FROSTY_WEBHOOK"'; then
    LINE=$line broker exec DISCORD_FROSTY_WEBHOOK -- sh -c \
      'curl -fsS -m 10 -H "Content-Type: application/json" -d "$LINE" "$DISCORD_FROSTY_WEBHOOK" >/dev/null'
  elif [[ -r $HOME/.config/plos-db/discord-webhook ]]; then
    curl -fsS -m 10 -H 'Content-Type: application/json' -d "$line" "$(tr -d '\r\n' <"$HOME/.config/plos-db/discord-webhook")" >/dev/null
  else
    return 1
  fi
}

# Tells #alerts, through the batcher, which folds bursts into one message;
# straight to Discord when the batcher does not answer.
discord() {
  [[ $BATCHER == off ]] && return 0
  local body
  body="$(python3 -I -c '
import json, os, socket
e = os.environ
print(json.dumps({"machine": socket.gethostname(), "task": e.get("YARD_TASK", ""),
    "label": e.get("YARD_LABEL", ""), "outcome": e.get("YARD_OUTCOME", ""),
    "trigger": e.get("YARD_TRIGGER", ""), "message": e.get("YARD_MESSAGE", ""),
    "error": e.get("YARD_ERROR", ""), "at": e.get("YARD_ENDED", "")}))')" &&
    curl -fsS -m 10 -H 'Content-Type: application/json' -d "$body" "$BATCHER" >/dev/null && return 0
  echo "warning: could not reach the Discord batcher at $BATCHER; posting directly" >&2
  direct || echo "warning: could not post to Discord directly either" >&2
}

# The open alarm for this job, found by its ref.
open_task() {
  "$WAYBILL" find --project ops --json "$ref" |
    python3 -I -c '
import json, sys
for t in json.load(sys.stdin):
    if "ref" in t.get("matched", []) and t.get("status") != "done":
        print(t["uuid"][:8]); break'
}

when() { date -d "@${1%.*}" '+%a %b %-d %H:%M'; }

if ! id="$(open_task)"; then
  echo "error: waybill find failed" >&2
  # Discord hears of a failure even when Waybill can't.
  [[ $YARD_OUTCOME == failed && $YARD_TRIGGER != manual ]] && discord
  exit 1
fi

if [[ $YARD_OUTCOME == ok ]]; then
  [[ -z $id ]] && exit 0
  discord
  "$WAYBILL" done "$id" "green again $(when "$YARD_ENDED") ($YARD_TRIGGER run)"
  exit
fi

# A failure you started by hand is one you are already looking at.
[[ $YARD_TRIGGER == manual ]] && exit 0

now="$(when "$YARD_ENDED")"
error="${YARD_ERROR:-$YARD_MESSAGE}"
error="${error%%$'\n'*}"

count=1
first="$now"
last_error=""
if [[ -n $id ]]; then
  # `waybill note ID` prints the title, then "  note  <path>".
  note="$("$WAYBILL" note "$id" | sed -n 's/^ *note  *//p' | head -1)"
  if [[ -f $note ]]; then
    count=$(( $(sed -n 's/^Failed \([0-9]*\) times\{0,1\} since .*/\1/p' "$note" | head -1) + 1 ))
    first="$(sed -n 's/^Failed [0-9]* times\{0,1\} since \(.*\)\.$/\1/p' "$note" | head -1)"
    last_error="$(sed -n 's/^    //p' "$note" | head -1)"
  fi
  [[ -z $first ]] && first="$now"
fi

file="$(mktemp)"
trap 'rm -f "$file"' EXIT
{
  echo "Switchyard's \`$YARD_LABEL\` (\`$YARD_TASK\`) is failing."
  echo
  echo "Failed $count time$( ((count == 1)) || echo s) since $first."
  echo
  echo "Last failure: $now, ${YARD_MESSAGE:-failed}:"
  echo
  echo "    ${error:-no error line found}"
  echo
  echo "- Log: \`$YARD_LOG\`"
  echo "- History: \`yard history $YARD_TASK\`"
  echo "- Run it again: \`yard run $YARD_TASK\` (a green run closes this task)"
  echo
  echo "Filed by Switchyard's on-finish hook. If the cause belongs to a project,"
  echo "refile it there and keep the alarm tag until it is fixed."
} >"$file"

if [[ -z $id || $error != "$last_error" ]]; then
  discord
fi

if [[ -z $id ]]; then
  title="Fix $YARD_LABEL"
  "$WAYBILL" add --project ops --priority H --tag alarm --ref "$ref" --note-file "$file" -- "${title:0:50}"
else
  "$WAYBILL" note "$id" --set-file "$file"
  if [[ $error != "$last_error" ]]; then
    "$WAYBILL" visit "$id" "failing differently at $now: $error"
  fi
fi
