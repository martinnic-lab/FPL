"""Deterministic red-team gate for externally supplied FPL transfer proposals.

No in-house xPts forecasts. Compares same-provider, same-horizon inputs.
Input:
{"plans":[{"name":"Roll","out":[],"in":[],"hit_cost":0},
          {"name":"Swap","out":[1],"in":[2],"hit_cost":0}],
 "official_audit":"data/latest-audit.json",
 "external_audit":"data/latest-external-model-audit.json"}
All candidate IDs must appear in a model provider's players list. Net points are
raw published xPts differences minus hit cost; NOT a full legal squad optimizer.
"""
import argparse, json, pathlib

def review(plans, official, external):
    findings=[]
    critical=[]
    if official.get("status")!="PASS":
        critical.append("official_and_private_team_gate_not_passed")
    if external.get("status")!="PASS":
        critical.append("external_forecast_gate_not_passed")
    if not any(not p.get("out") and not p.get("in") for p in plans):
        critical.append("missing_roll_baseline")
    for plan in plans:
        name=plan.get("name","unnamed")
        outs=plan.get("out",[])
        ins=plan.get("in",[])
        hit=plan.get("hit_cost",0)
        errors=[]
        if len(outs)!=len(ins):errors.append("unequal_in_out")
        if len(set(outs))!=len(outs) or len(set(ins))!=len(ins):errors.append("duplicate_player")
        if not isinstance(hit,(int,float)) or hit<0:errors.append("invalid_hit_cost")
        provider_results=[]
        for source, model in external.get("providers",{}).items():
            pts=model.get("players",{})
            # JSON roundtrip turns numeric IDs into strings.
            missing=[pid for pid in outs+ins if str(pid) not in pts and pid not in pts]
            if missing:
                provider_results.append({"source":source,"status":"INSUFFICIENT","missing_ids":missing})
                continue
            get=lambda pid: pts[str(pid)] if str(pid) in pts else pts[pid]
            delta=sum(get(i) for i in ins)-sum(get(i) for i in outs)-hit
            provider_results.append({"source":source,"status":"COMPARABLE",
                                     "horizon_gws":model["horizon"],"net_raw_xpts_delta":round(delta,2)})
        if not provider_results:errors.append("no_forecast_sources")
        findings.append({"plan":name,"errors":errors,"provider_comparisons":provider_results})
    # Source-level disagreement is visible, never collapsed into a fabricated ensemble.
    return {"status":"BLOCKED" if critical or any(f["errors"] for f in findings) else "CONDITIONAL",
            "critical":critical,"plans":findings,
            "warning":"Raw player xPts delta is not squad-level gain; no lineup, captain, bench, bank, chip or future FT solver is implemented.",
            "transfer_recommendation_authorized":False}

def main():
    p=argparse.ArgumentParser()
    p.add_argument("--plans",required=True)
    p.add_argument("--official-audit",default="data/latest-audit.json")
    p.add_argument("--external-audit",default="data/latest-external-model-audit.json")
    p.add_argument("--output",default="data/latest-red-team.json")
    a=p.parse_args()
    read=lambda path:json.loads(pathlib.Path(path).read_text())
    result=review(read(a.plans)["plans"],read(a.official_audit),read(a.external_audit))
    pathlib.Path(a.output).write_text(json.dumps(result,indent=2)+"\n")
    print(json.dumps({"status":result["status"],"critical":result["critical"]},indent=2))
    if result["status"]=="BLOCKED":raise SystemExit(2)
if __name__=="__main__":main()
