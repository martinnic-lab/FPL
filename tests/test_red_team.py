import unittest
from scripts.red_team import review
class RedTeamTests(unittest.TestCase):
    def setUp(self):
        self.plans=[{"name":"Roll","out":[],"in":[],"hit_cost":0},
                    {"name":"Swap","out":[1],"in":[2],"hit_cost":0}]
        self.official={"status":"PASS"}
        self.external={"status":"PASS","providers":{
            "A":{"horizon":[13,14,15],"players":{"1":20,"2":24}},
            "B":{"horizon":[13,14,15],"players":{"1":25,"2":23}}}}
    def test_disagreement_preserved(self):
        r=review(self.plans,self.official,self.external)
        self.assertEqual([x["net_raw_xpts_delta"] for x in r["plans"][1]["provider_comparisons"]],[4,-2])
        self.assertFalse(r["transfer_recommendation_authorized"])
    def test_roll_required(self):
        r=review(self.plans[1:],self.official,self.external)
        self.assertIn("missing_roll_baseline",r["critical"])
    def test_private_squad_gate(self):
        r=review(self.plans,{"status":"CONDITIONAL"},self.external)
        self.assertEqual(r["status"],"BLOCKED")
    def test_missing_projection_cannot_invent(self):
        self.external["providers"]["B"]["players"].pop("2")
        r=review(self.plans,self.official,self.external)
        self.assertEqual(r["plans"][1]["provider_comparisons"][1]["status"],"INSUFFICIENT")
if __name__=="__main__":unittest.main()
