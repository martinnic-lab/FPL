import datetime as dt
import unittest
from scripts.audit_fpl import audit

NOW=dt.datetime(2026,11,29,18,0,tzinfo=dt.timezone.utc)
def fixtures(): return [{"event":13,"finished":False}]
def boot():
    return {"teams":[{"id":1,"short_name":"TOT"},{"id":2,"short_name":"NEW"}],
            "elements":[{"id":100,"web_name":"van Hecke","team":1,"element_type":2,"now_cost":52,"status":"a","news":""},
                        {"id":200,"web_name":"Hall","team":2,"element_type":2,"now_cost":51,"status":"a","news":""}],
            "events":[{"id":12,"is_current":True,"is_next":False},
                      {"id":13,"is_current":False,"is_next":True,"deadline_time":"2026-12-01T18:30:00Z"}]}
def snap():
    return {"entry_id":1580840,"collected_at_utc":"2026-11-29T17:00:00Z",
            "squad":[{"id":100,"club":"TOT"}]*14+[{"id":200,"club":"NEW"}],
            "current_gameweek":12,"next_gameweek":13,"next_deadline_utc":"2026-12-01T18:30:00Z",
            "squad_scope":"post_deadline_public_only","live_predeadline_team_verified":False,
            "current_bank_verified":False,"current_free_transfers_verified":False,
            "current_selling_prices_verified":False}
class AuditTests(unittest.TestCase):
    def test_wrong_club_blocks(self):
        s=snap();s["squad"][0]["club"]="BHA"
        r=audit(s,boot(),fixtures(),{},NOW)
        self.assertEqual(r["status"],"BLOCKED")
        self.assertTrue(any(x.startswith("club_mismatch:100") for x in r["errors"]))
    def test_hall_live_minutes_are_visible(self):
        live={"elements":[{"id":200,"stats":{"minutes":90,"total_points":10}}]}
        r=audit(snap(),boot(),fixtures(),live,NOW)
        self.assertEqual(next(p for p in r["players"] if p["id"]==200)["live_points"],10)
        self.assertEqual(next(p for p in r["players"] if p["id"]==200)["live_minutes"],90)
    def test_private_selling_prices_block_unconditional_recommendation(self):
        r=audit(snap(),boot(),fixtures(),{},NOW)
        self.assertFalse(r["recommendations_allowed"])
        self.assertIn("current_selling_prices_unverified",r["warnings"])
    def test_duplicate_squad_ids_block(self):
        r=audit(snap(),boot(),fixtures(),{},NOW)
        self.assertIn("duplicate_squad_player_ids",r["errors"])
    def test_official_position_composition_blocks(self):
        r=audit(snap(),boot(),fixtures(),{},NOW)
        self.assertIn("official_position_composition_invalid",r["errors"])
    def test_stale_snapshot_blocks(self):
        r=audit(snap(),boot(),fixtures(),{},NOW+dt.timedelta(hours=9))
        self.assertIn("snapshot_stale_over_6h",r["errors"])
if __name__=="__main__":unittest.main()
