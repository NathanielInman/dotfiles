# Nightly `~/Sites` Backup

Every night, the uncommitted work in each private or work checkout directly under `~/Sites` goes to that repo's own remote, or the run goes red and says what did not. Public repos are left alone so uncommitted work never gets published to a public branch at 3am.

Script: [`scripts/cron-sites-nightly-backup.sh`](../scripts/cron-sites-nightly-backup.sh).
Tests: [`tests/nightly-backup.sh`](../tests/nightly-backup.sh), run by the pre-commit hook.

That is one of two layers. Public repos, unpushed manual commits, stashes, linked worktrees, nested repos, submodules, ignored files and folders that are not repos are the [home backup](../rebuild/README.md#the-backup-it-restores)'s: at 03:10 it takes everything in `~/Sites`, and dirty worktrees outside home, encrypted to the NAS.

## What it does

| Repo | Action | Result in the morning |
| --- | --- | --- |
| Owned (`nathanielinman`, `theoestudio`, `ion-cloud`, `twinspear-games`) and private | Commit on the branch you're on, then `git push` (or snapshot if busy) | Your changes are a real commit on your branch, on the remote (or on `backup/auto/<host>/<branch>` if actively busy) |
| This repo (`dotfiles`) | Commit only the generated files in `COMMIT_ONLY` (`pkglist/`, `lazy-lock.json`) when nothing is staged and no manual commits are unpushed | Generated files go up; everything else waits for you |
| Any other public repo | Left alone | Your work stays local and encrypted in the home backup |
| Anything else (e.g. private work repos) | **Non-destructive snapshot** pushed to `backup/auto/<host>/<branch>` | Working tree untouched, and a copy is on the remote |

Owner is matched case-insensitively against the first path segment of the push `origin` URL (the GitHub org or top-level GitLab group). Whether a repo is public is asked of its push host without credentials, and anything not proven private (404 on GitHub, 302 or 404 on GitLab) counts as public. A detached head, a merge or rebase in progress, an active session (see below), and a failed `git add` (a stale `index.lock`, say) get the snapshot on private repos. A second clone of the same remote gets its own ref, `backup/auto/<host>/<branch>@<folder>`.

If a previous nightly backup commit failed to push and the repo is clean the next night, the job retries pushing that stranded `chore: nightly backup` commit instead of reporting clean.

This repo is the strictest because stow points apps' config at it: an edit to a tracked file here may be an app's, and it is public.

### The non-destructive snapshot

For non-owned repos the script never runs `git add`/`commit`/`checkout` against your
repo. It stages the working tree (tracked **and** untracked, honoring `.gitignore`)
into a throw-away index, writes a tree and a commit object from that, and force-pushes
just that commit to a backup ref:

```bash
GIT_INDEX_FILE=$tmp git read-tree HEAD      # seed temp index from HEAD
GIT_INDEX_FILE=$tmp git add -A              # capture the dirty tree (temp index only)
tree=$(GIT_INDEX_FILE=$tmp git write-tree)
commit=$(git commit-tree "$tree" -p HEAD -m "chore(backup): nightly snapshot ... [skip ci]")
git push -o ci.skip --force origin "$commit:refs/heads/backup/auto/<host>/<branch>"
```

Your real index, `HEAD`, current branch, and working files are never touched. The
backup branch is a single rolling snapshot per source branch (force-updated nightly) -
because uncommitted work is cumulative, last night's snapshot already contains
everything you haven't self-committed, so no branch sprawl or history pruning is needed.

### No CI on backup pushes

Backup pushes never start a pipeline. The nightly job re-pushes the same WIP every
night, so on work repos each push used to run (or fail) a full GitLab pipeline,
spending company CI minutes and sending failure mail for a branch nobody reviews.

- Every backup commit message ends in `[skip ci]`, which GitLab and GitHub Actions
  both honor. On owned repos this also keeps a 3am WIP commit from deploying.
- Pushes to GitLab remotes add `-o ci.skip`, so GitLab creates no pipeline at all
  (not even a "skipped" one). GitHub rejects push options, so they are only sent
  when the remote URL contains `gitlab`.

### No LLM by design

Commit messages are deterministic (`chore: nightly backup <ts> [skip ci]` /
`chore(backup): nightly snapshot <ts> [skip ci]`) - Claude is intentionally **not** invoked. The
backup has to succeed unattended at 3am even when rate-limited or offline, so it must
never depend on a network LLM or an OAuth token refresh.

## Recovering work from a backup branch

```bash
# See what backup snapshots exist for a repo
git -C ~/Sites/<repo> ls-remote --heads origin 'backup/auto/*'

# Fetch and inspect a snapshot without disturbing your current work
git fetch origin 'refs/heads/backup/auto/<host>/<branch>:refs/backups/<branch>'
git diff HEAD refs/backups/<branch>          # what the snapshot has that you don't
git checkout refs/backups/<branch> -- path/to/file   # restore a single file
```

For owned repos that failed their upstream push (diverged branch), the work is
committed locally **and** force-pushed to `backup/auto/<host>/<branch>` as a fallback,
so it's recoverable the same way.

## Safeguards

- **Every git command is checked.** An unreadable file, a corrupt index or HEAD, or a
  failed `git add` fails the run instead of reading as "clean". A push that hangs is
  killed after 15 minutes, and only one run goes at a time.
- **Credentials and oversized files are held out.** A new file named like a credential (`SECRET_NAMES`), a new file larger than 50 MB (`MAX_FILE_BYTES`), or an added line that looks like a token or private key (`SECRET_TEXT`, including type-changed and binary/`-diff` files) is left out of every push, whether or not it is staged, and fails the run until you ignore it (`.gitignore`, or `.git/info/exclude` in a repo that is not yours) or commit it by hand. `ALLOW_RISKY=1` overrides `SECRET_NAMES`/`SECRET_TEXT` and size holds. The lists are a net with holes, so a secret still belongs in broker.
- **Busy owned private repos are snapshotted, not mutated.** Before committing directly onto an owned private repo's branch, the backup checks for a live Waybill claim (`$WAYBILL_CLAIMS_DIR/*.json` with a live PID whose `cwd` is in the repo), an active or queued Switchyard job in the repo (excluding `sites-nightly-backup`), or dirty files modified within the last `BUSY_MTIME_MINS` minutes (default `15`; `0` disables). Any hit falls back to a non-destructive snapshot on `backup/auto/<host>/<branch>` so overnight or parallel agent sessions are not committed mid-edit.
- **Unresolved index conflicts are never committed.** When a checkout has unmerged entries without a merge or rebase in progress (for example a conflicted `stash pop`), private repos take a non-destructive snapshot and fail the run so conflict markers never land on the branch.
- **Public repos are left alone.** Other than `dot-files` (when nothing is staged and no manual commits are unpushed), dirty public repos are skipped and left to the encrypted home backup.
- **`skip-worktree` and `assume-unchanged` files stay local.** Snapshots exclude paths flagged with either bit so local-only overrides are never pushed to a backup ref.
- **Nested repos are left out** of the parent's commit, which would push a bare commit id without their files. The home backup has them.
- **Per-repo isolation**: a failure in one repo is logged and the run continues. At the
  end the script prints `error: not backed up: ...` and exits 1, so the Switchyard task
  turns red.
- Logs are in `~/.local/state/sites-nightly-backup/backup-<date>.log`, kept 90 days.

## Install

It runs as the Switchyard task `sites-nightly-backup` (schedule `03:00`, with
`catch_up = true`) from `packages/switchyard/.config/switchyard/tasks.d/cron.toml`,
which stow puts in place. A failed run lights the bar and stays on the History
tab; a night the machine was off or logged out runs once at the next login.
`yard run sites-nightly-backup` runs it by hand.

> [!TIP]
> Push works unattended through the `gh` and `glab` keyring credential helpers
> (configured in `~/.gitconfig` and `~/.gitconfig-work`, with tokens in the keyring,
> `.config/gh`, and `.config/glab-cli`). Plaintext `~/.git-credentials` is retired.
> If a keyring is locked or a token expires, the 3am pushes will fail: the task goes
> red, and the logfile names each repo.

## Dry run / testing

```bash
# Show what each repo would do, without committing or pushing anything
DRY_RUN=1 ~/Sites/dot-files/scripts/cron-sites-nightly-backup.sh

# Inspect the latest log
cat ~/.local/state/sites-nightly-backup/backup-$(date +%F).log
```

## Disable

Delete the `[task.sites-nightly-backup]` table from `tasks.d/cron.toml`.
