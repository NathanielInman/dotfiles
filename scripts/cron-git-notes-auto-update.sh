#!/usr/bin/env bash
# The Switchyard task git-notes-auto-update. See git-sync.sh.
exec "$(dirname "${BASH_SOURCE[0]}")/git-sync.sh" "$HOME/Sites/notes"
