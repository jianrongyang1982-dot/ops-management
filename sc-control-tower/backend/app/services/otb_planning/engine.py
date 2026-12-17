"""
MMS OTB 编制 · 权威公式引擎

纯计算、无 IO。关键口径与终版 HTML 原型一致：
- 含税 AED(万元) = 原币 × 汇率 × (1 + 税率/100) / 10000
- 季度拆月：月值 = 季值 × 该月销售目标 / 该季三个月销售目标之和，末月配平
- 品类占比每季合计 100%；新品比例为各品类自身新品占比（0–100%，跨品类不求和到 100%）；老品比例 = 100 - 新品比例
"""
from __future__ import annotations

import math
from typing import Any, Dict, List, Sequence

MONTHS = ["JAN", "FEB", "MAR", "APR", "MAY", "JUN",
          "JUL", "AUG", "SEP", "OCT", "NOV", "DEC"]

QUARTER_MONTHS = {
    1: ["JAN", "FEB", "MAR"],
    2: ["APR", "MAY", "JUN"],
    3: ["JUL", "AUG", "SEP"],
    4: ["OCT", "NOV", "DEC"],
}

# OTB 采购折算系数：采购总值 = 销售 × 比例 ÷ 售罄率 ÷ 折扣率
# 售罄率/折扣率默认 75% / 95%，实际计算优先取 OTB 参数维护（OTB_param_setting）按财年×BU 的值；
# 下列常量仅作缺省回退（与 OTB_param_setting 默认值一致）。
SELL_THROUGH = 0.75
DISCOUNT = 0.95
PURCHASE_DENOM = SELL_THROUGH * DISCOUNT


def r1(x: Any) -> float:
    v = float(x or 0)
    return math.floor(v * 10 + 0.5) / 10.0


def r2(x: Any) -> float:
    v = float(x or 0)
    return math.floor(v * 100 + 0.5) / 100.0


def r3(x: Any) -> float:
    """金额统一保留 3 位小数（门店/国家/总销售目标与含税 AED 万元口径）。"""
    v = float(x or 0)
    return math.floor(v * 1000 + 0.5) / 1000.0


def num(x: Any) -> float:
    try:
        v = float(x)
        return v if math.isfinite(v) else 0.0
    except (TypeError, ValueError):
        return 0.0


def aed_wan(amount: Any, rate: Any, tax_rate: Any) -> float:
    """原币未税金额 → 含税 AED 万元（3 位小数）。"""
    return r3(num(amount) * num(rate) * (1 + num(tax_rate) / 100.0) / 10000.0)


def purchase_denom(sell_through_pct: Any = None, discount_pct: Any = None) -> float:
    """售罄率 × 折扣率 折算系数。

    两者均按**百分比**传入（如 75 / 95 → 0.75 × 0.95 = 0.7125）。缺省或非正时回退默认 75% / 95%。
    """
    st = num(sell_through_pct) if sell_through_pct is not None else 75.0
    dc = num(discount_pct) if discount_pct is not None else 95.0
    if st <= 0:
        st = 75.0
    if dc <= 0:
        dc = 95.0
    return (st / 100.0) * (dc / 100.0)


def purchase_value(sales: Any, ratio_pct: Any, sell_through_pct: Any = None, discount_pct: Any = None) -> float:
    """季度**新品**采购总值 = 季度销售总值 × 新品比例% ÷ 售罄率 ÷ 折扣率（保留 1 位小数）。

    售罄率/折扣率取 OTB 参数（百分比）；缺省按 75 / 95。
    """
    denom = purchase_denom(sell_through_pct, discount_pct)
    return r1(num(sales) * num(ratio_pct) / 100.0 / denom)


def old_purchase_value(sales: Any, ratio_pct: Any) -> float:
    """季度**老品**采购总值 = 季度销售 × 老品比例%（= 季度销售 − 新品销售；**不除售罄率/折扣率**）。"""
    return r1(num(sales) * num(ratio_pct) / 100.0)


def spread(quarter_value: Any, month_values: Sequence[Any]) -> List[float]:
    """按三个月权重拆季，末月吸收尾差，保证三个月之和严格等于季值。"""
    q = num(quarter_value)
    base = [num(v) for v in month_values]
    if len(base) != 3:
        base = [1.0, 1.0, 1.0]
    total = sum(base)
    if total <= 0:
        base = [1.0, 1.0, 1.0]
        total = 3.0
    a = r1(q * base[0] / total)
    b = r1(q * base[1] / total)
    return [a, b, r1(q - a - b)]


def quarterly(months: Sequence[Any]) -> List[float]:
    m = [num(v) for v in months]
    m += [0.0] * (12 - len(m))
    return [r1(sum(m[3 * q:3 * q + 3])) for q in range(4)]


def normalize_shares(weights: Sequence[Any]) -> List[float]:
    """按权重归一化到 100%，末位吸收尾差。"""
    w = [max(0.0, num(v)) for v in weights]
    total = sum(w)
    if total <= 0:
        return [r2(100.0 / len(w))] * len(w) if w else []
    out = [r2(v / total * 100.0) for v in w[:-1]]
    out.append(r2(100.0 - sum(out)))
    return out


def monthly_weights_from_targets(targets: Sequence[Dict[str, Any]]) -> List[List[float]]:
    """按国家含税目标的 12 个月值生成每季三个月权重。"""
    months = [0.0] * 12
    for row in targets:
        for i in range(12):
            months[i] += num(row.get(f"m{i + 1}_aed") or row.get(f"m{i + 1}") or 0)
    return [[months[3 * q + j] for j in range(3)] for q in range(4)]


def init_sales_split_lines(
    categories: List[Dict[str, Any]],
    total_by_country: Dict[str, List[float]],
    weights: List[List[float]],
    default_shares: Sequence[float] | None = None,
) -> List[Dict[str, Any]]:
    """
    销售目标分解：按 BU+品类生成行，占比可编辑，金额与月值派生。
    total_by_country: {country: [q1,q2,q3,q4]}
    """
    shares = list(default_shares or [100.0 / len(categories)] * len(categories)) if categories else []
    if shares and len(shares) == len(categories):
        shares = normalize_shares(shares)
    lines: List[Dict[str, Any]] = []
    totals = [sum(v[q] for v in total_by_country.values()) for q in range(4)]
    for i, cat in enumerate(categories):
        share = [shares[i]] * 4 if shares else [0.0] * 4
        qvals = [r1(totals[q] * share[q] / 100.0) for q in range(4)]
        line: Dict[str, Any] = {
            "category_id": cat.get("categoryid") or cat.get("category_id") or "",
            "category_name": cat.get("note") or cat.get("category_note") or cat.get("category_name") or "",
            "category_name_en": cat.get("categoryname") or cat.get("category_name_en") or "",
            "sort_no": cat.get("sort_no") or i,
            "annual_target": r1(sum(qvals)),
        }
        for q in range(4):
            line[f"q{q + 1}_share"] = share[q]
            line[f"q{q + 1}"] = qvals[q]
            vals = spread(qvals[q], weights[q])
            for j in range(3):
                line[f"q{q + 1}m{j + 1}"] = vals[j]
        lines.append(line)
    return lines


def init_purchase_split_lines(
    sales_lines: List[Dict[str, Any]],
    new_ratios: Sequence[float] | None = None,
    sell_through_pct: Any = None,
    discount_pct: Any = None,
) -> Dict[str, List[Dict[str, Any]]]:
    """
    采购目标初始化：
    - 表A 新品比例可编辑；年度新品采购目标按季度拆解（新品采购 = 季度销售 × 新品比例 ÷ 售罄率 ÷ 折扣率，系数取 OTB 参数）
    - 表B 老品比例 = 100 - 新品比例；老品采购 = 季度销售 × 老品比例（= 季度销售 − 新品销售，不除系数）
    - 表C 为 A+B 汇总，全部只读
    """
    n = len(sales_lines)
    ratios = list(new_ratios or [30.0] * n)
    if len(ratios) != n:
        ratios = ([ratios[0]] * n) if ratios else ([30.0] * n)

    a_rows: List[Dict[str, Any]] = []
    b_rows: List[Dict[str, Any]] = []
    c_rows: List[Dict[str, Any]] = []
    for i, line in enumerate(sales_lines):
        sales_q = [num(line.get(f"q{q + 1}")) for q in range(4)]
        sales_m = [[num(line.get(f"q{q + 1}m{j + 1}")) for j in range(3)] for q in range(4)]
        annual_sales = num(line.get("annual_target")) or sum(sales_q)
        ratio = ratios[i]
        a: Dict[str, Any] = {
            "category_id": line.get("category_id", ""),
            "category_name": line.get("category_name", ""),
            "category_name_en": line.get("category_name_en", ""),
            "sort_no": line.get("sort_no", i),
            "ratio_q1": ratio, "ratio_q2": ratio, "ratio_q3": ratio, "ratio_q4": ratio,
        }
        b: Dict[str, Any] = dict(a)
        b["ratio_q1"] = b["ratio_q2"] = b["ratio_q3"] = b["ratio_q4"] = r2(100.0 - ratio)
        # 季度新品采购 = 季度销售 × 新品比例 ÷ 售罄率 ÷ 折扣率（系数取 OTB 参数）
        # 季度老品采购 = 季度销售 × 老品比例（不除售罄率/折扣率）
        a_q = [purchase_value(sales_q[q], ratio, sell_through_pct, discount_pct) for q in range(4)]
        b_q = [old_purchase_value(sales_q[q], 100.0 - ratio) for q in range(4)]
        a["annual_target"] = r1(sum(a_q))
        b["annual_target"] = r1(sum(b_q))
        for q in range(4):
            aq, bq = a_q[q], b_q[q]
            a[f"q{q + 1}_total"] = aq
            b[f"q{q + 1}_total"] = bq
            a_vals = spread(aq, sales_m[q])
            b_vals = spread(bq, sales_m[q])
            for j in range(3):
                a[f"q{q + 1}m{j + 1}"] = a_vals[j]
                b[f"q{q + 1}m{j + 1}"] = b_vals[j]
            a[f"q{q + 1}_diff"] = r1(aq - sum(a_vals))
            b[f"q{q + 1}_diff"] = r1(bq - sum(b_vals))
        a["total_diff"] = r1(num(a["annual_target"]) - sum(a_q))
        b["total_diff"] = r1(num(b["annual_target"]) - sum(b_q))
        a_rows.append(a)
        b_rows.append(b)

        c: Dict[str, Any] = {
            "category_id": line.get("category_id", ""),
            "category_name": line.get("category_name", ""),
            "category_name_en": line.get("category_name_en", ""),
            "sort_no": line.get("sort_no", i),
            "annual_target": r1(num(a["annual_target"]) + num(b["annual_target"])),
        }
        c_month_all = 0.0
        for q in range(4):
            c_total = r1(num(a[f"q{q + 1}_total"]) + num(b[f"q{q + 1}_total"]))
            c[f"q{q + 1}_total"] = c_total
            qm_sum = 0.0
            for j in range(3):
                mval = r1(num(a[f"q{q + 1}m{j + 1}"]) + num(b[f"q{q + 1}m{j + 1}"]))
                c[f"q{q + 1}m{j + 1}"] = mval
                qm_sum += mval
            c_month_all += qm_sum
            # 表C 季度差值 = 季度采购总值 − JAN..MAR 汇总（= 表A差值 + 表B差值）
            c[f"q{q + 1}_diff"] = r1(c_total - qm_sum)
        c["total_diff"] = r1(num(c["annual_target"]) - c_month_all)
        c_rows.append(c)

    return {"A": a_rows, "B": b_rows, "C": c_rows}


def parse_position_name(rows: List[Dict[str, Any]]) -> str:
    """从 ucsdb 岗位关联结果中取主岗位名。"""
    for row in rows:
        if num(row.get("ismain")) == 1 and row.get("postname"):
            return str(row["postname"])
    for row in rows:
        if row.get("postname"):
            return str(row["postname"])
    return ""


# ===========================================================================
# 季节模型（任意 N 季 · 按日期区间覆盖的实际月份拆月）
# ===========================================================================
def _to_date(v: Any):
    """把 'YYYY-MM-DD' / date / datetime 统一转成 date，失败返回 None。"""
    import datetime as _dt
    if not v:
        return None
    if isinstance(v, _dt.datetime):
        return v.date()
    if isinstance(v, _dt.date):
        return v
    try:
        return _dt.date.fromisoformat(str(v)[:10])
    except Exception:  # noqa: BLE001
        return None


def season_months(start_date: Any, end_date: Any) -> List[int]:
    """季节覆盖的月份序号（1-12，含首尾）。

    - 有起止日期：取 start 月 ~ end 月；若 end 为某月 1 号且跨月，则不含该月（视为‘到上月末’）。
    - 缺日期：回退为 1/2/3 三个月（兼容）。
    """
    s = _to_date(start_date)
    e = _to_date(end_date)
    if not s or not e:
        return [1, 2, 3]
    sm, em = s.month, e.month
    if e.day == 1 and em > sm:
        em -= 1
    if em < sm:
        em = sm
    return list(range(sm, em + 1))


def spread_n(total: Any, weights: Sequence[Any]) -> List[float]:
    """把 total 按任意长度权重拆分，末项吸收尾差，保证各项之和 = total（1 位小数）。"""
    t = num(total)
    base = [num(w) for w in weights]
    if not base:
        base = [1.0]
    s = sum(base)
    if s <= 0:
        base = [1.0] * len(base)
        s = float(len(base))
    out: List[float] = []
    acc = 0.0
    for w in base[:-1]:
        v = r1(t * w / s)
        out.append(v)
        acc += v
    out.append(r1(t - acc))
    return out


def init_sales_split_season_lines(
    categories: List[Dict[str, Any]],
    monthly_totals: Sequence[Any],
    seasons: List[Dict[str, Any]],
    default_shares: Sequence[float] | None = None,
) -> List[Dict[str, Any]]:
    """销售分解（季节模型）初始化。

    monthly_totals: 12 个月的「各国家合计」目标（含税 AED 万元）。
    seasons: [{season_code, season_year, seq, months:[int,...]}]
    每季各品类按 default_shares 归一化分摊；季节金额 = 该季覆盖月份合计 × 占比。
    """
    mt = [num(v) for v in monthly_totals]
    mt += [0.0] * (12 - len(mt))
    n = len(categories)
    shares = list(default_shares or ([1.0] * n))
    if n and len(shares) != n:
        shares = [1.0] * n
    if n:
        shares = normalize_shares(shares)
    rows: List[Dict[str, Any]] = []
    for i, cat in enumerate(categories):
        row: Dict[str, Any] = {
            "category_id": cat.get("categoryid") or cat.get("category_id") or "",
            "category_name": cat.get("note") or cat.get("category_note") or cat.get("category_name") or "",
            "category_name_en": cat.get("categoryname") or cat.get("category_name_en") or "",
            "sort_no": cat.get("sort_no") or i,
            "seasons": {},
        }
        share = shares[i] if i < len(shares) else 0.0
        for s in seasons:
            months = s.get("months") or [1, 2, 3]
            season_total = sum(mt[m - 1] for m in months if 1 <= m <= 12)
            amount = r1(season_total * share / 100.0)
            mvals = spread_n(amount, [mt[m - 1] if 1 <= m <= 12 else 0.0 for m in months])
            row["seasons"][s["season_code"]] = {"share": r2(share), "amount": amount, "months": mvals}
        rows.append(row)
    return rows


def init_purchase_split_season_lines(
    sales_rows: List[Dict[str, Any]],
    seasons: List[Dict[str, Any]],
    new_ratios: Sequence[float] | None = None,
    sell_through_pct: Any = None,
    discount_pct: Any = None,
) -> Dict[str, List[Dict[str, Any]]]:
    """采购分解（季节模型）初始化，返回 {A,B,C: [ {category..., seasons:{code:{ratio,total,months,diff}}} ]}。

    新品采购 = 季销售 × 新品比例% ÷ 售罄率 ÷ 折扣率；老品 = 季销售 × 老品比例%（不除系数）；C=A+B。
    """
    rows = sales_rows
    n = len(rows)
    ratios = list(new_ratios or ([30.0] * n))
    if n and len(ratios) != n:
        ratios = [ratios[0]] * n if ratios else [30.0] * n
    a_out: List[Dict[str, Any]] = []
    b_out: List[Dict[str, Any]] = []
    c_out: List[Dict[str, Any]] = []
    for i, line in enumerate(rows):
        ratio = ratios[i] if i < len(ratios) else 30.0
        base = {
            "category_id": line.get("category_id", ""),
            "category_name": line.get("category_name", ""),
            "category_name_en": line.get("category_name_en", ""),
            "sort_no": line.get("sort_no", i),
            "seasons": {},
        }
        a = {**base, "seasons": {}}
        b = {**base, "seasons": {}}
        c = {**base, "seasons": {}}
        line_seasons = line.get("seasons") or {}
        for s in seasons:
            code = s["season_code"]
            sv = line_seasons.get(code) or {}
            sales_amount = num(sv.get("amount"))
            sales_months = list(sv.get("months") or [])
            a_total = purchase_value(sales_amount, ratio, sell_through_pct, discount_pct)
            b_total = old_purchase_value(sales_amount, 100.0 - ratio)
            a_months = spread_n(a_total, sales_months)
            b_months = spread_n(b_total, sales_months)
            c_months = [r1(num(a_months[j]) + num(b_months[j])) for j in range(len(a_months))]
            c_total = r1(a_total + b_total)
            a["seasons"][code] = {"ratio": r2(ratio), "total": a_total, "months": a_months,
                                  "diff": r1(a_total - sum(a_months))}
            b["seasons"][code] = {"ratio": r2(100.0 - ratio), "total": b_total, "months": b_months,
                                  "diff": r1(b_total - sum(b_months))}
            c["seasons"][code] = {"ratio": r2(ratio), "total": c_total, "months": c_months,
                                  "diff": r1(c_total - sum(c_months))}
        a_out.append(a)
        b_out.append(b)
        c_out.append(c)
    return {"A": a_out, "B": b_out, "C": c_out}
