# from langchain_aws import ChatBedrock
# from langchain_core.messages import SystemMessage, HumanMessage
# from config.settings import settings
# import json, re


# class BaseAgent:
#     def __init__(self, name: str, system_prompt: str):
#         self.name = name
#         self.system_prompt = system_prompt
#         self.llm = ChatBedrock(
#             model_id=settings.MODEL_ID,
#             region_name=settings.AWS_REGION,
#             model_kwargs={
#                 "temperature": settings.TEMPERATURE,
#                 "max_tokens": settings.MAX_TOKENS,
#             },
#         )

#     def run(self, user_input: str) -> str:
#         messages = [
#             SystemMessage(content=self.system_prompt),
#             HumanMessage(content=user_input),
#         ]
#         resp = self.llm.invoke(messages)
#         return resp.content

#     def run_json(self, user_input: str) -> dict:
#         raw = self.run(user_input)
#         return self._extract_json(raw)

#     @staticmethod
#     def _extract_json(text: str):
#         # robust JSON extraction from LLM output
#         match = re.search(r"```(?:json)?\s*(.*?)```", text, re.DOTALL)
#         candidate = match.group(1) if match else text
#         try:
#             return json.loads(candidate)
#         except json.JSONDecodeError:
#             start = candidate.find("{")
#             start = start if start != -1 else candidate.find("[")
#             end = max(candidate.rfind("}"), candidate.rfind("]"))
#             if start != -1 and end != -1:
#                 return json.loads(candidate[start:end + 1])
#             raise ValueError(f"Could not parse JSON from: {text[:300]}")

from langchain_aws import ChatBedrock
from langchain_core.messages import SystemMessage, HumanMessage
from config.settings import settings
import json, re


class BaseAgent:
    def __init__(self, name: str, system_prompt: str):
        self.name = name
        self.system_prompt = system_prompt
        self.llm = ChatBedrock(
            model_id=settings.MODEL_ID,
            region_name=settings.AWS_REGION,
            model_kwargs={
                "temperature": settings.TEMPERATURE,
                "max_tokens": settings.MAX_TOKENS,
            },
        )

    def run(self, user_input: str, extra_system: str = "") -> str:
        sys_prompt = self.system_prompt
        if extra_system:
            sys_prompt = f"{self.system_prompt}\n\n{extra_system}"
        messages = [
            SystemMessage(content=sys_prompt),
            HumanMessage(content=user_input),
        ]
        resp = self.llm.invoke(messages)
        return resp.content

    def run_json(self, user_input: str, max_retries: int = 3) -> dict:
        """
        Get JSON from the model. Retries with stricter instructions if parsing
        fails. Raises only after exhausting retries (caller decides what to do).
        """
        last_error = None
        strict_note = ""

        for attempt in range(1, max_retries + 1):
            raw = self.run(user_input, extra_system=strict_note)
            data = self._extract_json(raw)

            if data:  # successfully parsed something non-empty
                return data

            # parsing failed — tighten the instruction for the next attempt
            last_error = raw[:300]
            strict_note = (
                "CRITICAL: Your previous response was NOT valid JSON or was incomplete. "
                "Respond with ONLY a single, COMPLETE, valid JSON object. "
                "No markdown, no code fences, no commentary. "
                "Escape all double quotes inside string values. "
                "Do not truncate — ensure the JSON is fully closed."
            )
            print(f"    ↻ JSON parse failed (attempt {attempt}/{max_retries}) — retrying...")

        # All retries failed — signal failure to caller (do NOT silently drop)
        raise ValueError(
            f"Could not parse valid JSON after {max_retries} attempts. "
            f"Last output snippet:\n{last_error}"
        )

    # ------------------------------------------------------------------
    # JSON EXTRACTION (returns {} if it cannot parse — caller handles retry)
    # ------------------------------------------------------------------
    @classmethod
    def _extract_json(cls, text: str):
        if not text or not text.strip():
            return {}

        cleaned = re.sub(r"```(?:json)?", "", text).replace("```", "").strip()
        candidate = cls._slice_to_json(cleaned)
        if not candidate:
            return {}

        # direct
        data = cls._try_load(candidate)
        if data is not None:
            return data

        # repair
        data = cls._try_load(cls._repair_json(candidate))
        if data is not None:
            return data

        # json-repair lib (optional)
        try:
            from json_repair import repair_json
            data = cls._try_load(repair_json(candidate))
            if data is not None:
                return data
        except Exception:
            pass

        return {}

    @staticmethod
    def _slice_to_json(text: str):
        first_obj = text.find("{")
        first_arr = text.find("[")
        starts = [p for p in (first_obj, first_arr) if p != -1]
        if not starts:
            return None
        start = min(starts)
        end = max(text.rfind("}"), text.rfind("]"))
        if end == -1 or end < start:
            return None
        return text[start:end + 1]

    @staticmethod
    def _try_load(s: str):
        try:
            return json.loads(s)
        except Exception:
            return None

    @staticmethod
    def _repair_json(s: str):
        s = re.sub(r",\s*([}$$])", r"\1", s)  # trailing commas
        s = (s.replace("\u201c", '"').replace("\u201d", '"')
               .replace("\u2018", "'").replace("\u2019", "'"))
        s = s.replace("\u2013", "-").replace("\u2014", "-")
        return s