# -*- coding: utf-8 -*-
"""证明 build_sop.py 幂等且非破坏：连续跑两次，第二次应 no_change 且文件 sha256 不变。
用法: python tools/check_idempotent.py -> 末行 RESULT: PASS/FAIL
"""
import hashlib, os, subprocess, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
JSON = os.path.join(ROOT, "sop", "renewal-warning.json")
BUILD = os.path.join(ROOT, "tools", "build_sop.py")
PY = sys.executable

def sha256(path):
    return hashlib.sha256(open(path, "rb").read()).hexdigest()

errors = []
before = sha256(JSON)
print("sha256_before=", before[:12])

# 第一次：允许 wrote 或 no_change，要求 exit 0
p1 = subprocess.run([PY, BUILD], cwd=ROOT, capture_output=True, text=True)
print("run1_exit=", p1.returncode)
print("run1_out=", p1.stdout.strip().replace("\n", " | "))
if p1.returncode != 0:
    errors.append("run1 exit != 0")

after1 = sha256(JSON)
print("sha256_after1=", after1[:12])
if after1 != before:
    errors.append("第一次运行后文件变化（应稳定）")

# 第二次：必须 no_change，exit 0，sha 不变（比较用全值，仅打印前 12 位避免落 40+ 位哈希）
p2 = subprocess.run([PY, BUILD], cwd=ROOT, capture_output=True, text=True)
print("run2_exit=", p2.returncode)
print("run2_out=", p2.stdout.strip().replace("\n", " | "))
if p2.returncode != 0:
    errors.append("run2 exit != 0")
if "no_change" not in p2.stdout:
    errors.append("第二次运行未输出 no_change（不幂等）")

after2 = sha256(JSON)
print("sha256_after2=", after2[:12])
if after2 != before:
    errors.append("第二次运行后文件 sha256 与首次不同（破坏性写入）")

# 无残留 .tmp
tmp = JSON + ".tmp"
print("tmp_leftover=", os.path.exists(tmp))
if os.path.exists(tmp):
    errors.append("残留 .tmp 临时文件")

ok = (len(errors) == 0)
print("idempotent=", str(ok).lower())
print("RESULT:", "PASS" if ok else "FAIL")
if errors:
    for e in errors:
        print(" - ", e)
sys.exit(0 if ok else 1)