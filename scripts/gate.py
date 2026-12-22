#!/usr/bin/env python3
"""Run explicitly supplied project checks sequentially, with real exit codes; no LLM."""
import argparse
from pathlib import Path
import shlex
import subprocess
import sys


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--cwd", type=Path, default=Path.cwd())
    parser.add_argument("--check", action="append", required=True, help="One quoted argv command; repeat for each check (no shell expansion).")
    parser.add_argument("--timeout", type=int, default=300, help="Per-command timeout in seconds")
    args = parser.parse_args(argv)
    if args.timeout <= 0 or not args.cwd.is_dir():
        parser.error("Require a positive timeout and an existing --cwd")
    for number, command in enumerate(args.check, 1):
        try:
            parts = shlex.split(command)
            if not parts:
                raise ValueError("empty command")
            print(f"[{number}/{len(args.check)}] {shlex.join(parts)}", flush=True)
            result = subprocess.run(parts, cwd=args.cwd, timeout=args.timeout, check=False)
        except (ValueError, OSError, subprocess.TimeoutExpired) as exc:
            print(f"BLOCKED: {exc}", file=sys.stderr)
            return 1
        if result.returncode:
            print(f"FAIL: check {number}, exit code {result.returncode}", file=sys.stderr)
            return 1
        print("PASS", flush=True)
    print("All specified checks passed. This does not establish complete correctness or authorize merge.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
