"""Time-ordered offline validation of prior weight. Synthetic aggregates only."""
from datetime import date, timedelta
from math import sin
from random import Random
from engine import fit_prior
import json

def generate():
    # Synthetic data for one stable keyword and disjoint peer cohort
    rng=Random(731)
    day=date(2026,1,1)
    history=[]
    for i in range(168):
        event=day+timedelta(days=i)
        row={"date":event.isoformat(),"available":(event+timedelta(days=8)).isoformat(),
             "cohort":"shower_general_mobile","clicks":250,"revenue":round(250*(19+sin(i/20)),2)}
        n=rng.randint(6,25)
        row.update(kw_clicks=n,kw_revenue=sum(500 for _ in range(n) if rng.random()<.045))
        history.append(row)
    return history

def windows(rows):
    # Disjoint 7-day evaluation blocks. A block's outcome is only visible after the label lag.
    first=date.fromisoformat(rows[0]["date"])
    for offset in range(35,len(rows)-6,7):
        t=first+timedelta(days=offset)
        cohort=rows[0]["cohort"]
        past=[r for r in rows if t-timedelta(days=35)<=date.fromisoformat(r["date"])<=t-timedelta(days=8)
              and date.fromisoformat(r["available"])<=t]
        prior=float(fit_prior(past,t.isoformat(),cohort))
        train_n=sum(r["kw_clicks"] for r in past)
        train_y=sum(r["kw_revenue"] for r in past)
        if train_n<100: continue
        pred={w:(train_y+w*prior)/(train_n+w) for w in [20,50,100,200]}
        test=rows[offset:offset+7]
        n=sum(r["kw_clicks"] for r in test)
        if not n: continue
        actual=sum(r["kw_revenue"] for r in test)/n
        yield dict(start=t.isoformat(),available=max(r["available"] for r in test),
                   n=n,error={w:n*abs(p-actual) for w,p in pred.items()})

def run(rows):
    if any(date.fromisoformat(b["date"])-date.fromisoformat(a["date"])!=timedelta(days=1)
           for a,b in zip(rows,rows[1:])):
        raise ValueError("expected one row per day in order")
    if len({r["cohort"] for r in rows})!=1: raise ValueError("multiple cohorts")
    blocks=list(windows(rows))
    if len(blocks)<12: return {"recommendation":"retain_insufficient_history"}
    holdout=blocks[-4:]
    dev=[r for r in blocks[:-4] if r["available"]<holdout[0]["start"]]
    if len(dev)<6: return {"recommendation":"retain_insufficient_history"}
    def loss(w,pool):
        return sum(b["error"][w] for b in pool)/sum(b["n"] for b in pool)
    candidate=min([50,20,100,200],key=lambda w:loss(w,dev))
    base=loss(50,holdout)
    challenger=loss(candidate,holdout)
    good=base>0 and challenger<=.95*base and sum(
        r["error"][candidate]<r["error"][50] for r in holdout)>=3
    return {"data":"synthetic_demo","development_blocks":len(dev),"holdout_blocks":len(holdout),
            "baseline_weight":50,"candidate_weight":candidate,
            "baseline_click_weighted_MAE":round(base,4),
            "candidate_click_weighted_MAE":round(challenger,4),
            "recommendation":"review_for_shadow_only" if good else "retain",
            "auto_publish":False}

if __name__=="__main__":
    print(json.dumps(run(generate()),indent=2))
