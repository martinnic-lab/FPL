"""Adversarial review of *external* forecast submissions. No forecasting model.

Input JSON: {"generated_at_utc": "...", "providers": [
 {"name":"Provider A","url":"https://...","retrieved_at_utc":"...",
  "horizon_gws":[13,14,15,16,17],"players":[{"id":123,"xpts":20.1}, ...]}
]}
Each provider is assessed independently. No averaging across providers.
"""
import argparse, datetime as dt, json, pathlib

def parse_time(value):
    return dt.datetime.fromisoformat(value.replace("Z","+00:00"))

def audit_forecasts(payload, official_player_ids, now=None):
    now=now or dt.datetime.now(dt.timezone.utc)
    problems=[]; warnings=[]; providers={}
    for src in payload.get("providers",[]):
        name=src.get("name","")
        if not name or name in providers:
            problems.append("missing_or_duplicate_provider");continue
        if not src.get("url","").startswith("https://"):
            problems.append(f"{name}:missing_https_provenance")
        try:
            age=(now-parse_time(src["retrieved_at_utc"])).total_seconds()
            if age<0 or age>48*3600: warnings.append(f"{name}:forecast_age_outside_48h")
        except (KeyError,ValueError,TypeError):
            problems.append(f"{name}:invalid_timestamp")
        horizon=src.get("horizon_gws",[])
        if not horizon or any(not isinstance(g,int) for g in horizon) or sorted(set(horizon))!=horizon:
            problems.append(f"{name}:invalid_horizon")
        player_map={}
        for p in src.get("players",[]):
            pid=p.get("id")
            val=p.get("xpts")
            if pid not in official_player_ids: problems.append(f"{name}:unknown_player_id:{pid}")
            if pid in player_map: problems.append(f"{name}:duplicate_player_id:{pid}")
            if not isinstance(val,(int,float)) or isinstance(val,bool) or not (-10<=val<=200):
                problems.append(f"{name}:invalid_xpts:{pid}")
            else: player_map[pid]=val
        providers[name]={"horizon":horizon,"players":player_map}
    if len(providers)<2: warnings.append("fewer_than_two_independent_providers")
    return {"status":"BLOCKED" if problems else "CONDITIONAL" if warnings else "PASS",
            "errors":problems,"warnings":warnings,"providers":providers}

def compare_same_provider(report, out_id, in_id):
    comparisons=[]
    for name,src in report["providers"].items():
        vals=src["players"]
        if out_id in vals and in_id in vals:
            comparisons.append({"provider":name,"horizon_gws":src["horizon"],
                                "out_xpts":vals[out_id],"in_xpts":vals[in_id],
                                "difference":round(vals[in_id]-vals[out_id],2)})
    return comparisons

def main():
    p=argparse.ArgumentParser()
    p.add_argument("--forecasts",required=True)
    p.add_argument("--official-audit",required=True)
    p.add_argument("--output",default="data/latest-external-model-audit.json")
    args=p.parse_args()
    audit=json.loads(pathlib.Path(args.official_audit).read_text())
    ids={x["id"] for x in audit.get("official_player_catalog",audit["players"])}
    payload=json.loads(pathlib.Path(args.forecasts).read_text())
    result=audit_forecasts(payload,ids)
    if audit["status"]=="BLOCKED":
        result["errors"].append("official_fpl_audit_blocked");result["status"]="BLOCKED"
    pathlib.Path(args.output).write_text(json.dumps(result,indent=2)+"\n")
    print(json.dumps({"status":result["status"],"errors":result["errors"],"warnings":result["warnings"]},indent=2))
    if result["status"]=="BLOCKED":raise SystemExit(2)
if __name__=="__main__":main()
