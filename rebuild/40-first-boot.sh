#!/usr/bin/env bash
# Phase 4: after the only reboot, as the user in a kitty terminal inside
# Hyprland (not inside T3 Code: the restore replaces T3's state).
#
#   bash ~/Sites/dot-files/rebuild/40-first-boot.sh
#
# Finishes what needs a running session (user services, D-Bus bits), then
# restores from the restic repository home-backup.sh writes nightly: secrets
# (one YubiKey touch), ~/Sites, then the rest of home with Claude and T3
# history. Rerun after a critical stop; finished steps are skipped.
set -uo pipefail

HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
SRC="$(dirname "$HERE")"
# shellcheck source=lib.sh
source "$HERE/lib.sh"
# shellcheck source=config.sh
source "$HERE/config.sh"

export RESTIC_REPOSITORY="$RESTORE_REPO"
# A runtime directory is memory, private, and gone at logout.
RUN="${XDG_RUNTIME_DIR:?run this inside the desktop session}/rebuild-restore"
export RESTIC_PASSWORD_FILE="$RUN/password"

# The backup's password, decrypted with one touch and checked against the hash
# in config.sh, so a repository someone else put on the share is refused.
restic_password() {
    [[ -s "$RESTIC_PASSWORD_FILE" ]] && return 0
    install -d -m 700 "$RUN"
    echo "Plug in the YubiKey; touch it when it blinks."
    age-plugin-yubikey --identity > "$RUN/yk-identity.txt"
    age -d -i "$RUN/yk-identity.txt" -o "$RUN/password.new" "$RESTORE_REPO.password.age"
    if [[ "$(sha256sum < "$RUN/password.new" | cut -d' ' -f1)" != "$RESTORE_PASSWORD_SHA256" ]]; then
        echo "The password in $RESTORE_REPO.password.age is not the one config.sh pins. Someone replaced the backup; nothing was restored."
        return 1
    fi
    mv "$RUN/password.new" "$RESTIC_PASSWORD_FILE"
}

# The snapshot this rebuild restores, picked once by restore_ready and kept in
# a file. Picking "latest" again later could find a backup made of this
# machine half-restored.
snapshot() {
    local id
    id="$(cat "$RB_DIR/restore-snapshot" 2>/dev/null)"
    [[ -n "$id" ]] || { echo "no snapshot was picked; rerun with REBUILD_REDO=restore_ready" >&2; return 1; }
    printf '%s' "$id"
}

# restore <subdirectory of home, or ''> <target> <restic restore args...>:
# patterns are relative to that subdirectory. (Restoring at / would try to set
# the owner and times of /home itself, which only root may.) Always the default
# --overwrite: restic makes each file full size before filling it in, so a run
# that was cut short leaves files of the right size with the wrong contents,
# and every other mode would skip those on the next try.
restore() {
    local sub="$1" target="$2" id
    shift 2
    restic_password
    id="$(snapshot)"
    restic restore "$id:$HOME${sub:+/$sub}" --target "$target" "$@"
}

do_session() {
    [[ $EUID -ne 0 ]] || { echo "run as $RB_USER, not root"; return 1; }
    systemctl --user is-system-running &>/dev/null || systemctl --user status >/dev/null \
        || { echo "no user systemd manager; run this from a terminal inside Hyprland"; return 1; }
}

do_user_units() {
    systemctl --user daemon-reload
    command -v elephant >/dev/null && elephant service enable
    systemctl --user enable --now waybar.service
    systemctl --user enable headset-autoswitch.service
    systemctl --user enable workspace-mute.service tray-activate.service
    systemctl --user enable --now swaync-popup-watchdog.timer broker-cert-renew.timer
}

do_system_files() {
    # Picks up what the chroot deferred (openvpn3 DNS needs D-Bus).
    "$SRC/install.sh" -y -s
}

do_theme() {
    gsettings set org.gnome.desktop.interface color-scheme 'prefer-dark'
    gsettings set org.gnome.desktop.interface gtk-theme 'Nordic'
    gsettings set org.gnome.desktop.interface font-name 'PragmataPro 11'
    gsettings set org.gnome.desktop.interface icon-theme 'Adwaita'
}

do_snapshot_menu() {
    sudo limine-snapper-sync
}

# ---- restore

do_restore_ready() {
    local age id
    command -v restic >/dev/null || { echo "restic is not installed"; return 1; }
    timeout 45 ls "$RESTORE_MOUNT" >/dev/null 2>&1 || true
    if [[ ! -e "$RESTORE_REPO/config" || ! -s "$RESTORE_REPO.password.age" ]]; then
        echo "no backup at $RESTORE_REPO (Rime not mounted?). Set RESTORE_REPO, or REBUILD_RESTORE=0 to skip the restore."
        return 1
    fi
    if pgrep -f '[t]3code' >/dev/null; then
        echo "T3 Code is running. Quit it (the restore replaces its state) and run this from kitty."
        return 1
    fi
    restic_password
    # Newest of those that looked whole when they were made.
    id="${RESTORE_SNAPSHOT:-$(restic snapshots --tag nightly --json | jq -r 'max_by(.time) | .id // empty')}"
    [[ -n "$id" ]] || { echo "the repository has no nightly snapshot"; return 1; }
    restic snapshots "$id"
    age=$(( ($(date +%s) - $(date -d "$(restic snapshots --json "$id" | jq -r '.[0].time')" +%s)) / 86400 ))
    if (( age > 3 )); then
        followup "Restored from a backup $age days old; anything since then is not in it. If newer ones should exist, someone may have deleted them from the share."
    fi
    # Everything the next steps rely on is really in there.
    local p missing=()
    for p in "${CANARIES[@]}" .local/state/home-backup/sqlite/.t3; do
        [[ -n "$(restic ls -q "$id" "$HOME/$p")" ]] || missing+=("$p")
    done
    (( ${#missing[@]} == 0 )) || { echo "missing from that backup: ${missing[*]}. Pick another with RESTORE_SNAPSHOT=<id>."; return 1; }
    printf '%s' "$id" > "$RB_DIR/restore-snapshot"
}

do_secrets() {
    local args=() p
    for p in .ssh .gnupg .git-credentials .gitconfig .aws .kube .docker .cloudflared .npmrc .pki .atuin \
             .config/broker .config/gcloud .config/glab-cli .config/gh .config/plos-auth \
             .local/share/broker .local/share/keyrings .local/share/lego .local/state/broker; do
        args+=(--include "/$p")
    done
    restore '' "$HOME" "${args[@]}"
    install -Dm600 "$RESTIC_PASSWORD_FILE" "$HOME/.config/home-backup/password"
    chmod 700 "$HOME/.ssh" "$HOME/.gnupg" "$HOME/.config/home-backup"
    chmod 600 "$HOME/.ssh/id_ed25519" "$HOME/.git-credentials"
}

do_sites() {
    # Whole top-level folders that the data disk does not have, through a
    # staging folder on the same disk. Never into a folder that exists: that
    # would bring back old refs over newer packed ones, and deleted files with
    # them. dot-files was cloned fresh by phase 1.
    local id stage args=() p name have=()
    restic_password
    id="$(snapshot)"
    stage="$HOME/Sites/.restore-${id:0:8}"
    while IFS= read -r p; do
        name="${p##*/}"
        if [[ -e "$HOME/Sites/$name" || -L "$HOME/Sites/$name" ]]; then
            have+=("$name")
        else
            args+=(--include "/$(sed 's/[][*?\\]/\\&/g' <<<"$name")")
        fi
    done < <(restic ls -q "$id" "$HOME/Sites" | awk -v d="$HOME/Sites/" 'index($0, d) == 1 && index(substr($0, length(d) + 1), "/") == 0')
    (( ${#args[@]} + ${#have[@]} )) || { echo "the backup lists nothing in ~/Sites"; return 1; }
    echo "already here, left alone: ${have[*]:-nothing}"
    (( ${#args[@]} )) || return 0
    mkdir -p "$stage"
    restore Sites "$stage" "${args[@]}"
    # Only now that all of it is whole. A rename, so there is no half-moved.
    for p in "$stage"/* "$stage"/.[!.]*; do
        [[ -e "$p" || -L "$p" ]] || continue
        mv -n -- "$p" "$HOME/Sites/"
    done
    rmdir "$stage" || followup "\`$stage\` is not empty: something in it already existed in ~/Sites. Compare by hand."
    (( ${#have[@]} < 2 )) || followup "These were on the data disk and were not touched; pull or compare with the backup if they look old: ${have[*]}"
}

do_git_access() {
    # GitLab goes through `glab auth git-credential`, and a restored glab token
    # can sit in a GNOME keyring still locked with the old machine's password.
    local url
    # A private repo: the public ones answer without any credentials.
    GIT_TERMINAL_PROMPT=0 timeout 30 git -C "$HOME/Sites/tasks" ls-remote -q origin HEAD >/dev/null
    url=$(grep -hoE 'https://gitlab\.com/[^[:space:]]+' "$HOME"/Sites/*/.git/config | head -1 || true)
    if [[ -n "$url" ]] && ! GIT_TERMINAL_PROMPT=0 timeout 30 git ls-remote -q "$url" HEAD >/dev/null; then
        followup "GitLab access fails for $url. Unlock the restored keyring in Seahorse (or blank its password), or run \`glab auth login\`."
    fi
}

do_home() {
    # Everything else. .claude.json is merged after, so the new sign-in
    # survives; the stowed links in the backup are the same links as here.
    local cur="$RB_DIR/claude.json.current"
    if [[ -s "$HOME/.claude.json" ]]; then cp "$HOME/.claude.json" "$cur"; fi
    restore '' "$HOME" --exclude "/Sites" --exclude "/.claude/.credentials.json" --exclude "/.local/bin/claude" --exclude "/.config/home-backup"
    if [[ -s "$cur" ]]; then
        # The backup's projects, MCP servers and settings; this machine's account fields.
        jq -s '.[0] * (.[1] | {oauthAccount, userID} | with_entries(select(.value != null)))' \
            "$HOME/.claude.json" "$cur" > "$HOME/.claude.json.new"
        mv "$HOME/.claude.json.new" "$HOME/.claude.json"
    fi
    systemctl --user daemon-reload
}

do_databases() {
    # The consistent copies. sqlite's own restore also settles any WAL that a
    # first start left behind.
    local from="$HOME/.local/state/home-backup/sqlite" f
    while IFS= read -r f; do
        # ~/Sites has its own, newer on a kept disk.
        [[ "$f" == ./Sites/* && -s "$HOME/$f" ]] && sqlite3 "$HOME/$f" 'pragma quick_check' | grep -qx ok && continue
        mkdir -p "$(dirname "$HOME/$f")"
        sqlite3 "$HOME/$f" ".restore '$from/$f'"
    done < <(cd "$from" && find . -type f \( -name '*.sqlite' -o -name '*.db' -o -name '*.sqlite3' \))
    ln -sfn "$HOME/Sites/tasks/skills/tasks" "$HOME/.claude/skills/tasks"
    "$SRC/scripts/sync-agent-skills.sh"
}

do_broker() {
    command -v broker >/dev/null && return 0
    local p="$HOME/Sites/credential-broker/packaging/aur/credential-broker-bin"
    (cd "$p" && makepkg -si --noconfirm)
    broker ls >/dev/null
}

# The apps behind the bar. Their binaries and units come back with ~/.local
# and ~/.config; each app's own doctor says whether it works, and the ones that
# don't are built from their suite.toml.
do_suite() {
    local f dir name lines bad=()
    export PATH="$HOME/.local/bin:$HOME/.cargo/bin:$PATH"
    systemctl --user daemon-reload
    for f in "$HOME"/Sites/*/docs/assets/suite.toml; do
        [[ -e "$f" ]] || { echo "no suite apps in ~/Sites"; return 1; }
        dir="${f%/docs/assets/suite.toml}"
        name="$(basename "$dir")"
        if suite_check "$f"; then echo "ok $name"; continue; fi
        echo "--- building $name"
        lines="$(suite_lines "$f" install | grep -vE '^(git clone|cd ~/Sites/dot-files|broker set)' \
            | sed 's/pacman -S --needed/pacman -S --needed --noconfirm/')"
        (cd "$dir" && bash -e -c "$lines" < /dev/null) || true
        suite_check "$f" || bad+=("$name")
    done
    (( ${#bad[@]} == 0 )) || followup "Suite apps whose doctor still fails: ${bad[*]}. Run each \`<app> doctor\`; the install lines are in \`~/Sites/<app>/docs/assets/suite.toml\`."
}

suite_lines() {
    python3 -c 'import sys, tomllib; print("\n".join(tomllib.load(open(sys.argv[1], "rb")).get(sys.argv[2], [])))' "$1" "$2"
}

suite_check() {
    local line
    while IFS= read -r line; do
        [[ -z "$line" ]] || timeout 60 bash -c "$line" >/dev/null 2>&1 < /dev/null || return 1
    done < <(suite_lines "$1" check)
}

# The nightly backups, the syncs and the drift checks are Switchyard tasks, so
# a machine without Switchyard has no backup and nothing that says so.
do_switchyard() {
    export PATH="$HOME/.local/bin:$PATH"
    local t list
    systemctl --user enable --now switchyard.service
    sleep 3
    yard reload
    list="$(yard ls --json)"
    for t in sites-nightly-backup home-backup git-tasks-auto-update git-notes-auto-update pkglist-refresh links-drift; do
        grep -q "\"$t\"" <<<"$list" || { echo "Switchyard does not list $t"; return 1; }
    done
}

# ---------------------------------------------------------------- main

# Sourced by tests/rebuild-restore.sh for the functions above.
[[ "${BASH_SOURCE[0]}" == "$0" ]] || return 0

rb_init first-boot "$RB_LOG_DIR"
step critical session "Running as $RB_USER inside the desktop session" do_session
step minor user_units "Enable waybar, elephant and the desktop helpers" do_user_units
step minor system_files "install.sh -y -s (deferred bits)" do_system_files
step minor theme "GTK theme and dark mode" do_theme
step minor snapshot_menu "First limine-snapper-sync run" do_snapshot_menu

# REBUILD_RESTORE=0 for a machine with no backup to restore.
if [[ "${REBUILD_RESTORE:-1}" == 1 ]]; then
    step critical restore_ready "Backup present and ours, T3 closed, YubiKey present" do_restore_ready
    step critical secrets "Restore credentials" do_secrets
    step critical sites "Restore ~/Sites" do_sites
    step critical git_access "GitHub and GitLab reachable with the restored credentials" do_git_access
    step critical home "Restore the rest of home" do_home
    step minor databases "Restore T3 and atuin databases" do_databases
    step minor broker "Build and check broker" do_broker
fi
step minor suite "The apps behind the bar" do_suite
step critical switchyard "Switchyard is running the backups" do_switchyard

rb_summary
cat <<EOF

Next: open T3 Code (or restart claude) so it loads the restored history, then ask:
  "Work through $RB_FOLLOWUPS"
Sign in to Claude with \`claude auth login\` if it asks; in Hyprland that is a
browser click, no code to type.
EOF
