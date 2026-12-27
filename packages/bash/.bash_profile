# ~/.bash_profile: login environment and tty1 Niri auto-start.
# shellcheck shell=bash

export LANG="${LANG:-en_US.UTF-8}"
export PNPM_HOME="$HOME/.local/share/pnpm"
export EDITOR=nvim
export VISUAL=nvim
export ANDROID_HOME="$HOME/Android/Sdk"
export ANDROID_SDK_ROOT="$HOME/Android/Sdk"

if [[ -d /scratch ]]; then
  export GRADLE_USER_HOME=/scratch/gradle
  export ANDROID_AVD_HOME=/scratch/avd
fi

# Build PATH with priority dirs first (SDK platform-tools ahead of /usr/bin so
# SDK adb with mDNS wins) and no duplicates or nonexistent entries.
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

# Auto-start Niri on tty1 login (after session env is exported so Niri,
# systemd --user, Switchyard, and T3 Code inherit the full environment).
if [[ -z "${DISPLAY:-}" && -z "${WAYLAND_DISPLAY:-}" && "$(tty 2>/dev/null)" == "/dev/tty1" ]]; then
  # Not exec: a clean exit logs out and autologin starts the session again. If
  # Niri fails, Hyprland is the fallback; if that fails too, stay at a prompt
  # so autologin doesn't loop.
  if command -v niri-launch >/dev/null; then
    niri-launch && exit
    echo "Niri ended with an error (journalctl --user -u niri); trying Hyprland."
  fi
  if command -v hypr-launch >/dev/null; then
    hypr-launch && exit
    echo "Hyprland ended with an error; type niri-launch or hypr-launch to try again."
  fi
fi

# shellcheck source=/dev/null
[[ -f "$HOME/.bashrc" ]] && source "$HOME/.bashrc"
