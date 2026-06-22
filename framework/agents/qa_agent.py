import json
from agents.base_agent import BaseAgent

class QAAgent(BaseAgent):
    def __init__(self):
        with open("prompts/qa_review.txt") as f:
            super().__init__("QA", f.read())

    def review(self, stories) -> dict:
        return self.run_json(json.dumps(stories, indent=2))