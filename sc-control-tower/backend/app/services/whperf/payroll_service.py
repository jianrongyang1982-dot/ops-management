"""工资测算（预览）服务 —— 三段式工资第一版占位实现。

公式（v1.2 定稿部分）：
    Pool        = 配送额 × k0
    岗位工资(e) = 岗位工资标准(grade(e))           # 分级固定额，池内先取
    WageTotal   = Σ 实际在岗员工岗位工资
    PerfPool    = Pool − WageTotal
    绩效分配     ：按岗位作业量计件（个人岗/组岗），kᵢ 取自 ucsdb.ent_post.coefficient
    月工资      = 基本工资(池外) + 岗位工资(池内) + 绩效(池内余额)

⚠️ 现状：员工在职名单、考勤、作业量等明细表尚未建立/确认，本服务只做「测算前设置预览」，
    输出绩效池、岗位级别工资表、岗位系数表与待确认清单，不产出个人明细工资。
"""
from __future__ import annotations

from typing import Any, Dict, Optional

from . import coefficient_service, month_pool_service, position_grade_service
from .common import num, s


def preview(bu_code: str, period: str, delivery_amount: Optional[float] = None) -> Dict[str, Any]:
    """测算前预览：池金额、岗位级别工资表、岗位系数表、待确认项。

    delivery_amount 传入则用其试算，否则从 wh_perf_month_pool 读取当月的配送额与 k0。
    """
    pool_info: Dict[str, Any] = {}
    if delivery_amount is not None:
        pool_info = month_pool_service.preview(bu_code, delivery_amount)
    else:
        rows = month_pool_service.list_items(period=s(period), bu_code=s(bu_code)).get("items", [])
        if rows:
            r = rows[0]
            pool_info = {"bu_code": s(r.get("bu_code")), "delivery_amount": num(r.get("delivery_amount")),
                         "k0": num(r.get("k0")), "pool_amount": num(r.get("pool_amount"))}
        else:
            pool_info = {"bu_code": s(bu_code), "delivery_amount": 0, "k0": 0,
                         "pool_amount": 0, "note": "当月绩效池未生成，请先在「月度绩效池」录入或同步"}

    grades = position_grade_service.list_items().get("items", [])
    coeffs = coefficient_service.list_items().get("items", [])

    pending = [
        "员工在职名单（WH/P06 岗位下人员）来源待确认",
        "考勤与月度系数（资格×积分兑现）导入字段待确认",
        "各岗位作业量采集口径（个人量/组参与量）待确认",
        "岗位系数 kᵢ 是否需归一化、用于切绩效池还是并入岗位工资待确认",
        "岗位工资五档金额（当前 200/300/500/600/800 为演示值）待业务方定",
    ]
    return {
        "bu_code": s(bu_code),
        "period": s(period),
        "pool": pool_info,
        "position_wage_grades": grades,
        "position_coefficients": coeffs,
        "pending": pending,
        "ready": False,
        "message": "测算设置为预览版；完成上述待确认项并建立员工/考勤/作业量表后启用正式测算。",
    }
