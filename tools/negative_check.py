
# -*- coding: utf-8 -*-
"""反向对照：故意改坏 -> 必须变红 -> 还原 -> 全绿，证明 check_sop 不是空跑。
用法: python tools/negative_check.py
末行 RESULT: PASS 表示反向对照全部符合预期。
"""
import json, os, shutil, subprocess, sys, tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PY = sys.executable
CHECK = os.path.join(ROOT, "tools", "check_sop.py")
JSON_SRC = os.path.join(ROOT, "sop", "renewal-warning.json")
TPL_SRC = os.path.join(ROOT, "templates", "value-review.md")

def run_check(json_path, tpl_path):
    env = dict(os.environ)
    env["SOP_JSON_PATH"] = json_path
    env["SOP_TPL_PATH"] = tpl_path
    p = subprocess.run([PY, CHECK], capture_output=True, text=True, env=env)
    return p.returncode, p.stdout

def copy_to(tmp):
    jp = os.path.join(tmp, "renewal-warning.json")
    tp = os.path.join(tmp, "value-review.md")
    shutil.copyfile(JSON_SRC, jp)
    shutil.copyfile(TPL_SRC, tp)
    return jp, tp

results = []
def expect(label, mutate, want_red=True):
    tmp = tempfile.mkdtemp()
    try:
        jp, tp = copy_to(tmp)
        mutate(jp, tp)
        rc, out = run_check(jp, tp)
        last = [l for l in out.strip().splitlines() if l.strip()][-1]
        red = (rc != 0)
        ok = (red == want_red)
        results.append(ok)
        print("[%s] %s -> exit=%d last=%r (%s)" % (
            "OK" if ok else "BAD", label, rc, last,
            "变红符合预期" if ok and want_red else ("全绿符合预期" if ok else "不符合预期")))
    finally:
        shutil.rmtree(tmp, ignore_errors=True)

def m_drop90(jp, tp):
    d = json.load(open(jp, encoding="utf-8"))
    d["nodes"] = [n for n in d["nodes"] if n.get("offset_days") != 90]
    json.dump(d, open(jp, "w", encoding="utf-8"), ensure_ascii=False, indent=2)

def m_drop_source(jp, tp):
    txt = open(tp, encoding="utf-8").read()
    # 抹掉「商机数」所在块的「来源：」标注
    txt = txt.replace("- 来源：opportunities 表（商机表），字段 member_id、stage、created_at", "- 数据来源略")
    open(tp, "w", encoding="utf-8").write(txt)

def m_drop_health(jp, tp):
    d = json.load(open(jp, encoding="utf-8"))
    d.pop("health_gate", None)
    json.dump(d, open(jp, "w", encoding="utf-8"), ensure_ascii=False, indent=2)

# 1) 删 90 天节点 -> AC1 红
expect("删除 90 天节点", m_drop90, want_red=True)
# 2) 抹掉模板某指标「来源：」 -> AC2 红
expect("抹掉商机数来源标注", m_drop_source, want_red=True)
# 3) 删 health_gate -> AC3 红
expect("删除 health_gate", m_drop_health, want_red=True)
# 4) 原始文件不改 -> 全绿
expect("原始文件不改", lambda jp, tp: None, want_red=False)

allok = all(results)
print("negative cases: %d/%d expected" % (sum(1 for r in results if r), len(results)))
print("RESULT:", "PASS" if allok else "FAIL")
sys.exit(0 if allok else 1)
