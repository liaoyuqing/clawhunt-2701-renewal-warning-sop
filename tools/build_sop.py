
# -*- coding: utf-8 -*-
"""生成续约预警 SOP 节点 JSON（可复现）。
用法: python tools/build_sop.py
输出: sop/renewal-warning.json
"""
import json, os, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "sop", "renewal-warning.json")

sop = {
    "sop_id": "S1-SOP-013",
    "title": "续约预警 SOP：90 / 60 / 30 / 15 天节点动作",
    "version": "1.0.0",
    "phase": "Stage i 蓝图与命名",
    "module": "首批 SOP 草案",
    "domain": "会员空间平台 / 会员续约运营",
    "amount_unit": "fen",
    "currency": "CNY",
    "scope": "会员会籍或租约到期前的续约预警：到期前 90 / 60 / 30 / 15 天四个节点，以及会员健康分低于阈值时提前介入的规则。",
    "trigger_definition": {
        "anchor_field": "membership.expire_at / lease.end_date",
        "anchor_rule": "以会员会籍到期日或租约结束日中较早的一天为到期基准日 expire_date",
        "node_trigger": "expire_date - offset_days 当日 00:00 由定时任务生成节点待办，09:00 推送到工作台",
        "timezone": "Asia/Shanghai",
        "dedup_key": "member_id + expire_date + offset_days，同一节点同一到期日只生成一次",
    },
    "roles": [
        {"code": "member_manager", "name": "会员经理", "duty": "主责 90 / 60 / 30 天节点的价值回顾与续约沟通，发起续约意向确认"},
        {"code": "renewal_advisor", "name": "续约顾问", "duty": "在 30 天节点依据价目档位生成正式报价单并跟进签约"},
        {"code": "ops_supervisor", "name": "运营主管", "duty": "接收 15 天未确认的升级，接手高风险续约并做最终处置"},
        {"code": "system", "name": "系统", "duty": "自动汇总价值数据、按到期日生成节点待办、发送站内信/短信提醒"},
    ],
    "health_gate": {
        "metric": "member_health_score",
        "label": "会员健康分",
        "scale": "0-100 整数",
        "threshold": 60,
        "comparison": "lt",
        "evaluation_window_days": 30,
        "data_source": "member_health_snapshot（会员健康分快照表，由会员数据中台每日 06:00 计算并落库）",
        "notify_roles": ["member_manager", "ops_supervisor"],
        "dedup": "同一会员同一 30 天窗口内健康分跌破阈值只触发一次提前介入",
        "early_actions": [
            {"code": "EARLY_REVIEW", "desc": "立即把 90 天节点的价值回顾动作提前执行，不等系统到期，向会员输出本期价值数据（给数据、不给价格）", "owner": "member_manager", "sla_hours": 48},
            {"code": "SERVICE_RECOVERY", "desc": "会员经理 3 个工作日内提交《服务补救计划》，针对健康分下降维度（资源连接/活动参与/商机转化）逐项给整改动作", "owner": "member_manager", "sla_hours": 72},
            {"code": "SUPERVISOR_ALERT", "desc": "站内信 + 短信通知运营主管，纳入本周续约风险清单复盘", "owner": "ops_supervisor", "sla_hours": 24},
        ],
    },
    "nodes": [
        {
            "offset_days": 90,
            "stage": "价值回顾（给数据、不给价格）",
            "role": "会员经理",
            "role_code": "member_manager",
            "entry_condition": "到期基准日 expire_date - 90 天当日 00:00 系统生成待办，09:00 推送工作台",
            "purpose": "用系统汇总的本期价值数据向会员证明平台价值，为后续续约沟通铺垫；本节点只呈现数据，不出报价。",
            "actions": [
                "打开《价值回顾报告》模板，由系统自动填入本期连接数、活动参与次数、商机数、能力卡曝光量四项数据",
                "核对四项数据与会员实际活动是否相符，对异常项（如连接数为 0）在报告备注说明原因",
                "与会员经理上级或运营确认本期需重点讲述的 2-3 个价值亮点",
                "预约会员方负责人进行 30-45 分钟价值回顾沟通（线上或到访），现场逐项讲解报告",
                "沟通后 1 个工作日内完成回顾纪要，标记会员关注点与潜在顾虑",
            ],
            "required_outputs": [
                {"name": "《价值回顾报告》", "template": "templates/value-review.md", "desc": "含本期连接数、活动参与次数、商机数、能力卡曝光量四项系统汇总数据及统计口径"},
                {"name": "价值回顾沟通纪要", "desc": "记录沟通时间、参与人、讲解的价值亮点、会员关注点与顾虑（填写示例见本文档 output_sample）"},
            ],
            "output_sample": "价值回顾报告：本期连接数 37 次（来源 connections 表）；活动参与 12 次（event_checkin 表）；商机数 5 个（opportunities 表）；能力卡曝光量 1,860 次（capability_card_impression 表）。沟通纪要：2026-09-08 与会员 A 负责人线上沟通 40 分钟，会员关注「商机质量」与「活动频次」。",
            "system_reminder": "到期前 90 天 09:00 生成工作台待办「续约预警-90天-价值回顾」；站内信通知会员经理；T+3 日未完成则每日 09:00 重复提醒，T+7 日抄送运营主管。",
            "escalation": {"trigger": "超过 T+7 日仍未完成价值回顾", "escalate_to": "运营主管", "note": "仅进度催办，不改变节点内容"},
        },
        {
            "offset_days": 60,
            "stage": "续约沟通（发起续约意向沟通）",
            "role": "会员经理",
            "role_code": "member_manager",
            "entry_condition": "到期基准日 expire_date - 60 天当日 00:00 系统生成待办，09:00 推送工作台",
            "purpose": "基于 90 天价值回顾，主动发起续约沟通，探明会员续约意愿与决策链，形成意向初判。",
            "actions": [
                "回看 90 天节点《价值回顾报告》与沟通纪要，整理续约沟通要点",
                "与会员方对接人预约续约意向沟通，确认续约决策人、预算周期与决策流程",
                "沟通中记录会员续约意愿（高/中/低）、主要顾虑与竞品情况",
                "针对顾虑给出平台层面的应对方案框架（不含具体价格）",
                "填写《续约沟通记录》并给出续约意向初判，同步到会员卡片与工作台",
            ],
            "required_outputs": [
                {"name": "《续约沟通记录》", "desc": "含沟通时间、决策人、续约意愿评级（高/中/低）、主要顾虑、竞品情况"},
                {"name": "续约意向初判", "desc": "高/中/低三档之一，作为 30 天是否进入报价的前置判断（填写示例见 output_sample）"},
            ],
            "output_sample": "续约沟通记录：2026-10-08 与会员 A 决策人面谈；续约意愿=中；顾虑=商机转化慢、希望增加行业专场活动；竞品=某本地场地。意向初判=中（建议 30 天节点进入报价并附行业专场权益）。数据来源：member_followup（会员跟进记录表），决策人信息来自 member_contact（会员联系人表）。",
            "system_reminder": "到期前 60 天 09:00 生成工作台待办「续约预警-60天-续约沟通」；站内信 + 短信通知会员经理；T+5 日未完成每日提醒。",
            "escalation": {"trigger": "会员明确表示不再续约或超过 T+7 日未完成沟通", "escalate_to": "运营主管", "note": "不再续约的会员转入流失挽回流程"},
        },
        {
            "offset_days": 30,
            "stage": "确认续约意向并生成报价",
            "role": "会员经理（确认意向）+ 续约顾问（生成报价）",
            "role_code": "member_manager+renewal_advisor",
            "entry_condition": "到期基准日 expire_date - 30 天当日 00:00 系统生成待办，09:00 推送会员经理与续约顾问",
            "purpose": "确认会员续约意向，依据价目档位生成正式报价单并推动签约。",
            "actions": [
                "会员经理向会员确认续约意向，得到明确「确认续约 / 待定 / 放弃」反馈",
                "续约顾问依据会员所属档位与 60 天沟通记录，按价目表生成续约报价单（金额以分为单位存整数）",
                "报价单需列明会籍/租约周期、服务内容、金额（分）、付款方式与有效期",
                "向会员发送报价单，约定签约时间",
                "如会员对价格有异议，记录议价诉求并回传运营主管审批，不得擅自突破价格下限",
            ],
            "required_outputs": [
                {"name": "《续约意向确认单》", "desc": "含最终意向（确认续约/待定/放弃）、确认时间、确认人"},
                {"name": "《续约报价单》", "desc": "含档位、周期、服务内容、金额（分）、付款方式、报价有效期（填写示例见 output_sample）"},
            ],
            "output_sample": "续约报价单：档位=标准会员；周期=2026-12-01 至 2027-11-30；服务=基础资源对接 + 每月 2 场行业活动；金额=1800000 分（=18000.00 元）；付款=年付；有效期=15 天。意向确认单：确认续约，2026-11-08 由会员 A 采购负责人确认。数据来源：membership（会籍表）与 price_tier（价目档位表），金额以分为单位。",
            "system_reminder": "到期前 30 天 09:00 生成工作台待办「续约预警-30天-确认意向并报价」，同时通知会员经理与续约顾问；报价单生成后触发「15 天未确认」倒计时。",
            "escalation": {"trigger": "会员对报价有重大异议或要求突破价格下限", "escalate_to": "运营主管", "note": "价格审批走运营主管，不得自行让价"},
        },
        {
            "offset_days": 15,
            "stage": "未确认升级（升级运营主管接手）",
            "role": "会员经理（发起）→ 运营主管（接手）",
            "role_code": "member_manager->ops_supervisor",
            "entry_condition": "到期基准日 expire_date - 15 天当日，若续约意向仍未「确认续约」，系统自动触发升级",
            "purpose": "对 30 天节点报价后仍迟迟未确认续约意向的会员，升级到运营主管接手，避免到期流失。",
            "actions": [
                "系统检测到 15 天节点续约意向非「确认续约」，自动生成《续约升级单》",
                "会员经理填写升级说明：已做动作、会员顾虑、报价反馈、建议处置方案",
                "运营主管 2 个工作日内介入，直接联系会员决策人做最后沟通，可给出授权范围内的挽留权益",
                "运营主管决定最终处置：签约 / 延期 / 放弃，并回填升级单闭环",
            ],
            "required_outputs": [
                {"name": "《续约升级单》", "desc": "含升级原因、会员顾虑、已做动作、建议处置方案"},
                {"name": "运营主管接手处理记录", "desc": "含介入时间、最终处置结论（签约/延期/放弃）、后续跟进人"},
            ],
            "output_sample": "续约升级单：会员 A 报价后 15 天未确认，顾虑=预算收紧；已做动作=报价 + 2 次跟进；建议=给 3 个月分期或赠送 1 场行业专场。运营主管处置：提供分期方案，会员确认续约，跟进人=会员经理。数据来源：renewal_escalation（续约升级单表），会员与报价信息取自 membership 与 renewal_quote。",
            "system_reminder": "到期前 15 天 09:00，系统判定 renewal_intent != confirmed 时生成升级待办，站内信 + 短信同时通知会员经理与运营主管；运营主管 T+2 工作日未接手则升级提醒。",
            "escalation": {
                "trigger": "15 天节点续约意向仍未确认（renewal_intent != confirmed）",
                "escalate_to": "运营主管",
                "escalation_script": "「您好，会员【会员名】会籍将于【到期日】到期，30 天节点已报价但至今未确认续约，涉及金额【报价分/100】元，请您接手做最终沟通。」",
                "takeover": "升级后由运营主管接手最终处置，会员经理转为配合角色，直至签约或放弃闭环",
            },
        },
    ],
    "config": {
        "note": "SOP 阈值类配置从环境变量读取，缺失即抛 ConfigError（fail-closed）；需求原文明确的默认值除外。",
        "items": [
            {"key": "RENEWAL_HEALTH_THRESHOLD", "env": "RENEWAL_HEALTH_THRESHOLD", "type": "int", "default": 60, "source": "需求示例阈值 <60 分，本 SOP 取 60", "required": False},
            {"key": "RENEWAL_SOP_TIMEZONE", "env": "RENEWAL_SOP_TIMEZONE", "type": "str", "default": "Asia/Shanghai", "required": False},
        ],
    },
}

def main():
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    text = json.dumps(sop, ensure_ascii=False, indent=2, sort_keys=True) + "\n"
    data = text.encode("utf-8")
    # 幂等 + 非破坏：内容字节相同则不动文件
    if os.path.exists(OUT):
        with open(OUT, "rb") as f:
            if f.read() == data:
                print("no_change:", OUT)
                print("nodes", [n["offset_days"] for n in sop["nodes"]])
                return
    # 原子替换：先写 .tmp 再 os.replace，避免半截文件
    tmp = OUT + ".tmp"
    with open(tmp, "wb") as f:
        f.write(data)
    os.replace(tmp, OUT)
    print("wrote", OUT)
    print("nodes", [n["offset_days"] for n in sop["nodes"]])

if __name__ == "__main__":
    main()
