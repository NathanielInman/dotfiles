# Nightly `~/Sites` Backup

A safety-net job so that no work in `~/Sites` can be lost to a dead disk. After an
HDD failure ate days of work, the rule is simple: every night, everything in every
repo leaves this disk, or the run goes red and says what did not.

Script: [`scripts/cron-sites-nightly-backup.sh`](../scripts/cron-sites-nightly-backup.sh).
Tests: [`tests/nightly-backup.sh`](../tests/nightly-backup.sh), run by the pre-commit hook.

## What it does

Every night at 3am it walks each repo under `~/Sites`. A dirty checkout goes to its
own remote, and how depends on who owns that remote:

| Repo owner | Action | Result in the morning |
| --- | --- | --- |
| `nathanielinman`, `theoestudio`, `ion-cloud`, `twinspear-games` | Commit on the branch you're on, then `git push` | Your changes are a real commit on your branch, on the remote |
| Anything else (e.g. work repos) | **Non-destructive snapshot** pushed to `backup/auto/<host>/<branch>` | Working tree untouched, and a copy is on the remote |

Owner is matched case-insensitively against the first path segment of the `origin`
URL (the GitHub org or top-level GitLab group). A detached head, a merge or rebase in
progress, and a failed `git add` (a stale `index.lock`, say) get the snapshot too, so
nothing is skipped.

What a push of the current checkout would miss goes to the NAS, in
`~/Rime/backups/sites-nightly/`:

| What | Where |
| --- | --- |
| Commits not on the remote's default branch, every stash, detached heads, and dirty linked worktrees wherever they live (`~/.t3/worktrees`, `/tmp`) | `bundles/<repo>.bundle` |
| Folders in `~/Sites` that are not repos | `loose/<folder>.tzst` |

Bundles are private on purpose. A branch may be unpushed for a reason, and a bundle
can't publish it, clutter a work remote or bring back commits a history rewrite
removed. Each one is verified and compared after the copy, rewritten only when
something changed, and the one it replaces is kept for 30 days.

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

From a bundle on the NAS:

```bash
b=~/Rime/backups/sites-nightly/bundles/<repo>.bundle
git bundle list-heads $b                          # branches, stashes, worktrees
git fetch $b '+refs/*:refs/restored/*'            # inside a clone of the repo
git log --oneline --all --glob='refs/restored/*'
```

Branches come back as `refs/restored/heads/...`, stashes as
`refs/restored/nightly-backup/stash/N`, and worktree files as
`refs/restored/nightly-backup/worktree/<path>`.

For owned repos that failed their upstream push (diverged branch), the work is
committed locally **and** force-pushed to `backup/auto/<host>/<branch>` as a fallback,
so it's recoverable the same way.

## Safeguards

- **Every git command is checked.** An unreadable file, a corrupt index or HEAD, or a
  failed `git add` fails the run instead of reading as "clean".
- **Credentials are held out.** Untracked files that look like credentials (`.env`,
  `*.token`, `*.pem`, `id_rsa*` and the rest of `SECRET_NAMES`) are left out of every
  push and bundle and fail the run until you ignore them (`.gitignore`, or
  `.git/info/exclude` in a repo that is not yours) or commit them by hand.
  `ALLOW_RISKY=1` backs them up anyway.
- **This repo commits tracked files only** (`TRACKED_ONLY`). It is public and stow
  points apps' config at it, so an untracked file here may be an app's. Those go in the
  bundle. A new file you want in the repo has to be added by hand.
- **Per-repo isolation**: a failure in one repo is logged and the run continues. At the
  end the script prints `error: not backed up: ...` and exits 1, so the Switchyard task
  turns red instead of showing a green lamp over lost work. A missing NAS counts when
  something needed it.
- Logs are in `~/.local/state/sites-nightly-backup/backup-<date>.log`, kept 90 days.

## Install

It runs as the Switchyard task `sites-nightly-backup` (schedule `03:00`, with
`catch_up = true`) from `packages/switchyard/.config/switchyard/tasks.d/cron.toml`,
which stow puts in place. A failed run lights the bar and stays on the History
tab; a night the machine was off or logged out runs once at the next login.
`yard run sites-nightly-backup` runs it by hand.

> [!TIP]
> Push works unattended because `~/.git-credentials` holds plaintext HTTPS tokens for
> `github.com` and `gitlab.com` (the `store` credential helper). The run happens inside
> your desktop session, but a keyring can still be locked or prompt at 3am with nobody
> there to answer, so the tokens keep auth from depending on it. If you ever rotate to a
> keyring-only setup, re-add the tokens to `~/.git-credentials` or the 3am pushes will
> fail: the task goes red, and the logfile names each repo.

## Dry run / testing

```bash
# Show what each repo would do, without committing or pushing anything
DRY_RUN=1 ~/Sites/dot-files/scripts/cron-sites-nightly-backup.sh

# Write the NAS bundles now and push nothing (before a disk swap, say)
BUNDLE_ONLY=1 ~/Sites/dot-files/scripts/cron-sites-nightly-backup.sh

# Inspect the latest log
cat ~/.local/state/sites-nightly-backup/backup-$(date +%F).log
```

## Disable

Delete the `[task.sites-nightly-backup]` table from `tasks.d/cron.toml`.
