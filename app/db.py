"""InfluxDB v2 via HTTP. Token hanya dibaca dari lingkungan container."""
import csv
import io
import json
import os
import urllib.request
import urllib.error
from pathlib import Path

def api(route, body=None, content="application/json", method=None):
    headers={"Authorization":"Token "+os.environ["PKS_TOKEN"],"Content-Type":content}
    if content == "application/vnd.flux":
        headers["Accept"]="application/csv"
    if isinstance(body,dict):
        body=json.dumps(body)
    data=body.encode() if body is not None else None
    req=urllib.request.Request("http://influx:8086/api/v2/"+route,data,headers,method=method)
    try:
        with urllib.request.urlopen(req,timeout=12) as res:
            raw=res.read().decode()
            if not raw or content == "application/vnd.flux":
                return raw
            return json.loads(raw)
    except urllib.error.HTTPError as err:
        raise RuntimeError(f"InfluxDB {err.code}: {err.read().decode()[:320]}") from None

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
    flux=Path("/flux/rerata.flux").read_text()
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
        elif "error" in row and not header:
            raise ValueError(raw[:300])
        elif header:
            yield dict(zip(header,row))
