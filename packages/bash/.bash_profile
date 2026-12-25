# ~/.bash_profile: login environment and tty1 Hyprland auto-start.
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

# Auto-start Hyprland on tty1 login (after session env is exported so Hyprland,
# systemd --user, Switchyard, and T3 Code inherit the full environment).
if [[ -z "${DISPLAY:-}" && -z "${WAYLAND_DISPLAY:-}" && "$(tty 2>/dev/null)" == "/dev/tty1" ]] &&
  command -v hypr-launch >/dev/null; then
  # Not exec: if Hyprland can't start, autologin would loop. A clean exit
  # still logs out, and autologin starts it again.
  hypr-launch && exit
  echo "Hyprland ended with an error; type hypr-launch to try again."
fi

# shellcheck source=/dev/null
[[ -f "$HOME/.bashrc" ]] && source "$HOME/.bashrc"
