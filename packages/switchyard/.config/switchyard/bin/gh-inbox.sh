#!/usr/bin/env bash
# GitHub inbox probe (tasks.d/probes.toml): unread notifications on repos
# under the owners below. Each new or updated thread pops a desktop toast
# once; the probe stays down (red lamp) until every one is read on GitHub.
# Exit 0 is up; the last line is the reason.
set -uo pipefail

owners='["Lamproom","theoestudio","twinspear-games","Deep-Cuts","nathanielinman"]'
state="${XDG_STATE_HOME:-$HOME/.local/state}/switchyard/gh-inbox.seen"
mkdir -p "$(dirname "$state")"
touch "$state"

if ! rows=$(gh api notifications --jq ".[] | select(.repository.owner.login as \$o | $owners | index(\$o))
    | [.id, .updated_at, .subject.type, .repository.full_name, .reason,
       (.subject.url // \"\" | sub(\"api.github.com/repos\"; \"github.com\") | sub(\"/pulls/\"; \"/pull/\")),
       .subject.title] | @tsv" 2>&1); then
  echo "gh api notifications failed: ${rows##*$'\n'}"
  exit 2
fi

[ -z "$rows" ] && { echo "inbox empty"; : > "$state"; exit 0; }

seen_now=()
while IFS=$'\t' read -r id updated type repo reason url title; do
  key="$id $updated"
  seen_now+=("$key")
  grep -qxF "$key" "$state" && continue
  urgency=normal
  case "$type" in RepositoryAdvisory|SecurityAdvisory|RepositoryVulnerabilityAlert) urgency=critical ;; esac
  [ -z "$url" ] && url="https://github.com/notifications"
  notify-send -u "$urgency" -a GitHub "$repo: $type ($reason)" "$title
$url" || true
done <<< "$rows"
printf '%s\n' "${seen_now[@]}" > "$state"

n=$(wc -l <<< "$rows")
echo "$n unread: $(cut -f4,3 <<< "$rows" | awk -F'\t' '{print $2" "$1}' | sort | uniq -c | sed 's/^ *//' | paste -sd, -)"
exit 1
