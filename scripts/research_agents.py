"""Five independent, evidence-gated FPL research agents.

Agents operate on separately sourced evidence; none creates player forecasts.
They each write an auditable report. An orchestrator aggregates disagreement.
"""
import argparse,datetime as dt,json,pathlib

def safe_load(path):
    try:return json.loads(pathlib.Path(path).read_text())
    except (OSError,ValueError):return {}

def pick(squad,name):
    return next((p for p in squad if p.get("name","").lower()==name.lower()),None)

def agent_forecasts(official,external):
    sources=external.get("providers",{})
    checks=[]
    for name,s in sources.items():
        horizon=s.get("horizon",[])
        checks.append({"provider":name,"horizon":horizon,"player_count":len(s.get("players",{})),
                       "usable":bool(horizon and len(s.get("players",{}))>=300)})
    return {"agent":"forecast","status":"PASS" if any(x["usable"] for x in checks) else "BLOCKED",
            "checks":checks,"warnings":external.get("warnings",[]),"errors":external.get("errors",[])}

def agent_minutes(official,external):
    players=official.get("players",[])
    alerts=[{"player":p.get("name"),"status":p.get("status"),"news":p.get("news","")}
            for p in players if p.get("status") not in (None,"a")]
    return {"agent":"minutes","status":"CONDITIONAL","alerts":alerts,
            "reason":"Official flags are not independent projected minutes; require dated lineup forecasts."}

def agent_legality(official,external):
    squad=official.get("players",[])
    pos=[sum(p.get("position")==i for p in squad) for i in range(1,5)]
    valid=len(squad)==15 and len({p.get("id") for p in squad})==15 and pos==[2,5,5,3]
    return {"agent":"legality","status":"CONDITIONAL" if valid else "BLOCKED",
            "position_counts":pos,"squad_valid":valid,
            "bank_verified":official.get("current_bank_verified",False),
            "free_transfers_verified":official.get("current_free_transfers_verified",False),
            "selling_prices_verified":official.get("current_selling_prices_verified",False),
            "reason":"Do not assert affordability or hit cost without editable team state."}

def agent_strategy(official,external):
    return {"agent":"six_gw_strategy","status":"BLOCKED",
            "reason":"One-GW projections cannot establish six-GW gains; requires per-GW external xPts and legal transfer-path solver.",
            "roll_transfer_baseline":"REQUIRED","chip_use":"NO_VERIFIED_OPTIMUM"}

def agent_red_team(official,external):
    warnings=[]
    if official.get("squad_scope")!="live_editable_verified":warnings.append("public_post_deadline_squad_not_editable")
    if len(external.get("providers",{}))<2:warnings.append("less_than_two_independent_sources")
    if not official.get("current_bank_verified"):warnings.append("unverified_bank")
    if not official.get("current_free_transfers_verified"):warnings.append("unverified_free_transfers")
    if not official.get("current_selling_prices_verified"):warnings.append("unverified_selling_prices")
    return {"agent":"red_team","status":"BLOCKED" if warnings else "CONDITIONAL","challenges":warnings}

def plans(official,external):
    squad=official.get("players",[])
    options=[
      ("A","Roll","No transfer",None,None),
      ("B","Midfield","Cherki → Wirtz","Cherki","Wirtz"),
      ("C","Midfield value","King → Groß","King","Groß"),
      ("D","Defence","Diop → Jacquet","Diop","Jacquet"),
      ("E","Two transfers","Cherki → Wirtz; Diop → Jacquet",None,None)]
    catalog={p.get("name","").lower():p for p in official.get("official_player_catalog",[])}
    result=[]
    for key,kind,description,out_name,in_name in options:
        out=pick(squad,out_name) if out_name else None
        inc=catalog.get(in_name.lower()) if in_name else None
        per_source={}
        if out and inc:
            for name,provider in external.get("providers",{}).items():
                values=provider.get("players",{})
                a=values.get(str(out["id"]),values.get(out["id"]))
                b=values.get(str(inc["id"]),values.get(inc["id"]))
                if isinstance(a,(int,float)) and isinstance(b,(int,float)):
                    per_source[name]={"horizon":provider.get("horizon"),"raw_player_xpts_difference":round(b-a,2),
                                      "not_squad_delta":True}
        result.append({"id":key,"type":kind,"description":description,
                       "out_id":out.get("id") if out else None,
                       "in_id":inc.get("id") if inc else None,
                       "source_player_differences":per_source,
                       "status":"RESEARCH_ONLY","affordability_verified":False,
                       "net_six_gw_gain_verified":False})
    return result

def run(official,external):
    agents=[fn(official,external) for fn in
            (agent_forecasts,agent_minutes,agent_legality,agent_strategy,agent_red_team)]
    return {"generated_at_utc":dt.datetime.now(dt.timezone.utc).isoformat(),
            "entry_id":1580840,"gameweek":external.get("gameweek",official.get("next_gameweek")),
            "agents":agents,"plans":plans(official,external),
            "recommendation_status":"PROVISIONAL_RESEARCH_ONLY",
            "automatic_transfers":False,
            "approval_gate":"No numerical six-GW ranking or affordability until actual provider and private squad data pass."}

def main():
    p=argparse.ArgumentParser()
    p.add_argument("--agent",choices=["forecast","minutes","legality","six_gw_strategy","red_team","all"],default="all")
    p.add_argument("--official",default="data/latest-summary.json")
    p.add_argument("--external",default="/tmp/fpl-models.json")
    p.add_argument("--output",default="/tmp/fpl-agents.json")
    a=p.parse_args()
    report=run(safe_load(a.official),safe_load(a.external))
    if a.agent!="all":
        report={"generated_at_utc":report["generated_at_utc"],"entry_id":report["entry_id"],
                "gameweek":report["gameweek"],"agent":next(x for x in report["agents"] if x["agent"]==a.agent)}
    pathlib.Path(a.output).write_text(json.dumps(report,indent=2,ensure_ascii=False)+"\n")
    print(json.dumps({"gameweek":report["gameweek"],"report":report.get("agent",{}).get("agent","aggregated"),
                      "status":report.get("agent",{}).get("status",report.get("recommendation_status"))},indent=2))
if __name__=="__main__":main()
