"""Publish a research-only independent source comparison for the public squad.

No private budget or FT inference, no automatic transfer. Reports rank differences
only within each independent provider and marks decisions CONDITIONAL.
"""
import argparse,json,pathlib
from scripts.scenario import lineup

def make_report(official,external):
    squad=official.get("players",[])
    if len(squad)==15 and [sum(p.get("position")==k for p in squad) for k in range(1,5)] != [2,5,5,3]:
        return {"status":"BLOCKED","reason":"invalid_official_position_composition",
                "transfer_recommendation_authorized":False,"sources":{}}
    sources={}
    providers = external.get("providers", {}) if official.get("status") != "BLOCKED" else {}
    for name,model in providers.items():
        values={str(k):v for k,v in model.get("players",{}).items()}
        if len(squad)!=15 or any(str(p["id"]) not in values for p in squad):
            sources[name]={"status":"INSUFFICIENT_SQUAD_PROJECTIONS"};continue
        xi=lineup(squad,values)
        sources[name]={"status":"RESEARCH_ONLY","horizon_gws":model["horizon"],
                       "lineup":xi,"source_url":external.get("attributions",{}).get(name)}
    return {"status":"BLOCKED" if official.get("status")=="BLOCKED" or external.get("status")=="BLOCKED" else "CONDITIONAL",
            "entry_id":official.get("entry_id"),"next_gw":official.get("next_gw"),
            "deadline_utc":official.get("deadline_utc"),"sources":sources,
            "planning_squad_gameweek":official.get("planning_squad_gameweek"),
            "planning_squad_scope":official.get("planning_squad_scope"),
            "transfer_recommendation_authorized":False,
            "why_not":["Live editable squad, actual bank, free transfers and selling prices not authenticated",
                       "No multi-gameweek model horizon from these two sources",
                       "No end-to-end six-gameweek optimizer or chip evaluator"],
            "attribution":"External xPts: FPL Cat (fplcat.com), Sideline Quant (sidelinequant.com). No in-house prediction model."}

def main():
    p=argparse.ArgumentParser()
    p.add_argument("--official",default="/tmp/fpl-audit.json")
    p.add_argument("--external",default="/tmp/fpl-models.json")
    p.add_argument("--output",default="/tmp/fpl-research.json")
    a=p.parse_args()
    read=lambda x:json.loads(pathlib.Path(x).read_text())
    r=make_report(read(a.official),read(a.external))
    pathlib.Path(a.output).write_text(json.dumps(r,indent=2)+"\n")
    print(json.dumps({"status":r["status"],"sources":list(r["sources"])},indent=2))
if __name__=="__main__":main()
