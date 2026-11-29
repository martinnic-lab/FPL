"""Collect two independent, free, existing FPL xPts feeds. No homegrown forecasts.

FPL Cat and Sideline Quant are separately published providers. Never average them.
If a provider fails or IDs do not match official FPL, fail closed.
"""
import argparse,collections,datetime as dt,json,pathlib,urllib.request
from scripts.audit_fpl import fetch as official_fetch
from scripts.external_models import audit_forecasts

SOURCES={
 "FPL Cat":"https://fplcat.com/api/v1/projections",
 "Sideline Quant":"https://sidelinequant.com/data/gw/{gw}/projections.json",
}
def get_json(url):
    req=urllib.request.Request(url,headers={"User-Agent":"Nicho11s-FPL-Audit/1.0"})
    with urllib.request.urlopen(req,timeout=30) as r:return json.load(r)

def rows_of(payload):
    for key in ("players","rows","projections","data"):
        rows=payload.get(key)
        if isinstance(rows,list):return rows
    raise ValueError("no player projection rows found")

def normalize(name,payload,gw,url,retrieved_at):
    source_gw=payload.get("gameweek",payload.get("gw"))
    if int(source_gw)!=gw:raise ValueError(f"{name}: wrong gameweek {source_gw}")
    result=collections.defaultdict(float)
    for row in rows_of(payload):
        pid=row.get("player_id",row.get("id",row.get("element")))
        xp=row.get("xP",row.get("xp",row.get("xpts")))
        if pid is None or xp is None:continue
        if isinstance(xp,bool) or not isinstance(xp,(float,int)):continue
        result[int(pid)]+=float(xp) # Sideline rows are fixture-grain; DGW must sum.
    if len(result)<300:raise ValueError(f"{name}: too few matched projections ({len(result)})")
    return {"name":name,"url":url,"retrieved_at_utc":retrieved_at,
            "provider_generated_at":payload.get("generated_at",payload.get("computed_at")),
            "horizon_gws":[gw],"players":[{"id":k,"xpts":round(v,4)} for k,v in result.items()]}

def collect(bootstrap,fetcher=get_json,now=None):
    now=now or dt.datetime.now(dt.timezone.utc)
    event=next((e for e in bootstrap["events"] if e.get("is_next")),None)
    if not event:raise ValueError("no next FPL deadline")
    gw=event["id"];timestamp=now.isoformat().replace("+00:00","Z")
    providers=[];failures=[]
    for name,template in SOURCES.items():
        url=template.format(gw=gw)
        try:providers.append(normalize(name,fetcher(url),gw,url,timestamp))
        except Exception as e:failures.append({"source":name,"reason":str(e)[:250]})
    known={p["id"] for p in bootstrap["elements"]}
    result=audit_forecasts({"providers":providers},known,now)
    if failures:
        result["errors"].extend(f"{f['source']}:fetch_or_schema_failed:{f['reason']}" for f in failures)
        result["status"]="BLOCKED"
    result["source_failures"]=failures
    result["gameweek"]=gw
    result["deadline_utc"]=event["deadline_time"]
    result["retrieved_at_utc"]=timestamp
    result["attributions"]={name:template.format(gw=gw) for name,template in SOURCES.items()}
    return result

def main():
    p=argparse.ArgumentParser();p.add_argument("--output",default="data/latest-external-model-audit.json")
    args=p.parse_args()
    bootstrap=official_fetch("bootstrap-static/")
    report=collect(bootstrap)
    dest=pathlib.Path(args.output);dest.parent.mkdir(parents=True,exist_ok=True)
    dest.write_text(json.dumps(report,indent=2)+"\n")
    print(json.dumps({"status":report["status"],"gameweek":report["gameweek"],
                      "providers":list(report["providers"]),"errors":report["errors"],
                      "warnings":report["warnings"]},indent=2))
    if report["status"]=="BLOCKED":raise SystemExit(2)
if __name__=="__main__":main()
