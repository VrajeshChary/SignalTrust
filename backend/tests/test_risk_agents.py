import unittest
from app.services import risk_agents


class TestRiskAgents(unittest.TestCase):
    def test_location_risk_agent_safe(self):
        tx = {"location": "Hyderabad", "previous_location": "Hyderabad"}
        res = risk_agents.analyze_location_risk(tx)
        self.assertEqual(res["name"], "LocationRiskAgent")
        self.assertEqual(res["prediction"], "SAFE")
        self.assertLess(res["value"], 0.5)
        self.assertIn("Hyderabad", res["reasoning"])

    def test_location_risk_agent_unknown_country(self):
        tx = {"location": "Unknown_Country"}
        res = risk_agents.analyze_location_risk(tx)
        self.assertEqual(res["name"], "LocationRiskAgent")
        self.assertEqual(res["prediction"], "FRAUD")
        self.assertGreaterEqual(res["value"], 0.75)
        self.assertIn("Unknown_Country", res["reasoning"])

    def test_location_risk_agent_missing_location(self):
        tx = {"location": ""}
        res = risk_agents.analyze_location_risk(tx)
        self.assertEqual(res["name"], "LocationRiskAgent")
        self.assertEqual(res["prediction"], "FRAUD")
        self.assertGreaterEqual(res["value"], 0.75)

    def test_location_risk_agent_suspicious(self):
        tx = {"location": "TOR_EXIT_NODE"}
        res = risk_agents.analyze_location_risk(tx)
        self.assertEqual(res["name"], "LocationRiskAgent")
        self.assertEqual(res["prediction"], "FRAUD")
        self.assertGreaterEqual(res["value"], 0.75)

    def test_location_risk_agent_impossible_travel(self):
        tx = {"location": "Tokyo", "previous_location": "London"}
        res = risk_agents.analyze_location_risk(tx)
        self.assertEqual(res["name"], "LocationRiskAgent")
        self.assertEqual(res["prediction"], "FRAUD")
        self.assertIn("impossible travel", res["reasoning"].lower())

    def test_device_risk_agent_new_device(self):
        tx = {"device_new": True}
        res = risk_agents.analyze_device_risk(tx)
        self.assertEqual(res["name"], "DeviceRiskAgent")
        self.assertEqual(res["prediction"], "FRAUD")
        self.assertGreaterEqual(res["value"], 0.5)

    def test_device_risk_agent_trusted_device(self):
        tx = {"device_new": False, "device_trust": 0.9}
        res = risk_agents.analyze_device_risk(tx)
        self.assertEqual(res["name"], "DeviceRiskAgent")
        self.assertEqual(res["prediction"], "SAFE")
        self.assertLess(res["value"], 0.5)

    def test_spending_pattern_agent_high_amount(self):
        tx = {"amount": 75000}
        res = risk_agents.analyze_spending_pattern(tx)
        self.assertEqual(res["name"], "SpendingPatternAgent")
        self.assertEqual(res["prediction"], "FRAUD")
        self.assertGreaterEqual(res["value"], 0.5)

    def test_spending_pattern_agent_normal_amount(self):
        tx = {"amount": 150}
        res = risk_agents.analyze_spending_pattern(tx)
        self.assertEqual(res["name"], "SpendingPatternAgent")
        self.assertEqual(res["prediction"], "SAFE")
        self.assertLess(res["value"], 0.5)

    def test_evaluate_all_risk_agents(self):
        tx = {
            "amount": 50000,
            "location": "Hyderabad",
            "device_new": True,
        }
        results = risk_agents.evaluate_risk_agents(tx)
        self.assertEqual(len(results), 3)
        agent_names = [r["name"] for r in results]
        self.assertIn("LocationRiskAgent", agent_names)
        self.assertIn("DeviceRiskAgent", agent_names)
        self.assertIn("SpendingPatternAgent", agent_names)


if __name__ == "__main__":
    unittest.main()
