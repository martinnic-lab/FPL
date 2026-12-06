"""Five independent, evidence-gated FPL research agents.

Agents operate on separately sourced evidence; none creates player forecasts.
They each write an auditable report. An orchestrator aggregates disagreement.
"""
import argparse,datetime as dt,json,math,pathlib
from collections import Counter

def safe_load(path):
    try:return json.loads(pathlib.Path(path).read_text())
    except (OSError,ValueError):return {}

def agent_forecasts(official,external):
    sources=matching_providers(official, external)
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
    clubs = Counter(p.get("club") for p in squad)
    valid = (official.get("status") in ("PASS", "CONDITIONAL")
             and len(squad) == 15 and len({p.get("id") for p in squad}) == 15
             and all(type(p.get("id")) is int for p in squad)
             and pos == [2, 5, 5, 3] and None not in clubs
             and max(clubs.values(), default=0) <= 3)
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
    if len(matching_providers(official, external))<2:warnings.append("less_than_two_independent_sources")
    if not official.get("current_bank_verified"):warnings.append("unverified_bank")
    if not official.get("current_free_transfers_verified"):warnings.append("unverified_free_transfers")
    if not official.get("current_selling_prices_verified"):warnings.append("unverified_selling_prices")
    return {"agent":"red_team","status":"BLOCKED" if warnings else "CONDITIONAL","challenges":warnings}

def matching_providers(official, external):
    """Compare only audited projections for the exact next deadline and GW."""
    gw = official.get("next_gw")
    deadline = official.get("deadline_utc")
    if not gw or not deadline or external.get("gameweek") != gw or external.get("deadline_utc") != deadline:
        return {}
    return {name: data for name, data in external.get("providers", {}).items()
            if data.get("horizon") == [gw] and isinstance(data.get("players"), dict)}

def projection(values, player_id):
    value = values.get(str(player_id), values.get(player_id))
    return value if type(value) in (int, float) and math.isfinite(value) else None

def plans(official, external):
    """Baseline and up to four public-squad research options; not actionable moves."""
    if not agent_legality(official, external)["squad_valid"]:
        return []
    squad = official["players"]
    owned = {p["id"] for p in squad}
    clubs = Counter(p["club"] for p in squad)
    pairs = {}
    for outgoing in squad:
        for incoming in official.get("official_player_catalog", []):
            if (type(incoming.get("id")) is not int or incoming["id"] in owned
                or incoming.get("position") != outgoing["position"]
                or incoming.get("status") != "a" or not incoming.get("club")
                or clubs[incoming["club"]] - (incoming["club"] == outgoing["club"]) >= 3):
                continue
            pairs[outgoing["id"], incoming["id"]] = (outgoing, incoming)

    providers = matching_providers(official, external)
    comparisons = {}
    rankings = {}
    for name, provider in sorted(providers.items()):
        values = provider["players"]
        deltas = {}
        for pair in pairs:
            before, after = (projection(values, player_id) for player_id in pair)
            if before is not None and after is not None:
                delta = round(after - before, 4)
                deltas[pair] = delta
                comparisons.setdefault(pair, {})[name] = {
                    "horizon": provider["horizon"], "raw_player_xpts_difference": delta,
                    "not_squad_delta": True,
                }
        rankings[name] = sorted((pair for pair, gain in deltas.items() if gain > 0),
                                key=lambda pair: (-deltas[pair], pair))

    # Select in rank order from each provider independently; never average xPts.
    selected = []
    for rank in range(4):
        for ranked in rankings.values():
            if rank < len(ranked) and ranked[rank] not in selected and len(selected) < 4:
                selected.append(ranked[rank])

    def row(key, kind, description, pair=None):
        return {"id": key, "type": kind, "description": description,
                "out_id": pair[0] if pair else None, "in_id": pair[1] if pair else None,
                "source_player_differences": comparisons[pair] if pair else {},
                "status": "RESEARCH_ONLY", "affordability_verified": False,
                "net_six_gw_gain_verified": False}

    result = [row("A", "Roll", "No transfer baseline")]
    for letter, pair in zip("BCDE", selected):
        outgoing, incoming = pairs[pair]
        result.append(row(letter, "Single transfer",
                          f"{outgoing['name']} → {incoming['name']}", pair))
    return result

def run(official,external):
    agents=[fn(official,external) for fn in
            (agent_forecasts,agent_minutes,agent_legality,agent_strategy,agent_red_team)]
    return {"generated_at_utc":dt.datetime.now(dt.timezone.utc).isoformat(),
            "entry_id":1580840,"gameweek":official.get("next_gw"),
            "agents":agents,"plans":plans(official,external),
            "official_audit_status":official.get("status", "MISSING"),
            "official_errors":official.get("errors", []),
            "published_squad_gameweek":official.get("latest_public_squad_gameweek"),
            "squad_scope":official.get("squad_scope"),
            "latest_public_chip":official.get("latest_public_chip"),
            "planning_squad_gameweek":official.get("planning_squad_gameweek"),
            "planning_squad_scope":official.get("planning_squad_scope"),
            "recommendation_status":"PROVISIONAL_RESEARCH_ONLY",
            "automatic_transfers":False,
            "approval_gate":"No numerical six-GW ranking or affordability until actual provider and private squad data pass."}

def main():
    p=argparse.ArgumentParser()
    p.add_argument("--agent",choices=["forecast","minutes","legality","six_gw_strategy","red_team","all"],default="all")
    p.add_argument("--official",default="/tmp/fpl-audit.json")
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
