"""
MMS 2027 OTB 采买目标 · 权威公式引擎

本模块是从终版 HTML 原型逐条移植的纯计算层：无数据库、无 IO、无全局可变状态。
所有金额内部单位：万元 · 含税 AED；第2种模型单位：AED。
前端不得自行实现公式，必须由 /state /cell 接口返回 derived。
"""
from __future__ import annotations

import copy
import json
import math
import os
import re
from pathlib import Path
from typing import Any, Dict, List

MONTHS = ["JAN", "FEB", "MAR", "APR", "MAY", "JUN", "JUL", "AUG", "SEP", "OCT", "NOV", "DEC"]
QUARTER_MONTHS = [list(range(3 * q, 3 * q + 3)) for q in range(4)]
SEED_PATH = Path(__file__).with_name("seed_data.json")

_NUM_RE = re.compile(r"[^0-9.\-]")


# ---------------------------------------------------------------------------
# 基础工具：与 JS 原型完全一致的舍入/解析/格式化
# ---------------------------------------------------------------------------
def r1(x: Any) -> float:
    """Math.round(x*10)/10"""
    v = float(x or 0)
    return math.floor(v * 10 + 0.5) / 10.0


def r2(x: Any) -> float:
    v = float(x or 0)
    return math.floor(v * 100 + 0.5) / 100.0


def m2num(x: Any) -> float:
    """对应原型 m2Num：去掉千分位与非数字字符后取数，异常值按 0。"""
    if x is None:
        return 0.0
    s = str(x).replace(",", "")
    s = _NUM_RE.sub("", s)
    try:
        n = float(s)
        return n if math.isfinite(n) else 0.0
    except (TypeError, ValueError):
        return 0.0


def m2fmt(v: Any) -> str:
    return f"{int(math.floor(float(v or 0) + 0.5)):,}"


def f1(v: Any) -> str:
    return f"{r1(v):.1f}"


def load_seed() -> Dict[str, Any]:
    with SEED_PATH.open("r", encoding="utf-8") as fh:
        return json.load(fh)


# ---------------------------------------------------------------------------
# 初始文档
# ---------------------------------------------------------------------------
def build_initial_doc(seed: Dict[str, Any] | None = None) -> Dict[str, Any]:
    seed = seed or load_seed()
    doc: Dict[str, Any] = {
        "fiscalYear": 2027,
        "storeTargets": copy.deepcopy(seed["storeTargets"]),
        "rawTargets": copy.deepcopy(seed["rawTargets"]),
        "demoTargets": copy.deepcopy(seed["demoTargets"]),
        "fx": copy.deepcopy(seed["fxData"]),
        "chain2": [
            {"n": c["n"], "annual": c.get("annual", 0), "qVal": list(c.get("qVal", [0, 0, 0, 0]))}
            for c in seed["chain2"]
        ],
        "chain3RatioQ": copy.deepcopy(seed["chain3RatioQ"]),
        "qNewBuy": [],
        "qNewBuyDirty": [],
        "mNewBuy": [],
        "mOldBuy": [],
        "model2": {
            "rows": copy.deepcopy(seed["model2Rows"]),
            "en": copy.deepcopy(seed.get("model2En", [])),
            "mix9": copy.deepcopy(seed["mix9"]),
            "strategy3": copy.deepcopy(seed["strategy3"]),
            "ratio": [30.0] * len(seed["model2Rows"]),
            "coef": [[[33.3333, 33.3333, 33.3334] for _ in range(4)] for _ in seed["model2Rows"]],
            "qty": [[[0.0, 0.0, 0.0] for _ in range(4)] for _ in seed["model2Rows"]],
            "qShare": [[25.0, 25.0, 25.0, 25.0] for _ in seed["model2Rows"]],
        },
        "carry": {"cat": "3C Electronics", "q": 1},
        "kpiUnit": "AED",
    }
    return doc


# ---------------------------------------------------------------------------
# Step 1：币种转换
# ---------------------------------------------------------------------------
def compute_fx(doc: Dict[str, Any]) -> Dict[str, Any]:
    rows: List[Dict[str, Any]] = []
    for item in doc.get("fx", []):
        rate = float(item.get("rate") or 0)
        tax = float(item.get("tax") or 0)
        months = [float(v or 0) for v in item.get("m", [])[:12]]
        months += [0.0] * (12 - len(months))
        aed_months = [r1(v * rate * (1 + tax / 100.0) / 10000.0) for v in months]
        raw = sum(months)
        rows.append({
            "c": item.get("c", ""), "cur": item.get("cur", ""),
            "rate": rate, "tax": tax, "raw": raw,
            "aed": r1(raw * rate * (1 + tax / 100.0) / 10000.0),
            "m": aed_months,
        })
    total_m = [r1(sum(row["m"][j] for row in rows)) for j in range(12)]
    return {
        "rows": rows,
        "aed": r1(sum(row["aed"] for row in rows)),
        "m": total_m,
        "qTotal": [r1(sum(total_m[3 * q:3 * q + 3])) for q in range(4)],
    }


# ---------------------------------------------------------------------------
# Step 2：品类销售目标
# ---------------------------------------------------------------------------
def _spread(qval: float, base: List[float]) -> List[float]:
    """按三个月权重拆季，末月吸收尾差，保证三个月之和严格等于季度值。"""
    bs = sum(base)
    v0 = r1(qval * (base[0] / bs if bs > 0 else 1 / 3.0))
    v1 = r1(qval * (base[1] / bs if bs > 0 else 1 / 3.0))
    return [v0, v1, r1(qval - v0 - v1)]


def compute_chain_sales(doc: Dict[str, Any], fx: Dict[str, Any] | None = None) -> Dict[str, Any]:
    fx = fx or compute_fx(doc)
    rows: List[Dict[str, Any]] = []
    for c in doc.get("chain2", []):
        q = [r1(v) for v in c.get("qVal", [0, 0, 0, 0])[:4]]
        q += [0.0] * (4 - len(q))
        months: List[float] = []
        for qi in range(4):
            months.extend(_spread(q[qi], fx["m"][3 * qi:3 * qi + 3]))
        rows.append({
            "n": c.get("n", ""),
            "annual": r1(c.get("annual") or 0),
            "q": q,
            "m": months,
        })
    sum_q = [r1(sum(row["q"][qi] for row in rows)) for qi in range(4)]
    for row in rows:
        row["shareQ"] = [r2(row["q"][qi] / sum_q[qi] * 100) if sum_q[qi] > 0 else 0.0 for qi in range(4)]
    return {
        "rows": rows,
        "annual": fx["aed"],
        "qTotal": fx["qTotal"],
        "sumTtl": r1(sum(row["annual"] for row in rows)),
        "sumQ": sum_q,
    }


# ---------------------------------------------------------------------------
# Step 3–5：三张采购表
# ---------------------------------------------------------------------------
def compute_chain_buy(doc: Dict[str, Any], sales: Dict[str, Any] | None = None,
                      fx: Dict[str, Any] | None = None) -> Dict[str, Any]:
    fx = fx or compute_fx(doc)
    sales = sales or compute_chain_sales(doc, fx)
    sell = 0.75
    disc = 0.95
    ratio_rows = doc.get("chain3RatioQ", [])

    def ratio_at(i: int, q: int) -> float:
        row = ratio_rows[i] if i < len(ratio_rows) else None
        if isinstance(row, (list, tuple)) and q < len(row):
            return float(row[q] or 0)
        return 0.0

    rows: List[Dict[str, Any]] = []
    for i, s in enumerate(sales["rows"]):
        q_new_sales, q_new_buy, q_old_sales, q_old_buy, q_total = [], [], [], [], []
        for qi in range(4):
            ns = r1(s["q"][qi] * ratio_at(i, qi) / 100.0)
            nb = r1(ns / sell / disc)
            os_ = r1(s["q"][qi] - ns)
            q_new_sales.append(ns)
            q_new_buy.append(nb)
            q_old_sales.append(os_)
            q_old_buy.append(os_)
            q_total.append(r1(nb + os_))

        annual_new_sales = r1(sum(q_new_sales))
        annual_new_buy = r1(annual_new_sales / sell / disc)
        annual_sales = s["annual"] or 0.0
        derived_q = [r1(annual_new_buy * v / annual_sales) if annual_sales > 0 else r1(annual_new_buy / 4)
                     for v in s["q"]]
        derived_q[3] = r1(annual_new_buy - derived_q[0] - derived_q[1] - derived_q[2])

        dirty = doc.get("qNewBuyDirty", [])
        dirty_row = dirty[i] if i < len(dirty) else []
        manual_q = doc.get("qNewBuy", [])
        manual_q_row = manual_q[i] if i < len(manual_q) else []
        if isinstance(dirty_row, (list, tuple)) and isinstance(manual_q_row, (list, tuple)):
            q_new_buy = [
                r1(manual_q_row[qi]) if (qi < len(dirty_row) and dirty_row[qi] and qi < len(manual_q_row))
                else derived_q[qi]
                for qi in range(4)
            ]
        else:
            q_new_buy = derived_q

        manual_old = doc.get("mOldBuy", [])
        old_q_manual = doc.get("qOldBuy", [])
        if i < len(old_q_manual) and len(old_q_manual[i]) == 4:
            q_old_buy = [r1(v) for v in old_q_manual[i]]
        q_total = [r1(q_new_buy[qi] + q_old_buy[qi]) for qi in range(4)]

        m_new_sales: List[float] = []
        for qi in range(4):
            m_new_sales.extend(_spread(q_new_sales[qi], s["m"][3 * qi:3 * qi + 3]))
        m_new_buy: List[float] = []
        m_old_buy: List[float] = []
        for qi in range(4):
            m_new_buy.extend(_spread(q_new_buy[qi], s["m"][3 * qi:3 * qi + 3]))
            m_old_buy.extend(_spread(q_old_buy[qi], s["m"][3 * qi:3 * qi + 3]))

        manual_new = doc.get("mNewBuy", [])
        if i < len(manual_new) and len(manual_new[i]) == 12:
            m_new_buy = [r1(v) for v in manual_new[i]]
        if i < len(manual_old) and len(manual_old[i]) == 12:
            m_old_buy = [r1(v) for v in manual_old[i]]
        m_total = [r1(m_new_buy[j] + m_old_buy[j]) for j in range(12)]

        qm_new = [r1(sum(m_new_buy[3 * qi:3 * qi + 3])) for qi in range(4)]
        qm_old = [r1(sum(m_old_buy[3 * qi:3 * qi + 3])) for qi in range(4)]
        q_diff_new = [r1(q_new_buy[qi] - qm_new[qi]) for qi in range(4)]

        rows.append({
            "n": s["n"], "share": s.get("share", 0), "sales": s["annual"],
            "qSales": s["q"], "mSales": s["m"],
            "ratioQ": [ratio_at(i, qi) for qi in range(4)],
            "qNewSales": q_new_sales, "qNewBuy": q_new_buy,
            "qOldSales": q_old_sales, "qOldBuy": q_old_buy,
            "qTotal": q_total, "qmNewBuy": q_new_buy, "qmOldBuy": qm_old,
            "qDiffNewBuy": q_diff_new,
            "mNewSales": m_new_sales, "mNewBuy": m_new_buy,
            "mOldBuy": m_old_buy, "mTotal": m_total,
            "newSales": annual_new_sales, "newBuy": annual_new_buy,
            "oldSales": r1(sum(q_old_sales)), "oldBuy": r1(sum(q_old_buy)),
            "total": r1(sum(q_total)),
        })

    def sum_q(key: str) -> List[float]:
        return [r1(sum(row[key][qi] for row in rows)) for qi in range(4)]

    def sum_m(key: str) -> List[float]:
        return [r1(sum(row[key][j] for row in rows)) for j in range(12)]

    return {
        "rows": rows,
        "sales": r1(sum(row["sales"] for row in rows)),
        "newSales": r1(sum(row["newSales"] for row in rows)),
        "newBuy": r1(sum(row["newBuy"] for row in rows)),
        "oldSales": r1(sum(row["oldSales"] for row in rows)),
        "oldBuy": r1(sum(row["oldBuy"] for row in rows)),
        "total": r1(sum(row["total"] for row in rows)),
        "sumQNewBuy": sum_q("qNewBuy"), "sumQOldBuy": sum_q("qOldBuy"), "sumQTotal": sum_q("qTotal"),
        "sumMNewBuy": sum_m("mNewBuy"), "sumMOldBuy": sum_m("mOldBuy"), "sumMTotal": sum_m("mTotal"),
    }


# ---------------------------------------------------------------------------
# 表 C 带出
# ---------------------------------------------------------------------------
def category_quarter_buy(buy: Dict[str, Any], cat: str, q: int) -> float:
    """万元 → AED；表 C 当前品类当季采购目标。"""
    qi = max(0, min(3, int(q or 1) - 1))
    for row in buy.get("rows", []):
        if row["n"] == cat:
            return r1(float(row["qTotal"][qi])) * 10000.0
    return 0.0


# ---------------------------------------------------------------------------
# 第2种模型
# ---------------------------------------------------------------------------
def _apply_strategy_rules(rows: List[List[Any]], rules: List[List[Any]]) -> None:
    """明细 Strategy 由规则表按小类自动带入；TTL 行保持原值。"""
    strategy: Dict[str, str] = {}
    for rule in rules:
        if not isinstance(rule, (list, tuple)) or len(rule) < 2:
            continue
        focus = str(rule[0] or "").strip()
        if focus:
            strategy[focus] = "重点"
        if len(rule) >= 4:
            must = str(rule[2] or "").strip()
            value = str(rule[3] or "").strip()
            if must:
                strategy[must] = value or "常规少量"
    for row in rows:
        if row and row[0] != "TTL":
            key = str(row[3] or "").strip()
            if key in strategy:
                row[4] = strategy[key]


def compute_model2(doc: Dict[str, Any], carry_amt: float) -> Dict[str, Any]:
    m2 = doc.get("model2", {})
    rows = copy.deepcopy(m2.get("rows", []))
    rules = m2.get("strategy3", [])
    _apply_strategy_rules(rows, rules)

    ratio = [float(v) for v in m2.get("ratio", [])]
    coef = m2.get("coef", [])
    qty = m2.get("qty", [])
    qshare = m2.get("qShare", [])

    def _ratio(i: int) -> float:
        return ratio[i] if i < len(ratio) else 30.0

    def _coef(i: int, q: int, j: int) -> float:
        try:
            return float(coef[i][q][j])
        except (IndexError, TypeError, ValueError):
            return 33.3333

    def _qty(i: int, q: int, j: int) -> float:
        try:
            return float(qty[i][q][j])
        except (IndexError, TypeError, ValueError):
            return 0.0

    def _share(i: int) -> List[float]:
        v = qshare[i] if i < len(qshare) else None
        return [float(x) for x in v] if isinstance(v, (list, tuple)) and len(v) == 4 else [25.0] * 4

    n = len(rows)
    parent = [-1] * n
    pi = -1
    for i, row in enumerate(rows):
        if row[0] == "TTL" and row[3]:
            pi = i
        parent[i] = pi

    sub_names = {str(row[3]) for row in rows if row[0] == "TTL" and row[3]}

    # 1) TTL 小类 Strategy 汇总（顶部 = 32 小类之和）
    strat_sum = sum(m2num(row[4]) for row in rows if row[0] == "TTL" and row[3])
    if rows:
        rows[0][4] = f"{round(strat_sum)}%"

    # 2) Full Plan SKU：明细 → 小类 TTL → 顶部 TTL（只读汇总）
    sub_sku: Dict[str, List[float]] = {str(row[3]): [0.0, 0.0, 0.0] for row in rows if row[0] == "TTL" and row[3]}
    for i, row in enumerate(rows):
        if row[0] == "TTL" or parent[i] < 0 or str(row[3]) not in sub_sku:
            continue
        for c in range(3):
            sub_sku[str(row[3])][c] += m2num(row[18 + c])
    for i, row in enumerate(rows):
        if row[0] == "TTL" and row[3] and str(row[3]) in sub_sku:
            for c in range(3):
                row[18 + c] = str(int(sub_sku[str(row[3])][c]))
    if rows:
        top_sku = [0.0, 0.0, 0.0]
        for row in rows:
            if row[0] == "TTL" and row[3]:
                for c in range(3):
                    top_sku[c] += m2num(row[18 + c])
        for c in range(3):
            rows[0][18 + c] = str(int(top_sku[c]))

    # 3) 采买金额：top = 表 C 带出金额；明细 = top × 小类 Strategy × 该行 Mix%
    top = float(carry_amt or 0)
    otb = [0.0] * n
    sub_total: Dict[str, float] = {str(row[3]): 0.0 for row in rows if row[0] == "TTL" and row[3]}
    cur_strat = 0.0
    for i, row in enumerate(rows):
        if row[0] == "TTL":
            if row[3]:
                cur_strat = m2num(row[4])
            otb[i] = 0.0
        else:
            otb[i] = top * cur_strat / 100.0 * m2num(row[8]) / 100.0
            key = str(row[3])
            if parent[i] >= 0 and key in sub_total:
                sub_total[key] += otb[i]
    for i, row in enumerate(rows):
        if row[0] == "TTL" and row[3]:
            otb[i] = sub_total.get(str(row[3]), 0.0)
    if rows:
        otb[0] = sum(otb[i] for i, row in enumerate(rows) if row[0] == "TTL" and row[3])
    for i, row in enumerate(rows):
        row[9] = m2fmt(otb[i])

    # 4) Planned Buy Qty = 采买金额 / 吊牌价；小类汇总，顶部留空
    pbq = [0.0] * n
    sub_pbq: Dict[str, float] = {str(row[3]): 0.0 for row in rows if row[0] == "TTL" and row[3]}
    for i, row in enumerate(rows):
        pbq[i] = 0.0
        if row[0] == "TTL":
            continue
        price = m2num(row[5])
        pbq[i] = otb[i] / price if price > 0 else 0.0
        row[10] = m2fmt(pbq[i]) if price > 0 else ""
        key = str(row[3])
        if key in sub_pbq:
            sub_pbq[key] += pbq[i]
    for i, row in enumerate(rows):
        if row[0] == "TTL" and row[3]:
            pbq[i] = sub_pbq.get(str(row[3]), 0.0)
            row[10] = m2fmt(pbq[i])

    # 5) Depth SKU = PBQ / Full Plan SKU（仅明细）
    depth = [""] * n
    for i, row in enumerate(rows):
        full_sku = m2num(row[20])
        depth[i] = m2fmt(pbq[i] / full_sku) if i > 0 and row[0] != "TTL" and full_sku > 0 and pbq[i] > 0 else ""

    # 6) TTL 小类 OTB Mix = 明细 Mix 之和（只读随动）
    mix_total: Dict[str, float] = {str(row[3]): 0.0 for row in rows if row[0] == "TTL" and row[3]}
    for i, row in enumerate(rows):
        if row[0] != "TTL" and parent[i] >= 0:
            key = str(row[3])
            if key in mix_total:
                mix_total[key] += m2num(row[8])
    for i, row in enumerate(rows):
        if row[0] == "TTL" and row[3]:
            row[8] = f"{mix_total.get(str(row[3]), 0.0):.2f}%"

    # 7) 季度分配占比（内部派生，界面不展示）与季度分配值
    wsum = 0.0
    wacc = [0.0] * 4
    for i, row in enumerate(rows):
        if row[0] != "TTL" or not row[3]:
            continue
        w = otb[i]
        sh = _share(i)
        wsum += w
        for q in range(4):
            wacc[q] += w * sh[q]
    top_share = [r2(x / wsum) if wsum > 0 else 25.0 for x in wacc]
    q_alloc: List[List[float]] = []
    for i, row in enumerate(rows):
        sh = top_share if i == 0 else _share(i)
        q_alloc.append([otb[i] * sh[q] / 100.0 for q in range(4)])

    mq = max(0, min(3, int(doc.get("carry", {}).get("q", 1)) - 1))

    # 8) 新品数量：当前季三个月；TTL 小类/总计为明细汇总（只读）
    qty_cur: List[List[float]] = [[_qty(i, mq, j) for j in range(3)] for i in range(n)]
    sub_qty: Dict[str, List[float]] = {str(row[3]): [0.0, 0.0, 0.0] for row in rows if row[0] == "TTL" and row[3]}
    for i, row in enumerate(rows):
        if row[0] == "TTL" or parent[i] < 0:
            continue
        key = str(row[3])
        if key in sub_qty:
            for j in range(3):
                sub_qty[key][j] += qty_cur[i][j]
    for i, row in enumerate(rows):
        if row[0] == "TTL" and row[3] and str(row[3]) in sub_qty:
            qty_cur[i] = list(sub_qty[str(row[3])])
    if rows:
        top_qty = [0.0, 0.0, 0.0]
        for i, row in enumerate(rows):
            if row[0] == "TTL" and row[3]:
                for j in range(3):
                    top_qty[j] += qty_cur[i][j]
        qty_cur[0] = top_qty

    # 9) 组装 27 列展示数据
    displayed: List[Dict[str, Any]] = []
    for i, row in enumerate(rows):
        is_ttl = row[0] == "TTL"
        kind = "ttl" if i == 0 else ("sub" if is_ttl else "detail")
        na_total = r1(otb[i] * _ratio(i) / 100.0)
        cells = [
            row[0], row[1], row[2], row[3],
            row[4], row[5], row[6], row[7], row[8], row[9], row[10], row[11],
            "" if is_ttl else _ratio(i),
            m2fmt(na_total),
            *[m2fmt(na_total * _coef(i, mq, j) / 100.0) for j in range(3)],
            *[m2fmt(na_total * _coef(i, mq, j) / 100.0) for j in range(3)],
            *[m2fmt(qty_cur[i][j]) for j in range(3)],
            row[18], row[19], row[20], row[24] if len(row) > 24 else "",
        ]
        # 列 12–16 为「金额比例 / 分配总金额 / 月份分配系数 ×3」
        # 列 17–19 为「月份分配金额 ×3」，上面已按同序生成，共 27 列
        keys: List[str | None] = [None] * 12
        keys += [
            None if is_ttl else f"ratio-{i}", None,  # 金额比例 / 分配总金额
            None if is_ttl else f"coef-{i}-0",       # 月份分配系数 ×3
            None if is_ttl else f"coef-{i}-1",
            None if is_ttl else f"coef-{i}-2",
            None, None, None,                        # 月份分配金额 ×3（只读）
            None if is_ttl else f"qty-{i}-0",        # 新品数量 ×3
            None if is_ttl else f"qty-{i}-1",
            None if is_ttl else f"qty-{i}-2",
            None if is_ttl else f"sku-{i}-18",       # Full Plan SKU ×3
            None if is_ttl else f"sku-{i}-19",
            None if is_ttl else f"sku-{i}-20",
            None,                                    # 开发需求（只读）
        ]
        # Strategy 与 OTB Mix 的编辑键（前端按下标 4 / 8 覆盖）
        if kind == "sub":
            keys[4] = f"strategy-{i}"
        elif kind == "detail":
            keys[8] = f"mix-{i}"
        visible_meta = {
            "cat": "3C Electronics" if row[0] == "3C数码" else row[0],
            "group": row[1], "sub": row[2], "subsub": row[3],
            "band": str(row[6] or "").strip(),
        }
        en_rows = m2.get("en", [])
        displayed.append({
            "index": i, "type": kind, "subsub": str(row[3] or ""),
            "parent": parent[i], "meta": visible_meta,
            "en": list(en_rows[i]) if i < len(en_rows) else ["", "", "", ""],
            "cells": cells, "cellKeys": keys,
        })

    allocated = sum(otb[i] for i, row in enumerate(rows) if row[0] != "TTL" and str(row[3]) in sub_names)
    ttl_total = otb[0] if rows else 0.0
    kpis = {
        "carry": float(carry_amt or 0),
        "ttl": ttl_total,
        "allocated": allocated,
        "rest": r1(ttl_total - allocated),
    }
    return {
        "rows": displayed,
        "rowCount": len(displayed),
        "columnCount": 27,
        "englishColumnCount": 4,
        "strategyTotal": rows[0][4] if rows else "",
        "kpis": kpis,
        "quarter": int(doc.get("carry", {}).get("q", 1)),
        "quarterMonths": [MONTHS[j] for j in QUARTER_MONTHS[mq]],
        "orphanNames": sorted({str(row[3]) for row in rows if row[0] != "TTL" and str(row[3]) not in sub_names}),
    }


# ---------------------------------------------------------------------------
# 汇总入口
# ---------------------------------------------------------------------------
def compute_all(doc: Dict[str, Any]) -> Dict[str, Any]:
    fx = compute_fx(doc)
    sales = compute_chain_sales(doc, fx)
    buy = compute_chain_buy(doc, sales, fx)
    cat = doc.get("carry", {}).get("cat", "3C Electronics")
    q = doc.get("carry", {}).get("q", 1)
    carry = category_quarter_buy(buy, cat, q)
    m2 = compute_model2(doc, carry)
    return {
        "fx": fx,
        "chainSales": sales,
        "chainBuy": buy,
        "model2": m2,
        "kpis": {
            "chK1": f1(fx["aed"]),
            "chK3": f1(buy["newBuy"]),
            "chK4": f1(buy["oldBuy"]),
            "chK5": f1(buy["total"]),
            "chQ": [f1(v) for v in fx["qTotal"]],
        },
        "carry": {"cat": cat, "q": q, "amt": carry, "text": f"表C带出 · {cat} · Q{q}"},
    }
