"""Fail-closed official FPL fact audit. Stdlib only; no credentials."""
import argparse, datetime as dt, json, pathlib, urllib.request

BASE = "https://fantasy.premierleague.com/api/"
ENTRY = 1580840

def fetch(path):
    request = urllib.request.Request(BASE + path, headers={"User-Agent": "Nicho11s-FPL-Audit/1.0 (personal use)"})
    with urllib.request.urlopen(request, timeout=25) as response:
        return json.load(response)

def audit(snapshot, bootstrap, fixtures, live, now=None):
    now = now or dt.datetime.now(dt.timezone.utc)
    issues, warnings, players = [], [], []
    teams = {t["id"]: t["short_name"] for t in bootstrap["teams"]}
    elements = {p["id"]: p for p in bootstrap["elements"]}
    events = {e["id"]: e for e in bootstrap["events"]}
    current = next((e for e in bootstrap["events"] if e.get("is_current")), None)
    upcoming = next((e for e in bootstrap["events"] if e.get("is_next")), None)
    if snapshot.get("entry_id") != ENTRY: issues.append("wrong_entry")
    published_gw = snapshot.get("latest_public_squad_gameweek")
    latest_chip = snapshot.get("latest_public_chip")
    if any(c.get("name") == "freehit" and c.get("event") == published_gw
           for c in snapshot.get("used_chips", [])):
        latest_chip = "freehit"
    planning_scope = snapshot.get("planning_squad_scope", snapshot.get("squad_scope"))
    planning_gw = snapshot.get("planning_squad_gameweek", published_gw)
    planning = snapshot.get("planning_squad", snapshot.get("squad", []))
    if latest_chip == "unknown" or planning_scope in ("free_hit_baseline_unavailable", "public_chip_status_unverified"):
        issues.append("planning_squad_unavailable")
    if latest_chip == "freehit":
        if (planning_scope != "pre_free_hit_public_baseline" or type(published_gw) is not int
            or planning_gw != published_gw - 1 or "planning_squad" not in snapshot):
            issues.append("free_hit_baseline_unavailable")
            planning = []
        else:
            warnings.append("post_free_hit_public_baseline_not_editable_team")
    if len(planning) != 15: issues.append("squad_not_15")
    if snapshot.get("squad_scope") != "post_deadline_public_only": warnings.append("unknown_squad_scope")
    if not snapshot.get("live_predeadline_team_verified"): warnings.append("editable_team_unverified")
    for field in ("current_bank_verified", "current_free_transfers_verified", "current_selling_prices_verified"):
        if not snapshot.get(field): warnings.append(field.replace("_verified", "_unverified"))
    stamp = dt.datetime.fromisoformat(snapshot["collected_at_utc"].replace("Z","+00:00"))
    if (now-stamp).total_seconds()>6*3600: issues.append("snapshot_stale_over_6h")
    if upcoming and snapshot.get("next_gameweek") != upcoming["id"]: issues.append("next_gameweek_mismatch")
    if upcoming and snapshot.get("next_deadline_utc") != upcoming["deadline_time"]: issues.append("deadline_mismatch")
    live_by_id = {e["id"]:e for e in (live or {}).get("elements",[])}
    squad_ids=[old["id"] for old in planning]
    if len(set(squad_ids))!=len(squad_ids):issues.append("duplicate_squad_player_ids")
    for old in planning:
        p=elements.get(old["id"])
        if not p:
            issues.append(f"missing_player_id:{old['id']}");continue
        club=teams[p["team"]]
        if club!=old.get("club"): issues.append(f"club_mismatch:{old['id']}:{old.get('club')}->{club}")
        stats=live_by_id.get(p["id"],{}).get("stats",{})
        minutes=stats.get("minutes")
        # Latest official participation takes precedence over undated third-party injury flags.
        players.append({"id":p["id"],"name":p["web_name"],"club":club,"position":p["element_type"],
                        "price_tenths":p["now_cost"],"status":p["status"],"news":p.get("news",""),
                        "live_minutes":minutes,"live_points":stats.get("total_points")})
    if len(players)==15 and [sum(p["position"]==k for p in players) for k in range(1,5)] != [2,5,5,3]:
        issues.append("official_position_composition_invalid")
    future=[f for f in fixtures if f.get("event") and upcoming and f["event"]>=upcoming["id"] and not f.get("finished")]
    if not future: issues.append("future_fixtures_missing")
    if current and snapshot.get("current_gameweek")!=current["id"]: issues.append("current_gameweek_mismatch")
    report={"collected_at_utc":now.isoformat(),"entry_id":ENTRY,"current_gw":current["id"] if current else None,
            "next_gw":upcoming["id"] if upcoming else None,"deadline_utc":upcoming["deadline_time"] if upcoming else None,
            "status":"BLOCKED" if issues else "CONDITIONAL" if warnings else "PASS",
            "errors":issues,"warnings":warnings,"players":players,
            "squad_scope":snapshot.get("squad_scope"),
            "latest_public_squad_gameweek":published_gw,
            "latest_public_chip":latest_chip, "planning_squad_gameweek":planning_gw,
            "planning_squad_scope":planning_scope,
            **{field:snapshot.get(field) is True for field in ("live_predeadline_team_verified",
              "current_bank_verified", "current_free_transfers_verified", "current_selling_prices_verified")},
            "future_fixtures_count":len(future),"official_player_catalog":[{"id":p["id"],"name":p["web_name"],"club":teams[p["team"]],"position":p["element_type"],"price_tenths":p["now_cost"],"status":p["status"]} for p in elements.values()],"recommendations_allowed":not issues and not warnings}
    return report

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("--snapshot",default="data/latest-summary.json")
    parser.add_argument("--output",default="data/latest-audit.json")
    args=parser.parse_args()
    snapshot=json.loads(pathlib.Path(args.snapshot).read_text())
    bootstrap=fetch("bootstrap-static/")
    fixtures=fetch("fixtures/")
    gw=snapshot.get("current_gameweek")
    live=fetch(f"event/{gw}/live/") if gw else {}
    report=audit(snapshot,bootstrap,fixtures,live)
    target=pathlib.Path(args.output);target.parent.mkdir(parents=True,exist_ok=True)
    target.write_text(json.dumps(report,indent=2)+"\n")
    print(json.dumps({"status":report["status"],"errors":report["errors"],"warnings":report["warnings"]},indent=2))
    if report["status"]=="BLOCKED":raise SystemExit(2)

if __name__=="__main__":main()
