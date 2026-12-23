import unittest, copy, json, sqlite3
from pathlib import Path
from engine import decide, device, fit_prior, batch

base=Path(__file__).parent
data=json.loads((base/"example.json").read_text(encoding="utf-8-sig"))
class Tests(unittest.TestCase):
    def setUp(self):
        self.x=copy.deepcopy(data["base"])
    def test_up(self):
        self.assertEqual(decide(self.x,20)["review_pair"],["3.00","4.20"])
    def test_down(self):
        self.assertEqual(decide(dict(self.x,sales=2000,spent=2400),20)["new"],"3.80")
    def test_device(self):
        self.assertEqual([device("0"),device(1)],[1,2])
        self.x["report"]["platform"]=0
        self.assertEqual(decide(dict(self.x,opening=3),20)["review_pair"],["3.10","4.00"])
    def test_time(self):
        self.assertEqual(fit_prior(data["history"],data["asof"],data["cohort"]),20)
        with self.assertRaises(ValueError):
            fit_prior(data["history"],"2026-12-03",data["cohort"])
    def test_ambiguous(self):
        self.x["listing"]*=2
        self.assertEqual(decide(self.x,20)["action"],"HOLD")
    def test_wrong_shop(self):
        self.x["listing"][0]["shop"]="other"
        self.assertEqual(decide(self.x,20)["action"],"HOLD")
    def test_rank(self):
        self.x["listing"][0]["searchPromoteRankEnable"]=1
        self.assertEqual(decide(self.x,20)["action"],"HOLD")
    def test_guards(self):
        for key,val in dict(complete=False,active=False,in_stock=False,watermark_lag_min=21,normal_day=False,
            cooldown_h=1,automatedBiddingType=2,opening=3,cap=4,expected_pair=[3,5],manual_control_clear=False,
            tick=1,changes_today=2,clicks=30,sales=4000,store_spend=9000,spent=5000,curve=0,
            approved_scope=False,growth_ok=False,stable_coefficients=False,weak_exposure=False,
            single_sku=False,cost="NaN",sales_low=0).items():
            with self.subTest(key=key):
                self.assertEqual(decide(dict(self.x,**{key:val}),20)["action"],"HOLD")
    def test_batch(self):
        self.x["risk_reserve"]=400
        b=copy.deepcopy(self.x)
        b["listing"][0]["id"]="302"
        b["listing"][0]["keywordName"]=b["report"]["keywordName"]="B"
        self.assertEqual([y["action"] for y in batch([self.x,b],20)],["UP","HOLD"])
        self.assertEqual(batch([self.x,self.x],20)[1]["reason"],"duplicate")
    def test_exact_only(self):
        self.x["report"]["targetingType"]=4
        self.x["listing"][0]["type"]=4
        self.assertEqual(decide(self.x,20)["action"],"HOLD")
    def test_rolling(self):
        import learn
        rows=learn.generate()
        self.assertFalse(learn.run(rows)["auto_publish"])
        self.assertEqual(learn.run(rows[:55])["recommendation"],"retain_insufficient_history")
        before=learn.run(rows)["candidate_weight"]
        for r in rows[-28:]:
            r["kw_revenue"]=99999
        self.assertEqual(learn.run(rows)["candidate_weight"],before)
    def test_schema(self):
        db=sqlite3.connect(":memory:")
        db.executescript((base/"schema.sql").read_text(encoding="utf-8-sig"))
        db.close()

if __name__=="__main__":
    unittest.main(verbosity=2)
