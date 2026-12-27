# shellcheck shell=bash
# Machine settings for the rebuild phases. Every value can be overridden from
# the environment (OS_DISK=... bash rebuild/10-live.sh). Defaults describe
# FROSTYARCH as built on 2026-11-06 (see docs/setting-up-archlinux.md).

: "${RB_USER:=nate}"
: "${RB_UID:=1000}"
: "${RB_HOSTNAME:=FROSTYARCH}"
: "${RB_TIMEZONE:=America/Chicago}"
: "${RB_LOCALE:=en_US.UTF-8}"
: "${RB_KEYMAP:=us}"

: "${DOTFILES_URL:=https://github.com/NathanielInman/dotfiles.git}"

# Disks, by /dev/disk/by-id so NVMe enumeration order can't pick the wrong one.
# The OS disk is always wiped. Scratch and data are only wiped when asked:
# data holds ~/Sites, so a rebuild of the same machine keeps it by default.
: "${OS_DISK:=/dev/disk/by-id/nvme-Sabrent_296E0799133700049444}"
: "${SCRATCH_DISK:=/dev/disk/by-id/nvme-Samsung_SSD_990_PRO_2TB_S7L9NJ0L206326Y}"
: "${DATA_DISK:=/dev/disk/by-id/nvme-Samsung_SSD_990_PRO_2TB_S7L9NJ0L206355B}"
: "${WIPE_SCRATCH:=0}"
: "${WIPE_DATA:=0}"
# limine-snapper-sync keeps a kernel + ~100 MB NVIDIA initramfs per snapshot
# boot entry; 2 GB held about a dozen, the tool recommends 4 GB.
: "${ESP_SIZE:=4G}"
: "${SWAP_SIZE:=16g}"

: "${KERNEL_CMDLINE:=rw quiet nvidia_drm.modeset=1 nvidia_drm.fbdev=1 zswap.enabled=0}"
: "${MICROCODE:=amd-ucode}"

# Always installed, even if missing from pkglist/repo.txt.
: "${CORE_PACKAGES:=base base-devel linux linux-firmware amd-ucode btrfs-progs limine efibootmgr \
nvidia-open nvidia-utils zram-generator snapper snap-pac sudo git stow bash-completion openssh cifs-utils}"

# Every package in packages/ except these, which this machine does not use.
# lamproom-telegraph-bin installs /usr/share/dbus-1/services/io.github.nathanielinman.Telegraph.service,
# so stowing packages/telegraph duplicates org.freedesktop.Notifications.
: "${STOW_SKIP:=telegraph}"
if [[ -z "${STOW_PACKAGES:-}" ]]; then
    STOW_PACKAGES=""
    for _p in "$(dirname "${BASH_SOURCE[0]}")"/../packages/*/; do
        _p="$(basename "$_p")"
        [[ " $STOW_SKIP " == *" $_p "* ]] || STOW_PACKAGES+="$_p "
    done
    unset _p
fi

: "${SYSTEM_UNITS:=systemd-networkd systemd-resolved systemd-timesyncd pcscd.socket bluetooth \
logrotate.timer docker.socket fstrim.timer paccache.timer systemd-oomd \
snapper-timeline.timer snapper-cleanup.timer btrfs-scrub@-.timer btrfs-scrub@data.timer \
fwupd-refresh.timer}"

# Rime (TrueNAS SMB share): Claude token, backups, rebuild logs.
: "${RIME_SHARE:=//192.168.1.51/private}"
: "${RIME_USER:=ninman}"
: "${RIME_LIVE_MNT:=/run/rime}"
: "${RIME_REBUILD_DIR:=backups/rebuild}"

# YubiKey 5C (serial 39616611) PIV recipient that the home backup's password and the
# Claude token are encrypted to. Public key, safe to commit.
: "${AGE_RECIPIENT:=age1yubikey1q2yaj54k5tsgxpj453spf246ymrh0yqu72kgx4daakydy9y90qvjwxzdt8e}"

# The restic repository home-backup.sh writes nightly and 40-first-boot.sh
# restores from, the mount it needs, and the SHA-256 of its password. The
# password is 32 random bytes, so its hash gives nothing away, and pinning it
# here means a repository someone else put on the share is refused.
: "${RESTORE_MOUNT:=/home/$RB_USER/Rime}"
: "${RESTORE_REPO:=$RESTORE_MOUNT/backups/frostyarch-restic}"
: "${RESTORE_PASSWORD_SHA256:=f177a24935679d41bda564ad83c63a38cbe6eca8a3537590a6d6e78ed3bf0174}"

# What a whole home has (relative to it). home-backup.sh refuses to back up one
# without them, and 40-first-boot.sh a backup without them.
# shellcheck disable=SC2034  # for the scripts that source this
CANARIES=(.ssh .gnupg .git-credentials .gitconfig .config/broker .local/share/broker .claude/projects
          Sites/dot-files Sites/tasks/notes)

# Where the chroot and first-boot phases log (on the installed system).
: "${RB_LOG_DIR:=/var/log/rebuild}"
