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
# Elgato Key Lights, through Coupler: the addresses and the camera preset
# live in ~/.config/coupler/config.toml (packages/coupler).
def lightson [] { ^coupler light camera }
def lightsoff [] { ^coupler light off }

# pnpm
$env.PNPM_HOME = ($env.HOME | path join ".local/share/pnpm")
$env.PATH = ($env.PATH | split row (char esep) | prepend $env.PNPM_HOME )
# pnpm end
