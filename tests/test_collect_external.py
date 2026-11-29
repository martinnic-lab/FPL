import datetime as dt,unittest
from scripts.collect_external import collect,normalize
NOW=dt.datetime(2026,11,29,18,tzinfo=dt.timezone.utc)
def boot():
    return {"events":[{"id":13,"is_next":True,"deadline_time":"2026-12-01T18:30:00Z"}],
            "elements":[{"id":i} for i in range(1,402)]}
def payload(cat=True):
    if cat:return {"gameweek":13,"players":[{"id":i,"xp":4.0} for i in range(1,402)]}
    return {"gameweek":13,"rows":[{"player_id":i,"xP":3.5} for i in range(1,402)]}
class ExternalFeedTests(unittest.TestCase):
    def test_two_sources_distinct(self):
        def fetch(url):return payload("fplcat" in url)
        r=collect(boot(),fetch,NOW)
        self.assertEqual(r["status"],"PASS")
        self.assertEqual(r["providers"]["FPL Cat"]["players"][1],4.0)
        self.assertEqual(r["providers"]["Sideline Quant"]["players"][1],3.5)
    def test_dgw_rows_sum(self):
        p=payload(False);p["rows"].append({"player_id":1,"xP":2.5})
        r=normalize("Sideline Quant",p,13,"https://example.com",NOW.isoformat())
        self.assertEqual(next(x["xpts"] for x in r["players"] if x["id"]==1),6.0)
    def test_wrong_gw_rejected(self):
        p=payload();p["gameweek"]=12
        with self.assertRaises(ValueError):normalize("FPL Cat",p,13,"https://example.com",NOW.isoformat())
    def test_missing_source_blocks(self):
        def fetch(url):
            if "sidelinequant" in url:raise OSError("unavailable")
            return payload()
        r=collect(boot(),fetch,NOW)
        self.assertEqual(r["status"],"BLOCKED")
    def test_unknown_player_blocks(self):
        b=boot();b["elements"]=[{"id":i} for i in range(1,400)]
        r=collect(b,lambda url:payload("fplcat" in url),NOW)
        self.assertEqual(r["status"],"BLOCKED")
if __name__=="__main__":unittest.main()
