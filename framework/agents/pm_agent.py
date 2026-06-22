import json
from agents.base_agent import BaseAgent

class PMAgent(BaseAgent):
    def __init__(self):
        with open("prompts/pm_stories.txt") as f:
            super().__init__("PM", f.read())

    def generate(self, brd_intent, filled_context, architecture) -> dict:
        payload = {"brd_intent": brd_intent,
                   "filled_context": filled_context,
                   "architecture": architecture}
        return self.run_json(json.dumps(payload, indent=2))