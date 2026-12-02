#!/bin/bash

# Auto-start Hyprland on tty1 login
if [ -z "$DISPLAY" ] && [ -z "$WAYLAND_DISPLAY" ] && [ "$(tty)" = "/dev/tty1" ] &&
  command -v hypr-launch >/dev/null; then # from ./install.sh -s; without it, stay at a prompt
  # Not exec: if Hyprland can't start, autologin would loop. A clean exit still
  # logs out, and autologin starts it again.
  hypr-launch && exit
  echo "Hyprland ended with an error; type hypr-launch to try again."
fi

# User configuration
export PATH=/usr/local/bin:$HOME/.local/bin:$HOME/bin:/usr/local/sbin:$HOME/n/bin:$PATH
export PATH=$HOME/.npm-global/bin:$PATH # global node/npm bin
export PATH=$HOME/.cargo/bin:$PATH # rust bin
export PATH=$HOME/.pyenv/bin:$PATH # python
export PNPM_HOME=$HOME/.local/share/pnpm
export PATH=$PNPM_HOME/bin:$PATH # pnpm 11 links global bins into $PNPM_HOME/bin
export LANG=en_US.UTF-8
export ZSH=$HOME/.oh-my-zsh
export EDITOR=/usr/bin/neovide
export SPLIT='v' # split terminal vertically

# Variable declaration used by oh-my-zsh
HIST_STAMPS="dd.mm.yyyy"
plugins=(git history zsh-syntax-highlighting zsh-autosuggestions fzf)

# Start by inheriting default os oh-my-zsh (git aliases, etc)
[ -f "$ZSH/oh-my-zsh.sh" ] && source "$ZSH/oh-my-zsh.sh"

# My aliases. The ones that replace a standard tool only when theirs is here.
have() { command -v "$1" >/dev/null; }
have nvim && alias vim='nvim' # old habits die hard
have nvim && alias vi='nvim' # older habits die even harder
alias p='pnpm' # pnpm is so difficult for the fingers
alias yay='paru' # paru is rust, yay is go. alias due to muscle memory
alias yeet='paru -Rcs' # always forget remove flags
alias ssh='TERM=xterm-color ssh' # some terminals need this set explicitly
alias icat='chafa'
alias gbclean=$'git branch --merged master | grep -v \'^[ *]*master$\' | xargs git branch -d'
have eza && alias ls='eza' # 1:1 ls replacement
alias l='ls -lbF' # list, size, type
alias ll='ls -al' # long, list
alias llm='ll --sort=modified' # list, long, sort by modification date
alias lsm='ls --sort=age' # newest modified first
alias lsmr='ls --sort=modified' # oldest modified first
alias lsc='ls -U --sort=created -r' # newest created first
alias lscr='ls -U --sort=created' # oldest created first
have eza && alias la='ls -lbhHigUmuSa' # all list
alias lx='ls -lbhHigUmuSa@' # all list and extended
alias lS='eza -1' # just names
alias search='rg -F --hidden --max-columns=120'
alias searchAround='rg --hidden --max-columns=120 -C'
have broot && alias tree='broot -c :pt "$@" -sdp'
have bat && alias cat='bat'
alias rvimtmp='rm -i `find . | grep .swp$`'
alias searchFiles='fd'
have ncdu && alias du='ncdu --color dark -rr -x --exclude .git --exclude node_modules'
have glances && alias top='glances'
alias pbcopy='wl-copy' # pbcopy < ./filename.txt (pb stands for pasteboard, see osx pbcopy man)
alias pbpaste='wl-paste' # pbpaste > ./filename.txt
alias calendar='rusti-cal'
have rusti-cal && alias cal='calendar'
alias weather='curl https://v2d.wttr.in/~oak+grove+missouri'
have procs && alias ps="procs"
alias dict="sdcv"
alias nnn="yazi" # yazi is faster with better controls and everything built-in
alias tv="tidy-viewer" # an easy way to preview csv files
alias disk="duf" # better version of df (disk free)
have atuin && alias history="atuin search -i" # have search be interactive search

# Vim mode (default mode is insert)
bindkey -v

# My Functions
gbprune () {
  gfa
  git fetch -p
  for branch in $(git for-each-ref --format '%(refname) %(upstream:track)' refs/heads | awk '$2 == "[gone]" {sub("refs/heads/", "", $1); print $1}'); do git branch -D "$branch"; done
}
walk () {
  mkdir -p -- "$1" && cd -P -- "$1"
}
close () {
  read REPLY"?Remove current directory? [Y/n] "
  if [[ ! $REPLY =~ ^[Nn]$ ]] then
    rm -rf -- "$(pwd -P)" && cd ..
  fi
}

# Route `claude` to personal vs work profile based on the current git remote.
# Work is any repo whose origin lives under gitlab.com/digitalturbine — it runs
# against the work Claude subscription with its own CLAUDE_CONFIG_DIR so its
# OAuth login never crosses with the personal one. Override with --work / --personal.
claude () {
  local profile=""
  local -a args=()
  for arg in "$@"; do
    case "$arg" in
      --work) profile=work ;;
      --personal) profile=personal ;;
      *) args+=("$arg") ;;
    esac
  done

  if [[ -z "$profile" ]]; then
    local remote
    remote=$(git remote get-url origin 2>/dev/null)
    if [[ "$remote" == https://gitlab.com/digitalturbine/* || "$remote" == git@gitlab.com:digitalturbine/* ]]; then
      profile=work
    else
      profile=personal
    fi
  fi

  if [[ "$profile" == work ]]; then
    print -P "%B%F{black}%K{yellow}                                                  %k%f%b"
    print -P "%B%F{black}%K{yellow}   ██  WORK  ·  digitalturbine (subscription)  ██%k%f%b"
    print -P "%B%F{black}%K{yellow}                                                  %k%f%b"
    # Share personal skills with the work profile; only the login stays separate.
    # synced/ is per-account, so it is left alone.
    local skill
    for skill in "$HOME"/.claude/skills/*(N-/); do
      [[ ${skill:t} == synced || -e "$HOME/.claude-work/skills/${skill:t}" ]] && continue
      ln -s "${skill:A}" "$HOME/.claude-work/skills/${skill:t}"
    done
    CLAUDE_CONFIG_DIR="$HOME/.claude-work" \
      command claude "${args[@]}"
  else
    print -P "%B%F{white}%K{blue}                                                  %k%f%b"
    print -P "%B%F{white}%K{blue}   ██  PERSONAL  ·  nate (OAuth)               ██ %k%f%b"
    print -P "%B%F{white}%K{blue}                                                  %k%f%b"
    command claude "${args[@]}"
  fi
}

# Plugin bootstraps
command -v zoxide >/dev/null && eval "$(zoxide init zsh)"
command -v pyenv >/dev/null && eval "$(pyenv init -)"

# det33 godot
alias compass='cd ~/Sites/det33-godot && dotnet build && godot-mono --headless --import && godot-mono --path . res://Scenes/Test/CompassTest.tscn'
# det33 plays from a local-disk mirror (CIFS paging caused ~130ms frame
# stalls; see docs/perf-status.md 2026-08-14). gym/compass stay on the repo
# because Workbench authoring writes back into res://.
alias det33='cd ~/Sites/det33-godot && bash tools/run-local.sh'
alias gym='cd ~/Sites/det33-godot && dotnet build && godot-mono --headless --import && godot-mono --path . res://Scenes/Test/Workbench.tscn'

# everspark forge godot
alias eversparkforge='cd ~/Sites/everspark-forge-godot && dotnet build && godot-mono --headless --import && godot-mono --path . res://Scenes/Main/Boot.tscn'
# Wipe DET-33 back to fresh-install state: save (+.bak/.tmp), settings.cfg,
# and the Sentry install id/cache. Keeps engine caches (shader_cache, vulkan)
# and diagnostics (logs, hitches).
det33clear() {
  local dir="$HOME/.local/share/godot/app_userdata/DET-33"
  local removed=()
  local f
  for f in save_data.json save_data.json.bak save_data.json.tmp settings.cfg sentry.cfg; do
    [[ -f "$dir/$f" ]] && rm -f "$dir/$f" && removed+=("$f")
  done
  [[ -d "$dir/sentry-cache" ]] && rm -rf "$dir/sentry-cache" && removed+=("sentry-cache/")
  if (( ${#removed} )); then
    echo "det33clear: removed ${(j:, :)removed} (fresh-install state)."
  else
    echo "det33clear: nothing to remove (already clean)."
  fi
}

# tintin
alias au-mardios='ssh nate@159.203.80.149 -t "tmux attach -t adventuresunlimited"'

# Elgato Key Lights. Addressed by their fixed IoT VLAN addresses (UniFi DHCP
# reservations), so no mDNS discovery is involved. The main LAN is allowed to
# reach the IoT VLAN. The left light (.90) is the key at 36, the right (.91)
# near the camera is fill at 11, both at 312 mireds (3200K); keep these in step
# with keylights-toggle.sh.
_keylight() { # $1=ip  $2=on(1)/off(0)  $3=brightness
  curl -s -m2 -X PUT "http://$1:9123/elgato/lights" \
    -d "{\"numberOfLights\":1,\"lights\":[{\"on\":$2,\"brightness\":$3,\"temperature\":312}]}" >/dev/null
}
alias lightson='_keylight 192.168.20.90 1 36 & _keylight 192.168.20.91 1 11'
alias lightsoff='_keylight 192.168.20.90 0 36 & _keylight 192.168.20.91 0 11'

# we want to use brew on OSX, and keep broot config only on Arch
if uname -a | grep -q 'Darwin'; then
  eval "$(/opt/homebrew/bin/brew shellenv)"
else
  # created by `broot --install` (the `br` function)
  [ -f "$HOME/.config/broot/launcher/bash/br" ] && source "$HOME/.config/broot/launcher/bash/br"
fi

# only present when atuin came from its curl installer; the pacman build needs nothing
[ -f "$HOME/.atuin/bin/env" ] && . "$HOME/.atuin/bin/env"

command -v atuin >/dev/null && eval "$(atuin init zsh --disable-up-arrow)"
command -v starship >/dev/null && eval "$(starship init zsh)"

# bun completions
[ -s "$HOME/.bun/_bun" ] && source "$HOME/.bun/_bun"

# bun
export BUN_INSTALL="$HOME/.bun"
export PATH="$BUN_INSTALL/bin:$PATH"

# Credentials live in broker, not the environment. These tools read theirs
# only from env vars, so run them through broker exec.
jira() { broker exec --request --reason "Run jira-cli." JIRA_API_TOKEN -- jira "$@"; }
trcli() { broker exec --request --reason "Run trcli." TR_CLI_HOST TR_CLI_USERNAME TR_CLI_PASSWORD -- trcli "$@"; }
jiratransitions() {
  broker exec --request --reason "List Jira transitions for $1." JIRA_API_TOKEN -- \
    sh -c 'printf "user = \"%s:%s\"\n" "$(jira me)" "$JIRA_API_TOKEN" | curl -s -K - "https://digital-turbine.atlassian.net/rest/api/3/issue/$1/transitions"' _ "$1" \
    | jq -r '.transitions[] | "\(.id)\t\(.name)"'
}

# Android SDK (Kotlin/Compose builds, e.g. LaunchPad). cmdline-tools live in the
# root-owned /opt/android-sdk; the writable SDK root with components is under $HOME.
export ANDROID_HOME="$HOME/Android/Sdk"
export ANDROID_SDK_ROOT="$HOME/Android/Sdk"
export PATH="$PATH:/opt/android-sdk/cmdline-tools/latest/bin:$ANDROID_HOME/platform-tools"

# Heavy, rebuildable writers go to the scratch drive (never snapshotted or backed
# up). Falls back to the defaults on a machine without /scratch.
if [[ -d /scratch ]]; then
  export GRADLE_USER_HOME=/scratch/gradle
  export ANDROID_AVD_HOME=/scratch/avd
fi
