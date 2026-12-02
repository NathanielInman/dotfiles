#!/usr/bin/env bash
# The Switchyard task git-tasks-auto-update. See git-sync.sh.
exec "$(dirname "${BASH_SOURCE[0]}")/git-sync.sh" "$HOME/Sites/tasks"
