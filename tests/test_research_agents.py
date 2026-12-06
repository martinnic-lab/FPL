import datetime as dt
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from scripts.audit_fpl import ENTRY, audit
from scripts.research_agents import agent_legality, run
from scripts.refresh_snapshot import build

NOW = dt.datetime(2026, 12, 4, 12, tzinfo=dt.timezone.utc)
DEADLINE = "2026-12-05T11:00:00Z"


def reports():
    def player(i, position, team, name, status="a"):
        return {"id": i, "web_name": name, "element_type": position, "team": team,
                "now_cost": 50, "status": status, "news": ""}

    positions = [1] * 2 + [2] * 5 + [3] * 5 + [4] * 3
    elements = [player(i, position, i % 5 + 1, f"Current {i}")
                for i, position in enumerate(positions, 1)]
    elements += [player(16, 3, 6, "Available midfielder"),
                 player(17, 2, 6, "Available defender"),
                 player(18, 3, 6, "Unavailable midfielder", "i"),
                 player(19, 2, 1, "Club-limit defender"),
                 player(20, 3, 6, "Cherki")]
    bootstrap = {"teams": [{"id": i, "short_name": f"C{i}"} for i in range(1, 7)],
                 "elements": elements,
                 "events": [{"id": 13, "is_current": True},
                            {"id": 14, "is_next": True, "deadline_time": DEADLINE}]}
    picks = {"active_chip": None, "picks": [{"element": i} for i in range(1, 16)]}
    snapshot = build(bootstrap, picks, 13, NOW)
    official = audit(snapshot, bootstrap, [{"event": 14, "finished": False}], {}, NOW)
    values = {str(i): 2 for i in range(1, 16)}
    values.update({"16": 5, "17": 4, "18": 100, "19": 100})
    external = {"gameweek": 14, "deadline_utc": DEADLINE,
                "providers": {"one": {"horizon": [14], "players": values}}}
    return official, external


class AgentTests(unittest.TestCase):
    def test_published_squad_is_valid_but_private_state_unverified(self):
        official, external = reports()
        report = run(official, external)
        self.assertEqual(report["entry_id"], ENTRY)
        self.assertEqual(report["published_squad_gameweek"], 13)
        self.assertEqual(report["squad_scope"], "post_deadline_public_only")
        self.assertEqual(len(report["agents"]), 5)
        legality = agent_legality(official, external)
        self.assertTrue(legality["squad_valid"])
        self.assertEqual(legality["position_counts"], [2, 5, 5, 3])
        self.assertFalse(legality["bank_verified"])
        self.assertFalse(report["automatic_transfers"])

    def test_dynamic_candidates_are_owned_position_compatible_and_within_club_limit(self):
        official, external = reports()
        plans = run(official, external)["plans"]
        self.assertEqual(len(plans), 5)
        self.assertEqual(plans[0]["type"], "Roll")
        squad = {p["id"]: p for p in official["players"]}
        catalog = {p["id"]: p for p in official["official_player_catalog"]}
        for plan in plans[1:]:
            self.assertIn(plan["out_id"], squad)
            self.assertNotIn(plan["in_id"], squad)
            self.assertIn(plan["in_id"], (16, 17, 19))
            outgoing, incoming = squad[plan["out_id"]], catalog[plan["in_id"]]
            self.assertEqual(outgoing["position"], incoming["position"])
            if plan["in_id"] == 19:
                self.assertEqual(outgoing["club"], incoming["club"])
            self.assertNotIn("Cherki", plan["description"])
            self.assertEqual(plan["status"], "RESEARCH_ONLY")
            self.assertFalse(plan["affordability_verified"])
            self.assertTrue(plan["source_player_differences"]["one"]["not_squad_delta"])

    def test_separately_ranked_provider_options_preserve_disagreement(self):
        official, external = reports()
        external["providers"]["two"] = {
            "horizon": [14], "players": {"8": 8, "16": 1, "4": 1, "17": 9},
        }
        plans = run(official, external)["plans"][1:]
        disagreements = [p for p in plans if p["out_id"] == 8 and p["in_id"] == 16]
        self.assertEqual(len(disagreements), 1)
        self.assertEqual(disagreements[0]["source_player_differences"]["two"]["raw_player_xpts_difference"], -7)
        self.assertTrue(any(p["out_id"] == 4 and p["in_id"] == 17 for p in plans))

    def test_missing_or_misaligned_projections_leave_only_roll_baseline(self):
        official, external = reports()
        for payload in ({}, dict(external, gameweek=13), dict(external, deadline_utc="wrong"),
                        dict(external, providers={"old": {"horizon": [13], "players": {"16": 10}}})):
            with self.subTest(payload=payload):
                self.assertEqual([p["type"] for p in run(official, payload)["plans"]], ["Roll"])

    def test_blocked_audit_or_invalid_squad_produces_no_options(self):
        official, external = reports()
        for payload in (dict(official, status="BLOCKED"), dict(official, players=official["players"][:-1]),
                        dict(official, players=official["players"][:-1] + official["players"][:1]), {}):
            with self.subTest(status=payload.get("status")):
                self.assertFalse(agent_legality(payload, external)["squad_valid"])
                self.assertEqual(run(payload, external)["plans"], [])

    def test_workflow_cli_uses_audit_artifacts_for_specialists_and_combined_report(self):
        official, external = reports()
        with tempfile.TemporaryDirectory() as directory:
            audit_path, model_path, result = (Path(directory) / f"{name}.json"
                                              for name in ("audit", "models", "result"))
            audit_path.write_text(json.dumps(official))
            model_path.write_text(json.dumps(external))
            for agent in ("legality", "all"):
                subprocess.run([sys.executable, "-m", "scripts.research_agents", "--agent", agent,
                                "--official", str(audit_path), "--external", str(model_path),
                                "--output", str(result)], check=True, capture_output=True)
                output = json.loads(result.read_text())
                self.assertEqual(output["gameweek"], 14)
                if agent == "all":
                    self.assertGreater(len(output["plans"]), 1)
                else:
                    self.assertTrue(output["agent"]["squad_valid"])


if __name__ == "__main__":
    unittest.main()
