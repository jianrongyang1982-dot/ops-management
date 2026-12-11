"""MMS 2027 OTB 十菜单 · 公式引擎单测（不依赖数据库）。"""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.services.otb_planning import engine  # noqa: E402


CATS = [
    {"categoryid": "3C Electronics", "note": "3C电子", "categoryname": "3C Electronics", "sort_no": 0},
    {"categoryid": "Home", "note": "家居", "categoryname": "Home", "sort_no": 1},
]


def _sales_lines():
    totals = {"UAE": [1000, 1200, 1100, 1300], "Bahrain": [200, 220, 210, 230]}
    weights = [[300, 280, 320], [350, 360, 340], [330, 340, 330], [380, 390, 400]]
    return engine.init_sales_split_lines(CATS, totals, weights, [1, 1])


def test_rounding_helpers():
    assert engine.r1(1.25) == 1.3
    assert engine.r2(1.006) == 1.01
    assert engine.r2(1.004) == 1.0
    assert engine.num("abc") == 0.0
    assert engine.num(None) == 0.0


def test_aed_wan_formula():
    # 1,000,000 BHD × 9.75 × 1.10 / 10000 = 1072.5
    assert engine.aed_wan(1_000_000, 9.75, 10) == 1072.5
    assert engine.aed_wan(0, 9.75, 10) == 0.0


def test_spread_keeps_quarter_total():
    for q in (0, 100, 1234.5):
        vals = engine.spread(q, [7, 11, 13])
        assert abs(sum(vals) - engine.r1(q)) < 0.15
    # 权重全 0 时按均分处理，不产生 NaN
    assert sum(engine.spread(30, [0, 0, 0])) == 30.0


def test_quarterly_sums():
    assert engine.quarterly([1] * 12) == [3.0, 3.0, 3.0, 3.0]
    assert engine.quarterly([0] * 12) == [0.0, 0.0, 0.0, 0.0]


def test_normalize_shares_hits_100():
    out = engine.normalize_shares([1, 1, 1])
    assert abs(sum(out) - 100) < 0.01
    out = engine.normalize_shares([0, 0])
    assert out == [50.0, 50.0]


def test_sales_split_shares_and_amounts():
    lines = _sales_lines()
    assert len(lines) == 2
    for q in range(1, 5):
        assert abs(sum(l[f"q{q}_share"] for l in lines) - 100) < 0.1
    total = sum(v[q] for v in {"UAE": [1000, 1200, 1100, 1300], "Bahrain": [200, 220, 210, 230]}.values() for q in range(4))
    assert abs(sum(l["annual_target"] for l in lines) - total) < 0.5


def test_sales_split_month_spread_matches_quarter():
    for line in _sales_lines():
        for q in range(1, 5):
            months = [line[f"q{q}m{j}"] for j in range(1, 4)]
            assert abs(sum(months) - line[f"q{q}"]) < 0.15


def test_purchase_split_abc_relationship():
    lines = _sales_lines()
    tables = engine.init_purchase_split_lines(lines, [30, 30])
    for i, line in enumerate(lines):
        a, b, c = tables["A"][i], tables["B"][i], tables["C"][i]
        # 老品比例 = 100 − 新品比例
        for q in range(1, 5):
            assert abs(a[f"ratio_q{q}"] + b[f"ratio_q{q}"] - 100) < 0.01
        # 表C = 表A + 表B
        assert abs(c["annual_target"] - (a["annual_target"] + b["annual_target"])) < 0.15
        for q in range(1, 5):
            assert abs(c[f"q{q}_total"] - (a[f"q{q}_total"] + b[f"q{q}_total"])) < 0.15
        # 新品 + 老品 = 销售目标
        assert abs(a["annual_target"] + b["annual_target"] - line["annual_target"]) < 0.5


def test_purchase_new_ratio_drives_quarter_value():
    lines = _sales_lines()
    tables = engine.init_purchase_split_lines(lines, [40, 40])
    a = tables["A"][0]
    for q in range(1, 5):
        expect = engine.r1(lines[0][f"q{q}"] * 40 / 100.0)
        assert abs(a[f"q{q}_total"] - expect) < 0.15


def test_parse_position_name_prefers_main():
    rows = [
        {"usercode": "u1", "accountname": "张三", "postcode": "P2", "postname": "专员", "ismain": 0},
        {"usercode": "u1", "accountname": "张三", "postcode": "P1", "postname": "品类经理", "ismain": 1},
    ]
    assert engine.parse_position_name(rows) == "品类经理"
    assert engine.parse_position_name([]) == ""


def test_month_constants():
    assert engine.MONTHS[0] == "JAN" and len(engine.MONTHS) == 12
    assert engine.QUARTER_MONTHS[4] == ["OCT", "NOV", "DEC"]
