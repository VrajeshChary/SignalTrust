import unittest
from app.services import attribution_service


class TestAttributionService(unittest.TestCase):
    def test_fraud_scenario(self):
        """
        Test fraud scenario:
        FraudLocationAgent > DeviceRiskAgent > DuplicateDeviceAgent > NoiseAgent
        Expected:
        NoiseAgent contribution should be close to 0 (or 0.0).
        """
        signals = [
            {"name": "FraudLocationAgent", "value": 0.92, "prediction": "FRAUD"},
            {"name": "DeviceRiskAgent", "value": 0.74, "prediction": "FRAUD"},
            {"name": "DuplicateDeviceAgent", "value": 0.71, "prediction": "FRAUD"},
            {"name": "NoiseAgent", "value": 0.18, "prediction": "SAFE"},
        ]

        scores = attribution_service.calculate_contribution_scores(signals, actual_result="FRAUD")
        score_map = {item["signal"]: item["contribution_score"] for item in scores}

        # Verify output format
        self.assertEqual(len(scores), 4)
        for item in scores:
            self.assertIn("signal", item)
            self.assertIn("contribution_score", item)
            self.assertIsInstance(item["contribution_score"], float)

        # 1. NoiseAgent should be close to 0
        self.assertAlmostEqual(score_map["NoiseAgent"], 0.0, delta=0.01)

        # 2. FraudLocationAgent > DeviceRiskAgent > DuplicateDeviceAgent > NoiseAgent
        self.assertGreater(score_map["FraudLocationAgent"], score_map["DeviceRiskAgent"])
        self.assertGreater(score_map["DeviceRiskAgent"], score_map["DuplicateDeviceAgent"])
        self.assertGreater(score_map["DuplicateDeviceAgent"], score_map["NoiseAgent"])

    def test_duplicate_scenario(self):
        """
        Test duplicate scenario:
        OriginalAgent and duplicate agents should have divided contribution.
        NoiseAgent contribution should be close to 0.
        """
        signals = [
            {"name": "OriginalAgent", "value": 0.90, "prediction": "FRAUD"},
            {"name": "DuplicateAgent1", "value": 0.88, "prediction": "FRAUD"},
            {"name": "DuplicateAgent2", "value": 0.89, "prediction": "FRAUD"},
            {"name": "NoiseAgent", "value": 0.15, "prediction": "SAFE"},
        ]

        scores = attribution_service.calculate_contribution_scores(signals, actual_result="FRAUD")
        score_map = {item["signal"]: item["contribution_score"] for item in scores}

        # Noise agent is 0
        self.assertAlmostEqual(score_map["NoiseAgent"], 0.0, delta=0.01)

        # Original and duplicates share/divide the valid contribution (~1/3 each of total)
        orig = score_map["OriginalAgent"]
        dup1 = score_map["DuplicateAgent1"]
        dup2 = score_map["DuplicateAgent2"]

        # Each duplicate should receive approximately ~0.33 of the total valid score
        self.assertTrue(0.25 <= orig <= 0.40)
        self.assertTrue(0.25 <= dup1 <= 0.40)
        self.assertTrue(0.25 <= dup2 <= 0.40)

        # Difference between duplicates and original should be small (balanced division)
        self.assertLess(abs(orig - dup1), 0.05)
        self.assertLess(abs(orig - dup2), 0.05)

    def test_legit_traffic_scenario(self):
        """
        Test legit traffic scenario:
        FraudLocationAgent (0.08 SAFE) > DeviceRiskAgent (0.15 SAFE) / DuplicateDeviceAgent (0.14 SAFE)
        NoiseAgent (0.85 FRAUD) -> 0.0
        """
        signals = [
            {"name": "FraudLocationAgent", "value": 0.08, "prediction": "SAFE"},
            {"name": "DeviceRiskAgent", "value": 0.15, "prediction": "SAFE"},
            {"name": "DuplicateDeviceAgent", "value": 0.14, "prediction": "SAFE"},
            {"name": "NoiseAgent", "value": 0.85, "prediction": "FRAUD"},
        ]

        scores = attribution_service.calculate_contribution_scores(signals, actual_result="SAFE")
        score_map = {item["signal"]: item["contribution_score"] for item in scores}

        self.assertAlmostEqual(score_map["NoiseAgent"], 0.0, delta=0.01)
        self.assertGreater(score_map["FraudLocationAgent"], score_map["DeviceRiskAgent"])
        self.assertGreater(score_map["FraudLocationAgent"], score_map["DuplicateDeviceAgent"])

    def test_edge_cases(self):
        # Empty signals
        self.assertEqual(attribution_service.calculate_contribution_scores([]), [])

        # Single signal
        single = attribution_service.calculate_contribution_scores([{"name": "Solo", "value": 0.9}])
        self.assertEqual(single, [{"signal": "Solo", "contribution_score": 1.0}])


if __name__ == "__main__":
    unittest.main()
