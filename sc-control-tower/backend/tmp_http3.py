# -*- coding: utf-8 -*-
import base64,hashlib,hmac,json,time,httpx
cfg={}
for line in open('.env',encoding='utf-8'):
    line=line.strip()
    if line and not line.startswith('#') and '=' in line:
        k,v=line.split('=',1); cfg[k.strip()]=v.strip()
def b(r): return base64.urlsafe_b64encode(r).rstrip(b'=').decode()
h=b(json.dumps({'alg':'HS256','typ':'JWT'},separators=(',',':')).encode())
p=b(json.dumps({'sub':'yjr','accountname':'杨金荣','exp':int(time.time())+3600},separators=(',',':')).encode())
s=b(hmac.new(cfg['SECRET_KEY'].encode(),f'{h}.{p}'.encode(),hashlib.sha256).digest())
token=f'{h}.{p}.{s}'; H={'Authorization':f'Bearer {token}'}
base='http://127.0.0.1:8001/api'
with httpx.Client(timeout=90) as c:
    print("=== /containers/query-logs (no table yet -> expect 503) ===")
    try:
        r=c.get(base+'/containers/query-logs', headers=H)
        print(r.status_code, r.text[:200])
    except Exception as e:
        print("ERR", type(e).__name__, e)
    print("=== /containers/track?bl=CULVNGB2653860 (logging should skip safely) ===")
    try:
        r=c.get(base+'/containers/track', params={'bl':'CULVNGB2653860'}, headers=H)
        print(r.status_code)
        j=r.json()
        print("success:", j.get('success'), "mode:", j.get('mode'), "msg:", j.get('message'))
        if j.get('data'):
            s=j['data']['summary']; print("pol/pod:", s['pol'], s['pod'], "voyage:", s['voyage'])
    except Exception as e:
        print("ERR", type(e).__name__, e)
