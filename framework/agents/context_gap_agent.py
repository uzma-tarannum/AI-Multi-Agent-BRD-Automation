import json
from agents.base_agent import BaseAgent
from config.context_schema import MANDATORY_CONTEXT

class ContextGapAgent(BaseAgent):
    def __init__(self):
        with open("prompts/gap_detection.txt") as f:
            super().__init__("GapDetector", f.read())

    def detect(self, brd_intent: dict) -> dict:
        payload = {
            "brd_intent": brd_intent,
            "mandatory_context_schema": MANDATORY_CONTEXT,
        }
        return self.run_json(json.dumps(payload, indent=2))