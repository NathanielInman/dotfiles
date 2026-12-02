# env.nu
#
# Installed by:
# version = "0.104.1"
#
# Previously, environment variables were typically configured in `env.nu`.
# In general, most configuration can and should be performed in `config.nu`
# or one of the autoload directories.
#
# This file is generated for backwards compatibility for now.
# It is loaded before config.nu and login.nu
#
# See https://www.nushell.sh/book/configuration.html
#
# Also see `help config env` for more options.
#
# You can remove these comments if you want or leave
# them for future reference.
$env.CARAPACE_BRIDGES = 'zsh,fish,bash,inshellisense'
mkdir ~/.cache/carapace
carapace _carapace nushell | save --force ~/.cache/carapace/init.nu
# GOOGLE_CLOUD_PROJECT set via local environment; tokens like GL_TOKEN live in broker
export-env { $env.PNPM_HOME = $"($env.HOME)/.local/share/pnpm" }
export-env { $env.PATH = ($env.PATH | split row (char esep) | prepend $env.PNPM_HOME ) }
# Elgato Key Lights, addressed by fixed IPv4 (no mDNS discovery).
# The left light (192.168.20.90) is key at 36, the right (192.168.20.91)
# is fill at 11, both at 312 mireds (3200K); keep in step with .zshrc and
# keylights-toggle.sh.
def _keylight [addr: string, on: int, brightness: int] {
  http put -t application/json $"http://($addr):9123/elgato/lights" {
    numberOfLights: 1, lights: [{on: $on, brightness: $brightness, temperature: 312}]
  } | ignore
}
def lightson [] {
  _keylight "192.168.20.90" 1 36
  _keylight "192.168.20.91" 1 11
}
def lightsoff [] {
  _keylight "192.168.20.90" 0 36
  _keylight "192.168.20.91" 0 11
}

# pnpm
$env.PNPM_HOME = ($env.HOME | path join ".local/share/pnpm")
$env.PATH = ($env.PATH | split row (char esep) | prepend $env.PNPM_HOME )
# pnpm end
