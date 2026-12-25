# ~/.bashrc: interactive Bash configuration.
# shellcheck shell=bash
[[ $- != *i* ]] && return

# Ensure session env is present even in shells launched from an older session
# manager process before the next login/reboot.
export LANG="${LANG:-en_US.UTF-8}"
export PNPM_HOME="${PNPM_HOME:-$HOME/.local/share/pnpm}"
export EDITOR="${EDITOR:-nvim}"
export VISUAL="${VISUAL:-nvim}"
export ANDROID_HOME="$HOME/Android/Sdk"
export ANDROID_SDK_ROOT="$HOME/Android/Sdk"
if [[ -d /scratch ]]; then
  export GRADLE_USER_HOME=/scratch/gradle
  export ANDROID_AVD_HOME=/scratch/avd
fi

_prepend_path() {
  local dir
  for dir in "$@"; do
    [[ -d "$dir" ]] || continue
    case ":$PATH:" in
      *":$dir:"*) ;;
      *) PATH="$dir:$PATH" ;;
    esac
  done
}
_prepend_path \
  "$ANDROID_HOME/platform-tools" \
  "/opt/android-sdk/cmdline-tools/latest/bin" \
  "$PNPM_HOME/bin" \
  "$HOME/.cargo/bin" \
  "$HOME/.local/bin" \
  "/usr/local/bin"
unset -f _prepend_path
export PATH

# History and shell behavior
HISTCONTROL=ignoreboth:erasedups
HISTSIZE=50000
HISTFILESIZE=50000
HISTTIMEFORMAT="%F %T "
shopt -s histappend checkwinsize globstar autocd

# Guard interactive UI hooks (ble.sh, completions, prompt, atuin) so non-TTY
# probes and agent shell snapshots stay lean and clean.
_interactive_tty=0
if [[ -t 0 && -t 1 && "${TERM:-dumb}" != dumb && -z "${CLAUDECODE:-}" && -z "${CLAUDE_CODE_ENTRYPOINT:-}" ]]; then
  _interactive_tty=1
fi

# ble.sh must be sourced near the top with --noattach, then attached last.
if (( _interactive_tty )) && [[ -r /usr/share/blesh/ble.sh ]]; then
  # shellcheck source=/dev/null
  source -- /usr/share/blesh/ble.sh --noattach
fi

_have() { command -v "$1" >/dev/null 2>&1; }

# Tool aliases
_have nvim && alias vim='nvim'
_have nvim && alias vi='nvim'
_have eza && alias ls='eza'
_have bat && alias cat='bat'
_have glances && alias top='glances'
_have fd && alias searchFiles='fd'
_have rg && alias search='rg -F --hidden --max-columns=120'
_have atuin && alias history='atuin search -i'
alias p='pnpm'
alias yay='paru'
alias ssh='TERM=xterm-256color ssh'

# Git aliases (formerly from oh-my-zsh git plugin; only the ones actually used)
alias gco='git checkout'
alias gl='git pull'
alias gsb='git status --short --branch'
alias gb='git branch'
alias gd='git diff'
alias glol='git log --graph --pretty="%Cred%h%Creset -%C(auto)%d%Creset %s %Cgreen(%ar) %C(bold blue)<%an>%Creset"'
alias gp='git push'
alias gf='git fetch'

# Game launchers
# det33 plays from a local-disk mirror (CIFS paging caused ~130ms frame stalls).
alias det33='cd ~/Sites/det33-godot && bash tools/run-local.sh'
alias gym='cd ~/Sites/det33-godot && dotnet build && godot-mono --headless --import && godot-mono --path . res://Scenes/Test/Workbench.tscn'
alias compass='cd ~/Sites/det33-godot && dotnet build && godot-mono --headless --import && godot-mono --path . res://Scenes/Test/CompassTest.tscn'
alias eversparkforge='cd ~/Sites/everspark-forge-godot && dotnet build && godot-mono --headless --import && godot-mono --path . res://Scenes/Main/Boot.tscn'

# Elgato Key Lights through Coupler (~/.config/coupler/config.toml)
alias lightson='coupler light camera'
alias lightsoff='coupler light off'

# Route `claude` to personal vs work profile based on the current git remote.
# Work is any repo whose origin lives under gitlab.com/digitalturbine: it runs
# with its own CLAUDE_CONFIG_DIR so logins stay separate. Override with
# --work / --personal.
claude() {
  local profile=""
  local -a args=()
  local arg
  for arg in "$@"; do
    case "$arg" in
      --work) profile=work ;;
      --personal) profile=personal ;;
      *) args+=("$arg") ;;
    esac
  done

  if [[ -z "$profile" ]]; then
    local remote
    remote=$(git remote get-url origin 2>/dev/null || true)
    if [[ "$remote" == https://gitlab.com/digitalturbine/* || "$remote" == git@gitlab.com:digitalturbine/* ]]; then
      profile=work
    else
      profile=personal
    fi
  fi

  if [[ "$profile" == work ]]; then
    printf '\033[1;30;43m                                                  \033[0m\n'
    printf '\033[1;30;43m   ##  WORK  -  digitalturbine (subscription)  ## \033[0m\n'
    printf '\033[1;30;43m                                                  \033[0m\n'
    mkdir -p "$HOME/.claude-work/skills"
    local skill name target
    for skill in "$HOME"/.claude/skills/*/; do
      [[ -d "$skill" ]] || continue
      name=$(basename "$skill")
      [[ "$name" == synced || -e "$HOME/.claude-work/skills/$name" ]] && continue
      target=$(realpath "$skill")
      ln -s "$target" "$HOME/.claude-work/skills/$name"
    done
    CLAUDE_CONFIG_DIR="$HOME/.claude-work" command claude "${args[@]}"
  else
    printf '\033[1;37;44m                                                  \033[0m\n'
    printf '\033[1;37;44m   ##  PERSONAL  -  nate (OAuth)               ## \033[0m\n'
    printf '\033[1;37;44m                                                  \033[0m\n'
    command claude "${args[@]}"
  fi
}

if (( _interactive_tty )); then
  set -o vi

  # shellcheck source=/dev/null
  [[ -r /usr/share/bash-completion/bash_completion ]] && source /usr/share/bash-completion/bash_completion

  _have zoxide && eval "$(zoxide init bash)"

  if [[ -n "${BLE_VERSION:-}" ]] && [[ -r /usr/share/blesh/contrib/integration/fzf-completion.bash ]]; then
    _ble_contrib_fzf_base=/usr/share/fzf
    ble-import -d integration/fzf-completion
    ble-import -d integration/fzf-key-bindings
  elif _have fzf; then
    eval "$(fzf --bash)"
  fi

  _have starship && eval "$(starship init bash)"
  # atuin must come after starship (and ble.sh --noattach) so preexec hooks align.
  _have atuin && eval "$(atuin init bash --disable-up-arrow)"

  [[ -z "${BLE_VERSION:-}" ]] || ble-attach
fi

unset -f _have
unset _interactive_tty
