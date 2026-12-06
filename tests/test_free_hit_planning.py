import datetime as dt
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from scripts.audit_fpl import ENTRY, audit
from scripts.planning_squad import select
from scripts.refresh_snapshot import build
from scripts.research_agents import run
from summary import build as summary

NOW = dt.datetime(2026, 12, 6, 17, tzinfo=dt.timezone.utc)
DEADLINE = "2026-12-12T13:30:00Z"


def fixture():
    positions = [1] * 2 + [2] * 5 + [3] * 5 + [4] * 3 + [3, 3]
    elements = [{"id": i, "team": i % 5 + 1, "element_type": pos, "now_cost": 50,
                 "web_name": f"P{i}", "status": "a", "ep_next": "2"}
                for i, pos in enumerate(positions, 1)]
    # Player 16 temporarily replaces permanent player 8 in the same club and position.
    elements[15]["team"] = elements[7]["team"]
    bootstrap = {"elements": elements, "teams": [{"id": i, "short_name": f"C{i}"} for i in range(1, 6)],
                 "events": [{"id": 14, "is_current": True, "finished": False,
                             "deadline_time": "2026-12-05T11:00:00Z"},
                            {"id": 15, "is_next": True, "finished": False, "deadline_time": DEADLINE}]}
    for team in bootstrap["teams"]:
        team.update({f"strength_{side}_{venue}": 1000 for side in ("attack", "defence")
                     for venue in ("home", "away")})
    def picks(ids, chip):
        return {"active_chip": chip, "picks": [
            {"element": i, "position": n, "is_captain": n == 1, "is_vice_captain": n == 2}
            for n, i in enumerate(ids, 1)]}
    ids = list(range(1, 16))
    previous = picks(ids, None)
    current = picks([16 if i == 8 else i for i in ids], "freehit")
    fixtures = [{"event": 15, "team_h": 1, "team_a": 2, "finished": False}]
    return bootstrap, previous, current, fixtures


class FreeHitPlanningTests(unittest.TestCase):
    def test_only_previous_squad_can_supply_outgoing_players(self):
        boot, old, free_hit, fixtures = fixture()
        snap = build(boot, free_hit, 14, NOW, previous_picks=old)
        self.assertIn(16, {p["id"] for p in snap["squad"]})
        self.assertNotIn(16, {p["id"] for p in snap["planning_squad"]})
        official = audit(snap, boot, fixtures, {}, NOW)
        values = {str(i): 2 for i in range(1, 18)}
        values.update({"16": 0, "17": 10})
        report = run(official, {"gameweek": 15, "deadline_utc": DEADLINE,
                                "providers": {"one": {"players": values, "horizon": [15]}}})
        self.assertEqual(report["published_squad_gameweek"], 14)
        self.assertEqual(report["planning_squad_gameweek"], 13)
        self.assertIn("post_free_hit_public_baseline_not_editable_team", official["warnings"])
        self.assertTrue(report["plans"][1:])
        self.assertTrue(all(1 <= p["out_id"] <= 15 for p in report["plans"][1:]))
        self.assertFalse(official["recommendations_allowed"])

    def test_missing_prior_picks_or_unknown_chip_blocks(self):
        boot, _, free_hit, fixtures = fixture()
        for current, previous in ((free_hit, None), (free_hit, free_hit),
                                  ({"picks": free_hit["picks"]}, None)):
            snap = build(boot, current, 14, NOW, previous_picks=previous)
            official = audit(snap, boot, fixtures, {}, NOW)
            self.assertEqual(official["status"], "BLOCKED")
            self.assertEqual(run(official, {})["plans"], [])

    def test_legacy_free_hit_summary_never_falls_back_to_scoring_squad(self):
        boot, _, free_hit, fixtures = fixture()
        snap = build(boot, free_hit, 14, NOW)
        for key in ("latest_public_chip", "planning_squad", "planning_squad_gameweek", "planning_squad_scope"):
            del snap[key]
        snap["used_chips"] = [{"name": "freehit", "event": 14}]
        official = audit(snap, boot, fixtures, {}, NOW)
        self.assertIn("free_hit_baseline_unavailable", official["errors"])
        self.assertEqual(official["players"], [])

    def test_wildcard_is_not_temporary(self):
        _, old, new, _ = fixture()
        self.assertEqual(select(14, dict(new, active_chip="wildcard"), old),
                         (new["picks"], 14, "post_deadline_public_only"))

    def test_stored_summary_and_engine_distinguish_scoring_from_planning(self):
        boot, old, free_hit, fixtures = fixture()
        raw = {"entry_id": ENTRY, "completed_at": NOW.isoformat(),
               "sources": {name: {"data": data} for name, data in
                           {"bootstrap": boot, "fixtures": fixtures, "transfers": [],
                            "history": {"current": [{"event": 14}], "chips": [{"name": "freehit", "event": 14}]}}.items()},
               "squads": {gw: {"source": {"data": data}} for gw, data in {"13": old, "14": free_hit}.items()}}
        compact = summary(raw)
        self.assertIn(16, {p["id"] for p in compact["squad"]})
        self.assertIn(8, {p["id"] for p in compact["planning_squad"]})
        self.assertNotIn(16, {p["id"] for p in compact["planning_squad"]})
        with tempfile.TemporaryDirectory() as directory:
            snapshot, out = (Path(directory) / f"{name}.json" for name in ("snapshot", "out"))
            snapshot.write_text(json.dumps(raw))
            args = [sys.executable, "engine.py", "--snapshot", str(snapshot), "--output", str(out)]
            subprocess.run(args, check=True)
            report = json.loads(out.read_text())
            self.assertEqual(report["planning_squad_gw"], 13)
            self.assertFalse(report["live_team_verified"])
            del raw["squads"]["13"]
            snapshot.write_text(json.dumps(raw))
            subprocess.run(args, check=True)
            self.assertEqual(json.loads(out.read_text())["status"], "planning_squad_unavailable")


if __name__ == "__main__":
    unittest.main()
