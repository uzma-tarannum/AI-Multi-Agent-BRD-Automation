"""
The mandatory context schema. This is what distinguishes your framework:
generation is BLOCKED until critical context is present.
"""

MANDATORY_CONTEXT = {
    "third_party_integrations": {
        "required": True,
        "weight": 0.25,
        "fields": ["system_name", "purpose", "api_contract",
                   "auth_model", "data_entities", "rate_limits",
                   "error_handling"],
        "description": "External systems we integrate with (not build)."
    },
    "data_architecture": {
        "required": True,
        "weight": 0.20,
        "fields": ["entities", "relationships", "ownership",
                   "data_sources", "retention"],
        "description": "Entity structures and data flow boundaries."
    },
    "external_dependencies": {
        "required": True,
        "weight": 0.15,
        "fields": ["dependency_name", "type", "criticality", "fallback"],
        "description": "Hard dependencies on other systems/teams."
    },
    "non_functional_requirements": {
        "required": False,
        "weight": 0.15,
        "fields": ["performance", "security", "compliance", "availability"],
        "description": "SLAs, security, compliance constraints."
    },
    "business_rules": {
        "required": True,
        "weight": 0.15,
        "fields": ["rule_id", "condition", "action", "exceptions"],
        "description": "Validation logic, workflows, state transitions."
    },
    "segment_boundaries": {
        "required": True,
        "weight": 0.10,
        "fields": ["segment_name", "scope", "out_of_scope"],
        "description": "Module/segment scope for huge applications."
    },
}