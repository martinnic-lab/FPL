import datetime as dt,unittest
from scripts.refresh_snapshot import build
class RefreshTests(unittest.TestCase):
    def test_public_refresh_does_not_claim_private_state(self):
        b={"elements":[{"id":1,"web_name":"Hall","team":5,"element_type":2,"now_cost":51,"status":"a","news":""}],
           "teams":[{"id":5,"short_name":"NEW"}],
           "events":[{"id":12,"is_current":True,"finished":False},
                     {"id":13,"is_next":True,"deadline_time":"2026-12-01T18:30:00Z"}]}
        r=build(b,{"picks":[{"element":1}]},12,dt.datetime(2026,11,29,tzinfo=dt.timezone.utc))
        self.assertFalse(r["current_selling_prices_verified"])
        self.assertFalse(r["live_predeadline_team_verified"])
        self.assertEqual(r["squad"][0]["club"],"NEW")
if __name__=="__main__":unittest.main()
