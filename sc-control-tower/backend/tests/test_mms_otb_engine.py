"""MMS 2027 OTB 权威公式引擎单测（不依赖数据库）。"""
from __future__ import annotations

import sys
from pathlib import Path

try:
    import pytest
except ImportError:  # 离线环境：仅 fixture 装饰器需要替身
    class _PytestShim:
        @staticmethod
        def fixture(*args, **kwargs):
            def deco(fn):
                return fn
            return deco
    pytest = _PytestShim()

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.services.mms_otb import engine  # noqa: E402


@pytest.fixture(scope="module")
def ctx():
    doc = engine.build_initial_doc()
    derived = engine.compute_all(doc)
    return doc, derived


def test_seed_shape():
    seed = engine.load_seed()
    assert len(seed["model2Rows"]) == 119
    assert len(seed["model2Rows"][0]) == 25
    assert len(seed["mix9"]) == 119
    assert len(seed["chain2"]) == 9
    assert len(seed["fxData"]) == 3


def test_rounding_helpers():
    assert engine.r1(1.25) == 1.3
    assert engine.r2(33.335) == 33.34
    assert engine.m2num("1,234.5") == 1234.5
    assert engine.m2num("96%") == 96.0
    assert engine.m2num("#DIV/0!") == 0.0
    assert engine.m2fmt(1234567.4) == "1,234,567"


def test_step1_currency(ctx):
    _, d = ctx
    assert 44000 < d["fx"]["aed"] < 44500
    assert len(d["fx"]["m"]) == 12
    assert all(abs(d["fx"]["qTotal"][q] - sum(d["fx"]["m"][3 * q:3 * q + 3])) < 0.11 for q in range(4))


def test_step2_shares(ctx):
    _, d = ctx
    rows = d["chainSales"]["rows"]
    assert len(rows) == 9
    for q in range(4):
        total = sum(row["shareQ"][q] for row in rows)
        assert abs(total - 100) < 0.1
        quarter = sum(row["q"][q] for row in rows)
        assert quarter > 0


def test_three_buy_tables(ctx):
    _, d = ctx
    buy = d["chainBuy"]
    assert len(buy["rows"]) == 9
    for row in buy["rows"]:
        assert abs(row["total"] - (row["newBuy"] + row["oldBuy"])) < 0.2
        assert all(abs(row["mTotal"][j] - (row["mNewBuy"][j] + row["mOldBuy"][j])) < 0.11 for j in range(12))
    assert buy["total"] > 0


def test_carry_from_table_c(ctx):
    doc, d = ctx
    amt = engine.category_quarter_buy(d["chainBuy"], "3C Electronics", 1)
    assert amt > 0
    assert abs(d["carry"]["amt"] - amt) < 1
    assert d["carry"]["text"] == "表C带出 · 3C Electronics · Q1"


def test_model2_shape(ctx):
    _, d = ctx
    m2 = d["model2"]
    assert m2["rowCount"] == 119
    assert m2["columnCount"] == 27
    assert m2["englishColumnCount"] == 4
    kinds = [row["type"] for row in m2["rows"]]
    assert kinds.count("ttl") == 1
    assert kinds.count("sub") == 32
    assert kinds.count("detail") == 86
    for row in m2["rows"]:
        assert len(row["cells"]) == 27
        assert len(row["cellKeys"]) == 27


def test_model2_ttl_and_mix(ctx):
    _, d = ctx
    m2 = d["model2"]
    assert m2["strategyTotal"] == "96%" or m2["strategyTotal"].startswith("9")
    ttl = m2["rows"][0]
    assert ttl["type"] == "ttl"
    # TTL 行的金额比例 / 月份系数 / 新品数量编辑键必须为空
    for idx in (12, 14, 15, 16, 20, 21, 22):
        assert ttl["cellKeys"][idx] is None
    # 32 个小类的 OTB Mix 均为明细汇总（形如 xx.xx%）
    for row in m2["rows"]:
        if row["type"] == "sub":
            assert row["cells"][8].endswith("%")


def test_model2_mix_change_propagates(ctx):
    doc, _ = ctx
    before = engine.compute_all(doc)["model2"]["kpis"]["ttl"]
    # 改一个明细 OTB Mix，TTL 金额必须随之变化
    target = next(i for i, r in enumerate(doc["model2"]["rows"]) if r[0] != "TTL")
    doc["model2"]["rows"][target][8] = "99.00%"
    after = engine.compute_all(doc)["model2"]["kpis"]["ttl"]
    assert abs(after - before) > 1


def test_quarter_month_mapping(ctx):
    doc, d = ctx
    assert d["model2"]["quarterMonths"] == ["JAN", "FEB", "MAR"]
    doc["carry"]["q"] = 2
    assert engine.compute_all(doc)["model2"]["quarterMonths"] == ["APR", "MAY", "JUN"]


def test_kpi_consistency(ctx):
    _, d = ctx
    m2 = d["model2"]["kpis"]
    assert abs(m2["rest"] - (m2["ttl"] - m2["allocated"])) < 0.2
    assert m2["carry"] > 0
