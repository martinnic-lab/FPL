"""Refresh public post-deadline FPL snapshot from official endpoints.

Public squad != editable pre-deadline squad. Never assert private bank/FT/selling prices.
"""
import argparse,datetime as dt,json,pathlib
from scripts.audit_fpl import fetch,ENTRY

def build(bootstrap,picks,gw,now=None):
    now=now or dt.datetime.now(dt.timezone.utc)
    elements={p["id"]:p for p in bootstrap["elements"]}
    clubs={t["id"]:t["short_name"] for t in bootstrap["teams"]}
    events=bootstrap["events"]
    current=next((e for e in events if e.get("is_current")),None)
    next_event=next((e for e in events if e.get("is_next")),None)
    squad=[]
    for pick in picks["picks"]:
        p=elements[pick["element"]]
        squad.append({"id":p["id"],"name":p["web_name"],"club":clubs[p["team"]],
                      "position":p["element_type"],"current_market_price_tenths":p["now_cost"],
                      "status":p["status"],"news":p.get("news","")})
    return {"schema_version":1,"entry_id":ENTRY,"collected_at_utc":now.isoformat().replace("+00:00","Z"),
            "latest_public_squad_gameweek":gw,"squad_scope":"post_deadline_public_only",
            "live_predeadline_team_verified":False,"current_bank_verified":False,
            "current_free_transfers_verified":False,"current_selling_prices_verified":False,
            "current_gameweek":current["id"] if current else None,
            "current_gameweek_finished":bool(current and current.get("finished")),
            "next_gameweek":next_event["id"] if next_event else None,
            "next_deadline_utc":next_event["deadline_time"] if next_event else None,"squad":squad}

def main():
    p=argparse.ArgumentParser();p.add_argument("--output",default="data/latest-public-refresh.json")
    args=p.parse_args()
    bootstrap=fetch("bootstrap-static/")
    events=bootstrap["events"]
    current=next((e for e in events if e.get("is_current")),None)
    if current: gw=current["id"]
    else:
        finished=[e for e in events if e.get("finished")]
        if not finished:raise RuntimeError("No published gameweek found")
        gw=max(e["id"] for e in finished)
    picks=fetch(f"entry/{ENTRY}/event/{gw}/picks/")
    result=build(bootstrap,picks,gw)
    target=pathlib.Path(args.output);target.parent.mkdir(parents=True,exist_ok=True)
    target.write_text(json.dumps(result,indent=2)+"\n")
    print(f"Refreshed public GW{gw} squad; private transfer state remains unverified.")
if __name__=="__main__":main()
