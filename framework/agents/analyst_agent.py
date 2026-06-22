from agents.base_agent import BaseAgent

class AnalystAgent(BaseAgent):
    def __init__(self):
        with open("prompts/analyst.txt") as f:
            super().__init__("Analyst", f.read())

    def extract(self, brd_text: str) -> dict:
        return self.run_json(f"BRD DOCUMENT:\n{brd_text}")

