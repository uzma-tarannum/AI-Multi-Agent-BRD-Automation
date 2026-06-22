from config.context_schema import MANDATORY_CONTEXT

STATUS_VALUE = {"present": 1.0, "partial": 0.5, "missing": 0.0, "unknown": 0.0}

ALIASES = {
    "in_scope": "present",
    "fully_present": "present",
    "partial_present": "partial",
    "needs_structuring": "partial",
    "absent": "missing",
    "not_present": "missing",
}

def _normalize_status(raw: str) -> str:
    s = (raw or "").strip().lower().replace(" ", "_")
    return ALIASES.get(s, s)

def score_completeness(gap_report: dict) -> float:
    """Weighted completeness score. Fail-safe: unknown/absent => missing."""
    gaps = {}
    for g in gap_report.get("gaps", []):
        cat = g.get("category")
        if cat in gaps:
            print(f"[WARN] Duplicate category '{cat}' in gap report")
        gaps[cat] = _normalize_status(g.get("status"))

    total, scored = 0.0, 0.0
    for cat, meta in MANDATORY_CONTEXT.items():
        w = meta["weight"]
        total += w
        status = gaps.get(cat, "missing")        # FAIL-SAFE default
        if status not in STATUS_VALUE:
            print(f"[WARN] Unknown status '{status}' for '{cat}' -> 0.0")
        scored += w * STATUS_VALUE.get(status, 0.0)

    return round(scored / total, 3) if total else 0.0