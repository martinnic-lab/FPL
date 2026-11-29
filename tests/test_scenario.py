import unittest
from scripts.scenario import lineup,evaluate

def squad():
    players=[];pid=1
    for pos,n in enumerate([2,5,5,3],1):
        for _ in range(n):
            players.append({"id":pid,"position":pos,"club":f"C{pid}","price_tenths":50});pid+=1
    return players

class ScenarioTests(unittest.TestCase):
    def setUp(self):
        self.s=squad();self.c=self.s+[{"id":16,"position":2,"club":"NEW","price_tenths":60}]
        self.provider={"name":"Source","horizon":[13],"players":{str(p["id"]):3 for p in self.c}}
        self.provider["players"]["16"]=9
        self.plan={"out":[3],"in":[16],"bank_tenths":10,"selling_prices_tenths":{"3":50},"hit_cost":0}
    def test_valid_upgrade(self):
        r=evaluate(self.s,self.plan,self.c,self.provider)
        self.assertEqual(r["status"],"COMPARABLE");self.assertGreater(r["net_xpts_delta"],0)
    def test_unaffordable(self):
        p={**self.plan,"bank_tenths":0}
        self.assertEqual(evaluate(self.s,p,self.c,self.provider)["reason"],"unaffordable")
    def test_selling_price_required(self):
        p={**self.plan,"selling_prices_tenths":{}}
        self.assertEqual(evaluate(self.s,p,self.c,self.provider)["reason"],"unverified_bank_or_selling_prices")
    def test_wrong_position(self):
        p={**self.plan,"out":[8],"selling_prices_tenths":{"8":50}}
        self.assertEqual(evaluate(self.s,p,self.c,self.provider)["reason"],"illegal_squad_composition")
    def test_no_projection_blocks(self):
        self.provider["players"].pop("16")
        self.assertEqual(evaluate(self.s,self.plan,self.c,self.provider)["reason"],"missing_xpts")
    def test_captain_in_lineup(self):
        x=lineup(self.s,self.provider["players"])
        self.assertIn(x["captain"],x["starting_ids"])
if __name__=="__main__":unittest.main()
