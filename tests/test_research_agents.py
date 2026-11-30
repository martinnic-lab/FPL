import unittest
from scripts.research_agents import run,agent_legality,agent_red_team
class AgentTests(unittest.TestCase):
 def test_five_independent_roles(self):
  r=run({"players":[],"squad_scope":"post_deadline_public_only"},{"providers":{}})
  self.assertEqual(len(r["agents"]),5)
  self.assertEqual(len(r["plans"]),5)
  self.assertFalse(r["automatic_transfers"])
  self.assertTrue(all(p["status"]=="RESEARCH_ONLY" for p in r["plans"]))
 def test_missing_private_state_is_challenged(self):
  r=agent_red_team({"squad_scope":"post_deadline_public_only"},{"providers":{}})
  self.assertIn("unverified_bank",r["challenges"])
 def test_invalid_squad_is_blocked(self):
  r=agent_legality({"players":[{"id":i,"position":i} for i in range(1,16)]},{})
  self.assertEqual(r["status"],"BLOCKED")
if __name__=="__main__":unittest.main()
