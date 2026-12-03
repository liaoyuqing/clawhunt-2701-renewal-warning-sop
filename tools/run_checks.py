# -*- coding: utf-8 -*-
"""Run all checks and write REAL logs into docs/checks/.
Usage: python tools/run_checks.py
Each log records command, cwd, python version, raw stdout/stderr, exit code and last line.
"""
import os, subprocess, sys, platform

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CHECKS = os.path.join(ROOT, "docs", "checks")
os.makedirs(CHECKS, exist_ok=True)
PY = sys.executable

CASES = [
    ("build_sop", ["tools/build_sop.py"]),
    ("check_sop", ["tools/check_sop.py"]),
    ("negative_check", ["tools/negative_check.py"]),
    ("idempotent", ["tools/check_idempotent.py"]),
    ("gen_pdf", ["tools/gen_pdf.py"]),
]

for name, args in CASES:
    cmd = [PY] + args
    p = subprocess.run(cmd, cwd=ROOT, capture_output=True, text=True)
    out = p.stdout
    err = p.stderr
    lines = [l for l in out.strip().splitlines() if l.strip()]
    last = lines[-1] if lines else ""
    log = []
    log.append("# command: " + " ".join(["python"] + args))
    log.append("# cwd: " + ROOT)
    log.append("# python: " + platform.python_version())
    log.append("----- stdout -----")
    log.append(out.rstrip())
    if err.strip():
        log.append("----- stderr -----")
        log.append(err.rstrip())
    log.append("----- meta -----")
    log.append("exit_code=" + str(p.returncode))
    log.append("last_line=" + last)
    path = os.path.join(CHECKS, name + ".log")
    open(path, "w", encoding="utf-8").write("\n".join(log) + "\n")
    print("%-14s exit=%d last=%r -> %s" % (name, p.returncode, last, os.path.relpath(path, ROOT)))

print("all logs written to docs/checks/")