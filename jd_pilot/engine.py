"""Offline only. No credentials, network, platform writes or scheduling."""
from decimal import Decimal as D, ROUND_CEILING, ROUND_FLOOR
from datetime import date, timedelta
from pathlib import Path
import json

def number(x):
    v = D(str(x))
    if not v.is_finite() or v < 0:
        raise ValueError("nonnegative finite values required")
    return v

def device(platform):
    return {"0": 1, "1": 2}[str(platform)]

def match(row, listing):
    # The caller supplies exactly one effective snapshot scoped to a store/PIN.
    keys = ("shop", "pin", "campaignId", "groupId", "keywordName")
    found = [k for k in listing if all(str(row[f]) == str(k[f]) for f in keys)
             and str(k["type"]) == str(row["targetingType"])]
    if len(found)!=1 or str(found[0]["type"]) !="1":
        raise ValueError("identity")
    k=found[0]
    if str(k["keyWordType"])!="1" or str(k["searchPromoteRankEnable"])!="0":
        raise ValueError("excluded")
    if not str(k["id"]).isdigit() or int(k["id"])<=0:
        raise ValueError("missing id")
    return k

def fit_prior(history, asof, cohort):
    """Prior for a single pre-filtered cohort excluding the current keyword.
    One final-as-of aggregate per click date. Duplicate observations rejected."""
    cutoff=date.fromisoformat(asof)
    seen=set()
    revenue=clicks=D(0)
    for r in history:
        if r["cohort"]!=cohort or date.fromisoformat(r["available"])>cutoff:
            continue
        dt=date.fromisoformat(r["date"])
        if not cutoff-timedelta(days=35)<=dt<=cutoff-timedelta(days=8):
            continue
        if dt in seen or date.fromisoformat(r["available"])<dt+timedelta(days=8):
            raise ValueError("invalid or duplicate prior")
        seen.add(dt)
        revenue+=number(r["revenue"])
        clicks+=number(r["clicks"])
    if clicks<500:
        raise ValueError("insufficient peer history")
    return revenue/clicks

def decide(x, prior):
    # Input is the strategy feature contract, not the raw JD response.
    out={"action":"HOLD","reason":"invalid_input"}
    def stop(reason):
        return dict(out,reason=reason)
    try:
        for key in ("approved_scope","complete","single_sku","in_stock","active",
                    "normal_day","manual_control_clear","stable_coefficients"):
            if x[key] is not True:
                return stop(key)
        if (x["campaignType"],x["putType"],x["automatedBiddingType"])!=(2,3,0):
            return stop("managed")
        if number(x["watermark_lag_min"])>20 or number(x["cooldown_h"])<2:
            return stop("stale_or_cooldown")
        if number(x["changes_today"])>=2:
            return stop("daily_limit")
        k=match(x["report"],x["listing"])
        dev=device(x["report"]["platform"])
        pc,wl=map(number,(k["keywordPCPrice"],k["keywordWlPrice"]))
        price=pc if dev==1 else wl
        start,lo,hi,step=[number(x[j]) for j in ("opening","floor","cap","tick")]
        if min(lo,step,start,pc,wl)<=0 or not lo<=price<=hi or price%step:
            return stop("invalid_price")
        if [pc,wl]!=list(map(number,x["expected_pair"])):
            return stop("external_change")
        out.update(keyword_id=str(k["id"]),devType=dev,old=str(price))
        clicks,cost,sales,share=[number(x[j]) for j in ("clicks","cost","sales","share")]
        if clicks<100 or cost<=0 or share<=0 or share>1 or number(prior)<=0:
            return stop("insufficient_history")
        value=(sales+50*number(prior))/(clicks+50)
        ratio=value*share/(cost/clicks)
        spent,budget,curve,store,forecast,target=[number(x[j]) for j in
            ("spent","budget","curve","store_spend","sales_low","target_rate")]
        if not (0<curve<=1 and 0<target<1 and budget>0 and forecast>0 and store>=spent):
            return stop("bad_budget")
        pace=spent/(budget*curve)
        headroom=target*forecast-store-number(x["reserved"])
        out.update(value=str(round(value,4)),ratio=str(round(ratio,4)),
                   pace=str(round(pace,4)),headroom=str(headroom))
        if spent>=budget:
            return stop("budget_exhausted")
        risk=number(x["risk_reserve"])
        if (ratio>=D("1.2") and pace<=D(".90") and x["weak_exposure"] is True
            and risk>0 and min(headroom,budget-spent)>=risk and x["growth_ok"] is True):
            raw=price*D("1.05")
            new=(raw/step).to_integral_value(rounding=ROUND_FLOOR)*step
            why="efficient_underpace"
        elif ratio<=D(".80") and (pace>=D("1.10") or headroom<=0):
            raw=price*D(".95")
            new=(raw/step).to_integral_value(rounding=ROUND_CEILING)*step
            why="inefficient_pressure"
        else:
            return stop("hold_or_review")
        if (new==price or not lo<=new<=hi or abs(new-start)>start*D(".10")
            or abs(new-price)>price*D(".05")):
            return stop("price_guard")
        return dict(out,action="UP" if new>price else "DOWN",new=str(new),
                    reason=why,review_pair=[str(new if dev==1 else pc),str(new if dev==2 else wl)])
    except (KeyError,TypeError,ValueError,ArithmeticError):
        return stop("invalid_or_ambiguous")

def batch(rows, prior):
    """One shop/PIN and one plan per batch. Reserve uplift risk serially."""
    if not rows:
        return []
    def scope(x):
        return (tuple(x["report"][k] for k in ("shop","pin","campaignId")),
                tuple(x[k] for k in ("budget","spent","reserved","target_rate","sales_low","store_spend")))
    if any(scope(r)!=scope(rows[0]) for r in rows):
        raise ValueError("inconsistent scope")
    seen=set()
    reserved=D(0)
    results=[]
    for x in rows:
        y=decide(dict(x,reserved=number(x["reserved"])+reserved),prior)
        if "keyword_id" in y:
            key=(x["report"]["groupId"],y["keyword_id"])
            if key in seen:
                y={"action":"HOLD","reason":"duplicate"}
            elif y["action"]=="UP" and number(x["spent"])+reserved+number(x["risk_reserve"])>number(x["budget"]):
                y={"action":"HOLD","reason":"plan_reserve"}
            elif y["action"]!="HOLD":
                seen.add(key)
                if y["action"]=="UP":
                    reserved+=number(x["risk_reserve"])
        results.append(y)
    return results

if __name__=="__main__":
    base=Path(__file__).parent
    data=json.loads((base/"example.json").read_text(encoding="utf-8-sig"))
    p=fit_prior(data["history"],data["asof"],data["cohort"])
    print(json.dumps({"prior":str(p),"mode":"OFFLINE",
        "cases":{n:decide({**data["base"],**patch},p)
                 for n,patch in data["cases"].items()}},indent=2))
