#!/usr/bin/env python3
"""Run explicitly supplied project checks sequentially, with real exit codes; no LLM."""
import argparse
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import shlex
import subprocess
import sys
import time


def utc_now():
    return datetime.now(timezone.utc).isoformat()


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--cwd", type=Path, default=Path.cwd())
    parser.add_argument("--check", action="append", required=True, help="One quoted argv command; repeat for each check (no shell expansion)")
    parser.add_argument("--timeout", type=int, default=300, help="Per-command timeout in seconds")
    parser.add_argument("--report", type=Path, help="Optional NEW JSON evidence file; commands/exits/durations only, not stdout/stderr")
    args = parser.parse_args(argv)
    if args.timeout <= 0 or not args.cwd.is_dir():
        parser.error("Require a positive timeout and an existing --cwd")
    try:
        commands = [shlex.split(command) for command in args.check]
        if any(not command for command in commands):
            raise ValueError("empty command")
    except ValueError as exc:
        print(f"BLOCKED: {exc}", file=sys.stderr)
        return 1
    # Reserve the exact report before running anything; never overwrite an old report.
    report_file = None
    if args.report:
        try:
            fd = os.open(args.report, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
            report_file = os.fdopen(fd, "w", encoding="utf-8")
        except OSError as exc:
            print(f"BLOCKED: Cannot create new report: {exc}", file=sys.stderr)
            return 1
    report = {
        "cwd": str(args.cwd.resolve()), "started_at": utc_now(), "status": "BLOCKED",
        "checks": [{"argv": cmd, "status": "NOT RUN", "exit_code": None, "duration_seconds": None} for cmd in commands],
    }
    try:
        for i, parts in enumerate(commands):
            check = report["checks"][i]
            print(f"[{i+1}/{len(commands)}] {shlex.join(parts)}", flush=True)
            start = time.monotonic()
            try:
                result = subprocess.run(parts, cwd=args.cwd, timeout=args.timeout, check=False)
            except KeyboardInterrupt:
                check.update(status="BLOCKED", reason="KeyboardInterrupt")
                raise
            except (OSError, subprocess.TimeoutExpired) as exc:
                check.update(status="BLOCKED", reason=type(exc).__name__)
                print(f"BLOCKED: {exc}", file=sys.stderr)
                break
            else:
                check.update(exit_code=result.returncode, status="PASS" if result.returncode == 0 else "FAIL")
                if result.returncode:
                    report["status"] = "FAIL"
                    print(f"FAIL: check {i+1}, exit code {result.returncode}", file=sys.stderr)
                    break
                print("PASS", flush=True)
            finally:
                check["duration_seconds"] = round(time.monotonic() - start, 3)
        else:
            report["status"] = "PASS"
    except KeyboardInterrupt:
        print("BLOCKED: Interrupted; inspect running processes and workspace before retry.", file=sys.stderr)
    finally:
        report["finished_at"] = utc_now()
        if report_file:
            try:
                with report_file:
                    json.dump(report, report_file, indent=2)
                    report_file.write("\n")
                print(f"Evidence: {args.report}")
            except OSError as exc:
                report["status"] = "BLOCKED"
                print(f"BLOCKED: Could not write report: {exc}", file=sys.stderr)
    if report["status"] != "PASS":
        return 1
    print("All specified checks passed. This does not establish complete correctness or authorize merge.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
