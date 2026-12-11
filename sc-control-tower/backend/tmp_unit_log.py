# -*- coding: utf-8 -*-
import sys, time, json; sys.path.insert(0,'.')
from app.services.inventory import container_query_log_service as L

# 强制认为表就绪，并拦截 DB 调用（不触真实库）
L._ready = {"ok": True, "ts": time.time()}
calls = {"exec": [], "fetch_all": []}

def fake_execute(sql, params=()):
    calls["exec"].append((sql, params)); return 1
def fake_fetch_one(sql, params=()):
    return {"n": 3}
def fake_fetch_all(sql, params=()):
    calls["fetch_all"].append((sql, params))
    return [
        {"id":2,"operator":"yjr","operator_name":"杨金荣","ip":"1.2.3.4","user_agent":"UA",
         "bl":"CULVNGB2653860","container_no":"","pol":"","ship_co":"","mode":"billNo","success":1,
         "message":"查询成功","created_time":__import__('datetime').datetime(2026,12,11,17,56,1),
         "request_json": json.dumps({"bl":"CULVNGB2653860","container_no":"","pol":"","ship_co":""}, ensure_ascii=False),
         "result_json": json.dumps({"pol":{"code":"CNNGB","name":"NINGBO"},"pod":{"code":"AESHJ","name":"SHARJAH"},"voyage":"2649W","containers":["BURU6632481"],"eventCount":12}, ensure_ascii=False)},
    ]
L.execute = fake_execute
L.fetch_one = fake_fetch_one
L.fetch_all = fake_fetch_all

print("=== write_log ===")
L.write_log(operator="yjr", operator_name="杨金荣", ip="1.2.3.4", user_agent="UA",
            bl="CULVNGB2653860", container_no="", pol="", ship_co="", mode="billNo",
            success=True, message="查询成功",
            result_summary={"pol":{"code":"CNNGB","name":"NINGBO"},"pod":{"code":"AESHJ","name":"SHARJAH"},"voyage":"2649W","containers":["BURU6632481"],"eventCount":12})
sql, params = calls["exec"][-1]
print("INSERT sql contains table:", "bidb.ops_container_query_log" in sql)
print("params[0..3] (operator/name/ip/ua):", params[0], params[1], params[2], params[3])
print("params bl/mode/success:", params[4], params[9], params[10])
print("request_json:", params[8])
print("result_json:", params[12])

print("\n=== list_logs ===")
res = L.list_logs(operator="yjr", page=1, page_size=20)
print("total:", res["total"], "items:", len(res["items"]))
it = res["items"][0]
print("created_time serialized:", it["created_time"])
print("request_json parsed type:", type(it["request_json"]).__name__, it["request_json"])
print("result_json parsed type:", type(it["result_json"]).__name__, "voyage=", it["result_json"].get("voyage"))
print("SELECT filters sql:", calls["fetch_all"][-1][0])
