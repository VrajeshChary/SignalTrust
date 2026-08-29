import unittest
from unittest.mock import patch, MagicMock
from app.services import openrouter_agent


class TestOpenRouterAgent(unittest.TestCase):
    def test_sample_transaction_heuristic_fallback(self):
        """Test transaction analysis when API key is default/unconfigured."""
        sample_tx = {
            "amount": 50000,
            "location": "Hyderabad",
            "device_new": True,
            "login_time": "3 AM",
        }
        res = openrouter_agent.analyze_transaction(sample_tx, api_key=None)

        self.assertEqual(res["agent_name"], "OpenRouterFraudAgent")
        self.assertIn(res["prediction"], ["FRAUD", "SAFE"])
        self.assertIsInstance(res["value"], float)
        self.assertTrue(0.0 <= res["value"] <= 1.0)
        self.assertIsInstance(res["reasoning"], str)
        self.assertTrue(len(res["reasoning"]) > 0)

    @patch("requests.post")
    def test_openrouter_api_success_fraud(self, mock_post):
        """Test OpenRouter API response parsing for fraud."""
        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_response.json.return_value = {
            "choices": [
                {
                    "message": {
                        "content": '```json\n{\n  "prediction": "FRAUD",\n  "confidence": 0.88,\n  "reasoning": "Suspicious high-value transfer from unrecognized device at 3 AM."\n}\n```'
                    }
                }
            ]
        }
        mock_post.return_value = mock_response

        sample_tx = {
            "amount": 50000,
            "location": "Hyderabad",
            "device_new": True,
            "login_time": "3 AM",
        }
        res = openrouter_agent.analyze_transaction(sample_tx, api_key="sk-or-v1-mock-key")

        self.assertEqual(res["agent_name"], "OpenRouterFraudAgent")
        self.assertEqual(res["prediction"], "FRAUD")
        self.assertEqual(res["value"], 0.88)
        self.assertEqual(res["reasoning"], "Suspicious high-value transfer from unrecognized device at 3 AM.")

    @patch("requests.post")
    def test_openrouter_api_success_safe(self, mock_post):
        """Test OpenRouter API response parsing for safe transaction."""
        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_response.json.return_value = {
            "choices": [
                {
                    "message": {
                        "content": '{\n  "prediction": "SAFE",\n  "confidence": 0.12,\n  "reasoning": "Standard recurring merchant payment during normal daytime hours."\n}'
                    }
                }
            ]
        }
        mock_post.return_value = mock_response

        sample_tx = {
            "amount": 150,
            "location": "Hyderabad",
            "device_new": False,
            "login_time": "2 PM",
        }
        res = openrouter_agent.analyze_transaction(sample_tx, api_key="sk-or-v1-mock-key")

        self.assertEqual(res["agent_name"], "OpenRouterFraudAgent")
        self.assertEqual(res["prediction"], "SAFE")
        self.assertEqual(res["value"], 0.12)
        self.assertEqual(res["reasoning"], "Standard recurring merchant payment during normal daytime hours.")


if __name__ == "__main__":
    unittest.main()
