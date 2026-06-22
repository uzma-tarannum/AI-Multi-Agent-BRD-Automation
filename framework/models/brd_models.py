"""
BRD Data Models - Structured representation of BRD content
"""

from pydantic import BaseModel, Field
from typing import List, Optional, Dict, Any
from enum import Enum


class Priority(str, Enum):
    CRITICAL = "Critical"
    HIGH = "High"
    MEDIUM = "Medium"
    LOW = "Low"


class ComplexityLevel(str, Enum):
    VERY_HIGH = "Very High"
    HIGH = "High"
    MEDIUM = "Medium"
    LOW = "Low"


class StakeholderInfo(BaseModel):
    name: str
    role: str
    responsibilities: List[str] = []
    decision_authority: bool = False


class BusinessRule(BaseModel):
    rule_id: str
    description: str
    category: str
    priority: Priority = Priority.HIGH
    source: str = ""
    validation_logic: str = ""


class DataEntity(BaseModel):
    entity_name: str
    attributes: List[str] = []
    relationships: List[str] = []
    data_source: str = ""
    owner: str = ""


class IntegrationPoint(BaseModel):
    system_name: str
    integration_type: str  # API, DB, File, Event, etc.
    direction: str  # Inbound, Outbound, Bidirectional
    data_exchanged: List[str] = []
    protocol: str = ""
    frequency: str = ""
    criticality: Priority = Priority.HIGH


class NonFunctionalRequirement(BaseModel):
    category: str  # Performance, Security, Scalability, etc.
    requirement: str
    metric: str = ""
    threshold: str = ""


class UserRole(BaseModel):
    role_name: str
    description: str
    permissions: List[str] = []
    use_cases: List[str] = []


class TechnicalStack(BaseModel):
    frontend: List[str] = []
    backend: List[str] = []
    database: List[str] = []
    cloud_platform: str = ""
    devops_tools: List[str] = []
    third_party_services: List[str] = []


class BRDContext(BaseModel):
    """
    MANDATORY CONTEXT MODEL - THE DELTA
    This is the ABSOLUTE NECESSARY information that eliminates
    ambiguity and enables seamless agent execution
    """

    # === TIER 1: ABSOLUTELY MANDATORY (Zero ambiguity possible without these) ===
    project_name: str = ""
    project_objective: str = ""
    business_domain: str = ""
    project_scope: str = ""
    out_of_scope: List[str] = Field(default_factory=list)

    # === TIER 2: BUSINESS CRITICAL (Drives story boundaries) ===
    stakeholders: List[StakeholderInfo] = Field(default_factory=list)
    user_roles: List[UserRole] = Field(default_factory=list)
    business_rules: List[BusinessRule] = Field(default_factory=list)
    business_processes: List[str] = Field(default_factory=list)

    # === TIER 3: TECHNICAL CRITICAL (Drives implementation details) ===
    technical_stack: Optional[TechnicalStack] = None
    integration_points: List[IntegrationPoint] = Field(default_factory=list)
    data_entities: List[DataEntity] = Field(default_factory=list)
    existing_systems: List[str] = Field(default_factory=list)

    # === TIER 4: QUALITY & COMPLIANCE (Drives acceptance criteria) ===
    non_functional_requirements: List[NonFunctionalRequirement] = Field(
        default_factory=list
    )
    regulatory_constraints: List[str] = Field(default_factory=list)
    security_requirements: List[str] = Field(default_factory=list)
    compliance_standards: List[str] = Field(default_factory=list)

    # === TIER 5: EXECUTION CONTEXT (Drives sprint planning) ===
    timeline: str = ""
    milestones: List[Dict[str, str]] = Field(default_factory=list)
    budget_constraints: str = ""
    team_size: str = ""
    deployment_environment: str = ""

    # === GAP TRACKING ===
    identified_gaps: List[str] = Field(default_factory=list)
    assumptions_made: List[str] = Field(default_factory=list)
    clarification_needed: List[str] = Field(default_factory=list)
    context_completeness_score: float = 0.0


class FunctionalRequirement(BaseModel):
    req_id: str
    module: str
    feature: str
    description: str
    priority: Priority = Priority.HIGH
    complexity: ComplexityLevel = ComplexityLevel.MEDIUM
    user_roles_involved: List[str] = Field(default_factory=list)
    business_rules_referenced: List[str] = Field(default_factory=list)
    integration_dependencies: List[str] = Field(default_factory=list)
    data_entities_involved: List[str] = Field(default_factory=list)
    acceptance_hints: List[str] = Field(default_factory=list)


class BRDDocument(BaseModel):
    """Complete BRD Document Model"""
    raw_content: str = ""
    context: BRDContext = Field(default_factory=BRDContext)
    functional_requirements: List[FunctionalRequirement] = Field(
        default_factory=list
    )
    modules: List[str] = Field(default_factory=list)
    segments: Dict[str, List[FunctionalRequirement]] = Field(
        default_factory=dict
    )
    processing_metadata: Dict[str, Any] = Field(default_factory=dict)