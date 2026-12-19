"""InfluxDB v2 via HTTP. Kredensial hanya dibaca dari .env lokal."""
import csv
import io
import json
from lokal import credentials, FLUX, URL
import urllib.request
import urllib.error
from pathlib import Path

def api(route, body=None, content="application/json", method=None):
    headers={"Content-Type":content}
    if route!="setup":
        headers["Authorization"]="Token "+credentials()["PKS_TOKEN"]
    if content == "application/vnd.flux":
        headers["Accept"]="application/csv"
    if isinstance(body,dict):
        body=json.dumps(body)
    data=body.encode() if body is not None else None
    req=urllib.request.Request(URL+"/api/v2/"+route,data,headers,method=method)
    try:
        with urllib.request.build_opener(urllib.request.ProxyHandler({})).open(req,timeout=12) as res:
            raw=res.read().decode()
            if not raw or content == "application/vnd.flux":
                return raw
            return json.loads(raw)
    except urllib.error.HTTPError as err:
        raise RuntimeError(f"InfluxDB {err.code}: {err.read().decode()[:320]}") from None

def onboard():
    if api("setup").get("allowed"):
        cred=credentials()
        api("setup",dict(username="mahasiswa",password=cred["PKS_PASS"],token=cred["PKS_TOKEN"],
                         org="pks",bucket="pks_raw",retentionPeriodSeconds=604800))
        print("InfluxDB PKS siap. Login memakai PKS_PASS dari .env.")
    setup()

def setup():
    oid=api("orgs?org=pks")["orgs"][0]["id"]
    buckets=api("buckets?orgID="+oid)["buckets"]
    for name,days in (("pks_raw",7),("pks_1m",30)):
        period=days*86400
        b=next((x for x in buckets if x["name"]==name),None)
        rules=[{"type":"expire","everySeconds":period}]
        if not b:
            api("buckets",dict(orgID=oid,name=name,retentionRules=rules))
        elif not b["retentionRules"] or b["retentionRules"][0]["everySeconds"] != period:
            api("buckets/"+b["id"],dict(retentionRules=rules),method="PATCH")
        print("BUCKET",name,days,"hari")
    flux=(FLUX/"rerata.flux").read_text(encoding="utf-8")
    tasks=api("tasks?orgID="+oid).get("tasks") or []
    t=next((x for x in tasks if x["name"]=="pks-mean-1m"),None)
    if not t:
        api("tasks",dict(orgID=oid,flux=flux,status="active"))
    elif t.get("status")!="active" or t.get("flux","").strip()!=flux.strip():
        api("tasks/"+t["id"],dict(flux=flux,status="active"),method="PATCH")
    print("TASK pks-mean-1m aktif")

def write(lines):
    api("write?org=pks&bucket=pks_raw&precision=ms",lines,"text/plain; charset=utf-8")

def query(flux):
    raw=api("query?org=pks",flux,"application/vnd.flux")
    header=[]
    for row in csv.reader(io.StringIO(raw)):
        if not row or row[0].startswith("#"):
            continue
        if "_time" in row:
            header=row
        elif "error" in row and "reference" in row:
            raise ValueError(raw[:300])
        elif header:
            yield dict(zip(header,row))
