# agents/architect_agent.py
import json
from agents.base_agent import BaseAgent

class ArchitectAgent(BaseAgent):
    def __init__(self):
        with open("prompts/architect.txt") as f:
            super().__init__("Architect", f.read())

    def design(self, brd_intent, filled_context) -> dict:
        payload = {"brd_intent": brd_intent, "filled_context": filled_context}
        return self.run_json(json.dumps(payload, indent=2))