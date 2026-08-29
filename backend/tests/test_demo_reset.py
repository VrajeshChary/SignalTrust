import unittest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool
from app.database.database import Base, get_db
import app.models  # ensure models are registered on Base
from app.models.agent import Agent
from app.models.decision import Decision
from app.services import demo_service
from app.main import app as fastapi_app

# Use in-memory SQLite database for isolated unit and integration testing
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


class TestDemoResetFlow(unittest.TestCase):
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

    def test_reset_demo_agents_service_function(self):
        db = TestingSessionLocal()
        # Seed test data: 1 extra non-demo agent, modified demo agent, 2 decisions
        db.add(Agent(name="DeviceRiskAgent", agent_type="device_fingerprint", token_balance=150.0, trust_score=75.0))
        db.add(Agent(name="OldTestAgent", agent_type="legacy", token_balance=200.0, trust_score=80.0))
        db.add(Decision(agent_name="DeviceRiskAgent", prediction="FRAUD", actual_result="FRAUD", contribution_score=0.5, token_reward=5.0))
        db.add(Decision(agent_name="OldTestAgent", prediction="SAFE", actual_result="SAFE", contribution_score=0.2, token_reward=2.0))
        db.commit()

        self.assertEqual(db.query(Decision).count(), 2)
        self.assertEqual(db.query(Agent).count(), 2)

        # Call reset_demo_agents
        reset_agents, cleared_count = demo_service.reset_demo_agents(db)

        self.assertEqual(cleared_count, 2)
        self.assertEqual(len(reset_agents), 4)
        self.assertEqual(db.query(Decision).count(), 0)

        # Verify all 4 predefined agents have default balances and scores
        agent_names = [a.name for a in reset_agents]
        self.assertIn("OpenRouterFraudAgent", agent_names)
        self.assertIn("LocationRiskAgent", agent_names)
        self.assertIn("DeviceRiskAgent", agent_names)
        self.assertIn("SpendingPatternAgent", agent_names)

        for agent in reset_agents:
            self.assertEqual(agent.token_balance, 100.0)
            self.assertEqual(agent.trust_score, 50.0)

        # Verify old test agent was pruned
        old_agent = db.query(Agent).filter(Agent.name == "OldTestAgent").first()
        self.assertIsNone(old_agent)

        db.close()

    def test_post_demo_reset_api_endpoint(self):
        db = TestingSessionLocal()
        # Seed an agent with drifted values and multiple decisions
        db.add(Agent(name="DeviceRiskAgent", agent_type="device_fingerprint", token_balance=85.0, trust_score=40.0))
        for i in range(5):
            db.add(Decision(agent_name="DeviceRiskAgent", prediction="FRAUD", actual_result="FRAUD", contribution_score=0.1, token_reward=1.0))
        db.commit()
        db.close()

        # Call POST /demo/reset
        response = self.client.post("/demo/reset")
        self.assertEqual(response.status_code, 200)
        data = response.json()

        self.assertIn("message", data)
        self.assertIn("reset_agents", data)
        self.assertEqual(len(data["reset_agents"]), 4)
        self.assertEqual(data.get("cleared_decision_count"), 5)
        self.assertEqual(data.get("cleared_decisions_count"), 5)

        # Verify all 4 agents are returned with 100 balance and 50 trust score
        for agent in data["reset_agents"]:
            self.assertEqual(agent["token_balance"], 100.0)
            self.assertEqual(agent["trust_score"], 50.0)

        # Verify GET /decisions returns 0 decisions
        decisions_res = self.client.get("/decisions")
        self.assertEqual(decisions_res.status_code, 200)
        self.assertEqual(len(decisions_res.json()), 0)

        # Verify GET /agents returns all 4 official AI council agents
        agents_res = self.client.get("/agents")
        self.assertEqual(agents_res.status_code, 200)
        agents_list = agents_res.json()
        self.assertEqual(len(agents_list), 4)
        for a in agents_list:
            self.assertEqual(a["token_balance"], 100.0)
            self.assertEqual(a["trust_score"], 50.0)

    def test_simulation_then_reset_flow(self):
        # 1. First reset demo
        res = self.client.post("/demo/reset")
        self.assertEqual(res.status_code, 200)

        # 2. Run simulation to generate decisions and change token balances
        sim_payload = {
            "signals": [
                {"name": "LocationRiskAgent", "value": 0.92, "prediction": "FRAUD"},
                {"name": "DeviceRiskAgent", "value": 0.74, "prediction": "FRAUD"},
                {"name": "SpendingPatternAgent", "value": 0.88, "prediction": "FRAUD"},
            ],
            "actual_result": "FRAUD",
        }
        sim_res = self.client.post("/simulate", json=sim_payload)
        self.assertEqual(sim_res.status_code, 200)

        # Verify decisions were recorded
        decisions_after_sim = self.client.get("/decisions").json()
        self.assertGreater(len(decisions_after_sim), 0)

        # 3. Call POST /demo/reset
        reset_res = self.client.post("/demo/reset")
        self.assertEqual(reset_res.status_code, 200)
        reset_data = reset_res.json()

        self.assertEqual(reset_data["cleared_decision_count"], len(decisions_after_sim))

        # 4. Verify decisions are now 0
        decisions_final = self.client.get("/decisions").json()
        self.assertEqual(len(decisions_final), 0)

        # 5. Verify all agents back to 100 balance and 50 trust
        agents_final = self.client.get("/agents").json()
        self.assertEqual(len(agents_final), 4)
        for a in agents_final:
            self.assertEqual(a["token_balance"], 100.0)
            self.assertEqual(a["trust_score"], 50.0)


if __name__ == "__main__":
    unittest.main()
