
# -*- coding: utf-8 -*-
"""续约预警 SOP 机检脚本：把 AC1/AC2/AC3 变成断言。
用法: python tools/check_sop.py
末行输出 RESULT: PASS 或 RESULT: FAIL；退出码 0=PASS / 1=FAIL。
"""
import json, os, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
# 支持环境变量覆盖路径，供 negative_check.py 在临时副本上做反向对照
JSON_PATH = os.environ.get("SOP_JSON_PATH") or os.path.join(ROOT, "sop", "renewal-warning.json")
TPL_PATH = os.environ.get("SOP_TPL_PATH") or os.path.join(ROOT, "templates", "value-review.md")

REQUIRED_NODE_FIELDS = ["offset_days", "stage", "role", "required_outputs",
                        "system_reminder", "actions", "escalation"]
METRICS = ["连接数", "活动参与次数", "商机数", "能力卡曝光量"]

errors = []
def fail(msg):
    errors.append(msg)
    print("FAIL:", msg)

def is_nonempty_str(v):
    return isinstance(v, str) and v.strip() != ""

# ---------- 载入 ----------
sop = None
try:
    with open(JSON_PATH, encoding="utf-8") as f:
        sop = json.load(f)
    print("json_load=ok")
except Exception as e:
    fail("JSON 无法解析: %r" % (e,))

tpl_text = ""
try:
    with open(TPL_PATH, encoding="utf-8") as f:
        tpl_text = f.read()
    print("template_load=ok")
except Exception as e:
    fail("模板无法读取: %r" % (e,))

# ---------- AC1：节点覆盖 90/60/30/15，每节点岗位与输出 ----------
nodes_ok = False
roles_ok = False
outputs_ok = False
if isinstance(sop, dict):
    nodes = sop.get("nodes", [])
    offsets = [n.get("offset_days") for n in nodes if isinstance(n, dict)]
    nodes_ok = (len(nodes) == 4 and sorted(offsets) == [15, 30, 60, 90])
    print("nodes=%d offsets=%s" % (len(nodes), offsets))
    if not nodes_ok:
        fail("AC1: 节点不是恰为 90/60/30/15 四个，实际 offsets=%s" % (offsets,))

    roles_ok = True
    outputs_ok = True
    for n in nodes:
        off = n.get("offset_days")
        # 必填字段齐全
        for fld in REQUIRED_NODE_FIELDS:
            if fld not in n:
                fail("AC1: 节点 %s 缺字段 %s" % (off, fld))
                if fld == "role":
                    roles_ok = False
                if fld == "required_outputs":
                    outputs_ok = False
        if not is_nonempty_str(n.get("role")):
            roles_ok = False
            fail("AC1: 节点 %s role 为空" % (off,))
        ro = n.get("required_outputs")
        if not isinstance(ro, list) or len(ro) < 1:
            outputs_ok = False
            fail("AC1: 节点 %s required_outputs 少于 1 条" % (off,))
        if not isinstance(n.get("actions"), list) or len(n.get("actions")) < 1:
            fail("AC1: 节点 %s actions 为空" % (off,))
        if not is_nonempty_str(n.get("system_reminder")):
            fail("AC1: 节点 %s system_reminder 为空" % (off,))
        if not isinstance(n.get("escalation"), dict):
            fail("AC1: 节点 %s escalation 非对象" % (off,))
    print("nodes=4 roles_ok=%s outputs_ok=%s" % (str(roles_ok).lower(), str(outputs_ok).lower()))

# ---------- AC2：模板四项数据均出现且带「来源：」 ----------
metrics_ok = 0
sourced_ok = 0
if tpl_text:
    # 按「### n. 指标名」分块，检查块内是否含来源标注
    import re
    sections = re.split(r"\n###\s+", tpl_text)
    for m in METRICS:
        # 指标名出现
        if m in tpl_text:
            metrics_ok += 1
        # 找到该指标所在块，判断块内是否有「来源：」
        found_source = False
        for sec in sections:
            if m in sec.split("\n")[0]:
                if "来源：" in sec:
                    found_source = True
                break
        if found_source:
            sourced_ok += 1
        else:
            fail("AC2: 指标【%s】缺少「来源：」标注" % m)
    print("metrics=%d sourced=%d" % (metrics_ok, sourced_ok))
    if metrics_ok != 4 or sourced_ok != 4:
        fail("AC2: 指标未全部出现或未全部标注来源")

# ---------- AC3：health_gate 存在 + threshold 数值 + early_actions>=2 ----------
hg_ok = False
threshold_val = None
if isinstance(sop, dict):
    hg = sop.get("health_gate")
    if not isinstance(hg, dict):
        fail("AC3: 缺 health_gate 段")
    else:
        thr = hg.get("threshold")
        ea = hg.get("early_actions")
        thr_ok = isinstance(thr, (int, float)) and not isinstance(thr, bool)
        ea_ok = isinstance(ea, list) and len(ea) >= 2
        hg_ok = thr_ok and ea_ok
        threshold_val = thr
        if not thr_ok:
            fail("AC3: health_gate.threshold 非数值")
        if not ea_ok:
            fail("AC3: health_gate.early_actions 少于 2 条")
    print("health_gate=%s threshold=%s" % (str(hg_ok).lower(), threshold_val))

# ---------- AC4：每个节点 output_sample 含「来源」二字 ----------
sample_ok = 0
sample_total = 0
if isinstance(sop, dict):
    snodes = sop.get("nodes", [])
    sample_total = len(snodes)
    for n in snodes:
        o = n.get("output_sample", "")
        if isinstance(o, str) and "来源" in o:
            sample_ok += 1
        else:
            fail("AC4: 节点 %s output_sample 缺「来源」" % (n.get("offset_days"),))
    print("output_samples_sourced=%d/%d" % (sample_ok, sample_total))

# ---------- 汇总 ----------
sample_all_ok = (sample_total == 4 and sample_ok == 4)
passed = (nodes_ok and roles_ok and outputs_ok and metrics_ok == 4
          and sourced_ok == 4 and hg_ok and sample_all_ok and not errors)
print("checks: ac1=%s ac2=%s ac3=%s ac4=%s errors=%d" % (
    str(nodes_ok and roles_ok and outputs_ok).lower(),
    str(metrics_ok == 4 and sourced_ok == 4).lower(),
    str(hg_ok).lower(), str(sample_all_ok).lower(), len(errors)))
print("RESULT:", "PASS" if passed else "FAIL")
sys.exit(0 if passed else 1)
