import unittest
from scripts.research_report import make_report
class ReportTests(unittest.TestCase):
    def test_private_team_never_claimed(self):
        r=make_report({"status":"CONDITIONAL","players":[]},{"status":"PASS","providers":{}})
        self.assertFalse(r["transfer_recommendation_authorized"])
        self.assertEqual(r["status"],"CONDITIONAL")
    def test_failed_provider_blocks(self):
        r=make_report({"status":"CONDITIONAL","players":[]},{"status":"BLOCKED","providers":{}})
        self.assertEqual(r["status"],"BLOCKED")
if __name__=="__main__":unittest.main()
