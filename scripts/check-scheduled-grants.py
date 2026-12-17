#!/usr/bin/env python3
"""Does any work nobody starts lean on a person's broker grant?

Scheduled and watched-timer tasks on Switchyard run while nobody is there to
approve a grant (a touch, a phone), so none may name a private-tier secret or
ask broker for one (`broker exec --request`, `broker request`). This reads
every such task from `yard ls --json` (its command, or the watched timer's
service unit) and the scripts that command names, one level deep, and checks
them against `broker ls --json`. Public-tier secrets need no person and are
fine.

Runs nightly from Switchyard (tasks.d/checks.toml); prints error: lines and
exits 1 when a task breaks the rule. A finding is fixed by giving the job a
credential that needs nobody (public tier, or a scoped key on the machine
that runs it), or by unscheduling it and running it by hand. Switchyard
itself names the grant in a scheduled run that broker refused; this catches
the jobs that only work because a grant happened to be live.
"""

import json
import os
import re
import shlex
import subprocess
import sys

ASKS = re.compile(r"\bbroker\s+(?:exec\s+(?:[^\n]*\s)?--request|request)\b")
MAX_BYTES = 1 << 20
SELF = os.path.realpath(__file__)


def run(argv):
    return subprocess.run(argv, capture_output=True, text=True, check=False)


def files_named(text, cwd):
    """Files a command line names that exist: scripts, configs, units."""
    try:
        words = shlex.split(text, comments=True)
    except ValueError:
        words = text.split()
    found = []
    for w in words:
        w = w.split("=", 1)[-1] if w.startswith("ExecStart") else w
        w = os.path.expandvars(os.path.expanduser(w))
        if "/" not in w and not w.endswith((".sh", ".py", ".ts", ".js")):
            continue
        p = w if os.path.isabs(w) else os.path.join(cwd, w)
        p = os.path.normpath(p)
        if p not in found and os.path.isfile(p) and os.path.getsize(p) <= MAX_BYTES:
            found.append(p)
    return found


def read(path):
    try:
        with open(path, encoding="utf-8", errors="replace") as f:
            return f.read()
    except OSError:
        return ""


def unit_text(task):
    """A watched timer's service, as systemd has it."""
    service = re.search(r"systemctl\s+(--user\s+)?start\s+(\S+)", task.get("command") or "")
    if not service:
        return ""
    argv = ["systemctl"] + (["--user"] if service.group(1) else []) + ["cat", service.group(2)]
    return run(argv).stdout.replace("%h", os.path.expanduser("~"))


def main():
    ls = run(["yard", "ls", "--json"])
    if ls.returncode != 0:
        print(f"error: yard ls failed: {ls.stderr.strip()}", file=sys.stderr)
        return 1
    secrets = run(["broker", "ls", "--json"])
    if secrets.returncode != 0:
        print(f"error: broker ls failed: {secrets.stderr.strip()}", file=sys.stderr)
        return 1
    private = {s["name"] for s in json.loads(secrets.stdout) if s.get("tier") != "public"}
    names = re.compile(r"\b(" + "|".join(sorted(map(re.escape, private))) + r")\b") if private else None

    bad = 0
    checked = 0
    for task in json.loads(ls.stdout):
        if not (task.get("schedule") or task.get("watched")):
            continue
        checked += 1
        cwd = task.get("dir") or os.path.expanduser("~")
        text = unit_text(task) if task.get("watched") else (task.get("command") or "")
        sources = [("its command", text)]
        for f in files_named(text, cwd):
            if os.path.realpath(f) == SELF:
                continue  # its own docstring quotes the commands it looks for
            sources.append((f.replace(os.path.expanduser("~"), "~", 1), read(f)))
        for where, body in sources:
            hits = sorted(set(names.findall(body))) if names else []
            if hits:
                print(f"error: {task['id']}: names {', '.join(hits)} (private tier) in {where}", file=sys.stderr)
                bad = 1
            if ASKS.search(body):
                print(f"error: {task['id']}: asks broker for a grant in {where}", file=sys.stderr)
                bad = 1
    print(f"{checked} scheduled or timer tasks checked against {len(private)} private secrets")
    return bad


if __name__ == "__main__":
    sys.exit(main())
