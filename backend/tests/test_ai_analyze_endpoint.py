import unittest
from unittest.mock import patch, MagicMock
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool
from app.database.database import Base, get_db
import app.models  # ensure models are registered
from app.models.agent import Agent
from app.models.decision import Decision
from app.main import app as fastapi_app

SQLALCHEMY_DATABASE_URL = "sqlite:///:memory:"

engine = create_engine(
    SQLALCHEMY_DATABASE_URL,
    connect_args={"check_same_thread": False},
    poolclass=StaticPool,
)
TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


def override_get_db():
    db = TestingSessionLocal()
    try:
        yield db
    finally:
        db.close()


class TestAIAnalyzeEndpoint(unittest.TestCase):
    def setUp(self):
        Base.metadata.create_all(bind=engine)
        fastapi_app.dependency_overrides[get_db] = override_get_db
        self.client = TestClient(fastapi_app)
        db = TestingSessionLocal()
        db.query(Decision).delete()
        db.query(Agent).delete()
        db.commit()
        db.close()

    def tearDown(self):
        fastapi_app.dependency_overrides.clear()

    def test_ai_analyze_endpoint_structure(self):
        payload = {
            "transaction": {
                "amount": 50000,
                "location": "Hyderabad",
                "device_new": True,
                "login_time": "3 AM",
            }
        }
        res = self.client.post("/ai-analyze", json=payload)
        self.assertEqual(res.status_code, 200)
        data = res.json()

        # Check top-level keys
        self.assertIn("ai_agent_result", data)
        self.assertIn("decision", data)
        self.assertIn("token_update", data)
        self.assertIn("trust_update", data)

        # Check ai_agent_result structure
        ai_res = data["ai_agent_result"]
        self.assertEqual(ai_res["agent_name"], "OpenRouterFraudAgent")
        self.assertIn(ai_res["prediction"], ["FRAUD", "SAFE"])
        self.assertIsInstance(ai_res["value"], float)
        self.assertIsInstance(ai_res["reasoning"], str)

        # Check decision structure
        dec = data["decision"]
        self.assertIn("outcome", dec)
        self.assertIn("consensus_score", dec)
        self.assertIn("actual_result", dec)

        # Check token_update structure
        tok = data["token_update"]
        self.assertIn("tokens_change", tok)
        self.assertIn("new_balance", tok)

        # Check trust_update structure
        trust = data["trust_update"]
        self.assertIn("trust_change", trust)
        self.assertIn("new_trust_score", trust)

    @patch("requests.post")
    def test_ai_analyze_with_mocked_openrouter_fraud(self, mock_post):
        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_response.json.return_value = {
            "choices": [
                {
                    "message": {
                        "content": '{"prediction": "FRAUD", "confidence": 0.92, "reasoning": "High-risk location anomaly and login at 3 AM."}'
                    }
                }
            ]
        }
        mock_post.return_value = mock_response

        payload = {
            "transaction": {
                "amount": 75000,
                "location": "Lagos",
                "device_new": True,
                "login_time": "3:30 AM",
            },
            "actual_result": "FRAUD",
        }
        with patch.dict("os.environ", {"OPENROUTER_API_KEY": "sk-or-v1-mock-key"}):
            res = self.client.post("/ai-analyze", json=payload)
            self.assertEqual(res.status_code, 200)
            data = res.json()

            self.assertEqual(data["ai_agent_result"]["prediction"], "FRAUD")
            self.assertEqual(data["ai_agent_result"]["value"], 0.92)
            self.assertEqual(data["decision"]["outcome"], "FRAUD")
            self.assertTrue(data["token_update"]["tokens_change"].startswith("+"))
            self.assertGreater(data["token_update"]["new_balance"], 100.0)

            # Verify all 4 agents appear in the settlement output
            self.assertIn("agents", data)
            settled_agents = [a["name"] for a in data["agents"]]
            self.assertEqual(len(settled_agents), 4)
            self.assertIn("OpenRouterFraudAgent", settled_agents)
            self.assertIn("LocationRiskAgent", settled_agents)
            self.assertIn("DeviceRiskAgent", settled_agents)
            self.assertIn("SpendingPatternAgent", settled_agents)


if __name__ == "__main__":
    unittest.main()
