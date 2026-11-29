"""Single-horizon legal transfer and best-XI evaluator using external xPts only.

No player projections are generated. This is NOT a multi-GW optimizer.
"""
def lineup(squad, points):
    if len(squad)!=15 or len({p["id"] for p in squad})!=15: raise ValueError("invalid_squad")
    bypos={i:[p for p in squad if p["position"]==i] for i in range(1,5)}
    if [len(bypos[i]) for i in range(1,5)] != [2,5,5,3]: raise ValueError("invalid_positions")
    if any(str(p["id"]) not in points for p in squad):raise ValueError("missing_xpts")
    best=None
    for d in range(3,6):
        for m in range(2,6):
            f=10-d-m
            if f<1 or f>3:continue
            chosen=[]
            for pos,n in ((1,1),(2,d),(3,m),(4,f)):
                chosen+=sorted(bypos[pos],key=lambda p:points[str(p["id"])],reverse=True)[:n]
            if len(chosen)!=11:continue
            score=sum(points[str(p["id"])] for p in chosen)
            captain=max(chosen,key=lambda p:points[str(p["id"])])
            total=score+points[str(captain["id"])]
            if best is None or total>best["xpts"]:
                best={"xpts":round(total,2),"captain":captain["id"],"starting_ids":[p["id"] for p in chosen]}
    return best

def evaluate(squad, plan, official, provider):
    outs=plan.get("out",[]);ins=plan.get("in",[])
    if len(outs)!=len(ins) or len(outs)>2: return {"status":"BLOCKED","reason":"invalid_transfer_count"}
    ids={p["id"] for p in squad}
    catalog={p["id"]:p for p in official}
    if any(i not in ids for i in outs) or any(i in ids for i in ins) or len(set(ins))!=len(ins):
        return {"status":"BLOCKED","reason":"invalid_player_selection"}
    if any(i not in catalog for i in ins):return {"status":"BLOCKED","reason":"unknown_incoming_player"}
    bank=plan.get("bank_tenths")
    selling=plan.get("selling_prices_tenths",{})
    if bank is None or any(str(i) not in selling for i in outs):
        return {"status":"BLOCKED","reason":"unverified_bank_or_selling_prices"}
    cost=sum(catalog[i]["price_tenths"] for i in ins)
    funds=bank+sum(selling[str(i)] for i in outs)
    if cost>funds:return {"status":"BLOCKED","reason":"unaffordable"}
    new=[p for p in squad if p["id"] not in outs]+[catalog[i] for i in ins]
    if len(new)!=15 or [sum(p["position"]==k for p in new) for k in range(1,5)]!=[2,5,5,3]:
        return {"status":"BLOCKED","reason":"illegal_squad_composition"}
    clubs={}
    for p in new:clubs[p["club"]]=clubs.get(p["club"],0)+1
    if max(clubs.values())>3:return {"status":"BLOCKED","reason":"club_quota"}
    try:
        old=lineup(squad,provider["players"])
        new_lineup=lineup(new,provider["players"])
    except ValueError as e:return {"status":"BLOCKED","reason":str(e)}
    hits=plan.get("hit_cost",0)
    if not isinstance(hits,(int,float)) or hits<0:return {"status":"BLOCKED","reason":"invalid_hits"}
    return {"status":"COMPARABLE","source":provider.get("name"),"horizon_gws":provider.get("horizon"),
            "baseline_xpts":old["xpts"],"new_xpts":new_lineup["xpts"],
            "net_xpts_delta":round(new_lineup["xpts"]-old["xpts"]-hits,2),
            "remaining_bank_tenths":funds-cost,"new_lineup":new_lineup,
            "warning":"Single-horizon lineup xPts; excludes bench autosubs, future FT value, chips and multiweek path optimization."}
