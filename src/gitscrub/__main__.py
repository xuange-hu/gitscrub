"""CLI for gitscrub."""
from __future__ import annotations

import argparse
import json
import os
import sys

from . import render_text, scan_git_log, scan_text


DEMO_LOG = """commit a1b2c3d4e5f6
Author: dev <dev@example.com>
Date:   Mon Dec 1 00:00:00 2026 +0000

    add config

diff --git a/config.py b/config.py
index 1234567..89abcde 100644
--- a/config.py
+++ b/config.py
@@ -0,0 +1,3 @@
+API_TOKEN = "ghp_ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789abcd"
+debug = True
+endpoint = "https://api.example.com"

commit f6e5d4c3b2a1
Author: dev <dev@example.com>

    remove secret from HEAD (but history keeps it)

diff --git a/config.py b/config.py
--- a/config.py
+++ b/config.py
@@ -1,3 +1,2 @@
-API_TOKEN = "ghp_ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789abcd"
+API_TOKEN = None
"""


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(prog="gitscrub", description="Verify secrets purged from Git history")
    sub = p.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("history")
    s.add_argument("--log", help="file containing `git log --all -p` output; omit to read stdin")
    s.add_argument("--format", choices=("text", "json"), default="text")
    s.add_argument("--fail-on", choices=("critical", "high", "medium", "low", "none"), default="high")
    h = sub.add_parser("head")
    h.add_argument("file")
    h.add_argument("--format", choices=("text", "json"), default="text")
    d = sub.add_parser("demo")
    d.add_argument("--dir", required=True)
    d.add_argument("--format", choices=("text", "json"), default="text")
    args = p.parse_args(argv)

    if args.cmd == "demo":
        os.makedirs(args.dir, exist_ok=True)
        target = os.path.join(args.dir, "history.log")
        with open(target, "w", encoding="utf-8") as fh:
            fh.write(DEMO_LOG)
        args.log = target
        args.cmd = "history"
        # demo exists to show the report, not to fail somebody's shell. It used
        # to reach the fail-on branch without ever defining the attribute, so
        # `demo --format json` ended in an AttributeError after printing.
        args.fail_on = "none"

    if args.cmd == "head":
        try:
            with open(args.file, encoding="utf-8") as fh:
                rep = scan_text(fh.read(), os.path.basename(args.file))
        except OSError as exc:
            print(f"error: {exc}", file=sys.stderr)
            return 2
    else:
        if getattr(args, "log", None):
            try:
                with open(args.log, encoding="utf-8") as fh:
                    text = fh.read()
            except OSError as exc:
                print(f"error: {exc}", file=sys.stderr)
                return 2
        else:
            text = sys.stdin.read()
        rep = scan_git_log(text)

    if args.format == "json":
        print(json.dumps(rep.as_dict(), ensure_ascii=False, indent=2))
    else:
        print(render_text(rep))

    if args.cmd == "history" and getattr(args, "fail_on", "none") != "none":
        rank = ("critical", "high", "medium", "low")
        threshold = rank.index(args.fail_on)
        if any(rank.index(f.severity) <= threshold for f in rep.findings):
            return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
