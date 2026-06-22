# from agents.analyst_agent import AnalystAgent
# from agents.context_gap_agent import ContextGapAgent
# from agents.architect_agent import ArchitectAgent
# from agents.pm_agent import PMAgent
# from agents.qa_agent import QAAgent
# from parsers.brd_loader import load_brd, chunk_text
# from utils.completeness import score_completeness
# from utils.json_utils import save_json, load_json
# from config.settings import settings
# import json, os


# class BMADPipeline:
#     def __init__(self, auto_approve=False):
#         self.analyst = AnalystAgent()
#         self.gap = ContextGapAgent()
#         self.architect = ArchitectAgent()
#         self.pm = PMAgent()
#         self.qa = QAAgent()
#         self.auto_approve = auto_approve

#     # ---- STAGE 1: Extract ----
#     def extract_intent(self, brd_path):
#         print("\n[1] Analyst: extracting BRD intent...")
#         text = load_brd(brd_path)
#         chunks = chunk_text(text)
#         # merge multi-chunk extraction
#         merged = None
#         for i, ch in enumerate(chunks):
#             print(f"    processing chunk {i+1}/{len(chunks)}")
#             part = self.analyst.extract(ch)
#             merged = part if merged is None else self._merge(merged, part)
#         save_json(merged, "outputs/extracted_context.json")
#         return merged

#     @staticmethod
#     def _merge(a, b):
#         for k, v in b.items():
#             if isinstance(v, list):
#                 a[k] = list({*a.get(k, []), *v}) if all(
#                     isinstance(x, str) for x in v) else a.get(k, []) + v
#             elif isinstance(v, str) and not a.get(k):
#                 a[k] = v
#         return a

#     # ---- STAGE 2: Gap detection + gate ----
#     def detect_gaps(self, intent):
#         print("\n[2] Gap Detector: checking mandatory context...")
#         report = self.gap.detect(intent)
#         report["completeness_score"] = score_completeness(report)
#         save_json(report, "outputs/gap_report.json")
#         print(f"    completeness = {report['completeness_score']}")
#         return report

#     # ---- STAGE 3: Resolve gaps ONCE ----
#     def resolve_gaps(self, intent, gap_report):
#         """
#         Collect answers ONCE. Reads outputs/context_filled.json if present
#         (your one-time feed). Otherwise prompts interactively.
#         """
#         path = "outputs/context_filled.json"
#         if os.path.exists(path):
#             print("\n[3] Loading pre-filled context (one-time feed)...")
#             return load_json(path)

#         filled = {}
#         blocking = [g for g in gap_report["gaps"]
#                     if g["status"] in ("missing", "partial")]
#         if not blocking:
#             return filled

#         print("\n[3] Context gaps need answers (answer once):")
#         for g in blocking:
#             cat = g["category"]
#             filled[cat] = {}
#             for q in g["questions"]:
#                 ans = input(f"  Q ({cat}): {q}\n  > ")
#                 filled[cat][q] = ans
#         save_json(filled, path)
#         return filled

#     # ---- STAGE 4: Architecture ----
#     def build_architecture(self, intent, filled):
#         print("\n[4] Architect: defining contracts & data model...")
#         arch = self.architect.design(intent, filled)
#         save_json(arch, "outputs/architecture.json")
#         return arch

#     # ---- STAGE 5: Generate stories ----
#     def generate_stories(self, intent, filled, arch):
#         print("\n[5] PM: generating scoped user stories...")
#         stories = self.pm.generate(intent, filled, arch)
#         save_json(stories, "outputs/user_stories.json")
#         return stories

#     # ---- STAGE 6: QA ----
#     def qa_review(self, stories):
#         print("\n[6] QA: validating stories...")
#         review = self.qa.review(stories)
#         save_json(review, "outputs/qa_review.json")
#         print(f"    quality = {review.get('overall_quality_score')}, "
#               f"approved = {review.get('approved')}")
#         return review

#     # ---- MAIN FLOW ----
#     def run(self, brd_path):
#         intent = self.extract_intent(brd_path)
#         gap_report = self.detect_gaps(intent)

#         if gap_report["completeness_score"] < settings.COMPLETENESS_THRESHOLD:
#             print("\n⚠️  Context incomplete — resolving gaps before generation.")
#             filled = self.resolve_gaps(intent, gap_report)
#             # re-merge filled context into intent for re-scoring
#             intent["filled_context"] = filled
#         else:
#             filled = intent.get("filled_context", {})
#             print("\n✓ Context sufficient — proceeding without questions.")

#         arch = self.build_architecture(intent, filled)
#         stories = self.generate_stories(intent, filled, arch)
#         review = self.qa_review(stories)

#         return {"intent": intent, "gaps": gap_report,
#                 "architecture": arch, "stories": stories, "qa": review}


from agents.analyst_agent import AnalystAgent
from agents.context_gap_agent import ContextGapAgent
from agents.architect_agent import ArchitectAgent
from agents.pm_agent import PMAgent
from agents.qa_agent import QAAgent
from parsers.brd_loader import load_brd, chunk_text
from utils.completeness import score_completeness
from utils.json_utils import save_json, load_json
from config.settings import settings
import json, os, sys

# Force unbuffered, line-buffered output so the Streamlit UI updates live
try:
    sys.stdout.reconfigure(line_buffering=True)
except Exception:
    pass


def emit(msg):
    """Print + force flush so the parent process (Streamlit) sees it immediately."""
    print(msg, flush=True)


class BMADPipeline:
    def __init__(self, auto_approve=False):
        self.analyst = AnalystAgent()
        self.gap = ContextGapAgent()
        self.architect = ArchitectAgent()
        self.pm = PMAgent()
        self.qa = QAAgent()
        self.auto_approve = auto_approve

    # ---- STAGE 1: Extract ----
    def extract_intent(self, brd_path):
        emit("\n[1] Analyst: extracting BRD intent...")
        text = load_brd(brd_path)
        chunks = chunk_text(text)

        merged = None
        for i, ch in enumerate(chunks):
            emit(f"    processing chunk {i+1}/{len(chunks)}")
            part = self._extract_chunk_safely(ch, label=f"chunk {i+1}")
            merged = part if merged is None else self._merge(merged, part)

        save_json(merged or {}, "outputs/extracted_context.json")
        emit("✅ Generated: extracted_context.json")   # <-- UI tracks this
        return merged or {}

    def _extract_chunk_safely(self, chunk_text_value, label="chunk", depth=0):
        try:
            return self.analyst.extract(chunk_text_value)
        except ValueError as e:
            if len(chunk_text_value) > 800 and depth < 4:
                mid = len(chunk_text_value) // 2
                split_at = chunk_text_value.rfind("\n", 0, mid) or mid
                if split_at <= 0:
                    split_at = mid
                left = chunk_text_value[:split_at]
                right = chunk_text_value[split_at:]
                emit(f"    ✂️  {label} failed to parse — splitting and retrying (depth {depth+1})")
                a = self._extract_chunk_safely(left, label=f"{label}.A", depth=depth+1)
                b = self._extract_chunk_safely(right, label=f"{label}.B", depth=depth+1)
                return self._merge(a, b) if a else b
            else:
                emit(f"    ❌ {label} could not be parsed after splitting. "
                     f"Saving raw text to outputs/unparsed_chunks.txt for manual review.")
                with open("outputs/unparsed_chunks.txt", "a", encoding="utf-8") as f:
                    f.write(f"\n----- UNPARSED ({label}) -----\n{chunk_text_value}\n")
                return {}

    @staticmethod
    def _merge(a, b):
        if not a:
            return b or {}
        if not b:
            return a
        for k, v in b.items():
            if isinstance(v, list):
                a[k] = list({*a.get(k, []), *v}) if all(isinstance(x, str) for x in v) else a.get(k, []) + v
            elif isinstance(v, str) and not a.get(k):
                a[k] = v
            elif isinstance(v, dict):
                existing = a.get(k, {})
                if isinstance(existing, dict):
                    existing.update(v)
                    a[k] = existing
                else:
                    a[k] = v
        return a

    # ---- STAGE 2: Gap detection + gate ----
    def detect_gaps(self, intent):
        emit("\n[2] Gap Detector: checking mandatory context...")
        report = self.gap.detect(intent)
        report["completeness_score"] = score_completeness(report)
        save_json(report, "outputs/gap_report.json")
        emit(f"    completeness = {report['completeness_score']}")
        emit("✅ Generated: gap_report.json")           # <-- UI tracks this
        return report

    # ---- STAGE 3: Resolve gaps ONCE ----
    def resolve_gaps(self, intent, gap_report):
        emit("\n[3] Context Loader: resolving gaps...")
        path = "outputs/context_filled.json"

        if os.path.exists(path):
            emit("    Loading pre-filled context (one-time feed)...")
            filled = load_json(path)
            emit("✅ Generated: context_filled.json")   # <-- UI tracks this
            return filled

        filled = {}
        blocking = [g for g in gap_report.get("gaps", [])
                    if g.get("status") in ("missing", "partial")]

        if not blocking:
            save_json(filled, path)
            emit("✅ Generated: context_filled.json")
            return filled

        # --- NON-INTERACTIVE / UI MODE ---------------------------------
        # Streamlit runs this as a subprocess and CANNOT provide stdin.
        # If running under UI (auto_approve) or no TTY, skip prompting
        # and record unanswered gaps instead of hanging on input().
        if self.auto_approve or not sys.stdin.isatty():
            emit("    ⚠️ Running non-interactively — recording gaps without prompts.")
            for g in blocking:
                cat = g.get("category", "general")
                filled[cat] = {q: "" for q in g.get("questions", [])}
            save_json(filled, path)
            emit("✅ Generated: context_filled.json")
            return filled

        # --- INTERACTIVE CLI MODE --------------------------------------
        emit("\n[3] Context gaps need answers (answer once):")
        for g in blocking:
            cat = g.get("category", "general")
            filled[cat] = {}
            for q in g.get("questions", []):
                ans = input(f"  Q ({cat}): {q}\n  > ")
                filled[cat][q] = ans
        save_json(filled, path)
        emit("✅ Generated: context_filled.json")
        return filled

    # ---- STAGE 4: Architecture ----
    def build_architecture(self, intent, filled):
        emit("\n[4] Architect: defining contracts & data model...")
        arch = self.architect.design(intent, filled)
        save_json(arch, "outputs/architecture.json")
        emit("✅ Generated: architecture.json")         # <-- UI tracks this
        return arch

    # ---- STAGE 5: Generate stories ----
    def generate_stories(self, intent, filled, arch):
        emit("\n[5] PM: generating scoped user stories...")
        stories = self.pm.generate(intent, filled, arch)
        save_json(stories, "outputs/user_stories.json")
        emit("✅ Generated: user_stories.json")          # <-- UI tracks this
        return stories

    # ---- STAGE 6: QA ----
    def qa_review(self, stories):
        emit("\n[6] QA: validating stories...")
        review = self.qa.review(stories)
        save_json(review, "outputs/qa_review.json")
        emit(f"    quality = {review.get('overall_quality_score')}, "
             f"approved = {review.get('approved')}")
        emit("✅ Generated: qa_review.json")             # <-- UI tracks this
        return review

    # ---- MAIN FLOW ----
    def run(self, brd_path):
        intent = self.extract_intent(brd_path)
        gap_report = self.detect_gaps(intent)

        if gap_report["completeness_score"] < settings.COMPLETENESS_THRESHOLD:
            emit("\n⚠️  Context incomplete — resolving gaps before generation.")
            filled = self.resolve_gaps(intent, gap_report)
            intent["filled_context"] = filled
        else:
            filled = intent.get("filled_context", {})
            emit("\n✓ Context sufficient — proceeding without questions.")
            # still emit so the Context Loader card turns DONE in the UI
            save_json(filled, "outputs/context_filled.json")
            emit("✅ Generated: context_filled.json")

        arch = self.build_architecture(intent, filled)
        stories = self.generate_stories(intent, filled, arch)
        review = self.qa_review(stories)

        return {"intent": intent, "gaps": gap_report,
                "architecture": arch, "stories": stories, "qa": review}