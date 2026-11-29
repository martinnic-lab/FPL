import datetime as dt
import unittest
from scripts.external_models import audit_forecasts,compare_same_provider
NOW=dt.datetime(2026,11,29,18,0,tzinfo=dt.timezone.utc)
def source(name,ids=(1,2),horizon=(13,14,15)):
    return {"name":name,"url":"https://example.org/model","retrieved_at_utc":"2026-11-29T17:00:00Z",
            "horizon_gws":list(horizon),"players":[{"id":i,"xpts":10+i} for i in ids]}
class ModelTests(unittest.TestCase):
    def test_same_provider_only(self):
        r=audit_forecasts({"providers":[source("A"),source("B")]},{1,2},NOW)
        self.assertEqual(r["status"],"PASS")
        self.assertEqual(len(compare_same_provider(r,1,2)),2)
    def test_unknown_player_blocks(self):
        r=audit_forecasts({"providers":[source("A",ids=(1,999)),source("B")]},{1,2},NOW)
        self.assertEqual(r["status"],"BLOCKED")
    def test_no_provider_data_is_not_a_prediction(self):
        r=audit_forecasts({"providers":[]},{1,2},NOW)
        self.assertEqual(compare_same_provider(r,1,2),[])
        self.assertEqual(r["status"],"CONDITIONAL")
    def test_incompatible_horizons_remain_separate(self):
        r=audit_forecasts({"providers":[source("A"),source("B",horizon=(13,14,15,16,17))]},{1,2},NOW)
        self.assertNotEqual(r["providers"]["A"]["horizon"],r["providers"]["B"]["horizon"])
if __name__=="__main__":unittest.main()
